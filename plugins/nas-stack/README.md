# nas-stack

Self-hosted services on a NAS or home server with Docker Compose: stacks you can understand, update and roll back.

```
/plugin install nas-stack@homelab-plugins
```

- **`compose-stack`** (skill): "add Immich to my NAS", "move Jellyfin from the app center to compose", "permission denied on my share". One directory per stack, pinned tags, PUID/PGID matching your shares, healthchecks, secrets in `.env`.
- **`stack-updates`** (skill): "update my containers", "roll back Immich". Release notes check, backup before, one major version at a time, rollback procedure, notify-only instead of blind auto-updates.
- **`stack-reviewer`** (agent): reviews compose files for unpinned tags, missing restart policies and healthchecks, data in the container layer, root containers on user shares, inline secrets.
- **`/nas-stack:status`** (command): one-screen health view of every stack and the disks they live on.
- **Volume guard** (hook): asks before `docker compose down -v`, `docker volume rm/prune`, `docker system prune --volumes`, deleting an app's config or data directory, or `chown -R` on a whole pool. Requires `python3`.
