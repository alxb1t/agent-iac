# box-backup Specification

## Purpose

The nightly encrypted archive of the agent's state, the one-step restore that brings a box back, the drill that proves it,
and the status line.

## Requirements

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

### Requirement: Status is three lines
`status` SHALL print whether the box's container is running, the image it runs, and the name of the newest archive
in the bucket.

#### Scenario: A healthy box
- **WHEN** `status` runs against a running box with one archive
- **THEN** it prints the container state, the image reference and the archive's name, and nothing else

### Requirement: Nightly backup by archive, encrypt, upload
At 04:00 host time the box SHALL run the manifest's `backup` command in the running container, encrypt the archive
to the recipients of `.sops.yaml` with `age` into a file in the box user's folder for the box on the host's disk, and
upload that file to the bucket named in `box.yaml` as `<name>-<UTC timestamp>.zip.age`. The agent SHALL keep running.
No unencrypted copy of the archive SHALL be written outside the state volume. The copy inside the volume and the
encrypted file SHALL both be removed when the script exits, whether the backup succeeded or failed. A failed backup
SHALL leave an error in the system log and exit non-zero; a failed encryption and a failed upload SHALL each be named
in it. A run started while another is running SHALL fail the same way and SHALL leave the other run's files alone.

#### Scenario: The nightly archive lands
- **WHEN** the cron line fires
- **THEN** the bucket holds a new `<name>-<timestamp>.zip.age`, and the service was never stopped
- **AND** no archive file of the run is left on the box

#### Scenario: An unreachable bucket fails loudly
- **WHEN** the bucket is unreachable at 04:00
- **THEN** the script exits non-zero, the upload's failure is logged, and the agent keeps running
- **AND** no archive file of the run is left on the box

#### Scenario: A failed encryption uploads nothing
- **WHEN** `age` fails
- **THEN** the script exits non-zero, the encryption's failure is logged, and nothing is uploaded

#### Scenario: A second run does not disturb the first
- **WHEN** `make backup` is run while another backup is running
- **THEN** it exits non-zero and logs it, and the first run's files are untouched

#### Scenario: The box cannot read its own archive
- **WHEN** someone holding the box's files tries to decrypt an archive
- **THEN** they cannot: the box holds only the recipients' public keys

### Requirement: The box keeps the newest five archives
After an upload the box SHALL delete every archive of its own name in the bucket except the newest five. A delete
the bucket refuses SHALL be logged as a warning and SHALL NOT fail the backup.

#### Scenario: The sixth archive goes
- **WHEN** an upload leaves six archives of the box in the bucket
- **THEN** the oldest is deleted and five remain

#### Scenario: Another box's archives stay
- **WHEN** the bucket also holds the archives of a box whose name starts with this one's, `example-two` beside `example`
- **THEN** `example`'s backup deletes none of them, and its restore, drill and status never pick one

#### Scenario: A locked archive stays
- **WHEN** the oldest archive past the newest five is younger than the bucket's lock
- **THEN** the delete is refused, a warning is logged, and the backup exits zero

### Requirement: The restore drill proves an archive
`restore-drill` SHALL fetch the newest archive, decrypt it on the machine running it, import it with the manifest's
`restore` command into a scratch volume on the box, and check that `state.db` passes `PRAGMA integrity_check`, has a
`sessions` table, and that `config.yaml` exists. It SHALL print the session count, SHALL NOT touch the service or the
live volume, and SHALL remove the scratch volume and every decrypted copy at the end.

When the imported state holds a
`kb.bundle`, the drill SHALL clone it bare in its scratch container and print `kb: <n> commits`; a bundle that cannot be
cloned SHALL fail the drill with `drill failed: the KB bundle`. With no bundle it SHALL print
`kb: no history in this archive`.

#### Scenario: A clean drill
- **WHEN** `restore-drill` runs after a backup
- **THEN** it prints the archive's name and the session count, and exits zero

#### Scenario: The drill counts the KB's commits
- **WHEN** the newest archive holds a `kb.bundle` of three commits
- **THEN** the drill prints `kb: 3 commits` and exits zero

#### Scenario: A broken bundle fails the drill
- **WHEN** the newest archive's `kb.bundle` cannot be cloned
- **THEN** the drill exits non-zero with `drill failed: the KB bundle`

#### Scenario: An archive with no history says so
- **WHEN** the newest archive holds no `kb.bundle`
- **THEN** the drill prints `kb: no history in this archive` and exits zero

#### Scenario: An unreachable box leaves no decrypted copy
- **WHEN** `restore-drill` runs while the box is off the network, or the box drops during the copy of the zip
- **THEN** it fails before decrypting, or removes the decrypted archive from the machine running it

#### Scenario: A broken archive fails the drill
- **WHEN** the newest archive's `state.db` fails its integrity check
- **THEN** the drill exits non-zero, naming the check

### Requirement: The nightly archive carries the KB's history
When `box.yaml` sets `kb`, the backup SHALL first remove whatever is at `kb.bundle`, `kb.bundle.branch` and
`kb.bundle.lock` under the blueprint mount. When `kb`
under the mount is a git repository holding a commit, it SHALL then write `git bundle create --all` of it to `kb.bundle`,
in the container as the agent's user, just before the manifest's `backup` command. When `HEAD` has a commit, it SHALL
write the checked-out branch's name to `kb.bundle.branch`, empty for a detached `HEAD`. It SHALL remove both files when
the script exits.

A bundle that fails SHALL end the backup before any upload, with `the KB bundle failed` in the system log. A box with no
`kb`, no clone, or a clone with no commit SHALL make no bundle, and its backup SHALL go on.

#### Scenario: The archive holds the history
- **WHEN** the backup of a box with `kb` runs and `/opt/data/kb` holds commits, one of them never pushed
- **THEN** the archive holds `kb.bundle`, from which a clone shows every commit
- **AND** no `kb.bundle` is left in the volume when the script exits

#### Scenario: A killed run's lock does not stop the next
- **WHEN** a run of a box with `kb` finds a `kb.bundle.lock` that an earlier, killed run left
- **THEN** it removes the lock, makes the bundle and uploads the archive

#### Scenario: A failed bundle uploads nothing
- **WHEN** `git bundle create` fails
- **THEN** the script exits non-zero, `the KB bundle failed` is logged, and nothing is uploaded

#### Scenario: A clone with no commit still backs up
- **WHEN** the box has `kb` and `/opt/data/kb` holds no git repository, or one with no commit
- **THEN** the backup uploads an archive with no `kb.bundle`, also when a file stood at that name before the run
