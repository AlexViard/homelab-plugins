---
description: List listening ports on this host, map them to services and containers, and flag anything bound to all interfaces
allowed-tools: Bash(ss:*), Bash(sudo ss:*), Bash(docker ps:*)
---

List what this machine is listening on and who can reach it.

1. Run `sudo ss -tulpnH` (fall back to `ss -tulpnH` without sudo if it fails) and `docker ps --format '{{.Names}}\t{{.Ports}}'` (skip if Docker is absent).
2. Build one table: port, protocol, bound address, process or container, and a reach column (`local`, `LAN`, `all interfaces`).
3. Sort so that services bound to `0.0.0.0` / `::` come first, and mark with ⚠ those that look like admin panels or databases.
4. End with at most three concrete suggestions. For a full audit including the firewall, suggest the `network-audit` skill.

$ARGUMENTS
