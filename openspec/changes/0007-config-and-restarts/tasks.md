# Config and restarts — tasks

The phases: the sync compares `config.yaml` with its last-synced copy, the stop gets time, the restore lands the blueprint, the documents say so. The decisions are in [design](design.md).

## Progress

- [x] 1 — the config compared with its last-synced copy · moderate
- [x] 2 — the time to stop · moderate
- [x] 3 — the blueprint after an import, and the zip removed first · moderate
- [ ] 4 — the documents and the version 0.5.2 · moderate

## 1 — the config compared with its last-synced copy

- [x] 1.1 Rewrite the inner script of `roles/box/templates/box-blueprint-sync.sh.j2` per [D1](design.md#d1), [D4](design.md#d4) and [D11](design.md#d11). `config.yaml` leaves the entries given to `rsync`, which keeps its line, and the `cmp -s` compare and the writes come before it. The script holds no single quote and no new comment with `rsync ` in it.
  Verify: `grep -q 'cmp -s' roles/box/templates/box-blueprint-sync.sh.j2` exits `0`.
- [x] 1.2 In `tests/test_templates.py` add `.config.yaml.blueprint` to the `box-blueprint-sync.sh.j2` needles of `NEEDLES`. The tests `test_blueprint_sync_names_the_entries_not_the_staging_root` and `test_blueprint_sync_hands_rsync_local_names` stay as they are and must stay green.
  Verify: `grep -q 'config.yaml.blueprint' tests/test_templates.py` exits `0`.
- [x] 1.3 In `tests/test_templates.py`, after `test_blueprint_sync_hands_rsync_local_names`, add the helper `run_sync` and the sync tests of the table in [Tests](design.md#tests): the first sync, a rewrite by the agent, a changed blueprint config, a missing copy, a link at either name, an interrupted sync, no staged `config.yaml` and the other entries.
  Verify: `grep -q 'run_sync' tests/test_templates.py` exits `0`, and `uv run pytest -q tests/test_templates.py` exits `0`.

## 2 — the time to stop

- [x] 2.1 Add `S6_SERVICES_GRACETIME: "60000"` under `environment:` in `runtimes/hermes.yaml`, per [D5](design.md#d5).
  Verify: `grep -q 'S6_SERVICES_GRACETIME: "60000"' runtimes/hermes.yaml` exits `0`.
- [x] 2.2 In `roles/box/templates/box.container.j2` add `StopTimeout=75` after `AutoUpdate=none` and `TimeoutStopSec=100` after `RestartSec=5`.
  Verify: `grep -q '^StopTimeout=75$' roles/box/templates/box.container.j2` exits `0`, and `grep -q '^TimeoutStopSec=100$' roles/box/templates/box.container.j2` exits `0`.
- [x] 2.3 In `tests/test_templates.py` add `StopTimeout=75`, `TimeoutStopSec=100` and `Environment="S6_SERVICES_GRACETIME=60000"` to the `box.container.j2` needles. Add the helper `stop_gaps`, the test of [D6](design.md#d6) over the rendered quadlet, and its twin on swapped values.
  Verify: `grep -q 'stop_gaps' tests/test_templates.py` exits `0`, and `uv run pytest -q tests/test_templates.py tests/test_box_schema.py` exits `0`.

## 3 — the blueprint after an import, and the zip removed first

- [x] 3.1 In `playbooks/restore.yml` per [D7](design.md#d7): drop the `when` of *Read the volume's path*; add *Remove the blueprint's last-synced copy*, `podman unshare rm -f` on `.config.yaml.blueprint` under the volume's path, between that task and *Import the archive*; add *Copy the blueprint into the volume*, `/usr/local/bin/box-blueprint-sync`, `changed_when: true`, after *Remove the archive's KB*. Update the comment above `always:` and the play's header comment.
  Verify: `grep -q 'box-blueprint-sync' playbooks/restore.yml` exits `0`.
- [x] 3.2 In `playbooks/restore.yml` per [D8](design.md#d8) and card 0005-R5: move *Remove the zip from the box* to the first place of `always:`, and say why in a comment.
  Verify: `grep -q 'card 0005-R5' playbooks/restore.yml` exits `0`.
- [x] 3.3 In `tests/test_plays.py` edit `test_restore_drops_the_env_of_a_plain_local_zip_only`: *Read the volume's path* has no `when`, so its `restore_when` lines on that task become `"when" not in` it. Edit `test_a_failed_local_import_still_drops_the_env_before_the_start`: the zip's removal comes before the env's removal, and the env's before the start. Add `test_restore_syncs_the_blueprint_after_the_import`: the copy's removal after the read and before the import, the sync after the import and the KB's removal, all in the `block:`.
  Verify: `grep -q 'test_restore_syncs_the_blueprint_after_the_import' tests/test_plays.py` exits `0`, and `uv run pytest -q tests/test_plays.py` exits `0`.

## 4 — the documents and the version 0.5.2

- [ ] 4.1 In `docs/host.md` § 7 per [D9](design.md#d9): the intro and step 5 say the migration puts the blueprint's `config.yaml` and `SOUL.md` in place of the old install's, so a setting to keep goes into the deployment's `blueprint/` first.
  Verify: `grep -q 'SOUL.md' docs/host.md` exits `0`.
- [ ] 4.2 In `docs/kb.md`, after the paragraph on a deployment's own `config.yaml` and `SOUL.md`, add per [D3](design.md#d3): a setting the agent saves in `config.yaml` survives `apply` until the blueprint's `config.yaml` changes, and that replaces the file whole.
  Verify: `grep -q 'survives' docs/kb.md` exits `0`.
- [ ] 4.3 In `docs/architecture.md`: under *Library, not template*, after the line on the base copied first, name `.config.yaml.blueprint` as the copy `config.yaml` is compared with; in the manifest excerpt, give its `environment` the `S6_SERVICES_GRACETIME` line; in the restore bullet of *Secrets and backups*, say the box's copy is cleared before the import and the blueprint sync runs after it.
  Verify: `grep -q 'config.yaml.blueprint' docs/architecture.md` exits `0`, and `grep -q 'S6_SERVICES_GRACETIME' docs/architecture.md` exits `0`, and `grep -q 'blueprint sync' docs/architecture.md` exits `0`.
- [ ] 4.4 In `README.md` step 4, add a sentence per [D3](design.md#d3): a saved setting `survives` `apply`. In `examples/box/RESTORE.md` step 2 of the restore, add that the import is followed by the blueprint's sync, and that an archive taken before `0.5.2` has no copy, so the blueprint's `config.yaml` replaces its own.
  Verify: `grep -q 'survives' README.md` exits `0`, and `grep -q 'blueprint' examples/box/RESTORE.md` exits `0`.
- [ ] 4.5 Set `version: 0.5.2` in `galaxy.yml` and `version: v0.5.2` in `examples/box/requirements.yml`, per [D10](design.md#d10).
  Verify: `grep -q '^version: 0.5.2$' galaxy.yml` exits `0`, and `grep -q 'version: v0.5.2' examples/box/requirements.yml` exits `0`.
