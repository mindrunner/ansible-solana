# sys_kernel

Installs custom kernels built by the `ops_kernel_build` role and picks the kernel GRUB boots. A release that is not running yet gets a one-time trial boot, so a kernel that hangs falls back to the old one on the next power cycle. The role never reboots and never removes the distribution kernel, which stays as the fallback.

## Requirements

Runs on x86_64 hosts with Ubuntu 24.04 or 26.04 or Debian 13 that boot with GRUB and have Secure Boot off. The custom kernels are not signed for shim. The role checks this before it changes anything.

The kernels come from an HTTP artifact store as `linux-<release>-amd64.tar`, the archive `ops_kernel_build` publishes.

## Variables

- `sys_kernel_default`: the release to boot, such as `6.18.65-custom1`, or `distro` to go back to the newest distribution kernel.
- `sys_kernel_releases`: more releases to keep installed, so a switch needs no download.
- `sys_kernel_download_url`, `sys_kernel_download_user`, `sys_kernel_download_password`: the artifact store.
- `sys_kernel_source_name`: has to match `ops_kernel_build_source_name` of the build.

`ansible-doc -t role mindrunner.solana.sys_kernel` lists all variables.

A new release takes two runs. The first run installs it and arms the trial boot. After you reboot into it, the second run makes it the saved default. If the host came back on the old kernel, the trial failed and the saved default is unchanged.

The helper `/usr/local/sbin/sys-kernel --source-name <name> state` prints the running kernel, the GRUB entries and the saved and pending boot entries as JSON.

## Example

```yaml
- name: Boot a custom kernel
  hosts: all
  become: true
  roles:
    - role: mindrunner.solana.sys_kernel
      vars:
        sys_kernel_default: 6.18.65-custom1
        sys_kernel_download_url: https://artifacts.example.com/kernel
```
