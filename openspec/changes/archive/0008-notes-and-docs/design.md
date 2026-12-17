# Notes and docs — design

A shell note reaches the KB's remote through a small plugin beside `git-hook`, the agent is told where a note goes, the bootstrap survives a dead IPv6 route, and the documents answer the steps they left open. Verdict: ready to build, in the phases of [tasks](tasks.md).

## Context

```
 write_file ─ path ───────────────▶ git-hook finds /opt/data/kb ─▶ record ─▶ commit, push at the turn's end
 terminal   ─ no path ─▶ git-hook falls back to the process folder (the state folder) ─▶ no repo ─▶ nothing

 terminal ─▶ kb-shell ─ workdir = GIT_HOOK_ROOTS ─▶ git-hook's own on_pre/on_post_tool_call ─▶ as write_file
```

`git-hook` takes the repository from a tool's `path`, `file_path` or `workdir`, and for `terminal` and `execute_code` with none of them from the process's own folder (`extract_paths` in `blueprints/base/plugins/git-hook/sync.py`). The gateway of the image always runs in the state folder, so a shell call that writes a note by a redirect names no repository. Run on v1.0.5's real gateway with a fake Telegram and model, a redirect, a `cd` then a redirect, an append and a call with another `workdir` all stayed unpushed; with `kb-shell` each was on the remote.

`git-hook` is vendored unmodified, and `tests/test_vendored.py` holds each file's hash. Hermes refuses a tool call whose hook raised, so a helper must fail open, as `git-hook` does with its `_hook_guard`.

`blueprints/base/config.yaml` enables `git-hook` and nothing else. Both `SOUL.md` files say to keep the KB with the `llm-wiki` skill. Since v1.0 the image ships that skill as optional, in `/opt/hermes/optional-skills/research/llm-wiki`, and the manifest's `WIKI_PATH` is `/opt/data/kb`.

`contrib/bootstrap-pi.sh` runs `apt-get update` and `apt-get install -y` twice each under `set -eu`; a failure ends it with apt's message alone. Forcing IPv4 is what let a failed run through on a Pi whose IPv6 route was dead.

After `0007-config-and-restarts` the collection is `0.5.2`, and `docs/kb.md` holds a paragraph on what survives `apply`. This change edits the same files: the build finds the paragraph by its words, not by line.

## Goals / Non-Goals

Goals:

- A note the agent writes with the shell is on the remote at the turn's end, the secret filter of `git-hook` still applied.
- The agent knows a note is a file in the KB and that the commit and the push are not its job.
- A bootstrap on a poor network retries once, and a second failure says what to check.
- `docs/host.md` and `docs/kb.md` leave no step without an answer.

Non-Goals: see `## Not in this change` of the [proposal](proposal.md).

## Decisions

