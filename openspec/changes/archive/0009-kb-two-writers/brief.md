# the KB with two writers · a patch · hard · 2026-12-18

**The box's knowledge base keeps syncing when the client writes to it too, a stop lets an answer end, and "note down" and "remember" reach the KB.**

At f4bcdb1, 2026-12-18.

## Facts

- The sync plugin pulls only before a tool that is no write tool, once per session and root, with `--ff-only`; a write tool gets a snapshot and no pull (`blueprints/base/plugins/git-hook/sync.py:28`, `blueprints/base/plugins/git-hook/sync.py:629-674`, `blueprints/base/plugins/git-hook/sync.py:893-922` at `f4bcdb1`)
- It pushes with a plain push; a push the remote refuses as not fast-forward leaves the commit local, and the retry at later turns is the same plain push (`blueprints/base/plugins/git-hook/sync.py:687-731`, `blueprints/base/plugins/git-hook/sync.py:1003-1066` at `f4bcdb1`)
- The plugin is vendored unmodified from one commit of its upstream, and a test holds every file's hash (`tests/test_vendored.py:9-16` at `f4bcdb1`)
- `kb-shell` sits beside it: around each `terminal` and `execute_code` call it calls git-hook's own hooks once per root of `GIT_HOOK_ROOTS` (`blueprints/base/plugins/kb-shell/__init__.py:9`, `blueprints/base/plugins/kb-shell/__init__.py:37-63` at `f4bcdb1`)
- git-hook remembers "no repository here" for a folder for the life of the process, also after one slow lookup: card 0008-S4, whose trigger is the next change that opens `kb-shell` (`blueprints/base/plugins/git-hook/sync.py:355-389`, `.factory/debt/0008-S4.md:1-14` at `f4bcdb1`)
- A note the agent's shell call also commits leaves no dirty path, so it is pushed only with a later note: card 0008-S5, same trigger (`.factory/debt/0008-S5.md:1-14` at `f4bcdb1`)
- The manifest gives a stop 60 s through `S6_SERVICES_GRACETIME` and sets no drain time; the quadlet waits 75 s and 100 s, and a test holds the three 10 s apart (`runtimes/hermes.yaml:14-19`, `roles/box/templates/box.container.j2:26-31`, `tests/test_templates.py:141-144` at `f4bcdb1`)
- Both `SOUL.md` files say a note, "or anything the person asks you to keep", is a Markdown file in the KB; a test holds five of their phrases (`blueprints/base/SOUL.md:5-7`, `examples/box/blueprint/SOUL.md:5-7`, `tests/test_blueprint.py:9-12` at `f4bcdb1`)
- The changelog's 0.5.3 says both soul files changed and gives an upgrading deployment no step; the KB document says to keep the base paragraph (`./CHANGELOG.md:10-23`, `docs/kb.md:17-19` at `f4bcdb1`)
- The KB document's section for the client sets only the Git plugin's auto pull and says an edit in Obsidian is pushed; its section for the operator makes no `.gitignore` in the KB repo (`docs/kb.md:26-49`, `docs/kb.md:53-60` at `f4bcdb1`)
- The pool holds fourteen cards; 0008-S2, 0008-S6 and 0008-S7 touch the same code and their triggers have not come (`.factory/debt/0008-S2.md:1-14`, `.factory/debt/0008-S6.md:1-14`, `.factory/debt/0008-S7.md:1-14` at `f4bcdb1`)

## Checked before the plan, 2026-12-18

- **The two writers, on real repositories with the vendored `sync.py`:** a clone, a bare remote and a second clone as the client. git-hook alone: a write after the remote moved ends ahead 1, behind 1, and the next session's pull is skipped; a second turn of one session does not see the client's edit; a note the shell commits stays local. With a prototype second plugin, the vendored file untouched: all of these end level with the remote, and a box already diverged heals at its next turn. It clears the session's pull mark at each turn's end, pulls before a write too, and at a turn's end fetches, rebases the box's unpushed commits and pushes, never forced. Left: the same lines of one note changed on both sides.
- **The stop, on the image v1.0.5's real gateway with a fake Telegram and model:** with the manifest's 60 s and no drain time, a stop 6 s into a 25 s answer cuts it at once (stop 6 s). With `HERMES_RESTART_DRAIN_TIMEOUT=45` the same answer is sent whole and the stop takes 23 s, exit 0; a 90 s answer is cut after 45 s, the stop takes 52 s, exit 0, and the chat answers after the start; an idle stop still takes 6 s. The "shutting down, your task will be interrupted" notice is sent in every case.
- **The image:** plugins load in the order of their folder names; `pre_llm_call` and `post_llm_call` fire once a turn with the session, and the first can hand the agent a line of context; a hook may run 30 s.

