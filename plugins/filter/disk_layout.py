"""Ansible filter plugin for declarative disk layout assignment."""


class FilterModule:
    def filters(self):
        return {
            "build_disk_pool": build_disk_pool,
            "discover_disk_layout": discover_disk_layout,
            "enrich_disk_drives": enrich_disk_drives,
            "layout_probe_paths": layout_probe_paths,
        }


def _size_bytes_to_human(size_bytes):
    """Convert bytes to human-readable string."""
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if abs(size_bytes) < 1024:
            return f"{size_bytes:.1f}{unit}"
        size_bytes /= 1024
    return f"{size_bytes:.1f}PB"


def _by_id_lookup(ansible_devices):
    """Build reverse mapping: /dev/disk/by-id/<id> -> (dev_name, dev_info)."""
    mapping = {}
    for dev_name, dev_info in ansible_devices.items():
        for link_id in dev_info.get("links", {}).get("ids", []):
            mapping[f"/dev/disk/by-id/{link_id}"] = (dev_name, dev_info)
    return mapping


def _pool_sort_key(disk):
    return (disk["size_bytes"], disk["by_id"])


def _take_disk_from_pool(pool, mount_ref):
    """Remove and return a pool disk matched by kernel name or by-id alias."""
    for disk in list(pool):
        if mount_ref == disk["name"]:
            pool.remove(disk)
            return disk
        if mount_ref == disk["by_id"]:
            pool.remove(disk)
            return disk
        aliases = disk.get("by_ids")
        if aliases and mount_ref in aliases:
            pool.remove(disk)
            return disk
    return None


_VIRTUAL_DEVICE_PREFIXES = ("dm-", "loop", "md", "ram", "zram")


def build_disk_pool(ansible_devices, root_disk, exclude_disks=None):
    """Build list of data disks from ansible_devices, excluding root and virtual devices.

    Args:
        ansible_devices: dict from ansible gather_facts (ansible_devices)
        root_disk: device name of the root disk to exclude (e.g. 'nvme2n1')
        exclude_disks: list of device names to exclude (e.g. RAID member disks)

    Returns:
        list of dicts with keys: name, size_bytes, by_id, model
    """
    exclude = set(exclude_disks or [])
    pool = []
    for dev_name, dev_info in ansible_devices.items():
        if dev_name.startswith(_VIRTUAL_DEVICE_PREFIXES):
            continue
        if dev_info.get("removable") != "0":
            continue
        if dev_name == root_disk or dev_name in exclude:
            continue
        ids = dev_info.get("links", {}).get("ids", [])
        if not ids:
            continue
        if dev_info.get("holders", []):
            continue

        sectors = int(dev_info.get("sectors", 0))
        sector_size = int(dev_info.get("sectorsize", 512))

        pool.append({
            "name": dev_name,
            "size_bytes": sectors * sector_size,
            "by_id": f"/dev/disk/by-id/{sorted(ids)[0]}",
            "by_ids": {f"/dev/disk/by-id/{link_id}" for link_id in ids},
            "model": dev_info.get("model", "unknown"),
        })
    return pool


def layout_probe_paths(layout):
    """Return mount paths for non-indexed layout slots (for live mount probing)."""
    return [
        slot["mount_path"]
        for slot in layout
        if not slot.get("indexed")
    ]


def enrich_disk_drives(drives, ansible_devices):
    """Add size/model to drives by looking up their device in ansible_devices.

    Works for both auto-discovered drives (already have size/model) and
    explicit host_vars drives (missing size/model). Resolves /dev/disk/by-id/
    paths back to device names via ansible_devices[].links.ids.
    """
    lookup = _by_id_lookup(ansible_devices)
    result = []
    for drive in drives:
        drive = dict(drive)
        if "size" not in drive:
            match = lookup.get(drive.get("device", ""))
            if match:
                _, dev_info = match
                sectors = int(dev_info.get("sectors", 0))
                sector_size = int(dev_info.get("sectorsize", 512))
                drive["size"] = _size_bytes_to_human(sectors * sector_size)
                drive["model"] = dev_info.get("model", "")
        result.append(drive)
    return result


def _filter_by_size(disks, slot):
    """Apply min_size_gb / max_size_gb filters to a disk list."""
    result = list(disks)
    min_bytes = slot.get("min_size_gb", 0) * 1_000_000_000
    max_bytes = slot.get("max_size_gb", 0) * 1_000_000_000

    if min_bytes:
        result = [d for d in result if d["size_bytes"] >= min_bytes]
    if max_bytes:
        result = [d for d in result if d["size_bytes"] < max_bytes]
    return result


