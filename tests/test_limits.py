"""Rate limits, tool quotas, the research concurrency cap, and storage caps."""

import threading
from datetime import date
from decimal import Decimal
from types import SimpleNamespace

import pytest
from mcp.server.mcpserver.exceptions import ToolError
from starlette.applications import Starlette
from starlette.middleware import Middleware
from starlette.responses import PlainTextResponse
from starlette.routing import Route
from starlette.testclient import TestClient

from public_mcp import limits, server

A, B = "a" * 43, "b" * 43
HEADERS = {"Accept": "application/json, text/event-stream"}


class Clock:
    def __init__(self):
        self.now = 1_000.0

    def __call__(self):
        return self.now


def test_bucket_allows_capacity_then_waits_and_refills():
    clock = Clock()
    limiter = limits.RateLimiter(3, 60, clock=clock)
    assert [limiter.hit("ip") for _ in range(3)] == [0, 0, 0]
    assert limiter.hit("ip") == pytest.approx(20)
    assert limiter.hit("other") == 0
    clock.now += 20
    assert limiter.hit("ip") == 0
    assert limiter.hit("ip") > 0


def test_bucket_memory_is_bounded():
    limiter = limits.RateLimiter(1, 60, max_keys=2, clock=Clock())
    for key in ("a", "b", "c"):
        limiter.hit(key)
    assert len(limiter._buckets) == 2
    assert limiter.hit("a") == 0  # forgotten, so treated as fresh


@pytest.mark.parametrize(
    ("peer", "forwarded", "expected"),
    [
        ("127.0.0.1", b"203.0.113.9", "203.0.113.9"),
        ("127.0.0.1", b"198.51.100.1, 203.0.113.9", "203.0.113.9"),  # only the proxy-appended entry
        ("::1", b"203.0.113.9", "203.0.113.9"),
        ("198.51.100.7", b"203.0.113.9", "198.51.100.7"),  # spoofable header ignored from non-local peers
        ("127.0.0.1", None, "127.0.0.1"),
    ],
)
def test_client_ip(peer, forwarded, expected):
    headers = [(b"x-forwarded-for", forwarded)] if forwarded else []
    assert limits.client_ip({"client": (peer, 1234), "headers": headers}) == expected


def limited_app(clock=None):
    async def ok(request):
        return PlainTextResponse("ok")

    routes = [Route(path, ok, methods=["GET", "POST"]) for path in ("/register", "/health", "/mcp", "/authorize")]
    # A frozen clock keeps tests independent of machine speed (buckets would otherwise refill mid-test).
    return Starlette(routes=routes, middleware=[Middleware(limits.HttpRateLimits, clock=clock or Clock())])


def test_register_is_limited_per_ip():
    client = TestClient(limited_app(), client=("127.0.0.1", 5000))
    first = {"x-forwarded-for": "203.0.113.1"}
    assert all(client.post("/register", headers=first).status_code == 200 for _ in range(10))
    blocked = client.post("/register", headers=first)
    assert blocked.status_code == 429
    assert int(blocked.headers["retry-after"]) > 0
    assert blocked.json()["error"] == "rate_limited"
    assert client.post("/register", headers={"x-forwarded-for": "203.0.113.2"}).status_code == 200


def test_register_is_limited_overall_across_ips():
    client = TestClient(limited_app(), client=("127.0.0.1", 5000))
    statuses = [
        client.post("/register", headers={"x-forwarded-for": f"10.0.{i // 250}.{i % 250}"}).status_code
        for i in range(501)
    ]
    assert statuses[:500] == [200] * 500
    assert statuses[500] == 429


def test_general_limit_and_unlimited_health():
    client = TestClient(limited_app())
    assert all(client.get("/health").status_code == 200 for _ in range(300))
    statuses = [client.post("/mcp").status_code for _ in range(241)]
    assert statuses[:240] == [200] * 240 and statuses[240] == 429


def test_create_app_applies_http_limits(monkeypatch):
    monkeypatch.setattr(limits, "HTTP_RULES", (("/", 2, 3600),))
    monkeypatch.setenv("MCP_SECRET_SLUGS", '{"alice": "' + A + '"}')
    with TestClient(server.create_app(funnel_host="example.ts.net"), base_url="https://example.ts.net") as client:
        statuses = [client.post("/nope").status_code for _ in range(3)]
    assert statuses == [404, 404, 429]


def call(client, secret, name, arguments=None):
    body = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": name, "arguments": arguments or {}}}
    return client.post(f"/{secret}/mcp", headers=HEADERS, json=body).json()["result"]


