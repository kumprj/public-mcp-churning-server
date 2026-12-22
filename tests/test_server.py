import pytest
from mcp.server.mcpserver.exceptions import ToolError
from starlette.testclient import TestClient

from public_mcp.server import PUBLIC_TOOLS, create_app

A = "a" * 43
B = "b" * 43
HEADERS = {"Accept": "application/json, text/event-stream"}
# Upstream planning tools, re-bound to each connection's owner.
OWNER_TOOLS = {
    "check_chase_5_24": ("five_24", {}),
    "evaluate_card_application_rules": ("application_rules", {"issuer": "Chase", "product": "Sapphire Preferred"}),
    "get_next_card_recommendation": ("next_card_recommendation", {}),
    "plan_application_roadmap": ("application_roadmap", {}),
    "evaluate_card_renewal": ("card_renewal", {"card_id": 7}),
    "find_transfer_routes": ("transfer_routes", {"target_loyalty_program": "hyatt"}),
    "plan_elite_status": ("elite_status_plan", {"program": "Delta"}),
    "get_upcoming_deadlines": ("deadlines", {}),
    "get_active_offers": ("active_offers", {}),
}


def rpc(client, secret, method, params=None):
    return client.post(
        f"/{secret}/mcp",
        headers=HEADERS,
        json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}},
    )


def test_links_and_tools(monkeypatch):
    monkeypatch.setenv("MCP_PORTFOLIO_OWNERS", "[]")
    monkeypatch.setenv("MCP_SECRET_SLUGS", '{"alice": "' + A + '", "bob": "' + B + '"}')
    with TestClient(create_app(funnel_host="example.ts.net"), base_url="https://example.ts.net") as client:
        for secret in (A, B):
            response = rpc(
                client,
                secret,
                "initialize",
                {
                    "protocolVersion": "2025-03-26",
                    "capabilities": {},
                    "clientInfo": {"name": "test", "version": "1"},
                },
            )
            assert response.status_code == 200
            assert "prompts" in response.json()["result"]["capabilities"]
            assert len(rpc(client, secret, "prompts/list").json()["result"]["prompts"]) == 7
            result = rpc(client, secret, "tools/list").json()["result"]
            assert {t["name"] for t in result["tools"]} == set(PUBLIC_TOOLS) | set(OWNER_TOOLS) | {
                "get_portfolio",
                "add_portfolio_card",
                "update_portfolio_card",
                "delete_portfolio_card",
                "list_point_programs",
                "get_point_balances",
                "set_point_balance",
                "get_inquiries",
                "record_inquiries",
                "delete_inquiry",
                "get_digest_subscription",
                "set_digest_subscription",
                "report_outdated",
            }

        assert client.get("/wrong/mcp").status_code == 404
        assert client.get("/mcp").status_code == 404
        assert rpc(client, A, "tools/list").status_code == 200
        assert client.post(f"/{A}/mcp", headers={**HEADERS, "host": "evil.test"}, json={}).status_code == 421
    monkeypatch.setenv("MCP_SECRET_SLUGS", '{"bob": "' + B + '"}')
    with TestClient(create_app(funnel_host="example.ts.net"), base_url="https://example.ts.net") as client:
        assert rpc(client, A, "tools/list").status_code == 404
        assert rpc(client, B, "tools/list").status_code == 200


@pytest.mark.parametrize("value", ["{}", "[]", '{"a":"short"}', "invalid"])
def test_invalid_secrets(monkeypatch, value):
    monkeypatch.setenv("MCP_SECRET_SLUGS", value)
    with pytest.raises(ValueError):
        create_app(funnel_host="example.ts.net")


def test_assistant_guidance_and_private_labels(monkeypatch):
    import json

    owners = {"private-owner-label": A, "private-friend-label": B}
    monkeypatch.setenv("MCP_SECRET_SLUGS", json.dumps(owners))
    monkeypatch.setenv("MCP_PORTFOLIO_OWNERS", '["private-owner-label"]')
    with TestClient(create_app(funnel_host="example.ts.net"), base_url="https://example.ts.net") as client:
        for secret in (A, B):
            response = rpc(
                client,
                secret,
                "initialize",
                {
                    "protocolVersion": "2025-03-26",
                    "capabilities": {},
                    "clientInfo": {"name": "test", "version": "1"},
                },
            )
            assert response.status_code == 200
            instructions = response.json()["result"]["instructions"]
            assert "Answer the user's question first" in instructions
            assert "search the public web" in instructions
            assert "at most once per conversation and never more" in instructions
            assert "Never use MCP_SECRET_SLUGS keys or values" in instructions
            assert "use add_portfolio_card" in instructions
            if secret == A:
                assert "Use get_portfolio" in instructions
                assert "a tool error does not mean" in instructions
            else:
                assert "Use get_portfolio" in instructions
            metadata = response.text + rpc(client, secret, "tools/list").text
            for private_value in (*owners.keys(), *owners.values()):
                assert private_value not in metadata


