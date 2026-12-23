"""Tests for opt-in subscriber digest emails, personalization, unsubscribe links, and MCP tools."""

import hashlib
import json
import smtplib
from datetime import UTC, date, datetime
from importlib.resources import files
from types import SimpleNamespace

import psycopg
import pytest
from starlette.testclient import TestClient

from public_mcp import digest, server

TODAY = date(2026, 11, 29)
SECRET = "a" * 43
HEADERS = {"Accept": "application/json, text/event-stream"}


def _ts(hour: int) -> datetime:
    return datetime(2026, 11, 29, hour, 0, tzinfo=UTC)


def _sample_pool() -> digest.DigestPool:
    return digest.DigestPool(
        focus=[
            (
                "r/churning Daily Question Thread",
                [
                    {
                        "channel": "churning",
                        "kind": "comment",
                        "thread_id": "t3_q",
                        "title": "Question Thread - November 28, 2026",
                        "snippet": "Ink Preferred approval DP",
                        "score": 12,
                        "chatter": 2,
                        "url": "https://reddit.com/r/churning/q1",
                    }
                ],
            ),
            (
                digest._digest_backend().AWARDTRAVEL_HEADING,
                [
                    {
                        "channel": "awardtravel",
                        "kind": "post",
                        "thread_id": "t3_a",
                        "title": "ANA <sweet> spot",
                        "snippet": "",
                        "score": 25,
                        "chatter": 10,
                        "url": "https://reddit.com/r/awardtravel/a1",
                    }
                ],
            ),
        ],
        data_points=[
            {
                "channel": "churning",
                "kind": "comment",
                "thread_id": "t3_q",
                "title": "Question Thread - November 28, 2026",
                "snippet": "Duplicate focus item",
                "score": 12,
                "chatter": 2,
                "url": "https://reddit.com/r/churning/q1",
            },
            {
                "channel": "churning",
                "kind": "comment",
                "thread_id": "t3_dp",
                "title": "Data Point",
                "snippet": "Approved <b>instantly</b>",
                "score": 8,
                "chatter": 1,
                "url": "https://reddit.com/r/churning/dp1",
            },
        ],
        posts=[
            {
                "channel": "churning",
                "kind": "post",
                "thread_id": "t3_p1",
                "title": "New Sapphire offer",
                "snippet": "",
                "score": 40,
                "chatter": 15,
                "url": "https://reddit.com/r/churning/p1",
            }
        ],
        articles=[
            {
                "channel": "Doctor of Credit",
                "title": "General bank bonus",
                "url": "https://doc.test/bank",
                "created_at": _ts(10),
            },
            {
                "channel": "Frequent Miler",
                "title": "Venture X transfer update",
                "url": "https://fm.test/vx",
                "created_at": _ts(9),
            },
        ],
        new_reddit=14,
        nll_offers=[
            {
                "product": "Gold",
                "title": "Amex Gold 100k NLL",
                "source_url": "https://doc.test/nll",
                "link_urls": ["https://amex.test/nll"],
                "bonus_amount": 100000,
                "bonus_unit": "points",
                "spend_amount": 6000,
                "spend_months": 6,
                "dated_at": TODAY,
                "is_new": True,
            }
        ],
    )


def test_build_for_owner_personalizes_or_stays_generic():
    pool = _sample_pool()
    generic = digest.build_for_owner(pool, [], set())
    assert generic.cards == []
    assert [a["url"] for a in generic.articles] == ["https://doc.test/bank", "https://fm.test/vx"]
    assert all(not a["relevant"] for a in generic.articles)
    # Focus URL is excluded from data_points.
    assert [d["url"] for d in generic.data_points] == ["https://reddit.com/r/churning/dp1"]

    cards = [
        {
            "issuer": "Capital One",
            "product": "Venture X",
            "opened_on": date(2025, 11, 29),
            "closed_on": None,
            "annual_fee": 395,
            "counts_toward_524": True,
        }
    ]
    personal = digest.build_for_owner(pool, cards, {"https://doc.test/bank"})
    # Relevant card headline sorts first; already-sent URL is skipped.
    assert [a["url"] for a in personal.articles] == ["https://fm.test/vx"]
    assert personal.articles[0]["relevant"] is True
    # Shared pool wasn't mutated.
    assert "relevant" not in pool.articles[1]


