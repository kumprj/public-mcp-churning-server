"""End-to-end OAuth sign-in against an in-memory store and a mocked Cognito token endpoint."""

import asyncio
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
        self.records, self.users, self.disabled = {}, {}, set()

    def put(self, kind, key, data, expires_at):
        self.records[kind, key] = (json.loads(json.dumps(data)), expires_at)

    def get(self, kind, key):
        data, expires_at = self.records.get((kind, key), (None, None))
        return data if data is not None and (expires_at is None or expires_at > time.time()) else None

    def take(self, kind, key):
        data = self.get(kind, key)
        self.records.pop((kind, key), None)
        return data

    def count(self, kind):
        return sum(1 for (k, key) in self.records if k == kind and self.get(k, key) is not None)

    def upsert_user(self, cognito_sub, email):
        return self.users.setdefault(cognito_sub, f"oauth-{len(self.users)}"), cognito_sub in self.disabled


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
def published():
    """Client ID Metadata Documents to serve, keyed by URL, as (status, body, headers); plus a fetch log."""
    return {"docs": {}, "fetches": []}


@pytest.fixture
def client(monkeypatch, store, cognito_tokens, published):
    def upstream(request: httpx.Request) -> httpx.Response:
        if request.method == "GET":
            published["fetches"].append(str(request.url))
            status, body, headers = published["docs"].get(str(request.url), (404, b"", {}))
            return httpx.Response(
                status, content=body if isinstance(body, bytes) else json.dumps(body).encode(), headers=headers
            )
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
    assert resource["resource_name"] == "Churning"  # what chat apps list the connector as, not the hostname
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


GEMINI = "https://oauth-redirect.googleusercontent.com"


@pytest.mark.parametrize(
    "redirect_uri",
    [
        "https://evil.example/callback",
        "https://claude.ai.evil.example/api/mcp/auth_callback",
        "http://claude.ai/x",
        "https://chatgpt.com/connector/oauth/",  # callback ID is required
        "https://chatgpt.com/connector/oauth/id/extra",
        "https://chatgpt.com/connector/oauth/id?next=https://evil.example",
        GEMINI + "/r/",  # wildcard needs a tail
        GEMINI + "/r/project/extra",
        GEMINI + "/r/user_bound_custom-mcp-abc?next=https://evil.example",
        GEMINI + "/x/project",
        "https://oauth-redirect.googleusercontent.com.evil.example/r/project",
    ],
)
def test_registration_rejects_unlisted_redirects(client, redirect_uri):
    response = register(client, redirect_uri)
    assert response.status_code == 400
    assert response.json()["error"] == "invalid_redirect_uri"


def test_refused_redirect_is_logged_without_query(client, caplog):
    with caplog.at_level("WARNING", logger="public_mcp.auth"):
        assert register(client, GEMINI + "/r/new_shape.example?state=secret-ish").status_code == 400
    assert GEMINI + "/r/new_shape.example" in caplog.text
    assert "secret-ish" not in caplog.text


@pytest.mark.parametrize(
    "redirect_uri",
    [
        "https://chatgpt.com/connector_platform_oauth_redirect",
        "https://chatgpt.com/connector/oauth/3f2a1b4c-5678-90ab-cdef-1234567890ab",
        "https://www.perplexity.ai/rest/connections/oauth_callback",
        "https://enterprise.perplexity.ai/rest/connections/oauth_callback",
        "https://agent.meta.ai/api/hatch/oauth/callback",
        GEMINI + "/r/user_bound_custom-mcp-1c0d36c88983d5e09b17fcee",
        GEMINI + "/r/user_bound_custom-mcp-1234567890-mcp_example_com",
        GEMINI + "/r/my-gemini-project",
        GEMINI + "/a/my-gemini-project",
        "https://oauth-redirect-sandbox.googleusercontent.com/r/user_bound_custom-mcp-a129cc7784f9847fcd20edb0",
        "https://oauth-redirect-sandbox.googleusercontent.com/a/user_bound_custom-mcp-a129cc7784f9847fcd20edb0",
        "https://oauth-redirect-test.googleusercontent.com/r/user_bound_custom-mcp-a129cc7784f9847fcd20edb0",
        "https://oauth-redirect-test.googleusercontent.com/a/user_bound_custom-mcp-a129cc7784f9847fcd20edb0",
    ],
)
def test_registration_allows_other_chat_apps(client, redirect_uri):
    assert register(client, redirect_uri).status_code == 201


