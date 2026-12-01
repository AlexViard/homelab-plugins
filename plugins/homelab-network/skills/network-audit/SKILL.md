---
name: network-audit
description: Audit the network exposure of a homelab host or NAS. Use when the user asks what is exposed on their server, which ports are open, whether their firewall (nftables, iptables, ufw) is correct, whether their docker compose publishes services to the LAN or internet, or asks to "audit", "check" or "harden" the network side of a self-hosted box. Not for application-level code review or cloud VPC/IAM setups.
---

# Homelab network audit

Goal: produce a short, prioritized report of what this host exposes, to whom, and what to change. Read-only by default: never modify firewall rules, sshd or containers during the audit.

## 1. Collect facts (read-only)

Run what is available, skip what is not, and note what you could not check:

| What | Commands |
|---|---|
| Listening sockets | `ss -tulpnH` (needs sudo for process names) |
| Firewall | `sudo nft list ruleset`, else `sudo iptables -S` and `sudo ip6tables -S`, else `sudo ufw status verbose` |
| Docker published ports | `docker ps --format '{{.Names}}\t{{.Ports}}'` and any `compose.yaml` / `docker-compose.yml` in scope |
| SSH | `sudo sshd -T 2>/dev/null \| grep -Ei '^(port\|permitrootlogin\|passwordauthentication\|pubkeyauthentication\|allowusers\|listenaddress)'` |
| VPN | `wg show` (WireGuard), `tailscale status` |
| Interfaces and routes | `ip -br addr`, `ip route` |

Docker bypasses ufw: ports published as `8080:80` are reachable even if ufw says deny, because Docker writes its own iptables rules in the `DOCKER` chain. Always check published ports against the firewall, never trust ufw alone.

## 2. Classify each listening service

For every socket, decide its reach:

- **Local only**: bound to `127.0.0.1`, `::1` or a unix socket.
- **LAN**: bound to a private address (`10/8`, `172.16/12`, `192.168/16`, `fd00::/8`) or to `0.0.0.0` / `::` behind a firewall that only allows the LAN.
- **VPN only**: bound to the `wg*` / `tailscale0` interface address, or firewalled to that interface.
- **Internet**: bound to `0.0.0.0` / `::` with no firewall restriction, or port-forwarded on the router (ask the user, you cannot see the router).

## 3. Findings, by severity

Flag at least these:

- **Critical**: admin panels (NAS web UI, Portainer, Proxmox, router UI, database ports 3306/5432/6379/27017) reachable from the internet; SSH with `PasswordAuthentication yes` on the internet; `PermitRootLogin yes`.
- **High**: any service on `0.0.0.0` with no firewall at all; Docker ports published on all interfaces when a reverse proxy already fronts them; default policy `ACCEPT` on INPUT.
- **Medium**: no IPv6 rules while IPv6 is up (IPv4-only firewalls leave v6 wide open); UPnP enabled on the router; services without TLS on the LAN that carry credentials.
- **Info**: things that are fine but worth knowing.

## 4. Report format

```
## Network audit: <hostname>

| Port | Service | Bound to | Reach | Severity |
|---|---|---|---|---|

### Findings
1. [Critical] ... -> fix: ...

### Not checked
- ...
```

Each fix must be concrete (the exact compose change, nft rule or sshd line). For anything that touches SSH or the firewall on a remote host, include a lockout-safe procedure: keep the current session open, test from a second session, and schedule a rollback (for example `sudo systemd-run --on-active=5m nft -f /etc/nftables.conf.bak`) before applying.