def test_tool_quota_is_per_owner(monkeypatch):
    monkeypatch.setattr(server._research_backend(), "_query", lambda sql, params: [])
    monkeypatch.setenv("MCP_SECRET_SLUGS", '{"alice": "' + A + '", "bob": "' + B + '"}')
    app = server.create_app(funnel_host="example.ts.net", tool_limits=limits.ToolLimits(per_minute=2))
    with TestClient(app, base_url="https://example.ts.net") as client:
        assert not call(client, A, "get_portfolio").get("isError")
        assert not call(client, A, "get_portfolio").get("isError")
        blocked = call(client, A, "get_portfolio")
        assert blocked["isError"] and "Too many requests" in blocked["content"][0]["text"]
        assert not call(client, B, "get_portfolio").get("isError")


def test_daily_quota():
    quota = limits.ToolLimits(per_minute=100, per_day=2, clock=Clock())
    quota.check("alice")
    quota.check("alice")
    with pytest.raises(ToolError, match="daily usage limit"):
        quota.check("alice")


def test_research_concurrency_cap():
    quota = limits.ToolLimits(concurrent_research=1, research_wait=0.05)
    holding, release = threading.Event(), threading.Event()

    def slow():
        holding.set()
        release.wait(5)
        return "done"

    tool = quota.wrap(slow, lambda: "alice", research=True)
    worker = threading.Thread(target=tool)
    worker.start()
    holding.wait(5)
    with pytest.raises(ToolError, match="busy"):
        quota.wrap(lambda: "x", lambda: "bob", research=True)()
    release.set()
    worker.join()
    assert quota.wrap(lambda: "x", lambda: "bob", research=True)() == "x"


def test_wrapped_tools_keep_their_signature():
    def tool(card_id: int, notes: str | None = None) -> dict:
        """Docs."""
        return {}

    wrapped = limits.ToolLimits().wrap(tool, lambda: "o", research=False)
    assert wrapped.__name__ == "tool" and wrapped.__doc__ == "Docs."
    import inspect

    assert list(inspect.signature(wrapped).parameters) == ["card_id", "notes"]


def test_tool_limit_env(monkeypatch):
    monkeypatch.setenv("TOOL_CALLS_PER_MINUTE", "5")
    assert limits.ToolLimits.from_env().per_minute == 5
    monkeypatch.setenv("TOOL_CALLS_PER_MINUTE", "0")
    with pytest.raises(ValueError):
        limits.ToolLimits.from_env()


def test_card_cap(monkeypatch):
    class Connection:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def execute(self, sql, params):
            self.result = {"n": server.MAX_CARDS_PER_OWNER} if sql.startswith("SELECT count") else None
            if sql.startswith("INSERT"):
                raise AssertionError("must not insert past the cap")
            return self

        def fetchone(self):
            return self.result

    monkeypatch.setattr(server._database_backend(), "connect", lambda **kwargs: Connection())
    with pytest.raises(ToolError, match="up to 100 cards"):
        server.add_card_tool("alice")("Chase", "Freedom", date(2020, 1, 1), Decimal(0), False, True)


def test_notes_length_cap():
    with pytest.raises(ToolError, match="under 2,000 characters"):
        server.update_card_tool("alice")(1, notes="x" * (server.MAX_NOTES_LENGTH + 1))


def test_only_heavy_public_tools_take_a_research_slot(monkeypatch):
    assert server.RESEARCH_TOOLS <= set(server.PUBLIC_TOOLS)
    seen = {}
    quota = limits.ToolLimits()
    original = quota.wrap

    def recording(fn, owner, *, research):
        seen[fn.__name__] = research
        return original(fn, owner, research=research)

    monkeypatch.setattr(quota, "wrap", recording)
    server._build_server(server._research_backend(), "alice", quota)
    assert seen["search_data_points"] and seen["get_active_offers"]
    assert not seen["lookup_card_details"] and not seen["simulate_manufactured_spend_fees"]
    assert {name for name in server.PUBLIC_TOOLS if seen[name]} == server.RESEARCH_TOOLS


def test_telemetry_counts_calls_empty_errors_and_rate_limits():
    quota = limits.ToolLimits(per_minute=3, per_day=10, clock=lambda: 0.0)

    def search_data_points(q: str) -> dict:
        if q == "boom":
            raise ToolError("failed")
        return {"results": [] if q == "none" else [{"id": "1"}]}

    wrapped = quota.wrap(search_data_points, lambda: "alice", research=False)
    assert wrapped("ok") == {"results": [{"id": "1"}]}
    assert wrapped("none") == {"results": []}
    with pytest.raises(ToolError, match="failed"):
        wrapped("boom")
    with pytest.raises(ToolError, match="Too many requests"):
        wrapped("ok")

    snap = quota.telemetry_snapshot()
    assert snap == {"search_data_points": {"calls": 3, "empty": 1, "errors": 1, "rate_limited": 1}}
    assert "alice" not in str(snap) and "boom" not in str(snap)


