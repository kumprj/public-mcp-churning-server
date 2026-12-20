"""OAuth sign-in for the shared /mcp endpoint.

Chat apps need dynamic client registration, which Cognito does not offer, so this server is the MCP
authorization server and hands the login itself to an Amazon Cognito user pool (email/password plus
Google federated into the pool). Tokens issued here are opaque; only their SHA-256 hashes are stored.
"""

import base64
import hashlib
import html
import json
import logging
import os
import re
import secrets
import time
from collections import OrderedDict
from collections.abc import Callable
from dataclasses import dataclass
from importlib.resources import files
from typing import Any, Protocol
from urllib.parse import parse_qs, urlencode, urlsplit
from uuid import uuid4

import anyio.to_thread
import httpx
import psycopg
from mcp.server.auth.handlers.metadata import MetadataHandler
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
from mcp.server.auth.routes import build_metadata, cors_middleware, create_protected_resource_routes
from mcp.server.auth.settings import AuthSettings
from mcp.server.mcpserver.exceptions import ToolError
from mcp.shared.auth import OAuthClientInformationFull, OAuthToken
from psycopg.rows import tuple_row
from psycopg.types.json import Jsonb
from pydantic import AnyUrl, ValidationError
from starlette.requests import Request
from starlette.responses import HTMLResponse, RedirectResponse, Response
from starlette.routing import Route
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from public_mcp.db_pool import ConnectionPool

SCOPE = "churning"
CALLBACK_PATH = "/oauth/callback"
ACCESS_TTL = 60 * 60
REFRESH_TTL = 30 * 24 * 60 * 60
CODE_TTL = 5 * 60
LOGIN_TTL = 10 * 60
# Ceilings on rows that unauthenticated requests can create, on top of the per-IP rate limits.
log = logging.getLogger("public_mcp.auth")

MAX_REGISTERED_CLIENTS = 5_000
MAX_PENDING_LOGINS = 2_000
# Registered clients expire after this long unused, so abandoned registrations stop counting toward the ceiling.
# Longer than REFRESH_TTL: a client with a live refresh token uses it (and is touched) at least hourly.
CLIENT_IDLE_TTL = 90 * 24 * 60 * 60
CLIENT_TOUCH_INTERVAL = 24 * 60 * 60
# Validated access tokens are reused briefly, so each MCP request doesn't query Postgres. Revocation and refresh in
# this process evict immediately; a token deleted by another process or an admin script stops working within this.
ACCESS_CACHE_TTL = 30
ACCESS_CACHE_MAX = 10_000
CLIENT_METADATA_CACHE_MAX = 256
# Ceiling checks reuse a row count for this long instead of counting on every registration and sign-in. Writes in
# this process adjust it at once; the other server process's writes show up within this window. The per-IP and
# global rate limits bound how far either process can overshoot a ceiling in that time.
CEILING_COUNT_TTL = 60

# Dynamic registration is open, so redirect URIs are allowlisted: an authorization code can only
# ever be delivered to a known chat app or to a loopback address on the user's own machine. An entry ending in
# "*" matches that prefix followed by letters, digits, "_" or "-" only. Google's connector docs tell servers to
# allowlist oauth-redirect.googleusercontent.com/r/* and /a/* for Gemini; Google's redirector then routes the code
# back to the registered app. Gemini in the browser also uses sandbox and test redirector hosts.
DEFAULT_REDIRECT_URIS = (
    "https://claude.ai/api/mcp/auth_callback",
    "https://claude.com/api/mcp/auth_callback",
    "https://chatgpt.com/connector_platform_oauth_redirect",
    "https://chatgpt.com/connector/oauth/*",
    "https://www.perplexity.ai/rest/connections/oauth_callback",
    "https://enterprise.perplexity.ai/rest/connections/oauth_callback",
    "https://oauth-redirect.googleusercontent.com/r/*",  # Gemini
    "https://oauth-redirect.googleusercontent.com/a/*",  # Gemini
    "https://oauth-redirect-sandbox.googleusercontent.com/r/*",  # Gemini (browser)
    "https://oauth-redirect-sandbox.googleusercontent.com/a/*",  # Gemini (browser)
    "https://oauth-redirect-test.googleusercontent.com/r/*",  # Gemini (browser)
    "https://oauth-redirect-test.googleusercontent.com/a/*",  # Gemini (browser)
    "https://agent.meta.ai/api/hatch/oauth/callback",  # Meta AI (Muse)
    "https://antigravity.google/oauth-callback",  # Antigravity
)
_WILDCARD_TAIL = re.compile(r"[A-Za-z0-9_-]{1,200}")
_LOOPBACK_HOSTS = {"localhost", "127.0.0.1", "::1"}

