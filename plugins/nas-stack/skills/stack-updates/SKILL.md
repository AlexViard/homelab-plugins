---
name: stack-updates
description: Update self-hosted Docker Compose stacks safely, and roll back when an update breaks something. Use when the user wants to update their containers, asks whether to use Watchtower or auto-updates, has an app broken after "docker compose pull", wants to know which images are outdated, or needs to roll back an image version. Not for OS package updates or the NAS firmware itself.
---

# Safe updates for compose stacks

Principle: **an update is a change you can undo.** That needs a pinned tag before, a backup of the config, and a record of what changed.

## Before updating a stack

1. Read the release notes between the current and target version (GitHub releases of the image's project). Look for "breaking", "migration", "database", "deprecated". Database-backed apps (Immich, Nextcloud, Paperless, anything with Postgres) are the ones that bite.
2. Record the current state:
   ```bash
   docker compose images            # current tags and image IDs
   docker compose config > /tmp/<stack>-before.yaml
   ```
3. Back up the config directory and, for apps with a database, dump it (`docker compose exec db pg_dumpall -U <user> > backup.sql`). Stopping the stack and copying the directory also works for small apps.

## Updating

1. Change the tag in `compose.yaml` (or `.env`) to the target version. Bump one major version at a time when the project requires sequential migrations.
2. `docker compose pull && docker compose up -d`
3. Watch it come up: `docker compose ps` (healthy?), `docker compose logs -f --since 5m`.
4. Test the thing you actually use (play a video, log in, upload a photo).
5. Commit the compose change with the version in the message.

## Rolling back

- No schema migration happened: put the old tag back, `docker compose up -d`.
- A migration ran: the old version usually can't read the new schema. Stop the stack, restore the config/database backup taken before, then start the old tag.
- Never `docker compose down -v` to "start fresh" on a stack with named volumes holding data.

## Auto-updates

Avoid Watchtower-style blind auto-updates on anything with a database or that you rely on daily. Reasonable middle ground:
- Use a tool that only **notifies** (Diun, or Watchtower in monitor-only mode) and update by hand.
- Auto-update only stateless, low-stakes containers, and pin minor versions (`:1.4`) rather than `latest`.

## Finding outdated images

`docker compose images` gives current tags; compare with the project's latest release. When asked to check many stacks, produce one table: stack, service, current tag, latest release, breaking changes yes/no.
