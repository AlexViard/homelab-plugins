#!/usr/bin/env python3
"""PreToolUse hook: ask before commands that erase disks, RAID arrays or backup repositories.

Prints a PreToolUse "ask" decision when the Bash command matches a risky pattern,
otherwise prints nothing so the normal permission flow runs. Never denies outright.
"""

import json
import re
import sys

DEVICE = r"/dev/(sd[a-z]+|nvme\d+n\d+|md\d+|mapper/\S+|vd[a-z]+|hd[a-z]+|mmcblk\d+)"

RISKY_COMMANDS = [
    (r"\bmkfs(\.\w+)?\b", "formats a device"),
    (r"\bwipefs\b", "erases filesystem signatures"),
    (rf"\bdd\b.*\bof={DEVICE}", "writes raw data over a disk"),
    (rf"\b(shred|blkdiscard)\b.*{DEVICE}", "erases a disk"),
    (r"\bmdadm\b.*--zero-superblock\b", "erases RAID metadata"),
    (r"\bmdadm\b.*(--create|-C)\b", "creates a RAID array over existing disks"),
    (r"\bmdadm\b.*(--remove|--fail|-r\s|-f\s)", "removes or fails a disk in a RAID array"),
    (r"\b(sgdisk\b.*(--zap-all|-Z)\b|parted\b.*\b(rm|mklabel)\b|sfdisk\b.*--delete\b)", "deletes partitions or the partition table"),
    (r"\bzpool\s+(destroy|labelclear)\b", "destroys a ZFS pool"),
    (r"\bzfs\s+destroy\b", "destroys a ZFS dataset or snapshot"),
    (r"\bbtrfs\s+(subvolume|subvol)\s+delete\b", "deletes btrfs subvolumes or snapshots"),
    (r"\brestic\b.*\b(forget|prune)\b", "deletes snapshots from a restic repository"),
    (r"\bborg\b.*\b(delete|prune)\b", "deletes archives from a Borg repository"),
    (r"\brclone\s+(sync|purge|delete|deletefile)\b", "can delete files at the destination"),
]

SAFE_PROCEDURE = (
    "Check the target by serial number (`lsblk -o NAME,SERIAL,MODEL,SIZE`), make sure a recent "
    "backup exists, and for forget/prune run it with --dry-run first."
)


def check(payload: dict) -> str | None:
    if payload.get("tool_name") != "Bash":
        return None
    command = (payload.get("tool_input") or {}).get("command", "")
    # A dry run of a backup tool changes nothing. Only exempt these tools: for others,
    # -n can mean something else entirely.
    if re.search(r"\b(restic|borg|rclone)\b", command) and re.search(r"(--dry-run|\s-n)(\s|$)", command):
        return None
    for pattern, reason in RISKY_COMMANDS:
        if re.search(pattern, command):
            return f"This command {reason}."
    return None


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        return 0

    reason = check(payload)
    if reason:
        json.dump(
            {
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": "ask",
                    "permissionDecisionReason": f"[backup-guard disk guard] {reason} {SAFE_PROCEDURE}",
                }
            },
            sys.stdout,
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