## Decisions

| # | decision | the reason that settled it |
|---|---|---|
| 1 | the fix of the two writers lives in `kb-shell`, which keeps its name and gains the hooks it needs; its description says both jobs. The vendored `git-hook` is not edited and its pin does not move | the person's yes, 2026-12-18. A prototype in a second plugin fixed every case below with the vendored file untouched; a deployment with its own `config.yaml` has nothing new to enable; the upstream has one author and no date |
| 2 | the KB is pulled once a turn: at each turn's end `kb-shell` clears git-hook's pull mark for that session and root, and before the first call of a turn that touches the KB, a write tool included, it has git-hook pull, inside the time git-hook allows a hook | the person's yes. git-hook pulls once a session and never before a write, so a chat that writes first commits on an old head, and a long chat never sees the client's later edit |
| 3 | at each turn's end, after git-hook's own commit and push, `kb-shell` looks at each root: when the branch is ahead of its upstream it fetches, merges the upstream in when the branch is also behind, and pushes. It never rebases, never forces, never prompts, holds git-hook's repository lock, and gives the whole of it 20 s; what does not fit, a lock that is held, or a network that fails is logged and tried again at the next turn | Mine, recommended. The prototype with a merge ended level in every case: a write after the remote moved, the remote moving inside the turn, a box already diverged, a note the shell commits itself. A merge rewrites no commit and, unlike a rebase, leaves another session's unfinished file alone |
| 4 | a note changed in the same lines on both sides is kept twice: the remote's version keeps the name, and the box's version is written beside it under the same name with `.box-` and the UTC time before the extension, in the merge commit; a note the remote deleted and the box changed is kept as that copy alone. The sync goes on | the person's yes: a client's KB must not stop for good, and a visible copy loses nothing. Run in the prototype for both cases |
| 5 | when the merge cannot be finished that way — a file in the tree is in its way, a conflict of another kind, an add that fails — it is aborted, so git-hook never finds a merge in progress; the box's commits stay local, the log says so at each turn, and the agent is told once a session, in a line of context at the start of its next turn, that the KB's notes are not reaching the remote and that the person should know | the person's yes to the fallback. Run in the prototype: a half-written file in the way left the tree as it was and the branch ahead 1, behind 1 |
| 6 | `kb-shell` does none of this for a branch git-hook has marked closed to direct pushes | Mine, recommended. Nothing can be pushed there, and card 0008-S2 is not in this version |
| 7 | card 0008-S5 is paid by decision 3: a note the shell commits itself leaves the branch ahead, and the turn's end pushes it | its trigger: this version opens `kb-shell`. Run in the prototype |
| 8 | card 0008-S4 is paid: before it hands a root to git-hook, `kb-shell` drops git-hook's memory of "no repository here" for a root that holds a `.git`, and says so once in the log | its trigger, the same. One slow lookup turned the shell sync off until a restart |
| 9 | `kb-shell` stays fail-open: an error in it never reaches Hermes, and without git-hook, a root, or one of the names it uses of git-hook it does nothing and says so once in the log. A test holds each name it uses to the pinned `sync.py`, and the tests run the real `sync.py` against a clone, a bare remote and a second clone, each fix with its control | Mine, recommended. Hermes refuses a tool call whose hook raised; a later pin that renames a function must fail the gate, not the box |
| 10 | the manifest sets `HERMES_RESTART_DRAIN_TIMEOUT` to 30 beside the 60 s of grace; the three stop times stay, and the test that holds them also holds the drain time at least 30 s under the grace | the person's yes. On the image v1.0.5's real gateway a drain time lets an answer end inside a stop and leaves an idle stop at 6 s; teardown took 13 s at worst, and 45 s left a stop at 52 s of the 60. The environment reaches a box with its own `config.yaml`, which a config key would not |
| 11 | the documents say a stop waits up to 30 s for an answer, that a longer one is cut and picked up at the next message, and that Hermes sends its shutting-down notice either way | Mine, recommended. Seen in all four runs |
| 12 | both `SOUL.md` files say: when the person asks you to note, note down, write down, remember, save or keep something, write it as a Markdown file under the KB's path, the one the file names today, before you say it is saved; your memory tool is for how you work with the person, never the place for what they ask you to keep. The sentences on `llm-wiki` and on the commit and the push stay. The test holds the new phrases | the person's yes, and their word to proceed, 2026-12-18. No trial of these words on a box is on record at the cut: what a model does with them is seen only on a real box, after the release. "Please note down" went to the user profile and "Remember for me" to the memory, and both said saved |
| 13 | the changelog's 0.5.4 gains an *Upgrade* paragraph: a deployment with its own `SOUL.md` copies the base file's KB paragraph, changed in 0.5.3 and in 0.5.4; one with its own `config.yaml` keeps `git-hook`, `kb-shell` and the skill's folder, as since 0.5.3. `AGENTS.md` gains the rule: a release that changes a base blueprint file a deployment may replace says in that paragraph what such a deployment copies | the person's yes. The fix of 0.5.3 reached only a box whose own file was edited by hand |
| 14 | the KB document, for the operator: the KB repo gets a `.gitignore` holding `.obsidian/` before the client's first clone. For the client: the Git plugin's **Auto commit-and-sync interval** is set, to 5 minutes, beside the auto pull. The sentence on two edits of one file says what decisions 3 to 5 do. Its opening says when the box pulls and pushes now | the person's yes to the documents' part. As written, Obsidian pushed nothing, and its first sync would have put its settings and each plugin's code in the repo the box can write |
| 15 | the version is `0.5.4`: the collection, the example's pin, and the bootstrap's URL in the host checklist, which a test holds equal | the person's word: patch 4 |
| 16 | the next version after this one is a paydown, card 0008-S2 first | the person's yes. The pool holds fourteen cards, over the line of ten; this patch is on the first client's path and goes first |
| C1 | decided by the cutter: a merge is given up on anything that goes wrong between its start and its commit, a raised file move and a spent budget included, and only the copies still there are removed | a merge left in progress stops git-hook's commits, which decision 5 rules out |
| C2 | decided by the cutter: a merge or rebase found in progress under git-hook's lock marks the KB stuck, so the agent is told; nothing aborts it | decision 5 wants the person told when the notes stop reaching the remote, and nothing else would say it |
| C3 | decided by the cutter: the merge runs with `merge.directoryRenames=false` | a folder renamed on one side would stop the sync with no content in conflict, against decision 4 |
| C4 | decided by the cutter: a merge that ran out of time is aborted, and the agent is told only when the abort leaves it in progress | decision 3 has what does not fit tried again; decision 5's line is for a merge that cannot be finished |
| C5 | decided by the cutter: the renamed-folder test belongs to task 2.1, with the rename pushed after the turn's pull | under 2.3 it passes before its task, and a rename the pull brings in leaves nothing to merge |