def _spike_harness(monkeypatch):
    published = []
    monkeypatch.setattr(limits.metrics, "publish_tool_errors", lambda count=1: published.append(count))
    # Run the publisher inline so assertions don't race a daemon thread.
    monkeypatch.setattr(
        limits.threading, "Thread", lambda target, args, daemon: SimpleNamespace(start=lambda: target(*args))
    )
    now = [0.0]
    quota = limits.ToolLimits(per_minute=10_000, per_day=100_000, clock=lambda: now[0])

    def flaky(fail: bool = False) -> dict:
        if fail:
            raise ToolError("db error")
        return {"results": [{"id": "1"}]}

    wrapped = quota.wrap(flaky, lambda: "alice", research=False)

    def call(fail):
        if fail:
            with pytest.raises(ToolError):
                wrapped(True)
        else:
            wrapped(False)

    return quota, call, now, published


def test_error_spike_alerts_once_per_window(monkeypatch):
    """LIM-021: a tool at or above 20% errors over its last 10 minutes alerts once per window."""
    quota, call, now, published = _spike_harness(monkeypatch)
    for _ in range(4):
        call(False)
    call(True)
    assert published == [1]
    call(True)  # still spiking, but inside the cooldown
    assert published == [1]
    now[0] += limits.SPIKE_WINDOW_SECONDS + 1
    assert quota.check_error_spikes() == []  # the old calls aged out
    for _ in range(4):
        call(True)
    assert published == [1]  # 4 calls is under the minimum sample
    call(True)
    assert published == [1, 1]


def test_error_spike_after_long_healthy_run_still_alerts(monkeypatch):
    """LIM-021: thousands of old successes don't dilute a fresh burst of errors."""
    quota, call, now, published = _spike_harness(monkeypatch)
    for _ in range(2_000):
        call(False)
    now[0] += limits.SPIKE_WINDOW_SECONDS + 1
    for _ in range(8):
        call(False)
    call(True)
    assert published == []  # 1/9
    call(True)
    assert published == [1]  # 2/10 in the window
    assert quota.telemetry_snapshot()["flaky"]["calls"] == 2_010


def test_error_spike_samples_are_bounded(monkeypatch):
    quota, call, now, published = _spike_harness(monkeypatch)
    for _ in range(limits.SPIKE_MAX_SAMPLES + 50):
        call(False)
    assert len(quota._recent["flaky"]) == limits.SPIKE_MAX_SAMPLES


def test_usage_log_reports_deltas_without_identifiers(caplog):
    """LIM-023: one JSON line per period with per-tool counts since the last line; nothing when idle."""
    import json
    import logging

    quota = limits.ToolLimits(per_minute=100, per_day=1000, clock=lambda: 0.0)

    def search_data_points(q: str) -> dict:
        if q == "boom":
            raise ToolError("failed")
        return {"results": [] if q == "none" else [{"id": "1"}]}

    wrapped = quota.wrap(search_data_points, lambda: "alice", research=False)
    wrapped("ok")
    wrapped("none")
    with pytest.raises(ToolError):
        wrapped("boom")
    caplog.set_level(logging.INFO, logger=limits.__name__)
    quota.log_usage()
    [record] = [r for r in caplog.records if r.getMessage().startswith("Tool usage ")]
    usage = json.loads(record.getMessage().removeprefix("Tool usage "))
    assert usage == {"search_data_points": {"calls": 3, "empty": 1, "errors": 1, "rate_limited": 0}}
    assert "alice" not in record.getMessage() and "boom" not in record.getMessage()

    caplog.clear()
    quota.log_usage()
    assert not caplog.records  # idle period

    wrapped("ok")
    quota.log_usage()
    assert json.loads(caplog.records[-1].getMessage().removeprefix("Tool usage ")) == {
        "search_data_points": {"calls": 1, "empty": 0, "errors": 0, "rate_limited": 0}
    }
    # The cumulative snapshot is unaffected by reporting.
    assert quota.telemetry_snapshot()["search_data_points"]["calls"] == 4


def test_server_logs_usage_periodically_and_on_shutdown(monkeypatch):
    """LIM-023: the running server logs usage every USAGE_LOG_SECONDS and once more when it stops."""
    import time as real_time

    from starlette.testclient import TestClient

    from public_mcp import server

    class Counting(limits.ToolLimits):
        logged = 0

        def log_usage(self):
            type(self).logged += 1

    monkeypatch.setattr(limits, "USAGE_LOG_SECONDS", 0.05)
    monkeypatch.setenv("MCP_SECRET_SLUGS", '{"alice": "' + "a" * 43 + '"}')
    app = server.create_app(funnel_host="example.ts.net", tool_limits=Counting())
    with TestClient(app, base_url="https://example.ts.net"):
        deadline = real_time.monotonic() + 2
        while Counting.logged < 2 and real_time.monotonic() < deadline:
            real_time.sleep(0.02)
        assert Counting.logged >= 2
        running = Counting.logged
    assert Counting.logged == running + 1
