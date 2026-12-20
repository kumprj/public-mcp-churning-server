# 05 Limits and tool telemetry

The server runs on a home machine with open sign-up, so every caller is bounded. All counters are in memory in
a single process and reset on restart (`limits.py`).

## Rate limiter

| ID | Requirement | Verified by |
|---|---|---|
| LIM-001 | `RateLimiter` MUST be a thread-safe token bucket per key: `capacity` tokens refilled evenly over `period`. `hit` returns 0 when allowed, else the seconds until a token is available. | `test_limits.py` |
| LIM-002 | Memory MUST be bounded at 50,000 keys by default, evicting the least recently seen (treated as fresh). | `test_limits.py` |

## HTTP limits

| ID | Requirement | Verified by |
|---|---|---|
| LIM-003 | The client IP MUST be the rightmost non-empty `X-Forwarded-For` entry only when the TCP peer is loopback (Funnel's `tailscaled`); otherwise the peer address. | `test_limits.py` |
| LIM-004 | Per-IP limits, first matching path prefix wins: `/register` 10/h; `/authorize` 30/10 min; `/oauth/callback` 30/10 min; `/token` 60/10 min; `/revoke` 30/10 min; `/digest/unsubscribe` 30/10 min; `/` 240/min. | `test_limits.py` |
| LIM-005 | Global limits, checked only after the per-IP limit passes: `/register` 500/day; `/authorize` 2,000/h. | `test_limits.py` |
| LIM-006 | Over a limit the middleware MUST answer `429` with JSON `{"error": "rate_limited", …}`, `Retry-After` (whole seconds, ≥1), and `Cache-Control: no-store`, without calling the app. | `test_limits.py` |
| LIM-007 | `/health` and non-HTTP scopes MUST bypass the limits. | `test_limits.py` |

## Tool quotas and research cap

| ID | Requirement | Verified by |
|---|---|---|
| LIM-010 | Each tool call MUST first spend from the owner's per-minute bucket (default 30) and then the per-day bucket (default 1,000). Over the minute limit: "Too many requests. Please wait about N seconds…". Over the day limit: "This account reached its daily usage limit…". | `test_limits.py` |
| LIM-011 | Research tools MUST hold one of `CONCURRENT_RESEARCH_CALLS` (default 4) host-wide slots while running, waiting up to 15 s, then fail with "The research service is busy right now…". The slot MUST be released on error. | `test_limits.py` |
| LIM-012 | `wrap` MUST preserve the tool's name, docstring, and signature (they define the MCP tool), and MUST refuse coroutine functions. | `test_limits.py` |
| LIM-013 | Quotas MUST be keyed by owner, not by connection or IP, so one account's quota is shared across its clients and links. | `test_limits.py` |

## Telemetry and alerting

| ID | Requirement | Verified by |
|---|---|---|
| LIM-020 | Per tool, the server MUST count `calls` (passed quota), `empty` (result has `count == 0` or an empty `results`/`cards`/`offers`/`programs`/`documents`/`routes`/`deadlines` list), `errors`, and `rate_limited` (refused by quota, not counted in `calls`). Counters MUST hold no owners, queries, or PII. | `test_limits.py` |
| LIM-021 | After an error, a tool with ≥5 calls and an error rate ≥20 % over its last 10 minutes (`SPIKE_WINDOW_SECONDS`) MUST log a warning and publish `ToolErrorSpikes` to CloudWatch on a daemon thread, at most once per tool per window. Older calls MUST NOT dilute the rate. | `test_limits.py`, `test_metrics.py` |
| LIM-022 | The spike window MUST keep at most 1,000 recent outcomes per tool (`SPIKE_MAX_SAMPLES`). | `test_limits.py` |
| LIM-023 | The server MUST log per-tool usage (LIM-020 counters as deltas since the previous line) as one `Tool usage {json}` line every hour (`USAGE_LOG_SECONDS`) and once at shutdown, skipping idle periods. | `test_limits.py` |

## Open questions

- Per-minute tokens are spent even when the per-day check then refuses the call.
