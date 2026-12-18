# The KB's history in the archive — design

The nightly archive gains the KB's history as one git bundle, and only `restore` and `restore-drill` read it. Verdict:
ready to build, in the phases of [tasks](tasks.md).

## Context

`hermes backup` leaves out `kb/.git/`, and `restore` clones the KB from its remote alone. A KB wiped on GitHub then has
no way back from the bucket. The facts, and the runs that checked `git bundle` in the pinned image, are in the
[brief](brief.md).

```
 nightly:  kb/.git ──git bundle──▶ /opt/data/kb.bundle ──hermes backup──▶ zip ──age──▶ bucket
 restore:  zip ──import──▶ kb.bundle ──git clone──▶ kb/ ──set-url, fetch──▶ origin = box.kb
 drill:    zip ──import──▶ kb.bundle ──git clone --bare──▶ kb: <n> commits
 apply:    box.kb ──git clone──▶ kb/            (never reads kb.bundle)
```

The **bundle** below is the file `kb.bundle` at the root of the blueprint mount, `/opt/data/kb.bundle` on Hermes.

`pyproject.toml` and `uv.lock` name the version too. No task sets them: the release commit does, as `5d51dc2` did.

## Goals / Non-Goals

**Goals:** each archive of a box with a KB holds its history; a restore rebuilds the clone from it; the drill proves the
bundle can be cloned; the documents give the way back from a wiped KB.

**Non-Goals:** the list under `## Not in this change` of the [proposal](proposal.md).

## Decisions

