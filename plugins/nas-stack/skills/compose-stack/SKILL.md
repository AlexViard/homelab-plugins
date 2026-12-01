---
name: compose-stack
description: Write, restructure or fix Docker Compose stacks for self-hosted services on a NAS or home server (Jellyfin, Immich, Nextcloud, Home Assistant, Vaultwarden, Paperless...). Use when the user wants to add a service to their NAS, migrate an app from the NAS vendor's app center to Compose, organize their stacks, gets "permission denied" between a container and a NAS share, or asks which PUID/PGID or user to give a container. Not for Kubernetes, cloud deployments, or Dockerfiles for the user's own app.
---

# Compose stacks on a NAS

Goal: stacks that survive a reboot, an update and a disk swap, and that someone can understand six months later.

## 1. Look before writing

- Find where stacks live (ask, or look for `compose.yaml` / `docker-compose.yml` under `/volume*/docker`, `/srv`, `~/stacks`, `/opt/stacks`).
- Find the data pool path and its filesystem: `df -hT`, `findmnt -no SOURCE,FSTYPE,TARGET`. On NAS systems the big pool is usually mounted under `/volume1` or similar.
- Find the user and group that own the media/data shares: `stat -c '%U:%G %u:%g' <share>`. Containers must run with those IDs.
- Check what is already running: `docker compose ls`, `docker ps`.

## 2. Layout

One directory per stack, versionable with git:

```
stacks/
  jellyfin/
    compose.yaml
    .env            # never committed: secrets, IDs, paths
    .env.example    # committed: same keys, placeholder values
  immich/
    ...
```

Group services that live and die together (an app + its database) in one stack; keep unrelated apps in separate stacks so one update can't break another.

## 3. Rules for every service

| Rule | Why |
|---|---|
| Pin the image tag (`jellyfin/jellyfin:10.10.3`, not `latest`) | Updates become a deliberate, reversible change |
| `restart: unless-stopped` | Comes back after a reboot, stays down when you stop it |
| `PUID`/`PGID` or `user: "${UID}:${GID}"` matching the share owner | No more permission errors, no containers writing as root on your data |
| Config in a bind mount next to the stack (`./config:/config`), data on the pool (`${MEDIA_ROOT}:/media:ro`) | Config is backed up with the stack, media is mounted read-only when the app only reads it |
| A `healthcheck` when the image doesn't ship one | `docker compose ps` tells you what is actually broken |
| No `ports:` for services only reached through a reverse proxy; otherwise bind to the LAN IP or `127.0.0.1` | Docker ports bypass the host firewall |
| Secrets in `.env` or Docker secrets, never inline | The compose file can be shared and committed |
| Hardware access only where needed (`devices: [/dev/dri:/dev/dri]` for transcoding) | Least privilege |

Never mount `/var/run/docker.sock` unless the service's whole job is managing Docker, and then read-only if the app supports it.

## 4. Migrating from the vendor app center

1. Stop the app-center version, note its config path and copy the config directory to `stacks/<app>/config`.
2. Write the compose file with the same image version the app center used, same ports, same volume targets.
3. `docker compose up -d`, check the app sees its old config and library.
4. Only after a few days of it working, remove the app-center version and its leftover data.

## 5. Deliverable

The full `compose.yaml`, the `.env.example`, the exact commands to create directories with the right ownership, and how to check it works (`docker compose ps`, logs, a URL to open). If a network exposure question comes up, point to the `homelab-network` plugin's `network-audit` skill when it is installed.
