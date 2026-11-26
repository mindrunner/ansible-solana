# sys_docker

Installs Docker Engine from the distribution's packages, together with the compose plugin. On Ubuntu the compose plugin comes from Docker's own apt repository, so the role adds that repository and its signing key first. On Debian the distribution's `docker-compose` package provides `docker compose`, and the role adds no repository. On Arch Linux the role installs `docker` and `docker-compose` with pacman and enables `docker.service`, which the Arch package leaves off.

## Requirements

Runs on Ubuntu 24.04 and 26.04, on Debian 13 and on Arch Linux. Your play has to gather facts, because the role reads the distribution, its release and the architecture from them. On Ubuntu the host has to reach `download.docker.com`.

## Variables

Nothing has to be set.

- `sys_docker_packages`: the packages to install, if you want others than the default of your distribution.
- `sys_docker_repo_enabled`: whether Docker's apt repository is added.

`ansible-doc -t role mindrunner.solana.sys_docker` lists the variables.

## Example

```yaml
- name: Install Docker
  hosts: all
  become: true
  roles:
    - role: mindrunner.solana.sys_docker
```
