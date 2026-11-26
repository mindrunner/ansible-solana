# sys_users

Creates user accounts and sets their SSH keys. On request the role also lets the admin group use sudo without a password, sets the root password and gives every account an htop configuration.

The key handling is exclusive: an account's `authorized_keys` file ends up with the keys from your list and no others. A wrong list locks you out of that account.

## Requirements

Runs on Ubuntu 24.04 and 26.04, on Debian 13 and on Arch Linux. Needs the `ansible.posix` collection. On Arch Linux admin accounts go into `wheel`, and the role writes `/etc/sudoers.d/10-admin-group` so that group can use sudo. The groups you name have to exist.

## Variables

- `sys_users_accounts`: the accounts. Each item has a `username` and can have `groups`, `admin`, `shell` and `ssh_keys`.
- `sys_users_admin_nopasswd_enabled`: set it to `true` to give the admin group passwordless sudo. The default is off, and the role then removes its sudoers file.
- `sys_users_root_password_hash`: a password hash for root. Without it the root password stays as it is.
- `sys_users_htoprc_src`: an htop configuration file on the controller. Accounts that have none get a copy.

An account you take off the list is not removed from the host.

`ansible-doc -t role mindrunner.solana.sys_users` lists the variables.

## Example

```yaml
- name: Create the accounts
  hosts: all
  become: true
  roles:
    - role: mindrunner.solana.sys_users
      vars:
        sys_users_accounts:
          - username: alice
            admin: true
            groups:
              - docker
            ssh_keys:
              - ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIexamplekeyexamplekeyexamplekeyexamplekey00 alice@example.com
        sys_users_admin_nopasswd_enabled: true
```
