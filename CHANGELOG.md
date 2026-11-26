# Changelog

## Unreleased

- Collection skeleton, role standard and CI.
- `sys_tailscale`: a setting built from an inventory variable with the wrapped role's name, such as `sys_tailscale_authkey: "{{ tailscale_authkey }}"`, no longer ends in "Recursive loop detected in template".