def test_portfolio_isolation(monkeypatch):
    import json
    from concurrent.futures import ThreadPoolExecutor

    from public_mcp.server import _research_backend

    source = _research_backend()

    monkeypatch.setenv("MCP_SECRET_SLUGS", json.dumps({"kumprj": A, "friend02": B}))
    monkeypatch.setenv("MCP_PORTFOLIO_OWNERS", '["kumprj"]')

    def query(sql, params):
        assert "owner = %s" in sql
        assert params[0] in {"kumprj", "friend02"}
        return [{"product": params[0] + " card"}]

    monkeypatch.setattr(source, "_query", query)
    with TestClient(create_app(funnel_host="example.ts.net"), base_url="https://example.ts.net") as client:
        tools = rpc(client, A, "tools/list").json()["result"]["tools"]
        portfolio = next(t for t in tools if t["name"] == "get_portfolio")
        assert "owner" not in portfolio["inputSchema"]["properties"]
        assert all(t["name"] != "nonexistent_tool" for t in rpc(client, B, "tools/list").json()["result"]["tools"])

        def call(secret):
            return rpc(client, secret, "tools/call", {"name": "get_portfolio", "arguments": {}}).json()["result"]

        with ThreadPoolExecutor() as pool:
            results = list(pool.map(call, [A, B] * 5))
        for index, result in enumerate(results):
            assert not result.get("isError")
            expected = "kumprj" if index % 2 == 0 else "friend02"
            assert expected + " card" in str(result)


def test_add_card_owner_and_retry(monkeypatch):
    from datetime import date
    from decimal import Decimal

    from public_mcp.server import _database_backend, add_card_tool

    db = _database_backend()

    saved = {}

    class Connection:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def execute(self, sql, params):
            self.result = None
            if sql.startswith("SELECT id"):
                self.result = saved.get(params[0])
            elif sql.startswith("INSERT"):
                self.result = {"id": len(saved) + 1, "product": params[2]}
                saved[params[0]] = self.result
            return self

        def fetchone(self):
            return self.result

    monkeypatch.setattr(db, "connect", lambda **kwargs: Connection())
    args = ("Chase", "Test", date(2020, 1, 1), Decimal(95), False, True)
    assert add_card_tool("first")(*args)["status"] == "saved"
    assert add_card_tool("first")(*args)["status"] == "already_exists"
    assert add_card_tool("second")(*args)["status"] == "saved"
    assert set(saved) == {"first", "second"}


def test_health_endpoint(monkeypatch):
    monkeypatch.setenv("MCP_SECRET_SLUGS", '{"alice": "' + A + '"}')
    with TestClient(create_app(funnel_host="example.ts.net"), base_url="https://example.ts.net") as client:
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}


def test_update_portfolio_card_success_and_opened_on(monkeypatch):
    from datetime import date
    from types import SimpleNamespace

    from public_mcp import server

    monkeypatch.setenv("MCP_SECRET_SLUGS", '{"alice": "' + A + '"}')
    cards_mock = SimpleNamespace()
    updated = {}

    def mock_update(owner, card_id, annual_fee=None, notes=None, closed_on=None, opened_on=None, **more):
        assert owner == "alice"
        record = {
            "id": card_id,
            "annual_fee": annual_fee,
            "notes": notes,
            "closed_on": closed_on,
            "opened_on": opened_on,
        }
        updated[card_id] = record
        return record

    cards_mock.update_card = mock_update
    monkeypatch.setattr(server, "_cards_backend", lambda: cards_mock)

    with TestClient(server.create_app(funnel_host="example.ts.net"), base_url="https://example.ts.net") as client:
        res = rpc(
            client,
            A,
            "tools/call",
            {
                "name": "update_portfolio_card",
                "arguments": {
                    "card_id": 10,
                    "annual_fee": "250.00",
                    "notes": "Kept with retention offer",
                    "closed_on": "2026-11-01",
                    "opened_on": "2023-03-01",
                },
            },
        ).json()["result"]
        assert not res.get("isError")
        assert updated[10]["annual_fee"] == 250.0
        assert updated[10]["notes"] == "Kept with retention offer"
        assert updated[10]["closed_on"] == date(2026, 11, 1)
        assert updated[10]["opened_on"] == date(2023, 3, 1)


def test_update_portfolio_card_validation(monkeypatch):
    monkeypatch.setenv("MCP_SECRET_SLUGS", '{"alice": "' + A + '"}')
    with TestClient(create_app(funnel_host="example.ts.net"), base_url="https://example.ts.net") as client:
        # Invalid card_id
        res_id = rpc(
            client,
            A,
            "tools/call",
            {"name": "update_portfolio_card", "arguments": {"card_id": 0}},
        ).json()["result"]
        assert res_id["isError"]
        assert "valid positive card ID" in res_id["content"][0]["text"]

        # Invalid annual_fee decimal places
        res_fee = rpc(
            client,
            A,
            "tools/call",
            {"name": "update_portfolio_card", "arguments": {"card_id": 1, "annual_fee": "95.555"}},
        ).json()["result"]
        assert res_fee["isError"]
        assert "at most two decimal places" in res_fee["content"][0]["text"]

        # Future opened_on
        res_future = rpc(
            client,
            A,
            "tools/call",
            {"name": "update_portfolio_card", "arguments": {"card_id": 1, "opened_on": "2999-01-01"}},
        ).json()["result"]
        assert res_future["isError"]
        assert "opening date cannot be in the future" in res_future["content"][0]["text"]