def test_render_generic_vs_personalized_and_html_escaping():
    pool = _sample_pool()
    generic = digest.build_for_owner(pool, [], set())
    subject, text = digest.render_digest(
        generic, TODAY, unsubscribe_url="https://example.ts.net/digest/unsubscribe?token=tok123"
    )
    assert subject == "Churning Digest 11-29-2026"
    assert "NIGHTLY JOB" not in text
    assert "YOUR PORTFOLIO" not in text
    assert "mentions a card you hold" not in text
    assert "Save your cards in your connected AI app" in text
    assert "Unsubscribe: https://example.ts.net/digest/unsubscribe?token=tok123" in text

    html = digest.render_digest_html(
        generic, TODAY, unsubscribe_url="https://example.ts.net/digest/unsubscribe?token=tok123&x=1"
    )
    assert "Your portfolio" not in html
    assert "ANA &lt;sweet&gt; spot" in html
    assert "Approved &lt;b&gt;instantly&lt;/b&gt;" in html
    assert "<b>instantly</b>" not in html
    assert 'href="https://example.ts.net/digest/unsubscribe?token=tok123&amp;x=1"' in html

    cards = [
        {
            "issuer": "Capital One",
            "product": "Venture X",
            "opened_on": date(2025, 11, 29),
            "closed_on": None,
            "annual_fee": 395,
            "counts_toward_524": True,
        }
    ]
    personal = digest.build_for_owner(pool, cards, set())
    _, personal_text = digest.render_digest(personal, TODAY)
    assert "YOUR PORTFOLIO" in personal_text
    assert "5/24: 1/24" in personal_text
    assert "Capital One Venture X anniversary ($395 annual fee)" in personal_text
    assert "BLOG HEADLINES (* = mentions a card you hold)" in personal_text
    assert "* Frequent Miler: Venture X transfer update" in personal_text
    assert "Save your cards" not in personal_text

    personal_html = digest.render_digest_html(personal, TODAY)
    assert "Your portfolio" in personal_html
    assert "&#9733; " in personal_html


class _FakeSMTP:
    def __init__(self, host, port, timeout):
        self.host = host
        self.port = port
        self.messages = []
        self.fail_for = set()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def starttls(self):
        pass

    def login(self, user, password):
        self.login_args = (user, password)

    def send_message(self, msg):
        if msg["To"] in self.fail_for:
            raise smtplib.SMTPRecipientsRefused({msg["To"]: (550, b"user unknown")})
        self.messages.append(msg)


