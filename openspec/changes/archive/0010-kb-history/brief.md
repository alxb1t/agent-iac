# The KB's history in the archive · a patch · hard · 2026-12-18

**Each nightly archive holds the KB's whole history as a git bundle, a restore rebuilds the clone from it, and the documents say how a KB wiped on GitHub is brought back.**

At 126690c, 2026-12-18.

## Facts

- The nightly archive is what the runtime's backup command writes, encrypted and uploaded as one object; the newest five are kept (`roles/box/templates/box-backup.sh.j2:25-39`, `runtimes/hermes.yaml:24-25` at `126690c`)
- The backup script removes its two files when it exits, by a trap (`roles/box/templates/box-backup.sh.j2:21-23` at `126690c`)
- A restore removes the archive's KB folder with the service stopped, and clones the KB from its remote once the box runs (`playbooks/restore.yml:89-94`, `playbooks/restore.yml:133-136`, `roles/box/tasks/kb.yml:21-25` at `126690c`)
- The clone task is shared by apply and restore, and runs only when the KB holds no `.git` (`roles/box/tasks/kb.yml:11-25`, `roles/box/tasks/box.yml:164-166` at `126690c`)
- The KB document says a restore clones afresh, so a file never pushed is not restored (`docs/kb.md:10-12` at `126690c`)
- The free plan's step says the nightly archive holds the KB's files without their history (`docs/kb.md:47-52` at `126690c`)
- The drill checks the imported config and database, and nothing of the KB (`playbooks/restore_drill.yml:45-59`, `playbooks/restore_drill.yml:84-107` at `126690c`)
- The restore guide's by-hand path ends at the import and names no KB step (`examples/box/RESTORE.md:40-51` at `126690c`)
- The host has no git: its packages are eight, and git runs in the container (`roles/box/defaults/main.yml:24-32`, `roles/box/tasks/kb.yml:23` at `126690c`)
- Card 0005·R5 asks that the zip's removal come first in the restore's `always:`; it does (`playbooks/restore.yml:111-116` at `126690c`)
- The version is named in three places (`./galaxy.yml:4`, `examples/box/requirements.yml:5`, `docs/host.md:82` at `126690c`)
- The gate is one recipe (`./AGENTS.md:8-13` at `126690c`)

## Checked before the plan

Run on 2026-12-18 on this machine, in scratch containers of image `v1.0.6` with no network; nothing on a Pi.

- `hermes backup` leaves out `backups/` and `kb/.git/`, and carries a file at the volume's root: a `kb.bundle` made there with `git bundle create --all` is in the zip.
- `hermes import --force` into a fresh home brings `kb.bundle` back, and `git clone kb.bundle` then shows every commit.
- `git bundle verify` outside a repository fails with `need a repository to verify a bundle`; `git clone --bare kb.bundle` and `git rev-list --count --all` give the commit count.
- A bundle of a clone with one commit not pushed: after `git clone kb.bundle`, `git remote set-url origin <remote>` and `git fetch origin`, `git status -sb` says `ahead 1`, and the log holds the unpushed commit. Before the fetch the clone reads level, as its `origin/main` is the bundle's.
- The image's git is 2.47.3.
- Not checked: a restore on a real box; the size of a bundle of a large KB.

## The checks

- **Cards:** 0005·R5 is triggered (the change opens the restore play) and already paid in the code; it is listed so the release deletes it.
- **The paydown line:** the pool holds 18 cards. The person's answer to Q13: the paydown waits until after the final run.
- **The bump:** a patch. The repo's rules say nothing on what a patch may hold.
- **Decisions touched:** the repo holds no decisions file and no threat model.
- **A split:** this is the first of two versions; the second is `model-and-client`.
- **Packages:** none.

## Decisions

