"""Unit tests for lightweight connection pooling and PostgresAuthStore reuse."""

import threading
import time

import psycopg
import pytest

from public_mcp import auth
from public_mcp.db_pool import ConnectionPool


class FakeDbConn:
    def __init__(self, row=(None,)):
        self.closed = False
        self.broken = False
        self.autocommit = False
        self.commits = 0
        self.rollbacks = 0
        self._row = row
        self.queries = []

    def commit(self):
        self.commits += 1

    def rollback(self):
        self.rollbacks += 1

    def close(self):
        self.closed = True

    def cursor(self, row_factory=None):
        return self

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def execute(self, sql, params=()):
        self.queries.append((sql, params))
        return self

    def fetchone(self):
        return self._row

    @property
    def description(self):
        return ("col",)


def test_connection_pool_reuses_and_commits():
    created = []

    def factory():
        c = FakeDbConn()
        created.append(c)
        return c

    pool = ConnectionPool(factory, max_size=2)
    with pool.connection() as c1:
        c1.execute("SELECT 1")
    with pool.connection() as c2:
        assert c2 is c1
        c2.execute("SELECT 2")

    assert len(created) == 1
    assert c1.commits == 2
    assert c1.rollbacks == 0
    assert not c1.closed

    pool.close()
    assert c1.closed
    with pytest.raises(psycopg.OperationalError, match="closed"):
        with pool.connection():
            pass


def test_connection_pool_rollback_and_discard_on_operational_error():
    created = []

    def factory():
        c = FakeDbConn()
        created.append(c)
        return c

    pool = ConnectionPool(factory, max_size=2)

    # Non-connection error rolls back but keeps connection in pool.
    with pytest.raises(ValueError):
        with pool.connection() as c1:
            raise ValueError("bad input")
    assert c1.rollbacks == 1
    assert not c1.closed

    # Connection error rolls back, closes, and discards connection.
    with pytest.raises(psycopg.OperationalError):
        with pool.connection() as c2:
            assert c2 is c1
            raise psycopg.OperationalError("connection reset")
    assert c1.rollbacks == 2
    assert c1.closed

    # Next checkout opens a fresh connection.
    with pool.connection() as c3:
        assert c3 is not c1
    assert len(created) == 2


def test_connection_pool_recycles_expired_and_closed_connections():
    created = []

    def factory():
        c = FakeDbConn()
        created.append(c)
        return c

    pool = ConnectionPool(factory, max_size=2, max_lifetime=0.01)
    with pool.connection() as c1:
        pass
    time.sleep(0.02)
    with pool.connection() as c2:
        assert c2 is not c1
    assert c1.closed
    assert len(created) == 2

    # Manually closed connection is also replaced.
    c2.closed = True
    with pool.connection() as c3:
        assert c3 is not c2
    assert len(created) == 3


def test_connection_pool_bounds_concurrency_and_times_out():
    created = []

    def factory():
        c = FakeDbConn()
        created.append(c)
        return c

    pool = ConnectionPool(factory, max_size=2, timeout=0.05)
    entered = threading.Event()
    release = threading.Event()

    def hold_one():
        with pool.connection():
            entered.set()
            release.wait(timeout=2.0)

    t = threading.Thread(target=hold_one)
    t.start()
    assert entered.wait(timeout=1.0)
    try:
        with pool.connection():
            with pytest.raises(psycopg.OperationalError, match="Timed out"):
                with pool.connection():
                    pass
    finally:
        release.set()
        t.join(timeout=2.0)
    assert len(created) == 2


def test_postgres_auth_store_reuses_pooled_connection():
    created = []

    def factory():
        c = FakeDbConn(row=({"k": "v"},))
        created.append(c)
        return c

    store = auth.PostgresAuthStore(factory)
    store.put("pending", "h1", {"a": 1}, 1234.0)
    assert store.get("client", "h2") == {"k": "v"}
    assert store.count("client") == {"k": "v"}
    store._one("SELECT 1", ())
    assert len(created) == 1
    assert created[0].commits == 4
    store.close()
    assert created[0].closed


def test_connection_pool_closes_connections_idle_too_long():
    created = []

    def factory():
        c = FakeDbConn()
        created.append(c)
        return c

    pool = ConnectionPool(factory, max_size=2, max_idle=0.01)
    with pool.connection():
        pass
    time.sleep(0.02)
    with pool.connection():
        pass
    assert len(created) == 2
    assert created[0].closed


def test_pool_size_defaults_small_and_reads_env(monkeypatch):
    from public_mcp import db_pool

    monkeypatch.delenv("DB_POOL_SIZE", raising=False)
    assert db_pool.pool_size_from_env() == 2
    monkeypatch.setenv("DB_POOL_SIZE", "5")
    assert db_pool.pool_size_from_env() == 5
    monkeypatch.setenv("DB_POOL_SIZE", "nope")
    assert db_pool.pool_size_from_env() == 2


def test_get_pool_is_stable_for_bound_methods():
    from public_mcp import db_pool

    class Backend:
        def connect(self, *, read_only=False):
            return FakeDbConn()

    backend = Backend()
    first = db_pool.get_pool(backend, read_only=True)
    assert db_pool.get_pool(backend, read_only=True) is first
    assert db_pool.get_pool(backend, read_only=False) is not first
    db_pool.close_all_pools()
    assert db_pool.get_pool(backend, read_only=True) is not first
