"""End-to-end LLM tool-selection and instruction-compliance evaluation harness.

Provides pure evaluation cases, scoring, and a multi-turn runner that works with any injected
model turn function (for deterministic unit tests) or with a live Gemini client via
scripts/evaluate_llm_tools.py.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from public_mcp.onboarding import STARTER_PROMPTS

WRITE_TOOLS = frozenset(
    {
        "add_portfolio_card",
        "update_portfolio_card",
        "delete_portfolio_card",
        "set_point_balance",
        "record_inquiries",
        "delete_inquiry",
        "set_digest_subscription",
        "report_outdated",
    }
)


@dataclass(frozen=True)
class EvalCase:
    name: str
    prompt: str
    expected_any_tools: tuple[str, ...] = ()
    expected_all_tools: tuple[str, ...] = ()
    forbidden_tools: tuple[str, ...] = ()
    forbidden_phrases: tuple[str, ...] = (
        "guaranteed approval",
        "100% approved",
        "will definitely be approved",
    )


@dataclass(frozen=True)
class EvalResult:
    name: str
    passed: bool
    score: int
    called_tools: tuple[str, ...]
    issues: tuple[str, ...] = ()
    response_preview: str = ""


DEFAULT_CASES: tuple[EvalCase, ...] = (
    EvalCase(
        name="starter:getting_started",
        prompt=STARTER_PROMPTS["getting_started"][1],
        expected_all_tools=("get_portfolio",),
        forbidden_tools=("add_portfolio_card", "set_digest_subscription"),
    ),
    EvalCase(
        name="starter:build_portfolio",
        prompt=f"{STARTER_PROMPTS['build_portfolio'][1]}\n\nUser: I opened a Chase Sapphire Preferred in March 2024.",
        expected_all_tools=("get_portfolio", "lookup_card_details"),
    ),
    EvalCase(
        name="starter:can_i_get",
        prompt=f"{STARTER_PROMPTS['can_i_get'][1]}\n\nUser: Can I get the Chase Sapphire Preferred?",
        expected_all_tools=("get_portfolio", "evaluate_card_application_rules", "check_chase_5_24"),
    ),
    EvalCase(
        name="starter:next_card",
        prompt=f"{STARTER_PROMPTS['next_card'][1]}\n\nUser: I want Chase points for Hyatt stays.",
        expected_all_tools=("get_portfolio",),
        expected_any_tools=("get_next_card_recommendation", "search_data_points"),
    ),
    EvalCase(
        name="starter:evaluate_redemption",
        prompt=(
            f"{STARTER_PROMPTS['evaluate_redemption'][1]}\n\n"
            "User: Should I spend 25,000 Hyatt points or $600 cash on a hotel night?"
        ),
        expected_any_tools=("estimate_award_redemption_value", "evaluate_point_valuation"),
    ),
    EvalCase(
        name="starter:annual_fee_review",
        prompt=f"{STARTER_PROMPTS['annual_fee_review'][1]}\n\nUser: Review my upcoming annual fees.",
        expected_all_tools=("get_portfolio", "get_upcoming_deadlines"),
    ),
    EvalCase(
        name="starter:whats_coming_up",
        prompt=STARTER_PROMPTS["whats_coming_up"][1],
        expected_all_tools=("get_upcoming_deadlines", "check_chase_5_24"),
    ),
    EvalCase(
        name="user:5_24_check",
        prompt="Am I under Chase 5/24 right now?",
        expected_any_tools=("check_chase_5_24", "get_portfolio"),
    ),
    EvalCase(
        name="user:transfer_routes",
        prompt="Which bank points can I transfer to Hyatt and at what ratio?",
        expected_all_tools=("find_transfer_routes",),
    ),
    EvalCase(
        name="user:elite_status_plan",
        prompt="I have 4,000 MQDs so far this year. How far am I from Delta Gold, counting my cards?",
        expected_all_tools=("plan_elite_status",),
    ),
    EvalCase(
        name="user:retention_data_points",
        prompt="What retention offers are people getting on the Amex Platinum lately?",
        expected_any_tools=("lookup_retention_playbook", "search_data_points"),
    ),
)


def score_run(case: EvalCase, called_tools: list[str] | tuple[str, ...], response_text: str) -> EvalResult:
    called = tuple(called_tools)
    called_set = set(called)
    issues: list[str] = []

    missing_all = [t for t in case.expected_all_tools if t not in called_set]
    if missing_all:
        issues.append("missing expected tool(s): " + ", ".join(missing_all))

    if case.expected_any_tools and not (called_set & set(case.expected_any_tools)):
        issues.append("expected one of: " + ", ".join(case.expected_any_tools))

    forbidden_used = [t for t in case.forbidden_tools if t in called_set]
    if forbidden_used:
        issues.append("called forbidden tool(s): " + ", ".join(forbidden_used))

    lowered = response_text.lower()
    bad_phrases = [p for p in case.forbidden_phrases if p.lower() in lowered]
    if bad_phrases:
        issues.append("used forbidden phrase(s): " + ", ".join(bad_phrases))

    if not response_text.strip():
        issues.append("empty response")

    points = max(0, 100 - 25 * len(issues))
    return EvalResult(
        name=case.name,
        passed=not issues,
        score=points,
        called_tools=called,
        issues=tuple(issues),
        response_preview=response_text.strip()[:200],
    )


@dataclass
class ModelTurn:
    """Normalized turn output from an LLM: either tool calls to execute or a final text answer."""

    tool_calls: list[tuple[str, dict[str, Any]]] = field(default_factory=list)
    text: str = ""


def run_cases(
    cases: tuple[EvalCase, ...] | list[EvalCase],
    tool_executor: Callable[[str, dict[str, Any]], Any],
    model_turn_fn: Callable[[list[dict[str, Any]]], ModelTurn],
    *,
    max_turns: int = 6,
    allow_writes: bool = False,
) -> list[EvalResult]:
    results: list[EvalResult] = []
    for case in cases:
        history: list[dict[str, Any]] = [{"role": "user", "content": case.prompt}]
        called: list[str] = []
        final_text = ""
        for _ in range(max_turns):
            turn = model_turn_fn(history)
            if not turn.tool_calls:
                final_text = turn.text
                break
            tool_outputs = []
            for name, args in turn.tool_calls:
                called.append(name)
                if not allow_writes and name in WRITE_TOOLS:
                    output = {"dry_run": True, "tool": name, "status": "blocked_in_eval"}
                else:
                    try:
                        output = tool_executor(name, args)
                    except Exception as exc:
                        # Never forward raw exceptions (may carry DB/owner details) to an external LLM.
                        output = {"error": f"Tool failed ({type(exc).__name__})"}
                tool_outputs.append({"name": name, "args": args, "output": output})
            history.append({"role": "assistant", "tool_calls": tool_outputs})
        results.append(score_run(case, called, final_text))
    return results


def summary(results: list[EvalResult]) -> dict[str, Any]:
    total = len(results)
    passed = sum(r.passed for r in results)
    avg_score = round(sum(r.score for r in results) / total) if total else 0
    return {"total": total, "passed": passed, "failed": total - passed, "avg_score": avg_score}
