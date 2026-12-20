# 02 HTTP surface

## Routes

Routes are matched in this order; the first match wins.

| Path | Methods | Auth | Purpose |
|---|---|---|---|
| `/health` | GET | none | Liveness. Always `200 {"status": "ok"}`. Exempt from rate limits. |
| `/ready` | GET | none | Readiness: `200 {"status": "ready"}` or `503 {"status": "unavailable"}`. |
| `/digest/unsubscribe` | GET, POST | token | See [06-digest.md](06-digest.md). |
| `/<secret>/mcp` | MCP | secret in path | One registry per configured secret link. |
| `/.well-known/oauth-authorization-server`, `/.well-known/oauth-protected-resource…` | GET, OPTIONS | none | Metadata, replacing the SDK's copies. |
| `/mcp`, `/authorize`, `/token`, `/register`, `/revoke`, `/oauth/callback` | per SDK | OAuth | The signed-in app, mounted last at `""`. |

## Requirements

| ID | Requirement | Verified by |
|---|---|---|
| HTTP-001 | Each secret link MUST be served by its own MCP registry whose owner is fixed at startup; one link's tools MUST NOT be reachable from another link's path. | `test_server.py` |
| HTTP-002 | Secret-link mounts MUST precede the signed-in mount, so a secret path is never handled by the OAuth app. | `test_server.py` |
| HTTP-003 | The custom metadata routes MUST precede the signed-in mount so they shadow the SDK's metadata. | `test_oauth.py` |
| HTTP-004 | MCP apps MUST run in stateless Streamable HTTP mode with JSON responses. | `test_server.py` |
| HTTP-005 | DNS-rebinding protection MUST be on. Allowed `Host`: `FUNNEL_HOST`, `FUNNEL_HOST:443`, `127.0.0.1:$PORT`, `localhost:$PORT`. Allowed `Origin`: `https://FUNNEL_HOST`, `http://localhost:$PORT`, `http://127.0.0.1:$PORT`. Other values MUST be rejected. | `test_server.py` |
| HTTP-006 | `/health` MUST NOT touch the database and MUST NOT be rate limited. | `test_server.py`, `test_limits.py` |
| HTTP-007 | `/ready` MUST run at most one `SELECT 1` per 5 seconds (`READY_CACHE_SECONDS`), off the event loop, and reuse the cached result in between. It MUST send `Cache-Control: no-store` and MUST be rate limited like other routes. | `test_server.py` |
| HTTP-008 | A failed readiness check MUST log a fixed message without the exception text. | `test_server.py` |
| HTTP-009 | Middleware order MUST be: `HttpRateLimits` outermost, then `AuthorizeRejectionLog` (only when OAuth is on). Floods are refused before routing, auth, or database work. | `test_limits.py` |
| HTTP-010 | On startup the lifespan MUST enter every child app's lifespan and publish the registered-client count (OAuth only). On shutdown it MUST close the auth store and all shared pools. | `test_oauth.py` |
| HTTP-011 | MCP `server/discover` and `tools/list` MUST advertise a 5-minute private cache hint; `prompts/list` a 5-minute public hint. | `test_server.py` |
| HTTP-012 | The server MUST identify as name `Churning`, title `Churning Rewards & Portfolio`, with the installed package version (fallback `0.1.0`). | `test_server.py` |