| id | decision | because | rejected |
|---|---|---|---|
| [D1](#d1) | on a box with `kb:`, the backup script bundles the KB in the container, just before the runtime's backup command | the archive then carries the history, under the same encryption and the bucket's lock | a bundle outside the volume, a second object in the bucket; git on the host, which has none |
| [D2](#d2) | `restore` removes the volume's bundle before the import | what is there after the import is then the archive's | trusting what the volume held: a file left by a killed backup, or written by the agent |
| [D3](#d3) | the clone from the bundle is its own task file, `kb_bundle.yml`, included by `restore.yml` alone, and not for a plain `.zip` | `apply` cannot reach it | a variable on `kb.yml`, which `apply` imports |
| [D4](#d4) | the drill clones the bundle bare in its check script and counts the commits | `git bundle verify` needs a repository | `git bundle verify` |
| [D5](#d5) | the documents say what a restore brings back and how a wiped KB is pushed again, by hand | the way back uses a person's own GitHub access | a command that force-pushes |
| [D6](#d6) | the version is `0.5.5`, with no `### Upgrade` paragraph | no base blueprint file changes | a minor bump |

### D1

`box-backup.sh.j2` renders the step only when `box.kb` is defined, after the `trap` and right before the line that runs
`manifest.backup`. It is one `podman exec`, so every failure inside it ends on one log line:

```sh
podman exec --user 10000 <name> sh -c 'set -e
  rm -rf /opt/data/kb.bundle /opt/data/kb.bundle.branch /opt/data/kb.bundle.lock
  [ -d /opt/data/kb/.git ] || exit 0
  commit=$(git -C /opt/data/kb rev-list -n 1 --all)
  [ -n "$commit" ] || exit 0
  if git -C /opt/data/kb rev-parse -q --verify HEAD >/dev/null; then git -C /opt/data/kb branch --show-current >/opt/data/kb.bundle.branch; fi
  git -C /opt/data/kb bundle create /opt/data/kb.bundle --all' || fail "the KB bundle failed"
```

The paths come from `manifest.blueprint_mount`. The removal runs on every run of a box with `kb:`, a bundle made or not,
so a file the agent wrote at those names is never archived as the KB's. `git bundle create` writes through
`kb.bundle.lock`, which a killed run leaves behind, so it is removed too; the script's `flock` keeps another run off it.

A bundle records `HEAD` as a commit with no branch name, and a clone guesses one among the branches on that commit. So
the checked-out branch's name goes to `kb.bundle.branch`: empty for a detached `HEAD`, and not written for a `HEAD` with
no commit, whose branch the bundle does not hold.

The `trap` removes both files with the zip, in the same `rm -f`. A box with no `kb:` renders the script it renders today.

### D2

`restore.yml` gains *Remove the volume's KB bundle*,
`podman unshare rm -rf <volume>/kb.bundle <volume>/kb.bundle.branch`, when `box.kb is defined`. It stands between *Read
the volume's path* and *Import the archive*. `hermes import` overlays the volume, so without it an archive with no
bundle would meet the volume's old one, or a bundle with no branch name the volume's old name.

The drill needs no such step: its scratch volume is new.

### D3

`restore.yml` includes `roles/box/tasks/kb_bundle.yml` as *Rebuild the KB from the archive's bundle*, when
`box.kb is defined and not box_migrates`, before *Clone the KB from its remote*. The file's block runs as the box user,
as `kb.yml` does, and every git command runs as `podman exec --user 10000`.

| task | does |
|---|---|
| *Look for the bundle* | `podman exec <name> test -f <mount>/kb.bundle`, retried while the container starts, as *Look for the KB clone* is |
| *Read the bundle's branch* | `cat <mount>/kb.bundle.branch` when it is a file, else nothing |
| *Clone the KB from the bundle* | `git clone <mount>/kb.bundle <mount>/kb`, with `--branch <name>` when a name was read |
| *Point the KB at its remote* | `git -C <mount>/kb remote set-url origin <box.kb>` |
| *Fetch the KB's remote* | `git -C <mount>/kb fetch origin`, `failed_when: false` |
| *Warn that the fetch failed* | `debug`, a message starting `warning:`, with git's stderr, when the fetch's rc is not `0` |
| *Remove the bundle* | `podman exec --user 10000 <name> rm -f <mount>/kb.bundle <mount>/kb.bundle.branch` |

The tasks after *Look for the bundle* run only when its rc is `0`. *Clone the KB from its remote* then finds `.git` and
clones nothing; with no bundle it clones, as today.

A bundle that cannot be cloned fails the run at *Clone the KB from the bundle*, as a refused clone does today. Nothing is
pushed: after the fetch a commit of the checked-out branch that the remote's branch lacks reads `ahead`, and the box's
sync pushes it at a turn's end.

A remote with no branch, one emptied or made anew, fetches cleanly and leaves `origin`'s branch as the bundle had it. The
clone then reads level, and the whole history is pushed with the next commit.

A plain `.zip` is a hand-installed Hermes's, so its `kb.bundle`, if any, is not the box's KB.

### D4

`box_drill_check` in `restore_drill.yml` gains a step after the database checks. When `<home>/kb.bundle` is a file, it
runs `git clone --bare` into a temporary folder, then `git rev-list --count --all`, and prints `kb: <n> commits`.

A git command that fails ends on `drill failed: the KB bundle`. With no bundle it prints
`kb: no history in this archive`.

### D5

- `docs/kb.md`: `make restore` and `make migrate` rebuild `/opt/data/kb` from the archive's bundle, then fetch the remote.
  A commit never pushed comes back on the checked-out branch alone, and a file never committed is not restored. A plain
  `.zip`, or an archive with no bundle, clones from the remote. History the remote dropped since the archive comes back
  too, and both documents give the way to a fresh clone instead.
- `docs/kb.md`, section 1, step 4: each nightly archive holds the KB's history under the bucket's lock, and the step
  links [RESTORE.md](../../../examples/box/RESTORE.md) for the way back; written in `docs/kb.md`, the link's target is
  `../examples/box/RESTORE.md`.
- `examples/box/RESTORE.md`: step 2 of `make restore` says the same, and a new section `## A KB wiped on GitHub` follows
  the by-hand path.
- `docs/architecture.md`: the backup, restore and drill bullets name the bundle.

The new section is done on the operator's or the client's machine, with their own GitHub access, never through the box:

1. Pick an archive from before the wipe, soon: the box keeps its newest five.
2. Download it and decrypt it with `age`, then take `kb.bundle` out of the zip.
3. `git clone --branch <branch> kb.bundle <folder>`, then `git -C <folder> remote set-url origin <the KB repo>`.
4. `git -C <folder> push --force origin <branch>`; where a ruleset blocks force pushes, set it to **Disabled** for this
   push and **Active** again after.
5. Delete the zip: it is the agent's state in clear. Keep the downloaded `.zip.age` until the KB is back.
6. When the box's clone is damaged too, run `make migrate ZIP=<the .zip.age>`, which also takes the agent back to that
   archive; `make restore` takes no archive's name. A box whose agent had a turn since the wipe may have pulled it and
   would push it again: count its clone as damaged, and send the agent no message from step 4 until this step is done.

### D6

`galaxy.yml`, `examples/box/requirements.yml` and the bootstrap URL of `docs/host.md` move to `0.5.5`.

## Tests

No test is deleted or merged. One expectation changes: `test_the_drill_check_passes_a_sound_state_and_counts_its_sessions`
also reads the line `kb: no history in this archive`.

| layer | file | added | for |
|---|---|---|---|
| unit, the rendered script against stubs and real git | `tests/test_templates.py` | `test_backup_puts_the_kb_bundle_in_the_archive_and_removes_it` · `test_backup_without_a_kb_commit_makes_no_bundle` · `test_backup_removes_a_leftover_kb_bundle_lock` · `test_backup_with_a_failed_kb_bundle_uploads_nothing` · `test_backup_without_kb_has_no_bundle_step` | [D1](#d1) |
| unit, the tasks read as YAML | `tests/test_plays.py` | `test_restore_drops_the_volumes_kb_bundle_before_the_import` · `test_restore_clones_the_kb_bundle_only_with_kb_and_never_from_a_plain_zip` · `test_apply_never_reads_the_kb_bundle` | [D2](#d2), [D3](#d3) |
| integration, the tasks' git commands against real repos | `tests/test_plays.py` | `test_the_kb_bundle_clone_is_ahead_by_the_unpushed_commit` · `test_a_kb_bundle_clone_outlives_an_unreachable_remote` | [D3](#d3) |
| unit, the check script against real git | `tests/test_plays.py` | `test_the_drill_counts_the_kb_bundle_commits` · `test_the_drill_fails_on_a_broken_kb_bundle` | [D4](#d4) |

The backup tests give `run_backup` a `box` with `kb:`. The `podman` stub runs the `sh -c` script for real, `/opt/data`
read as `$DATA`, and keeps a copy of the bundle as it was when the backup command ran.

`test_apply_never_reads_the_kb_bundle` reads `playbooks/apply.yml` and every task file reached from
`roles/box/tasks/main.yml` by `import_tasks`, and finds neither `kb.bundle` nor `kb_bundle.yml` there. It also finds
`kb_bundle.yml` among what `playbooks/restore.yml` includes, so the search is seen to find it.

The integration tests take each `cmd` of `kb_bundle.yml`, drop `podman exec --user 10000 <name>`, and point the paths and
`box.kb` at temporary repos. The fetch's `failed_when: false` is asserted there too.

End-to-end runs added: none, as the repo has no browser test (`git ls-files tests` lists no page test). Tests removed:
none.

## Dependencies

None.

## Risks / Trade-offs

- A large KB makes a larger archive and needs its size again on the volume for the run. No size was measured.
- A fetch that fails leaves `origin`'s branch as the bundle had it, so an unpushed commit reads level until the next
  commit; the warning names the failure.
- The clone checks out the bundle's `HEAD` alone. Unpushed commits of another local branch, or of `main` while `HEAD` was
  elsewhere, do not come back as a branch; the archive's bundle still holds them.
- A restore on a real box was not run.

## Verdict

Ready to build, in the phases of [tasks](tasks.md).