def test_send_digests_per_recipient_dedupe_and_error_isolation(monkeypatch):
    pool = _sample_pool()
    subscribers = [
        {"owner": "oauth-alice", "email": "alice@example.com"},
        {"owner": "oauth-bob", "email": "bob@example.com"},
    ]
    cards = [
        {
            "owner": "oauth-alice",
            "issuer": "Capital One",
            "product": "Venture X",
            "opened_on": date(2025, 11, 29),
            "closed_on": None,
            "annual_fee": 395,
            "counts_toward_524": True,
        }
    ]
    sent_rows = [("oauth-alice", "https://doc.test/bank")]
    tokens = {}
    recorded_sent = []

    class FakeCursor:
        def executemany(self, sql, params):
            assert "INSERT INTO public_mcp_auth.digest_sent" in sql
            recorded_sent.extend(params)

    class FakeConn:
        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def cursor(self):
            return FakeCursor()

        def execute(self, sql, params=()):
            self._rows = []
            if "FROM public_mcp_auth.users" in sql:
                self._rows = subscribers
            elif "FROM cards WHERE owner = ANY" in sql:
                self._rows = cards
            elif "FROM public_mcp_auth.digest_sent" in sql:
                self._rows = [{"owner": o, "url": u} for o, u in sent_rows]
            elif "INSERT INTO public_mcp_auth.digest_tokens" in sql:
                token_hash, owner, _ = params
                tokens[token_hash] = owner
            elif "DELETE FROM public_mcp_auth.digest_tokens WHERE token_hash" in sql:
                tokens.pop(params[0], None)
            return self

        def fetchall(self):
            return self._rows

    monkeypatch.setattr(digest, "_database_backend", lambda: SimpleNamespace(connect=lambda **kw: FakeConn()))
    monkeypatch.setattr(digest, "collect_pool", lambda conn, hours=36, today=None: pool)

    smtp_instance = _FakeSMTP("smtp.test", 587, 30)
    smtp_instance.fail_for.add("bob@example.com")
    smtp_cfg = digest.SmtpSettings("smtp.test", 587, "sender@example.com", "app-pw", "Churning <sender@example.com>")
    sent, failed = digest.send_digests(
        smtp_cfg, "example.ts.net", today=TODAY, smtp_factory=lambda *a, **kw: smtp_instance
    )

    assert (sent, failed) == (1, 1)
    assert len(smtp_instance.messages) == 1
    msg = smtp_instance.messages[0]
    assert msg["To"] == "alice@example.com"
    assert msg["From"] == "Churning <sender@example.com>"
    assert msg["List-Unsubscribe"].startswith("<https://example.ts.net/digest/unsubscribe?token=")
    assert msg["List-Unsubscribe-Post"] == "List-Unsubscribe=One-Click"
    # Bob's unused token was revoked; Alice's token hash is stored (not plaintext).
    assert list(tokens.values()) == ["oauth-alice"]
    raw_token = msg["List-Unsubscribe"].split("token=")[1].rstrip(">")
    assert raw_token not in tokens
    assert hashlib.sha256(raw_token.encode()).hexdigest() in tokens
    # Only Alice's URLs were recorded in digest_sent; Alice skipped https://doc.test/bank.
    assert all(owner == "oauth-alice" for owner, _ in recorded_sent)
    assert ("oauth-alice", "https://doc.test/bank") not in recorded_sent
    assert ("oauth-alice", "https://fm.test/vx") in recorded_sent


def test_unsubscribe_endpoint_get_post_and_errors(monkeypatch):
    raw_token = "unsub-secret-token"
    token_hash = hashlib.sha256(raw_token.encode()).hexdigest()
    state = {"tokens": {token_hash: "oauth-alice"}, "digest_enabled": {"oauth-alice": True}}

    class FakeConn:
        def __init__(self):
            self._row = None

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def execute(self, sql, params=()):
            self._row = None
            if "SELECT 1 FROM public_mcp_auth.digest_tokens" in sql:
                if params[0] in state["tokens"]:
                    self._row = {"?column?": 1}
            elif "DELETE FROM public_mcp_auth.digest_tokens WHERE token_hash" in sql:
                owner = state["tokens"].pop(params[0], None)
                if owner:
                    self._row = {"owner": owner}
            elif "UPDATE public_mcp_auth.users SET digest_enabled = false" in sql:
                state["digest_enabled"][params[0]] = False
            elif "DELETE FROM public_mcp_auth.digest_tokens WHERE owner" in sql:
                state["tokens"] = {k: v for k, v in state["tokens"].items() if v != params[0]}
            return self

        def fetchone(self):
            return self._row

    monkeypatch.setattr(digest, "_database_backend", lambda: SimpleNamespace(connect=lambda **kw: FakeConn()))
    monkeypatch.setenv("MCP_SECRET_SLUGS", json.dumps({"single": SECRET}))

    with TestClient(server.create_app(funnel_host="example.ts.net"), base_url="https://example.ts.net") as client:
        # Missing / invalid token rejected.
        assert client.get("/digest/unsubscribe").status_code == 400
        assert client.get("/digest/unsubscribe?token=wrong").status_code == 400

        # GET renders a confirmation form without unsubscribing (safe against link scanners).
        get_resp = client.get(f"/digest/unsubscribe?token={raw_token}")
        assert get_resp.status_code == 200
        assert get_resp.headers["cache-control"] == "no-store"
        assert get_resp.headers["x-frame-options"] == "DENY"
        assert '<form method="post" action="/digest/unsubscribe"' in get_resp.text
        assert 'name="token" value="unsub-secret-token"' in get_resp.text
        assert state["digest_enabled"]["oauth-alice"] is True

        # POST (form or RFC 8058 query param) unsubscribes and consumes the token.
        post_resp = client.post(f"/digest/unsubscribe?token={raw_token}", data={"List-Unsubscribe": "One-Click"})
        assert post_resp.status_code == 200
        assert state["digest_enabled"]["oauth-alice"] is False
        assert state["tokens"] == {}

        # Replaying the consumed token fails cleanly.
        assert client.post("/digest/unsubscribe", data={"token": raw_token}).status_code == 400

        # DB failure returns sanitized 503.
        def broken(**kw):
            raise psycopg.OperationalError("secret dsn")

        monkeypatch.setattr(digest, "_database_backend", lambda: SimpleNamespace(connect=broken))
        err = client.get(f"/digest/unsubscribe?token={raw_token}")
        assert err.status_code == 503
        assert "secret dsn" not in err.text


