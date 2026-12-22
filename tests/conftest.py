"""Unit tests isolate the private backend and never read deployment configuration."""

import re
from types import SimpleNamespace

import pytest
from mcp.types import ToolAnnotations

from public_mcp import db_pool, digest, server


def unavailable(*args, **kwargs):
    raise AssertionError("Unit tests must mock database and research calls")


@pytest.fixture(autouse=True)
def fresh_db_pools():
    """Shared pools hold connections from test doubles; drop them so tests never share connections."""
    db_pool.close_all_pools()
    yield
    db_pool.close_all_pools()


@pytest.fixture(autouse=True)
def isolated_backend(monkeypatch):
    backend = SimpleNamespace(
        READ_ONLY=ToolAnnotations(readOnlyHint=True, openWorldHint=False),
        _query=unavailable,
        _f=lambda value: None if value is None else float(value),
    )

    def research_tool(name):
        def tool() -> dict:
            """Test double for upstream tool registration; never queries research data."""
            return unavailable()

        tool.__name__ = name
        return tool

    for name in server.PUBLIC_TOOLS:
        setattr(backend, name, research_tool(name))
    database = SimpleNamespace(connect=unavailable)
    monkeypatch.setattr(server, "_research_backend", lambda: backend)
    monkeypatch.setattr(server, "_database_backend", lambda: database)
    balances = SimpleNamespace(list_programs=unavailable, get_balances=unavailable, set_balances=unavailable)
    monkeypatch.setattr(server, "_balances_backend", lambda: balances)
    # Recommendations read saved inquiries, so "none saved" is the default rather than unavailable.
    inquiries = SimpleNamespace(
        get_inquiries=lambda owner: [],
        summary=unavailable,
        record_inquiries=unavailable,
        delete_inquiry=unavailable,
    )
    monkeypatch.setattr(server, "_inquiries_backend", lambda: inquiries)
    cards = SimpleNamespace(
        get_cards=lambda owner, include_closed=False: [
            {k: (backend._f(v) if k in {"annual_fee", "msr_amount", "msr_spent"} else v) for k, v in row.items()}
            for row in backend._query(
                "SELECT id, issuer, product, is_business, counts_toward_524, opened_on, closed_on, annual_fee, "
                "bonus_points, bonus_program, msr_amount, msr_deadline, msr_spent, bonus_received_on, notes "
                "FROM cards WHERE owner = %s AND (%s OR closed_on IS NULL) ORDER BY opened_on DESC",
                (owner, include_closed),
            )
        ],
        update_card=unavailable,
        delete_card=unavailable,
    )
    monkeypatch.setattr(server, "_cards_backend", lambda: cards)
    insights = SimpleNamespace(
        five_24=unavailable,
        application_rules=unavailable,
        next_card_recommendation=unavailable,
        application_roadmap=unavailable,
        card_renewal=unavailable,
        transfer_routes=unavailable,
        elite_status_plan=unavailable,
        deadlines=unavailable,
        active_offers=unavailable,
    )
    monkeypatch.setattr(server, "_insights_backend", lambda: insights)
    monkeypatch.setattr(server, "_quality_backend", lambda: SimpleNamespace(report_content=unavailable))
    monkeypatch.setattr(server, "load_dotenv", lambda *args, **kwargs: None)
    monkeypatch.setattr(digest, "_database_backend", lambda: database)
    monkeypatch.setattr(digest, "load_dotenv", lambda *args, **kwargs: None)

    stop_words = {"card", "cards", "chase", "amex", "capital", "one", "unknown", "product", "experian"}

    def portfolio_keywords(cards_list):
        words = set()
        for c in cards_list:
            if c.get("closed_on") is not None:
                continue
            for w in re.findall(r"[a-z][a-z']+", c["product"].lower()):
                if len(w) >= 4 and w not in stop_words:
                    words.add(w)
        return words

    def is_relevant(title, keywords):
        lowered = title.lower()
        return any(re.search(rf"\b{re.escape(k)}\b", lowered) for k in keywords)

    def group_by_thread(items):
        groups = {}
        for item in items:
            groups.setdefault(item.get("thread_id") or item["url"], []).append(item)
        return [item for group in groups.values() for item in group]

    def portfolio_lines(cards_list, today):
        open_recent = [c for c in cards_list if c.get("counts_toward_524", True)]
        lines = [f"5/24: {len(open_recent)}/24"]
        anniversaries = [
            f"- {today.isoformat()}  {c['issuer']} {c['product']} anniversary"
            + (f" (${float(c['annual_fee']):,.0f} annual fee)" if c.get("annual_fee") else "")
            for c in cards_list
            if c.get("closed_on") is None and not c["product"].startswith("Unknown product")
        ]
        if anniversaries:
            lines.append("Coming up:")
            lines.extend(anniversaries)
        else:
            lines.append("Nothing coming up in the next 30 days.")
        return lines

    def nll_offer_text(n):
        label = f"Amex {n['product']}" if n.get("product") else "Amex (see post)"
        if n.get("bonus_amount") is not None:
            return f"{label}: {float(n['bonus_amount']):,.0f} {n.get('bonus_unit') or 'points'}"
        return label

    digest_backend = SimpleNamespace(
        WINDOW_HOURS=36,
        TOP_DATA_POINTS=5,
        TOP_POSTS=5,
        TOP_ARTICLES=8,
        TOP_NLL=10,
        TOP_FOCUS=3,
        DAILY_THREAD_HOURS=72,
        SNIPPET_CHARS=220,
        FOCUS_SNIPPET_CHARS=450,
        MEGATHREAD=r"megathread|thread - |weekly - ",
        DAILY_THREADS=(
            ("r/churning Daily Question Thread", "churning", ("Question Thread", "Daily Question Thread")),
            ("r/churning News and Updates Thread", "churning", ("News and Updates Thread",)),
        ),
        AWARDTRAVEL_HEADING="r/awardtravel (posts and megathread comments)",
        daily_thread_titles=lambda prefixes, day: sorted(
            f"{p} - {day:%B} {day.day}, {day.year}".lower() for p in prefixes
        ),
        group_by_thread=group_by_thread,
        portfolio_keywords=portfolio_keywords,
        is_relevant=is_relevant,
        nll_offer_text=nll_offer_text,
        portfolio_lines=portfolio_lines,
    )
    monkeypatch.setattr(digest, "_digest_backend", lambda: digest_backend)
    monkeypatch.setattr(digest, "_reddit_backend", lambda: SimpleNamespace(SUBREDDITS={"churning": 1, "united": 5}))
    monkeypatch.setattr(
        digest,
        "_rules_backend",
        lambda: SimpleNamespace(NLL_NOTE="Verify targeted NLL offers with Amex before applying."),
    )
    monkeypatch.setenv("MCP_PORTFOLIO_OWNERS", "[]")
    for name in ("DOMAIN", "USER_POOL_ID", "CLIENT_ID", "CLIENT_SECRET"):
        monkeypatch.delenv(f"COGNITO_{name}", raising=False)
    for name in ("HOST", "PORT", "USER", "PASSWORD", "FROM"):
        monkeypatch.delenv(f"SMTP_{name}", raising=False)
    monkeypatch.delenv("OAUTH_REDIRECT_URIS", raising=False)
    monkeypatch.delenv("OAUTH_CLIENT_METADATA_HOSTS", raising=False)