| id | decision | because | rejected |
|---|---|---|---|
| [D1](#d1) | the base blueprint gains the plugin `kb-shell`, enabled in `config.yaml` after `git-hook`. Around each `terminal` and `execute_code` call it calls git-hook's own `on_pre_tool_call` and `on_post_tool_call`, with each folder of `GIT_HOOK_ROOTS` as the `workdir`. git-hook then pulls, records, commits and pushes as for any other tool | run on v1.0.5's real gateway: with git-hook alone, each shell write stayed unpushed while `write_file` was pushed; with `kb-shell` each was on the remote and the tree was clean | a working folder set to the KB (the gateway always runs in the state folder; tried, no effect); an edit of git-hook (vendored unmodified; its newest commit does not fix this); a timer on the host (commits half a turn, loses the secret filter) |
| [D2](#d2) | `kb-shell` finds git-hook among the loaded modules, by a name that starts `hermes_plugins.` and ends `git_hook.sync`. Without git-hook, or without `GIT_HOOK_ROOTS`, it does nothing and says so once in the log; an error in it, or in the hook it calls, never fails the agent's tool call | Hermes refuses a tool call whose hook raised, so a sync helper fails open, as git-hook does | an import of git-hook's file by path (a second copy of its state: the notes would be recorded in one module and flushed from another) |
| [D3](#d3) | its tests load git-hook's real `sync.py` and `kb-shell` as the modules Hermes would, and run them against a local repository and a bare remote: a file written with no `path` is pushed with `kb-shell` and is not without it; a secret-looking name is not pushed; with git-hook absent the call passes | the control is what shows the test can fail | a stub of git-hook (it proves nothing about what git-hook records) |
| [D4](#d4) | the base `config.yaml` gains `skills.external_dirs` with `/opt/hermes/optional-skills/research/llm-wiki`, the image's own folder, as an absolute path in the container | on v1.0.5 this path enables that one skill, while its parent folder enables thirteen; a path that does not exist is ignored (checked on v1.0.5 and v1.0.6), so an older image, which has the skill built in, starts the same | the parent folder `optional-skills/research` (thirteen skills) |
| [D5](#d5) | both `SOUL.md` files say in plain words that a note, or anything the person asks to be kept, is a Markdown file under `/opt/data/kb`, written there before the agent says it is saved, not only in its memory; that `llm-wiki` says how the KB is ordered; and that the commit and the push happen by themselves | the default model put the note in its memory and said "Saved"; a skill's name alone does not say where a note goes. What a model then does is seen only on a real box | the skill's name alone |
| [D6](#d6) | `docs/kb.md` lists `kb-shell` and the skill's path beside `git-hook` as what a deployment's own `config.yaml` must keep | such a file replaces the base one whole | none |
| [D7](#d7) | the bootstrap does each apt step, update and install, through one function: as today first; on a failure once more with `-o Acquire::ForceIPv4=true`; on a second failure it stops with a line saying the Pi cannot reach the package servers, that the network or its DNS is the likely cause, and that the same command is safe to run again. Nothing is written to apt's configuration | forcing IPv4 is what let the failed run through; a setting left on the host would outlive the fault | `Acquire::ForceIPv4` written to `/etc/apt/apt.conf.d` |
| [D8](#d8) | `docs/host.md` § 4 names the precondition, a network with a working DNS and IPv4 to the internet, and what the script does when it is missing | the section named none, and the script said nothing of it | none |
| [D9](#d9) | the bootstrap's URL in `docs/host.md` is `v0.5.3`, and a test holds it equal to the version in `galaxy.yml` | a bump by hand was forgotten once; the test makes the next one fail the gate | a line in the release's list only |
| [D10](#d10) | `docs/kb.md` § 1 step 3 gives the free plan its own step: the operator keeps a second clone on their own machine and runs `git pull --ff-only` in it, weekly. It says what that gives and what it does not | the box's key can rewrite the remote but not a clone elsewhere; the nightly archive holds the KB's files without their history | a paid plan only |
| [D11](#d11) | card 0000-U1 is paid: `AGENTS.md` names `.factory/local/`, and the old run folder leaves `galaxy.yml` and `.gitignore` | its trigger: this version opens `galaxy.yml`; no checkout writes the old folder | none |
| [D12](#d12) | the collection is `0.5.3` in `galaxy.yml`, and the example's `requirements.yml` pins `v0.5.3`; `pyproject.toml` and `uv.lock` are the release's | the person's word: three patches, this is the third; the release moved `pyproject.toml` and `uv.lock` in `0.5.1` | none |

### D1

```
 pre_tool_call(terminal)  ─▶ kb-shell ─▶ git-hook.on_pre_tool_call(tool, {"workdir": root}, session_id)
 post_tool_call(terminal) ─▶ kb-shell ─▶ git-hook.on_post_tool_call(tool, {"workdir": root}, session_id, status)
```

The plugin is `plugin.yaml` and `__init__.py` in `blueprints/base/plugins/kb-shell/`, no other file, no import beside the standard library, no relative import. `plugin.yaml` is `kind: standalone` and provides `pre_tool_call` and `post_tool_call`; `__init__.py` has `register(ctx)`, which registers the two. Each hook returns at once for a tool other than `terminal` and `execute_code`. The roots are the entries of `GIT_HOOK_ROOTS` split on `:`; an empty entry and `*` are no root.

The `session_id` and `status` of the call go on unchanged, so git-hook keys its record by the same session as for its own hooks. The commit and the push stay git-hook's, at the turn's end.

### D2

```
 sys.modules ─ name starts "hermes_plugins." and ends "git_hook.sync" ─▶ the module ─▶ its two hooks
                none ─▶ log once: "kb-shell: git-hook is not loaded; doing nothing" ─▶ return
 GIT_HOOK_ROOTS unset, or no root ─▶ log once: "kb-shell: GIT_HOOK_ROOTS is empty; doing nothing" ─▶ return
```

The log is the logger `plugins.kb_shell`. A hook of `kb-shell` wraps its body in `try … except Exception`, logs the traceback at warning and returns; it returns `None` always.

### D3

The tests load `blueprints/base/plugins/git-hook/sync.py` under the name `hermes_plugins.git_hook.sync` and `blueprints/base/plugins/kb-shell/__init__.py` under `hermes_plugins.kb_shell`, each as a fresh `types.ModuleType` filled by `exec(compile(source, path, "exec"), module.__dict__)`, put in `sys.modules` for the test by `monkeypatch`, so git-hook's state maps start empty. No import machinery runs, so Python writes no `__pycache__` into `blueprints/base/plugins/git-hook/`, where `tests/test_vendored.py` would count it as drift.

A test sets `GIT_HOOK_ROOTS` to the KB, `HERMES_HOME` to its own folder and `PROJECTS_ROOT` to its temporary folder, so that git-hook's skip of `/tmp/` never hides the KB on Linux. It sets `GIT_AUTHOR_NAME`, `GIT_AUTHOR_EMAIL`, `GIT_COMMITTER_NAME` and `GIT_COMMITTER_EMAIL`, since git-hook commits with `user.useConfigOnly`, and `GIT_CONFIG_GLOBAL` to `/dev/null`.

A turn is: git-hook's own pre hook and `kb-shell`'s, the test's write, the post hooks, then git-hook's `on_post_llm_call`, which commits and pushes. The test's process folder is a folder outside the KB, so git-hook alone records nothing.

### D4

```yaml
skills:
  external_dirs:
    - /opt/hermes/optional-skills/research/llm-wiki
```

### D5

Each `SOUL.md` ends with this paragraph in place of the one on the KB; the rest of each file stays:

```
When `/opt/data/kb` exists, it is your knowledge base. A note, or anything the person asks you to keep, is a Markdown file
in `/opt/data/kb`: write the file there before you say it is saved, as your memory alone does not keep it. The `llm-wiki`
skill says how the KB is ordered. The commit and the push happen by themselves.
```

### D6

The sentence of `docs/kb.md` on a deployment's own `blueprint/config.yaml` and `SOUL.md` lists what to keep in `config.yaml`: `git-hook` and `kb-shell` in `plugins.enabled`, and the skill's path in `skills.external_dirs`; the `SOUL.md` it keeps is the paragraph of [D5](#d5). The intro of `docs/kb.md` names `kb-shell` beside `git-hook`.

### D7

```sh
apt_step() {
  apt-get "$@" && return 0
  echo "apt-get $* failed; trying once more over IPv4" >&2
  apt-get -o Acquire::ForceIPv4=true "$@" && return 0
  echo "the Pi cannot reach the package servers; its network or DNS is the likely cause. Run the same command again once it works: it is safe to run again." >&2
  exit 1
}
```

Each `apt-get update` and `apt-get install` call becomes `apt_step update` or `apt_step install -y <package>`, for `python3` and for `tailscale`. The function stands before its first use. Under `set -eu` a failing command left of `&&` does not end the script. "Nothing is written to apt's configuration" means no `apt.conf` file and no `Acquire::` setting written to disk; the `-o` option lives for one command, and the Tailscale source list the script already writes is not a setting of the retry.

### D8

The section names the precondition after the `curl` line and before the sentence on what the script installs, and says the script then tries once over IPv4 and stops with a line naming the network.

### D9

The test reads the tag from the `curl` line of `docs/host.md` and the `version` of `galaxy.yml`, and names the fault when the two differ or the line is missing. Its twin hands the same function a mismatched pair.

### D10

Step 3 of `docs/kb.md` § 1 keeps the ruleset for a plan that has it and ends at its own sentence on the plan; a new step 4 gives the free plan the second clone and `git pull --ff-only`, weekly. The later steps renumber. It says what it gives, a rewritten history is refused, which is the alarm, and the clone still holds the old history; and what it does not, that nothing stops the rewrite on GitHub, and a note pushed since the last pull can be lost.

### D11

`AGENTS.md` names `.factory/local/` where it names the old run folder, and the line of `.gitignore` and the entry of `build_ignore` in `galaxy.yml` that name the old folder are removed; `.factory/local/` stays in `.gitignore` and `.factory` in `build_ignore`.

### D12

Done in the last phase, with the tag of [D9](#d9), so that the test is green at the end of that phase.

## Tests

The plan to `T1`–`T6`: every new test is a unit test of a script, a plugin or a text file, at the lowest layer that can fail; none is end-to-end, and none boots a browser or a container. The `kb-shell` tests run a real `git` against a temporary repository and a bare remote, with no network.

| layer | added | command |
|---|---|---|
| tests collected | the tests below | `uv run pytest --collect-only -q`, its last line, before the first phase and after the last |
| end-to-end | none | none boots a browser or a container |

Added to `tests/test_kb_shell.py`:

| test | holds |
|---|---|
| a shell write with no path is pushed | with `kb-shell`, a file written under the KB by a call with no path is on the remote, and the tree is clean |
| the control: the same write without kb-shell | with git-hook's hooks alone, the same turn leaves the remote without the file |
| a secret-looking name | a file named `.env` is not on the remote, and a note beside it is |
| another tool | a `read_file` call reaches no hook of git-hook |
| no git-hook, or no root | the call passes, nothing raises, and the log holds the line once however many calls follow; each its own case |
| a failing hook | a hook of git-hook that raises does not reach the caller |
| the name it is found by | a module named `git_hook.sync` without the prefix is not used |
| registration | `register` registers the hooks `plugin.yaml` provides |

Added to `tests/test_blueprint.py`: the base `config.yaml` enables `git-hook` then `kb-shell` and lists the skill's path, and each `SOUL.md` holds the words of [D5](#d5), each with a twin on a file that lacks one.

Added to `tests/test_bootstrap.py`: the function `apt_step` run against a stub `apt-get` for a pass, a failure then a pass, and a failure of both runs; no bare `apt-get` outside the function; no line that writes `apt.conf` or an `Acquire::` setting to a file, each with a twin; and the tag of `docs/host.md` against `galaxy.yml`, with its twin.

Changed, not removed (`T5` has nothing to delete): none. Tests deleted or merged (`I16`): none.

## Dependencies

None.

## Risks / Trade-offs

- `kb-shell` relies on the module names Hermes gives a loaded plugin; a Hermes that names them differently makes it do nothing, and the log says so once. The test of the name holds the rule, not Hermes.
- `kb-shell` makes git-hook pull before each shell call of a clean KB, as it does before each read; git-hook bounds that with its own budget.
- A deployment's own `config.yaml` that lacks `kb-shell` and the skill's path keeps today's behaviour; [D6](#d6) says what to add.
- The first `apply` on `0.5.3` restarts the box once, and replaces the live `config.yaml` whole, as the blueprint's changed: a setting the agent saved in it is lost.
- What a model does with the paragraph of [D5](#d5) is seen only on a real box; the tests hold the words, not the behaviour.
- The retry hides a fault for one run: the first failure is echoed to the terminal, so the holder sees it.

## Verdict

Ready to build, in the phases of [tasks](tasks.md).