def _adopt_mounted_slot(pool, slot, mount_map, defaults, drives):
    """Adopt disks already mounted at layout paths. Returns next index for indexed slots."""
    indexed = slot.get("indexed", False)
    prefix = slot["mount_path"]

    if indexed:
        idx = 0
        while f"{prefix}{idx}" in mount_map:
            mount_path = f"{prefix}{idx}"
            mount_ref = mount_map[mount_path]
            disk = _take_disk_from_pool(pool, mount_ref)
            if disk is None:
                raise ValueError(
                    f"disk_discover: mount {mount_path} uses {mount_ref} "
                    f"which is not in the data disk pool"
                )
            drives.append(
                _make_drive(
                    disk, slot, defaults, index=idx, assigned_by="existing_mount"
                )
            )
            idx += 1
        return idx

    mount_path = prefix
    if mount_path not in mount_map:
        return False

    mount_ref = mount_map[mount_path]
    disk = _take_disk_from_pool(pool, mount_ref)
    if disk is None:
        raise ValueError(
            f"disk_discover: mount {mount_path} uses {mount_ref} "
            f"which is not in the data disk pool"
        )
    drives.append(
        _make_drive(disk, slot, defaults, index=None, assigned_by="existing_mount")
    )
    return True


def _assign_single_slot(pool, slot, defaults, drives, index=None, assigned_by="layout"):
    """Assign one disk from pool using smallest/largest select."""
    select = slot["select"]
    candidates = sorted(_filter_by_size(pool, slot), key=_pool_sort_key)
    min_remaining = slot.get("min_remaining", 0)

    if not candidates or (len(pool) - 1) < min_remaining:
        if slot.get("optional"):
            return
        raise ValueError(
            f"disk_discover: no disk available for slot '{slot['name']}' "
            f"(pool empty or size filters excluded all remaining disks)"
        )

    if select == "smallest":
        chosen = candidates[0]
    elif select == "largest":
        chosen = candidates[-1]
    else:
        raise ValueError(
            f"disk_discover: slot '{slot['name']}' uses select '{select}' "
            f"but expected smallest or largest"
        )

    pool.remove(chosen)
    drives.append(
        _make_drive(
            chosen,
            slot,
            defaults,
            index=index,
            assigned_by=assigned_by,
        )
    )


def _assign_remaining_slot(pool, slot, defaults, drives, start_index=0):
    """Assign all matching pool disks to an indexed or remaining slot."""
    candidates = sorted(_filter_by_size(pool, slot), key=_pool_sort_key)
    if not candidates:
        if slot.get("optional") or start_index > 0:
            return
        raise ValueError(
            f"disk_discover: no disks available for slot '{slot['name']}' "
            f"(pool empty or size filters excluded all remaining disks)"
        )

    indexed = slot.get("indexed", False)
    for i, disk in enumerate(candidates):
        pool.remove(disk)
        index = (start_index + i) if indexed else None
        drives.append(
            _make_drive(disk, slot, defaults, index=index, assigned_by="layout")
        )


def discover_disk_layout(data_disks, layout, defaults=None, mount_map=None):
    """Assign discovered data disks to mount slots based on a declarative layout.

    When mount_map is provided, existing mounts are adopted before layout
    assignment runs on the remaining pool.

    Args:
        data_disks: list of dicts with keys: name, size_bytes, by_id, model
        layout: ordered list of slot definitions (name, mount_path, select, ...)
        defaults: dict with fstype, owner, group fallbacks
        mount_map: optional dict mapping mount_path -> kernel device name
            (e.g. nvme2n1) or /dev/disk/by-id/... alias

    Returns:
        list of sys_disk_init_drives-compatible dicts
    """
    if defaults is None:
        defaults = {}
    mount_map = mount_map or {}

    pool = sorted(data_disks, key=_pool_sort_key)
    drives = []

    for slot in layout:
        select = slot["select"]
        indexed = slot.get("indexed", False)

        if indexed:
            start_index = _adopt_mounted_slot(
                pool, slot, mount_map, defaults, drives
            )
            if select == "remaining":
                _assign_remaining_slot(
                    pool, slot, defaults, drives, start_index=start_index
                )
            elif start_index == 0:
                _assign_single_slot(pool, slot, defaults, drives)
            else:
                raise ValueError(
                    f"disk_discover: indexed slot '{slot['name']}' with existing "
                    f"mounts requires select: remaining (got '{select}')"
                )
            continue

        adopted = _adopt_mounted_slot(pool, slot, mount_map, defaults, drives)
        if adopted:
            continue

        if select == "remaining":
            _assign_remaining_slot(pool, slot, defaults, drives)
        else:
            _assign_single_slot(pool, slot, defaults, drives)

    return drives


def _make_drive(disk, slot, defaults, index=None, assigned_by="layout"):
    """Build a single sys_disk_init_drives entry."""
    name = slot["name"]
    mount_path = slot["mount_path"]

    if index is not None:
        name = f"{name}{index}"
        mount_path = f"{mount_path}{index}"

    drive = {
        "device": disk["by_id"],
        "mount_path": mount_path,
        "fstype": slot.get("fstype", defaults.get("fstype", "xfs")),
        "owner": slot.get("owner", defaults.get("owner", "root")),
        "group": slot.get("group", defaults.get("group", "root")),
        "name": name,
        "size": _size_bytes_to_human(disk["size_bytes"]),
        "model": disk.get("model", ""),
        "assigned_by": assigned_by,
    }
    mode = slot.get("mode", defaults.get("mode"))
    if mode:
        drive["mode"] = mode
    return drive
