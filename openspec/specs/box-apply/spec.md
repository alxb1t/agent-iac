# box-apply Specification

## Purpose

What one `apply` guarantees: a Raspberry Pi OS host on the tailnet becomes, and stays, a box running one agent
rootless as a systemd user service, reachable only over the tailnet, and a second apply changes nothing.

## Requirements

### Requirement: Apply converges the host
`apply` SHALL connect to `target` as root over SSH and leave the host with: `podman`, `crun`, `rsync`, `age`,
`rclone`, `nftables`, `unattended-upgrades` and `tailscale` installed; unattended upgrades enabled; the box user with
subuid and subgid ranges and lingering enabled; Tailscale enabled and up; the backup on cron. No restic environment
file SHALL remain in the box user's configuration, nor the SFTP key, its public half, the ssh `config` or the
`known_hosts` that v0.3's backup wrote in the box user's `~/.ssh`.

#### Scenario: A fresh host after bootstrap
- **WHEN** `apply` runs against a host that `bootstrap-pi.sh` left on the tailnet
- **THEN** every item above holds, and `apply` reports each as changed once

#### Scenario: A second apply is a no-op
- **WHEN** `apply` runs again with the same `box.yaml`, blueprint and secrets
- **THEN** it reports zero changed tasks

#### Scenario: A v0.3 box loses its restic password
- **WHEN** `apply` runs on a box that holds `<name>.restic.env` and v0.3's SFTP key
- **THEN** the file and the key are gone afterwards

### Requirement: Inbound traffic reaches the host only over the tailnet
After `apply`, the host SHALL accept inbound connections only on the loopback interface and the Tailscale
interface, plus Tailscale's own UDP port; every other inbound connection SHALL be dropped. Outbound traffic SHALL
be unrestricted.

#### Scenario: SSH from the LAN is dropped
- **WHEN** a connection to port 22 arrives on the LAN interface
- **THEN** it is dropped, while the same connection over the tailnet succeeds

#### Scenario: The ruleset is written only after Tailscale is up
- **WHEN** Tailscale fails to come up during `apply`
- **THEN** the ruleset is not written and `apply` fails, leaving the LAN path open

### Requirement: The agent runs rootless as a systemd user service
`apply` SHALL leave one quadlet per box in the box user's systemd configuration, enabled at boot through lingering,
that runs the pinned image as the box user with the state on a named volume, the blueprint copied into the state
before the first start, the secrets passed as environment variables from a file readable only by the box user, and
every variable of the manifest's `environment` set. The service SHALL restart the container when it exits and start
it at boot. Each port in the manifest's `ports` SHALL be published on the host's tailnet IPv4 address only; no other
port SHALL be published. A blueprint file other than `config.yaml` SHALL be compared with the live file. `config.yaml`
SHALL be compared with the copy of the blueprint's file that the last sync wrote, kept in the state as
`.config.yaml.blueprint`, so a setting the agent or its dashboard saves in `config.yaml` stays until the blueprint's
`config.yaml` changes, and that replaces the file, keeping the saved `model` block as *A saved model block outlives a
blueprint change* says. A stop SHALL leave the agent time to end an answer in progress: the grace the manifest's
`environment` gives the agent's own shutdown, Podman's stop timeout and systemd's stop timeout SHALL each be at least
10 seconds longer than the one before, and the drain time the `environment` gives an answer SHALL be at least 30
seconds shorter than that grace.

#### Scenario: The service starts the gateway
- **WHEN** the service starts
- **THEN** a container named after the box runs `gateway run` from `docker.io/nousresearch/hermes-agent:<version>`,
  owned by the box user, with `/opt/data` on the volume

#### Scenario: A crash restarts the container
- **WHEN** the container's main process exits
- **THEN** systemd starts it again within seconds

#### Scenario: The blueprint lands before first start
- **WHEN** the volume is empty at `apply`
- **THEN** `config.yaml`, the deployment's merged over the base, and `SOUL.md`, the deployment's in place of the
  base's, exist in the state before the gateway's first start

#### Scenario: A changed blueprint is copied and the service restarted
- **WHEN** a file other than `config.yaml` in the deployment's `blueprint/` differs from the copy in the state
- **THEN** `apply` copies it over and restarts the service, and reports the task as changed

#### Scenario: A rewrite by the agent is no change
- **WHEN** the agent has added keys to `config.yaml` in the state, and `apply` runs with the same blueprint
- **THEN** `config.yaml` in the state is untouched, and the sync task is reported as not changed

#### Scenario: A changed blueprint config replaces the file
- **WHEN** the blueprint's staged `config.yaml` differs from the copy the last sync wrote
- **THEN** `apply` replaces `config.yaml` in the state with it, the saved `model` block kept where the block's
  requirement says so, writes the new copy, restarts the service and reports the task as changed

#### Scenario: A link planted by the agent is replaced
- **WHEN** `config.yaml` or `.config.yaml.blueprint` in the state is a symbolic link, and the sync writes it
- **THEN** a regular file takes the name, and what the link pointed at is unchanged

#### Scenario: An interrupted sync is repeated
- **WHEN** a sync ended after writing `config.yaml` and before writing the copy
- **THEN** the next `apply` writes both again

