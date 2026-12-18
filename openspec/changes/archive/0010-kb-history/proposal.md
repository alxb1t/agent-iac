---
bump: patch
version: v0.5.5
debt: [0005·R5]
---

# The KB's history in the archive

Each nightly archive holds the KB's whole history as a git bundle, a restore rebuilds the clone from it, and the documents say how a KB wiped on GitHub is brought back.

Reading map: [design](design.md) holds the decisions `D1`–`D6` and the tests, [tasks](tasks.md) the phases: the backup,
the restore, then the drill, the documents and the version.

## Why

`hermes backup` leaves out `kb/.git/`, so an archive holds the KB's files without their history, and `restore` clones
from GitHub alone. A KB wiped on GitHub then cannot be brought back from the bucket, and a commit never pushed is lost.

## What Changes

- *The nightly archive carries the KB's history*, added: `box-backup` writes `kb.bundle` before the backup command and
  removes it on exit.
- *Restore is one step*, modified: the KB is cloned from the archive's bundle, then `origin` is set and fetched; with no
  bundle it is cloned from the remote, as today.
- *The restore drill proves an archive*, modified: the drill clones the bundle and prints its commit count.
- The documents say what a restore brings back, and how a KB wiped on GitHub is pushed again by hand.
- The version is `0.5.5`.
- Card 0005·R5 is paid: the zip's removal is already first in the restore's `always:`
  (`playbooks/restore.yml`, *Remove the zip from the box*).

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `box-backup`: the bundle in the nightly archive, the restore from it and the drill's check of it.

## Impact

- Code: `roles/box/templates/box-backup.sh.j2`, `roles/box/tasks/kb_bundle.yml` (new), `playbooks/restore.yml`,
  `playbooks/restore_drill.yml`.
- Tests: `tests/test_templates.py`, `tests/test_plays.py`.
- Documents: `docs/kb.md`, `docs/architecture.md`, `examples/box/RESTORE.md`, `docs/host.md`, `galaxy.yml`,
  `examples/box/requirements.yml`.

## Not in this change

- A bundle used by `apply`
- A command that force-pushes a KB back to GitHub: the way back is by hand
- Any change to the sync plugins or to the vendored `git-hook`
- The model, the login and the client's script: the next version, `model-and-client`
- The paydown of the debt: after the final run
