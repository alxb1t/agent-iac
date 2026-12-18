# Model and client — tasks

The merge first, then the saved `model` block, then the client's script, then the example, the documents and the version.

## Progress

- [x] 1 — the deployment's config merged over the base · moderate
- [x] 2 — a saved model block kept through a blueprint change · hard
- [x] 3 — the client's script and its pinned plugin · hard
- [x] 4 — the example, the documents, the upgrade note and the version 0.5.6 · moderate

## 1 — the deployment's config merged over the base

- [x] 1.1 Write `merged_config` in the new `plugins/module_utils/box_config.py`, per [D1](design.md#d1), with its
  [tests](design.md#tests) in the new `tests/test_box_config.py`.
  Verify: `uv run pytest -q tests/test_box_config.py` exits `0`.
- [x] 1.2 Add the filter `box_merged_config` in the new `plugins/filter/box_config.py`, and the merge in *Stage the
  blueprint* of `roles/box/tasks/box.yml`, per [D1](design.md#d1).
  Verify: `grep -q 'alxb1t.agent_iac.box_merged_config' roles/box/tasks/box.yml` exits `0`.
- [x] 1.3 Add [D1](design.md#d1)'s merge-order and `ansible-playbook` tests to `tests/test_plays.py`; in `AGENTS.md`
  *The quality gate*, say its `ansible-playbook` tests skip in a sandbox, so only `make gate` outside one proves them.
  Verify: `uv run pytest -q tests/test_plays.py::test_ansible_merges_a_deployments_config_with_the_collections_filter` exits `0`.
- [x] 1.4 Change the first comment of `blueprints/base/config.yaml`, per [D5](design.md#d5).
  Verify: `grep -q 'merged over' blueprints/base/config.yaml` exits `0`.

## 2 — a saved model block kept through a blueprint change

- [x] 2.1 Add `kept_config` to `plugins/module_utils/box_config.py` and the filter `box_kept_config` to
  `plugins/filter/box_config.py`, per [D2](design.md#d2), with its tests in `tests/test_box_config.py`.
  Verify: `uv run pytest -q tests/test_box_config.py::test_a_saved_model_block_is_kept_while_the_blueprints_is_unchanged` exits `0`.
- [x] 2.2 Edit `roles/box/templates/box-blueprint-sync.sh.j2` per [D4](design.md#d4), its comment of card 0007·R2
  included; add [D4](design.md#d4)'s tests to `tests/test_templates.py`.
  Verify: `uv run pytest -q tests/test_templates.py::test_blueprint_sync_writes_the_staged_live_file_and_the_blueprints_copy` exits `0`, and `grep -q 'were copied' roles/box/templates/box-blueprint-sync.sh.j2` exits `0`.
- [x] 2.3 Write `roles/box/tasks/model.yml` per [D3](design.md#d3), and in `tests/test_plays.py` add its reader,
  `no_log` and live-config `ansible-playbook` tests of [Tests](design.md#tests).
  Verify: `uv run pytest -q tests/test_plays.py::test_the_config_reader_never_follows_a_link` exits `0`.
- [x] 2.4 Import `model.yml` in `roles/box/tasks/box.yml` and include it in `playbooks/restore.yml`, each before the
  sync, per [D3](design.md#d3); add the test of that order to `tests/test_plays.py`.
  Verify: `uv run pytest -q tests/test_plays.py::test_apply_and_restore_choose_the_live_config_before_the_sync` exits `0`.

## 3 — the client's script and its pinned plugin

- [x] 3.1 Write `contrib/setup-obsidian.sh` per [D6](design.md#d6), with `test_the_script_lays_out_the_vault` and
  `test_the_script_pins_the_release_and_its_hashes` in the new `tests/test_obsidian_setup.py`, per [D7](design.md#d7).
  Verify: `sh -n contrib/setup-obsidian.sh` exits `0`, and `uv run pytest -q tests/test_obsidian_setup.py::test_the_script_lays_out_the_vault` exits `0`.
- [x] 3.2 In `tests/test_obsidian_setup.py`, add the hash, usage and home-`Applications` tests of
  [Tests](design.md#tests), and a case of `test_a_stop_changes_nothing` for each stop of [D6](design.md#d6).
  Verify: `uv run pytest -q tests/test_obsidian_setup.py::test_a_stop_changes_nothing tests/test_obsidian_setup.py::test_a_file_with_another_hash_installs_nothing tests/test_obsidian_setup.py::test_a_wrong_argument_prints_usage tests/test_obsidian_setup.py::test_an_app_in_the_home_applications_folder_counts` exits `0`.
- [x] 3.3 In `tests/test_obsidian_setup.py`, add `test_a_second_run_leaves_the_clients_settings`: a changed clone,
  `data.json` and `community-plugins.json` stay, and the output names what to set by hand.
  Verify: `uv run pytest -q tests/test_obsidian_setup.py::test_a_second_run_leaves_the_clients_settings` exits `0`.

## 4 — the example, the documents, the upgrade note and the version 0.5.6

- [x] 4.1 Add `examples/box/blueprint/config.yaml` per [D8](design.md#d8), and its test to
  `tests/test_box_config.py`.
  Verify: `uv run pytest -q tests/test_box_config.py::test_the_examples_config_names_a_model_and_keeps_the_bases_rest` exits `0`.
- [x] 4.2 Set `version: v1.0.7` in `examples/box/box.yaml`.
  Verify: `grep -q '^version: v1.0.7$' examples/box/box.yaml` exits `0`.
- [x] 4.3 In `docs/kb.md`, rewrite the paragraphs before section 1 on a deployment's own files and saved settings,
  per [D8](design.md#d8).
  Verify: `grep -q 'merged over' docs/kb.md` exits `0`.
- [x] 4.4 In section 2 of `docs/kb.md`, give the script, then the steps by hand and the iPhone's way, per
  [D8](design.md#d8).
  Verify: `grep -q 'agent-iac/v0.5.6/contrib/setup-obsidian.sh' docs/kb.md` exits `0`, and `grep -q 'Artifacts' docs/kb.md` exits `0`.
- [x] 4.5 In `docs/architecture.md`, rewrite *box.yaml*, the restore bullet and *Library, not template*, per
  [D8](design.md#d8).
  Verify: `grep -q 'merged over' docs/architecture.md` exits `0`.
- [x] 4.6 In sections 6 and 7 of `docs/host.md` and step 4 of `README.md`, say what [D8](design.md#d8) says of the
  merge and the login.
  Verify: `grep -q 'Hermes Desktop' docs/host.md` exits `0`, and `grep -q 'merged over' README.md` exits `0`.
- [x] 4.7 Set `0.5.6` in `galaxy.yml`, `v0.5.6` in `examples/box/requirements.yml` and the bootstrap URL of
  `docs/host.md`; add the version test of [D9](design.md#d9) to `tests/test_obsidian_setup.py`.
  Verify: `uv run pytest -q tests/test_obsidian_setup.py::test_the_kb_document_fetches_the_script_of_the_collections_version` exits `0`, and `grep -q '^version: 0.5.6$' galaxy.yml` exits `0`, and `grep -q 'version: v0.5.6' examples/box/requirements.yml` exits `0`, and `grep -q 'agent-iac/v0.5.6/contrib/bootstrap-pi.sh' docs/host.md` exits `0`.
- [x] 4.8 Write the `### Upgrade` paragraph of [D9](design.md#d9) under `## [Unreleased]` in `CHANGELOG.md`.
  Verify: `grep -q 'cut down' CHANGELOG.md` exits `0`.
