## MODIFIED Requirements

### Requirement: Restore is one step
`restore` SHALL fetch the newest archive (or a named one), decrypt it on the machine running it, stop the service,
remove `.config.yaml.blueprint` from the blueprint mount, import the archive into the state volume with the manifest's
`restore` command, run the box's installed blueprint sync, and start the service. Before that sync it SHALL choose what
the sync writes as `config.yaml` as `apply` does (box-apply, *A saved model block outlives a blueprint change*), from
the imported files and the blueprint the last `apply` staged. When `box.yaml` sets `kb`, it SHALL also remove
`kb.bundle` and `kb.bundle.branch` from the blueprint mount before the import and `kb` after it, and then, with the
service running, make `kb` anew.

No other step SHALL be needed for the agent to resume with its previous state. An archive that holds no
`.config.yaml.blueprint`, a hand-installed Hermes's or a box's own from before this sync existed, gets the blueprint's
`config.yaml` in place of its own.

When `box.yaml` sets `kb`, the import left a `kb.bundle` and the archive is not a plain `.zip`, `restore` SHALL clone that bundle into `kb`, in
the container as the agent's user, on the branch `kb.bundle.branch` names when it names one, set `origin` to the `kb` of
`box.yaml`, fetch `origin` and remove the bundle and `kb.bundle.branch`. A fetch
that fails SHALL be printed as a warning and SHALL NOT fail the restore, and `restore` SHALL push nothing.

With `kb` set and no such bundle, it SHALL clone `kb` from its remote. A file of the KB that was never committed is not
restored.

A restore that fails after that removal removes `.config.yaml.blueprint` again before the service starts, in case the
import wrote the archive's own, so the next `apply` or `restore` writes the blueprint's `config.yaml`; a restore cut off
during the import may keep the archive's copy. The settings saved in the box's own are lost. The decrypted archive SHALL
be removed from both machines at the end, the copy on the box
first among the steps that run after a failure. It
SHALL print the archive's name before the download, and SHALL stop when the newest archive is dated after the time
of the machine running it, unless the archive is named. Given `box_archive_file`, an absolute path on the machine
running it, `restore` SHALL take that file instead of the bucket: a `.zip.age` decrypted, a `.zip` copied as is,
anything else refused; the file itself SHALL NOT be moved or deleted. For a `.zip`, it SHALL remove `.env` from the
blueprint mount after the import, and before the service starts even when the import fails; a `.zip.age`, a box's own
archive, SHALL keep its `.env`.

#### Scenario: A fresh box resumes after restore
- **WHEN** `apply` has run on a fresh host and `restore` is run against the same bucket
- **THEN** the agent starts with the sessions and memories of the archive

#### Scenario: The KB comes back from the archive's history
- **WHEN** `restore` runs on a box with `kb` set, with an archive holding a `kb.bundle` whose checked-out branch has a
  commit never pushed, and the fetch succeeds against a KB repo that has that branch
- **THEN** `/opt/data/kb` is a clone with that commit, `ahead` of `origin`, which is the KB repo
- **AND** `/opt/data/kb.bundle` is gone, and nothing was pushed

#### Scenario: The KB comes back on the box's branch
- **WHEN** `restore` clones from the bundle of a KB that had `main` checked out and another branch on the same commit
- **THEN** `/opt/data/kb` has `main` checked out

#### Scenario: The KB comes back from its remote
- **WHEN** `restore` runs on a box with `kb` set, with an archive holding no `kb.bundle`, while the volume holds one
- **THEN** `/opt/data/kb` is a clone of the KB repo with its history, and the volume's old bundle was not used

#### Scenario: A remote out of reach does not fail the restore
- **WHEN** `restore` clones from the bundle and the fetch of the KB repo fails
- **THEN** the run prints a warning and succeeds, and `/opt/data/kb` holds the bundle's commits

#### Scenario: A plain zip uses no bundle
- **WHEN** `restore` runs with `box_archive_file` naming a `.zip` that holds a `kb.bundle`
- **THEN** `/opt/data/kb` is a clone of the KB repo

#### Scenario: An unreachable box leaves no decrypted copy
- **WHEN** `restore` runs while the box is off the network, or the box drops during the copy of the zip
- **THEN** it fails before decrypting, or removes the decrypted archive from the machine running it

#### Scenario: A planted archive is refused
- **WHEN** a compromised box has uploaded `<name>-99991231T000000Z.zip.age` and `restore` runs without naming one
- **THEN** it stops before the download, naming that archive, and the box is not touched

#### Scenario: The client restores alone
- **WHEN** the client runs `make restore` from their deployment repo with their own age key
- **THEN** the restore completes without the operator's key

#### Scenario: A hand-installed Hermes migrates
- **WHEN** `restore` runs with `box_archive_file` naming a `hermes backup` zip from a hand-installed Hermes
- **THEN** the agent starts with that Hermes's sessions and memories, `/opt/data/.env` holds none of its values, and
  the zip is still where it was

#### Scenario: A migrated box runs on its blueprint at once
- **WHEN** `restore` runs with `box_archive_file` naming a `.zip` from a hand-installed Hermes
- **THEN** `/opt/data/config.yaml` and `/opt/data/SOUL.md` are the blueprint's, with the `git-hook` plugin enabled,
  before the agent starts

#### Scenario: A failed migration does not start on the old secrets
- **WHEN** `restore` runs with `box_archive_file` naming a `.zip` and the import fails after writing `.env`
- **THEN** the run fails, and the agent starts without that `.env`

#### Scenario: A failed import falls back to the blueprint's config
- **WHEN** the import of a `restore` fails, whether or not it wrote `/opt/data/config.yaml`, and `apply` runs after it
- **THEN** `/opt/data/config.yaml` is the blueprint's, and the box restarts on it

#### Scenario: A failed clean-up step still removes the zip
- **WHEN** `restore` runs with `box_archive_file` naming a `.zip` and the removal of `.env` fails
- **THEN** the zip is no longer on the box

#### Scenario: A box's own archive keeps its keys
- **WHEN** `restore` runs with `box_archive_file` naming a `<name>-<timestamp>.zip.age` downloaded from the bucket
- **THEN** `/opt/data/.env` is the archive's, with the keys `hermes auth add` wrote

#### Scenario: A box's own archive keeps its settings
- **WHEN** `restore` runs with an archive of the box itself, taken after a sync that wrote `.config.yaml.blueprint`,
  and the blueprint's `config.yaml` is the one that copy holds
- **THEN** `/opt/data/config.yaml` is the archive's, with the settings the agent saved

#### Scenario: A box's own archive keeps its model through a blueprint change
- **WHEN** `restore` runs with an archive of the box whose `.config.yaml.blueprint` holds the blueprint's `model` block,
  and the blueprint's `config.yaml` differs from it in another key
- **THEN** `/opt/data/config.yaml` is the blueprint's, with the archive's `model` block

#### Scenario: A box's own older archive lands on the blueprint's config
- **WHEN** `restore` runs with an archive of the box itself that holds no `.config.yaml.blueprint`
- **THEN** `/opt/data/config.yaml` is the blueprint's, before the agent starts

#### Scenario: A local archive needs no bucket
- **WHEN** `restore` runs with `box_archive_file` naming a `.zip`
- **THEN** nothing is listed or downloaded from the bucket, and the fetch asks for no age identity

#### Scenario: An unknown file is refused
- **WHEN** `box_archive_file` names `migrate.tar`, or `box_archive` is given too
- **THEN** `restore` stops before touching the box, naming the problem
