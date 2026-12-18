---
bump: patch
version: v0.5.6
after: [0010-kb-history]
debt: [0007·R2, 0008·S4, 0008·S5, 0009·S7]
---

# Model and client

A deployment names its model in a blueprint file merged over the base, a model and a login saved on the box survive a blueprint change, and a script sets up the client's Obsidian.

Reading map: [design](design.md) holds the merge rule, the model-block rule and the script, [tasks](tasks.md) the phases.

## Why

A deployment's `blueprint/config.yaml` replaces the base file whole, so naming a model means copying the base's
plugins and skills too. A change of that file also drops the model and the login the person saved on the box, and the
client sets up Obsidian by hand.

## What Changes

- **ADDED** *A deployment's config.yaml is merged over the base*: a mapping key by key, a list or a plain value whole.
- **ADDED** *A saved model block outlives a blueprint change*: kept unless the blueprint's own `model` block changed.
- **MODIFIED** *The agent runs rootless as a systemd user service*: a changed blueprint `config.yaml` keeps the saved
  `model` block, and the deployment's file is merged.
- **MODIFIED** *Restore is one step*: the restore chooses what the sync writes, as `apply` does.
- **ADDED** *A script sets up the client's vault*: `contrib/setup-obsidian.sh`, with a pinned Git plugin.
- The example names a model and Hermes `v1.0.7`; the documents, the upgrade note and the version `0.5.6` follow.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `box-apply`: the merged config and the saved `model` block.
- `box-backup`: the restore keeps the saved `model` block.
- `box-knowledge-base`: the client's vault script.

## Impact

- Code: `plugins/module_utils/box_config.py` and `plugins/filter/box_config.py` (new), `roles/box/tasks/box.yml`,
  `roles/box/tasks/model.yml` (new), `roles/box/templates/box-blueprint-sync.sh.j2`, `playbooks/restore.yml`,
  `contrib/setup-obsidian.sh` (new), `blueprints/base/config.yaml`.
- Tests: `tests/test_box_config.py` and `tests/test_obsidian_setup.py` (new), `tests/test_plays.py`,
  `tests/test_templates.py`.
- Example: `examples/box/blueprint/config.yaml` (new), `examples/box/box.yaml`, `examples/box/requirements.yml`.
- Documents: `docs/kb.md`, `docs/architecture.md`, `docs/host.md`, `README.md`, `AGENTS.md`, `CHANGELOG.md`.
- Version: `galaxy.yml`.
- Data: the first `apply` on `0.5.6` replaces `config.yaml` once on every box and restarts it.
- No new package on the host or in the gate.

## Not in this change

- A `model` key in `box.yaml`
- A merge of any saved key but `model`: the blueprint still owns the rest
- A way to take a base key out of a deployment's config
- A YAML parser on the host, or any use of the image's Python
- Installing Obsidian or git; a script for Windows or Linux; a git client on the iPhone
- Updates of Hermes by themselves (F17): the version after v1
- Any change to the sync plugins or the vendored `git-hook`
- The paydown of the debt: after the final run