@pytest.mark.parametrize("uris", ['["https://*"]', '["https://host*"]', '["https://host/*"]'])
def test_redirect_wildcards_need_a_path(monkeypatch, uris):
    monkeypatch.setenv("OAUTH_REDIRECT_URIS", uris)
    with pytest.raises(ValueError, match="wildcards"):
        auth.allowed_redirect_uris()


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


def _authorize_params(client_id, **overrides):
    params = {
        "response_type": "code",
        "client_id": client_id,
        "redirect_uri": CLAUDE_REDIRECT,
        "code_challenge": CHALLENGE,
        "code_challenge_method": "S256",
        "state": "secret-state",
        "resource": f"{BASE}/mcp",
    }
    return params | overrides


def test_refused_authorization_is_logged(client, caplog):
    client_id = register(client).json()["client_id"]
    with caplog.at_level("WARNING", logger="public_mcp.auth"):
        client.get("/authorize", params=_authorize_params(client_id, resource=f"{BASE}/?x=1"))
        client.get("/authorize", params=_authorize_params(client_id, scope="openid churning"))
    assert "Refused authorization (invalid_target)" in caplog.text
    assert f"resource={BASE}/ " in caplog.text
    assert "Refused authorization (invalid_scope)" in caplog.text and "'openid churning'" in caplog.text
    assert f"redirect_uri={CLAUDE_REDIRECT} " in caplog.text
    for private in ("secret-state", CHALLENGE, "x=1"):
        assert private not in caplog.text


def test_unknown_client_authorization_is_logged(client, caplog):
    with caplog.at_level("WARNING", logger="public_mcp.auth"):
        response = client.get("/authorize", params=_authorize_params("no-such-client"))
    assert response.status_code == 400
    assert "Refused authorization (invalid_request)" in caplog.text and "'no-such-client'" in caplog.text


def test_successful_authorization_is_not_logged(client, caplog):
    client_id = register(client).json()["client_id"]
    with caplog.at_level("WARNING", logger="public_mcp.auth"):
        response = client.get("/authorize", params=_authorize_params(client_id))
    assert response.status_code == 302 and "Refused authorization" not in caplog.text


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


CLAUDE_CIMD = "https://claude.ai/oauth/test-client-metadata"


def cimd(**overrides):
    return {
        "client_id": CLAUDE_CIMD,
        "client_name": "Claude",
        "redirect_uris": [CLAUDE_REDIRECT],
        "grant_types": ["authorization_code", "refresh_token"],
        "response_types": ["code"],
        "token_endpoint_auth_method": "none",
    } | overrides


def authorize(client, client_id, redirect_uri=CLAUDE_REDIRECT):
    return client.get(
        "/authorize",
        params={
            "response_type": "code",
            "client_id": client_id,
            "redirect_uri": redirect_uri,
            "code_challenge": CHALLENGE,
            "code_challenge_method": "S256",
            "state": "client-state",
        },
    )


def test_metadata_advertises_client_id_metadata_documents(client):
    metadata = client.get("/.well-known/oauth-authorization-server").json()
    assert metadata["client_id_metadata_document_supported"] is True
    assert "none" in metadata["token_endpoint_auth_methods_supported"]
    assert metadata["registration_endpoint"] == f"{BASE}/register"  # registration still offered


