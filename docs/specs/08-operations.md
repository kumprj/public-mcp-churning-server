# 08 Operations

## Cognito stack (`infra/cognito.yaml`, stack `churning-mcp-auth`, `us-east-1`)

| ID | Requirement | Verified by |
|---|---|---|
| OPS-001 | The pool MUST use email as a case-insensitive username, auto-verify email, recover by verified email only, and have deletion protection on. | `cfn-lint` (CI) |
| OPS-002 | The app client MUST be confidential (secret), code flow only, scopes `openid email`, callback `https://<CallbackHost>/oauth/callback` plus an optional `AdditionalCallbackHost`, token revocation on, and user-existence errors suppressed. | `cfn-lint` |
| OPS-003 | Google MUST be an identity provider only when `GoogleClientId` is set, mapping `email` and `email_verified`. | `cfn-lint` |
| OPS-004 | The pre-signup Lambda MUST link a Google sign-in to an existing account only if the Google email is verified and a CONFIRMED native account with a verified email has the same address. | `test_presignup.py` |
| OPS-005 | The Lambda MUST refuse a new email/password sign-up whose address already signs in with Google, telling the user to continue with Google. | `test_presignup.py` |
| OPS-006 | With `SignUpsOpen=false`, the Lambda MUST refuse every new account (email or Google) except admin-created ones, while still allowing a Google login to link to an existing verified account. | `test_presignup.py` |
| OPS-007 | The Lambda MUST escape `\` and `"` in the email before building the `ListUsers` filter. | `test_presignup.py` |
| OPS-008 | `tests/test_presignup.py` MUST run the template's inline Lambda code verbatim. | `test_presignup.py` |

## Admin scripts

All run from the repo root on the host, MUST stay bash 3.2 compatible (macOS, Git Bash), and pass SQL values
only as psql variables (`_db.sh` `sql`).

| Script | Requirement |
|---|---|
| `user-access.sh list` | OPS-010: list signed-in accounts and status. |
| `user-access.sh disable/enable <email>` | OPS-011: set/clear `disabled_at` and, on disable, delete the user's tokens so live connections end; then, if the AWS CLI is configured, disable/enable every Cognito user with that email. The database change alone MUST cut off access. |
| `user-access.sh digest on/off <email>` | OPS-012: set `digest_enabled` for one signed-in account. |
| `user-access.sh signups close/open` | OPS-013: flip the stack's `SignUpsOpen` parameter, keeping other parameters. |
| `link-portfolio.sh [email] [name]` | OPS-014: point a signed-in user's `owner` at an existing secret-link owner, reading only names (never secrets) from `MCP_SECRET_SLUGS`; refuse if the sign-in already has cards or balances; confirm before changing; one transaction. |
| `create-db-role.sh [--rotate]` | See DATA-020-DATA-023. |

## CI/CD

| ID | Requirement | Verified by |
|---|---|---|
| OPS-020 | `main` MUST accept changes only through PRs whose `build-and-test` check passes on an up-to-date branch. | Branch protection |
| OPS-021 | `build-and-test` MUST depend on `lint` (ruff check, ruff format check, cfn-lint) and `test` (build wheel+sdist, install the wheel without the backend, run pytest on Python 3.13). | `ci.yml` |
| OPS-022 | Files tests need MUST ship in the sdist (`only-include`: `src`, `tests`, `infra`, `server.py`, `README.md`, `pyproject.toml`, `.env.example`). | CI |
| OPS-023 | Merging a change to `infra/cognito.yaml` MUST deploy the stack via GitHub OIDC to account `875660052076`, keeping existing parameters. | `deploy-cognito.yml` |
| OPS-024 | Merging a change to `site/` MUST publish it to `gh-pages`. | `pages.yml` |
| OPS-025 | `graphify-out/` MUST be regenerated on `main` after each merge and MUST NOT be changed in PRs. | `graphify-sync.yml`, `graphify-out-guard.yml` |
| OPS-026 | Server code and migrations are NOT deployed by CI; the PR's `## After merge` checklist says whether the host needs `git pull`, `uv sync`, migrate, and restart. | PR template |
| OPS-027 | All work MUST be done in a git worktree under `.worktrees/` (not named `churning-mcp`, which is the backend symlink); see `AGENTS.md`. | Review |

## Alerting

| Signal | Source | Destination |
|---|---|---|
| `ChurningMCP/RegisteredClients` | Startup and each registration (AUTH-014) | Alarms at 4,000 (Slack `churning-mcp-warnings`) and 5,000 (`churning-mcp-alerts`). |
| `ChurningMCP/ToolErrorSpikes` | LIM-021 | CloudWatch, `us-east-1`. |
| `ChurningMCP/DigestFailures` | DIG-024, DIG-027 (`public-mcp-digest --send`) | CloudWatch, `us-east-1`; needs an alarm (see PR). |
| `/ready` | HTTP-007 | Uptime monitor. |

| ID | Requirement | Verified by |
|---|---|---|
| OPS-030 | Metric publishing MUST be best effort: AWS errors are logged with a fixed message and never interrupt sign-in or tool calls. | `test_metrics.py` |
| OPS-031 | New functionality SHOULD come with an assessment of whether it needs alerting (metric, Slack warning, or smoke check). | Review |
