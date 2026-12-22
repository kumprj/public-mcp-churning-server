# 04 Tools

Every registry (one per secret link, one shared signed-in registry) exposes the same tool set, built by
`server._build_server`.

## Registration invariants

| ID | Requirement | Verified by |
|---|---|---|
| TOOL-001 | A client MUST see exactly `PUBLIC_TOOLS` plus the owner-scoped tools below. Upstream tools MUST NOT appear unless listed. | `test_server.py` |
| TOOL-002 | No tool MAY accept an owner, email, or identity argument. Owner-scoped tools MUST read the owner through `_owner_getter` from a closure (secret link) or `auth.signed_in_owner` (signed in). | `test_server.py` |
| TOOL-003 | An upstream tool that reads the backend's `_owner()` MUST NOT be in `PUBLIC_TOOLS`; its `insights` function is wrapped in `planning_tools` instead. | `test_backend_contract.py` |
| TOOL-004 | Every tool MUST be registered through `add`, which wraps it in `ToolLimits.wrap` (LIM-010). Tools that search, embed, or scan documents MUST pass `research=True`. | `test_server.py`, `test_limits.py` |
| TOOL-005 | Every tool MUST carry `ToolAnnotations`: upstream `READ_ONLY` for reads; `WRITE` (non-destructive, idempotent) for adds, reports, digest opt-in; `OVERWRITE`/`DELETE` (destructive, idempotent) for balance replacement, card updates, and deletes. All are closed-world. | `test_server.py`, `test_backend_contract.py` |
| TOOL-006 | Tool docstrings are user-facing descriptions shown to the model and MUST be product copy, not developer notes. | Review |

## Error handling

| ID | Requirement | Verified by |
|---|---|---|
| TOOL-010 | Any `psycopg.Error` MUST become a generic `ToolError` ("Could not … Please try again later."). Raw database text MUST NOT reach the client. | `test_server.py`, `test_balances.py` |
| TOOL-011 | A backend `ValueError` MAY pass its text through only after the owner key is removed or replaced with "this portfolio". | `test_server.py` |
| TOOL-012 | Validation failures MUST raise `ToolError` with an actionable message that names the limit. | `test_server.py` |

## Public research tools

`PUBLIC_TOOLS` (all `READ_ONLY`, psycopg errors scrubbed by `_safe_tool_error`):

`search_card_offers`, `evaluate_point_valuation`, `simulate_manufactured_spend_fees`, `search_data_points`*,
`get_document`, `get_document_context`*, `get_search_coverage`*, `get_award_booking_window`, `get_offer_history`,
`lookup_retention_playbook`*, `estimate_award_redemption_value`, `lookup_reconsideration_guide`,
`lookup_card_details`, `lookup_shutdown_risk`*, `get_cabin_products`, `get_elite_status`,
`lookup_manufactured_spend`*,
`get_promotional_offers`, `sample_recent_documents`*.

\* In `RESEARCH_TOOLS`: takes a host-wide research slot.

| ID | Requirement | Verified by |
|---|---|---|
| TOOL-020 | `get_document` MUST page string bodies: `offset` ≥ 0, `1 ≤ max_chars ≤ 40,000` (default 12,000). The result adds `body_offset`, `body_total_chars`, `body_truncated`, and `next_offset` when more remains. Non-string bodies pass through unchanged. | `test_server.py` |

## Portfolio tools

| Tool | Annotation | Behavior |
|---|---|---|
| `get_portfolio(include_closed=False)` | READ_ONLY | `{cards, count}` for the owner. |
| `add_portfolio_card(...)` | WRITE | Saves one card; see TOOL-030-TOOL-038. |
| `update_portfolio_card(card_id, …)` | OVERWRITE | Changes only supplied fields via backend `update_card`. |
| `delete_portfolio_card(card_id)` | DELETE | Permanently deletes one of the owner's cards. |

