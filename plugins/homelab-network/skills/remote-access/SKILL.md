---
name: remote-access
description: Design safe remote access to self-hosted services (NAS, Jellyfin, Home Assistant, dashboards) from outside the home network. Use when the user wants to reach their homelab remotely, asks about port forwarding, exposing a service to the internet, choosing between Tailscale, WireGuard, Cloudflare Tunnel or a reverse proxy (Caddy, Traefik, Nginx Proxy Manager), or setting up TLS certificates and domains for home services. Not for corporate VPN or cloud load balancer design.
---

# Remote access for a homelab

Default stance: **nothing is exposed to the internet unless there is a reason.** Most homelabs only need a VPN.

## 1. Ask, don't assume

Before recommending anything, find out:

1. **Who** needs access: only the user, family on their own devices, or people the user can't install software for?
2. **Which** services, and does any of them need to work on devices that can't run a VPN client (a smart TV, a friend's browser)?
3. **What** the connection looks like: public IPv4, CGNAT (common on 4G/5G boxes and some fibre offers), dynamic IP?
4. What already exists: domain name, router model, current reverse proxy.

## 2. Pick the pattern

| Situation | Recommendation |
|---|---|
| Only the user's own devices | **Tailscale** (zero port forwarding, works behind CGNAT) or **WireGuard** on the router/NAS with a single UDP port forwarded |
| Family devices that can run an app | Tailscale with shared nodes or ACLs per user |
| Must work without a client (TV, browser of a third party) | Reverse proxy (Caddy or Traefik) with TLS, exposing **only** that service, with authentication in front if the app's own auth is weak |
| Behind CGNAT and must be public | Cloudflare Tunnel or a small VPS relaying over WireGuard |

Never expose directly: NAS admin UI, SSH with passwords, Docker socket, Portainer, databases, router admin.

## 3. Reverse proxy rules (when one is needed)

- Publish **only 80/443** on the router, pointing at the proxy. Backend containers bind to `127.0.0.1` or a Docker network, never `0.0.0.0`.
- Automatic TLS: Caddy does it by default; Traefik needs a certresolver. Use the DNS-01 challenge if port 80 can't be forwarded or for wildcard certificates.
- Add security headers and, for anything sensitive, an auth layer (Authelia, Authentik, or the proxy's basic auth over TLS).
- Set `trusted proxies` in the app (Jellyfin, Home Assistant, Nextcloud) so it sees real client IPs, then enable fail2ban or CrowdSec on those logs.

## 4. Deliverable

Give the user:
1. A one-paragraph architecture summary and a small diagram (Mermaid `flowchart LR`: Internet -> router -> proxy/VPN -> services).
2. The exact config to apply (compose snippet, Caddyfile, WireGuard peer config with placeholder keys, router port forward).
3. A verification checklist: test from mobile data (not the home Wi-Fi), check the certificate, run the `network-audit` skill again to confirm nothing else leaked.

Never put real keys, tokens or public IPs in files that might be committed; use placeholders and `.env`.
