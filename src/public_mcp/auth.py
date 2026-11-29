"""OAuth sign-in for the shared /mcp endpoint.

Chat apps need dynamic client registration, which Cognito does not offer, so this server is the MCP
authorization server and hands the login itself to an Amazon Cognito user pool (email/password plus
Google federated into the pool). Tokens issued here are opaque; only their SHA-256 hashes are stored.
"""

import base64
import hashlib
import html
import json
import os
import re
import secrets
import time
from collections.abc import Callable
from dataclasses import dataclass
from importlib.resources import files
from typing import Any, Protocol
from urllib.parse import urlencode, urlsplit
from uuid import uuid4

import anyio.to_thread
import httpx
import psycopg
from mcp.server.auth.middleware.auth_context import get_access_token
from mcp.server.auth.provider import (
    AccessToken,
    AuthorizationCode,
    AuthorizationParams,
    AuthorizeError,
    RefreshToken,
    RegistrationError,
    TokenError,
    construct_redirect_uri,
)
from mcp.server.mcpserver.exceptions import ToolError
from mcp.shared.auth import OAuthClientInformationFull, OAuthToken
from psycopg.rows import tuple_row
from psycopg.types.json import Jsonb
from starlette.requests import Request
from starlette.responses import HTMLResponse, RedirectResponse, Response

SCOPE = "churning"
CALLBACK_PATH = "/oauth/callback"
ACCESS_TTL = 60 * 60
REFRESH_TTL = 30 * 24 * 60 * 60
CODE_TTL = 5 * 60
LOGIN_TTL = 10 * 60

# Dynamic registration is open, so redirect URIs are allowlisted: an authorization code can only
# ever be delivered to a known chat app or to a loopback address on the user's own machine.
DEFAULT_REDIRECT_URIS = (
    "https://claude.ai/api/mcp/auth_callback",
    "https://claude.com/api/mcp/auth_callback",
    "https://chatgpt.com/connector_platform_oauth_redirect",
)
_LOOPBACK_HOSTS = {"localhost", "127.0.0.1", "::1"}
# Cognito's error on the first federated login after the pre-signup trigger links accounts.
_JUST_LINKED = "Already found an entry for username"


@dataclass(frozen=True)
class CognitoSettings:
    domain: str
    user_pool_id: str
    client_id: str
    client_secret: str

    @property
    def issuer(self) -> str:
        region = self.user_pool_id.split("_", 1)[0]
        return f"https://cognito-idp.{region}.amazonaws.com/{self.user_pool_id}"

    @classmethod
    def from_env(cls) -> "CognitoSettings | None":
        names = ("domain", "user_pool_id", "client_id", "client_secret")
        values = {name: os.environ.get(f"COGNITO_{name.upper()}", "").strip() for name in names}
        if not any(values.values()):
            return None
        if not all(values.values()):
            raise ValueError(
                "Set all of COGNITO_DOMAIN, COGNITO_USER_POOL_ID, COGNITO_CLIENT_ID, and COGNITO_CLIENT_SECRET, or none"
            )
        values["domain"] = values["domain"].rstrip("/")
        if not re.fullmatch(r"https://[A-Za-z0-9](?:[A-Za-z0-9.-]*[A-Za-z0-9])?", values["domain"]):
            raise ValueError("COGNITO_DOMAIN must be an https:// origin without a path")
        if not re.fullmatch(r"[a-z]{2}(?:-[a-z]+)+-\d_[A-Za-z0-9]+", values["user_pool_id"]):
            raise ValueError("COGNITO_USER_POOL_ID must look like us-east-1_AbC123")
        return cls(**values)


def allowed_redirect_uris() -> frozenset[str]:
    raw = os.environ.get("OAUTH_REDIRECT_URIS", "").strip()
    if not raw:
        return frozenset(DEFAULT_REDIRECT_URIS)
    try:
        uris = json.loads(raw)
    except ValueError:
        raise ValueError("OAUTH_REDIRECT_URIS must be a JSON list of https URLs") from None
    if not isinstance(uris, list) or not all(isinstance(u, str) and u.startswith("https://") for u in uris):
        raise ValueError("OAUTH_REDIRECT_URIS must be a JSON list of https URLs")
    return frozenset(uris)


def is_allowed_redirect(uri: str, allowed: frozenset[str]) -> bool:
    if uri in allowed:
        return True
    parts = urlsplit(uri)
    # RFC 8252 §7.3: native clients listen on an arbitrary loopback port.
    return parts.scheme == "http" and parts.hostname in _LOOPBACK_HOSTS and not parts.username


def signed_in_owner() -> str:
    """Owner key for the current request's bearer token; never taken from tool input."""
    token = get_access_token()
    if token is None or not token.subject:
        raise ToolError("Sign in again to use your saved portfolio.")
    return token.subject