| # | decision | the reason that settled it |
|---|---|---|
| 1 | on a box with `kb:` whose KB clone holds a commit, the backup script writes `git bundle create --all` of the KB to `kb.bundle` at the volume's root, in the container as the agent's user, just before the runtime's backup command. It removes anything at that name first, and removes the file when the script exits | the person's yes to Q1's recommendation, 2026-12-18. Run: the archive then carries it, under the same encryption and the bucket's lock |
| 2 | a bundle that fails ends the backup before any upload, with the log line `the KB bundle failed`. A box with no `kb:`, no clone, or a clone with no commit makes no bundle, and its backup goes on | the person's yes to Q1 for the failure. Mine, recommended, for the rest: git refuses an empty bundle, and a backup of a box with no KB must not fail |
| 3 | `make restore`, and `make migrate` of a box's own archive, rebuild the KB from the bundle when the imported volume holds one: the archive's KB folder is removed as today; once the box runs, the clone is made from `kb.bundle` in the container as the agent's user, `origin` is set to `kb:`, and `git fetch origin` runs. The bundle is then removed from the volume. Nothing is pushed | the person's yes to Q2. Run: after the fetch a commit not pushed reads `ahead 1`, so the box's own sync pushes it at a turn's end |
| 4 | a fetch that fails after the clone is printed as a warning and does not fail the restore | Mine, recommended: a remote that was wiped or is out of reach is the case the bundle is for |
| 5 | only the restore uses a bundle: `apply` clones from the remote as today, whatever the volume holds. An archive with no bundle is restored as today, by a clone from the remote | Mine, recommended: a file the agent puts at that name must not become the KB at an `apply`. The person's yes to Q2 for the old archive |
| 6 | a file of the KB that was never committed is not restored, and the documents say so | Mine, recommended: the clone is the bundle's, and a tree with an uncommitted file is not pulled by the box's sync |
| 7 | `make restore-drill` clones the bundle bare in its scratch container and prints `kb: <n> commits`. A bundle that cannot be cloned fails the drill with `drill failed: the KB bundle`; an archive with none prints `kb: no history in this archive` | the person's yes to Q4. Mine, recommended, for the way: `git bundle verify` needs a repository |
| 8 | `examples/box/RESTORE.md` gains a section on a KB wiped on GitHub, done by hand on the operator's or the client's machine with their own GitHub access, never through the box: pick an archive from before the wipe, decrypt it, take `kb.bundle` out of the zip, clone it, set `origin` to the KB repo and force-push the branch; then `make restore` with that archive when the box's clone is damaged too | the person's yes to Q3 |
| 9 | `docs/kb.md` says a restore rebuilds the KB from the archive's history, and its free-plan step says each nightly archive holds the history under the bucket's lock and points to the restore guide | Mine, recommended: both sentences are false after decisions 1 and 3 |
| 10 | card 0005·R5 is listed as paid: the zip's removal is already first in the restore's `always:` | the person's yes to Q13 |
| 11 | the tests: the backup script's template test holds the bundle step, its order before the backup command and its removal; the play tests hold the restore's clone from a bundle, the fallback to the remote and the drill's line. No test is deleted | Mine, recommended: each claim above has a test at the layer the repo already uses |
| 12 | the version is `0.5.5`: the collection, the example's pin and the bootstrap URL. No `### Upgrade` paragraph: no base blueprint file changes | Mine, recommended, as each patch so far; the repo's rule asks for that paragraph only for a base blueprint file |
| 13 | models: build `claude-fable-5-2` high, the moderate phases `claude-sonnet-5-5` high; converge `claude-sonnet-5-5` high, with conformance on `claude-sonnet-5-5` high, adversarial on `claude-fable-5-2` high, and the fixer on `claude-sonnet-5-5` high; release `claude-sonnet-5-5` medium; cut `claude-sonnet-5-5` high. `decide: recommended` | Mine, recommended: as patch 4. The person asked for every question to be answered by its recommendation |
| C1 | decided by the cutter: the last step of the wiped-KB section is `make migrate ZIP=<the downloaded .zip.age>`, where decision 8 says `make restore` with that archive | `make restore` takes no archive's name, and `make migrate` restores a box's own `.zip.age` the same way, also one the bucket has since pruned |
| C2 | decided by the cutter: the wiped-KB section counts the box's clone as damaged when its agent had a turn since the wipe, and says to send the agent no message from the force-push until the restore is done | a clone that pulled the wipe would push it again |
| C3 | decided by the cutter: the test that `apply` reads no bundle follows every task file imported from the role's `main.yml`, and also finds the bundle tasks in the restore | a fixed list of files misses an include elsewhere, and a test that never finds anything proves nothing |
| C4 | decided by the cutter: a commit never pushed reads `ahead` only when the fetch succeeds against a KB repo that has the branch | a failed fetch, or a repo with no branch, leaves the clone reading level |

## Dependencies

None.

## Phases

1  the bundle in the nightly backup · moderate
2  the restore rebuilds the KB from the bundle · hard
3  the drill, the documents and the version 0.5.5 · moderate

## Not in this

- A bundle used by `apply`
- A command that force-pushes a KB back to GitHub: the way back is by hand
- Any change to the sync plugins or to the vendored `git-hook`
- The model, the login and the client's script: the next version, `model-and-client`
- The paydown of the debt: after the final run

## For the cut

1. **kb-history** · patch · after: none · debt: [0005·R5] · decide: recommended
   - models: build claude-fable-5-2 high · converge claude-sonnet-5-5 high · release claude-sonnet-5-5 medium · cut claude-sonnet-5-5 high · build-moderate claude-sonnet-5-5 high · conformance claude/claude-sonnet-5-5 high · adversarial claude/claude-fable-5-2 high · fix claude/claude-sonnet-5-5 high
   - **Acceptance:** `make gate`; `uv run pytest -q tests/test_templates.py tests/test_plays.py`; `grep -q 'kb.bundle' roles/box/templates/box-backup.sh.j2`; `grep -q 'kb.bundle' examples/box/RESTORE.md`; `grep -q 'kb: ' playbooks/restore_drill.yml`; `grep -q 'agent-iac/v0.5.5/contrib/bootstrap-pi.sh' docs/host.md`; `grep -q '^version: 0.5.5$' galaxy.yml`; `git diff --quiet v0.5.4 -- blueprints`
