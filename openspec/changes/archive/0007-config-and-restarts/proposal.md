---
bump: patch
version: v0.5.2
debt: [0005-R5]
---

# Config and restarts

A second `apply` changes nothing, a restart during an answer does not leave the chat stuck, and a migrated box runs on its blueprint at once.

Reading map: [design](design.md) holds the decisions, the test cost and the order of the stop times; [tasks](tasks.md) holds the phases: the sync, the stop, the restore, the documents.

## Why

Hermes rewrites `config.yaml` on its own: on v1.0.5 it adds `_config_version` and `voice` at the start and `onboarding` at the first chat. The sync compares every staged file with the live one, so each `apply` after that copies the blueprint's file back and restarts the box.

A stop is cut short from inside the image: its s6 gives the gateway 3 s, then kills all 3 s later, and Podman's 10 s never comes into it. A stop during an answer ends in exit 137, and the chat answers only "paused … send /discard".

`restore` runs no blueprint sync, so a migrated box keeps the old install's `config.yaml` and `SOUL.md` until the next `apply`. Its `always:` removes the env first, so a failed removal leaves the box stopped and the zip on it: card 0005-R5.

## What Changes

- The sync compares `config.yaml` with the copy it wrote last, `.config.yaml.blueprint` in the volume, and every other file with the live file as today. A setting the agent saves survives `apply` until the blueprint's `config.yaml` changes; that replaces the file whole.
- The manifest's `environment` gains `S6_SERVICES_GRACETIME`; the quadlet gains `StopTimeout` and `TimeoutStopSec`. A test holds the order of the three.
- `restore` removes the copy before the import and runs the box's sync after it, before the start. It reads the volume's path on every restore.
- The removal of the zip is the first task of `restore`'s `always:`.
- `docs/host.md`, `docs/kb.md`, `docs/architecture.md`, `README.md` and `examples/box/RESTORE.md` say what a saved setting and a migration now do. The collection is `0.5.2`, and the example pins it.

Per requirement:

- MODIFIED `The agent runs rootless as a systemd user service`: the blueprint's `config.yaml` is compared with its last-synced copy, and a stop leaves the agent time to finish.
- MODIFIED `Restore is one step`: the copy is removed before the import, the sync runs after it, and the zip on the box is removed first.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `box-apply`: the sync of `config.yaml` and the stop times.
- `box-backup`: the blueprint after an import, and the clean-up order of `restore`.

## Impact

- `roles/box/templates/box-blueprint-sync.sh.j2`, `roles/box/templates/box.container.j2`, `runtimes/hermes.yaml`, `playbooks/restore.yml`.
- `tests/test_templates.py`, `tests/test_plays.py`.
- `docs/host.md`, `docs/kb.md`, `docs/architecture.md`, `README.md`, `examples/box/RESTORE.md`, `galaxy.yml`, `examples/box/requirements.yml`.
- A box applied once on 0.5.2 restarts once: the quadlet changes, and the copy is new.
- A box saves in `config.yaml` what the blueprint no longer overwrites: a deployment that relied on the overwrite to undo a setting edits its blueprint instead.

## Not in this change

- The notes written by the shell, the skill, and the documents' other gaps: the third patch
- A host that is also a Tailscale exit node: a later version
- A stop that waits for the agent's answer to end: Hermes interrupts it, and the chat goes on at the next message
- A merge of the blueprint's `config.yaml` with the live one
