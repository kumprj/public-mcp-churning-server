# 06 Daily digest

Opt-in daily email for signed-in users (`digest.py`, CLI `public-mcp-digest`). Scheduling is external (the host
runs the command); this repo defines one run.

## Eligibility and opt-in

| ID | Requirement | Verified by |
|---|---|---|
| DIG-001 | Recipients MUST be users with `digest_enabled`, `disabled_at IS NULL`, and a non-null email, in `created_at` order. Secret-link-only owners are never recipients. | `test_digest.py` |
| DIG-002 | Opt-in and opt-out happen only through `set_digest_subscription` (TOOL-072), `scripts/user-access.sh digest on/off`, or the unsubscribe link. | `test_digest.py` |

## Content

| ID | Requirement | Verified by |
|---|---|---|
| DIG-010 | Shared candidates MUST be collected once per run with one read-only connection: daily-thread comments per backend `DAILY_THREADS` (yesterday's thread titles), r/awardtravel posts and megathread comments, top comments ("data points") and posts within the window (default 36 h), blog articles (one per thread), the Reddit item count, current Amex NLL offers (new first), and promotional offers observed in the last 2 days and unexpired (max 8). | `test_digest.py` |
| DIG-011 | Candidates MUST exclude noisy subreddits (backend minimum > 1), megathread posts outside the awardtravel section, and items assessed as satire, spam, or off topic. Ranking: assessed data points first, then reply count, score, recency. Up to 100 candidates per section. | `test_digest.py` |
| DIG-012 | Per subscriber, items whose URL was already sent to them MUST be dropped. Items shown in a focus section MUST NOT repeat in data points or posts. | `test_digest.py` |
| DIG-013 | Subscribers with saved cards MUST get a portfolio section (5/24 status, anniversaries, drop-offs from backend `portfolio_lines`) and blog articles matching their cards marked and sorted first. Subscribers without cards get the generic digest plus a tip to save cards. | `test_digest.py` |
| DIG-014 | Each email MUST have subject `Churning Digest MM-DD-YYYY`, a plain-text and an HTML part, an opt-in notice, and an unsubscribe link. All interpolated text in HTML MUST be escaped. | `test_digest.py` |
| DIG-015 | Promotional offers MUST carry the note "Observed on blogs; verify terms with the issuer before applying." and NLL sections the backend `NLL_NOTE`. | `test_digest.py` |

## Sending

| ID | Requirement | Verified by |
|---|---|---|
| DIG-020 | `--send` MUST require a valid `FUNNEL_HOST` and both SMTP credentials, exiting 2 otherwise. It MUST use STARTTLS and log in before sending. | `test_digest.py` |
| DIG-021 | One run MUST reuse one read-write pooled connection, purge expired unsubscribe tokens once, and commit after each subscriber's token and sent-URL writes. | `test_digest.py` |
| DIG-022 | For each subscriber the run MUST issue a fresh random unsubscribe token (stored hashed, 90-day expiry) and set `List-Unsubscribe` and `List-Unsubscribe-Post: List-Unsubscribe=One-Click`. | `test_digest.py` |
| DIG-023 | On an SMTP or OS error for one subscriber, the run MUST revoke that token, count the failure, log only the index and error type (no email), and continue. Sent URLs are recorded only after a successful send. | `test_digest.py` |
| DIG-024 | Exit codes: 0 when all sent or no subscribers; 1 when any failed. Output: "Sent N digest(s)[, M failed]". Any failure MUST publish the failed count as `DigestFailures` to CloudWatch (best effort). | `test_digest.py` |
| DIG-025 | Preview (no `--send`) MUST NOT send mail or write sent URLs or tokens. `--email` previews an active user's personalized digest and exits 2 if none matches. `--hours` must be ≥1. | `test_digest.py` |
| DIG-026 | Each send run MUST delete `digest_sent` rows older than 30 days (`SENT_RETENTION_DAYS`), or older than `--hours` when that is longer, so dedupe inside the run's window is never lost. | `test_digest.py` |
| DIG-027 | If the mail server can't be reached (connect, STARTTLS, or login fails with an SMTP or OS error), the run MUST write nothing, print only the error type, and count every subscriber as failed (exit 1, DIG-024) instead of raising. | `test_digest.py` |

## Unsubscribe

| ID | Requirement | Verified by |
|---|---|---|
| DIG-030 | `GET /digest/unsubscribe?token=` MUST only check the token (read-only) and show a confirmation form; it MUST NOT unsubscribe, so link scanners can't. | `test_digest.py` |
| DIG-031 | `POST` (token in query, as one-click clients send, or form) MUST atomically consume an unexpired token, set `digest_enabled = false` for its owner, and delete all of that owner's tokens. | `test_digest.py` |
| DIG-032 | Tokens MUST be non-empty and ≤256 chars after trimming. Invalid, expired, or used tokens get a 400 page; database errors a 503 page. Pages send `no-store`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`. | `test_digest.py` |
