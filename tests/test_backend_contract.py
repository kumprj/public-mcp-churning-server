"""Cross-repo contract and DB-permission checks against the real churning-mcp backend.

CI builds and tests public-mcp without the private backend extra, so these tests skip cleanly when
churning_mcp is absent and run whenever the backend is installed locally.
"""

from __future__ import annotations

import inspect
import os
import re
from pathlib import Path

import psycopg
import pytest
from mcp.types import ToolAnnotations

from public_mcp import server

churning_mcp = pytest.importorskip("churning_mcp")

REPO_ROOT = Path(__file__).resolve().parent.parent
CREATE_ROLE_SCRIPT = REPO_ROOT / "scripts" / "create-db-role.sh"

# Expected positional arg counts (including leading `owner`) passed by server.planning_tools.
INSIGHTS_CALLS: dict[str, int] = {
    "five_24": 2,
    "application_rules": 5,
    "next_card_recommendation": 5,
    "application_roadmap": 4,
    "card_renewal": 3,
    "transfer_routes": 2,
    "deadlines": 3,
    "active_offers": 6,
}

PUBLIC_TABLES_TO_READ = (
    "card_products",
    "card_offers",
    "documents",
    "document_assessments",
    "nll_offers",
    "promotional_offers",
    "inferred_offer_history",
    "programs",
    "transfer_partners",
    "cards",
    "point_balances",
    "card_credits",
)


def _parse_personal_tables() -> list[str]:
    text = CREATE_ROLE_SCRIPT.read_text(encoding="utf-8")
    match = re.search(r'^PERSONAL_TABLES="([^"]+)"', text, re.MULTILINE)
    assert match, "PERSONAL_TABLES not found in scripts/create-db-role.sh"
    return match.group(1).split()


def test_public_tools_exist_with_read_only_annotations():
    from churning_mcp import server as backend_server

    assert isinstance(backend_server.READ_ONLY, ToolAnnotations)
    for name in server.PUBLIC_TOOLS:
        fn = getattr(backend_server, name, None)
        assert callable(fn), f"PUBLIC_TOOLS entry {name!r} is missing or not callable on churning_mcp.server"


def test_insights_signatures_match_planning_tools():
    from churning_mcp import insights

    for name, arg_count in INSIGHTS_CALLS.items():
        fn = getattr(insights, name, None)
        assert callable(fn), f"churning_mcp.insights.{name} is missing"
        params = list(inspect.signature(fn).parameters.values())
        assert params and params[0].name == "owner", f"insights.{name} must take 'owner' as its first parameter"
        required = sum(
            1
            for p in params
            if p.default is inspect.Parameter.empty
            and p.kind in (inspect.Parameter.POSITIONAL_ONLY, inspect.Parameter.POSITIONAL_OR_KEYWORD)
        )
        positional = sum(
            1 for p in params if p.kind in (inspect.Parameter.POSITIONAL_ONLY, inspect.Parameter.POSITIONAL_OR_KEYWORD)
        )
        assert required <= arg_count <= positional, (
            f"insights.{name} expects {required}..{positional} positional args, planning_tools passes {arg_count}"
        )


def test_backend_helper_modules_match_expected_api():
    from churning_mcp import balances, cards, db, digest, quality, reddit, rules

    for mod, attrs in (
        (db, ("connect",)),
        (balances, ("list_programs", "get_balances", "set_balances")),
        (cards, ("get_cards", "update_card", "delete_card", "canonical_card")),
        (quality, ("report_content",)),
        (digest, ("collect", "render", "render_html")),
    ):
        for attr in attrs:
            assert callable(getattr(mod, attr, None)), f"{mod.__name__}.{attr} is missing or not callable"
    assert hasattr(reddit, "SUBREDDITS")
    assert hasattr(rules, "FRESHNESS_DAYS")


def test_personal_tables_list_is_non_empty_and_unique():
    tables = _parse_personal_tables()
    assert len(tables) >= 5
    assert len(set(tables)) == len(tables)


def test_public_mcp_db_role_least_privilege():
    """Verify least-privilege grants when PUBLIC_MCP_VERIFY_DB_URL is configured for the public_mcp role."""
    dsn = os.environ.get("PUBLIC_MCP_VERIFY_DB_URL", "").strip()
    if not dsn:
        pytest.skip("Set PUBLIC_MCP_VERIFY_DB_URL to verify live Postgres role permissions")

    personal = _parse_personal_tables()
    with psycopg.connect(dsn, connect_timeout=5) as conn:
        for table in PUBLIC_TABLES_TO_READ:
            row = conn.execute(f"SELECT to_regclass('public.{table}') IS NOT NULL AS exists").fetchone()
            if row and row[0]:
                conn.execute(f"SELECT 1 FROM public.{table} LIMIT 1").fetchone()

        for table in personal:
            exists_row = conn.execute(f"SELECT to_regclass('public.{table}') IS NOT NULL AS exists").fetchone()
            if not (exists_row and exists_row[0]):
                continue
            with pytest.raises(psycopg.errors.InsufficientPrivilege):
                conn.execute(f"SELECT 1 FROM public.{table} LIMIT 1").fetchone()
            conn.rollback()
