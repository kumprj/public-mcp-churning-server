"""End-to-end OAuth sign-in against an in-memory store and a mocked Cognito token endpoint."""

import base64
import hashlib
import json
import time
from urllib.parse import parse_qs, urlsplit

import httpx
import psycopg
import pytest
from starlette.testclient import TestClient

from public_mcp import auth, server

BASE = "https://example.ts.net"
CLAUDE_REDIRECT = "https://claude.ai/api/mcp/auth_callback"
HEADERS = {"Accept": "application/json, text/event-stream"}
COGNITO = auth.CognitoSettings(
    domain="https://login.example.auth.us-east-1.amazoncognito.com",
    user_pool_id="us-east-1_TestPool",
    client_id="cognito-client",
    client_secret="cognito-secret",
)
VERIFIER = "v" * 64
CHALLENGE = base64.urlsafe_b64encode(hashlib.sha256(VERIFIER.encode()).digest()).decode().rstrip("=")


class MemoryStore:
    def __init__(self):
        self.records, self.users = {}, {}

    def put(self, kind, key, data, expires_at):
        self.records[kind, key] = (json.loads(json.dumps(data)), expires_at)

    def get(self, kind, key):
        data, expires_at = self.records.get((kind, key), (None, None))
        return data if data is not None and (expires_at is None or expires_at > time.time()) else None

    def take(self, kind, key):
        data = self.get(kind, key)
        self.records.pop((kind, key), None)
        return data

    def upsert_user(self, cognito_sub, email):
        return self.users.setdefault(cognito_sub, f"oauth-{len(self.users)}")


def id_token(**overrides):
    claims = {
        "iss": COGNITO.issuer,
        "aud": COGNITO.client_id,
        "token_use": "id",
        "sub": "sub-alice",
        "email": "alice@example.com",
        "exp": time.time() + 300,
    } | overrides
    encode = lambda part: base64.urlsafe_b64encode(json.dumps(part).encode()).decode().rstrip("=")  # noqa: E731
    return f"{encode({'alg': 'RS256'})}.{encode(claims)}.signature"


@pytest.fixture
def cognito_tokens():
    """Upstream ID tokens to hand out, keyed by the upstream authorization code."""
    return {}


@pytest.fixture
def store():
    return MemoryStore()


@pytest.fixture
def client(monkeypatch, store, cognito_tokens):
    def upstream(request: httpx.Request) -> httpx.Response:
        assert str(request.url) == f"{COGNITO.domain}/oauth2/token"
        form = parse_qs(request.content.decode())
        assert form["redirect_uri"] == [f"{BASE}/oauth/callback"] and form["code_verifier"]
        token = cognito_tokens.get(form["code"][0])
        return httpx.Response(200, json={"id_token": token}) if token else httpx.Response(400)

    provider = auth.CognitoOAuthProvider(
        COGNITO, store, BASE, http_client=lambda: httpx.AsyncClient(transport=httpx.MockTransport(upstream))
    )
    monkeypatch.delenv("MCP_SECRET_SLUGS", raising=False)
    monkeypatch.delenv("MCP_SECRET_SLUG", raising=False)
    app = server.create_app(funnel_host="example.ts.net", oauth_provider=provider)
    with TestClient(app, base_url=BASE, follow_redirects=False) as test_client:
        yield test_client


def register(client, redirect_uri=CLAUDE_REDIRECT):
    return client.post(
        "/register",
        json={
            "redirect_uris": [redirect_uri],
            "token_endpoint_auth_method": "none",
            "grant_types": ["authorization_code", "refresh_token"],
            "response_types": ["code"],
            "client_name": "Test chat app",
        },
    )


def sign_in(client, cognito_tokens, client_id, sub="sub-alice", **claims):
    response = client.get(
        "/authorize",
        params={
            "response_type": "code",
            "client_id": client_id,
            "redirect_uri": CLAUDE_REDIRECT,
            "code_challenge": CHALLENGE,
            "code_challenge_method": "S256",
            "state": "client-state",
            "resource": f"{BASE}/mcp",
        },
    )
    assert response.status_code == 302
    login = urlsplit(response.headers["location"])
    assert f"{login.scheme}://{login.netloc}{login.path}" == f"{COGNITO.domain}/oauth2/authorize"
    login_query = parse_qs(login.query)
    assert login_query["redirect_uri"] == [f"{BASE}/oauth/callback"]
    assert login_query["code_challenge_method"] == ["S256"]
    cognito_tokens["upstream-" + sub] = id_token(sub=sub, **claims)
    callback = client.get("/oauth/callback", params={"code": "upstream-" + sub, "state": login_query["state"][0]})
    assert callback.status_code == 302
    back = urlsplit(callback.headers["location"])
    assert f"{back.scheme}://{back.netloc}{back.path}" == CLAUDE_REDIRECT
    return parse_qs(back.query)