def test_update_portfolio_card_owner_sanitization(monkeypatch):
    from types import SimpleNamespace

    from public_mcp import server

    secret_owner = "super_secret_owner_key_xyz"
    monkeypatch.setenv("MCP_SECRET_SLUGS", '{"' + secret_owner + '": "' + A + '"}')
    cards_mock = SimpleNamespace()

    def mock_update(owner, card_id, **kwargs):
        raise ValueError(f"Card {card_id} not found in {owner}'s portfolio")

    cards_mock.update_card = mock_update
    monkeypatch.setattr(server, "_cards_backend", lambda: cards_mock)

    with TestClient(server.create_app(funnel_host="example.ts.net"), base_url="https://example.ts.net") as client:
        res = rpc(
            client,
            A,
            "tools/call",
            {"name": "update_portfolio_card", "arguments": {"card_id": 999}},
        ).json()["result"]
        assert res["isError"]
        text = res["content"][0]["text"]
        assert "Card 999 not found in portfolio" in text
        assert secret_owner not in text


def test_update_portfolio_card_database_error_sanitization(monkeypatch):
    from types import SimpleNamespace

    import psycopg

    from public_mcp import server

    monkeypatch.setenv("MCP_SECRET_SLUGS", '{"alice": "' + A + '"}')
    cards_mock = SimpleNamespace()

    def mock_update(owner, card_id, **kwargs):
        raise psycopg.OperationalError("private database credentials and host leak")

    cards_mock.update_card = mock_update
    monkeypatch.setattr(server, "_cards_backend", lambda: cards_mock)

    with TestClient(server.create_app(funnel_host="example.ts.net"), base_url="https://example.ts.net") as client:
        res = rpc(
            client,
            A,
            "tools/call",
            {"name": "update_portfolio_card", "arguments": {"card_id": 1, "annual_fee": "95.00"}},
        ).json()["result"]
        assert res["isError"]
        text = res["content"][0]["text"]
        assert "Could not update the card. Please try again later." in text
        assert "private" not in text


def test_get_portfolio_database_failure_is_sanitized(monkeypatch):
    from types import SimpleNamespace

    import psycopg

    from public_mcp import server

    monkeypatch.setenv("MCP_SECRET_SLUGS", '{"alice": "' + A + '"}')
    cards_mock = SimpleNamespace()

    def mock_get(owner, include_closed=False):
        raise psycopg.OperationalError("private postgres credentials leak")

    cards_mock.get_cards = mock_get
    monkeypatch.setattr(server, "_cards_backend", lambda: cards_mock)

    with TestClient(server.create_app(funnel_host="example.ts.net"), base_url="https://example.ts.net") as client:
        res = rpc(
            client,
            A,
            "tools/call",
            {"name": "get_portfolio", "arguments": {}},
        ).json()["result"]
        assert res["isError"]
        text = res["content"][0]["text"]
        assert "Could not read saved cards. Please try again later." in text
        assert "private" not in text


def test_mcp_2_0_discovery_metadata_and_output_schemas(monkeypatch):
    from mcp.types import PROTOCOL_VERSION_META_KEY

    from public_mcp.server import CACHE_HINTS, SERVER_DESCRIPTION, SERVER_TITLE, _package_version

    monkeypatch.setenv("MCP_SECRET_SLUGS", '{"alice": "' + A + '"}')
    headers = {**HEADERS, "MCP-Protocol-Version": "2026-07-28"}
    meta_params = {
        "_meta": {
            PROTOCOL_VERSION_META_KEY: "2026-07-28",
            "io.modelcontextprotocol/clientCapabilities": {},
        }
    }

    with TestClient(create_app(funnel_host="example.ts.net"), base_url="https://example.ts.net") as client:
        discover_res = client.post(
            f"/{A}/mcp",
            headers={**headers, "Mcp-Method": "server/discover"},
            json={"jsonrpc": "2.0", "id": 1, "method": "server/discover", "params": meta_params},
        )
        assert discover_res.status_code == 200
        discover = discover_res.json()["result"]
        assert "2026-07-28" in discover["supportedVersions"]
        assert "prompts" in discover["capabilities"]
        assert "tools" in discover["capabilities"]
        assert discover["ttlMs"] == CACHE_HINTS["server/discover"].ttl_ms
        assert discover["cacheScope"] == CACHE_HINTS["server/discover"].scope

        init = rpc(
            client,
            A,
            "initialize",
            {
                "protocolVersion": "2025-03-26",
                "capabilities": {},
                "clientInfo": {"name": "test", "version": "1"},
            },
        ).json()["result"]
        assert init["serverInfo"]["name"] == "Churning"
        assert init["serverInfo"]["title"] == SERVER_TITLE
        assert init["serverInfo"]["description"] == SERVER_DESCRIPTION
        assert init["serverInfo"]["version"] == _package_version()

        tools_res = client.post(
            f"/{A}/mcp",
            headers={**headers, "Mcp-Method": "tools/list"},
            json={"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": meta_params},
        )
        assert tools_res.status_code == 200
        tools_result = tools_res.json()["result"]
        assert tools_result["ttlMs"] == CACHE_HINTS["tools/list"].ttl_ms
        assert tools_result["cacheScope"] == CACHE_HINTS["tools/list"].scope
        tools_by_name = {tool["name"]: tool for tool in tools_result["tools"]}
        for typed_tool in (
            "list_point_programs",
            "set_point_balance",
            "get_portfolio",
            "add_portfolio_card",
            "update_portfolio_card",
            "get_digest_subscription",
            "set_digest_subscription",
        ):
            assert "outputSchema" in tools_by_name[typed_tool]
            assert tools_by_name[typed_tool]["outputSchema"]["type"] == "object"

        prompts_res = client.post(
            f"/{A}/mcp",
            headers={**headers, "Mcp-Method": "prompts/list"},
            json={"jsonrpc": "2.0", "id": 3, "method": "prompts/list", "params": meta_params},
        )
        assert prompts_res.status_code == 200
        prompts_result = prompts_res.json()["result"]
        assert prompts_result["ttlMs"] == CACHE_HINTS["prompts/list"].ttl_ms
        assert prompts_result["cacheScope"] == CACHE_HINTS["prompts/list"].scope


