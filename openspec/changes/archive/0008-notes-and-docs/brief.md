# the notes and the docs · a patch · hard · 2026-12-17

**Every note the agent writes reaches the knowledge base's remote, the agent knows how to keep it, and the documents no longer leave a step without an answer.**

At 63ca998, 2026-12-17.

## Facts

- The sync plugin finds the repository from a tool's `path`, `file_path` or `workdir`, and for a shell call with none of them from the process's own folder (`blueprints/base/plugins/git-hook/sync.py:269-296` at `63ca998`)
- Its hooks `on_pre_tool_call` and `on_post_tool_call` take the tool's name, its arguments and the session; the commit and the push come at the turn's end, from what they recorded (`blueprints/base/plugins/git-hook/sync.py:879-967`, `blueprints/base/plugins/git-hook/sync.py:1068-1086` at `63ca998`)
- It refuses to stage a file whose name looks like a secret (`blueprints/base/plugins/git-hook/sync.py:770-787` at `63ca998`)
- The plugin is vendored unmodified from one commit, and a test holds every file's hash (`tests/test_vendored.py:9-16`, `openspec/specs/box-knowledge-base/spec.md:60-72` at `63ca998`)
- The base `SOUL.md` and the example's both say to keep the KB with the `llm-wiki` skill, and nothing enables it (`blueprints/base/SOUL.md:5-6`, `examples/box/blueprint/SOUL.md:5-6`, `blueprints/base/config.yaml:1-7` at `63ca998`)
- A deployment's `config.yaml` or `SOUL.md` replaces the base file whole, and the document lists what to keep in it (`docs/kb.md:16-17` at `63ca998`)
- The bootstrap runs `apt-get update` twice under `set -eu`, and a failure ends it with apt's message alone (`contrib/bootstrap-pi.sh:42-45`, `contrib/bootstrap-pi.sh:63-64` at `63ca998`)
- Section 4 of the host checklist fetches the bootstrap of v0.4.0 and names no network precondition (`docs/host.md:77-87` at `63ca998`)
- The KB's history is protected by a ruleset that a private repository gets only on a paid GitHub plan, and no other step is offered (`docs/kb.md:25-29` at `63ca998`)
- Three root files still name the run folder of before, as card 0000-U1 says: `AGENTS.md` line 28, `galaxy.yml` line 20 and `.gitignore` line 2 (`.factory/debt/0000-U1.md:1-15` at `63ca998`)

## Decisions

