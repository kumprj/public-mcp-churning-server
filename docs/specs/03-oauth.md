# 03 OAuth sign-in

The server is the MCP authorization server for `https://<host>/mcp` (chat apps need dynamic client
registration, which Cognito lacks) and delegates the login step to a Cognito user pool with email/password and
federated Google. Implemented by `auth.CognitoOAuthProvider`.

## Constants

| Name | Value |
|---|---|
| Scope | `churning` |
| Access token TTL | 1 hour |
| Refresh token TTL | 30 days |
| Authorization code TTL | 5 minutes |
| Pending login TTL | 10 minutes |
| Client idle TTL / touch interval | 90 days / 24 hours |
| Access-token cache | 30 seconds, 10,000 entries |
| Ceilings | 5,000 registered clients, 2,000 pending logins |
| Client metadata document | ≤ 16 KiB, 5 s timeout, cached 60 s-24 h (default 1 h), 256 entries |

## Metadata

| ID | Requirement | Verified by |
|---|---|---|
| AUTH-001 | Authorization server metadata MUST set `client_id_metadata_document_supported: true` and list `none` first in `token_endpoint_auth_methods_supported` (Claude offers its published identity only then). | `test_oauth.py` |
| AUTH-002 | Protected resource metadata MUST name the resource `https://<host>/mcp`, the issuer `https://<host>`, scope `churning`, and `resource_name: "Churning"` (RFC 9728). | `test_oauth.py` |
| AUTH-003 | The token audience MUST be validated: tokens are issued and accepted only for `https://<host>/mcp`. | `test_oauth.py` |

## Client registration

| ID | Requirement | Verified by |
|---|---|---|
| AUTH-010 | Dynamic registration MUST accept a client only if every redirect URI is allowlisted: an exact entry, a wildcard entry (`prefix*` followed by 1-200 of `[A-Za-z0-9_-]`), or an `http` loopback URI (`localhost`, `127.0.0.1`, `::1`) on any port without userinfo (RFC 8252 §7.3). | `test_oauth.py` |
| AUTH-011 | A refused registration MUST return `invalid_redirect_uri` and log the client name (≤80 chars) and the refused URI's scheme, host, and path only. | `test_oauth.py` |
| AUTH-012 | Registration MUST fail with `invalid_client_metadata` once 5,000 unexpired clients exist. | `test_oauth.py` |
| AUTH-013 | A client record MUST expire 90 days after last use. Use MUST slide the expiry forward, writing at most once per 24 hours. | `test_oauth.py` |
| AUTH-014 | Each successful registration MUST republish the registered-client count (best effort). | `test_oauth.py`, `test_metrics.py` |
| AUTH-015 | Client records MUST be keyed by SHA-256 of the client ID. | `test_oauth.py` |
| AUTH-016 | Ceiling checks (AUTH-012, AUTH-031) and the published client count MUST reuse a per-process row count for up to 60 s (`CEILING_COUNT_TTL`), adjusted at once by this process's registrations, new logins, and consumed logins. | `test_oauth.py` |

## Client ID Metadata Documents

| ID | Requirement | Verified by |
|---|---|---|
| AUTH-020 | A `client_id` starting `https://` MUST be resolved as a metadata document, fetched only when: host is in `OAUTH_CLIENT_METADATA_HOSTS`, port is 443 or absent, no userinfo, no fragment, a non-root path, and no `.` or `..` segments. | `test_oauth.py` |
| AUTH-021 | The fetch MUST NOT follow redirects, MUST time out at 5 s, and MUST discard bodies over 16 KiB. | `test_oauth.py` |
| AUTH-022 | A document MUST be rejected unless its `client_id` equals the URL, it is a public client (`token_endpoint_auth_method` absent or `none`, no `client_secret`), it has ≥1 allowlisted redirect URI, and its grant types include `authorization_code`. Non-allowlisted redirect URIs are dropped. | `test_oauth.py` |
| AUTH-023 | Successes MUST be cached per `Cache-Control` (`no-store`/`no-cache` = not cached; `max-age` clamped to 60 s-24 h; default 1 h). Failures MUST be cached 60 s. | `test_oauth.py` |
| AUTH-024 | A published client's loopback redirect MUST match a listed loopback redirect on scheme, host, path, and query, ignoring the port. | `test_oauth.py` |

## Authorization and login