@pytest.mark.parametrize("tool", sorted(OWNER_TOOLS))
def test_planning_tools_bind_each_link_to_its_owner(monkeypatch, tool):
    import json

    from public_mcp import server

    backend_name, arguments = OWNER_TOOLS[tool]
    seen = []

    def fake(owner, *args):
        seen.append(owner)
        return {"owner_echo": owner == "alice"}

    monkeypatch.setattr(server._insights_backend(), backend_name, fake)
    monkeypatch.setenv("MCP_SECRET_SLUGS", json.dumps({"alice": A, "bob": B}))
    with TestClient(create_app(funnel_host="example.ts.net"), base_url="https://example.ts.net") as client:
        schema = next(t for t in rpc(client, A, "tools/list").json()["result"]["tools"] if t["name"] == tool)
        assert "owner" not in schema["inputSchema"]["properties"]
        for secret in (A, B):
            result = rpc(client, secret, "tools/call", {"name": tool, "arguments": arguments}).json()["result"]
            assert not result.get("isError"), result
    assert seen == ["alice", "bob"]


def test_planning_tool_errors_are_sanitized(monkeypatch):
    import psycopg

    from public_mcp import server

    def boom(owner, *args):
        raise psycopg.OperationalError(f"connection for {owner} at db.internal failed")

    def bad(owner, *args):
        raise ValueError(f"Card 7 is not in {owner}")

    monkeypatch.setattr(server._insights_backend(), "five_24", boom)
    monkeypatch.setattr(server._insights_backend(), "card_renewal", bad)
    monkeypatch.setenv("MCP_SECRET_SLUGS", '{"private-alice": "' + A + '"}')
    with TestClient(create_app(funnel_host="example.ts.net"), base_url="https://example.ts.net") as client:
        for name, arguments in (("check_chase_5_24", {}), ("evaluate_card_renewal", {"card_id": 7})):
            result = rpc(client, A, "tools/call", {"name": name, "arguments": arguments}).json()["result"]
            text = result["content"][0]["text"]
            assert result["isError"] and "private-alice" not in text and "db.internal" not in text


def test_delete_portfolio_card(monkeypatch):
    from public_mcp import server

    deleted = []
    monkeypatch.setattr(
        server._cards_backend(), "delete_card", lambda owner, card_id: deleted.append((owner, card_id)) or card_id == 3
    )
    monkeypatch.setenv("MCP_SECRET_SLUGS", '{"alice": "' + A + '"}')
    with TestClient(create_app(funnel_host="example.ts.net"), base_url="https://example.ts.net") as client:
        tools = {t["name"]: t for t in rpc(client, A, "tools/list").json()["result"]["tools"]}
        assert tools["delete_portfolio_card"]["annotations"]["destructiveHint"] is True
        ok = rpc(client, A, "tools/call", {"name": "delete_portfolio_card", "arguments": {"card_id": 3}}).json()
        assert ok["result"]["structuredContent"] == {"status": "deleted", "card_id": 3}
        missing = rpc(client, A, "tools/call", {"name": "delete_portfolio_card", "arguments": {"card_id": 4}}).json()
        assert missing["result"]["isError"] and "not in this portfolio" in missing["result"]["content"][0]["text"]
        bad = rpc(client, A, "tools/call", {"name": "delete_portfolio_card", "arguments": {"card_id": 0}}).json()
        assert bad["result"]["isError"]
    assert deleted == [("alice", 3), ("alice", 4)]


