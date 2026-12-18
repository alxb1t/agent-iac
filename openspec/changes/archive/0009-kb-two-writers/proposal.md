---
bump: patch
version: v0.5.4
debt: [0008-S4, 0008-S5]
---

# Kb two writers

The box's knowledge base keeps syncing when the client writes to it too, a stop lets an answer end, and "note down" and "remember" reach the KB.

Reading map: [design](design.md) what `kb-shell` does and why, [tasks](tasks.md) the pull, the merge, the stop, the
words.

## Why

A KB the client edits in Obsidian diverges: the box pulls once a session, never before a write, and a refused push
stays local for good. A stop cuts an answer at once, and "please note down" went to the agent's memory, not the KB.

## What Changes

- `kb-shell` pulls once a turn, before a write too, and merges and pushes at the turn's end. `git-hook` is untouched.
- A note changed on both sides is kept twice; a merge that cannot be finished is aborted and the agent told.
- Cards 0008-S4 and 0008-S5 are paid.
- The manifest gives an answer 30 s inside a stop.
- Both `SOUL.md` files, the documents, an `### Upgrade` note and version `0.5.4`.

Requirements touched:

- ADDED *The knowledge base is pulled once a turn* (`box-knowledge-base`).
- ADDED *What a turn leaves ahead is merged and pushed* (`box-knowledge-base`).
- ADDED *A note changed on both sides is kept twice* (`box-knowledge-base`).
- ADDED *A merge that cannot be finished is told to the agent* (`box-knowledge-base`).
- MODIFIED *The agent's shell notes reach the sync plugin*: a missing name of `git-hook`, and a failed lookup tried
  again.
- MODIFIED *The agent is told where a note goes*: the asking words, and the memory tool.
- MODIFIED *The agent runs rootless as a systemd user service* (`box-apply`): the drain time.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `box-knowledge-base`: the sync with a remote the client pushes to too, and where a note goes.
- `box-apply`: an answer in progress inside a stop.

## Impact

- `blueprints/base/plugins/kb-shell/`, `blueprints/base/SOUL.md`, `examples/box/blueprint/SOUL.md`,
  `runtimes/hermes.yaml`.
- `tests/test_kb_shell.py`, `tests/test_templates.py`, `tests/test_blueprint.py`.
- `docs/kb.md`, `docs/architecture.md`, `README.md`, `docs/host.md`, `CHANGELOG.md`, `AGENTS.md`, `galaxy.yml`,
  `examples/box/requirements.yml`.
- The first `apply` on `0.5.4` restarts the box.

## Not in this change

- An edit of the vendored `git-hook`, a move of its pin, or a change sent to its upstream
- Cards 0008-S2, 0008-S6 and 0008-S7: the paydown version
- The box refusing to write under `.obsidian/`: a security design of a later version
- A setting in a deployment's own `config.yaml`
- The words of Hermes's own shutting-down notice
- A host that is also a Tailscale exit node: a later version