def test_published_identity_signs_in_without_registration(client, cognito_tokens, published, portfolio_owners, store):
    published["docs"][CLAUDE_CIMD] = (200, cimd(), {"cache-control": "max-age=600"})
    returned = sign_in(client, cognito_tokens, CLAUDE_CIMD)
    tokens = exchange(client, CLAUDE_CIMD, returned["code"][0])
    assert tokens.status_code == 200
    assert call_portfolio(client, tokens.json()["access_token"]).status_code == 200
    assert portfolio_owners == [store.users["sub-alice"]]
    refresh = {"grant_type": "refresh_token", "refresh_token": tokens.json()["refresh_token"], "client_id": CLAUDE_CIMD}
    assert client.post("/token", data=refresh).status_code == 200
    # Cached for the document's max-age: one fetch across authorize, token, and refresh.
    assert published["fetches"] == [CLAUDE_CIMD]
    assert not any(kind == "client" for kind, _ in store.records)


def test_antigravity_published_identity_is_allowed(client, published):
    agy_cimd = "https://antigravity.google/oauth/client-metadata.json"
    agy_redirect = "https://antigravity.google/oauth-callback"
    published["docs"][agy_cimd] = (
        200,
        cimd(client_id=agy_cimd, client_name="Google Antigravity", redirect_uris=[agy_redirect]),
        {"cache-control": "max-age=600"},
    )
    response = authorize(client, agy_cimd, redirect_uri=agy_redirect)
    assert response.status_code == 302


@pytest.mark.parametrize(
    ("url", "doc"),
    [
        ("https://evil.example/oauth/metadata", cimd(client_id="https://evil.example/oauth/metadata")),
        ("https://claude.ai.evil.example/x", cimd(client_id="https://claude.ai.evil.example/x")),
        ("https://claude.ai:8443/x", cimd(client_id="https://claude.ai:8443/x")),
        ("https://claude.ai/", cimd(client_id="https://claude.ai/")),
        ("https://claude.ai/a/../b", cimd(client_id="https://claude.ai/a/../b")),
    ],
)
def test_metadata_documents_only_fetched_from_allowed_urls(client, published, url, doc):
    published["docs"][url] = (200, doc, {})
    response = authorize(client, url)
    assert response.status_code == 400
    assert published["fetches"] == []


@pytest.mark.parametrize(
    "served",
    [
        (200, cimd(client_id="https://claude.ai/oauth/someone-else"), {}),
        (200, cimd(token_endpoint_auth_method="client_secret_basic"), {}),
        (200, cimd(client_secret="shh"), {}),
        (200, cimd(redirect_uris=["https://evil.example/callback"]), {}),
        (200, cimd(grant_types=["client_credentials"]), {}),
        (200, b"not json", {}),
        (200, b"{" + b" " * (auth.CLIENT_METADATA_MAX_BYTES + 10) + b"}", {}),
        (302, b"", {"location": "https://evil.example/metadata"}),
        (500, b"", {}),
    ],
)
def test_bad_metadata_documents_are_rejected(client, published, served):
    published["docs"][CLAUDE_CIMD] = served
    assert authorize(client, CLAUDE_CIMD).status_code == 400
    assert published["fetches"] == [CLAUDE_CIMD]  # redirects are never followed
    authorize(client, CLAUDE_CIMD)
    assert published["fetches"] == [CLAUDE_CIMD]  # failures are cached briefly, not refetched per request


def test_disallowed_redirects_are_dropped_from_documents(client, published):
    published["docs"][CLAUDE_CIMD] = (200, cimd(redirect_uris=["https://evil.example/cb", CLAUDE_REDIRECT]), {})
    assert authorize(client, CLAUDE_CIMD).status_code == 302
    assert authorize(client, CLAUDE_CIMD, "https://evil.example/cb").status_code == 400


def test_loopback_redirects_match_any_port(client, published):
    published["docs"][CLAUDE_CIMD] = (200, cimd(redirect_uris=["http://localhost/callback"]), {})
    assert authorize(client, CLAUDE_CIMD, "http://localhost:3118/callback").status_code == 302
    assert authorize(client, CLAUDE_CIMD, "http://localhost:3118/other").status_code == 400
    assert authorize(client, CLAUDE_CIMD, "http://127.0.0.1:3118/callback").status_code == 400