# Client ID Metadata Documents (Claude's "published identity"): a client_id that is an https URL names a JSON
# document describing the client. Only these hosts are fetched, so the lookup can't be aimed at arbitrary servers.
DEFAULT_CLIENT_METADATA_HOSTS = ("claude.ai", "claude.com", "antigravity.google")
CLIENT_METADATA_MAX_BYTES = 16 * 1024
CLIENT_METADATA_TTL = 60 * 60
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
    if any(u.endswith("*") and len(urlsplit(u[:-1]).path) < 2 for u in uris):
        raise ValueError("OAUTH_REDIRECT_URIS wildcards must follow a host and path, like https://host/path-*")
    return frozenset(uris)


def is_allowed_redirect(uri: str, allowed: frozenset[str]) -> bool:
    if uri in allowed:
        return True
    for entry in allowed:
        if entry.endswith("*") and uri.startswith(entry[:-1]) and _WILDCARD_TAIL.fullmatch(uri[len(entry) - 1 :]):
            return True
    parts = urlsplit(uri)
    # RFC 8252 §7.3: native clients listen on an arbitrary loopback port.
    return parts.scheme == "http" and parts.hostname in _LOOPBACK_HOSTS and not parts.username and not parts.password


def client_metadata_hosts() -> frozenset[str]:
    raw = os.environ.get("OAUTH_CLIENT_METADATA_HOSTS", "").strip()
    if not raw:
        return frozenset(DEFAULT_CLIENT_METADATA_HOSTS)
    try:
        hosts = json.loads(raw)
    except ValueError:
        raise ValueError("OAUTH_CLIENT_METADATA_HOSTS must be a JSON list of hostnames") from None
    if not isinstance(hosts, list) or not all(isinstance(h, str) and re.fullmatch(r"[a-z0-9.-]+", h) for h in hosts):
        raise ValueError("OAUTH_CLIENT_METADATA_HOSTS must be a JSON list of lowercase hostnames")
    return frozenset(hosts)


def metadata_routes(settings: AuthSettings, resource_name: str) -> list[Route]:
    """Authorization server and protected resource metadata, replacing the SDK's copies.

    The authorization server document adds Client ID Metadata Document support: Claude only offers its published
    identity when both the flag and the public-client "none" method appear. The protected resource document adds
    resource_name (RFC 9728), a display name clients can use instead of deriving one from the hostname.
    """
    metadata = build_metadata(
        settings.issuer_url,
        settings.service_documentation_url,
        settings.client_registration_options,
        settings.revocation_options,
    )
    metadata.client_id_metadata_document_supported = True
    metadata.token_endpoint_auth_methods_supported = ["none", *(metadata.token_endpoint_auth_methods_supported or [])]
    resource = create_protected_resource_routes(
        resource_url=settings.resource_server_url,
        authorization_servers=[settings.issuer_url],
        scopes_supported=settings.required_scopes,
        resource_name=resource_name,
    )
    return [
        Route(
            "/.well-known/oauth-authorization-server",
            endpoint=cors_middleware(MetadataHandler(metadata).handle, ["GET", "OPTIONS"]),
            methods=["GET", "OPTIONS"],
        ),
        *resource,
    ]