## Dependencies

None.

## Phases

1  the pull once a turn, before a write too, and the lookup tried again · moderate
2  the turn's end: what is ahead is merged and pushed, both versions kept · hard
3  the stop's drain time · moderate
4  the words, the documents, the upgrade note and the version 0.5.4 · moderate

## Not in this

- An edit of the vendored `git-hook`, a move of its pin, or a change sent to its upstream
- Cards 0008-S2, 0008-S6 and 0008-S7: the paydown version
- The box refusing to write under `.obsidian/`: a security design of a later version
- A setting in a deployment's own `config.yaml`
- The words of Hermes's own shutting-down notice
- A host that is also a Tailscale exit node: a later version

## For the cut

1. **kb-two-writers** · patch · after: none · debt: [0008-S4, 0008-S5] · decide: recommended
   - models: build claude-fable-5-2 high · converge claude-sonnet-5-5 high · release claude-sonnet-5-5 medium · cut claude-sonnet-5-5 high · build-moderate claude-sonnet-5-5 high · conformance claude/claude-sonnet-5-5 high · adversarial claude/claude-fable-5-2 high · fix claude/claude-sonnet-5-5 high
   - **Acceptance:** `make gate`; `uv run pytest -q tests/test_vendored.py tests/test_kb_shell.py tests/test_templates.py tests/test_blueprint.py`; `git diff --quiet v0.5.3 -- blueprints/base/plugins/git-hook tests/test_vendored.py`; `grep -q 'HERMES_RESTART_DRAIN_TIMEOUT: "30"' runtimes/hermes.yaml`; `grep -q 'note down' blueprints/base/SOUL.md`; `grep -q 'note down' examples/box/blueprint/SOUL.md`; `grep -q '^### Upgrade' CHANGELOG.md`; `grep -q '[.]obsidian/' docs/kb.md`; `grep -q 'Auto commit-and-sync interval' docs/kb.md`; `grep -q 'agent-iac/v0.5.4/contrib/bootstrap-pi.sh' docs/host.md`