def test_no_store_documents_are_refetched(client, published):
    published["docs"][CLAUDE_CIMD] = (200, cimd(), {"cache-control": "no-store"})
    authorize(client, CLAUDE_CIMD)
    authorize(client, CLAUDE_CIMD)
    assert published["fetches"] == [CLAUDE_CIMD, CLAUDE_CIMD]


def test_metadata_hosts_config(monkeypatch):
    monkeypatch.setenv("OAUTH_CLIENT_METADATA_HOSTS", '["claude.ai"]')
    assert auth.client_metadata_hosts() == frozenset({"claude.ai"})
    monkeypatch.setenv("OAUTH_CLIENT_METADATA_HOSTS", '["Claude.AI/x"]')
    with pytest.raises(ValueError):
        auth.client_metadata_hosts()


def test_disabled_users_cannot_sign_in(client, store, cognito_tokens):
    client_id = register(client).json()["client_id"]
    store.disabled.add("sub-alice")
    returned = sign_in(client, cognito_tokens, client_id)
    assert returned["error"] == ["access_denied"]
    assert "code" not in returned


def test_registration_closes_at_the_client_ceiling(client, store, monkeypatch):
    monkeypatch.setattr(auth, "MAX_REGISTERED_CLIENTS", 2)
    assert register(client).status_code == 201
    assert register(client).status_code == 201
    full = register(client)
    assert full.status_code == 400
    assert "try again in 24 hours" in full.json()["error_description"]
    assert "maintainer has been alerted" in full.json()["error_description"]


def test_registration_publishes_current_client_count(store, monkeypatch):
    monkeypatch.setattr(auth, "CEILING_COUNT_TTL", 0)  # the direct store.put below bypasses the provider's cache
    counts = []
    provider = auth.CognitoOAuthProvider(COGNITO, store, BASE, client_count_publisher=counts.append)
    asyncio.run(provider.publish_client_count())
    assert counts == [0]
    store.put("client", "one", {}, None)
    asyncio.run(provider.publish_client_count())
    assert counts == [0, 1]


def test_authorize_refuses_past_the_pending_ceiling(client, monkeypatch):
    monkeypatch.setattr(auth, "MAX_PENDING_LOGINS", 1)
    client_id = register(client).json()["client_id"]
    assert urlsplit(authorize(client, client_id).headers["location"]).netloc == urlsplit(COGNITO.domain).netloc
    busy = parse_qs(urlsplit(authorize(client, client_id).headers["location"]).query)
    assert busy["error"] == ["temporarily_unavailable"]


def test_loopback_redirects_with_credentials_are_refused():
    allowed = frozenset(auth.DEFAULT_REDIRECT_URIS)
    assert auth.is_allowed_redirect("http://127.0.0.1:8080/cb", allowed)
    assert not auth.is_allowed_redirect("http://user@127.0.0.1:8080/cb", allowed)
    assert not auth.is_allowed_redirect("http://:secret@127.0.0.1:8080/cb", allowed)


def test_client_count_publishing_survives_storage_errors():
    class Down(MemoryStore):
        def count(self, kind):
            raise psycopg.OperationalError("connection refused for owner bob")

    counts = []
    provider = auth.CognitoOAuthProvider(COGNITO, Down(), BASE, client_count_publisher=counts.append)
    asyncio.run(provider.publish_client_count())
    assert counts == []


def test_registered_clients_expire_when_idle_and_slide_on_use(client, store, monkeypatch):
    before = time.time()
    client_id = register(client).json()["client_id"]
    key = auth._hash(client_id)
    data, expires_at = store.records["client", key]
    assert expires_at >= before + auth.CLIENT_IDLE_TTL - 5

    # A recent touch isn't rewritten; a stale one slides the expiry forward.
    provider = auth.CognitoOAuthProvider(COGNITO, store, BASE)
    store.records["client", key] = (data, before + 100)
    assert asyncio.run(provider.get_client(client_id)).client_id == client_id
    assert store.records["client", key][1] == before + 100
    store.records["client", key] = (data | {"touched_at": before - auth.CLIENT_TOUCH_INTERVAL - 1}, before + 100)
    asyncio.run(provider.get_client(client_id))
    assert store.records["client", key][1] >= before + auth.CLIENT_IDLE_TTL - 5

    # Once expired, it no longer counts toward the ceiling and can't be used.
    store.records["client", key] = (data, before - 1)
    assert store.count("client") == 0
    assert asyncio.run(provider.get_client(client_id)) is None


