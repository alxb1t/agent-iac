# Kb two writers — tasks

The pull, the merge, the stop, then the words and the version.

## Progress

- [x] 1 — the pull once a turn, before a write too, and the lookup tried again · moderate
- [x] 2 — the turn's end: what is ahead is merged and pushed, both versions kept · hard
- [x] 3 — the stop's drain time · moderate
- [x] 4 — the words, the documents, the upgrade note and the version 0.5.4 · moderate
- [x] 5 — the client's vault holds the clone, so its settings lie outside the repository · moderate

## 1 — the pull once a turn, before a write too, and the lookup tried again

- [x] 1.1 Per [D2](design.md#d2), give `blueprints/base/plugins/kb-shell/__init__.py` `NAMES` and the missing-name
  check. In `tests/test_kb_shell.py` add `test_every_name_is_in_the_pinned_sync` and `test_a_missing_name_does_nothing`.
  Verify: `uv run pytest -q tests/test_kb_shell.py::test_every_name_is_in_the_pinned_sync tests/test_kb_shell.py::test_a_missing_name_does_nothing` exits `0`.
- [x] 1.2 Per [D3](design.md#d3), drop the remembered miss in `kb-shell/__init__.py`. Add
  `test_a_lookup_that_failed_once_is_tried_again`: the first `rev-parse` times out, and the next turn's note is pushed.
  Verify: `uv run pytest -q tests/test_kb_shell.py::test_a_lookup_that_failed_once_is_tried_again` exits `0`.
- [x] 1.3 Per [D4](design.md#d4), pull before a write in `kb-shell/__init__.py`, with the client clone and `args` of
  [Tests](design.md#tests). Add `test_a_write_after_the_remote_moved_is_pushed`, `test_a_write_into_a_new_folder_pulls_first` and `test_git_hook_alone_leaves_that_write_behind`.
  Verify: `uv run pytest -q tests/test_kb_shell.py::test_a_write_after_the_remote_moved_is_pushed tests/test_kb_shell.py::test_a_write_into_a_new_folder_pulls_first tests/test_kb_shell.py::test_git_hook_alone_leaves_that_write_behind` exits `0`.
- [x] 1.4 Per [D4](design.md#d4) and [D1](design.md#d1), register `pre_llm_call` and `post_llm_call` in `kb-shell`'s `__init__.py` and `plugin.yaml`, and update `test_register_registers_the_hooks_plugin_yaml_provides`.
  Add `test_a_later_turn_sees_the_clients_edit` and `test_a_turn_after_an_interrupted_one_pulls`.
  Verify: `uv run pytest -q tests/test_kb_shell.py::test_a_later_turn_sees_the_clients_edit tests/test_kb_shell.py::test_a_turn_after_an_interrupted_one_pulls` exits `0`.

## 2 — the turn's end: what is ahead is merged and pushed, both versions kept

- [x] 2.1 Per [D5](design.md#d5), sync in `kb-shell`'s `on_post_llm_call`; extend `NAMES`. Add `test_a_remote_that_moved_inside_the_turn_is_merged`, `test_a_diverged_box_heals`, `test_a_note_the_shell_commits_is_pushed`
  the control `test_git_hook_alone_keeps_a_shell_commit_local` and `test_a_renamed_folder_merges_cleanly`.
  Verify: `uv run pytest -q tests/test_kb_shell.py::test_a_remote_that_moved_inside_the_turn_is_merged tests/test_kb_shell.py::test_a_diverged_box_heals tests/test_kb_shell.py::test_a_note_the_shell_commits_is_pushed tests/test_kb_shell.py::test_git_hook_alone_keeps_a_shell_commit_local tests/test_kb_shell.py::test_a_renamed_folder_merges_cleanly` exits `0`.
- [x] 2.2 Test [D5](design.md#d5)'s skips: `test_a_closed_branch_is_left_alone`, `test_a_held_lock_is_tried_again`,
  `test_a_remote_out_of_reach_is_tried_again`, `test_a_spent_budget_is_tried_again`, `test_push_off_pushes_nothing`.
  Verify: `uv run pytest -q tests/test_kb_shell.py::test_a_closed_branch_is_left_alone tests/test_kb_shell.py::test_a_held_lock_is_tried_again tests/test_kb_shell.py::test_a_remote_out_of_reach_is_tried_again tests/test_kb_shell.py::test_a_spent_budget_is_tried_again tests/test_kb_shell.py::test_push_off_pushes_nothing` exits `0`.
- [x] 2.3 Per [D6](design.md#d6), keep both versions in `kb-shell/__init__.py`. Add
  `test_the_same_lines_are_kept_twice`, `test_a_name_added_on_both_sides_is_kept_twice`, `test_a_note_the_remote_deleted_is_kept_as_the_copy`.
  Verify: `uv run pytest -q tests/test_kb_shell.py::test_the_same_lines_are_kept_twice tests/test_kb_shell.py::test_a_name_added_on_both_sides_is_kept_twice tests/test_kb_shell.py::test_a_note_the_remote_deleted_is_kept_as_the_copy` exits `0`.
- [x] 2.4 Per [D7](design.md#d7) and [D8](design.md#d8), abort and tell the agent. Add `test_a_file_in_the_way_aborts_and_tells_each_session_once`, `test_a_note_the_box_deleted_aborts`,
  `test_an_ignored_copy_aborts_and_leaves_no_file`, `test_a_failed_merge_commit_aborts`, `test_a_merge_left_in_progress_tells_the_agent`.
  Verify: `uv run pytest -q tests/test_kb_shell.py::test_a_file_in_the_way_aborts_and_tells_each_session_once tests/test_kb_shell.py::test_a_note_the_box_deleted_aborts tests/test_kb_shell.py::test_an_ignored_copy_aborts_and_leaves_no_file tests/test_kb_shell.py::test_a_failed_merge_commit_aborts tests/test_kb_shell.py::test_a_merge_left_in_progress_tells_the_agent` exits `0`.
- [x] 2.5 Per [D1](design.md#d1), make `kb-shell`'s `plugin.yaml` description and module docstring say both jobs, the
  word `merges` among them.
  Verify: `grep -q 'merges' blueprints/base/plugins/kb-shell/plugin.yaml` exits `0`.

## 3 — the stop's drain time

- [x] 3.1 Per [D9](design.md#d9), set the drain time in `runtimes/hermes.yaml`; in `tests/test_templates.py` add its
  `box.container.j2` needle, extend `stop_gaps`, and add `test_stop_gap_check_names_a_drain_too_close_to_the_grace`.
  Verify: `uv run pytest -q tests/test_templates.py::test_stop_gap_check_names_a_drain_too_close_to_the_grace tests/test_templates.py::test_the_stop_times_are_in_order_and_ten_seconds_apart` exits `0`.
- [x] 3.2 Add the line of [D9](design.md#d9) to the manifest excerpt of `docs/architecture.md`.
  Verify: `grep -q 'HERMES_RESTART_DRAIN_TIMEOUT: "30"' docs/architecture.md` exits `0`.

## 4 — the words, the documents, the upgrade note and the version 0.5.4

- [x] 4.1 Per [D10](design.md#d10), replace the KB paragraph of `blueprints/base/SOUL.md` and
  `examples/box/blueprint/SOUL.md`, and extend `SOUL_WORDS` in `tests/test_blueprint.py`.
  Verify: `uv run pytest -q tests/test_blueprint.py` exits `0`, and `grep -q 'note down' examples/box/blueprint/SOUL.md` exits `0`.
- [x] 4.2 Per [D11](design.md#d11) and brief 14, rewrite `docs/kb.md`'s opening and edit-conflict sentence; step 1 adds the
  KB repo's `.gitignore` holding `.obsidian/`; the client sets **Auto commit-and-sync interval** to 5 minutes.
  Verify: `grep -q 'Auto commit-and-sync interval' docs/kb.md` exits `0`, and `grep -q '[.]obsidian/' docs/kb.md` exits `0`.
- [x] 4.3 Per [D11](design.md#d11), say in `README.md` what a stop does with an answer and Hermes's shutting-down
  notice, and in `docs/architecture.md`'s KB bullet when `kb-shell` pulls and merges.
  Verify: `grep -q 'up to 30 s' README.md` exits `0`, and `grep -q 'kb-shell' docs/architecture.md` exits `0`.
- [x] 4.4 Per [D11](design.md#d11), write the `### Upgrade` paragraph under `## [Unreleased]` of `CHANGELOG.md`, and
  in `AGENTS.md` under *How a change is cut here* the rule of brief 13, naming the `### Upgrade` paragraph.
  Verify: `grep -q '^### Upgrade' CHANGELOG.md` exits `0`, and `grep -q '### Upgrade' AGENTS.md` exits `0`.
- [x] 4.5 Set `0.5.4` in `galaxy.yml`, `v0.5.4` in `examples/box/requirements.yml` and in `docs/host.md`'s bootstrap
  URL.
  Verify: `grep -q 'agent-iac/v0.5.4/contrib/bootstrap-pi.sh' docs/host.md` exits `0`, and `grep -q '^version: 0.5.4$' galaxy.yml` exits `0`, and `grep -q 'version: v0.5.4' examples/box/requirements.yml` exits `0`.

## 5 — the client's vault holds the clone, so its settings lie outside the repository

- [x] 5.1 Per [D12](design.md#d12), in `docs/kb.md` take out of section 1's step 1 the `.gitignore` sentence task 4.2
  added; in section 2 the client clones into a vault folder, opens that folder as the vault, and sets
  **Repository folder within the vault**; a paragraph after the steps says why.
  Verify: `grep -q 'Repository folder' docs/kb.md` exits `0`, and `grep -q '[.]obsidian/' docs/kb.md` exits `0`, and `grep -q 'gitignore' docs/kb.md` exits `1`.
- [x] 5.2 Per [D12](design.md#d12) and [D11](design.md#d11), add to the `### Upgrade` paragraph of `CHANGELOG.md` the
  move for a client whose vault is the clone itself.
  Verify: `grep -q 'Repository folder' CHANGELOG.md` exits `0`.
