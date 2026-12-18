## MODIFIED Requirements

### Requirement: The agent runs rootless as a systemd user service
`apply` SHALL leave one quadlet per box in the box user's systemd configuration, enabled at boot through lingering,
that runs the pinned image as the box user with the state on a named volume, the blueprint copied into the state
before the first start, the secrets passed as environment variables from a file readable only by the box user, and
every variable of the manifest's `environment` set. The service SHALL restart the container when it exits and start
it at boot. Each port in the manifest's `ports` SHALL be published on the host's tailnet IPv4 address only; no other
port SHALL be published. A blueprint file other than `config.yaml` SHALL be compared with the live file. `config.yaml`
SHALL be compared with the copy of the blueprint's file that the last sync wrote, kept in the state as
`.config.yaml.blueprint`, so a setting the agent or its dashboard saves in `config.yaml` stays until the blueprint's
`config.yaml` changes, and that replaces the file whole. A stop SHALL leave the agent time to end an answer in
progress: the grace the manifest's `environment` gives the agent's own shutdown, Podman's stop timeout and systemd's
stop timeout SHALL each be at least 10 seconds longer than the one before, and the drain time the `environment` gives
an answer SHALL be at least 30 seconds shorter than that grace.

#### Scenario: The service starts the gateway
- **WHEN** the service starts
- **THEN** a container named after the box runs `gateway run` from `docker.io/nousresearch/hermes-agent:<version>`,
  owned by the box user, with `/opt/data` on the volume

#### Scenario: A crash restarts the container
- **WHEN** the container's main process exits
- **THEN** systemd starts it again within seconds

#### Scenario: The blueprint lands before first start
- **WHEN** the volume is empty at `apply`
- **THEN** `config.yaml` and `SOUL.md` from the base blueprint, overlaid by the deployment's `blueprint/`, exist in
  the state before the gateway's first start

#### Scenario: A changed blueprint is copied and the service restarted
- **WHEN** a file other than `config.yaml` in the deployment's `blueprint/` differs from the copy in the state
- **THEN** `apply` copies it over and restarts the service, and reports the task as changed

#### Scenario: A rewrite by the agent is no change
- **WHEN** the agent has added keys to `config.yaml` in the state, and `apply` runs with the same blueprint
- **THEN** `config.yaml` in the state is untouched, and the sync task is reported as not changed

#### Scenario: A changed blueprint config replaces the file
- **WHEN** the deployment's `blueprint/config.yaml` differs from the copy the last sync wrote
- **THEN** `apply` replaces `config.yaml` in the state whole, writes the new copy, restarts the service and reports
  the task as changed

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