| # | decision | the reason that settled it |
|---|---|---|
| 1 | the base blueprint gains a small plugin of its own, `kb-shell`, enabled in the base `config.yaml` after `git-hook`. Around each `terminal` and `execute_code` call it calls git-hook's own `on_pre_tool_call` and `on_post_tool_call` with `GIT_HOOK_ROOTS` as the `workdir`. git-hook then pulls, records, commits and pushes as for any other tool | Mine, recommended. Run on v1.0.5's real gateway with a fake Telegram and model: with git-hook alone, a redirect, a `cd` then a redirect, an append and a call with another `workdir` all stayed unpushed, while `write_file` was pushed; with `kb-shell` all five were on the remote and the tree was clean. Rejected: a working folder set to the KB (the image's gateway service always runs in the state folder, the manifest's `blueprint_mount`; tried, no effect); an edit of git-hook (vendored unmodified; its newest commit does not fix this); a timer on the host (commits half a turn, and loses the secret filter) |
| 2 | `kb-shell` finds git-hook among the loaded modules, by `hermes_plugins.` and `git_hook.sync`. Without git-hook, or without `GIT_HOOK_ROOTS`, it does nothing and says so once in the log; an error in it never fails the agent's tool call | Mine, recommended. Hermes refuses a tool call whose hook raised, so a sync helper must fail open, as git-hook does |
| 3 | its tests run git-hook's real `sync.py` against a local repository and a bare remote: a file written with no `path` is pushed with `kb-shell`, and is not without it; a secret-looking name is not pushed; with git-hook absent the call passes | Mine, recommended. The control is what shows the test can fail |
| 4 | the base `config.yaml` gains `skills.external_dirs` with the image's own `optional-skills/research/llm-wiki`, as an absolute path in the container: the image installs Hermes in opt/hermes under the root | Mine, recommended. Since v1.0 the image ships the skill as optional; on v1.0.5 this path enables that one skill, while its parent folder enables thirteen. A path that does not exist is ignored (checked on v1.0.5 and v1.0.6), so an older image, which has the skill built in, is expected to start the same |
| 5 | both `SOUL.md` files say in plain words: a note, or anything the person asks to be kept, is a Markdown file under the KB's path, the one the file names today, written there before the agent says it is saved, not only in its memory; `llm-wiki` says how the KB is ordered; the commit and the push happen by themselves | Mine, recommended. The default model put the note in its memory and said "Saved"; a skill's name alone does not say where a note goes. What a model then does is seen only on a real box |
| 6 | `docs/kb.md` lists `kb-shell` and the skill's path beside `git-hook` as what a deployment's own `config.yaml` must keep | Mine, recommended. Such a file replaces the base one whole |
| 7 | the bootstrap does each apt step, update and install, through one function: as today first; on a failure once more with `-o Acquire::ForceIPv4=true`; on a second failure it stops with a line saying the Pi cannot reach the package servers, that the network or its DNS is the likely cause, and that the same command is safe to run again. Nothing is written to apt's configuration | Mine, recommended. Forcing IPv4 is what let the failed run through; a setting left on the host would outlive the fault |
| 8 | `docs/host.md` § 4 names the precondition, a network with a working DNS and IPv4 to the internet, and what the script does when it is missing | Mine, recommended |
| 9 | the bootstrap's URL in `docs/host.md` is `v0.5.3`, and a test holds it equal to the version in `galaxy.yml` | Mine, recommended. A bump by hand was forgotten once; the test makes the next one fail the gate |
| 10 | `docs/kb.md` § 1 step 3 gives the free plan its own step: the operator keeps a second clone on their own machine and runs `git pull --ff-only` in it, weekly. It says what that gives: a rewritten history is refused, which is the alarm, and the clone still holds the old one; and what it does not: nothing stops the rewrite on GitHub, and a note pushed since the last pull can be lost | Mine, recommended. The box's key can rewrite the remote but not a clone elsewhere; the nightly archive holds the KB's files without their history |
| 11 | card 0000-U1 is paid: `AGENTS.md` names `.factory/local/`, and the `.minions` lines leave `galaxy.yml` and `.gitignore` | its trigger: this version opens `galaxy.yml`; no checkout writes the old folder |
| 12 | the version is `0.5.3`, and the example pins it | the person's word: three patches, this is the third |

## Dependencies

None.

## Phases

1  the shell's notes reach git-hook · moderate
2  the skill and the words of `SOUL.md` · moderate
3  the bootstrap on a poor network · moderate
4  the documents, the card and the version 0.5.3 · moderate

## Not in this

- A note written by a process still running after the turn ended: it is pushed with the next turn that uses the shell or that file
- An edit of the vendored `git-hook`
- The example's image tag
- A host that is also a Tailscale exit node: a later version

## For the cut

1. **notes-and-docs** · patch · after: 0007-config-and-restarts · debt: [0000-U1] · decide: recommended
   - models: build claude-sonnet-5-5 high · converge claude-sonnet-5-5 high · release claude-sonnet-5-5 medium · cut claude-sonnet-5-5 high · conformance claude/claude-sonnet-5-5 high · adversarial claude/claude-fable-5-2 high · fix claude/claude-sonnet-5-5 medium
   - **Acceptance:** `make gate`; `uv run pytest -q tests/test_vendored.py tests/test_bootstrap.py tests/test_templates.py`; `grep -q 'kb-shell' blueprints/base/config.yaml`; `grep -q 'optional-skills/research/llm-wiki' blueprints/base/config.yaml`; `grep -q 'Acquire::ForceIPv4=true' contrib/bootstrap-pi.sh`; `grep -q 'agent-iac/v0.5.3/contrib/bootstrap-pi.sh' docs/host.md`; `! grep -q '[.]minions' AGENTS.md galaxy.yml .gitignore`; `grep -q '^version: 0.5.3$' galaxy.yml`
