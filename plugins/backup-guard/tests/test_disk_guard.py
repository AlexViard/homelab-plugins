"""Unit tests for the backup-guard disk guard hook."""

import json
import subprocess
import sys
import unittest
from pathlib import Path

HOOK = Path(__file__).resolve().parent.parent / "hooks" / "disk_guard.py"


def run_hook(payload) -> dict | None:
    raw = payload if isinstance(payload, str) else json.dumps(payload)
    result = subprocess.run([sys.executable, str(HOOK)], input=raw, capture_output=True, text=True, timeout=10)
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout) if result.stdout.strip() else None


def bash(command: str) -> dict:
    return {"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": command}}


class RiskyCommandsAsk(unittest.TestCase):
    RISKY = [
        "sudo mkfs.ext4 /dev/sdb1",
        "sudo mkfs -t btrfs /dev/sdc",
        "sudo mkfs.ext4 -n /dev/sdb1",
        "sudo wipefs -a /dev/sdb",
        "sudo dd if=/dev/zero of=/dev/sdb bs=1M",
        "sudo dd if=debian.iso of=/dev/nvme1n1 status=progress",
        "sudo shred -v /dev/sdd",
        "sudo blkdiscard /dev/nvme0n1",
        "sudo mdadm --zero-superblock /dev/sdb1",
        "sudo mdadm --create /dev/md0 --level=1 --raid-devices=2 /dev/sdb /dev/sdc",
        "sudo mdadm /dev/md0 --fail /dev/sdb1",
        "sudo mdadm /dev/md0 --remove /dev/sdb1",
        "sudo sgdisk --zap-all /dev/sdb",
        "sudo parted /dev/sdb mklabel gpt",
        "sudo zpool destroy tank",
        "sudo zfs destroy -r tank/photos",
        "sudo btrfs subvolume delete /volume1/@snapshots/2026-01-01",
        "restic forget --keep-daily 7 --prune",
        "restic -r b2:bucket:nas prune",
        "borg prune --keep-daily 7 /mnt/backup/repo",
        "borg delete /mnt/backup/repo::archive-2026",
        "rclone sync /volume1/photos b2:photos",
        "rclone purge b2:old-bucket",
    ]

    def test_risky_commands_ask(self):
        for command in self.RISKY:
            with self.subTest(command=command):
                out = run_hook(bash(command))
                self.assertIsNotNone(out, f"expected a decision for: {command}")
                decision = out["hookSpecificOutput"]
                self.assertEqual(decision["permissionDecision"], "ask")
                self.assertIn("disk guard", decision["permissionDecisionReason"])


class SafeCommandsPass(unittest.TestCase):
    SAFE = [
        "lsblk -o NAME,SIZE,MODEL,SERIAL",
        "sudo smartctl -a /dev/sda",
        "cat /proc/mdstat",
        "sudo mdadm --detail /dev/md0",
        "sudo mdadm /dev/md0 --add /dev/sdb1",
        "zpool status -x",
        "sudo btrfs scrub start /volume1",
        "sudo btrfs subvolume list /volume1",
        "dd if=/dev/sda of=/tmp/mbr.bin bs=512 count=1",
        "restic snapshots --latest 3",
        "restic backup /volume1/photos",
        "restic forget --keep-daily 7 --prune --dry-run",
        "restic forget -n --keep-daily 7",
        "borg prune --dry-run --list --keep-daily 7 /mnt/backup/repo",
        "rclone sync --dry-run /volume1/photos b2:photos",
        "rclone copy /volume1/photos b2:photos",
    ]

    def test_safe_commands_pass(self):
        for command in self.SAFE:
            with self.subTest(command=command):
                self.assertIsNone(run_hook(bash(command)), f"unexpected decision for: {command}")


class Robustness(unittest.TestCase):
    def test_malformed_payload_does_not_block(self):
        self.assertIsNone(run_hook(""))

    def test_other_tools_ignored(self):
        self.assertIsNone(run_hook({"tool_name": "Read", "tool_input": {"file_path": "/dev/sda"}}))


if __name__ == "__main__":
    unittest.main()
