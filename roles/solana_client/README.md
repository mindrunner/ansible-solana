# solana_client

Checks the shared variable `solana_client`, which says whether a host runs Agave or Firedancer. The client roles `agave_dist` and `firedancer_dist`, `app_validator_ha` and the other roles that need to know the client read it. The role fails the play when the value is neither `agave` nor `firedancer`, so a typo stops the run before a role installs or removes a client.

Run it first, before any role that reads `solana_client`. It changes nothing on the host.

## Requirements

None. The role runs without facts and does not connect to the host for anything but the play.

## Variables

- `solana_client`: `agave` or `firedancer`, a shared variable of this collection. A host that does not set it runs Agave.

## Example

```yaml
- name: Check the client selection
  hosts: all
  gather_facts: false
  roles:
    - role: mindrunner.solana.solana_client
      vars:
        solana_client: firedancer
```
