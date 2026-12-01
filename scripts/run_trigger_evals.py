#!/usr/bin/env python3
"""Trigger evals: does each skill fire on the prompts it should, and stay quiet otherwise?

For every plugins/<plugin>/skills/<skill>/evals/trigger_eval.json, runs each query through
`claude -p` with only that plugin loaded and checks whether Claude invokes the skill.
Needs Claude Code installed and authenticated (ANTHROPIC_API_KEY in CI).

Usage:
  scripts/run_trigger_evals.py                      # every skill
  scripts/run_trigger_evals.py homelab-network      # one plugin
  scripts/run_trigger_evals.py --min-score 0.85     # fail below this accuracy
"""

import argparse
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def first_action(query: str, plugin_dir: Path, model: str | None, timeout: int) -> str:
    """Return what Claude did first: "Skill:<name>", another tool name, or "answered"."""
    cmd = [
        "claude", "-p", query,
        "--plugin-dir", str(plugin_dir),
        "--output-format", "stream-json", "--verbose",
        # Read-only: an eval must never touch the machine it runs on.
        "--disallowedTools", "Bash", "Edit", "Write", "MultiEdit", "NotebookEdit", "WebFetch", "WebSearch",
    ]
    if model:
        cmd += ["--model", model]

    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    try:
        for line in proc.stdout:
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue
            if event.get("type") != "assistant":
                continue
            for block in event.get("message", {}).get("content", []):
                if block.get("type") != "tool_use":
                    continue
                # The first tool call decides: either it loads our skill or it does something else.
                if block.get("name") == "Skill":
                    return f"Skill:{block.get('input', {}).get('skill', '')}"
                return block.get("name", "?")
        return "answered"
    finally:
        proc.kill()
        try:
            proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            pass


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("plugins", nargs="*", help="plugin names (default: all)")
    parser.add_argument("--model", default=None)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--timeout", type=int, default=120)
    parser.add_argument("--min-score", type=float, default=0.8)
    args = parser.parse_args()

    eval_files = sorted(ROOT.glob("plugins/*/skills/*/evals/trigger_eval.json"))
    if args.plugins:
        eval_files = [f for f in eval_files if f.parts[-5] in args.plugins]
    if not eval_files:
        print("No trigger evals found.", file=sys.stderr)
        return 1

    failed = False
    for eval_file in eval_files:
        skill = eval_file.parts[-3]
        plugin = eval_file.parts[-5]
        plugin_dir = ROOT / "plugins" / plugin
        cases = json.loads(eval_file.read_text())

        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            actions = list(pool.map(
                lambda c: first_action(c["query"], plugin_dir, args.model, args.timeout),
                cases,
            ))

        correct = 0
        print(f"\n{plugin}:{skill}")
        wanted = {f"Skill:{skill}", f"Skill:{plugin}:{skill}"}
        for case, action in zip(cases, actions):
            triggered = action in wanted
            ok = triggered == case["should_trigger"]
            correct += ok
            mark = "✓" if ok else "✗"
            expected = "trigger" if case["should_trigger"] else "no trigger"
            detail = "" if ok else f"  -> got: {action}"
            print(f"  {mark} [{expected:>10}] {case['query']}{detail}")
        score = correct / len(cases)
        print(f"  score: {correct}/{len(cases)} ({score:.0%})")
        if score < args.min_score:
            failed = True

    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
