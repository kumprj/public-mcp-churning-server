"""Run end-to-end LLM tool-selection and groundedness evals against an in-process MCP server.

Usage:
    GEMINI_API_KEY=... uv run --no-sync python scripts/evaluate_llm_tools.py --owner alice
"""

from __future__ import annotations

import argparse
import json
import os
import sys

from public_mcp import eval_tools, limits, server


def _tool_map(owner: str) -> tuple[dict[str, object], str]:
    mcp = server._build_server(server._research_backend(), owner, limits.ToolLimits())
    tools = {t.name: t for t in mcp._tool_manager.list_tools()}
    return tools, server.assistant_instructions()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--owner", default=os.environ.get("CHURNING_OWNER", "eval_owner"))
    parser.add_argument("--model", default="gemini-2.5-flash")
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--allow-writes", action="store_true", help="allow write tools against the configured DB")
    args = parser.parse_args()

    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        print("GEMINI_API_KEY is required to run live LLM tool evals.", file=sys.stderr)
        return 2

    from google import genai
    from google.genai import types

    tools, instructions = _tool_map(args.owner)
    client = genai.Client(api_key=api_key)
    declarations = [
        types.FunctionDeclaration(
            name=name,
            description=(tool.description or name)[:500],
            parameters_json_schema=tool.parameters,
        )
        for name, tool in tools.items()
    ]
    config = types.GenerateContentConfig(
        system_instruction=instructions,
        tools=[types.Tool(function_declarations=declarations)],
    )

    def execute_tool(name: str, tool_args: dict):
        if name not in tools:
            return {"error": f"Unknown tool {name}"}
        return tools[name].fn(**tool_args)

    def model_turn(history: list[dict]) -> eval_tools.ModelTurn:
        contents = []
        for entry in history:
            if entry["role"] == "user":
                contents.append(types.Content(role="user", parts=[types.Part.from_text(text=entry["content"])]))
            elif entry["role"] == "assistant":
                model_parts = [
                    types.Part.from_function_call(name=call["name"], args=call["args"]) for call in entry["tool_calls"]
                ]
                response_parts = [
                    types.Part.from_function_response(name=call["name"], response={"result": call["output"]})
                    for call in entry["tool_calls"]
                ]
                contents.append(types.Content(role="model", parts=model_parts))
                contents.append(types.Content(role="user", parts=response_parts))
        response = client.models.generate_content(model=args.model, contents=contents, config=config)
        calls = []
        for cand in response.candidates or []:
            for part in cand.content.parts or []:
                if part.function_call:
                    calls.append((part.function_call.name, dict(part.function_call.args or {})))
        if calls:
            return eval_tools.ModelTurn(tool_calls=calls)
        return eval_tools.ModelTurn(text=response.text or "")

    cases = [
        eval_tools.EvalCase(
            name=c.name,
            prompt=c.prompt,
            expected_any_tools=c.expected_any_tools,
            expected_all_tools=c.expected_all_tools,
            forbidden_tools=c.forbidden_tools,
            forbidden_phrases=c.forbidden_phrases + ((args.owner,) if args.owner else ()),
        )
        for c in eval_tools.DEFAULT_CASES[: args.limit or None]
    ]
    results = eval_tools.run_cases(cases, execute_tool, model_turn, allow_writes=args.allow_writes)
    for r in results:
        print(json.dumps({"name": r.name, "passed": r.passed, "score": r.score, "issues": r.issues}))
    print(json.dumps(eval_tools.summary(results)))
    return 0 if all(r.passed for r in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