class _PublishedClient(OAuthClientInformationFull):
    """A client described by its metadata document. Loopback redirects match on any port (RFC 8252 §7.3)."""

    def validate_redirect_uri(self, redirect_uri: AnyUrl | None) -> AnyUrl:
        if redirect_uri is not None:
            asked = urlsplit(str(redirect_uri))
            if asked.scheme == "http" and asked.hostname in _LOOPBACK_HOSTS:
                for uri in self.redirect_uris or ():
                    listed = urlsplit(str(uri))
                    if (listed.scheme, listed.hostname, listed.path, listed.query) == (
                        asked.scheme,
                        asked.hostname,
                        asked.path,
                        asked.query,
                    ):
                        return redirect_uri
        return super().validate_redirect_uri(redirect_uri)


def _metadata_url_ok(url: str, hosts: frozenset[str]) -> bool:
    try:
        parts = urlsplit(url)
        port = parts.port
    except ValueError:
        return False
    segments = parts.path.split("/")
    return (
        parts.scheme == "https"
        and parts.hostname in hosts
        and port in (None, 443)
        and not parts.username
        and not parts.password
        and not parts.fragment
        and parts.path not in ("", "/")
        and "." not in segments
        and ".." not in segments
    )


def _cache_seconds(cache_control: str) -> int:
    directives = [d.strip().lower() for d in cache_control.split(",")]
    if "no-store" in directives or "no-cache" in directives:
        return 0
    for directive in directives:
        if directive.startswith("max-age="):
            try:
                return max(60, min(int(directive[8:]), 24 * 60 * 60))
            except ValueError:
                break
    return CLIENT_METADATA_TTL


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

    def count(self, kind: str) -> int: ...

    def upsert_user(self, cognito_sub: str, email: str | None) -> tuple[str, bool]:
        """Returns (owner, disabled)."""
        ...


class PostgresAuthStore:
    def __init__(self, connect: Callable[[], psycopg.Connection] | ConnectionPool):
        self._pool = connect if isinstance(connect, ConnectionPool) else ConnectionPool(connect)

    def close(self) -> None:
        self._pool.close()

    def _one(self, sql: str, params: tuple) -> tuple | None:
        with self._pool.connection() as conn, conn.cursor(row_factory=tuple_row) as cur:
            cur.execute(sql, params)
            return cur.fetchone() if cur.description else None

    def put(self, kind, key, data, expires_at):
        with self._pool.connection() as conn:
            if kind in ("pending", "client"):
                # Abandoned logins, idle clients, and stale tokens are swept as new logins and registrations start.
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

    def count(self, kind):
        row = self._one(
            "SELECT count(*) FROM public_mcp_auth.records "
            "WHERE kind = %s AND (expires_at IS NULL OR expires_at > now())",
            (kind,),
        )
        return row[0]

    def upsert_user(self, cognito_sub, email):
        row = self._one(
            "INSERT INTO public_mcp_auth.users (owner, cognito_sub, email) VALUES (%s, %s, %s) "
            "ON CONFLICT (cognito_sub) DO UPDATE SET email = EXCLUDED.email, last_login_at = now() "
            "RETURNING owner, disabled_at IS NOT NULL",
            ("oauth-" + uuid4().hex, cognito_sub, email),
        )
        return row[0], row[1]


