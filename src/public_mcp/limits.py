"""Abuse limits for a server anyone can sign up to, running on a home machine.

- Per-IP rate limits on every HTTP route, stricter on the unauthenticated OAuth endpoints that write rows.
- Per-owner tool quotas (per minute and per day), so one account can't monopolize the machine.
- A cap on concurrent research tool calls, which run searches and embeddings on the host.

State is in memory: the server runs as a single process, and a restart only resets counters.
"""

import functools
import inspect
import json
import logging
import os
import threading
import time
from collections import OrderedDict
from collections.abc import Callable
from contextlib import contextmanager
from dataclasses import asdict, dataclass

from mcp.server.mcpserver.exceptions import ToolError
from starlette.types import ASGIApp, Receive, Scope, Send

from public_mcp import metrics

_log = logging.getLogger(__name__)
_LOOPBACK = {"127.0.0.1", "::1", "localhost"}


class RateLimiter:
    """Token bucket per key: `capacity` requests, refilled evenly over `period` seconds. Thread-safe.

    Memory is bounded: past `max_keys`, the least recently seen keys are forgotten (treated as fresh).
    """

    def __init__(
        self, capacity: int, period: float, *, max_keys: int = 50_000, clock: Callable[[], float] = time.monotonic
    ):
        self.capacity, self.rate = float(capacity), capacity / period
        self.max_keys, self.clock = max_keys, clock
        self._buckets: OrderedDict[str, tuple[float, float]] = OrderedDict()
        self._lock = threading.Lock()

    def hit(self, key: str) -> float:
        """Spend one token. Returns 0 when allowed, otherwise the seconds until a token is available."""
        now = self.clock()
        with self._lock:
            tokens, last = self._buckets.pop(key, (self.capacity, now))
            tokens = min(self.capacity, tokens + (now - last) * self.rate)
            wait = 0.0
            if tokens >= 1:
                tokens -= 1
            else:
                wait = (1 - tokens) / self.rate
            self._buckets[key] = (tokens, now)
            while len(self._buckets) > self.max_keys:
                self._buckets.popitem(last=False)
            return wait


def _int_env(name: str, default: int) -> int:
    raw = os.environ.get(name, "").strip()
    if not raw:
        return default
    if not raw.isdigit() or int(raw) < 1:
        raise ValueError(f"{name} must be a positive integer")
    return int(raw)


# (path prefix, requests, period seconds). Per client IP; the first matching prefix wins.
HTTP_RULES = (
    ("/register", 10, 60 * 60),
    ("/authorize", 30, 10 * 60),
    ("/oauth/callback", 30, 10 * 60),
    ("/token", 60, 10 * 60),
    ("/revoke", 30, 10 * 60),
    ("/digest/unsubscribe", 30, 10 * 60),
    ("/", 240, 60),
)
# Across all clients, bounding how fast unauthenticated requests can add database rows.
GLOBAL_RULES = (
    ("/register", 500, 24 * 60 * 60),
    ("/authorize", 2_000, 60 * 60),
)
UNLIMITED_PATHS = {"/health"}


def client_ip(scope: Scope) -> str:
    """The caller's address. Behind Tailscale Funnel the peer is the local tailscaled, which appends the real
    client address to X-Forwarded-For; only the rightmost entry is trusted, and only from a loopback peer."""
    peer = (scope.get("client") or ("unknown", 0))[0]
    if peer in _LOOPBACK:
        for name, value in scope.get("headers") or ():
            if name == b"x-forwarded-for":
                forwarded = value.decode("latin-1").split(",")[-1].strip()
                if forwarded:
                    return forwarded
    return peer


class HttpRateLimits:
    """ASGI middleware answering 429 with Retry-After once an IP (or everyone) exceeds a route's limit."""

    def __init__(self, app: ASGIApp, *, clock: Callable[[], float] = time.monotonic):
        self.app = app
        self.per_ip = [(prefix, RateLimiter(n, period, clock=clock)) for prefix, n, period in HTTP_RULES]
        self.overall = [(prefix, RateLimiter(n, period, clock=clock)) for prefix, n, period in GLOBAL_RULES]

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or scope["path"] in UNLIMITED_PATHS:
            await self.app(scope, receive, send)
            return
        path, ip = scope["path"], client_ip(scope)
        wait = next((limiter.hit(ip) for prefix, limiter in self.per_ip if path.startswith(prefix)), 0.0)
        if not wait:
            wait = next((limiter.hit("*") for prefix, limiter in self.overall if path.startswith(prefix)), 0.0)
        if wait:
            await _too_many_requests(send, wait)
            return
        await self.app(scope, receive, send)


async def _too_many_requests(send: Send, wait: float) -> None:
    body = json.dumps({"error": "rate_limited", "error_description": "Too many requests; try again later."}).encode()
    await send(
        {
            "type": "http.response.start",
            "status": 429,
            "headers": [
                (b"content-type", b"application/json"),
                (b"retry-after", str(max(1, round(wait))).encode()),
                (b"cache-control", b"no-store"),
            ],
        }
    )
    await send({"type": "http.response.body", "body": body})


