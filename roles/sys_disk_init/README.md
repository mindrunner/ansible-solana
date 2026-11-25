# sys_disk_init

Partitions, formats and mounts data drives, and mounts tmpfs ramdisks. An empty disk gets a GPT partition table with one partition over the whole disk, a file system and a mount by UUID in `/etc/fstab`. A RAID array is formatted as a whole.

The role formats empty disks only. A disk with a partition or a signature is not partitioned, and a partition with a file system is not formatted. If another device is mounted at a mount point, the role fails instead of mounting over it.

## Requirements

Runs on Ubuntu 24.04 and 26.04 and on Debian 13. Needs the `community.general` and `ansible.posix` collections.

The drive list comes from you or from `mindrunner.solana.sys_disk_discover`, which has to run before this role in the same play.

## Variables

- `sys_disk_init_drives`: the drives, each with a `device` and a `mount_path`. If you leave it out, the role takes the result of `sys_disk_discover`.
- `sys_disk_init_ramdisks`: the ramdisks, each with a `mount_path` and a `size`.
- `sys_disk_init_owner_users`: accounts that own mount points and that another role creates later. This role creates them first, so the data disk is mounted before the application writes to its path.

`ansible-doc -t role mindrunner.solana.sys_disk_init` lists the variables.

## Example

```yaml
- name: Set up the data disks
  hosts: all
  become: true
  roles:
    - role: mindrunner.solana.sys_disk_init
      vars:
        sys_disk_init_drives:
          - device: /dev/disk/by-id/nvme-example-serial
            mount_path: /mnt/data
            owner: app
            group: app
        sys_disk_init_ramdisks:
          - mount_path: /mnt/ramdisk
            size: 16G
        sys_disk_init_owner_users:
          - name: app
            system: true
```