def _hash(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


class AuthStore(Protocol):
    """Keys arrive already hashed. `get` and `take` ignore expired records; `take` deletes atomically."""

    def put(self, kind: str, key: str, data: dict[str, Any], expires_at: float | None) -> None: ...

    def get(self, kind: str, key: str) -> dict[str, Any] | None: ...

    def take(self, kind: str, key: str) -> dict[str, Any] | None: ...

    def upsert_user(self, cognito_sub: str, email: str | None) -> str: ...


class PostgresAuthStore:
    def __init__(self, connect: Callable[[], psycopg.Connection]):
        self._connect = connect

    def _one(self, sql: str, params: tuple) -> tuple | None:
        with self._connect() as conn, conn.cursor(row_factory=tuple_row) as cur:
            cur.execute(sql, params)
            return cur.fetchone() if cur.description else None

    def put(self, kind, key, data, expires_at):
        with self._connect() as conn:
            if kind == "pending":
                # Abandoned logins and stale tokens are swept as new logins start.
                conn.execute("DELETE FROM public_mcp_auth.records WHERE expires_at < now() - interval '1 day'")
            conn.execute(
                "INSERT INTO public_mcp_auth.records (kind, key_hash, data, expires_at) "
                "VALUES (%s, %s, %s, to_timestamp(%s)) ON CONFLICT (kind, key_hash) "
                "DO UPDATE SET data = EXCLUDED.data, expires_at = EXCLUDED.expires_at",
                (kind, key, Jsonb(data), expires_at),
            )

    def get(self, kind, key):
        row = self._one(
            "SELECT data FROM public_mcp_auth.records WHERE kind = %s AND key_hash = %s "
            "AND (expires_at IS NULL OR expires_at > now())",
            (kind, key),
        )
        return row[0] if row else None

    def take(self, kind, key):
        row = self._one(
            "DELETE FROM public_mcp_auth.records WHERE kind = %s AND key_hash = %s "
            "RETURNING data, (expires_at IS NULL OR expires_at > now())",
            (kind, key),
        )
        return row[0] if row and row[1] else None

    def upsert_user(self, cognito_sub, email):
        row = self._one(
            "INSERT INTO public_mcp_auth.users (owner, cognito_sub, email) VALUES (%s, %s, %s) "
            "ON CONFLICT (cognito_sub) DO UPDATE SET email = EXCLUDED.email, last_login_at = now() "
            "RETURNING owner",
            ("oauth-" + uuid4().hex, cognito_sub, email),
        )
        return row[0]


def migrate(connect: Callable[[], psycopg.Connection]) -> list[str]:
    """Apply pending SQL files from public_mcp/migrations in one transaction. Returns applied names."""
    migration_files = sorted(
        (f for f in files("public_mcp.migrations").iterdir() if f.name.endswith(".sql")),
        key=lambda f: f.name,
    )
    applied = []
    with connect() as conn, conn.cursor(row_factory=tuple_row) as cur:
        cur.execute("SELECT pg_advisory_xact_lock(hashtext('public_mcp.migrate'))")
        cur.execute("CREATE SCHEMA IF NOT EXISTS public_mcp_auth")
        cur.execute(
            "CREATE TABLE IF NOT EXISTS public_mcp_auth.schema_migrations "
            "(name text PRIMARY KEY, applied_at timestamptz NOT NULL DEFAULT now())"
        )
        cur.execute("SELECT name FROM public_mcp_auth.schema_migrations")
        done = {name for (name,) in cur.fetchall()}
        for f in migration_files:
            if f.name not in done:
                cur.execute(f.read_text())
                cur.execute("INSERT INTO public_mcp_auth.schema_migrations (name) VALUES (%s)", (f.name,))
                applied.append(f.name)
    return applied


class AuthStorageError(RuntimeError):
    """Raised in place of database errors, which can carry owner identifiers and connection details."""


class _UpstreamError(Exception):
    pass


def _id_token_claims(id_token: str) -> dict[str, Any]:
    # The token came straight from Cognito's token endpoint over TLS using our client secret, so
    # OIDC Core §3.1.3.7 allows trusting it without a signature check; the claims are still validated.
    try:
        payload = id_token.split(".")[1]
        return json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
    except (IndexError, ValueError, AttributeError):
        raise _UpstreamError from None


def _page(message: str, status_code: int) -> HTMLResponse:
    body = (
        "<!doctype html><meta charset='utf-8'><meta name='viewport' content='width=device-width'>"
        f"<title>Churning sign-in</title><p>{html.escape(message)}</p>"
    )
    return HTMLResponse(
        body,
        status_code=status_code,
        headers={"Cache-Control": "no-store", "X-Frame-Options": "DENY", "Referrer-Policy": "no-referrer"},
    )


class CognitoOAuthProvider:
    """`OAuthAuthorizationServerProvider` whose login step is delegated to Cognito managed login."""

    def __init__(
        self,
        cognito: CognitoSettings,
        store: AuthStore,
        base_url: str,
        *,
        redirect_uris: frozenset[str] | None = None,
        http_client: Callable[[], httpx.AsyncClient] = httpx.AsyncClient,
    ):
        self.cognito = cognito
        self.store = store
        self.resource = f"{base_url}/mcp"
        self.callback_url = f"{base_url}{CALLBACK_PATH}"
        self.redirect_uris = allowed_redirect_uris() if redirect_uris is None else redirect_uris
        self._http_client = http_client

    async def _store(self, method: str, *args):
        try:
            return await anyio.to_thread.run_sync(getattr(self.store, method), *args)
        except psycopg.Error:
            raise AuthStorageError("Sign-in storage is unavailable") from None

    # Clients

    async def get_client(self, client_id: str) -> OAuthClientInformationFull | None:
        data = await self._store("get", "client", _hash(client_id))
        return OAuthClientInformationFull.model_validate(data) if data else None

    async def register_client(self, client_info: OAuthClientInformationFull) -> None:
        for uri in client_info.redirect_uris or ():
            if not is_allowed_redirect(str(uri), self.redirect_uris):
                raise RegistrationError("invalid_redirect_uri", "This redirect URI is not allowed on this server.")
        data = client_info.model_dump(mode="json", exclude_none=True)
        await self._store("put", "client", _hash(client_info.client_id), data, None)

    # Authorization: send the browser to Cognito, then turn its callback into our own code.

    async def authorize(self, client: OAuthClientInformationFull, params: AuthorizationParams) -> str:
        if params.resource and params.resource.rstrip("/") != self.resource:
            raise AuthorizeError("invalid_target", "Tokens are only issued for this server's /mcp endpoint.")
        pending = {
            "client_id": client.client_id,
            "redirect_uri": str(params.redirect_uri),
            "redirect_uri_provided_explicitly": params.redirect_uri_provided_explicitly,
            "code_challenge": params.code_challenge,
            "state": params.state,
            "scopes": params.scopes or [SCOPE],
        }
        return await self._upstream_login(pending)

    async def _upstream_login(self, pending: dict[str, Any]) -> str:
        """Store a fresh login state and PKCE verifier for `pending`, and return Cognito's login URL."""
        login_state = secrets.token_urlsafe(32)
        verifier = secrets.token_urlsafe(64)
        await self._store(
            "put", "pending", _hash(login_state), pending | {"verifier": verifier}, time.time() + LOGIN_TTL
        )
        challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
        query = urlencode(
            {
                "response_type": "code",
                "client_id": self.cognito.client_id,
                "redirect_uri": self.callback_url,
                "scope": "openid email",
                "state": login_state,
                "code_challenge": challenge,
                "code_challenge_method": "S256",
            }
        )
        return f"{self.cognito.domain}/oauth2/authorize?{query}"

    async def handle_callback(self, request: Request) -> Response:
        login_state = request.query_params.get("state", "")
        try:
            pending = await self._store("take", "pending", _hash(login_state)) if login_state else None
        except AuthStorageError:
            return _page("Sign-in is temporarily unavailable. Please try again later.", 503)
        if pending is None:
            return _page("This sign-in link has expired. Start again from your chat app.", 400)

        def back_to_client(**params: str) -> RedirectResponse:
            uri = construct_redirect_uri(pending["redirect_uri"], state=pending["state"], **params)
            return RedirectResponse(uri, status_code=302, headers={"Cache-Control": "no-store"})

        upstream_code = request.query_params.get("code")
        if _JUST_LINKED in request.query_params.get("error_description", "") and not pending.get("relinked"):
            # The pre-signup trigger linked this Google login to an existing email account, and Cognito fails
            # that first attempt. Retrying once signs in as the linked account; the Google session is still live.
            try:
                url = await self._upstream_login(pending | {"relinked": True})
            except AuthStorageError:
                return back_to_client(error="server_error", error_description="Sign-in could not be completed.")
            return RedirectResponse(url, status_code=302, headers={"Cache-Control": "no-store"})
        if request.query_params.get("error") or not upstream_code:
            return back_to_client(error="access_denied", error_description="Sign-in was cancelled.")
        try:
            claims = await self._exchange_upstream_code(upstream_code, pending["verifier"])
            owner = await self._store("upsert_user", claims["sub"], claims.get("email"))
            code = secrets.token_urlsafe(32)
            expires_at = time.time() + CODE_TTL
            record = {key: pending[key] for key in ("client_id", "redirect_uri", "code_challenge", "scopes")}
            record |= {
                "redirect_uri_provided_explicitly": pending["redirect_uri_provided_explicitly"],
                "subject": owner,
                "expires_at": expires_at,
            }
            await self._store("put", "code", _hash(code), record, expires_at)
        except (_UpstreamError, AuthStorageError):
            return back_to_client(error="server_error", error_description="Sign-in could not be completed.")
        return back_to_client(code=code)

    async def _exchange_upstream_code(self, code: str, verifier: str) -> dict[str, Any]:
        try:
            async with self._http_client() as http:
                response = await http.post(
                    f"{self.cognito.domain}/oauth2/token",
                    data={
                        "grant_type": "authorization_code",
                        "client_id": self.cognito.client_id,
                        "code": code,
                        "redirect_uri": self.callback_url,
                        "code_verifier": verifier,
                    },
                    auth=(self.cognito.client_id, self.cognito.client_secret),
                    timeout=10,
                )
            if response.status_code != 200:
                raise _UpstreamError
            claims = _id_token_claims(response.json()["id_token"])
        except (httpx.HTTPError, ValueError, KeyError, TypeError):
            raise _UpstreamError from None
        if (
            claims.get("iss") != self.cognito.issuer
            or claims.get("aud") != self.cognito.client_id
            or claims.get("token_use") != "id"
            or not isinstance(claims.get("sub"), str)
            or not claims["sub"]
            or not isinstance(claims.get("exp"), int | float)
            or claims["exp"] < time.time()
        ):
            raise _UpstreamError
        return claims

    async def load_authorization_code(
        self, client: OAuthClientInformationFull, authorization_code: str
    ) -> AuthorizationCode | None:
        data = await self._store("get", "code", _hash(authorization_code))
        if not data or data["client_id"] != client.client_id:
            return None
        return AuthorizationCode(code=authorization_code, resource=self.resource, **data)

    async def exchange_authorization_code(
        self, client: OAuthClientInformationFull, authorization_code: AuthorizationCode
    ) -> OAuthToken:
        if not await self._store("take", "code", _hash(authorization_code.code)):
            raise TokenError("invalid_grant", "Authorization code was already used.")
        return await self._issue(client.client_id, authorization_code.scopes, authorization_code.subject)

    # Tokens

    async def _issue(self, client_id: str, scopes: list[str], subject: str | None) -> OAuthToken:
        if not subject:
            raise TokenError("invalid_grant", "Grant has no signed-in user.")
        access, refresh = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
        now = int(time.time())
        base = {"client_id": client_id, "scopes": scopes, "subject": subject}
        access_data = base | {"expires_at": now + ACCESS_TTL, "pair": _hash(refresh)}
        refresh_data = base | {"expires_at": now + REFRESH_TTL, "pair": _hash(access)}
        await self._store("put", "access", _hash(access), access_data, now + ACCESS_TTL)
        await self._store("put", "refresh", _hash(refresh), refresh_data, now + REFRESH_TTL)
        return OAuthToken(
            access_token=access,
            token_type="Bearer",
            expires_in=ACCESS_TTL,
            refresh_token=refresh,
            scope=" ".join(scopes),
        )

    async def load_refresh_token(self, client: OAuthClientInformationFull, refresh_token: str) -> RefreshToken | None:
        data = await self._store("get", "refresh", _hash(refresh_token))
        if not data or data["client_id"] != client.client_id:
            return None
        return RefreshToken(
            token=refresh_token,
            client_id=data["client_id"],
            scopes=data["scopes"],
            expires_at=data["expires_at"],
            resource=self.resource,
            subject=data["subject"],
        )

    async def exchange_refresh_token(
        self, client: OAuthClientInformationFull, refresh_token: RefreshToken, scopes: list[str]
    ) -> OAuthToken:
        # Rotation: each refresh token works once, and retires the access token issued with it.
        taken = await self._store("take", "refresh", _hash(refresh_token.token))
        if not taken:
            raise TokenError("invalid_grant", "Refresh token was already used.")
        await self._store("take", "access", taken["pair"])
        return await self._issue(client.client_id, scopes or refresh_token.scopes, refresh_token.subject)

    async def load_access_token(self, token: str) -> AccessToken | None:
        data = await self._store("get", "access", _hash(token))
        if not data or data["expires_at"] < time.time():
            return None
        return AccessToken(
            token=token,
            client_id=data["client_id"],
            scopes=data["scopes"],
            expires_at=data["expires_at"],
            resource=self.resource,
            subject=data["subject"],
        )

    async def revoke_token(self, token: AccessToken | RefreshToken) -> None:
        kind, other = ("access", "refresh") if isinstance(token, AccessToken) else ("refresh", "access")
        taken = await self._store("take", kind, _hash(token.token))
        if taken:
            await self._store("take", other, taken["pair"])

    async def exchange_identity_assertion(self, client, params) -> OAuthToken:
        raise TokenError("unsupported_grant_type", "Identity assertions are not supported.")
