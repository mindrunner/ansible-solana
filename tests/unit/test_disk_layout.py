"""Unit tests for plugins/filter/disk_layout.py."""

import importlib.util
import unittest
from pathlib import Path


def _load_disk_layout_module():
    module_path = Path(__file__).resolve().parents[2] / "plugins/filter/disk_layout.py"
    spec = importlib.util.spec_from_file_location("disk_layout", module_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _disk(name, size_gb, by_id_suffix):
    return {
        "name": name,
        "size_bytes": size_gb * 1_000_000_000,
        "by_id": f"/dev/disk/by-id/{by_id_suffix}",
        "model": f"model-{name}",
    }


class DiskLayoutTests(unittest.TestCase):
    def setUp(self):
        self.disk_layout = _load_disk_layout_module()

    def test_build_disk_pool_uses_stable_by_id(self):
        devices = {
            "nvme0n1": {
                "removable": "0",
                "sectors": 1000,
                "sectorsize": 512,
                "model": "A",
                "links": {"ids": ["nvme-ZZZ", "nvme-AAA"]},
                "holders": [],
            },
            "nvme1n1": {
                "removable": "0",
                "sectors": 2000,
                "sectorsize": 512,
                "model": "B",
                "links": {"ids": ["nvme-BBB"]},
                "holders": [],
            },
        }

        pool = self.disk_layout.build_disk_pool(devices, root_disk="nvme1n1")
        self.assertEqual(len(pool), 1)
        self.assertEqual(pool[0]["by_id"], "/dev/disk/by-id/nvme-AAA")

    def test_equal_size_disks_use_by_id_tie_breaker(self):
        layout = [
            {
                "name": "ledger",
                "mount_path": "/mnt/ledger",
                "select": "smallest",
            },
            {
                "name": "snapshots",
                "mount_path": "/mnt/snapshots",
                "select": "smallest",
            },
        ]
        pool = [
            _disk("nvme0n1", 1000, "nvme-AAA"),
            _disk("nvme1n1", 1000, "nvme-ZZZ"),
        ]

        drives = self.disk_layout.discover_disk_layout(pool, layout)
        self.assertEqual(drives[0]["device"], "/dev/disk/by-id/nvme-AAA")
        self.assertEqual(drives[1]["device"], "/dev/disk/by-id/nvme-ZZZ")
        self.assertEqual(drives[0]["assigned_by"], "layout")

    def test_ledger_selects_largest(self):
        layout = [
            {
                "name": "ledger",
                "mount_path": "/mnt/ledger",
                "select": "largest",
                "min_size_gb": 800,
            },
            {
                "name": "snapshots",
                "mount_path": "/mnt/snapshots",
                "select": "smallest",
                "optional": True,
                "min_size_gb": 400,
                "min_remaining": 1,
            },
            {
                "name": "accounts",
                "mount_path": "/mnt/accounts",
                "select": "remaining",
                "indexed": True,
                "min_size_gb": 800,
            },
        ]
        pool = [
            _disk("nvme0n1", 894, "nvme-small"),
            _disk("nvme1n1", 3500, "nvme-big-a"),
            _disk("nvme2n1", 3500, "nvme-big-b"),
        ]

        drives = self.disk_layout.discover_disk_layout(pool, layout)
        by_name = {drive["name"]: drive for drive in drives}

        self.assertIn(
            by_name["ledger"]["device"],
            ["/dev/disk/by-id/nvme-big-a", "/dev/disk/by-id/nvme-big-b"],
        )
        self.assertNotEqual(by_name["ledger"]["device"], "/dev/disk/by-id/nvme-small")
        self.assertEqual(by_name["snapshots"]["device"], "/dev/disk/by-id/nvme-small")
        self.assertIn(
            by_name["accounts0"]["device"],
            ["/dev/disk/by-id/nvme-big-a", "/dev/disk/by-id/nvme-big-b"],
        )
        self.assertNotEqual(
            by_name["accounts0"]["device"], by_name["ledger"]["device"]
        )

    def test_adopts_existing_mounts_before_layout(self):
        layout = [
            {
                "name": "ledger",
                "mount_path": "/mnt/ledger",
                "select": "largest",
            },
            {
                "name": "snapshots",
                "mount_path": "/mnt/snapshots",
                "select": "smallest",
            },
        ]
        pool = [
            _disk("nvme0n1", 894, "nvme-small"),
            _disk("nvme1n1", 3500, "nvme-big"),
        ]
        mount_map = {
            "/mnt/ledger": "/dev/disk/by-id/nvme-small",
        }

        drives = self.disk_layout.discover_disk_layout(
            pool, layout, mount_map=mount_map
        )
        by_name = {drive["name"]: drive for drive in drives}

        self.assertEqual(by_name["ledger"]["assigned_by"], "existing_mount")
        self.assertEqual(by_name["ledger"]["device"], "/dev/disk/by-id/nvme-small")
        self.assertEqual(by_name["snapshots"]["assigned_by"], "layout")
        self.assertEqual(by_name["snapshots"]["device"], "/dev/disk/by-id/nvme-big")

    def test_adopts_indexed_mounts_with_remaining_layout(self):
        layout = [
            {
                "name": "accounts",
                "mount_path": "/mnt/accounts",
                "select": "remaining",
                "indexed": True,
            },
        ]
        pool = [
            _disk("nvme0n1", 3500, "nvme-a"),
            _disk("nvme1n1", 3500, "nvme-b"),
        ]
        mount_map = {
            "/mnt/accounts0": "/dev/disk/by-id/nvme-a",
        }

        drives = self.disk_layout.discover_disk_layout(
            pool, layout, mount_map=mount_map
        )
        by_name = {drive["name"]: drive for drive in drives}

        self.assertEqual(by_name["accounts0"]["assigned_by"], "existing_mount")
        self.assertEqual(by_name["accounts1"]["assigned_by"], "layout")
        self.assertEqual(by_name["accounts1"]["device"], "/dev/disk/by-id/nvme-b")

    def test_adopts_mount_with_alternate_by_id_alias(self):
        """Mount resolver may use a different by-id symlink than build_disk_pool."""
        layout = [
            {
                "name": "ledger",
                "mount_path": "/mnt/ledger",
                "select": "largest",
            },
        ]
        disk = _disk("nvme2n1", 894, "nvme-SAMSUNG_MZQL2960HCJR-00A07_S64FNN0X327002")
        disk["by_ids"] = {
            disk["by_id"],
            "/dev/disk/by-id/nvme-eui.36344630583270020025384e00000001",
        }
        mount_map = {
            "/mnt/ledger": "/dev/disk/by-id/nvme-eui.36344630583270020025384e00000001",
        }

        drives = self.disk_layout.discover_disk_layout(
            [disk], layout, mount_map=mount_map
        )

        self.assertEqual(len(drives), 1)
        self.assertEqual(drives[0]["assigned_by"], "existing_mount")
        self.assertEqual(
            drives[0]["device"],
            "/dev/disk/by-id/nvme-SAMSUNG_MZQL2960HCJR-00A07_S64FNN0X327002",
        )

    def test_adopts_mount_by_kernel_device_name(self):
        layout = [
            {
                "name": "ledger",
                "mount_path": "/mnt/ledger",
                "select": "largest",
            },
        ]
        pool = [_disk("nvme2n1", 894, "nvme-SAMSUNG_serial")]
        mount_map = {"/mnt/ledger": "nvme2n1"}

        drives = self.disk_layout.discover_disk_layout(
            pool, layout, mount_map=mount_map
        )

        self.assertEqual(drives[0]["assigned_by"], "existing_mount")
        self.assertEqual(drives[0]["device"], "/dev/disk/by-id/nvme-SAMSUNG_serial")

    def test_adopts_fully_mounted_four_disk_layout(self):
        """Provisioned host: all slots mounted, pool exhausted after adoption."""
        layout = [
            {
                "name": "ledger",
                "mount_path": "/mnt/ledger",
                "select": "largest",
                "min_size_gb": 800,
            },
            {
                "name": "snapshots",
                "mount_path": "/mnt/snapshots",
                "select": "smallest",
                "optional": True,
                "min_size_gb": 400,
                "min_remaining": 1,
            },
            {
                "name": "accounts",
                "mount_path": "/mnt/accounts",
                "select": "remaining",
                "indexed": True,
                "min_size_gb": 800,
            },
        ]
        pool = [
            _disk("nvme0n1", 3500, "nvme-a"),
            _disk("nvme1n1", 3500, "nvme-b"),
            _disk("nvme2n1", 3500, "nvme-c"),
            _disk("nvme3n1", 3500, "nvme-d"),
        ]
        mount_map = {
            "/mnt/ledger": "/dev/disk/by-id/nvme-a",
            "/mnt/snapshots": "/dev/disk/by-id/nvme-b",
            "/mnt/accounts0": "/dev/disk/by-id/nvme-c",
            "/mnt/accounts1": "/dev/disk/by-id/nvme-d",
        }

        drives = self.disk_layout.discover_disk_layout(
            pool, layout, mount_map=mount_map
        )
        by_name = {drive["name"]: drive for drive in drives}

        self.assertEqual(len(drives), 4)
        self.assertEqual(by_name["ledger"]["assigned_by"], "existing_mount")
        self.assertEqual(by_name["snapshots"]["assigned_by"], "existing_mount")
        self.assertEqual(by_name["accounts0"]["assigned_by"], "existing_mount")
        self.assertEqual(by_name["accounts1"]["assigned_by"], "existing_mount")

    def test_layout_probe_paths_skips_indexed_slots(self):
        layout = [
            {"name": "ledger", "mount_path": "/mnt/ledger", "select": "largest"},
            {
                "name": "accounts",
                "mount_path": "/mnt/accounts",
                "select": "remaining",
                "indexed": True,
            },
        ]

        self.assertEqual(
            self.disk_layout.layout_probe_paths(layout),
            ["/mnt/ledger"],
        )


if __name__ == "__main__":
    unittest.main()
