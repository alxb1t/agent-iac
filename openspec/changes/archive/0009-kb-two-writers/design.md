# Kb two writers — design

`kb-shell` gains the pull once a turn and the merge at the turn's end; the vendored `git-hook` stays as pinned.
Verdict: ready to build, in the phases of [tasks](tasks.md).

## Context

This says what runs today and what was tried. The settled decisions are in the [brief](brief.md).

- `git-hook` pulls once a session with `--ff-only`, never before a write, and pushes with a plain push.
- `kb-shell` (`blueprints/base/plugins/kb-shell/__init__.py`) only hands the KB's folder to `git-hook` around
  `terminal` and `execute_code`.
- Hermes loads plugins in folder-name order, so `git-hook`'s hook runs before `kb-shell`'s. `pre_llm_call` and
  `post_llm_call` fire once a turn, and a hook may run 30 s.

```
pre_llm_call    kb-shell: clear the pull mark (D4) · say the notes are stuck (D8)
pre_tool_call   git-hook: snapshot, pull on a non-write  ·  kb-shell: hand-over, pull before a write (D4)
post_llm_call   git-hook: commit, push  ·  kb-shell: clear the pull mark (D4) · merge and push (D5)
```

## Goals / Non-Goals

Goals: the KB ends level with its remote after a turn, a stop lets an answer end, and the words name the KB.
Non-goals are in [the proposal](proposal.md#not-in-this-change).

## Decisions

| id | decision | because | rejected |
|---|---|---|---|
| [D1](#d1) | both jobs live in `kb-shell`; `git-hook` is not edited | brief 1: a deployment has nothing new to enable | a second plugin; an edit of the vendored file |
| [D2](#d2) | `kb-shell` names what it uses of `git-hook` and does nothing when a name is missing | brief 9: a later pin must fail the gate, not the box | calling and catching the error |
| [D3](#d3) | a remembered "no repository here" is dropped for a root that holds a `.git` | brief 8, card 0008-S4 | a log line alone |
| [D4](#d4) | the pull mark is cleared at a turn's edges, and `kb-shell` pulls before a write tool | brief 2 | a pull at every call |
| [D5](#d5) | at a turn's end what is ahead is fetched, merged and pushed, under `git-hook`'s lock | brief 3, 6, 7 | a rebase; a forced push |
| [D6](#d6) | a note changed on both sides is kept twice | brief 4: nothing is lost and the sync goes on | the remote alone; stopping |
| [D7](#d7) | a merge that cannot be finished is aborted | brief 5: `git-hook` never finds a merge in progress | leaving the conflict in the tree |
| [D8](#d8) | the agent is told once a session that the notes are stuck, and again when they stick anew after they healed | brief 5 | a log line alone |
| [D9](#d9) | the manifest sets `HERMES_RESTART_DRAIN_TIMEOUT` to 30 | brief 10, seen on the image | a config key; 45 s |
| [D10](#d10) | both `SOUL.md` files carry the paragraph below | brief 12 | the memory tool |
| [D11](#d11) | the documents, the upgrade note and version `0.5.4` | brief 11, 13, 14, 15 | none |
| [D12](#d12) | the client's vault is a folder that holds the clone, so `.obsidian/` lies outside the repository | card S1 of converge round 1, which takes back the `.gitignore` of brief 14 | a `.gitignore` holding `.obsidian/`; a push ruleset on `.obsidian/**` |

### D1

`plugin.yaml` provides `pre_tool_call`, `post_tool_call`, `pre_llm_call` and `post_llm_call`, and `register`
registers the same. Its description and the module's docstring say both jobs: the shell's notes, and the sync with a
remote the client writes too. `config.yaml` does not change.

A patch may hold this: the brief's title and brief 15 are the person's word, as `AGENTS.md` states no rule for one.

### D2

`kb-shell` reaches `git-hook` only as `module.<name>`, and lists the names in a module constant `NAMES`:
`on_pre_tool_call`, `on_post_tool_call`, `disabled`, `git_root`, `pull_if_clean`, `_pulled`, `_lock`, `_root_cache`,
`_WRITE_TOOLS`, `_PATCH_FILE_RE`, `_timeout`, `_HOOK_BUDGET_S`, and with [D5](#d5) `_truthy`, `_has_upstream`,
`_branch`, `_protected_branch`, `_busy`, `_with_repo_lock`, `_git`, `_NO_PROMPT_ENV`.

`_git_hook()` returns `None` when a name is missing, and says once `kb-shell: git-hook lacks <names>; doing nothing`;
its callers then say nothing more, so "git-hook is not loaded" is said only when no module is found. Every hook of `kb-shell` wraps its body in `try … except Exception`, logs a warning and returns; only
`pre_llm_call` ever returns a value ([D8](#d8)).

A test holds each name in `NAMES` to the pinned `sync.py`, and each `module.<name>` of the source to `NAMES`.

### D3

Before any hook of `kb-shell` hands a root to `git-hook`: when `<root>/.git` exists and
`module._root_cache` holds `None` under `str(Path(root).resolve())`, drop that entry. It says once
`kb-shell: git-hook held no repository for <root>; asking again`.

### D4

A **KB repo** is `module.git_root(root)` for a root of `GIT_HOOK_ROOTS` that holds a `.git`; another root is skipped
by the pull and by [D5](#d5). Nothing here runs when `module.disabled()`.

| call | who pulls |
|---|---|
| `terminal`, `execute_code` | `git-hook`, through the hand-over, as today |
| a tool of `module._WRITE_TOOLS` whose path lies under a root | `kb-shell`: `module.pull_if_clean(repo, session_id, deadline)` |
| any other | `git-hook` itself, on the call's own paths |

The paths of a write call are `args["path"]`, `args["file_path"]` and each `module._PATCH_FILE_RE` match over the
lines of `args["patch"]`, each resolved; a path lies under a root when it is the root or has it as a parent.
`module._roots_for` is not used: it finds no root for a file in a folder not yet made.

`deadline` is `time.monotonic()` plus `module._timeout("GIT_HOOK_HOOK_BUDGET_S", module._HOOK_BUDGET_S)`, one per
call. `on_post_llm_call` discards `(session_id, repo)` from `module._pulled` under `module._lock`.

`on_pre_llm_call` discards it too: an interrupted turn gets no `post_llm_call`, and the next turn must still pull.

### D5

`on_post_llm_call` does this for each KB repo, after the pull mark is cleared. It does nothing when
`module.disabled()` or `module._truthy("GIT_HOOK_PUSH", True)` is false.

```
with module._with_repo_lock(repo):                     held → log
    module._busy(repo)                                 → log, stuck (D7)
    no upstream, or module._protected_branch           → skip
    git rev-list --count @{u}..HEAD is 0               → level: not stuck any more
    git fetch --quiet                                  fails → log
    git rev-list --count HEAD..@{u} above 0  → merge   (D6, D7)
    git push --quiet                                   fails → log; succeeds → not stuck
```

The merge is `git -c user.useConfigOnly=true -c merge.directoryRenames=false merge --ff --no-edit --no-autostash @{u}`.
With that setting a note added to a folder the other side renamed stays in the old folder, and is no conflict. Nothing
rebases, forces or prompts: each git call runs through `module._git` with `module._NO_PROMPT_ENV`.

An `OSError` means a held lock only when it comes from taking the lock. A busy repo is told of because a merge or a
rebase in progress, whoever left it, stops `git-hook`'s commits.

A module constant `SYNC_BUDGET_S = 20.0` is one deadline for all roots. Each git call's timeout is the time left, none
starts with none left, and the merge does not start with less than `MERGE_FLOOR_S = 5.0` left.

A skip that is logged says `kb-shell: <repo> not synced: <why>; trying again at the next turn`. A call that times out
is such a skip; inside a merge it also aborts, as [D7](#d7) says.

### D6

When the merge exits above 0, `git ls-files -u -z` gives each unmerged path with its stages and modes. Every path is
judged before any is touched.

| stages | what happened | kb-shell |
|---|---|---|
| 1 2 3 | both changed the same lines | the remote keeps the name, the box's goes to the copy |
| 2 3 | both added the name | the same |
| 1 2 | the box changed it, the remote deleted it | the box's goes to the copy, the name is removed |
| any other, or a mode outside `100644` and `100755` | e.g. the box deleted what the remote changed | [D7](#d7) |

The **copy** of `note.md` is `note.box-20261218T101500Z.md`: the name's stem, `.box-`, the UTC time as
`%Y%m%dT%H%M%SZ`, then the suffix. A copy whose name is already taken goes to [D7](#d7).

Each git call takes `--literal-pathspecs`. Per path: `git checkout --ours -- <path>`, move the file to the copy, then
`git checkout --theirs -- <path>` and `git add -- <path> <copy>`; for stages 1 2, `git rm --cached -q -- <path>` and
`git add -- <copy>`.

When every path is resolved, `git -c user.useConfigOnly=true commit -q -m "merge the remote's notes"` makes the merge
commit, and the push of [D5](#d5) follows. No file's content is read into Python.

### D7

The merge is given up on anything that goes wrong between its start and its commit: an exit above 0 with no unmerged
path, a path [D6](#d6) does not resolve, a git call or a file move that fails or raises, or a spent budget. `kb-shell`
then runs `git merge --abort`, with 10 s of its own, and removes each copy it wrote that is still there.

It logs `kb-shell: <repo> not merged: <why>; its commits stay local` at each turn this happens, and marks the repo
**stuck**; a timeout or a spent budget marks it only when `module._busy(repo)` still holds after the abort. A repo
leaves stuck when a later turn's end finds nothing ahead or pushes.

### D8

`on_pre_llm_call` returns `{"context": …}` once per `session_id` while any repo is stuck, else `None`. The line is
`kb-shell: the knowledge base's notes are not reaching the remote: a merge with it cannot be finished. Tell the person.`

When the last repo leaves stuck, `kb-shell` forgets which sessions it told, so a later stuck merge is told again.

### D9

`runtimes/hermes.yaml` gains `HERMES_RESTART_DRAIN_TIMEOUT: "30"` beside `S6_SERVICES_GRACETIME: "60000"`. The
quadlet's stop times stay.

`stop_gaps` of `tests/test_templates.py` also returns `HERMES_RESTART_DRAIN_TIMEOUT, S6_SERVICES_GRACETIME` when the
grace in seconds is less than 30 above the drain time.

### D10

The paragraph replaces the KB paragraph of `blueprints/base/SOUL.md` and `examples/box/blueprint/SOUL.md`, with these
line breaks, so no phrase the test holds is split:

```
When `/opt/data/kb` exists, it is your knowledge base. When the person asks you to note, note down, write down,
remember, save or keep something, write it as a Markdown file under `/opt/data/kb` before you say it is saved. Your
memory tool is for how you work with the person, never the place for what they ask you to keep. The `llm-wiki` skill
says how the KB is ordered. The commit and the push happen by themselves.
```

`SOUL_WORDS` of `tests/test_blueprint.py` gains `note, note down, write down`, `remember, save or keep`,
`memory tool` and `never the place`.

### D11

| file | what it says |
|---|---|
| `docs/kb.md` | when the box pulls and pushes; the client's vault ([D12](#d12)) and intervals; [D6](#d6) and [D7](#d7) |
| `README.md` | a stop waits up to 30 s for an answer; a longer one is cut and picked up at the next message; the notice |
| `docs/architecture.md` | the manifest excerpt's drain line; the KB bullet's pull and merge |
| `CHANGELOG.md` | an `### Upgrade` paragraph under `## [Unreleased]` |
| `AGENTS.md` | the rule for that paragraph |
| `galaxy.yml`, `examples/box/requirements.yml`, `docs/host.md` | `0.5.4` |

The `### Upgrade` paragraph says: a deployment with its own `SOUL.md` copies the base file's KB paragraph, changed in
`0.5.3` and in `0.5.4`; one with its own `config.yaml` keeps `git-hook`, `kb-shell` and the skill's folder, as since
`0.5.3`. A client whose vault is the clone itself moves it ([D12](#d12)). `pyproject.toml` and `uv.lock` are the
release's.

### D12

The client's vault is a folder that holds the clone, never the clone itself. `.obsidian/`, which holds Obsidian's
settings and each plugin's code, then lies outside the repository, and no commit of the box can change it.

This takes back the `.gitignore` of brief 14. Git overwrites an ignored file at a pull without a word, so with
`.obsidian/` ignored a `main.js` the box commits there with `git add -f` replaces the client's copy, and Obsidian
runs it on the client's machine. A push ruleset on `.obsidian/**` is rejected: a private repo's rulesets need a paid
GitHub plan.

| where in `docs/kb.md` | what it says |
|---|---|
| section 1, step 1 | the `.gitignore` sentence and its claim are gone |
| section 2, step 2 | make a folder for the vault, e.g. `example-vault`; clone the KB repo into it with the client's own GitHub access; open `example-vault` as the vault, not the clone |
| section 2, step 3 | in the Git plugin's settings, set **Repository folder within the vault** to the clone's folder, then the two intervals |
| after the steps | why: the box can write the repository, so the vault's `.obsidian/` stays outside it; a clone opened as a vault puts it inside |

The `### Upgrade` paragraph of `CHANGELOG.md` gains the move for a client whose vault is the clone: close Obsidian,
make the vault's folder, move the clone into it and `.obsidian/` out of the clone beside it, open the folder as the
vault, and set **Repository folder within the vault**. Where `.obsidian/` was committed to the KB repo, the next
commit-and-sync takes it out.

## Tests

The tests run real git on temporary repositories in `tests/test_kb_shell.py`, the lowest layer the repo has for this.
No end-to-end test exists or is added, and no test is deleted or merged.

`uv run pytest --collect-only -q tests/test_kb_shell.py tests/test_templates.py tests/test_blueprint.py` collects 89
tests at the cut. The added test functions are the ones [tasks](tasks.md) names, and `SOUL_WORDS` adds a case of
`test_soul_check_catches_each_missing_word` per new phrase.

`tests/test_templates.py` gains the drain needle and its twin test, and `stop_gaps` gains the drain ([D9](#d9)).

The `kb` fixture of `tests/test_kb_shell.py` gains a second clone, the client's. `turn` gains the call's `args` and runs `kb-shell`'s
`pre_llm_call` and `post_llm_call`, the latter after `git-hook`'s.

## Dependencies

None.

## Risks / Trade-offs

- A process killed inside a merge leaves it in progress: `git-hook` says busy, the agent is told ([D8](#d8)), and a
  person runs `git merge --abort` in the KB. A git call killed by its timeout can leave `index.lock` behind.
- A KB with an uncommitted change is not pulled, as `git-hook` pulls only a clean tree: e.g. an untracked `.env` keeps
  the client's edits from the agent until a turn has something to push.
- The pull before a `write_file` can bring in the client's edit of a note the model then writes whole from an older
  read. The client's lines are then replaced with no copy, and stay only in git's history (brief 2).
- A note the box deleted and the client changed stops the sync until a person merges ([D6](#d6), brief 5).
- What a model does with the words of [D10](#d10) is seen only on a real box, after the release (brief 12).
- A client who opens the clone itself as a vault, against `docs/kb.md`, has `.obsidian/` inside the repository, and
  nothing on the box or on GitHub stops a commit there ([D12](#d12)). The Git plugin's setting is named from its
  source, not tried in Obsidian.
- The first `apply` on `0.5.4` restarts the box; `config.yaml` does not change, so saved settings stay.

## Verdict

Ready to build, in the phases of [tasks](tasks.md).
