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
/plugin install nas-stack@homelab-plugins
/plugin install backup-guard@homelab-plugins
```

## Plugins

| Plugin | Status | What it does |
|---|---|---|
| [homelab-network](plugins/homelab-network) | ✅ available | Network exposure audit, safe remote access design, lockout guard for firewall and SSH changes |
| [nas-stack](plugins/nas-stack) | ✅ available | Docker Compose stacks on a NAS: layout, permissions, safe updates and rollbacks, volume guard |
| [backup-guard](plugins/backup-guard) | ✅ available | 3-2-1 backups, restore tests, SMART and RAID health, guard against commands that erase disks or backups |
| media-server | 🚧 planned | Jellyfin setup and troubleshooting, plus an MCP server to query your Jellyfin instance |
| webos-tv | 🚧 planned | Build, package and deploy React apps to LG webOS TVs, remote-control navigation review |

### homelab-network

| Component | Type | |
|---|---|---|
| `network-audit` | skill | Read-only audit of what a host exposes (sockets, nftables/iptables/ufw, Docker published ports, SSH, VPN), with a severity-ranked report. Knows that Docker bypasses ufw. |
| `remote-access` | skill | Picks the right pattern (Tailscale, WireGuard, reverse proxy + TLS, Cloudflare Tunnel) from who needs access and what the connection looks like (CGNAT, dynamic IP), then gives exact configs. |
| `exposure-reviewer` | agent | Reviews compose files, proxy configs and firewall rules in a repo for services exposed wider than intended. Read-only tools. |
| `/homelab-network:ports` | command | One table of every listening port, the service or container behind it, and who can reach it. |
| lockout guard | hook | `PreToolUse` hook that asks for confirmation before commands or edits that can cut off a remote box (`nft flush ruleset`, `ufw enable`, restarting `sshd`, editing `sshd_config`...), with a rollback procedure. |

### nas-stack

| Component | Type | |
|---|---|---|
| `compose-stack` | skill | Writes or restructures stacks: one directory per stack, pinned tags, PUID/PGID matching the share owner, config next to the stack and data on the pool, healthchecks, secrets in `.env`. Includes migrating apps out of the NAS vendor's app center. |
| `stack-updates` | skill | Updates as reversible changes: release notes, config and database backup, one major version at a time, rollback with or without schema migration, notify-only instead of blind auto-updates. |
| `stack-reviewer` | agent | Reviews compose files for unpinned tags, missing restart policies and healthchecks, data lost on recreate, root containers on user shares, inline secrets. Read-only tools. |
| `/nas-stack:status` | command | Health of every stack (running, unhealthy, restarting) plus disk usage, on one screen. |
| volume guard | hook | Asks before `docker compose down -v`, `docker volume rm/prune`, `docker system prune --volumes`, deleting an app's data directory or `chown -R` on a whole pool. |

### backup-guard

| Component | Type | |
|---|---|---|
| `backup-strategy` | skill | Classifies data by value, designs a 3-2-1 setup (restic, Borg, rclone, vendor tool), dumps databases properly, sets retention, and always includes a restore test and a staleness alert. |
| `disk-health` | skill | Reads the SMART raw values that actually predict failure, interprets mdadm / btrfs / ZFS states, gives a replacement procedure by serial number and sets up monitoring. |
| `restore-tester` | agent | Finds the backup jobs, checks snapshot age and integrity, restores a sample into a temp directory and verifies it. Never touches live data or prunes. |
| `/backup-guard:check` | command | Read-only verdict per disk (OK / watch / replace), array state and full filesystems. |
| disk guard | hook | Asks before `mkfs`, `wipefs`, `dd` onto a disk, destructive `mdadm`, partition table wipes, `zpool/zfs destroy`, `restic forget/prune`, `borg prune/delete`, `rclone sync/purge`. Dry runs pass through. |

## How it's tested

- **Manifests**: `claude plugin validate` on the marketplace and every plugin.
- **Hooks**: Python unit tests feed real hook payloads to each hook script.
- **Skill triggering**: each skill has `evals/trigger_eval.json`, a list of prompts that should and should not trigger it. [`scripts/run_trigger_evals.py`](scripts/run_trigger_evals.py) runs them through `claude -p` with only that plugin loaded and fails below 80% accuracy. Results vary a little between runs; misses are printed with what Claude did instead (often a sibling command or reading files first), which is how descriptions get tuned.

Run locally:

```bash
claude plugin validate .
for d in plugins/*/tests; do python3 -m unittest discover -s "$d" -v; done
python3 scripts/run_trigger_evals.py            # all skills, or pass a plugin name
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