def test_digest_mcp_tools_owner_isolation_and_privacy(monkeypatch):
    users = {
        "oauth-alice": {"has_email": True, "digest_enabled": False, "disabled": False},
        "secret-bob": None,
        "oauth-disabled": {"has_email": True, "digest_enabled": True, "disabled": True},
    }
    cards_owners = {"oauth-alice"}

    class FakeConn:
        def __init__(self):
            self._row = None

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def execute(self, sql, params=()):
            self._row = None
            if "FROM public_mcp_auth.users" in sql:
                self._row = users.get(params[0])
            elif "SELECT EXISTS(SELECT 1 FROM cards" in sql:
                self._row = {"has_cards": params[0] in cards_owners}
            elif "UPDATE public_mcp_auth.users SET digest_enabled" in sql:
                enabled, owner = params
                users[owner]["digest_enabled"] = enabled
            return self

        def fetchone(self):
            return self._row

    monkeypatch.setattr(server, "_database_backend", lambda: SimpleNamespace(connect=lambda **kw: FakeConn()))

    get_alice, set_alice = server.digest_tools("oauth-alice")
    status = get_alice()
    assert status["eligible"] is True
    assert status["subscribed"] is False
    assert status["has_saved_cards"] is True
    assert "oauth-alice" not in json.dumps(status)

    sub = set_alice(True)
    assert sub["subscribed"] is True
    assert users["oauth-alice"]["digest_enabled"] is True

    unsub = set_alice(False)
    assert unsub["subscribed"] is False
    assert users["oauth-alice"]["digest_enabled"] is False

    # Secret-link-only user without OAuth email cannot subscribe.
    get_bob, set_bob = server.digest_tools("secret-bob")
    assert get_bob()["eligible"] is False
    with pytest.raises(Exception, match="OAuth"):
        set_bob(True)

    # Disabled user is blocked.
    get_dis, set_dis = server.digest_tools("oauth-disabled")
    with pytest.raises(Exception, match="disabled"):
        get_dis()
    with pytest.raises(Exception, match="disabled"):
        set_dis(True)

    # Tool schema never exposes owner or email arguments.
    monkeypatch.setenv("MCP_SECRET_SLUGS", json.dumps({"oauth-alice": SECRET}))
    with TestClient(server.create_app(funnel_host="example.ts.net"), base_url="https://example.ts.net") as client:
        tools = client.post(
            f"/{SECRET}/mcp",
            headers=HEADERS,
            json={"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}},
        ).json()["result"]["tools"]
        setter = next(t for t in tools if t["name"] == "set_digest_subscription")
        assert set(setter["inputSchema"]["properties"]) == {"enabled"}

    # Database error is sanitized.
    def broken(**kw):
        raise psycopg.OperationalError("postgresql://user:pw@host/db")

    monkeypatch.setattr(server, "_database_backend", lambda: SimpleNamespace(connect=broken))
    with pytest.raises(Exception, match="try again later") as exc:
        set_alice(True)
    assert "pw@host" not in str(exc.value)


def test_digest_cli_and_migrations(monkeypatch, capsys):
    assert digest.main(["--send"]) == 2  # missing FUNNEL_HOST
    monkeypatch.setenv("FUNNEL_HOST", "example.ts.net")
    assert digest.main(["--send"]) == 2  # missing SMTP
    assert "SMTP is not configured" in capsys.readouterr().err

    monkeypatch.setenv("SMTP_USER", "me@example.com")
    monkeypatch.setenv("SMTP_PASSWORD", "pw")
    monkeypatch.setattr(digest, "send_digests", lambda *a, **kw: (0, 0))
    assert digest.main(["--send"]) == 0
    assert "No active digest subscribers." in capsys.readouterr().out

    monkeypatch.setattr(digest, "preview_digest", lambda **kw: ("Churning Digest 11-29-2026", "Body"))
    assert digest.main([]) == 0
    assert "Subject: Churning Digest 11-29-2026" in capsys.readouterr().out

    # Verify migration ordering includes 003_digest_subscriptions.sql.
    migrations = sorted(f.name for f in files("public_mcp.migrations").iterdir() if f.name.endswith(".sql"))
    assert migrations[:3] == ["001_oauth.sql", "002_disabled_users.sql", "003_digest_subscriptions.sql"]


def test_send_digests_reuses_write_connection_and_purges_expired_once(monkeypatch):
    pool = _sample_pool()
    subscribers = [
        {"owner": "oauth-alice", "email": "alice@example.com"},
        {"owner": "oauth-bob", "email": "bob@example.com"},
        {"owner": "oauth-carol", "email": "carol@example.com"},
    ]
    connect_calls: list[bool] = []
    purge_calls = 0

    class FakeCursor:
        def executemany(self, sql, params):
            pass

    class Conn:
        closed = False
        broken = False
        autocommit = False

        def __init__(self):
            self._rows = []

        def cursor(self):
            return FakeCursor()

        def execute(self, sql, params=()):
            nonlocal purge_calls
            self._rows = []
            if "FROM public_mcp_auth.users" in sql:
                self._rows = subscribers
            elif "DELETE FROM public_mcp_auth.digest_tokens WHERE expires_at < now()" in sql:
                purge_calls += 1
            return self

        def fetchall(self):
            return self._rows

        def commit(self):
            pass

        def rollback(self):
            pass

        def close(self):
            self.closed = True

    def connect(*, read_only=False):
        connect_calls.append(read_only)
        return Conn()

    monkeypatch.setattr(digest, "_database_backend", lambda: SimpleNamespace(connect=connect))
    monkeypatch.setattr(digest, "collect_pool", lambda conn, hours=36, today=None: pool)

    smtp_instance = _FakeSMTP("smtp.test", 587, 30)
    smtp_instance.fail_for.add("bob@example.com")
    smtp_cfg = digest.SmtpSettings("smtp.test", 587, "sender@example.com", "app-pw", "Churning <sender@example.com>")
    sent, failed = digest.send_digests(
        smtp_cfg, "example.ts.net", today=TODAY, smtp_factory=lambda *a, **kw: smtp_instance
    )

    assert (sent, failed) == (2, 1)
    # Exactly one read-only connection and one read-write connection for all 3 subscribers.
    assert connect_calls == [True, False]
    assert purge_calls == 1


def test_digest_tools_reuse_pooled_connections(monkeypatch):
    connect_calls: list[bool] = []

    class Conn:
        closed = False
        broken = False
        autocommit = False

        def __init__(self):
            self._row = None

        def execute(self, sql, params=()):
            self._row = None
            if "FROM public_mcp_auth.users" in sql:
                self._row = {"has_email": True, "digest_enabled": True, "disabled": False}
            elif "SELECT EXISTS(SELECT 1 FROM cards" in sql:
                self._row = {"has_cards": False}
            return self

        def fetchone(self):
            return self._row

        def commit(self):
            pass

        def rollback(self):
            pass

        def close(self):
            self.closed = True

    def connect(*, read_only=False):
        connect_calls.append(read_only)
        return Conn()

    monkeypatch.setattr(server, "_database_backend", lambda: SimpleNamespace(connect=connect))
    get_sub, set_sub = server.digest_tools("oauth-alice")
    get_sub()
    get_sub()
    set_sub(True)
    set_sub(False)
    assert connect_calls == [True, False]


def test_polish_nll_ongoing_compact_promo_offers_preheader_and_word_trim():
    pool = _sample_pool()
    pool.nll_offers.append(
        {
            "product": "Platinum",
            "title": "Amex Platinum 175k NLL",
            "source_url": "https://doc.test/plat-nll",
            "link_urls": ["https://amex.test/old-plat-link"],
            "bonus_amount": 175000,
            "bonus_unit": "points",
            "spend_amount": 8000,
            "spend_months": 6,
            "dated_at": TODAY,
            "is_new": False,
        }
    )
    pool.promo_offers = [
        {
            "issuer": "Chase",
            "product": "Sapphire Preferred",
            "is_business": False,
            "bonus_points": 80000,
            "bonus_program": "chase_ur",
            "msr_amount": 4000,
            "msr_months": 3,
            "annual_fee": 95,
            "first_year_fee_waived": False,
            "historic_high_points": 80000,
            "source_url": "https://doc.test/csp",
            "observed_on": TODAY,
            "expires_on": None,
        }
    ]
    pool.data_points[1]["assessment_outcome"] = "retention_offer"
    pool.data_points[1]["snippet"] = " ".join(["approved"] * 40)

    data = digest.build_for_owner(pool, [], set())
    _, text = digest.render_digest(data, TODAY)
    html = digest.render_digest_html(data, TODAY)

    # New NLL keeps full link_urls; ongoing NLL is compact without repeating link_urls.
    assert "https://amex.test/nll" in text and "https://amex.test/nll" in html
    assert "Ongoing tracked NLLs" in text and "Ongoing tracked NLLs" in html
    assert "https://amex.test/old-plat-link" not in text
    assert "https://amex.test/old-plat-link" not in html

    # Elevated offers render with disclaimer.
    assert "ELEVATED OFFERS" in text and "Chase Sapphire Preferred: 80,000 chase_ur" in text
    assert "[historic high]" in text and digest.PROMO_NOTE in text
    assert "Elevated offers" in html and "https://doc.test/csp" in html

    # Assessment outcome tag and word-boundary snippet trim + preheader.
    assert "retention offer" in text and "retention offer" in html
    assert text.count("approved") < 40 and "…" in text
    assert "1 new NLL, 1 elevated offer, 1 data points, 2 blog headlines" in html


def test_collect_pool_uses_document_assessments_and_promotional_offers():
    queries = []

    class Conn:
        def execute(self, sql, params=None):
            queries.append(sql)
            return self

        def fetchall(self):
            return []

        def fetchone(self):
            return {"n": 0}

    pool = digest.collect_pool(Conn(), today=TODAY)
    assert pool.promo_offers == []
    ranked_queries = [q for q in queries if "LEFT JOIN document_assessments" in q]
    assert ranked_queries
    assert all(
        "da.content_hash = r.content_hash" in q
        and "coalesce(source_type, 'reddit') = 'reddit'" in q
        and "excluded_categories" in q
        and "(da.category = 'data_point') DESC" in q
        for q in ranked_queries
    )
    count_queries = [q for q in queries if q.startswith("SELECT count(*) AS n FROM documents")]
    assert count_queries and all("coalesce(source_type, 'reddit') = 'reddit'" in q for q in count_queries)
    assert any("FROM promotional_offers" in q for q in queries)


def _send_with(monkeypatch, smtp_factory, statements, subscribers=None, hours=36):
    subscribers = subscribers or [{"owner": "oauth-alice", "email": "alice@example.com"}]

    class FakeCursor:
        def executemany(self, sql, params):
            statements.append((sql, params))

    class Conn:
        closed = broken = autocommit = False

        def cursor(self):
            return FakeCursor()

        def execute(self, sql, params=()):
            statements.append((sql, params))
            self._rows = subscribers if "FROM public_mcp_auth.users" in sql else []
            return self

        def fetchall(self):
            return self._rows

        def commit(self):
            pass

        def rollback(self):
            pass

        def close(self):
            pass

    monkeypatch.setattr(digest, "_database_backend", lambda: SimpleNamespace(connect=lambda **kw: Conn()))
    monkeypatch.setattr(digest, "collect_pool", lambda conn, hours=36, today=None: _sample_pool())
    smtp_cfg = digest.SmtpSettings("smtp.test", 587, "sender@example.com", "app-pw", "sender@example.com")
    return digest.send_digests(smtp_cfg, "example.ts.net", hours=hours, today=TODAY, smtp_factory=smtp_factory)


def test_send_digests_prunes_old_sent_urls_outside_the_window(monkeypatch):
    """DIG-026: dedupe rows past the retention period are deleted, never within the run's window."""
    prune = "DELETE FROM public_mcp_auth.digest_sent WHERE sent_at < now() - make_interval(hours => %s)"
    for hours, keep in ((36, digest.SENT_RETENTION_DAYS * 24), (24 * 60, 24 * 60)):
        statements = []
        assert _send_with(monkeypatch, lambda *a, **kw: _FakeSMTP(*a, **kw), statements, hours=hours) == (1, 0)
        assert [params for sql, params in statements if sql == prune] == [(keep,)]


@pytest.mark.parametrize("stage", ["connect", "starttls", "login"])
def test_send_digests_reports_mail_server_failures_without_a_traceback(monkeypatch, capsys, stage):
    """DIG-027: a mail server that can't be reached fails every subscriber, writes nothing, and leaks nothing."""

    class BrokenSMTP(_FakeSMTP):
        def __init__(self, *args, **kwargs):
            if stage == "connect":
                raise ConnectionRefusedError("refused")
            super().__init__(*args, **kwargs)

        def starttls(self):
            if stage == "starttls":
                raise smtplib.SMTPNotSupportedError("no tls")

        def login(self, user, password):
            if stage == "login":
                raise smtplib.SMTPAuthenticationError(535, b"bad credentials for sender@example.com")

    statements = []
    subscribers = [
        {"owner": "oauth-alice", "email": "alice@example.com"},
        {"owner": "oauth-bob", "email": "bob@example.com"},
    ]
    assert _send_with(monkeypatch, BrokenSMTP, statements, subscribers=subscribers) == (0, 2)
    assert not any(sql.lstrip().startswith(("INSERT", "DELETE", "UPDATE")) for sql, _ in statements)
    err = capsys.readouterr().err
    assert "Could not connect to the mail server" in err
    assert "sender@example.com" not in err and "app-pw" not in err


def test_digest_cli_publishes_failures_and_exits_nonzero(monkeypatch, capsys):
    """DIG-024: any failed send exits 1 and publishes DigestFailures for the alarm."""
    published = []
    monkeypatch.setenv("FUNNEL_HOST", "example.ts.net")
    monkeypatch.setenv("SMTP_USER", "me@example.com")
    monkeypatch.setenv("SMTP_PASSWORD", "pw")
    monkeypatch.setattr(digest.metrics, "publish_digest_failures", published.append)
    monkeypatch.setattr(digest, "send_digests", lambda *a, **kw: (3, 2))
    assert digest.main(["--send"]) == 1
    assert published == [2]
    assert "Sent 3 digest(s), 2 failed" in capsys.readouterr().out
    monkeypatch.setattr(digest, "send_digests", lambda *a, **kw: (3, 0))
    assert digest.main(["--send"]) == 0
    assert published == [2]
