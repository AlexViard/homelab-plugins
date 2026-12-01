# homelab-plugins

[![CI](https://github.com/AlexViard/homelab-plugins/actions/workflows/ci.yml/badge.svg)](https://github.com/AlexViard/homelab-plugins/actions/workflows/ci.yml)
![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)

A [Claude Code](https://claude.com/claude-code) plugin marketplace for people who run their own servers: homelab networking, NAS stacks, media servers and backups.

Every plugin here is used on a real setup (a Debian homelab and a UGREEN NAS), tested in CI, and ships with evals that check its skills fire when they should and stay quiet when they shouldn't.

## Install

In Claude Code:

```
/plugin marketplace add AlexViard/homelab-plugins
/plugin install homelab-network@homelab-plugins
```

## Plugins

| Plugin | Status | What it does |
|---|---|---|
| [homelab-network](plugins/homelab-network) | ✅ available | Network exposure audit, safe remote access design, lockout guard for firewall and SSH changes |
| nas-stack | 🚧 planned | Docker Compose stacks on a NAS: volumes, permissions, updates, healthchecks |
| media-server | 🚧 planned | Jellyfin setup and troubleshooting, plus an MCP server to query your Jellyfin instance |
| backup-guard | 🚧 planned | Backup verification, disk and RAID health, alerts before things break |
| webos-tv | 🚧 planned | Build, package and deploy React apps to LG webOS TVs, remote-control navigation review |

### homelab-network

| Component | Type | |
|---|---|---|
| `network-audit` | skill | Read-only audit of what a host exposes (sockets, nftables/iptables/ufw, Docker published ports, SSH, VPN), with a severity-ranked report. Knows that Docker bypasses ufw. |
| `remote-access` | skill | Picks the right pattern (Tailscale, WireGuard, reverse proxy + TLS, Cloudflare Tunnel) from who needs access and what the connection looks like (CGNAT, dynamic IP), then gives exact configs. |
| `exposure-reviewer` | agent | Reviews compose files, proxy configs and firewall rules in a repo for services exposed wider than intended. Read-only tools. |
| `/homelab-network:ports` | command | One table of every listening port, the service or container behind it, and who can reach it. |
| lockout guard | hook | `PreToolUse` hook that asks for confirmation before commands or edits that can cut off a remote box (`nft flush ruleset`, `ufw enable`, restarting `sshd`, editing `sshd_config`...), with a rollback procedure. |

## How it's tested

- **Manifests**: `claude plugin validate` on the marketplace and every plugin.
- **Hooks**: Python unit tests feed real hook payloads to each hook script.
- **Skill triggering**: each skill has `evals/trigger_eval.json`, a list of prompts that should and should not trigger it. [`scripts/run_trigger_evals.py`](scripts/run_trigger_evals.py) runs them through `claude -p` with only that plugin loaded and fails below 85% accuracy.

Run locally:

```bash
claude plugin validate .
python3 -m unittest discover -s plugins/homelab-network/tests -v
python3 scripts/run_trigger_evals.py homelab-network
```

## Repository layout

```
.claude-plugin/marketplace.json     marketplace manifest
plugins/<name>/
  .claude-plugin/plugin.json        plugin manifest
  skills/<skill>/SKILL.md           skill instructions
  skills/<skill>/evals/             trigger evals
  agents/  commands/  hooks/        other components
  tests/                            unit tests for hook scripts
scripts/run_trigger_evals.py        eval runner
```

## License

MIT
