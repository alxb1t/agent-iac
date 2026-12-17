# Notes and docs — tasks

The phases: the shell's notes reach git-hook, the skill and the soul, the bootstrap on a poor network, the documents with the card and the version. The decisions are in [design](design.md).

## Progress

- [ ] 1 — the shell's notes reach git-hook · moderate
- [ ] 2 — the skill and the words of `SOUL.md` · moderate
- [ ] 3 — the bootstrap on a poor network · moderate
- [ ] 4 — the documents, the card and the version 0.5.3 · moderate

## 1 — the shell's notes reach git-hook

- [ ] 1.1 **HALT CHECK** The vendored `git-hook` matches its pin before any edit, so the plugin is wrapped, never edited ([D1](design.md#d1)).
  Verify: `uv run pytest -q tests/test_vendored.py` exits `0`.
- [ ] 1.2 Create `blueprints/base/plugins/kb-shell/plugin.yaml` per [D1](design.md#d1): `name: kb-shell`, a description, `kind: standalone`, and `provides_hooks` with `pre_tool_call` and `post_tool_call`. It opens with `---` and keeps lines under 120 characters.
  Verify: `grep -q 'provides_hooks' blueprints/base/plugins/kb-shell/plugin.yaml` exits `0`.
- [ ] 1.3 Create `blueprints/base/plugins/kb-shell/__init__.py` per [D1](design.md#d1) and [D2](design.md#d2): `def register(ctx)`, the `pre_tool_call` and `post_tool_call` hooks, the module lookup, the roots of `GIT_HOOK_ROOTS`, the once-only log lines and the fail-open wrapper. Standard library only, no relative import.
  Verify: `grep -q 'def register' blueprints/base/plugins/kb-shell/__init__.py` exits `0`.
- [ ] 1.4 Create `tests/test_kb_shell.py` per [D3](design.md#d3): the loader of the `git-hook` and `kb-shell` plugins by their Hermes names with no bytecode written, a temporary repository with a bare remote, the turn helper, and the tests of the `kb-shell` table in [Tests](design.md#tests), the control among them.
  Verify: `uv run pytest -q tests/test_kb_shell.py` exits `0`.
- [ ] 1.5 Add `- kb-shell` under `plugins.enabled` of `blueprints/base/config.yaml`, after `- git-hook`.
  Verify: `grep -q 'kb-shell' blueprints/base/config.yaml` exits `0`.

## 2 — the skill and the words of `SOUL.md`

- [ ] 2.1 In `blueprints/base/config.yaml` add `skills.external_dirs` with the folder of [D4](design.md#d4), under the `plugins` block.
  Verify: `grep -q 'optional-skills/research/llm-wiki' blueprints/base/config.yaml` exits `0`.
- [ ] 2.2 In `blueprints/base/SOUL.md` and `examples/box/blueprint/SOUL.md` replace the paragraph on the KB with the one of [D5](design.md#d5); the first lines of each file stay.
  Verify: `grep -q 'Markdown file' blueprints/base/SOUL.md` exits `0`, and `grep -q 'Markdown file' examples/box/blueprint/SOUL.md` exits `0`.
- [ ] 2.3 Create `tests/test_blueprint.py` per the [Tests](design.md#tests) table: the base `config.yaml` enables `git-hook` then `kb-shell` and lists the skill's folder, and each `SOUL.md` holds the words of [D5](design.md#d5), each with a twin on a text that lacks one.
  Verify: `uv run pytest -q tests/test_blueprint.py` exits `0`.

## 3 — the bootstrap on a poor network

- [ ] 3.1 In `contrib/bootstrap-pi.sh` add `apt_step` per [D7](design.md#d7) before its first use, and run each `apt-get update` and `apt-get install` line through it. The script leaves no `apt.conf` file and no `Acquire::` setting on the host.
  Verify: `grep -q 'Acquire::ForceIPv4=true' contrib/bootstrap-pi.sh` exits `0`.
- [ ] 3.2 In `tests/test_bootstrap.py` add the tests of the `apt_step` table in [Tests](design.md#tests): the function cut out of the script and run against a stub `apt-get`, and the static checks of no bare `apt-get` and no line that writes `apt.conf` or an `Acquire::` setting to a file, each with its twin.
  Verify: `grep -q 'apt_step' tests/test_bootstrap.py` exits `0`, and `uv run pytest -q tests/test_bootstrap.py` exits `0`.

## 4 — the documents, the card and the version 0.5.3

- [ ] 4.1 **HALT CHECK** The collection stands at the version `0.5.2` that `0007-config-and-restarts` set, so this change builds on it.
  Verify: `grep -q '^version: 0.5.2$' galaxy.yml` exits `0`.
- [ ] 4.2 Per [D11](design.md#d11) and [D12](design.md#d12): set `version: 0.5.3` and drop the `.minions` entry of `build_ignore` in `galaxy.yml`; set `version: v0.5.3` in `examples/box/requirements.yml`.
  Verify: `grep -q '^version: 0.5.3$' galaxy.yml` exits `0`, and `grep -q 'version: v0.5.3' examples/box/requirements.yml` exits `0`, and `git grep -c -F '.minions' galaxy.yml` prints nothing.
- [ ] 4.3 In `docs/host.md` § 4 per [D8](design.md#d8) and [D9](design.md#d9): the `curl` line fetches `v0.5.3`, and the section names the network the script needs and what it does when it is missing.
  Verify: `grep -q 'agent-iac/v0.5.3/contrib/bootstrap-pi.sh' docs/host.md` exits `0`.
- [ ] 4.4 In `tests/test_bootstrap.py` add the helper `bootstrap_tag_faults` and the test of [D9](design.md#d9): the tag in the bootstrap's URL of `docs/host.md` equals the `version` of `galaxy.yml`, and its twin on a mismatched pair.
  Verify: `grep -q 'bootstrap_tag_faults' tests/test_bootstrap.py` exits `0`, and `uv run pytest -q tests/test_bootstrap.py` exits `0`.
- [ ] 4.5 In `docs/kb.md` per [D6](design.md#d6) and [D10](design.md#d10): list `kb-shell` and the skill's folder among what a deployment's `config.yaml` keeps, name `kb-shell` in the intro, and give the free plan its own step after the ruleset's step, the later steps renumbered.
  Verify: `grep -q 'kb-shell' docs/kb.md` exits `0`, and `grep -q 'ff-only' docs/kb.md` exits `0`.
- [ ] 4.6 Per [D11](design.md#d11): in `AGENTS.md` name `.factory/local/` in place of `.minions/`, and take the `.minions/` line out of `.gitignore`.
  Verify: `git grep -c -F '.minions' AGENTS.md .gitignore` prints nothing.
