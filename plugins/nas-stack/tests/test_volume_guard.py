"""Unit tests for the nas-stack volume guard hook."""

import json
import subprocess
import sys
import unittest
from pathlib import Path

HOOK = Path(__file__).resolve().parent.parent / "hooks" / "volume_guard.py"


def run_hook(payload) -> dict | None:
    raw = payload if isinstance(payload, str) else json.dumps(payload)
    result = subprocess.run([sys.executable, str(HOOK)], input=raw, capture_output=True, text=True, timeout=10)
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout) if result.stdout.strip() else None


def bash(command: str) -> dict:
    return {"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": command}}


class RiskyCommandsAsk(unittest.TestCase):
    RISKY = [
        "docker compose down -v",
        "docker compose down --volumes",
        "docker-compose down -v --remove-orphans",
        "cd stacks/immich && docker compose down -v",
        "docker compose -f /srv/stacks/jellyfin/compose.yaml down --volumes",
        "docker volume rm immich_pgdata",
        "docker volume prune -f",
        "docker system prune -a --volumes",
        "docker compose rm -sfv",
        "docker compose rm -f -v db",
        "docker rm -v old-container",
        "sudo rm -rf stacks/jellyfin/config",
        "rm -rf /volume1/docker/immich/postgres",
        "sudo chown -R 1000:1000 /volume1",
    ]

    def test_risky_commands_ask(self):
        for command in self.RISKY:
            with self.subTest(command=command):
                out = run_hook(bash(command))
                self.assertIsNotNone(out, f"expected a decision for: {command}")
                decision = out["hookSpecificOutput"]
                self.assertEqual(decision["permissionDecision"], "ask")
                self.assertIn("volume guard", decision["permissionDecisionReason"])


class SafeCommandsPass(unittest.TestCase):
    SAFE = [
        "docker compose down",
        "docker compose up -d",
        "docker compose pull && docker compose up -d",
        "docker compose logs -f --since 5m",
        "docker volume ls",
        "docker volume inspect immich_pgdata",
        "docker system prune -f",
        "docker system df",
        "rm -rf /tmp/build",
        "sudo chown -R 1000:1000 /volume1/media/movies",
        "docker compose -f compose.yaml config",
    ]

    def test_safe_commands_pass(self):
        for command in self.SAFE:
            with self.subTest(command=command):
                self.assertIsNone(run_hook(bash(command)), f"unexpected decision for: {command}")


class Robustness(unittest.TestCase):
    def test_malformed_payload_does_not_block(self):
        self.assertIsNone(run_hook("{oops"))

    def test_other_tools_ignored(self):
        self.assertIsNone(run_hook({"tool_name": "Write", "tool_input": {"file_path": "compose.yaml"}}))


if __name__ == "__main__":
    unittest.main()