def test_access_tokens_are_cached_briefly_and_evicted_on_revoke():
    calls = []

    class Counting(MemoryStore):
        def get(self, kind, key):
            calls.append(kind)
            return super().get(kind, key)

    counting = Counting()
    provider = auth.CognitoOAuthProvider(COGNITO, counting, BASE)
    token = asyncio.run(provider._issue("client", [auth.SCOPE], "oauth-alice"))
    first = asyncio.run(provider.load_access_token(token.access_token))
    second = asyncio.run(provider.load_access_token(token.access_token))
    assert first.subject == second.subject == "oauth-alice"
    assert calls.count("access") == 1

    asyncio.run(provider.revoke_token(first))
    assert asyncio.run(provider.load_access_token(token.access_token)) is None
    assert asyncio.run(provider.load_access_token("unknown")) is None


def test_access_cache_is_bounded(monkeypatch, store):
    monkeypatch.setattr(auth, "ACCESS_CACHE_MAX", 2)
    provider = auth.CognitoOAuthProvider(COGNITO, store, BASE)
    for _ in range(3):
        token = asyncio.run(provider._issue("client", [auth.SCOPE], "oauth-alice"))
        asyncio.run(provider.load_access_token(token.access_token))
    assert len(provider._access_cache) == 2


def test_metadata_cache_is_bounded(monkeypatch):
    monkeypatch.setattr(auth, "CLIENT_METADATA_CACHE_MAX", 2)
    provider = auth.CognitoOAuthProvider(
        COGNITO,
        MemoryStore(),
        BASE,
        http_client=lambda: httpx.AsyncClient(transport=httpx.MockTransport(lambda r: httpx.Response(404))),
    )
    for n in range(5):
        asyncio.run(provider.get_client(f"https://claude.ai/oauth/client-{n}.json"))
    assert list(provider._metadata_cache) == [
        "https://claude.ai/oauth/client-3.json",
        "https://claude.ai/oauth/client-4.json",
    ]


class RecordingConn:
    """A psycopg-like connection that records SQL and answers the migrator's queries."""

    autocommit = False

    def __init__(self, schema_exists=True, applied=()):
        self.statements, self.schema_exists, self.applied = [], schema_exists, list(applied)
        self.commits = 0
        self.closed = self.broken = False
        self._rows = []

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.commits += 0 if exc[0] else 1

    def cursor(self, **kwargs):
        conn = self

        class Cursor:
            def __enter__(self):
                return conn

            def __exit__(self, *exc):
                pass

        return Cursor()

    def execute(self, sql, params=()):
        self.statements.append(sql.strip())
        if "FROM pg_namespace" in sql:
            self._rows = [(1,)] if self.schema_exists else []
        elif sql.startswith("SELECT name FROM public_mcp_auth.schema_migrations"):
            self._rows = [(name,) for name in self.applied]
        else:
            self._rows = []
        self.description = None
        return self

    def fetchone(self):
        return self._rows[0] if self._rows else None

    def fetchall(self):
        return self._rows

    def commit(self):
        self.commits += 1

    def rollback(self):
        pass

    def close(self):
        self.closed = True


def test_auth_store_sweeps_stale_records_only_when_logins_or_clients_start():
    """AUTH-061: new logins and registrations sweep rows expired over a day ago; token writes don't."""
    conn = RecordingConn()
    store = auth.PostgresAuthStore(lambda: conn)
    sweep = "DELETE FROM public_mcp_auth.records WHERE expires_at < now() - interval '1 day'"
    for kind in ("access", "refresh", "code"):
        store.put(kind, "h", {}, None)
    assert sweep not in conn.statements
    for kind in ("pending", "client"):
        conn.statements.clear()
        store.put(kind, "h", {}, None)
        assert conn.statements[0] == sweep
        assert conn.statements[1].startswith("INSERT INTO public_mcp_auth.records")
    store.close()


