---
name: backup-strategy
description: Design, set up or review backups for a homelab or NAS (photos, documents, Docker app configs and databases). Use when the user asks how to back up their NAS or server, whether RAID or snapshots are enough, how to set up restic, Borg, rclone or the NAS vendor's backup tool, how to back up Docker volumes or databases, or how to test that a restore works. Not for enterprise backup products or cloud provider snapshots of VMs.
---

# Backups for a homelab

Two things to say early, because people get them wrong:
- **RAID is not a backup.** It survives a dead disk, not a deletion, ransomware, a bad update or a fire.
- **A backup you never restored is a hope, not a backup.**

## 1. Inventory: what is worth saving

Ask or find out, then classify:

| Class | Examples | Target |
|---|---|---|
| Irreplaceable | Photos, personal documents, password vault | 3-2-1, offsite, versioned |
| Painful to rebuild | Docker app configs, databases, compose files, Home Assistant | Versioned, at least one copy off the NAS |
| Replaceable | Movies and series that can be re-ripped or re-downloaded legally | Optional; RAID is often enough |

The size of each class decides the cost. Replaceable media is usually 90% of the volume and needs no offsite copy.

## 2. Target: 3-2-1

3 copies, on 2 different media, 1 offsite. A practical homelab version:
1. The live data on the NAS (with snapshots if the filesystem supports them: btrfs, ZFS).
2. A versioned backup to a USB disk or second machine at home.
3. An encrypted, versioned backup offsite: a cloud bucket (Backblaze B2, Hetzner Storage Box, S3-compatible) or a friend's machine.

Tool choice:
- **restic** (default recommendation): encrypted, deduplicated, many backends, simple CLI, `restic check` for integrity.
- **Borg / borgmatic**: same idea, excellent with an SSH target, borgmatic handles database dumps and retention.
- **rclone**: copying and syncing to cloud storage; pair with restic (restic's rclone backend) rather than plain sync, which propagates deletions.
- **The NAS vendor's tool**: fine for local copies if it does versioning; check that the format can be restored without that vendor's hardware.

## 3. Docker apps and databases

- Never back up a live database's files. Dump first (`pg_dumpall`, `mysqldump`, `sqlite3 .backup`) or stop the container during the backup.
- Back up the stack directory (compose file, `.env`, config) together with the dump so a restore rebuilds the app exactly.

## 4. Retention and schedule

A sensible default: daily backups, keep 7 daily, 4 weekly, 12 monthly (`restic forget --keep-daily 7 --keep-weekly 4 --keep-monthly 12 --prune`). Schedule with a systemd timer or the NAS scheduler, and log to a file you can check.

## 5. Prove it works

Every setup you propose must include:
1. A **restore test** now: restore one folder and one database dump to a temp path and open them.
2. A monthly integrity check (`restic check --read-data-subset=5%`).
3. An alert when the last successful backup is older than 48 h (a healthchecks.io ping, ntfy, or email), because silent failure is how backups die.

Put credentials (repository password, cloud keys) in a file readable only by root, and store a copy of the repository password **outside** the NAS (password manager), or the offsite backup is useless if the NAS dies.