@dataclass
class ToolCounters:
    """Per-tool aggregate outcome counters (no queries, owners, or PII)."""

    calls: int = 0
    empty: int = 0
    errors: int = 0
    rate_limited: int = 0

    def increment(self, *, calls: int = 0, empty: int = 0, errors: int = 0, rate_limited: int = 0) -> None:
        self.calls += calls
        self.empty += empty
        self.errors += errors
        self.rate_limited += rate_limited


_EMPTY_LIST_KEYS = ("results", "cards", "offers", "programs", "documents", "routes", "deadlines")


def _is_empty_result(result: object) -> bool:
    if not isinstance(result, dict):
        return False
    if result.get("count") == 0:
        return True
    for key in _EMPTY_LIST_KEYS:
        if key in result and isinstance(result[key], list) and len(result[key]) == 0:
            return True
    return False


@dataclass
class ToolLimits:
    """Per-owner tool quotas plus a cap on concurrent research calls.

    Telemetry tracks `rate_limited` rejections separately from `calls` (which count invocations that
    passed rate limiting).
    """

    per_minute: int = 30
    per_day: int = 1_000
    concurrent_research: int = 4
    research_wait: float = 15.0
    clock: Callable[[], float] = time.monotonic

    def __post_init__(self):
        self._minute = RateLimiter(self.per_minute, 60, clock=self.clock)
        self._day = RateLimiter(self.per_day, 24 * 60 * 60, clock=self.clock)
        self._research = threading.BoundedSemaphore(self.concurrent_research)
        self._telemetry_lock = threading.Lock()
        self._telemetry: dict[str, ToolCounters] = {}
        self._alerted_errors: dict[str, int] = {}

    def _record(
        self, tool_name: str, *, calls: int = 0, empty: int = 0, errors: int = 0, rate_limited: int = 0
    ) -> None:
        with self._telemetry_lock:
            self._telemetry.setdefault(tool_name, ToolCounters()).increment(
                calls=calls, empty=empty, errors=errors, rate_limited=rate_limited
            )

    def telemetry_snapshot(self) -> dict[str, dict[str, int]]:
        """Return aggregate per-tool outcome counts without any user or query identifiers."""
        with self._telemetry_lock:
            return {name: asdict(self._telemetry[name]) for name in sorted(self._telemetry)}

    def check_error_spikes(self, *, min_calls: int = 5, error_rate: float = 0.2) -> list[tuple[str, int, int]]:
        """Return (tool_name, errors, calls) for tools newly crossing the error-rate threshold."""
        spiked: list[tuple[str, int, int]] = []
        with self._telemetry_lock:
            for name, c in sorted(self._telemetry.items()):
                if c.calls >= min_calls and c.errors / c.calls >= error_rate:
                    if c.errors > self._alerted_errors.get(name, 0):
                        self._alerted_errors[name] = c.errors
                        spiked.append((name, c.errors, c.calls))
        return spiked

    def _alert_error_spikes(self) -> None:
        spikes = self.check_error_spikes()
        for name, errors, calls in spikes:
            _log.warning("Tool %s error rate spike: %d/%d calls failed", name, errors, calls)
        if spikes:
            threading.Thread(target=metrics.publish_tool_errors, args=(len(spikes),), daemon=True).start()

    @classmethod
    def from_env(cls) -> "ToolLimits":
        return cls(
            per_minute=_int_env("TOOL_CALLS_PER_MINUTE", cls.per_minute),
            per_day=_int_env("TOOL_CALLS_PER_DAY", cls.per_day),
            concurrent_research=_int_env("CONCURRENT_RESEARCH_CALLS", cls.concurrent_research),
        )

    def check(self, owner: str) -> None:
        if wait := self._minute.hit(owner):
            raise ToolError(f"Too many requests. Please wait about {max(1, round(wait))} seconds and try again.")
        if self._day.hit(owner):
            raise ToolError("This account reached its daily usage limit. It resets over the next 24 hours.")

    @contextmanager
    def research_slot(self):
        if not self._research.acquire(timeout=self.research_wait):
            raise ToolError("The research service is busy right now. Please try again in a minute.")
        try:
            yield
        finally:
            self._research.release()

    def wrap(self, fn: Callable, owner: Callable[[], str], *, research: bool) -> Callable:
        """`fn` with quotas applied. Keeps its name, docstring, and signature, which define the MCP tool."""
        if inspect.iscoroutinefunction(fn):
            raise TypeError(f"{fn.__name__}: limits support sync tools only")

        tool_name = fn.__name__

        @functools.wraps(fn)
        def limited(*args, **kwargs):
            try:
                self.check(owner())
            except ToolError:
                self._record(tool_name, rate_limited=1)
                raise
            try:
                if not research:
                    result = fn(*args, **kwargs)
                else:
                    with self.research_slot():
                        result = fn(*args, **kwargs)
            except Exception:
                self._record(tool_name, calls=1, errors=1)
                self._alert_error_spikes()
                raise
            self._record(tool_name, calls=1, empty=1 if _is_empty_result(result) else 0)
            return result

        return limited
