# sys_disk_discover

Works out which data disk of a host goes to which mount point. You describe the mount points as slots (take the smallest disk, the largest, or all that are left) and the role assigns the disks it finds. It changes nothing on the host: the result is the fact `sys_disk_discover_drives`, which `mindrunner.solana.sys_disk_init` takes as its drive list.

The pool is every physical disk except the root disk and the members of RAID arrays. The drive entries name the disks by their `/dev/disk/by-id` path. A disk that is already mounted at a path of the layout keeps that slot, so a second run gives the same assignment.

If `sys_disk_init_drives` is set in your inventory, the role does nothing. An explicit drive list wins.

## Requirements

Runs on Ubuntu 24.04 and 26.04 and on Debian 13. Needs `lsblk` and `findmnt` from util-linux on the host.

## Variables

- `sys_disk_discover_layout`: the slots, in the order in which they claim disks. Each one has a `name`, a `mount_path` and a `select` strategy. With an empty list the role does nothing.
- `sys_disk_discover_defaults`: file system, owner and group for slots that set none.

A slot with `optional: true` is skipped when no disk matches. The role prints a warning then, because nothing gets mounted at that path.

The size filters `min_size_gb` and `max_size_gb` count in decimal gigabytes.

`ansible-doc -t role mindrunner.solana.sys_disk_discover` lists the variables.

## Example

```yaml
- name: Set up the data disks
  hosts: all
  become: true
  roles:
    - role: mindrunner.solana.sys_disk_discover
      vars:
        sys_disk_discover_layout:
          - name: ledger
            mount_path: /mnt/ledger
            select: largest
          - name: accounts
            mount_path: /mnt/accounts
            select: remaining
            indexed: true
    - role: mindrunner.solana.sys_disk_init
```
