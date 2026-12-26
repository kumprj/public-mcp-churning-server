# AGENTS.md

Guidance for AI coding agents working in this repo. `README.md` is for end users and self-hosters; this file is
for changing the code.

## What this is

A Streamable HTTP MCP server that exposes the sibling `../churning-mcp` project to chat apps (Claude, ChatGPT,
Gemini, Muse). Two ways in:

- **Signed-in:** `https://<host>/mcp` with OAuth. This server is the authorization server; login is delegated to
  Cognito (Google or email). Enabled when the `COGNITO_*` variables are set.
- **Secret link (legacy):** `https://<host>/<secret>/mcp`, one per name in `MCP_SECRET_SLUGS`.

It owns no reference data or backend schema: cards, offers, research, and portfolios live in `churning-mcp`,
installed editable via `[tool.uv.sources]` as the optional `backend` extra. Its only schema is `public_mcp_auth`
(users, OAuth records, digest tokens and send log), migrated by `public-mcp-migrate`.

## Layout

| Path | Owns |
|---|---|
| `src/public_mcp/server.py` | `create_app` (routing, host checks, `/health`, `/ready`), `PUBLIC_TOOLS` / `RESEARCH_TOOLS`, owner-scoped tool factories, `assistant_instructions`, CLI entry points. |
| `src/public_mcp/auth.py` | OAuth authorization server over Cognito, redirect-URI and client-metadata allowlists, `PostgresAuthStore`, `migrate`. |
| `src/public_mcp/migrations/` | `public_mcp_auth` SQL migrations, applied in filename order (`NNN_name.sql`). |
| `src/public_mcp/digest.py` | Opt-in daily digest email (`public-mcp-digest`), per-owner personalization and dedupe, `/digest/unsubscribe`. |
| `src/public_mcp/limits.py` | Per-IP HTTP rate limits (ASGI middleware), per-owner tool quotas, host-wide research concurrency cap. |
| `src/public_mcp/db_pool.py` | Small per-process Postgres pools sized to fit the `public_mcp` role's 20-connection limit. |
| `src/public_mcp/metrics.py` | Best-effort CloudWatch `RegisteredClients` metric. |
| `src/public_mcp/onboarding.py` | The seven starter prompts. No credentials or DB access. |
| `infra/cognito.yaml` | Cognito pool, Google IdP, app client, inline pre-signup Lambda (run verbatim by `tests/test_presignup.py`). |
| `scripts/` | Admin scripts run on the server: `create-db-role.sh`, `user-access.sh`, `link-portfolio.sh`, shared `_db.sh`. Keep them bash 3.2 compatible (macOS, Git Bash). |
| `site/` | Static connection page, deployed to GitHub Pages on merge. |
| `tests/conftest.py` | Autouse fixtures that stub the backend and DB; unit tests never touch real data. |
| `graphify-out/` | Generated knowledge graph, committed by CI after each merge. Read it for orientation; never edit it by hand. |
| `scripts/graph_session.py` | Session-start hook for Claude Code, Codex and Antigravity: fetches `main` in the background and says when the checkout, and so its graph, is behind. |
| `server.py`, `src/public_mcp/__main__.py` | Compatibility launchers; prefer `uv run public-mcp`. |

## Commands

```bash
uv sync                                              # add --extra backend to serve against ../churning-mcp
uv run pytest
uv run ruff check . && uv run ruff format --check .
uv run public-mcp                                    # serve locally; needs .env (see .env.example)
uv run public-mcp-migrate                            # apply public_mcp_auth migrations
uv run public-mcp-digest                             # preview the digest; --send to email subscribers
```

`main` is protected: changes land only by PR once the `build-and-test` check passes. CI builds and installs the
wheel without the backend on Python 3.13 and runs `cfn-lint` on `infra/cognito.yaml`. So tests must
not import `churning_mcp`, and any file tests need must ship in the sdist (`only-include` in `pyproject.toml`).
Merging to `main` deploys `site/` and `infra/cognito.yaml` automatically; the server itself picks up `main` on its
own schedule.

