#!/usr/bin/env python3
"""Session-start hook that keeps the Graphify graph current.

Usage: graph_session.py claude|codex|antigravity

Local graph (graphify-out/ ignored by Git): refresh code relationships in the background and
name any docs that changed since an agent last indexed them.
Committed graph (CI regenerates it on main): never write it, since that would dirty the checkout
and block pulls. Say when the checkout is behind main instead.

A hook must never break or slow a session: the refresh and the fetch run detached, the
checks it waits for are local and capped at a second each, and every failure is silent. Standard library only,
and compatible with the Python 3.9 that ships with macOS. The same file is used in several repos.
"""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Runs in Graphify's own interpreter. Images are left out: they are rarely indexed, so they would
# always be reported. Graphify's needs_update flag is not used because its skill never clears it.
PENDING_DOCS = """
import json, sys
from pathlib import Path
from graphify.detect import detect_incremental
root = Path(sys.argv[1]).resolve()
new = detect_incremental(root, kind="semantic")["new_files"]
paths = [Path(p) for kind in ("document", "paper") for p in new.get(kind, [])]
print("PENDING" + json.dumps(sorted(str(p.relative_to(root)) if p.is_absolute() else str(p) for p in paths)))
"""


def run(*command):
    result = subprocess.run(command, cwd=ROOT, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=1)
    return result.stdout.strip() if result.returncode == 0 else ""


def start(*command, log=subprocess.DEVNULL):
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_SSH_COMMAND": "ssh -o BatchMode=yes"}
    subprocess.Popen(
        command, cwd=ROOT, env=env, stdin=subprocess.DEVNULL, stdout=log, stderr=log, start_new_session=True
    )


def committed_graph_message():
    behind = run("git", "rev-list", "--count", "HEAD..origin/main")
    start("git", "fetch", "--quiet", "origin", "main")  # For the next session; this one uses the last fetch.
    if behind in ("", "0"):
        return ""
    return (
        f"Graphify: this checkout is {behind} commit(s) behind origin/main, so the graph in graphify-out/ is out of "
        "date too. Tell the user, and pull main (with their agreement if there are local changes) before relying on "
        "it. Never commit graphify-out/; CI regenerates it."
    )


def pending_docs(graphify):
    with open(graphify, encoding="utf-8") as script:
        interpreter = script.readline().strip()
    if not interpreter.startswith("#!") or "python" not in interpreter:
        return []
    output = run(*interpreter[2:].split(), "-c", PENDING_DOCS, str(ROOT))
    found = [line for line in output.splitlines() if line.startswith("PENDING")]
    return json.loads(found[-1][len("PENDING") :]) if found else []


def local_graph_message(graphify):
    try:
        docs = pending_docs(graphify)
    except Exception:
        docs = []
    log_path = ROOT / "graphify-out" / ".session-update.log"
    with open(log_path, "w", encoding="utf-8") as log:
        start(graphify, "update", ".", log=log)
    if not docs:
        return ""
    names = ", ".join(docs[:8]) + (f" and {len(docs) - 8} more" if len(docs) > 8 else "")
    return (
        f"Graphify: code relationships are refreshing in the background, but {len(docs)} doc(s) changed since they "
        f"were last indexed: {names}. Before relying on the graph, and before handoff, run the graphify skill's "
        "`/graphify . --update` flow. Until then, do not describe the graph as current."
    )


def message():
    # Linked worktrees have no graph of their own to maintain; Graphify's Git hooks skip them too.
    if run("git", "rev-parse", "--absolute-git-dir") != run(
        "git", "rev-parse", "--path-format=absolute", "--git-common-dir"
    ):
        return ""
    if not (ROOT / "graphify-out" / "graph.json").is_file():
        return ""
    if run("git", "ls-files", "graphify-out/graph.json"):
        return committed_graph_message()
    graphify = shutil.which("graphify")
    return local_graph_message(graphify) if graphify else ""


def render(tool, text):
    if tool == "antigravity":
        return {"injectSteps": [{"systemMessage": {"systemMessage": text}}]} if text else {}
    if not text:
        return None
    return {"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": text}}


def main():
    tool = sys.argv[1] if len(sys.argv) > 1 else "claude"
    try:
        text = message()
    except Exception:
        text = ""
    output = render(tool, text)
    if output is not None:
        print(json.dumps(output))


if __name__ == "__main__":
    main()
