---
description: Quick health check of disks, RAID arrays and filesystems on this host, with a verdict per disk
allowed-tools: Bash(lsblk:*), Bash(sudo smartctl:*), Bash(smartctl:*), Bash(cat /proc/mdstat), Bash(sudo mdadm --detail:*), Bash(df:*), Bash(zpool status:*), Bash(sudo btrfs device stats:*)
---

Run a quick, read-only health check of the storage on this machine.

1. `lsblk -o NAME,SIZE,MODEL,SERIAL,TYPE,MOUNTPOINT` to list disks.
2. For each physical disk: `sudo smartctl -H -A <dev>` (use `-a` for NVMe). If smartctl is missing, say so and give the install command.
3. RAID and filesystems: `cat /proc/mdstat` and `sudo mdadm --detail` for each array, `zpool status -x` if ZFS exists, `sudo btrfs device stats` for btrfs mounts, `df -h` for usage.
4. Output one table per disk (model, serial, power-on hours, reallocated, pending, uncorrectable, CRC errors, temperature, verdict OK / watch / replace), then array state, then filesystems above 85%.
5. End with actions ordered by urgency. For interpretation details or a replacement procedure, use the `disk-health` skill.

$ARGUMENTS