| ID | Requirement | Verified by |
|---|---|---|
| AUTH-030 | `/authorize` MUST refuse a `resource` other than `https://<host>/mcp` with `invalid_target`. | `test_oauth.py` |
| AUTH-031 | `/authorize` MUST return `temporarily_unavailable` once 2,000 unexpired pending logins exist. | `test_oauth.py` |
| AUTH-032 | Each login MUST store a fresh random state (32 bytes) and PKCE verifier (64 bytes), keyed by the state's hash, and redirect to Cognito `/oauth2/authorize` with `scope=openid email`, S256 challenge, and callback `https://<host>/oauth/callback`. | `test_oauth.py` |
| AUTH-033 | The callback MUST consume the pending login atomically (one use). A missing or expired state MUST render a 400 page; storage failure a 503 page. | `test_oauth.py` |
| AUTH-034 | If Cognito reports `Already found an entry for username` (first Google login after account linking), the callback MUST restart the login once with a new state, marking it `relinked`; a second such error is treated as a normal failure. | `test_oauth.py` |
| AUTH-035 | A Cognito `error` or missing code MUST redirect to the client with `access_denied`. Upstream or storage failures MUST redirect with `server_error`. Redirects carry the client's original `state` and `Cache-Control: no-store`. | `test_oauth.py` |
| AUTH-036 | The upstream code exchange MUST authenticate with the Cognito client secret, send the PKCE verifier, and validate the ID token claims: `iss` = pool issuer, `aud` = client ID, `token_use` = `id`, non-empty string `sub`, numeric unexpired `exp`. Signature verification is skipped per OIDC Core §3.1.3.7 (direct TLS response). | `test_oauth.py` |
| AUTH-037 | The callback MUST upsert the user by Cognito `sub`, creating owner `oauth-<uuid4 hex>` on first login and updating `email` and `last_login_at` afterwards. The owner MUST NOT be derived from the email or `sub`. | `test_oauth.py` |
| AUTH-038 | A disabled user MUST be redirected with `access_denied` ("This account has been disabled.") and receive no code. | `test_oauth.py` |
| AUTH-039 | The issued authorization code MUST be random (32 bytes), stored hashed for 5 minutes, and bound to the client ID, redirect URI, PKCE challenge, scopes, and owner. | `test_oauth.py` |
| AUTH-040 | HTML pages from the callback MUST escape their message and send `no-store`, `X-Frame-Options: DENY`, and `Referrer-Policy: no-referrer`. | `test_oauth.py` |

## Tokens

| ID | Requirement | Verified by |
|---|---|---|
| AUTH-050 | An authorization code MUST load only for the client it was issued to, and MUST be exchangeable once (`invalid_grant` on reuse). | `test_oauth.py` |
| AUTH-051 | Token issue MUST create an opaque access token (1 h) and refresh token (30 d), stored only as SHA-256 hashes, each recording its pair's hash. A grant without a subject MUST fail with `invalid_grant`. | `test_oauth.py` |
| AUTH-052 | Refresh MUST rotate: the refresh token works once, and using it deletes the paired access token (store and cache) before issuing a new pair. Reuse returns `invalid_grant`. | `test_oauth.py` |
| AUTH-053 | A refresh token MUST load only for the client it was issued to. | `test_oauth.py` |
| AUTH-054 | Access-token validation MAY use a 30 s in-process cache. Revocation and refresh in this process MUST evict immediately; deletion elsewhere takes effect within 30 s. | `test_oauth.py` |
| AUTH-055 | Revoking either token MUST delete it and its pair. | `test_oauth.py` |
| AUTH-056 | Identity-assertion grants MUST be refused with `unsupported_grant_type`. | `test_oauth.py` |
| AUTH-057 | The owner for a signed-in tool call MUST come from the request's validated access token subject (`signed_in_owner`); with no token or subject the tool MUST fail with "Sign in again to use your saved portfolio." | `test_server.py` |

## Storage and diagnostics

| ID | Requirement | Verified by |
|---|---|---|
| AUTH-060 | `get` and `take` MUST ignore expired records; `take` MUST delete atomically. | `test_oauth.py` |
| AUTH-061 | Starting a login or registering a client MUST sweep records expired more than one day ago. | `test_oauth.py` |
| AUTH-062 | Database errors in the provider MUST surface as `AuthStorageError` with a generic message. | `test_oauth.py` |
| AUTH-063 | `AuthorizeRejectionLog` MUST log each refused `/authorize` (error redirect or ≥400 body) with the OAuth error, description, client ID, redirect URI and resource without query/fragment, scope, response type, PKCE method, and HTTP method, and MUST NOT log `state`, PKCE values, or codes. | `test_oauth.py` |

## Open questions

- Disabling a user revokes tokens through `scripts/user-access.sh`; a still-cached access token keeps working for
  up to 30 s in the running process (accepted by AUTH-054).
