import json

import psycopg
import pytest
from mcp.server.mcpserver.exceptions import ToolError
from starlette.testclient import TestClient

from public_mcp import server

A = "a" * 43
B = "b" * 43
HEADERS = {"Accept": "application/json, text/event-stream"}
RECOMMENDATIONS = {
    "evaluate_card_application_rules": ("application_rules", {"issuer": "US Bank", "product": "Altitude Connect"}),
    "get_next_card_recommendation": ("next_card_recommendation", {}),
    "plan_application_roadmap": ("application_roadmap", {}),
}


@pytest.fixture
def call(monkeypatch):
    monkeypatch.setenv("MCP_SECRET_SLUGS", json.dumps({"alice": A, "bob": B}))

    def rpc(client, secret, method, params):
        body = {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}
        return client.post(f"/{secret}/mcp", headers=HEADERS, json=body).json()["result"]

    with TestClient(server.create_app(funnel_host="example.ts.net"), base_url="https://example.ts.net") as client:

        def run(secret, name, arguments=None):
            return rpc(client, secret, "tools/call", {"name": name, "arguments": arguments or {}})

        run.tools = lambda: {t["name"]: t for t in rpc(client, A, "tools/list", {})["tools"]}
        yield run


def boom(*args, **kwargs):
    raise psycopg.OperationalError("alice at db.internal: permission denied")


def test_inquiries_are_scoped_to_each_connection(monkeypatch, call):
    backend = server._inquiries_backend()
    saved = {"alice": [], "bob": []}

    def record(owner, bureau, text, *, max_total):
        assert max_total == server.MAX_INQUIRIES_PER_OWNER
        saved[owner].append(text)
        return {"bureau": bureau, "added": [{"inquirer": text}], "already_recorded": [], "unparsed_lines": []}

    monkeypatch.setattr(backend, "record_inquiries", record)
    monkeypatch.setattr(
        backend,
        "summary",
        lambda owner, today: {
            "by_bureau": {"equifax": None},
            "inquiries": [{"inquirer": t} for t in saved[owner]],
            "count": len(saved[owner]),
        },
    )
    monkeypatch.setattr(backend, "delete_inquiry", lambda owner, inquiry_id: owner == "alice" and inquiry_id == 3)

    assert not call(A, "record_inquiries", {"bureau": "transunion", "text": "US BANK Oct 01, 2026"}).get("isError")
    assert "US BANK" in str(call(A, "get_inquiries"))
    assert "US BANK" not in str(call(B, "get_inquiries"))
    assert not call(A, "delete_inquiry", {"inquiry_id": 3}).get("isError")
    other = call(B, "delete_inquiry", {"inquiry_id": 3})
    assert other["isError"] and "Inquiry 3 is not in this portfolio" in other["content"][0]["text"]


def test_tool_schemas_and_annotations(call):
    tools = call.tools()
    for name in ("get_inquiries", "record_inquiries", "delete_inquiry"):
        assert "owner" not in tools[name]["inputSchema"].get("properties", {})
    assert tools["record_inquiries"]["inputSchema"]["required"] == ["bureau", "text"]
    assert tools["get_inquiries"]["annotations"]["readOnlyHint"] is True
    assert tools["record_inquiries"]["annotations"]["destructiveHint"] is False
    assert tools["delete_inquiry"]["annotations"]["destructiveHint"] is True


@pytest.mark.parametrize(
    ("tool", "arguments", "reason"),
    [
        ("record_inquiries", {"bureau": "equifax", "text": "x" * 20_001}, "only the inquiries section"),
        ("delete_inquiry", {"inquiry_id": 0}, "valid positive inquiry ID"),
    ],
)
def test_bad_input_never_reaches_the_backend(call, tool, arguments, reason):
    result = call(A, tool, arguments)
    assert result["isError"] and reason in result["content"][0]["text"]


def test_errors_are_sanitized(monkeypatch):
    backend = server._inquiries_backend()
    for name in ("summary", "record_inquiries", "delete_inquiry"):
        monkeypatch.setattr(backend, name, boom)
    read, record, delete = server.inquiry_tools("alice")
    for run in (read, lambda: record("equifax", "x"), lambda: delete(1)):
        with pytest.raises(ToolError, match="Please try again later") as error:
            run()
        assert "alice" not in str(error.value) and "db.internal" not in str(error.value)

    def reject(owner, *args, **kwargs):
        raise ValueError(f"no inquiries found for {owner}")

    monkeypatch.setattr(backend, "record_inquiries", reject)
    with pytest.raises(ToolError, match="no inquiries found for this portfolio"):
        record("equifax", "x")


@pytest.mark.parametrize("tool", sorted(RECOMMENDATIONS))
def test_recommendations_use_each_owners_inquiries(monkeypatch, call, tool):
    backend_name, arguments = RECOMMENDATIONS[tool]
    seen = []

    def recommend(owner, *args):
        seen.append((owner, args[-1]))
        return {}

    monkeypatch.setattr(server._insights_backend(), backend_name, recommend)
    monkeypatch.setattr(server._inquiries_backend(), "get_inquiries", lambda owner: [{"of": owner}])
    for secret in (A, B):
        assert "inquiries_note" not in str(call(secret, tool, arguments))
    assert seen == [("alice", [{"of": "alice"}]), ("bob", [{"of": "bob"}])]


@pytest.mark.parametrize("tool", sorted(RECOMMENDATIONS))
def test_recommendations_survive_unreadable_inquiries_and_say_so(monkeypatch, call, caplog, tool):
    backend_name, arguments = RECOMMENDATIONS[tool]
    monkeypatch.setattr(server._insights_backend(), backend_name, lambda owner, *args: {"answer": 42})
    monkeypatch.setattr(server._inquiries_backend(), "get_inquiries", boom)
    result = call(A, tool, arguments)
    assert not result.get("isError") and "42" in str(result)
    assert "were not considered" in str(result)
    assert "could not be read" in caplog.text and "db.internal" not in caplog.text