| ID | Requirement | Verified by |
|---|---|---|
| TOOL-030 | `add_portfolio_card` MUST require a non-blank issuer (≤100) and product (≤200) after trimming. | `test_server.py` |
| TOOL-031 | Issuer, product, and notes MUST be rejected if they contain 12+ digits in a row (spaces or hyphens allowed between digits), to keep account numbers out. | `test_server.py` |
| TOOL-032 | Names SHOULD be normalized to the catalog's spelling via backend `canonical_card` when available; a missing helper or database error keeps the names as typed. | `test_server.py` |
| TOOL-033 | Dates: `opened_on` MUST NOT be in the future. Annual fee MUST be finite, 0-999,999.99, at most 2 decimals. Notes ≤ 2,000 chars. Bonus points 0-10,000,000. Bonus program ≤ 64 chars, lowercased, and MUST exist in `programs`. MSR amount 0-10,000,000 and MUST come with its deadline (both or neither). | `test_server.py` |
| TOOL-034 | Saves MUST be serialized per owner with `pg_advisory_xact_lock(hashtext('portfolio:' ‖ owner))` and committed one card per transaction. | `test_server.py` |
| TOOL-035 | A card matching owner, issuer, product (case-insensitive), and `opened_on` MUST be returned unchanged with `status: "already_exists"`. | `test_server.py` |
| TOOL-036 | A portfolio MUST hold at most 100 cards (`MAX_CARDS_PER_OWNER`); the 101st add fails. | `test_server.py` |
| TOOL-037 | A successful add MUST return `status: "saved"` with the saved `id`, `issuer`, `product`, `opened_on`. | `test_server.py` |
| TOOL-040 | `update_portfolio_card` MUST require a positive `card_id`, apply the same fee, notes (length and account-number), amount, and bonus limits as add, normalize `bonus_program` the same way (trimmed, lowercased, non-blank, ≤64), and refuse future `opened_on`, `bonus_received_on`, and `closed_on`, and a `closed_on` before a supplied `opened_on`. It returns `status: "updated"` and the card. | `test_server.py` |
| TOOL-042 | Checks that need the stored card are the backend `update_card`'s, and its `ValueError` text MUST reach the model with the owner scrubbed (TOOL-011): unknown `bonus_program`, a minimum spend without its deadline (or vice versa) after merging with stored values, and `closed_on` before the stored `opened_on`. | `test_balances.py` |
| TOOL-041 | `delete_portfolio_card` MUST require a positive `card_id` and fail with "Card N is not in this portfolio." when nothing was deleted, including another owner's card. | `test_server.py` |

## Points balances

| ID | Requirement | Verified by |
|---|---|---|
| TOOL-050 | `list_point_programs` MUST return `{programs, count}`. List results carry one `count`, never a separate `total_count`. | `test_balances.py`, `test_server.py` |
| TOOL-051 | `get_point_balances` MUST return the owner's recorded totals with their dates. | `test_balances.py` |
| TOOL-052 | `set_point_balance(program_code, balance, as_of=today)` MUST replace (not add to) one program's total, lowercasing and trimming the code. Backend validation errors (unknown program, older than the stored date) pass through. | `test_balances.py` |

## Hard inquiries

| ID | Requirement | Verified by |
|---|---|---|
| TOOL-055 | `get_inquiries` MUST return the owner's saved inquiries with counts per bureau; a bureau with nothing saved is null, not zero. | `test_inquiries.py` |
| TOOL-056 | `record_inquiries(bureau, text)` MUST require the bureau, refuse text over 20,000 characters, and hold at most 300 inquiries per owner (`MAX_INQUIRIES_PER_OWNER`). It only adds; the backend skips ones already saved. | `test_inquiries.py` |
| TOOL-057 | `delete_inquiry` MUST require a positive ID and fail with "Inquiry N is not in this portfolio." when nothing was deleted, including another owner's inquiry. | `test_inquiries.py` |
| TOOL-058 | Application rules, next-card, and roadmap tools MUST pass the owner's saved inquiries to the backend. If they can't be read, the tools MUST still answer and say so in `inquiries_note`. | `test_inquiries.py` |

## Planning tools

Wrap backend `insights` functions with the owner from the connection. All `READ_ONLY`.

| Tool | Input bounds |
|---|---|
| `check_chase_5_24(as_of=today)` | — |
| `evaluate_card_application_rules(issuer, product, is_business=False)` | issuer ≤100, product ≤200 (truncated). |
| `get_next_card_recommendation(goal_program, include_business=True, limit=5)` | program ≤64; `limit` clamped 1-20. |
| `plan_application_roadmap(goal_program, months_ahead=12)` | program ≤64. |
| `evaluate_card_renewal(card_id)` | positive `card_id`. |
| `find_transfer_routes(target_loyalty_program)` | ≤100. |
| `plan_elite_status(program, current_points=0, target_tier, year, card_points_posted=False)` | program and tier ≤64 (truncated), `current_points` 0-10,000,000. |
| `get_upcoming_deadlines(days=30)` | Range enforced by backend (0-366). |
| `get_active_offers(issuer, product, lookback_days=90, limit=10)` | issuer ≤100, product ≤200, `limit` clamped 1-25. Research slot. |

| ID | Requirement | Verified by |
|---|---|---|
| TOOL-060 | Planning tool signatures MUST match the backend `insights` functions they call. | `test_backend_contract.py` |
| TOOL-061 | Date-dependent planning tools (all but `find_transfer_routes`) MUST pass `date.today()` as the reference date, or the supplied `as_of`. | `test_server.py` |

## Reports and digest

| ID | Requirement | Verified by |
|---|---|---|
| TOOL-070 | `report_outdated(target_kind ∈ {document, card, offer}, target_id, reason ∈ {outdated, wrong, other}, note)` MUST cap `note` at 300 chars and `target_id` at 200, and store through backend `quality.report_content` (which hashes the reporter and caps open reports). | `test_server.py` |
| TOOL-071 | `get_digest_subscription` MUST return `eligible: false` with a reason when the owner has no signed-in user row with an email; otherwise `eligible`, `subscribed`, `has_saved_cards`, and a personalization note. A disabled account MUST fail. | `test_digest.py` |
| TOOL-072 | `set_digest_subscription(enabled)` MUST refuse secret-link-only and disabled owners, update only `digest_enabled` for the owner's row, and never accept an email from input. | `test_digest.py` |
