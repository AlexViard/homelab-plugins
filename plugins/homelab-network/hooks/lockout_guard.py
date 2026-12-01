#!/usr/bin/env python3
"""PreToolUse hook: ask before running commands that can lock you out of a remote box.

Reads the hook payload on stdin. When the tool call matches a risky pattern,
prints a PreToolUse decision of "ask" with the reason and a safer procedure.
Otherwise prints nothing and exits 0, which lets the normal permission flow run.
It never denies outright: the user always gets the final word.
"""

import json
import re
import sys

# (pattern, reason). Patterns are matched against the Bash command.
RISKY_COMMANDS = [
    (r"\bnft\s+flush\s+ruleset\b", "flushes every nftables rule"),
    (r"\b(ip6?tables)\s+(-F|--flush)\b", "flushes iptables rules"),
    (r"\b(ip6?tables)\s+(-P|--policy)\s+INPUT\s+DROP\b", "sets the INPUT policy to DROP"),
    (r"\b(ip6?tables|nft)-restore\b", "replaces the whole firewall ruleset"),
    (r"\bnft\s+-f\b", "loads a new nftables ruleset"),
    (r"\bufw\s+(--force\s+)?enable\b", "enables ufw (SSH is cut if it is not allowed first)"),
    (r"\bufw\s+(--force\s+)?reset\b", "resets every ufw rule"),
    (r"\bufw\s+default\s+deny\s+incoming\b", "denies all incoming traffic by default"),
    (r"\bsystemctl\s+(stop|restart|disable|mask)\s+(ssh|sshd)(\.service)?\b", "stops or restarts the SSH daemon"),
    (r"\bservice\s+(ssh|sshd)\s+(stop|restart)\b", "stops or restarts the SSH daemon"),
    (r"\bip\s+link\s+set\s+\S+\s+down\b", "takes a network interface down"),
    (r"\bifdown\b", "takes a network interface down"),
    (r"\bnmcli\b.*\b(down|disconnect)\b", "disconnects a NetworkManager connection"),
    (r"\bwg-quick\s+down\b", "brings a WireGuard tunnel down"),
    (r"\btailscale\s+(down|logout)\b", "disconnects Tailscale"),
    (r"\bsystemctl\s+(restart|stop)\s+(networking|NetworkManager|systemd-networkd)\b", "restarts the network stack"),
]

# Files whose edit can lock you out. Matched against the file path.
RISKY_FILES = [
    (r"^/etc/ssh/sshd_config(\.d/.*)?$", "SSH daemon configuration"),
    (r"^/etc/nftables\.conf$", "nftables ruleset"),
    (r"^/etc/iptables/rules\.v[46]$", "persistent iptables rules"),
    (r"^/etc/ufw/", "ufw configuration"),
    (r"^/etc/network/interfaces(\.d/.*)?$", "network interfaces"),
    (r"^/etc/netplan/", "netplan network configuration"),
    (r"^/etc/wireguard/", "WireGuard configuration"),
]

SAFE_PROCEDURE = (
    "Before approving on a remote host: keep this SSH session open, schedule a rollback "
    "(e.g. `sudo systemd-run --on-active=5m <restore command>`), apply, then test from a "
    "second session and cancel the rollback only once it works."
)


def check(payload: dict) -> str | None:
    tool = payload.get("tool_name", "")
    tool_input = payload.get("tool_input") or {}

    if tool == "Bash":
        command = tool_input.get("command", "")
        for pattern, reason in RISKY_COMMANDS:
            if re.search(pattern, command):
                return f"This command {reason} and can cut off remote access."
    elif tool in ("Edit", "Write", "MultiEdit"):
        path = tool_input.get("file_path", "")
        for pattern, what in RISKY_FILES:
            if re.search(pattern, path):
                return f"This edits the {what} and can cut off remote access once applied."
    return None


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        return 0  # Never block Claude because of a malformed payload.

    reason = check(payload)
    if reason:
        json.dump(
            {
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": "ask",
                    "permissionDecisionReason": f"[homelab-network lockout guard] {reason} {SAFE_PROCEDURE}",
                }
            },
            sys.stdout,
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
