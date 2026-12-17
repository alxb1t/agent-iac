## MODIFIED Requirements

### Requirement: box.yaml holds five fields and an optional kb
A `box.yaml` SHALL contain the keys `name`, `target`, `runtime`, `version` and `backup`, each a non-empty string,
and MAY contain `kb`. No other key SHALL be accepted. `name` SHALL match `^[a-z][a-z0-9-]{1,31}$`. `runtime` SHALL
name a manifest shipped by the collection. `backup` SHALL be an R2 bucket of the form `r2:<account-id>/<bucket>` or
`r2:<account-id>.<jurisdiction>/<bucket>`, the account id 32 lowercase hex digits and the jurisdiction `eu`, `us` or
`fedramp`. With a jurisdiction, the bucket SHALL be reached at
`<account-id>.<jurisdiction>.r2.cloudflarestorage.com`. `kb`, when present, SHALL be a GitHub SSH URL of the form
`git@github.com:<owner>/<repo>.git`.

#### Scenario: A valid box.yaml is accepted
- **WHEN** `apply` reads a `box.yaml` with the five keys and valid values, with or without `kb`
- **THEN** it proceeds, and the values are available to every task

#### Scenario: A missing or extra key is refused
- **WHEN** `apply` reads a `box.yaml` lacking `backup`, or carrying an extra key such as `allowed_users`
- **THEN** it stops before touching the host, naming every offending key in one message

#### Scenario: An unknown runtime is refused
- **WHEN** `runtime` names a manifest the collection does not ship
- **THEN** `apply` stops before touching the host, naming the runtime and the manifests it knows

#### Scenario: A kb that is not a GitHub SSH URL is refused
- **WHEN** `kb` is `https://github.com/example/example-kb.git`
- **THEN** `apply` stops before touching the host, naming `kb`

#### Scenario: A restic URL is refused
- **WHEN** `backup` is `sftp:backup@example-nas:/srv/restic/example`
- **THEN** `apply` stops before touching the host, naming `backup`

#### Scenario: A bucket with a jurisdiction is accepted
- **WHEN** `backup` is `r2:<account-id>.eu/<bucket>`
- **THEN** `apply` proceeds, and the box's remote is `<account-id>.eu.r2.cloudflarestorage.com`

#### Scenario: An unknown jurisdiction is refused
- **WHEN** `backup` is `r2:<account-id>.de/<bucket>`
- **THEN** `apply` stops before touching the host, naming `backup`
