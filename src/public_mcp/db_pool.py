"""Lightweight, thread-safe PostgreSQL connection pool for psycopg connections."""

from __future__ import annotations

import threading
import time
import weakref
from collections import deque
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from typing import Any

import psycopg


def _close_quietly(conn: Any) -> None:
    close = getattr(conn, "close", None)
    if callable(close):
        try:
            close()
        except Exception:
            pass


def _is_usable(conn: Any, created_at: float, max_lifetime: float) -> bool:
    if getattr(conn, "closed", False) or getattr(conn, "broken", False):
        return False
    if max_lifetime > 0 and (time.monotonic() - created_at) > max_lifetime:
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
        max_size: int = 8,
        max_lifetime: float = 1800.0,
        timeout: float = 10.0,
    ) -> None:
        if max_size < 1:
            raise ValueError("max_size must be at least 1")
        self._connect = connect
        self._max_size = max_size
        self._max_lifetime = max_lifetime
        self._timeout = timeout
        self._cond = threading.Condition()
        self._idle: deque[tuple[Any, float]] = deque()
        self._total = 0
        self._closed = False

    def _acquire(self) -> tuple[Any, float]:
        deadline = time.monotonic() + self._timeout
        while True:
            to_close: list[Any] = []
            create_new = False
            with self._cond:
                if self._closed:
                    raise psycopg.OperationalError("Connection pool is closed.")
                while self._idle:
                    conn, created_at = self._idle.pop()
                    if _is_usable(conn, created_at, self._max_lifetime):
                        for stale in to_close:
                            _close_quietly(stale)
                        return conn, created_at
                    self._total -= 1
                    to_close.append(conn)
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
                return conn, time.monotonic()

    def _release(self, conn: Any, created_at: float, *, discard: bool) -> None:
        expired = self._max_lifetime > 0 and (time.monotonic() - created_at) > self._max_lifetime
        unhealthy = getattr(conn, "closed", False) or getattr(conn, "broken", False)
        should_close = discard or expired or unhealthy
        with self._cond:
            if self._closed or should_close:
                self._total -= 1
                self._cond.notify()
                close_conn = True
            else:
                self._idle.append((conn, created_at))
                self._cond.notify()
                close_conn = False
        if close_conn:
            _close_quietly(conn)

    @contextmanager
    def connection(self) -> Iterator[Any]:
        """Borrow a connection from the pool, committing on clean exit and rolling back on error."""
        conn, created_at = self._acquire()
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
                self._release(conn, created_at, discard=discard)
        else:
            try:
                with conn:
                    yield conn
            except BaseException as exc:
                if isinstance(exc, (psycopg.OperationalError, psycopg.InterfaceError)):
                    discard = True
                raise
            finally:
                self._release(conn, created_at, discard=discard)

    def close(self) -> None:
        """Close all idle connections and prevent new checkouts."""
        with self._cond:
            self._closed = True
            idle = list(self._idle)
            self._idle.clear()
            self._total -= len(idle)
            self._cond.notify_all()
        for conn, _ in idle:
            _close_quietly(conn)


_POOLS_LOCK = threading.Lock()
_POOLS: dict[tuple[int, bool], tuple[weakref.ref[Any], ConnectionPool]] = {}


def get_pool(db_backend: Any, *, read_only: bool) -> ConnectionPool:
    """Return a shared ConnectionPool keyed by the backend's connect callable and read_only mode."""
    connect_fn = db_backend.connect
    key = (id(connect_fn), read_only)
    with _POOLS_LOCK:
        entry = _POOLS.get(key)
        if entry is not None:
            ref, pool = entry
            if ref() is connect_fn:
                return pool
        # Prune any dead entries from replaced test doubles.
        for k in [k for k, (r, _) in _POOLS.items() if r() is None]:
            _, dead_pool = _POOLS.pop(k)
            dead_pool.close()
        pool = ConnectionPool(lambda fn=connect_fn, ro=read_only: fn(read_only=ro))
        _POOLS[key] = (weakref.ref(connect_fn), pool)
        return pool


@contextmanager
def pooled_connection(db_backend: Any, *, read_only: bool) -> Iterator[Any]:
    """Borrow a pooled connection from `db_backend.connect(read_only=read_only)`."""
    yield_pool = get_pool(db_backend, read_only=read_only)
    with yield_pool.connection() as conn:
        yield conn