def _migration_names():
    from importlib.resources import files

    return sorted(f.name for f in files("public_mcp.migrations").iterdir() if f.name.endswith(".sql"))


def test_migrate_applies_pending_files_in_order_under_a_lock():
    """DATA-010: unapplied files run in filename order, each recorded, after taking the migration lock."""
    names = _migration_names()
    conn = RecordingConn(schema_exists=True, applied=names[:1])
    applied = auth.migrate(lambda: conn)
    assert applied == names[1:]
    assert conn.statements[0] == "SELECT pg_advisory_xact_lock(hashtext('public_mcp.migrate'))"
    recorded = [s for s in conn.statements if s.startswith("INSERT INTO public_mcp_auth.schema_migrations")]
    assert len(recorded) == len(names) - 1
    assert conn.commits == 1  # one transaction for the whole run
    # Already up to date: nothing runs.
    assert auth.migrate(lambda: RecordingConn(schema_exists=True, applied=names)) == []


def test_migrate_creates_the_schema_only_when_missing():
    """DATA-011: a schema-owning role without CREATE on the database can still migrate."""
    names = _migration_names()
    existing = RecordingConn(schema_exists=True, applied=names)
    auth.migrate(lambda: existing)
    assert "CREATE SCHEMA public_mcp_auth" not in existing.statements
    missing = RecordingConn(schema_exists=False, applied=names)
    auth.migrate(lambda: missing)
    assert "CREATE SCHEMA public_mcp_auth" in missing.statements


def test_lifespan_publishes_client_count_and_closes_resources(monkeypatch, store):
    """HTTP-010: startup publishes the registered-client count; shutdown closes the auth store and pools."""
    from public_mcp import db_pool

    published, closed = [], []
    store.close = lambda: closed.append("store")
    monkeypatch.setattr(db_pool, "close_all_pools", lambda: closed.append("pools"))
    provider = auth.CognitoOAuthProvider(COGNITO, store, BASE, client_count_publisher=published.append)
    monkeypatch.delenv("MCP_SECRET_SLUGS", raising=False)
    monkeypatch.delenv("MCP_SECRET_SLUG", raising=False)
    app = server.create_app(funnel_host="example.ts.net", oauth_provider=provider)
    with TestClient(app, base_url=BASE):
        assert published == [0]
        assert closed == []
    assert closed == ["store", "pools"]


def test_ceiling_counts_are_cached_and_follow_local_writes(client, store, monkeypatch, cognito_tokens):
    """AUTH-016: registrations and sign-ins reuse a row count instead of counting on every request."""
    real_count, calls = store.count, []
    monkeypatch.setattr(store, "count", lambda kind: calls.append(kind) or real_count(kind))
    client_id = register(client).json()["client_id"]
    register(client)
    register(client)
    authorize(client, client_id)
    authorize(client, client_id)
    # One count per kind; later registrations and sign-ins use the cached value plus local writes.
    assert calls == ["client", "pending"]
    monkeypatch.setattr(auth, "MAX_REGISTERED_CLIENTS", 3)
    assert register(client).status_code == 400  # 3 registrations tracked locally, no recount
    assert calls == ["client", "pending"]
    monkeypatch.setattr(auth, "CEILING_COUNT_TTL", 0)
    calls.clear()
    register(client)
    assert calls == ["client"]


def test_consumed_logins_free_their_pending_slot(client, monkeypatch, cognito_tokens):
    """AUTH-016: a finished sign-in lowers the cached pending count, so it doesn't hold a slot until refresh."""
    monkeypatch.setattr(auth, "MAX_PENDING_LOGINS", 1)
    client_id = register(client).json()["client_id"]
    sign_in(client, cognito_tokens, client_id)
    assert urlsplit(authorize(client, client_id).headers["location"]).netloc == urlsplit(COGNITO.domain).netloc
