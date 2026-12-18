# The KB's history in the archive — tasks

The bundle goes into the nightly backup, then the restore reads it, then the drill, the documents and the version.

## Progress

- [x] 1 — the bundle in the nightly backup · moderate
- [x] 2 — the restore rebuilds the KB from the bundle · hard
- [ ] 3 — the drill, the documents and the version 0.5.5 · moderate

## 1 — the bundle in the nightly backup

- [x] 1.1 In `roles/box/templates/box-backup.sh.j2`, add the bundle step and the bundle's removal in the `trap`, per
  [D1](design.md#d1).
  Verify: `grep -q 'kb.bundle' roles/box/templates/box-backup.sh.j2` exits `0`.
- [x] 1.2 In `tests/test_templates.py`, add `test_backup_puts_the_kb_bundle_in_the_archive_and_removes_it` and the
  other backup tests of [Tests](design.md#tests), with `run_backup` and the `podman` stub extended as it says.
  Verify: `uv run pytest -q tests/test_templates.py -k "backup and bundle"` exits `0`.

## 2 — the restore rebuilds the KB from the bundle

- [x] 2.1 Write `roles/box/tasks/kb_bundle.yml`, per the table of [D3](design.md#d3).
  Verify: `grep -q 'remote set-url origin' roles/box/tasks/kb_bundle.yml` exits `0`.
- [x] 2.2 In `playbooks/restore.yml`, add *Remove the volume's KB bundle* per [D2](design.md#d2) and the include of
  `kb_bundle.yml` per [D3](design.md#d3); update the play's header comment.
  Verify: `grep -q 'tasks_from: kb_bundle.yml' playbooks/restore.yml` exits `0`.
- [x] 2.3 In `tests/test_plays.py`, add `test_the_kb_bundle_clone_is_ahead_by_the_unpushed_commit` and the other
  tests [Tests](design.md#tests) lists for [D2](design.md#d2) and [D3](design.md#d3).
  Verify: `uv run pytest -q tests/test_plays.py -k "bundle and not drill"` exits `0`.

## 3 — the drill, the documents and the version 0.5.5

- [ ] 3.1 In `playbooks/restore_drill.yml`, extend `box_drill_check` per [D4](design.md#d4).
  Verify: `grep -q 'kb: ' playbooks/restore_drill.yml` exits `0`.
- [ ] 3.2 In `tests/test_plays.py`, add `test_the_drill_counts_the_kb_bundle_commits` and the other drill tests of
  [Tests](design.md#tests), with the changed expectation it names.
  Verify: `uv run pytest -q tests/test_plays.py -k "drill and bundle"` exits `0`.
- [ ] 3.3 In `docs/kb.md`, rewrite the restore sentences under the diagram and the end of section 1's step 4, per
  [D5](design.md#d5).
  Verify: `grep -q 'RESTORE.md' docs/kb.md` exits `0`.
- [ ] 3.4 In `examples/box/RESTORE.md`, rewrite what step 2 says of the KB and add `## A KB wiped on GitHub`, per
  [D5](design.md#d5).
  Verify: `grep -q 'kb.bundle' examples/box/RESTORE.md` exits `0`.
- [ ] 3.5 In `docs/architecture.md`, name the bundle in the backup, restore and drill bullets, per [D5](design.md#d5).
  Verify: `grep -q 'kb.bundle' docs/architecture.md` exits `0`.
- [ ] 3.6 Set `0.5.5` in `galaxy.yml`, `v0.5.5` in `examples/box/requirements.yml` and in the bootstrap URL of
  `docs/host.md`, per [D6](design.md#d6).
  Verify: `grep -q 'agent-iac/v0.5.5/contrib/bootstrap-pi.sh' docs/host.md` exits `0`, and `grep -q '^version: 0.5.5$' galaxy.yml` exits `0`, and `grep -q 'version: v0.5.5' examples/box/requirements.yml` exits `0`.
