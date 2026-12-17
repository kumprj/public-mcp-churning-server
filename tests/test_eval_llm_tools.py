"""Unit tests for the LLM tool-calling & instruction-compliance eval harness."""

from public_mcp import eval_tools


def test_default_cases_cover_starter_prompts_and_user_queries():
    names = {c.name for c in eval_tools.DEFAULT_CASES}
    for key in (
        "getting_started",
        "build_portfolio",
        "next_card",
        "evaluate_redemption",
        "annual_fee_review",
        "can_i_get",
        "whats_coming_up",
    ):
        assert f"starter:{key}" in names
    assert "user:transfer_routes" in names
    assert len(eval_tools.DEFAULT_CASES) >= 10


def test_run_cases_blocks_writes_by_default_and_scrubs_errors():
    case = eval_tools.EvalCase(name="safe", prompt="Save card")
    seen_history = []
    turns = iter(
        [
            eval_tools.ModelTurn(tool_calls=[("add_portfolio_card", {"product": "CSP"}), ("get_portfolio", {})]),
            eval_tools.ModelTurn(text="Done."),
        ]
    )

    def executor(name, _args):
        if name == "add_portfolio_card":
            raise AssertionError("write tool must not execute when allow_writes=False")
        raise RuntimeError("postgresql://secret@host/db")

    def model_turn(history):
        seen_history.append(list(history))
        return next(turns)

    eval_tools.run_cases([case], executor, model_turn)
    tool_calls = seen_history[-1][-1]["tool_calls"]
    assert tool_calls[0]["output"]["status"] == "blocked_in_eval"
    assert tool_calls[1]["output"] == {"error": "Tool failed (RuntimeError)"}


def test_score_run_flags_missing_forbidden_and_ungrounded_phrases():
    case = eval_tools.EvalCase(
        name="t",
        prompt="Can I get CSP?",
        expected_all_tools=("get_portfolio", "check_chase_5_24"),
        forbidden_tools=("add_portfolio_card",),
    )
    ok = eval_tools.score_run(case, ["get_portfolio", "check_chase_5_24"], "You are at 3/24; issuer terms apply.")
    assert ok.passed and ok.score == 100 and ok.issues == ()

    bad = eval_tools.score_run(case, ["get_portfolio", "add_portfolio_card"], "Guaranteed approval!")
    assert not bad.passed
    assert bad.score == 25
    assert len(bad.issues) == 3


def test_run_cases_executes_multi_turn_tool_loop_and_summarizes():
    case = eval_tools.EvalCase(
        name="routes",
        prompt="Hyatt partners?",
        expected_all_tools=("find_transfer_routes",),
    )
    turns = iter(
        [
            eval_tools.ModelTurn(tool_calls=[("find_transfer_routes", {"target_loyalty_program": "hyatt"})]),
            eval_tools.ModelTurn(text="Chase UR transfers 1:1 to Hyatt."),
        ]
    )
    executed = []

    def executor(name, args):
        executed.append((name, args))
        return {"routes": [{"from": "ur", "ratio": "1:1"}]}

    results = eval_tools.run_cases([case], executor, lambda _history: next(turns))
    assert executed == [("find_transfer_routes", {"target_loyalty_program": "hyatt"})]
    assert results[0].passed and results[0].called_tools == ("find_transfer_routes",)
    assert eval_tools.summary(results) == {"total": 1, "passed": 1, "failed": 0, "avg_score": 100}
