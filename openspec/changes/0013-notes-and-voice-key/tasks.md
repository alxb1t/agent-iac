# Notes and voice key — tasks

The optional secret, then the client's script, then the base's voice setting with its documents and the version.

## Progress

- [x] 1 — the optional secret in the manifest and the env file · moderate
- [x] 2 — the vault's app.json and its tests · moderate
- [x] 3 — the base's voice auth, the documents, the upgrade note, card 0012·R1 and the version 0.5.8 · moderate
- [x] 4 — the billing a refused call goes on to, and its opt-out · moderate

## 1 — the optional secret in the manifest and the env file

- [x] 1.1 Add `optional_env` to `plugins/module_utils/box_schema.py` per [D3](design.md#d3).
  Verify: `grep -q 'optional_env' plugins/module_utils/box_schema.py` exits `0`.
- [x] 1.2 Set `optional_env: [VOICE_TOOLS_OPENAI_KEY]` after `env` in `runtimes/hermes.yaml`, per [D5](design.md#d5).
  Verify: `grep -q 'VOICE_TOOLS_OPENAI_KEY' runtimes/hermes.yaml` exits `0`.
- [x] 1.3 In `tests/test_box_schema.py`, add the tests the [Tests](design.md#tests) table names, and assert the
  Hermes `optional_env` in `test_hermes_manifest_is_valid`.
  Verify: `uv run pytest -q tests/test_box_schema.py::test_a_name_in_both_env_lists_is_refused` exits `0`, and `uv run pytest -q tests/test_box_schema.py` exits `0`.
- [x] 1.4 Write the optional names in `roles/box/templates/env.j2` per [D4](design.md#d4).
  Verify: `grep -q 'manifest.optional_env' roles/box/templates/env.j2` exits `0`.
- [x] 1.5 In `test_env_file_holds_the_manifest_env_and_nothing_else` of `tests/test_templates.py`, compare the whole
  file without the key, then with the Hermes key of [D3](design.md#d3) and an unlisted secret: the key's line comes last.
  Verify: `grep -q 'VOICE_TOOLS_OPENAI_KEY' tests/test_templates.py` exits `0`, and `uv run pytest -q tests/test_templates.py` exits `0`.

## 2 — the vault's app.json and its tests

- [x] 2.1 In `contrib/setup-obsidian.sh`, write `app.json` per [D1](design.md#d1), and print the by-hand line per
  [D2](design.md#d2) where the file is left.
  Verify: `grep -q 'newFileLocation' contrib/setup-obsidian.sh` exits `0`, and `sh -n contrib/setup-obsidian.sh` exits `0`.
- [x] 2.2 In `tests/test_obsidian_setup.py`, add `tr` to the `mac` fixture's system tools, hold `app.json` in the
  first-run test per [D1](design.md#d1), and a client's own `app.json` and its printed line in the second-run test.
  Verify: `grep -q 'newFileLocation' tests/test_obsidian_setup.py` exits `0`.
- [x] 2.3 Add `test_an_app_json_that_holds_no_setting_is_written_over` to `tests/test_obsidian_setup.py`, over `{}`
  with and without whitespace.
  Verify: `uv run pytest -q tests/test_obsidian_setup.py::test_an_app_json_that_holds_no_setting_is_written_over` exits `0`, and `uv run pytest -q tests/test_obsidian_setup.py` exits `0`.

## 3 — the base's voice auth, the documents, the upgrade note, card 0012·R1 and the version 0.5.8

- [x] 3.1 Set `auth: auto` and the comment in `blueprints/base/config.yaml` per [D6](design.md#d6).
  Verify: `grep -q 'auth: auto' blueprints/base/config.yaml` exits `0`.
- [x] 3.2 In `tests/test_blueprint.py`, expect `auto` in `voice_faults` and its twin's cases, and rename the test
  as the [Tests](design.md#tests) table says.
  Verify: `uv run pytest -q tests/test_blueprint.py::test_the_base_config_turns_on_a_voice_call_that_tries_the_sign_in_first` exits `0`, and `uv run pytest -q tests/test_blueprint.py` exits `0`.
- [x] 3.3 Rewrite `docs/host.md` section 6 step 5 per [D7](design.md#d7), so it no longer says "sign-in alone".
  Verify: `grep -q 'VOICE_TOOLS_OPENAI_KEY' docs/host.md` exits `0`, and `git grep -c -F 'sign-in alone' -- docs/host.md` prints nothing.
- [x] 3.4 Change `docs/kb.md` section 2 per [D7](design.md#d7): the new step names the setting for new attachments,
  and the label **Default location for new notes** stays on one line.
  Verify: `grep -q 'attachments' docs/kb.md` exits `0`.
- [x] 3.5 Turn "eight" into "nine" in `docs/architecture.md` and `AGENTS.md`; the sample there gains `optional_env:`,
  per [D7](design.md#d7).
  Verify: `git grep -c -E 'eight.field' -- AGENTS.md docs/architecture.md` prints nothing, and `grep -q 'optional_env:' docs/architecture.md` exits `0`.
- [x] 3.6 Write the `### Upgrade` paragraph of [D8](design.md#d8) under `## [Unreleased]` in `CHANGELOG.md`.
  Verify: `grep -c '^### Upgrade' CHANGELOG.md` prints `4`.
- [x] 3.7 Correct `openspec/changes/archive/0012-voice-live/design.md` per [D9](design.md#d9).
  Verify: `git grep -c -E 'code changes|test_box_config' -- openspec/changes/archive/0012-voice-live/design.md` prints nothing.
- [x] 3.8 Set `0.5.8` in `galaxy.yml`, `pyproject.toml`, `examples/box/requirements.yml` and the URLs of
  `docs/host.md` and `docs/kb.md`.
  Verify: `grep -q '^version: 0.5.8$' galaxy.yml` exits `0`, and `grep -q '^version = "0.5.8"$' pyproject.toml` exits `0`, and `grep -q 'version: v0.5.8' examples/box/requirements.yml` exits `0`, and `grep -q 'agent-iac/v0.5.8/contrib/bootstrap-pi.sh' docs/host.md` exits `0`, and `grep -q 'agent-iac/v0.5.8/contrib/setup-obsidian.sh' docs/kb.md` exits `0`.
- [x] 3.9 Run `uv lock`, which writes the version of `pyproject.toml` into `uv.lock`.
  Verify: `grep -q 'version = "0.5.8"' uv.lock` exits `0`.

## 4 — the billing a refused call goes on to, and its opt-out

- [x] 4.1 In `docs/host.md` section 6 step 5, add the bullet of [D7](design.md#d7) on the Nous account and any OpenAI
  key the box holds, and the opt-out.
  Verify: `grep -q 'gpt_live.auth: subscription' docs/host.md` exits `0`.
- [x] 4.2 In the `### Upgrade` paragraph under `## [Unreleased]` of `CHANGELOG.md`, add the sentence of
  [D8](design.md#d8) on that billing and the opt-out.
  Verify: `grep -q 'gpt_live.auth: subscription' CHANGELOG.md` exits `0`.
