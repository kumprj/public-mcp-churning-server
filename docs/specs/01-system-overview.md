# 01 System overview

## Purpose

Expose credit card rewards research and a per-person card portfolio to chat apps (Claude, ChatGPT, Gemini,
Perplexity, Meta AI/Muse, Antigravity) as one remote MCP server, run on a single home machine and reachable
through Tailscale Funnel.

## Scope

In scope: HTTP transport, authentication, authorization of tools, per-owner storage limits, abuse limits, the
digest email, and the admin tooling for this adapter.

Out of scope (owned by `churning-mcp`): the card catalog, offers, research documents, embeddings, ingestion,
search ranking, the `cards` / `point_balances` / `programs` tables, and planning logic (`insights`).

## Actors

| Actor | Reaches the server via | Identity |
|---|---|---|
| Signed-in user | Chat app → `https://<host>/mcp` with an OAuth bearer token | Opaque owner key `oauth-<hex>` mapped from a Cognito subject. |
| Secret-link user (legacy) | Chat app → `https://<host>/<secret>/mcp` | Owner key = the name in `MCP_SECRET_SLUGS`. |
| Chat app (OAuth client) | `/register`, `/authorize`, `/token`, `/revoke`, metadata routes | Dynamically registered client or a Client ID Metadata Document URL. |
| Digest subscriber | Email; `/digest/unsubscribe` | Signed-in user with `digest_enabled`. |
| Operator | Shell on the host; `scripts/*.sh`; AWS | Database superuser in the backend container; AWS credentials. |
| Uptime monitor | `/health`, `/ready` | Anonymous. |

## Entry points

| Command | Function | Behavior |
|---|---|---|
| `public-mcp` | `server.main` | Serves on `127.0.0.1:$PORT`, access log off, proxy headers off. |
| `public-mcp-migrate` | `server.migrate_main` | Applies pending `public_mcp_auth` migrations. |
| `public-mcp-digest` | `digest.main` | Previews the digest, or sends it with `--send`. |
| `server.py`, `python -m public_mcp` | Compatibility launchers | Same as `public-mcp`. |

## Trust boundaries

1. **Internet → Funnel → app.** All traffic arrives from the loopback peer `tailscaled`; the real client IP is
   the rightmost `X-Forwarded-For` entry (see LIM-003).
2. **Tool input → owner.** Tool arguments are untrusted. The owner is fixed by the URL or bearer token, never by
   input (TOOL-002).
3. **Research content → assistant.** Stored Reddit/blog text is untrusted data and is labeled as such in tool
   descriptions and instructions (GUIDE-003).
4. **App → database.** The app connects as the least-privilege `public_mcp` role (DATA-010).

## System requirements

| ID | Requirement | Verified by |
|---|---|---|
| SYS-001 | The server MUST bind only to `127.0.0.1`; public exposure is through Funnel. | `test_server.py` |
| SYS-002 | The server MUST start with OAuth only, secret links only, or both, and MUST refuse to start with neither. | `test_server.py` |
| SYS-003 | The package MUST import, build, and pass its unit tests without `churning_mcp` installed; backend modules are imported lazily inside functions. | CI `matrix-test`, `conftest.py` |
| SYS-004 | `.env` in the working directory MUST be loaded at startup by every entry point. | `test_server.py` |
| SYS-005 | The server MUST NOT log secret slugs, owner keys, tokens, emails, credentials, or raw database errors. | `test_oauth.py` (log content), review |
| SYS-006 | Graceful shutdown MUST give up on open connections after `GRACEFUL_SHUTDOWN_SECONDS` (5 s), at most half the production unit's 10 s `TimeoutStopSec`, so the lifespan shutdown finishes before systemd sends SIGKILL. | `test_server.py` |

## Configuration

All configuration comes from environment variables (normally `.env`). Invalid values MUST fail startup with a
message naming the variable, never with a partial start.

| Variable | Default | Validation |
|---|---|---|
| `FUNNEL_HOST` | none (required) | Hostname only: `[a-zA-Z0-9]([a-zA-Z0-9.-]*[a-zA-Z0-9])?`. |
| `PORT` | `8000` | 1-65535. |
| `MCP_SECRET_SLUGS` | unset | JSON object `{name: secret}`; secrets 32-128 chars of `[A-Za-z0-9_-]`, unique. Overrides `MCP_SECRET_SLUG`. |
| `MCP_SECRET_SLUG` | unset | Single legacy link, owner `single`. |
| `MCP_PORTFOLIO_OWNERS` | `[]` | JSON list; every entry must be a configured secret name. Legacy. |
| `COGNITO_DOMAIN`, `COGNITO_USER_POOL_ID`, `COGNITO_CLIENT_ID`, `COGNITO_CLIENT_SECRET` | unset | All four or none. Domain is an `https://` origin without path; pool ID like `us-east-1_AbC123`. |
| `OAUTH_REDIRECT_URIS` | built-in list | JSON list of `https://` URLs; a `*` wildcard must follow a host and a path. |
| `OAUTH_CLIENT_METADATA_HOSTS` | `claude.ai`, `claude.com`, `antigravity.google` | JSON list of lowercase hostnames. |
| `TOOL_CALLS_PER_MINUTE` / `_PER_DAY` | 30 / 1000 | Positive integers. |
| `CONCURRENT_RESEARCH_CALLS` | 4 | Positive integer. |
| `DB_POOL_SIZE` | 2 | Integer ≥ 1; invalid values fall back to 2. |
| `SMTP_USER`, `SMTP_PASSWORD` | unset | Both or neither. `SMTP_HOST` default `smtp.gmail.com`, `SMTP_PORT` 587, `SMTP_FROM` defaults to user. |
| `DATABASE_URL`, `CHURNING_OWNER`, `OLLAMA_HOST`, `EMBED_MODEL` | — | Consumed by the backend. `CHURNING_OWNER` is `public-unused`. |
