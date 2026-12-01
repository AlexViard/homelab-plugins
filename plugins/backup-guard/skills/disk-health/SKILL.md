---
name: disk-health
description: Check and interpret the health of disks and RAID arrays on a NAS or Linux server (SMART data, mdadm, btrfs, ZFS). Use when the user asks if their disks are OK, shares smartctl output, sees a degraded RAID or a btrfs/ZFS error, hears a disk clicking, wants to replace a failing disk, or wants disk monitoring and alerts. Not for performance tuning or partitioning a new install.
---

# Disk and RAID health

Read-only by default. Never run commands that write to a disk (mkfs, wipefs, dd, mdadm --zero-superblock, zpool destroy) as part of a health check.

## 1. Collect

| What | Commands |
|---|---|
| Disks | `lsblk -o NAME,SIZE,MODEL,SERIAL,TYPE,FSTYPE,MOUNTPOINT` |
| SMART summary | `sudo smartctl -H /dev/sdX` for each disk (`smartmontools` package) |
| SMART details | `sudo smartctl -A /dev/sdX` (SATA), `sudo smartctl -a /dev/nvme0` (NVMe) |
| mdadm RAID | `cat /proc/mdstat`, `sudo mdadm --detail /dev/mdX` |
| btrfs | `sudo btrfs device stats <mount>`, `sudo btrfs scrub status <mount>` |
| ZFS | `zpool status -x`, `zpool status -v` |
| Kernel errors | `sudo dmesg -T \| grep -iE 'ata[0-9]\|i/o error\|medium error\|reset'` |

## 2. Interpret SMART (SATA)

The overall `PASSED` means little: disks often fail while still "passing". Look at raw values:

| Attribute | Meaning | Action |
|---|---|---|
| 5 Reallocated_Sector_Ct | Sectors already remapped | > 0: watch; growing: plan replacement |
| 197 Current_Pending_Sector | Sectors waiting to be remapped | > 0: run a long test, back up now |
| 198 Offline_Uncorrectable | Unreadable sectors | > 0: replace soon |
| 199 UDMA_CRC_Error_Count | Cable or backplane errors, not the disk | Reseat or change the cable / bay |
| 194 Temperature_Celsius | Temperature | Above 50 °C sustained: improve cooling |

For NVMe: `Percentage Used` (wear), `Media and Data Integrity Errors` (> 0 is bad), `Critical Warning` (must be 0).

Compare against a previous reading when possible; the trend matters more than the number.

## 3. RAID states

- `[UU]` in mdstat / `clean`: fine.
- `[U_]` / `degraded`: one disk missing. Redundancy is gone. **Back up the irreplaceable data first**, then replace the disk.
- `resyncing` / `recovering`: let it finish; avoid heavy load; a second failure during rebuild is the classic way to lose an array.
- btrfs or ZFS checksum errors: run a scrub, then look at which device reports them.

## 4. Replacing a disk

Give the exact procedure for the user's stack (vendor UI, mdadm, btrfs replace or zpool replace), identify the failing disk by **serial number**, never by `/dev/sdX` letter alone, and confirm a fresh backup exists before starting.

## 5. Monitoring

Propose: `smartd` with weekly short and monthly long tests and email/ntfy alerts, a monthly scrub (btrfs/ZFS) or `checkarray` (mdadm), and an alert on degraded arrays (`mdadm --monitor` or the NAS's own notifications).

## Report format

One table per disk (model, serial, power-on hours, key attributes, verdict: OK / watch / replace), then the array status, then actions ordered by urgency.