def migrate(connect: Callable[[], psycopg.Connection]) -> list[str]:
    """Apply pending SQL files from public_mcp/migrations in one transaction. Returns applied names."""
    migration_files = sorted(
        (f for f in files("public_mcp.migrations").iterdir() if f.name.endswith(".sql")),
        key=lambda f: f.name,
    )
    applied = []
    with connect() as conn, conn.cursor(row_factory=tuple_row) as cur:
        cur.execute("SELECT pg_advisory_xact_lock(hashtext('public_mcp.migrate'))")
        # Skip CREATE when the schema exists, so a least-privilege role that owns it can migrate without
        # needing CREATE on the database.
        cur.execute("SELECT 1 FROM pg_namespace WHERE nspname = 'public_mcp_auth'")
        if not cur.fetchone():
            cur.execute("CREATE SCHEMA public_mcp_auth")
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
        metadata_hosts: frozenset[str] | None = None,
        client_count_publisher: Callable[[int], None] | None = None,
    ):
        self.cognito = cognito
        self.store = store
        self.resource = f"{base_url}/mcp"
        self.callback_url = f"{base_url}{CALLBACK_PATH}"
        self.redirect_uris = allowed_redirect_uris() if redirect_uris is None else redirect_uris
        self._http_client = http_client
        self.metadata_hosts = client_metadata_hosts() if metadata_hosts is None else metadata_hosts
        self._metadata_cache: OrderedDict[str, tuple[float, OAuthClientInformationFull | None]] = OrderedDict()
        self._access_cache: OrderedDict[str, tuple[float, dict[str, Any]]] = OrderedDict()
        self._ceiling_counts: dict[str, tuple[float, int]] = {}
        self.client_count_publisher = client_count_publisher

    async def publish_client_count(self) -> None:
        """Best effort: a database that isn't ready yet must not stop startup or a registration."""
        if self.client_count_publisher is None:
            return
        try:
            count = await self._ceiling_count("client")
        except AuthStorageError:
            log.warning("Could not count registered clients; skipping the CloudWatch update")
            return
        await anyio.to_thread.run_sync(self.client_count_publisher, count)

    async def _ceiling_count(self, kind: str) -> int:
        """Unexpired `kind` records, from the cache when it is under CEILING_COUNT_TTL old."""
        cached = self._ceiling_counts.get(kind)
        now = time.monotonic()
        if cached is None or now - cached[0] >= CEILING_COUNT_TTL:
            count = await self._store("count", kind)
            self._ceiling_counts[kind] = (now, count)
            return count
        return cached[1]

    def _adjust_ceiling_count(self, kind: str, delta: int) -> None:
        if kind in self._ceiling_counts:
            fetched_at, count = self._ceiling_counts[kind]
            self._ceiling_counts[kind] = (fetched_at, max(0, count + delta))

    async def _store(self, method: str, *args):
        try:
            return await anyio.to_thread.run_sync(getattr(self.store, method), *args)
        except psycopg.Error:
            raise AuthStorageError("Sign-in storage is unavailable") from None

    # Clients

    async def get_client(self, client_id: str) -> OAuthClientInformationFull | None:
        if client_id.startswith("https://"):
            return await self._published_client(client_id)
        key = _hash(client_id)
        data = await self._store("get", "client", key)
        if not data:
            return None
        touched = data.pop("touched_at", 0)
        now = time.time()
        if touched < now - CLIENT_TOUCH_INTERVAL:
            # Sliding expiry, written at most daily: clients in use never expire.
            await self._store("put", "client", key, data | {"touched_at": now}, now + CLIENT_IDLE_TTL)
        return OAuthClientInformationFull.model_validate(data)

    async def _published_client(self, url: str) -> OAuthClientInformationFull | None:
        cached = self._metadata_cache.get(url)
        if cached and cached[0] > time.time():
            self._metadata_cache.move_to_end(url)
            return cached[1]
        if not _metadata_url_ok(url, self.metadata_hosts):
            return None
        client, ttl = None, 60  # failures are cached briefly so a bad client can't make us refetch in a loop
        try:
            async with self._http_client() as http:
                async with http.stream(
                    "GET", url, headers={"Accept": "application/json"}, timeout=5, follow_redirects=False
                ) as response:
                    body = b""
                    if response.status_code == 200:
                        async for chunk in response.aiter_bytes():
                            body += chunk
                            if len(body) > CLIENT_METADATA_MAX_BYTES:
                                body = b""
                                break
                    cache_control = response.headers.get("cache-control", "")
            if body:
                client = self._client_from_document(url, json.loads(body))
                if client:
                    ttl = _cache_seconds(cache_control)
        except (httpx.HTTPError, ValueError):
            client = None
        if ttl:
            self._metadata_cache.pop(url, None)
            self._metadata_cache[url] = (time.time() + ttl, client)
            while len(self._metadata_cache) > CLIENT_METADATA_CACHE_MAX:
                self._metadata_cache.popitem(last=False)
        return client

    def _client_from_document(self, url: str, document: Any) -> OAuthClientInformationFull | None:
        if not isinstance(document, dict) or document.get("client_id") != url:
            return None
        # Public clients only: a metadata document can't carry a shared secret.
        if document.get("token_endpoint_auth_method", "none") != "none" or "client_secret" in document:
            return None
        redirects = [
            uri
            for uri in document.get("redirect_uris") or []
            if isinstance(uri, str) and is_allowed_redirect(uri, self.redirect_uris)
        ]
        grant_types = document.get("grant_types") or ["authorization_code", "refresh_token"]
        if not redirects or not isinstance(grant_types, list) or "authorization_code" not in grant_types:
            return None
        name = document.get("client_name")
        try:
            return _PublishedClient(
                client_id=url,
                client_name=name if isinstance(name, str) else None,
                redirect_uris=redirects,
                grant_types=[g for g in grant_types if g in ("authorization_code", "refresh_token")],
                response_types=["code"],
                token_endpoint_auth_method="none",
                scope=SCOPE,
            )
        except ValidationError:
            return None

    async def register_client(self, client_info: OAuthClientInformationFull) -> None:
        for uri in client_info.redirect_uris or ():
            if not is_allowed_redirect(str(uri), self.redirect_uris):
                # Redirect URIs are public client metadata, not secrets; logging the refused one is how a new chat
                # app's callback gets onto the allowlist. Query and fragment are dropped.
                parts = urlsplit(str(uri))
                log.warning(
                    "Refused client registration %r: redirect URI %s://%s%s not allowlisted",
                    (client_info.client_name or "")[:80],
                    parts.scheme,
                    parts.netloc[:100],
                    parts.path[:200],
                )
                raise RegistrationError("invalid_redirect_uri", "This redirect URI is not allowed on this server.")
        if await self._ceiling_count("client") >= MAX_REGISTERED_CLIENTS:
            raise RegistrationError(
                "invalid_client_metadata",
                "Connector registration is full. The maintainer has been alerted and will resolve the issue. "
                "Please try again in 24 hours.",
            )
        now = time.time()
        data = client_info.model_dump(mode="json", exclude_none=True) | {"touched_at": now}
        await self._store("put", "client", _hash(client_info.client_id), data, now + CLIENT_IDLE_TTL)
        self._adjust_ceiling_count("client", 1)
        await self.publish_client_count()

    # Authorization: send the browser to Cognito, then turn its callback into our own code.

    async def authorize(self, client: OAuthClientInformationFull, params: AuthorizationParams) -> str:
        if params.resource and params.resource.rstrip("/") != self.resource:
            raise AuthorizeError("invalid_target", "Tokens are only issued for this server's /mcp endpoint.")
        if await self._ceiling_count("pending") >= MAX_PENDING_LOGINS:
            raise AuthorizeError("temporarily_unavailable", "Sign-in is busy right now. Try again in a few minutes.")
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
        self._adjust_ceiling_count("pending", 1)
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
        self._adjust_ceiling_count("pending", -1)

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
            owner, disabled = await self._store("upsert_user", claims["sub"], claims.get("email"))
            if disabled:
                return back_to_client(error="access_denied", error_description="This account has been disabled.")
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
        self._access_cache.pop(taken["pair"], None)
        await self._store("take", "access", taken["pair"])
        return await self._issue(client.client_id, scopes or refresh_token.scopes, refresh_token.subject)

    async def load_access_token(self, token: str) -> AccessToken | None:
        key, now = _hash(token), time.time()
        cached = self._access_cache.get(key)
        if cached and cached[0] > now:
            data = cached[1]
        else:
            data = await self._store("get", "access", key)
            if data:
                self._access_cache.pop(key, None)
                self._access_cache[key] = (now + ACCESS_CACHE_TTL, data)
                while len(self._access_cache) > ACCESS_CACHE_MAX:
                    self._access_cache.popitem(last=False)
            else:
                self._access_cache.pop(key, None)
        if not data or data["expires_at"] < now:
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
        key = _hash(token.token)
        self._access_cache.pop(key, None)
        taken = await self._store("take", kind, key)
        if taken:
            self._access_cache.pop(taken["pair"], None)
            await self._store("take", other, taken["pair"])

    async def exchange_identity_assertion(self, client, params) -> OAuthToken:
        raise TokenError("unsupported_grant_type", "Identity assertions are not supported.")