def exchange(client, client_id, code):
    return client.post(
        "/token",
        data={
            "grant_type": "authorization_code",
            "code": code,
            "code_verifier": VERIFIER,
            "redirect_uri": CLAUDE_REDIRECT,
            "client_id": client_id,
        },
    )


def call_portfolio(client, access_token):
    return client.post(
        "/mcp",
        headers={**HEADERS, "Authorization": f"Bearer {access_token}"},
        json={"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "get_portfolio", "arguments": {}}},
    )


@pytest.fixture
def portfolio_owners(monkeypatch):
    owners = []
    monkeypatch.setattr(server._research_backend(), "_query", lambda sql, params: owners.append(params[0]) or [])
    return owners


def test_metadata_and_unauthenticated_requests(client):
    metadata = client.get("/.well-known/oauth-authorization-server").json()
    assert metadata["issuer"] == BASE
    assert metadata["registration_endpoint"] == f"{BASE}/register"
    assert "S256" in metadata["code_challenge_methods_supported"]
    resource = client.get("/.well-known/oauth-protected-resource/mcp").json()
    assert resource["resource"] == f"{BASE}/mcp"
    assert resource["authorization_servers"] == [BASE]
    response = client.post("/mcp", headers=HEADERS, json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
    assert response.status_code == 401
    assert "oauth-protected-resource/mcp" in response.headers["www-authenticate"]
    assert call_portfolio(client, "not-a-token").status_code == 401


def test_sign_in_scopes_tools_to_the_signed_in_user(client, store, cognito_tokens, portfolio_owners):
    client_id = register(client).json()["client_id"]
    returned = sign_in(client, cognito_tokens, client_id)
    assert returned["state"] == ["client-state"]
    tokens = exchange(client, client_id, returned["code"][0]).json()
    assert tokens["token_type"].lower() == "bearer" and tokens["refresh_token"]

    result = call_portfolio(client, tokens["access_token"]).json()["result"]
    assert not result.get("isError")
    assert portfolio_owners == [store.users["sub-alice"]]

    # A second person gets a separate owner, and nothing about it comes from tool input.
    bob = exchange(client, client_id, sign_in(client, cognito_tokens, client_id, sub="sub-bob")["code"][0]).json()
    call_portfolio(client, bob["access_token"])
    assert portfolio_owners == [store.users["sub-alice"], store.users["sub-bob"]]
    assert store.users["sub-alice"] != store.users["sub-bob"]

    listed = client.post(
        "/mcp",
        headers={**HEADERS, "Authorization": f"Bearer {tokens['access_token']}"},
        json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"},
    ).json()["result"]["tools"]
    assert all("owner" not in tool["inputSchema"].get("properties", {}) for tool in listed)


def test_codes_are_single_use_and_refresh_rotates(client, cognito_tokens, portfolio_owners):
    client_id = register(client).json()["client_id"]
    code = sign_in(client, cognito_tokens, client_id)["code"][0]
    tokens = exchange(client, client_id, code).json()
    assert exchange(client, client_id, code).status_code == 400

    refresh = {"grant_type": "refresh_token", "refresh_token": tokens["refresh_token"], "client_id": client_id}
    rotated = client.post("/token", data=refresh)
    assert rotated.status_code == 200
    assert client.post("/token", data=refresh).status_code == 400
    assert call_portfolio(client, tokens["access_token"]).status_code == 401
    assert call_portfolio(client, rotated.json()["access_token"]).status_code == 200


def test_revocation_retires_both_tokens(client, cognito_tokens, portfolio_owners):
    client_id = register(client).json()["client_id"]
    tokens = exchange(client, client_id, sign_in(client, cognito_tokens, client_id)["code"][0]).json()
    # mcp 2.3's RevocationRequest requires the client_secret field even for public clients.
    revoke = {"token": tokens["access_token"], "client_id": client_id, "client_secret": ""}
    assert client.post("/revoke", data=revoke).status_code == 200
    assert call_portfolio(client, tokens["access_token"]).status_code == 401
    refresh = {"grant_type": "refresh_token", "refresh_token": tokens["refresh_token"], "client_id": client_id}
    assert client.post("/token", data=refresh).status_code == 400


@pytest.mark.parametrize(
    "redirect_uri",
    ["https://evil.example/callback", "https://claude.ai.evil.example/api/mcp/auth_callback", "http://claude.ai/x"],
)
def test_registration_rejects_unlisted_redirects(client, redirect_uri):
    response = register(client, redirect_uri)
    assert response.status_code == 400
    assert response.json()["error"] == "invalid_redirect_uri"


def test_registration_allows_loopback(client):
    assert register(client, "http://127.0.0.1:33418/callback").status_code == 201
    assert register(client, "http://localhost:6274/oauth/callback").status_code == 201


@pytest.mark.parametrize(
    "claims",
    [
        {"iss": "https://cognito-idp.us-east-1.amazonaws.com/other"},
        {"aud": "other"},
        {"exp": 1},
        {"token_use": "access"},
    ],
)
def test_callback_rejects_bad_id_tokens(client, cognito_tokens, claims):
    client_id = register(client).json()["client_id"]
    returned = sign_in(client, cognito_tokens, client_id, **claims)
    assert returned["error"] == ["server_error"]
    assert "code" not in returned


def test_callback_without_valid_state_is_refused(client):
    assert client.get("/oauth/callback", params={"code": "x", "state": "unknown"}).status_code == 400
    assert client.get("/oauth/callback", params={"code": "x"}).status_code == 400


def test_cancelled_login_returns_access_denied(client, cognito_tokens):
    client_id = register(client).json()["client_id"]
    login = client.get(
        "/authorize",
        params={
            "response_type": "code",
            "client_id": client_id,
            "redirect_uri": CLAUDE_REDIRECT,
            "code_challenge": CHALLENGE,
            "code_challenge_method": "S256",
            "state": "client-state",
        },
    )
    state = parse_qs(urlsplit(login.headers["location"]).query)["state"][0]
    back = client.get("/oauth/callback", params={"error": "access_denied", "state": state})
    query = parse_qs(urlsplit(back.headers["location"]).query)
    assert query["error"] == ["access_denied"] and query["state"] == ["client-state"]


def test_authorize_rejects_other_resources(client):
    client_id = register(client).json()["client_id"]
    response = client.get(
        "/authorize",
        params={
            "response_type": "code",
            "client_id": client_id,
            "redirect_uri": CLAUDE_REDIRECT,
            "code_challenge": CHALLENGE,
            "code_challenge_method": "S256",
            "resource": "https://other.example/mcp",
        },
    )
    assert parse_qs(urlsplit(response.headers["location"]).query)["error"] == ["invalid_target"]


def test_storage_errors_are_sanitized(client, store, monkeypatch):
    def fail(*args):
        raise psycopg.OperationalError("connection to owner alice at 10.0.0.5 failed")

    monkeypatch.setattr(store, "put", fail)
    response = register(TestClient(client.app, base_url=BASE, raise_server_exceptions=False))
    assert response.status_code >= 500
    assert "alice" not in response.text and "10.0.0.5" not in response.text


def test_secret_links_keep_working_alongside_sign_in(monkeypatch, store):
    provider = auth.CognitoOAuthProvider(COGNITO, store, BASE)
    secret = "a" * 43
    monkeypatch.setenv("MCP_SECRET_SLUGS", json.dumps({"alice": secret}))
    app = server.create_app(funnel_host="example.ts.net", oauth_provider=provider)
    with TestClient(app, base_url=BASE) as test_client:
        body = {"jsonrpc": "2.0", "id": 1, "method": "tools/list"}
        assert test_client.post(f"/{secret}/mcp", headers=HEADERS, json=body).status_code == 200
        assert test_client.post("/mcp", headers=HEADERS, json=body).status_code == 401


@pytest.mark.parametrize(
    ("env", "message"),
    [
        ({"COGNITO_DOMAIN": "https://x.auth.us-east-1.amazoncognito.com"}, "Set all of"),
        (
            {
                "COGNITO_DOMAIN": "x.auth.us-east-1.amazoncognito.com",
                "COGNITO_USER_POOL_ID": "us-east-1_A",
                "COGNITO_CLIENT_ID": "c",
                "COGNITO_CLIENT_SECRET": "s",
            },
            "https:// origin",
        ),
    ],
)
def test_partial_or_invalid_cognito_config_fails_fast(monkeypatch, env, message):
    for name, value in env.items():
        monkeypatch.setenv(name, value)
    with pytest.raises(ValueError, match=message):
        auth.CognitoSettings.from_env()


def test_issuer_comes_from_the_pool_id():
    assert COGNITO.issuer == "https://cognito-idp.us-east-1.amazonaws.com/us-east-1_TestPool"


def test_first_login_after_account_link_retries_once(client, cognito_tokens):
    client_id = register(client).json()["client_id"]
    login = client.get(
        "/authorize",
        params={
            "response_type": "code",
            "client_id": client_id,
            "redirect_uri": CLAUDE_REDIRECT,
            "code_challenge": CHALLENGE,
            "code_challenge_method": "S256",
            "state": "client-state",
        },
    )
    linked = {"error": "invalid_request", "error_description": "PreSignUp failed. Already found an entry for username"}
    state = parse_qs(urlsplit(login.headers["location"]).query)["state"][0]
    retry = client.get("/oauth/callback", params=linked | {"state": state})
    assert retry.headers["location"].startswith(f"{COGNITO.domain}/oauth2/authorize?")
    new_state = parse_qs(urlsplit(retry.headers["location"]).query)["state"][0]
    assert new_state != state

    # Only once: a second linking error goes back to the client instead of looping.
    back = client.get("/oauth/callback", params=linked | {"state": new_state})
    assert parse_qs(urlsplit(back.headers["location"]).query)["error"] == ["access_denied"]
