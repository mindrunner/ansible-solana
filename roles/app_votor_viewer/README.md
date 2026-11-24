# app_votor_viewer

Serves a static web page that shows the vote history of an Alpenglow validator. You drop a `vote_history-<pubkey>.bin` file on the page, and it shows the root slot, the votes per slot and the notarized blocks. The file is parsed in the browser and not uploaded.

The page reads the format of `SavedVoteHistoryVersions::Current` as the Alpenglow fork writes it at its tag `ag-v0.4.4`. A file from another version may not parse.

An nginx container serves the page on 127.0.0.1. Put a reverse proxy in front of it if you want to reach it from another machine.

## Requirements

Runs on Ubuntu 24.04 and 26.04 and on Debian 13. The host needs Docker with the compose plugin, for example from `mindrunner.solana.sys_docker`. Needs the `community.docker` collection.

## Variables

Nothing has to be set.

- `app_votor_viewer_port`: the port on 127.0.0.1, 8088 by default.
- `app_votor_viewer_dir`: the directory of the Compose project.

`ansible-doc -t role mindrunner.solana.app_votor_viewer` lists the variables.

## Example

```yaml
- name: Serve the vote history viewer
  hosts: all
  become: true
  roles:
    - role: mindrunner.solana.sys_docker
    - role: mindrunner.solana.app_votor_viewer
```