def test_update_portfolio_card_bonus_and_spend_fields(monkeypatch):
    from datetime import date

    from public_mcp import server

    calls = []
    monkeypatch.setattr(
        server._cards_backend(), "update_card", lambda owner, card_id, **fields: calls.append(fields) or {"id": card_id}
    )
    monkeypatch.setenv("MCP_SECRET_SLUGS", '{"alice": "' + A + '"}')
    arguments = {
        "card_id": 5,
        "counts_toward_524": False,
        "bonus_points": 100000,
        "bonus_program": "chase_ur",
        "bonus_received_on": "2026-11-01",
        "msr_amount": "6000",
        "msr_deadline": "2027-02-01",
        "msr_spent": "1250.50",
    }
    with TestClient(create_app(funnel_host="example.ts.net"), base_url="https://example.ts.net") as client:
        result = rpc(client, A, "tools/call", {"name": "update_portfolio_card", "arguments": arguments}).json()
        assert not result["result"].get("isError"), result
        for field, value in (
            ("msr_spent", "-1"),
            ("bonus_points", 10**9),
            ("bonus_program", "x" * 65),
            ("bonus_received_on", "2999-01-01"),
        ):
            bad = rpc(
                client, A, "tools/call", {"name": "update_portfolio_card", "arguments": {"card_id": 5, field: value}}
            ).json()["result"]
            assert bad["isError"], field
    [fields] = calls
    assert fields["counts_toward_524"] is False and fields["bonus_program"] == "chase_ur"
    assert (fields["msr_amount"], fields["msr_spent"]) == (6000.0, 1250.5)
    assert fields["bonus_received_on"] == date(2026, 11, 1) and fields["msr_deadline"] == date(2027, 2, 1)


def test_report_outdated_binds_the_owner_and_sanitizes_errors(monkeypatch):
    import psycopg

    from public_mcp import server

    calls = []

    def report(owner, kind, target, reason, note):
        calls.append((owner, kind, target, reason, note))
        if target == "boom":
            raise psycopg.OperationalError("connection to alice@db failed")
        if target == "missing":
            raise ValueError(f"No card matches 'missing' for {owner}")
        return {"recorded": True, "already_reported": False, "note": "queued"}

    monkeypatch.setattr(server, "_quality_backend", lambda: type("Q", (), {"report_content": staticmethod(report)}))
    monkeypatch.setenv("MCP_SECRET_SLUGS", '{"alice": "' + A + '", "bob": "' + B + '"}')
    with TestClient(create_app(funnel_host="example.ts.net"), base_url="https://example.ts.net") as client:
        tools = {t["name"]: t for t in rpc(client, B, "tools/list").json()["result"]["tools"]}
        assert tools["report_outdated"]["annotations"]["destructiveHint"] is False
        args = {"target_kind": "card", "target_id": "  Gold Card ", "note": "Fee is $325 now"}
        ok = rpc(client, B, "tools/call", {"name": "report_outdated", "arguments": args}).json()
        assert ok["result"]["structuredContent"]["recorded"] is True
        boom = rpc(
            client,
            A,
            "tools/call",
            {"name": "report_outdated", "arguments": {"target_kind": "card", "target_id": "boom"}},
        ).json()
        assert boom["result"]["isError"] and "alice" not in boom["result"]["content"][0]["text"]
        missing = rpc(
            client,
            A,
            "tools/call",
            {"name": "report_outdated", "arguments": {"target_kind": "card", "target_id": "missing"}},
        ).json()
        assert "this portfolio" in missing["result"]["content"][0]["text"]
        long = rpc(
            client,
            A,
            "tools/call",
            {"name": "report_outdated", "arguments": {"target_kind": "card", "target_id": "x", "note": "n" * 301}},
        )
        assert long.json()["result"]["isError"]
    assert calls[0] == ("bob", "card", "Gold Card", "outdated", "Fee is $325 now")
    assert [c[0] for c in calls] == ["bob", "alice", "alice"]


def test_public_tools_database_error_sanitization(monkeypatch):
    import psycopg

    from public_mcp import server

    backend = server._research_backend()

    def search_card_offers(query: str) -> dict:
        """Search card offers in the catalog."""
        raise psycopg.OperationalError("postgresql://user:secretpw@db.internal:5432/prod")

    monkeypatch.setattr(backend, "search_card_offers", search_card_offers)
    monkeypatch.setenv("MCP_SECRET_SLUGS", '{"alice": "' + A + '"}')
    with TestClient(create_app(funnel_host="example.ts.net"), base_url="https://example.ts.net") as client:
        tools = {t["name"]: t for t in rpc(client, A, "tools/list").json()["result"]["tools"]}
        assert tools["search_card_offers"]["description"] == "Search card offers in the catalog."
        assert "query" in tools["search_card_offers"]["inputSchema"]["properties"]

        res = rpc(
            client,
            A,
            "tools/call",
            {"name": "search_card_offers", "arguments": {"query": "sapphire"}},
        ).json()["result"]
        assert res["isError"]
        text = res["content"][0]["text"]
        assert "Could not complete the request. Please try again later." in text
        for leaked in ("secretpw", "db.internal", "postgresql", "5432"):
            assert leaked not in text


