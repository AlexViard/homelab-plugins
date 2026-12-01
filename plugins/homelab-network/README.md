# homelab-network

Network side of a homelab: see what you expose, reach your services from outside safely, and don't lock yourself out while changing it.

```
/plugin install homelab-network@homelab-plugins
```

- **`network-audit`** (skill): "what's open on my NAS?", "audit my firewall". Read-only, severity-ranked report.
- **`remote-access`** (skill): "how do I reach Jellyfin from outside?". Tailscale / WireGuard / reverse proxy + TLS / Cloudflare Tunnel, chosen from your situation.
- **`exposure-reviewer`** (agent): reviews compose files, proxy configs and firewall rules for over-exposure.
- **`/homelab-network:ports`** (command): every listening port, its service and its reach.
- **Lockout guard** (hook): asks before `nft flush ruleset`, `ufw enable`, `systemctl restart sshd`, edits to `sshd_config`, interfaces going down, etc. Requires `python3`.
