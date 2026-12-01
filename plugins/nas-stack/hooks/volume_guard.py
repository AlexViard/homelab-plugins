#!/usr/bin/env python3
"""PreToolUse hook: ask before Docker commands that destroy volumes or persistent data.

Prints a PreToolUse "ask" decision when the Bash command matches a risky pattern,
otherwise prints nothing so the normal permission flow runs. Never denies outright.
"""

import json
import re
import sys

RISKY_COMMANDS = [
    (r"\bdocker[\s-]compose\b.*\bdown\b.*(\s-[a-zA-Z]*v[a-zA-Z]*\b|\s--volumes\b)", "removes the stack's named volumes"),
    (r"\bdocker\s+volume\s+(rm|remove)\b", "deletes Docker volumes"),
    (r"\bdocker\s+volume\s+prune\b", "deletes every unused Docker volume"),
    (r"\bdocker\s+system\s+prune\b.*--volumes\b", "deletes every unused Docker volume"),
    (r"\bdocker[\s-]compose\b.*\brm\b.*(\s-[a-zA-Z]*v[a-zA-Z]*\b|\s--volumes\b)", "removes containers with their anonymous volumes"),
    (r"\bdocker\s+(container\s+)?rm\b.*(\s-[a-zA-Z]*v[a-zA-Z]*\b|\s--volumes\b)", "removes containers with their anonymous volumes"),
    (r"\brm\s+-[a-zA-Z]*r[a-zA-Z]*\s+.*/(config|data|appdata|db|database|postgres|mysql)\b/?(\s|$)", "recursively deletes an app's config or data directory"),
    (r"\bchown\s+-R\b.*\s/volume\d+/?(\s|$)", "recursively changes ownership of a whole storage pool"),
]

SAFE_PROCEDURE = (
    "If this data matters: back it up first (copy the directory, or "
    "`docker run --rm -v <vol>:/v -v $PWD:/b alpine tar czf /b/<vol>.tgz -C /v .`), "
    "or use `docker compose down` without -v, which keeps volumes."
)


def check(payload: dict) -> str | None:
    if payload.get("tool_name") != "Bash":
        return None
    command = (payload.get("tool_input") or {}).get("command", "")
    for pattern, reason in RISKY_COMMANDS:
        if re.search(pattern, command):
            return f"This command {reason}."
    return None


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        return 0

    reason = check(payload)
    if reason:
        json.dump(
            {
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": "ask",
                    "permissionDecisionReason": f"[nas-stack volume guard] {reason} {SAFE_PROCEDURE}",
                }
            },
            sys.stdout,
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
