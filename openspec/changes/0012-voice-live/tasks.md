# Voice live — tasks

The blueprint and its tests first, then the documents and the version.

## Progress

- [x] 1 — the base voice block, both souls' voice paragraph and their tests · moderate
- [ ] 2 — the documents, the upgrade note and the version 0.5.7 · moderate

## 1 — the base voice block, both souls' voice paragraph and their tests

- [x] 1.1 Append the block of [D1](design.md#d1) to `blueprints/base/config.yaml`, with no other `voice`, `stt` or `tts` key.
  Verify: `grep -q 'voice_chat_mode: gpt-live' blueprints/base/config.yaml` exits `0`, and `grep -q 'auth: subscription' blueprints/base/config.yaml` exits `0`.
- [x] 1.2 Append the paragraph of [D4](design.md#d4) to `blueprints/base/SOUL.md`.
  Verify: `grep -q 'voice message' blueprints/base/SOUL.md` exits `0`.
- [x] 1.3 Append the paragraph of [D4](design.md#d4) to `examples/box/blueprint/SOUL.md`.
  Verify: `grep -q 'voice message' examples/box/blueprint/SOUL.md` exits `0`.
- [x] 1.4 Add to `tests/test_blueprint.py` what [D6](design.md#d6) and [Tests](design.md#tests) name, and say in its module docstring that it holds the voice setup.
  Verify: `grep -q 'test_each_soul_says_how_to_take_a_voice_message' tests/test_blueprint.py` exits `0`, and `uv run pytest -q tests/test_blueprint.py` exits `0`.

## 2 — the documents, the upgrade note and the version 0.5.7

- [ ] 2.1 Add to `docs/host.md` section 6 the step of [D8](design.md#d8).
  Verify: `grep -q 'gpt-live' docs/host.md` exits `0`, and `grep -q 'voice_chat_mode: chained' docs/host.md` exits `0`.
- [ ] 2.2 Name the voice paragraph beside the KB paragraph in `docs/kb.md`, per [D9](design.md#d9).
  Verify: `grep -q 'voice' docs/kb.md` exits `0`.
- [ ] 2.3 Give `## [Unreleased]` of `CHANGELOG.md` the `### Upgrade` paragraph of [D10](design.md#d10).
  Verify: `grep -c '^### Upgrade$' CHANGELOG.md` prints `3`, and `grep -q 'voice paragraph' CHANGELOG.md` exits `0`.
- [ ] 2.4 Set `0.5.7` in `galaxy.yml`, and `v0.5.7` in `examples/box/requirements.yml` and in the URLs of `docs/host.md` and `docs/kb.md`.
  Verify: `grep -q '^version: 0.5.7$' galaxy.yml` exits `0`, and `grep -q 'version: v0.5.7' examples/box/requirements.yml` exits `0`, and `grep -q 'agent-iac/v0.5.7/contrib/bootstrap-pi.sh' docs/host.md` exits `0`, and `grep -q 'agent-iac/v0.5.7/contrib/setup-obsidian.sh' docs/kb.md` exits `0`.
- [ ] 2.5 Set `version = "0.5.7"` in `pyproject.toml`.
  Verify: `grep -q '^version = "0.5.7"$' pyproject.toml` exits `0`.
- [ ] 2.6 Run `uv lock --offline` to rewrite `uv.lock` from `pyproject.toml`.
  Verify: `grep -q 'version = "0.5.7"' uv.lock` exits `0`.
