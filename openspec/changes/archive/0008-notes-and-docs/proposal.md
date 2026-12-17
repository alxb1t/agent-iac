---
bump: patch
version: v0.5.3
after: [0007-config-and-restarts]
debt: [0000-U1]
---

# Notes and docs

Every note the agent writes reaches the knowledge base's remote, the agent knows how to keep it, and the documents no longer leave a step without an answer.

Reading map: [design](design.md) holds the decisions, the test cost and the shape of the new plugin; [tasks](tasks.md) holds the phases: the shell's notes, the skill and the soul, the bootstrap, the documents.

## Why

The `git-hook` plugin finds the repository from a tool's `path`, `file_path` or `workdir`. A `terminal` or `execute_code` call that writes a note by a redirect names none of them, and the process's own folder is the state folder, not the KB. Run on v1.0.5, a redirect, a `cd` then a redirect, an append and a call with another `workdir` all stayed unpushed; `write_file` was pushed.

Both `SOUL.md` files say to keep the KB with the `llm-wiki` skill, and nothing enables it: the image ships the skill as optional since v1.0. The default model put a note in its memory and said "Saved".

The bootstrap runs `apt-get update` under `set -eu`; on a network whose IPv6 route is dead it ends with apt's message alone, and `docs/host.md` names no network precondition and fetches the bootstrap of `v0.4.0`. The KB's history ruleset needs a paid plan for a private repository, and `docs/kb.md` offers no other step. Card 0000-U1: `AGENTS.md`, `galaxy.yml` and `.gitignore` still name the run folder of before.

## What Changes

- The base blueprint gains the plugin `kb-shell`, enabled after `git-hook`: around each `terminal` and `execute_code` call it hands git-hook's own hooks the KB's path as the `workdir`. It fails open, and it does nothing without git-hook or `GIT_HOOK_ROOTS`.
- The base `config.yaml` gains `skills.external_dirs` with the image's `llm-wiki`. Both `SOUL.md` files say a note is a Markdown file under the KB's path, written there before the agent says it is saved.
- The bootstrap runs each apt step through one function: once as today, once more over IPv4, then stops with a line naming the network. Nothing is written to apt's configuration.
- `docs/host.md` § 4 names the network precondition and fetches the bootstrap of `v0.5.3`; a test holds that version equal to `galaxy.yml`'s. `docs/kb.md` lists `kb-shell` and the skill's path among what a deployment's `config.yaml` keeps, and gives the free plan a step of its own: a clone on the operator's machine and a weekly `git pull --ff-only`.
- `AGENTS.md` names `.factory/local/`; the old run folder leaves `galaxy.yml` and `.gitignore`. The collection is `0.5.3`, and the example pins it.

Per requirement:

- ADDED `The agent's shell notes reach the sync plugin`: the `kb-shell` plugin and its fail-open rule.
- ADDED `The agent is told where a note goes`: the skill's path in `config.yaml` and the words of both `SOUL.md` files.
- ADDED `A failed package step is tried once more over IPv4`: the bootstrap's retry and its stop line.
- ADDED `The host checklist fetches the bootstrap of the collection's version`: `docs/host.md` and `galaxy.yml` agree.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `box-knowledge-base`: the shell's notes, the skill and the soul.
- `pi-bootstrap`: the retry over IPv4, and the checklist's version.

## Impact

- `blueprints/base/plugins/kb-shell/` (new), `blueprints/base/config.yaml`, `blueprints/base/SOUL.md`, `examples/box/blueprint/SOUL.md`, `contrib/bootstrap-pi.sh`.
- `tests/test_kb_shell.py` (new), `tests/test_blueprint.py` (new), `tests/test_bootstrap.py`.
- `docs/host.md`, `docs/kb.md`, `AGENTS.md`, `galaxy.yml`, `.gitignore`, `examples/box/requirements.yml`.
- The first `apply` on 0.5.3 restarts the box once: the blueprint's `config.yaml` changes, so the sync replaces the live file whole, and a setting the agent saved in it is lost.
- A deployment's own blueprint must add `kb-shell` and the skill's path to its `config.yaml`, or it keeps today's behaviour.
- Card 0000-U1 is paid; the release deletes its file.

## Not in this change

- A note written by a process still running after the turn ended: it is pushed with the next turn that uses the shell or that file
- An edit of the vendored `git-hook`
- The example's image tag
- A host that is also a Tailscale exit node: a later version