## Invariants

- **Explicit tool allowlist.** A client sees only `PUBLIC_TOOLS` plus the owner-scoped tools registered in
  `_build_server`. Upstream tools never appear on their own. An upstream tool that reads `_owner()` must never go
  in `PUBLIC_TOOLS`: wrap its `insights` function in `planning_tools` instead.
- **The owner never comes from input.** Each secret link gets its own registry with the owner fixed in a closure;
  the signed-in registry resolves it per call from the bearer token (`auth.signed_in_owner`). Owner-scoped tools
  take an `owner` (name or resolver) and read it through `_owner_getter`. No tool takes an owner or email argument.
- **Every tool is limited.** Register through `_build_server`'s `add`, which wraps the tool in `ToolLimits.wrap`
  (per-owner quota). Tools that search, embed, or scan documents also pass `research=True` (`RESEARCH_TOOLS` for
  public ones). Writes need a storage cap (`MAX_*` constants in `server.py`).
- **Errors are scrubbed.** Map `psycopg` errors to generic `ToolError`s, since raw errors can carry owner names
  and connection details. Pass `ValueError` text through only after removing the owner.
- **Least privilege.** The server connects as the `public_mcp` role, which can't read personal backend tables. A
  new research table needs `scripts/create-db-role.sh` re-run on the server; a new personal table must be added to
  its `PERSONAL_TABLES`.
- **Tokens are stored hashed.** Auth codes, access and refresh tokens, login states, and digest unsubscribe tokens
  are kept only as SHA-256 hashes. Dynamic registration accepts only allowlisted or loopback redirect URIs.
- **Secrets stay in `.env`.** Never log or return secret slugs, owner keys, tokens, emails, or credentials.

## Recipes

- **Expose an upstream research tool.** Add it to `PUBLIC_TOOLS` (and `RESEARCH_TOOLS` if it searches). Add a row
  to the README `## Tools` table.
- **Add an owner-scoped tool.** Write a factory taking `owner` beside the others in `server.py`, register it in
  `_build_server` with a `ToolAnnotations` preset (`source.READ_ONLY`, `WRITE`, `OVERWRITE`, `DELETE`), and add
  its name to the expected tool set in `tests/test_server.py` (`OWNER_TOOLS` for `planning_tools` wrappers).
  Mention it in `assistant_instructions` only if the assistant needs a cross-tool rule.
- **Change the auth schema.** Add the next `NNN_name.sql` in `src/public_mcp/migrations/`; never edit an applied
  one. Tick the migration box in the PR's `## After merge`.
- **Change what the assistant is told.** Tool docstrings are the descriptions clients show the model, and
  `assistant_instructions` is the server's instructions: write both as product copy, short and imperative. Clients
  may truncate instructions, so never-break rules stay first. Starter prompt names there must match
  `onboarding.py`.
- **Add cards, banks, or offers.** Not here: add a migration in `../churning-mcp`, following "Adding cards, banks,
  or offers" in its `AGENTS.md`.

## Conventions

- **Do all work in a git worktree** under `.worktrees/` (e.g.
  `git worktree add .worktrees/<branch> -b <branch> origin/main`) so concurrent sessions share the repo cleanly.
  Keep `.worktrees/churning-mcp` intact (it is the symlink the editable backend path relies on; never name a worktree
  `churning-mcp`). Stage files by name (never `git add -A`); commit or push only when asked.

- **Comments say why, not what.** Keep comments that record a reason the code can't show (a security boundary,
  an RFC, a client quirk, a capacity budget); delete ones that restate the code. Docstrings on tool functions are
  user-facing (see Recipes), not developer notes.
- **PR descriptions.** Follow `.github/pull_request_template.md`: `## Summary` (2-5 one-line bullets of what
  changed and why), `## Testing` (checks run and their results), and the `## After merge` checklist. No prose
  paragraphs.
- **Alerting.** When adding new functionality, always assess whether adding alerting (CloudWatch metrics, Slack
  warnings, or `smoke.py` / post-deploy checks) would be beneficial.
