---
bump: patch
version: v0.5.8
debt: [0012·R1]
---

# Notes and voice key

The script's vault puts a new note inside the KB clone, and a voice call refused on the ChatGPT sign-in goes on to an OpenAI API key a deployment may set.

Reading map: [design](design.md) holds the choices and the test cost, [tasks](tasks.md) the phases.

## Why

- A note made the default way lands in the vault's root, which is in no repository.
- The base sets the voice call to the ChatGPT sign-in alone, so a refused sign-in ends the call.
- Every secret name of the manifest's `env` is required, so a runtime cannot take an optional one.

## What Changes

- `contrib/setup-obsidian.sh` writes `.obsidian/app.json`: a new note goes in the clone, an attachment beside its note.
- The manifest gains `optional_env`, and the env file holds each of its names the secrets hold.
- The base `config.yaml` sets `voice.gpt_live.auth: auto`.
- The documents and the `### Upgrade` paragraph follow, card 0012·R1 is paid, and the collection is `0.5.8`.

Requirements the delta touches:

- **A script sets up the client's vault** (modified, `box-knowledge-base`): it also writes `app.json`.
- **A runtime manifest holds eight fields** (removed, `box-contracts`): replaced by the nine fields.
- **A runtime manifest holds nine fields** (added, `box-contracts`): `optional_env` joins them.
- **Secrets are read only from the encrypted file** (modified, `box-contracts`): an optional name is not required.
- **The base turns on a voice call on the ChatGPT sign-in alone** (removed, `box-voice`): the base sets `auto`.
- **The base turns on a voice call that tries the ChatGPT sign-in first** (added, `box-voice`).

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `box-knowledge-base`: the client's script.
- `box-contracts`: the manifest and the secrets.
- `box-voice`: the voice call's `auth`.

## Impact

- Code: `plugins/module_utils/box_schema.py`, `roles/box/templates/env.j2`, `runtimes/hermes.yaml`, `contrib/setup-obsidian.sh`, `blueprints/base/config.yaml`.
- Tests: `tests/test_box_schema.py`, `tests/test_templates.py`, `tests/test_obsidian_setup.py`, `tests/test_blueprint.py`.
- Documents: `docs/host.md`, `docs/kb.md`, `docs/architecture.md`, `AGENTS.md`, `CHANGELOG.md`, `openspec/changes/archive/0012-voice-live/design.md`.
- Version: `galaxy.yml`, `pyproject.toml`, `uv.lock`, `examples/box/requirements.yml`.
- Data: the first `apply` on `0.5.8` replaces a box's `config.yaml` once and restarts it, unless its deployment sets `voice.gpt_live.auth`.
- Money: a box that holds an OpenAI API key, or a signed-in Nous account, can be billed for a call.

## Not in this change

- Proving the sign-in's call on a paid ChatGPT plan: the operator checks it on the first client's box
- `OPENAI_API_KEY`, or any other optional name
- An optional host secret, or an optional `box.yaml` key
- Card 0000·U1 and the rest of the debt pool: after the final run
- A Desktop "Screen" (F19): after v1
- Any change to the Git plugin's pin or its settings
