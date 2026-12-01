"""Unit tests for the lockout guard hook. Run: python3 -m unittest discover -s plugins -p 'test_*.py'"""

import json
import subprocess
import sys
import unittest
from pathlib import Path

HOOK = Path(__file__).resolve().parent.parent / "hooks" / "lockout_guard.py"


def run_hook(payload) -> dict | None:
    raw = payload if isinstance(payload, str) else json.dumps(payload)
    result = subprocess.run(
        [sys.executable, str(HOOK)], input=raw, capture_output=True, text=True, timeout=10
    )
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout) if result.stdout.strip() else None


def bash(command: str) -> dict:
    return {"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": command}}


def edit(path: str, tool: str = "Edit") -> dict:
    return {"hook_event_name": "PreToolUse", "tool_name": tool, "tool_input": {"file_path": path}}


class RiskyCommandsAsk(unittest.TestCase):
    RISKY = [
        "sudo nft flush ruleset",
        "sudo iptables -F",
        "iptables --flush INPUT",
        "sudo ip6tables -P INPUT DROP",
        "sudo iptables-restore < /etc/iptables/rules.v4",
        "sudo nft -f /etc/nftables.conf",
        "sudo ufw enable",
        "sudo ufw --force enable",
        "sudo ufw reset",
        "sudo ufw default deny incoming",
        "sudo systemctl restart sshd",
        "sudo systemctl stop ssh.service",
        "sudo service ssh restart",
        "sudo ip link set eth0 down",
        "sudo ifdown enp3s0",
        "nmcli connection down 'Wired 1'",
        "sudo wg-quick down wg0",
        "tailscale down",
        "sudo systemctl restart networking",
        "ssh nas 'sudo nft flush ruleset'",
        "echo ok && sudo ufw enable",
    ]

    def test_risky_commands_ask(self):
        for command in self.RISKY:
            with self.subTest(command=command):
                out = run_hook(bash(command))
                self.assertIsNotNone(out, f"expected a decision for: {command}")
                decision = out["hookSpecificOutput"]
                self.assertEqual(decision["hookEventName"], "PreToolUse")
                self.assertEqual(decision["permissionDecision"], "ask")
                self.assertIn("lockout guard", decision["permissionDecisionReason"])


class SafeCommandsPass(unittest.TestCase):
    SAFE = [
        "ss -tulpn",
        "sudo nft list ruleset",
        "sudo iptables -S",
        "sudo ufw status verbose",
        "sudo ufw allow 22/tcp",
        "systemctl status sshd",
        "sudo sshd -t",
        "ip -br addr",
        "wg show",
        "tailscale status",
        "docker compose up -d",
    ]

    def test_safe_commands_pass(self):
        for command in self.SAFE:
            with self.subTest(command=command):
                self.assertIsNone(run_hook(bash(command)), f"unexpected decision for: {command}")


class RiskyFiles(unittest.TestCase):
    def test_risky_files_ask(self):
        for path, tool in [
            ("/etc/ssh/sshd_config", "Edit"),
            ("/etc/ssh/sshd_config.d/10-hardening.conf", "Write"),
            ("/etc/nftables.conf", "Edit"),
            ("/etc/iptables/rules.v4", "Write"),
            ("/etc/network/interfaces", "Edit"),
            ("/etc/netplan/01-netcfg.yaml", "MultiEdit"),
            ("/etc/wireguard/wg0.conf", "Write"),
        ]:
            with self.subTest(path=path):
                out = run_hook(edit(path, tool))
                self.assertIsNotNone(out)
                self.assertEqual(out["hookSpecificOutput"]["permissionDecision"], "ask")

    def test_other_files_pass(self):
        for path in ["/home/alex/compose.yaml", "/etc/hosts", "./sshd_config.example"]:
            with self.subTest(path=path):
                self.assertIsNone(run_hook(edit(path)))


class Robustness(unittest.TestCase):
    def test_malformed_payload_does_not_block(self):
        self.assertIsNone(run_hook("not json"))

    def test_other_tools_ignored(self):
        self.assertIsNone(run_hook({"tool_name": "Read", "tool_input": {"file_path": "/etc/ssh/sshd_config"}}))


if __name__ == "__main__":
    unittest.main()