@pytest.mark.parametrize("name", PUBLIC_TOOLS)
@pytest.mark.parametrize(
    "error",
    [
        "OperationalError",  # connection failure
        "QueryCanceled",  # statement_timeout on the public_mcp role
        "UndefinedTable",  # schema drift
    ],
)
def test_every_public_tool_sanitizes_database_errors(monkeypatch, name, error):
    import psycopg
    import psycopg.errors

    from public_mcp import server

    exc_type = getattr(psycopg, error, None) or getattr(psycopg.errors, error)

    def failing() -> dict:
        """Test double that fails like the database would."""
        raise exc_type("postgresql://user:secretpw@db.internal:5432/prod for owner alice")

    def failing_document(document_id: str) -> dict:
        """Test double: get_document is wrapped for paging, so it receives the document ID."""
        return failing()

    fn = failing_document if name == "get_document" else failing
    fn.__name__ = name
    monkeypatch.setattr(server._research_backend(), name, fn)
    monkeypatch.setenv("MCP_SECRET_SLUGS", '{"alice": "' + A + '"}')
    with TestClient(create_app(funnel_host="example.ts.net"), base_url="https://example.ts.net") as client:
        arguments = {"document_id": "t3_x"} if name == "get_document" else {}
        res = rpc(client, A, "tools/call", {"name": name, "arguments": arguments}).json()["result"]
    assert res["isError"]
    text = res["content"][0]["text"]
    assert "Could not complete the request. Please try again later." in text
    for leaked in ("secretpw", "db.internal", "postgresql", "alice"):
        assert leaked not in text


def test_add_card_reuses_pooled_connection(monkeypatch):
    from datetime import date
    from decimal import Decimal

    from public_mcp.server import _database_backend, add_card_tool

    db = _database_backend()
    connect_calls = 0
    commits = 0

    class Conn:
        closed = False
        broken = False
        autocommit = False

        def execute(self, sql, params=()):
            self.result = {"id": 1, "issuer": "Chase", "product": "Sapphire", "opened_on": date(2024, 1, 1)}
            if sql.startswith("SELECT count"):
                self.result = {"n": 0}
            elif sql.startswith("SELECT id"):
                self.result = None
            return self

        def fetchone(self):
            return self.result

        def commit(self):
            nonlocal commits
            commits += 1

        def rollback(self):
            pass

        def close(self):
            self.closed = True

    def connect(**kwargs):
        nonlocal connect_calls
        connect_calls += 1
        return Conn()

    monkeypatch.setattr(db, "connect", connect)
    tool = add_card_tool("alice")
    args = ("Chase", "Sapphire", date(2024, 1, 1), Decimal(95), False, True)
    assert tool(*args)["status"] == "saved"
    assert tool(*args)["status"] == "saved"
    assert connect_calls == 1
    assert commits == 2


def test_ready_reports_database_state_and_caches_the_check(monkeypatch):
    from public_mcp import server

    db = server._database_backend()
    checks = []

    class Conn:
        closed = broken = autocommit = False

        def execute(self, sql, params=()):
            checks.append(sql)
            return self

        def commit(self):
            pass

        def rollback(self):
            pass

        def close(self):
            pass

    monkeypatch.setattr(db, "connect", lambda **kwargs: Conn())
    monkeypatch.setenv("MCP_SECRET_SLUGS", '{"alice": "' + A + '"}')
    with TestClient(create_app(funnel_host="example.ts.net"), base_url="https://example.ts.net") as client:
        assert client.get("/ready").json() == {"status": "ready"}
        assert client.get("/ready").status_code == 200
    assert checks == ["SELECT 1"]


def test_ready_is_503_without_leaking_database_errors(monkeypatch, caplog):
    import psycopg

    from public_mcp import server

    def refuse(**kwargs):
        raise psycopg.OperationalError("postgresql://user:secretpw@db.internal/prod")

    monkeypatch.setattr(server._database_backend(), "connect", refuse)
    monkeypatch.setenv("MCP_SECRET_SLUGS", '{"alice": "' + A + '"}')
    with TestClient(create_app(funnel_host="example.ts.net"), base_url="https://example.ts.net") as client:
        response = client.get("/ready")
    assert response.status_code == 503
    assert response.json() == {"status": "unavailable"}
    assert "secretpw" not in response.text and "secretpw" not in caplog.text


def test_get_document_pages_long_bodies():
    from public_mcp.server import DOCUMENT_CHARS_MAX, paged_document

    body = "x" * 25
    tool = paged_document(lambda document_id: {"id": document_id, "body": body, "title": "T"})
    first = tool("d1", max_chars=10)
    assert first["body"] == "x" * 10 and first["body_truncated"] and first["next_offset"] == 10
    assert first["body_total_chars"] == 25 and first["title"] == "T"
    last = tool("d1", offset=20, max_chars=10)
    assert last["body"] == "x" * 5 and not last["body_truncated"] and "next_offset" not in last
    assert paged_document(lambda document_id: {"id": document_id, "missing": True})("gone") == {
        "id": "gone",
        "missing": True,
    }
    for bad in ({"offset": -1}, {"max_chars": 0}, {"max_chars": DOCUMENT_CHARS_MAX + 1}):
        with pytest.raises(ToolError):
            tool("d1", **bad)


