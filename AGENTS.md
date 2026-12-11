# AGENTS.md

Guidance for AI coding agents working in this repo.

## What this is

A Streamable HTTP MCP adapter that serves the sibling `../churning-mcp` project to chat apps through
per-person secret links (`https://<host>/<secret>/mcp`) and, when Cognito is configured, OAuth sign-in on
`https://<host>/mcp`. It owns no reference data or backend schema; those live in `churning-mcp`, installed
editable via `[tool.uv.sources]` as the optional `backend` extra. Its only schema is `public_mcp_auth`
(OAuth clients, tokens, users), migrated by `public-mcp-migrate` from `src/public_mcp/migrations/`.

## Layout

| Path | Owns |
|---|---|
| `src/public_mcp/server.py` | `create_app` (secret-link routing, host checks), `PUBLIC_TOOLS` allowlist, owner-scoped portfolio/balance/digest tools, `assistant_instructions`. |
| `src/public_mcp/auth.py` | OAuth authorization server delegating login to Cognito, Postgres auth store, migrations. |
| `src/public_mcp/digest.py` | Opt-in subscriber daily digest (`public-mcp-digest`), per-owner personalization/dedupe, `/digest/unsubscribe`. |
| `src/public_mcp/limits.py` | Per-IP HTTP rate limits, per-owner tool quotas, research concurrency cap. |
| `src/public_mcp/metrics.py` | Best-effort CloudWatch `RegisteredClients` metric publishing. |
| `infra/cognito.yaml` | Cognito pool, Google IdP, app client, pre-signup Lambda (inline; tested by `tests/test_presignup.py`). |
| `scripts/` | Admin scripts run on the server (`_db.sh` helpers; bash 3.2 compatible for macOS and Git Bash). |
| `src/public_mcp/onboarding.py` | Starter prompts. No credentials or DB access. |
| `tests/conftest.py` | Autouse fixture that mocks the backend and DB; unit tests never touch real data. |
| `server.py`, `src/public_mcp/__main__.py` | Compatibility launchers; prefer `uv run public-mcp`. |

## Commands

```bash
uv sync
uv run pytest
uv run ruff check . && uv run ruff format --check .
uv run public-mcp   # serve locally; needs .env (see .env.example)
```

`main` is protected: changes merge only by PR once the `build-and-test` CI check passes. CI installs the built
wheel without the backend, so tests must not import `churning_mcp`.

## Conventions

- **PR descriptions.** Follow `.github/pull_request_template.md`: `## Summary` (2-5 one-line bullets of what
  changed and why), `## Testing` (checks run and their results), and the `## After merge` checklist; no prose
  paragraphs.

## Invariants

- **Explicit tool allowlist.** Only `PUBLIC_TOOLS` plus the owner-scoped tools (`get_portfolio`,
  `add_portfolio_card`, `update_portfolio_card`, `delete_portfolio_card`, `list_point_programs`,
  `get_point_balances`, `set_point_balance`, `get_digest_subscription`, `set_digest_subscription`, `report_outdated`,
  and the `planning_tools` wrappers over upstream `insights`) are exposed. Upstream additions appear only once added to
  `PUBLIC_TOOLS`; an upstream tool that reads `_owner()` must never go there: wrap its `insights` function instead.
- **Personal data is per owner.** Each secret gets its own registry with the owner fixed in a closure; the
  signed-in registry resolves it per call from the bearer token (`auth.signed_in_owner`). Never accept an owner
  from tool input.
- **Every tool is limited.** Register tools through `_build_server`'s `add`, which wraps them in
  `ToolLimits.wrap` (per-owner quota; tools in `RESEARCH_TOOLS` and `get_active_offers` also take a concurrency
  slot, so add a new search-heavy public tool there). Writes need a storage cap.
- **Least privilege.** The server's `public_mcp` role can't read personal backend tables. A new research table
  needs `scripts/create-db-role.sh` re-run; a new personal table must be added to its `PERSONAL_TABLES`.
- **Tokens are stored hashed.** Auth codes, access and refresh tokens, login states, and digest unsubscribe
  tokens are kept only as SHA-256 hashes. Dynamic registration only accepts allowlisted or loopback redirect URIs.
- **Secrets stay in `.env`.** Never log or return secret slugs, owner keys, tokens, emails, or credentials. Map
  `psycopg` errors to generic `ToolError`s, since raw errors can carry owner names and connection details.

## Adding cards, banks, or offers

Make the change in `../churning-mcp` as a new migration, following "Adding cards, banks, or offers" in its
`AGENTS.md` every time.
