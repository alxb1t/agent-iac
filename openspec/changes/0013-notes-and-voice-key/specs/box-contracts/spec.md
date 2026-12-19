## ADDED Requirements

### Requirement: A runtime manifest holds nine fields
A runtime manifest SHALL contain exactly `image`, `state`, `env`, `optional_env`, `blueprint_mount`, `environment`,
`ports`, `backup` and `restore`. `image` SHALL be an image reference without a tag; the tag SHALL come from
`box.yaml`'s `version`. `state` SHALL be a non-empty list of absolute container paths. `env` and `optional_env` SHALL
each be a list of environment variable names, and no name SHALL be in both. `blueprint_mount` SHALL be an absolute
container path. `environment` SHALL map environment variable names to string values that are not secret. `ports` SHALL
be a list of TCP port numbers from 1 to 65535. `backup` and `restore` SHALL each be a non-empty list of strings, a
command line run in the runtime's image, holding the placeholder `{archive}` exactly once.

#### Scenario: The Hermes manifest resolves
- **WHEN** `box.yaml` says `runtime: hermes` and `version: v2026.9.24`
- **THEN** the image to run is `docker.io/nousresearch/hermes-agent:v2026.9.24`, the state path is `/opt/data`, the
  ports are `9119`, the backup command is `hermes backup -o {archive}` and the restore command is
  `hermes import --force {archive}`
- **AND** its `optional_env` is `VOICE_TOOLS_OPENAI_KEY` alone

#### Scenario: A manifest with a tagged image is refused
- **WHEN** a manifest's `image` carries a tag or digest
- **THEN** validation fails, naming the field

#### Scenario: A manifest with a bad port is refused
- **WHEN** a manifest's `ports` holds `0` or `"9119"`
- **THEN** validation fails, naming `ports`

#### Scenario: A backup command without its archive is refused
- **WHEN** a manifest's `backup` is `[hermes, backup]`
- **THEN** validation fails, naming `backup`

#### Scenario: A manifest without optional_env is refused
- **WHEN** a manifest lacks `optional_env`
- **THEN** validation fails, naming `optional_env`

#### Scenario: A name in both lists is refused
- **WHEN** a manifest's `optional_env` holds a name its `env` holds
- **THEN** validation fails, naming `optional_env` and the name

## MODIFIED Requirements

### Requirement: Secrets are read only from the encrypted file
`apply` SHALL read secrets only from `secrets.sops.yaml` in the deployment repo, decrypted on the operator's machine.
Every name the manifest's `env` lists SHALL be present in the decrypted file, plus `TAILSCALE_AUTH_KEY`,
`R2_ACCESS_KEY_ID` and `R2_SECRET_ACCESS_KEY`, plus `KB_DEPLOY_KEY` when `box.yaml` sets `kb`. A name the manifest's
`optional_env` lists SHALL NOT be required. The agent's env file SHALL hold each `env` name, then each `optional_env`
name the decrypted file holds, in the manifest's order, and no other secret.

#### Scenario: A missing secret stops apply
- **WHEN** the decrypted file lacks a name the manifest's `env` lists
- **THEN** `apply` stops before touching the host, naming the missing name and never printing a value

#### Scenario: A kb without its deploy key stops apply
- **WHEN** `box.yaml` sets `kb` and the decrypted file lacks `KB_DEPLOY_KEY`
- **THEN** `apply` stops before touching the host, naming `KB_DEPLOY_KEY`

#### Scenario: No secret is written to the volume
- **WHEN** `apply` has completed
- **THEN** no file under the agent's state volume contains a value from `secrets.sops.yaml`

#### Scenario: An optional secret reaches the agent
- **WHEN** the decrypted file holds `VOICE_TOOLS_OPENAI_KEY`
- **THEN** the agent's env file holds it after the `env` names

#### Scenario: An optional secret is absent
- **WHEN** the decrypted file lacks `VOICE_TOOLS_OPENAI_KEY`
- **THEN** `apply` proceeds, and the agent's env file holds the `env` names alone

## REMOVED Requirements

### Requirement: A runtime manifest holds eight fields

**Reason:** the manifest gains `optional_env`; replaced by *A runtime manifest holds nine fields*.
**Migration:** a manifest adds `optional_env`, an empty list when it takes no optional secret.