def test_add_card_saves_bonus_msr_and_notes(monkeypatch):
    from datetime import date
    from decimal import Decimal

    from public_mcp.server import _database_backend, add_card_tool

    inserted = []

    class Connection:
        closed = broken = autocommit = False

        def execute(self, sql, params=()):
            self.result = None
            if sql.startswith("SELECT code FROM programs"):
                self.result = {"code": params[0]} if params[0] == "chase_ur" else None
            elif sql.startswith("SELECT count"):
                self.result = {"n": 0}
            elif sql.startswith("INSERT"):
                inserted.append(params)
                self.result = {"id": 1}
            return self

        def fetchone(self):
            return self.result

        def commit(self):
            pass

        def rollback(self):
            pass

        def close(self):
            pass

    monkeypatch.setattr(_database_backend(), "connect", lambda **kwargs: Connection())
    tool = add_card_tool("alice")
    base = ("Chase", "Sapphire Preferred", date(2026, 1, 1), Decimal(95), False, True)
    result = tool(*base, 60_000, " Chase_UR ", Decimal(4000), date(2026, 4, 1), "Referral from a friend")
    assert result["status"] == "saved"
    assert inserted[0][7:] == (60_000, "chase_ur", Decimal(4000), date(2026, 4, 1), "Referral from a friend")

    with pytest.raises(ToolError, match="list_point_programs"):
        tool(*base, 60_000, "made_up")
    with pytest.raises(ToolError, match="together"):
        tool(*base, msr_amount=Decimal(4000))
    with pytest.raises(ToolError, match="account numbers"):
        tool(*base, notes="card 4111 1111 1111 1111")
    with pytest.raises(ToolError, match="Bonus points"):
        tool(*base, bonus_points=-1)


def test_add_card_saves_catalog_names_when_the_backend_offers_them(monkeypatch):
    import psycopg

    from public_mcp import server

    def canonical(issuer, product):
        return "Chase", "Sapphire Preferred"

    monkeypatch.setattr(server._cards_backend(), "canonical_card", canonical, raising=False)
    assert server._catalog_names("chase", "CSP") == ("Chase", "Sapphire Preferred")

    def broken(issuer, product):
        raise psycopg.OperationalError("catalog unavailable for owner alice")

    monkeypatch.setattr(server._cards_backend(), "canonical_card", broken)
    assert server._catalog_names("chase", "CSP") == ("chase", "CSP")
    monkeypatch.delattr(server._cards_backend(), "canonical_card")
    assert server._catalog_names("Amex", "Gold") == ("Amex", "Gold")


def test_main_binds_loopback_without_access_log_or_proxy_headers(monkeypatch):
    """SYS-001, SYS-006: loopback only, no request-line logs, and a shutdown bound below systemd's timeout."""
    from public_mcp import server

    calls = {}
    monkeypatch.setattr(server, "create_app", lambda: "app")
    monkeypatch.setattr(server.uvicorn, "run", lambda app, **kwargs: calls.update(app=app, **kwargs))
    monkeypatch.setenv("PORT", "8123")
    server.main()
    assert calls == {
        "app": "app",
        "host": "127.0.0.1",
        "port": 8123,
        "access_log": False,
        "proxy_headers": False,
        "timeout_graceful_shutdown": server.GRACEFUL_SHUTDOWN_SECONDS,
    }
    assert server.GRACEFUL_SHUTDOWN_SECONDS <= server.SYSTEMD_STOP_TIMEOUT_SECONDS / 2


def test_entry_points_load_dotenv_from_the_working_directory(monkeypatch, tmp_path):
    """SYS-004: every entry point reads .env from the current directory."""
    from pathlib import Path

    from public_mcp import auth, digest, server

    loaded = []
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(server, "load_dotenv", lambda path: loaded.append(("server", path)))
    monkeypatch.setattr(digest, "load_dotenv", lambda path: loaded.append(("digest", path)))
    monkeypatch.setenv("MCP_SECRET_SLUGS", '{"alice": "' + A + '"}')
    create_app(funnel_host="example.ts.net")
    monkeypatch.setattr(auth, "migrate", lambda connect: [])
    server.migrate_main()
    monkeypatch.setattr(digest, "preview_digest", lambda **kw: ("Subject", "Body"))
    digest.main([])
    expected = Path(tmp_path) / ".env"
    assert loaded == [("server", expected), ("server", expected), ("digest", expected)]


def test_mcp_endpoints_are_stateless_json(monkeypatch):
    """HTTP-004: no session IDs and plain JSON responses, so any request can land on any worker."""
    monkeypatch.setenv("MCP_SECRET_SLUGS", '{"alice": "' + A + '"}')
    with TestClient(create_app(funnel_host="example.ts.net"), base_url="https://example.ts.net") as client:
        response = rpc(
            client,
            A,
            "initialize",
            {"protocolVersion": "2025-03-26", "capabilities": {}, "clientInfo": {"name": "test", "version": "1"}},
        )
        assert response.status_code == 200
        assert response.headers["content-type"].startswith("application/json")
        assert "mcp-session-id" not in response.headers
        # A second request without a session header still works.
        assert rpc(client, A, "tools/list").status_code == 200