#### Scenario: The manifest's environment reaches the agent
- **WHEN** the service starts a box whose runtime is `hermes`
- **THEN** the container's environment holds `HERMES_DASHBOARD=1`, `WIKI_PATH=/opt/data/kb`,
  `S6_SERVICES_GRACETIME=60000` and `HERMES_RESTART_DRAIN_TIMEOUT=30`

#### Scenario: The stop times are ordered
- **WHEN** the quadlet of a box whose runtime is `hermes` is written
- **THEN** it holds `StopTimeout=75` and, under `[Service]`, `TimeoutStopSec=100`, above the 60 s grace

#### Scenario: A stop during an answer ends by itself
- **WHEN** the service is stopped or restarted while the agent is answering
- **THEN** an answer that ends within 30 seconds is sent whole, a longer one is cut, the shutdown ends within the grace
  and not by a kill, and the chat goes on at the next message

#### Scenario: The dashboard port listens on the tailnet address only
- **WHEN** the service runs on a host whose tailnet IPv4 address is `100.64.0.1`
- **THEN** port 9119 is published on `100.64.0.1` and on no other host address

### Requirement: The agent holds no host privilege
The box user SHALL have no password, no `sudo` rule and no membership in `sudo`. The container SHALL run in the box
user's user namespace, so that root inside the container maps to the box user on the host.

#### Scenario: Root in the container is unprivileged on the host
- **WHEN** a process inside the container runs as root
- **THEN** on the host it runs as the box user's mapped subuid and cannot read `/etc/shadow`

### Requirement: A deployment's config.yaml is merged over the base
`apply` SHALL stage as the blueprint's `config.yaml` the deployment's `blueprint/config.yaml` merged over the base
blueprint's: a mapping is merged key by key with the deployment's value winning, and a list or a plain value replaces
the base's whole, save that a key left with no value SHALL keep the base's mapping under it. A key of the base SHALL NOT
be removable, only given another value. Every other file of the deployment's `blueprint/` SHALL replace the base's whole.

A deployment with no `config.yaml` SHALL get the base file byte for byte. A deployment's `config.yaml` that does not
parse or is no mapping SHALL fail `apply`, naming the file, before anything of the blueprint is staged.

#### Scenario: A deployment names only its model
- **WHEN** the deployment's `config.yaml` holds only `model.default`, and `apply` runs
- **THEN** the staged `config.yaml` holds the base's `model.provider`, `plugins` and `skills`, and that `model.default`

#### Scenario: A list replaces the base's
- **WHEN** the deployment's `config.yaml` sets `plugins.enabled`
- **THEN** the staged list is the deployment's alone

#### Scenario: A key with no value
- **WHEN** the deployment's `config.yaml` holds a key with no value, over a mapping of the base's
- **THEN** the staged `config.yaml` holds the base's mapping under that key

#### Scenario: A deployment with no config of its own
- **WHEN** `apply` runs for a deployment whose `blueprint/` holds no `config.yaml`
- **THEN** the staged `config.yaml` is the base file byte for byte

#### Scenario: A file that is no mapping
- **WHEN** the deployment's `config.yaml` holds a list
- **THEN** `apply` fails naming that file, and no file of the blueprint is staged

### Requirement: A saved model block outlives a blueprint change
When the blueprint sync replaces `config.yaml`, in `apply` or in `restore`, the file it writes SHALL keep the `model`
block of the live file, unless the `model` block of the blueprint's file differs from the one of
`.config.yaml.blueprint`; every other key SHALL be the blueprint's. With no such copy, the blueprint's block wins. The
copy SHALL stay the blueprint's own file.

The choice SHALL be made on the machine running `make`. It SHALL read the live file and the copy from the volume as
the box user: a regular file only, never through a link, at most 1 MiB, logging no content.

A file that does not parse, or a saved `model` block that is not a mapping of at most 16 plain values under plain keys,
SHALL count as no saved block. The file staged for the sync SHALL lie outside the staged blueprint folder, readable by
the box user alone, and staging it SHALL NOT report a change. The sync SHALL remove it, whether or not it replaced
`config.yaml`, so a later sync that no choice preceded takes none.

#### Scenario: A login stays through a blueprint change
- **WHEN** the live `model` block holds a login's provider and model, and `apply` runs with a blueprint that changed
  another key only
- **THEN** `config.yaml` holds the blueprint's other keys and the live `model` block, and the box restarts
- **AND** `.config.yaml.blueprint` is the blueprint's file

#### Scenario: The blueprint's model changed
- **WHEN** the blueprint's `model` block differs from the copy's
- **THEN** `config.yaml` holds the blueprint's `model` block

#### Scenario: No last-synced copy
- **WHEN** the volume holds a `config.yaml` and no `.config.yaml.blueprint`
- **THEN** the sync writes the blueprint's `config.yaml`

#### Scenario: A live file that cannot be taken
- **WHEN** the live `config.yaml` is a link, is over 1 MiB or does not parse, and the sync replaces it
- **THEN** the written file is the blueprint's

#### Scenario: A second apply with a saved model
- **WHEN** `apply` runs again with the same blueprint on a box whose live `model` block differs from it
- **THEN** `config.yaml` is untouched and `apply` reports zero changed tasks