def _public_url(value: str) -> str:
    """scheme://host/path of a URL, dropping query and fragment, which could carry something sensitive."""
    parts = urlsplit(value)
    return f"{parts.scheme}://{parts.netloc}{parts.path}" if parts.scheme else repr(value[:100])


class AuthorizeRejectionLog:
    """ASGI middleware logging each refused /authorize request with the OAuth error and what was asked for.

    The SDK answers bad scopes, resources, redirects, and unknown clients with an error redirect (or a 400) and logs
    nothing, which leaves a chat app's "couldn't connect" undiagnosable. Logged fields are public request metadata:
    the redirect and resource without their query, the scope, and the client ID; never state, PKCE values, or codes.
    """

    def __init__(self, app: ASGIApp):
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or scope["path"] != "/authorize":
            await self.app(scope, receive, send)
            return
        response: dict[str, Any] = {"status": 0, "location": "", "body": b""}

        async def capture(message: Message) -> None:
            if message["type"] == "http.response.start":
                response["status"] = message["status"]
                headers = dict(message.get("headers") or [])
                response["location"] = headers.get(b"location", b"").decode("latin-1")
            elif message["type"] == "http.response.body" and response["status"] >= 400:
                response["body"] += message.get("body", b"")[:2000]
            await send(message)

        await self.app(scope, receive, capture)
        error, description = self._error(response)
        if error:
            query = parse_qs(scope.get("query_string", b"").decode("latin-1"))

            def first(key: str) -> str:
                return (query.get(key) or [""])[0]

            log.warning(
                "Refused authorization (%s): %s; client_id=%r redirect_uri=%s resource=%s scope=%r "
                "response_type=%r code_challenge_method=%r method=%s",
                error,
                description,
                first("client_id")[:200],
                _public_url(first("redirect_uri")) if first("redirect_uri") else "-",
                _public_url(first("resource")) if first("resource") else "-",
                first("scope")[:200],
                first("response_type")[:50],
                first("code_challenge_method")[:20],
                scope.get("method"),
            )

    @staticmethod
    def _error(response: dict[str, Any]) -> tuple[str, str]:
        """The OAuth error and description from an error redirect or an error body; empty when it succeeded."""
        if response["status"] in (302, 303, 307) and response["location"]:
            params = parse_qs(urlsplit(response["location"]).query)
            if "error" in params:
                return params["error"][0][:100], params.get("error_description", [""])[0][:300]
            return "", ""
        if response["status"] >= 400:
            try:
                body = json.loads(response["body"] or b"{}")
            except ValueError:
                body = {}
            body = body if isinstance(body, dict) else {}
            return str(body.get("error") or f"http_{response['status']}")[:100], str(
                body.get("error_description") or ""
            )[:300]
        return "", ""
