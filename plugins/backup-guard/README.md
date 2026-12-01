# backup-guard

Backups and disk health for a homelab or NAS. RAID is not a backup, and a backup you never restored is a hope.

```
/plugin install backup-guard@homelab-plugins
```

- **`backup-strategy`** (skill): "how do I back up my NAS?", "restic to B2", "back up my Immich database". Inventory by value, 3-2-1, restic/Borg/rclone, database dumps, retention, restore test and staleness alerts.
- **`disk-health`** (skill): "is my disk dying?", "RAID degraded". Reads SMART raw values that matter, mdadm/btrfs/ZFS states, disk replacement by serial number, smartd and scrub monitoring.
- **`restore-tester`** (agent): finds your backup jobs, checks the latest snapshot age and repository integrity, restores a sample into a temp directory and verifies it. Never writes over live data.
- **`/backup-guard:check`** (command): read-only table of every disk (SMART verdict), array state and full filesystems.
- **Disk guard** (hook): asks before `mkfs`, `wipefs`, `dd of=/dev/...`, `mdadm --zero-superblock/--create/--fail`, wiping partition tables, `zpool/zfs destroy`, `restic forget/prune`, `borg prune/delete`, `rclone sync/purge`. Dry runs pass through. Requires `python3`.