def test_add_card_takes_the_owner_advisory_lock_first(monkeypatch):
    """TOOL-034: saves for one owner are serialized by a transaction-scoped advisory lock."""
    from datetime import date
    from decimal import Decimal

    from public_mcp.server import _database_backend, add_card_tool

    statements = []

    class Conn:
        closed = broken = autocommit = False

        def execute(self, sql, params=()):
            statements.append((sql, params))
            self.result = {"id": 1, "issuer": "Chase", "product": "Test", "opened_on": date(2020, 1, 1)}
            if sql.startswith("SELECT count"):
                self.result = {"n": 0}
            elif sql.startswith(("SELECT id", "SELECT pg_advisory")):
                self.result = None
            return self

        def fetchone(self):
            return self.result

        def commit(self):
            statements.append(("COMMIT", ()))

        def rollback(self):
            pass

        def close(self):
            pass

    monkeypatch.setattr(_database_backend(), "connect", lambda **kwargs: Conn())
    assert add_card_tool("alice")("Chase", "Test", date(2020, 1, 1), Decimal(95), False, True)["status"] == "saved"
    assert statements[0] == ("SELECT pg_advisory_xact_lock(hashtext(%s))", ("portfolio:alice",))
    assert "pg_advisory_xact_lock" in statements[0][0] and "pg_advisory_lock" not in statements[0][0]
    assert statements[-1] == ("COMMIT", ())
    assert sum(1 for sql, _ in statements if sql == "COMMIT") == 1


def test_planning_tools_pass_today_as_the_reference_date(monkeypatch):
    """TOOL-061: date-dependent planning tools compute against today, or the as_of the user gave."""
    from datetime import date

    from public_mcp import server

    class FixedDate(date):
        @classmethod
        def today(cls):
            return cls(2026, 12, 19)

    monkeypatch.setattr(server, "date", FixedDate)
    seen = {}
    insights = server._insights_backend()
    for name in OWNER_TOOLS.values():
        backend_name = name[0]
        monkeypatch.setattr(
            insights, backend_name, lambda *args, _n=backend_name: seen.setdefault(_n, args) and {"ok": True}
        )
    cheap, active_offers = server.planning_tools("alice")
    tools = {fn.__name__: fn for fn in (*cheap, active_offers)}
    for tool_name, (backend_name, kwargs) in OWNER_TOOLS.items():
        tools[tool_name](**kwargs)
        assert seen[backend_name][0] == "alice"
        if tool_name != "find_transfer_routes":  # transfer partners don't depend on the date
            assert date(2026, 12, 19) in seen[backend_name], backend_name
    seen.clear()
    tools["check_chase_5_24"](as_of=date(2025, 6, 1))
    assert seen["five_24"] == ("alice", date(2025, 6, 1))


def test_plan_elite_status_bounds_input_and_hides_the_owner(monkeypatch):
    from public_mcp import server

    seen = []

    def plan(*args):
        seen.append(args)
        raise ValueError("Unknown tier for alice")

    monkeypatch.setattr(server._insights_backend(), "elite_status_plan", plan)
    tool = {fn.__name__: fn for fn in server.planning_tools("alice")[0]}["plan_elite_status"]
    for points in (-1, server.MAX_BONUS_POINTS + 1):
        with pytest.raises(ToolError, match="current_points"):
            tool("Delta", current_points=points)
    assert not seen
    with pytest.raises(ToolError, match="Unknown tier for this portfolio"):
        tool(" Delta " + "x" * 200, 1000, " Gold ", 2027, True)
    owner, program, points, target, year, posted, _today = seen[0]
    assert (owner, points, target, year, posted) == ("alice", 1000, "Gold", 2027, True)
    assert len(program) == server.MAX_PROGRAM_LENGTH


def test_update_portfolio_card_matches_add_card_validation(monkeypatch):
    """TOOL-040: updates normalize the bonus program and refuse what add_portfolio_card would refuse."""
    from datetime import date, timedelta

    from public_mcp import server

    calls = []
    monkeypatch.setattr(
        server._cards_backend(), "update_card", lambda owner, card_id, **fields: calls.append(fields) or {"id": card_id}
    )
    update = server.update_card_tool("alice")
    update(5, bonus_program="  Chase_UR ")
    assert calls[-1]["bonus_program"] == "chase_ur"
    update(5, closed_on=date.today(), opened_on=date(2020, 1, 1))
    assert calls[-1]["closed_on"] == date.today()
    for kwargs, message in (
        ({"bonus_program": "   "}, "bonus_program code"),
        ({"closed_on": date.today() + timedelta(days=1)}, "closing date cannot be in the future"),
        ({"opened_on": date(2024, 5, 1), "closed_on": date(2024, 4, 30)}, "before the opening date"),
        ({"notes": "card 4111 1111 1111 1111"}, "account numbers"),
    ):
        with pytest.raises(ToolError, match=message):
            update(5, **kwargs)
    assert len(calls) == 2


def test_list_results_carry_count_only(monkeypatch):
    """TOOL-050 / get_portfolio: one count per result, no redundant total_count."""
    from public_mcp import server

    monkeypatch.setattr(server._cards_backend(), "get_cards", lambda owner, include_closed=False: [{"id": 1}])
    monkeypatch.setattr(server._balances_backend(), "list_programs", lambda: [{"code": "hyatt"}, {"code": "ur"}])
    assert server.portfolio_tool("alice")() == {"cards": [{"id": 1}], "count": 1}
    programs, _, _ = server.balance_tools("alice")
    assert programs() == {"programs": [{"code": "hyatt"}, {"code": "ur"}], "count": 2}
