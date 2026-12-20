# Specifications

Behavioral specifications for `public-mcp`, the Streamable HTTP MCP adapter over the private `churning-mcp`
backend. They describe what the system must do, written from the code as of `main` @ `df04398` (2026-12-19).
`AGENTS.md` says how to change the code; these files say what the code must keep doing.

| Spec | Covers |
|---|---|
| [01-system-overview.md](01-system-overview.md) | Scope, actors, entry points, trust boundaries, configuration. |
| [02-http-surface.md](02-http-surface.md) | Routing, host/origin checks, `/health`, `/ready`, secret links. |
| [03-oauth.md](03-oauth.md) | Authorization server over Cognito: registration, login, tokens, revocation. |
| [04-tools.md](04-tools.md) | Tool allowlist, owner-scoped tools, input validation, error scrubbing. |
| [05-limits.md](05-limits.md) | Per-IP HTTP limits, per-owner quotas, research concurrency, tool telemetry. |
| [06-digest.md](06-digest.md) | Opt-in daily digest email and one-click unsubscribe. |
| [07-data.md](07-data.md) | `public_mcp_auth` schema, migrations, database role, connection pools. |
| [08-operations.md](08-operations.md) | Cognito stack, admin scripts, CI/CD, alerting. |
| [09-assistant-guidance.md](09-assistant-guidance.md) | Server instructions, starter prompts, LLM evals. |

## Conventions

- Each requirement has a stable ID (`AUTH-012`). Never reuse a retired ID; mark it *Retired* instead.
- **MUST** / **MUST NOT** are invariants: breaking one is a bug or a security regression. **SHOULD** is the
  intended behavior with room for a documented exception.
- *Verified by* names the test file that covers the requirement today. "None" marks a gap worth a test.
- *Open questions* at the end of a spec record behavior that looks unintended or underspecified. They are not
  requirements until someone decides.

## Keeping specs current

A PR that changes behavior described here updates the matching requirement in the same PR. New behavior gets a
new ID. If code and spec disagree, the spec is the claim to check: fix whichever is wrong.

