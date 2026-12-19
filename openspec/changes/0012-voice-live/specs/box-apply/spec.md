## MODIFIED Requirements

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
