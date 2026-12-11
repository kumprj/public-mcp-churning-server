"""Lightweight, thread-safe PostgreSQL connection pool for psycopg connections."""

from __future__ import annotations

import os
import threading
import time
from collections import deque
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Any

import psycopg

# The `public_mcp` role allows 20 connections. Each process has up to three pools (auth store, plus one
# read-only and one read-write pool for adapter helpers) and up to CONCURRENT_RESEARCH_CALLS unpooled
# upstream research connections, so keep each pool small: 3 x 2 + 4 leaves room for a second instance.
DEFAULT_POOL_SIZE = 2
DEFAULT_MAX_IDLE = 300.0


def pool_size_from_env() -> int:
    """Per-pool connection cap from DB_POOL_SIZE (default 2)."""
    try:
        return max(1, int(os.environ.get("DB_POOL_SIZE", DEFAULT_POOL_SIZE)))
    except ValueError:
        return DEFAULT_POOL_SIZE


@dataclass
class _Pooled:
    conn: Any
    created_at: float
    idle_since: float = 0.0


def _close_quietly(conn: Any) -> None:
    close = getattr(conn, "close", None)
    if callable(close):
        try:
            close()
        except Exception:
            pass


def _is_usable(item: _Pooled, max_lifetime: float, max_idle: float) -> bool:
    conn = item.conn
    if getattr(conn, "closed", False) or getattr(conn, "broken", False):
        return False
    now = time.monotonic()
    if max_lifetime > 0 and (now - item.created_at) > max_lifetime:
        return False
    if max_idle > 0 and item.idle_since and (now - item.idle_since) > max_idle:
        return False
    info = getattr(conn, "info", None)
    if info is not None:
        status = getattr(info, "transaction_status", None)
        if status is not None and status != psycopg.pq.TransactionStatus.IDLE:
            try:
                conn.rollback()
            except Exception:
                return False
            if getattr(conn, "closed", False) or getattr(conn, "broken", False):
                return False
    return True


def commit_if_supported(conn: Any) -> None:
    """Commit the current transaction on a real connection without closing it."""
    if hasattr(conn, "commit") and not getattr(conn, "autocommit", False):
        conn.commit()


class ConnectionPool:
    """Thread-safe, bounded pool of lazily opened database connections."""

    def __init__(
        self,
        connect: Callable[[], Any],
        *,
        max_size: int | None = None,
        max_lifetime: float = 1800.0,
        max_idle: float = DEFAULT_MAX_IDLE,
        timeout: float = 10.0,
    ) -> None:
        if max_size is None:
            max_size = pool_size_from_env()
        if max_size < 1:
            raise ValueError("max_size must be at least 1")
        self._connect = connect
        self._max_size = max_size
        self._max_lifetime = max_lifetime
        self._max_idle = max_idle
        self._timeout = timeout
        self._cond = threading.Condition()
        self._idle: deque[_Pooled] = deque()
        self._total = 0
        self._closed = False

    def _acquire(self) -> _Pooled:
        deadline = time.monotonic() + self._timeout
        while True:
            to_close: list[Any] = []
            create_new = False
            with self._cond:
                if self._closed:
                    raise psycopg.OperationalError("Connection pool is closed.")
                while self._idle:
                    item = self._idle.pop()
                    if _is_usable(item, self._max_lifetime, self._max_idle):
                        for stale in to_close:
                            _close_quietly(stale)
                        return item
                    self._total -= 1
                    to_close.append(item.conn)
                if self._total < self._max_size:
                    self._total += 1
                    create_new = True
                else:
                    remaining = deadline - time.monotonic()
                    if remaining <= 0:
                        raise psycopg.OperationalError("Timed out waiting for a database connection.")
                    self._cond.wait(timeout=remaining)

            for stale in to_close:
                _close_quietly(stale)

            if create_new:
                try:
                    conn = self._connect()
                except BaseException:
                    with self._cond:
                        self._total -= 1
                        self._cond.notify()
                    raise
                return _Pooled(conn, time.monotonic())

    def _release(self, item: _Pooled, *, discard: bool) -> None:
        conn = item.conn
        expired = self._max_lifetime > 0 and (time.monotonic() - item.created_at) > self._max_lifetime
        unhealthy = getattr(conn, "closed", False) or getattr(conn, "broken", False)
        should_close = discard or expired or unhealthy
        with self._cond:
            if self._closed or should_close:
                self._total -= 1
                self._cond.notify()
                close_conn = True
            else:
                item.idle_since = time.monotonic()
                self._idle.append(item)
                self._cond.notify()
                close_conn = False
        if close_conn:
            _close_quietly(conn)

    @contextmanager
    def connection(self) -> Iterator[Any]:
        """Borrow a connection from the pool, committing on clean exit and rolling back on error."""
        item = self._acquire()
        conn = item.conn
        discard = False
        if hasattr(conn, "commit") and hasattr(conn, "rollback"):
            try:
                yield conn
            except BaseException as exc:
                try:
                    conn.rollback()
                except Exception:
                    discard = True
                if isinstance(exc, (psycopg.OperationalError, psycopg.InterfaceError)):
                    discard = True
                raise
            else:
                if not getattr(conn, "autocommit", False):
                    try:
                        conn.commit()
                    except Exception:
                        discard = True
                        raise
            finally:
                self._release(item, discard=discard)
        else:
            try:
                with conn:
                    yield conn
            except BaseException as exc:
                if isinstance(exc, (psycopg.OperationalError, psycopg.InterfaceError)):
                    discard = True
                raise
            finally:
                self._release(item, discard=discard)

    def close(self) -> None:
        """Close all idle connections and prevent new checkouts."""
        with self._cond:
            self._closed = True
            idle = list(self._idle)
            self._idle.clear()
            self._total -= len(idle)
            self._cond.notify_all()
        for item in idle:
            _close_quietly(item.conn)


_POOLS_LOCK = threading.Lock()
# Keyed by the connect callable itself (held strongly), so bound methods and closures stay stable keys.
_POOLS: dict[tuple[Callable[..., Any], bool], ConnectionPool] = {}


def get_pool(db_backend: Any, *, read_only: bool) -> ConnectionPool:
    """Return the shared ConnectionPool for `db_backend.connect` in the given read_only mode."""
    connect_fn = db_backend.connect
    key = (connect_fn, read_only)
    with _POOLS_LOCK:
        pool = _POOLS.get(key)
        if pool is None:
            pool = ConnectionPool(lambda: connect_fn(read_only=read_only))
            _POOLS[key] = pool
        return pool


def close_all_pools() -> None:
    """Close and forget every shared pool (on server shutdown, and between tests)."""
    with _POOLS_LOCK:
        pools = list(_POOLS.values())
        _POOLS.clear()
    for pool in pools:
        pool.close()


@contextmanager
def pooled_connection(db_backend: Any, *, read_only: bool) -> Iterator[Any]:
    """Borrow a pooled connection from `db_backend.connect(read_only=read_only)`."""
    with get_pool(db_backend, read_only=read_only).connection() as conn:
        yield conn
