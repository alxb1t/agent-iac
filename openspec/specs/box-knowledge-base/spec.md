# box-knowledge-base Specification

## Purpose

The knowledge base a box keeps: a private git repo the deployment names, cloned once into the agent's state, written
by the agent and pushed every turn under the box's name, with a deploy key that never touches the volume.

## Requirements

### Requirement: The knowledge base is cloned once
When `box.yaml` sets `kb`, `apply` SHALL clone that repository into `kb` under the runtime's `blueprint_mount`, as
the agent's user inside the container, if no git repository is there yet. `apply` SHALL NOT clone, pull or reset an
existing one. When `kb` is not set, `apply` SHALL clone nothing.

#### Scenario: A fresh box clones its KB
- **WHEN** `apply` runs with `kb` set and `/opt/data/kb` holds no git repository
- **THEN** `/opt/data/kb` holds a clone of the repository, owned by the agent's user, and the task reports changed

#### Scenario: A running box gains a KB
- **WHEN** `apply` runs with `kb` newly set on a box whose service already runs
- **THEN** the service restarts with the key mounted before the clone runs, and `/opt/data/kb` holds a clone

#### Scenario: A second apply leaves the KB alone
- **WHEN** `apply` runs again on a box whose `/opt/data/kb` holds a clone with unpushed commits
- **THEN** the clone and its commits are unchanged, and the task reports nothing changed

#### Scenario: A refused clone stops apply
- **WHEN** GitHub refuses the deploy key
- **THEN** `apply` fails, naming the repository and git's message

### Requirement: The deploy key reaches the agent only as a mounted file
When `box.yaml` sets `kb`, `apply` SHALL store `KB_DEPLOY_KEY` as a Podman secret of the box user and mount it into
the container as a file readable only by the agent's user. Git in the container, the sync plugin's included, SHALL
use that key, and SHALL trust only the GitHub host keys the base blueprint pins. The key SHALL NOT be written to the env file or the state volume.

#### Scenario: The key is a file, not a variable
- **WHEN** the service runs a box with `kb` set
- **THEN** `/run/secrets/kb_deploy_key` exists in the container with mode `0400`, and no environment variable of the
  container holds the key

#### Scenario: A changed key replaces the secret
- **WHEN** `KB_DEPLOY_KEY` changes in `secrets.sops.yaml` and `apply` runs
- **THEN** the Podman secret holds the new key and the service is restarted

#### Scenario: The plugin's push uses the key and the pin
- **WHEN** the sync plugin pushes the KB with its own `GIT_SSH_COMMAND`
- **THEN** ssh offers only `/run/secrets/kb_deploy_key` and checks `github.com` against the pinned host keys

#### Scenario: An unknown host key is refused
- **WHEN** the host answering for `github.com` presents a key the base blueprint does not pin
- **THEN** git refuses the connection

### Requirement: The agent commits under the box's name
When `box.yaml` sets `kb`, the container's environment SHALL set git's author and committer to the box's name, with
the email `<name>@box.invalid`.

#### Scenario: A commit names the box
- **WHEN** the agent commits in the KB of the box `example`
- **THEN** the commit's author and committer are `example <example@box.invalid>`

### Requirement: The sync plugin ships with the base blueprint
The base blueprint SHALL carry the `git-hook` Hermes plugin, copied unmodified from one pinned commit of its
repository, and SHALL enable it in `config.yaml`. The runtime manifest's `environment` SHALL limit the plugin to the
KB path.

#### Scenario: The vendored files match the pinned commit
- **WHEN** the gate runs
- **THEN** every file under `blueprints/base/plugins/git-hook/` hashes to the value recorded for commit `a7303c8`

#### Scenario: The plugin touches only the KB
- **WHEN** the service starts a box whose runtime is `hermes`
- **THEN** the container's environment holds `GIT_HOOK_ROOTS=/opt/data/kb`

### Requirement: The agent's shell notes reach the sync plugin
The base blueprint SHALL carry a plugin `kb-shell` and SHALL enable it in `config.yaml` after `git-hook`. Around each
`terminal` and `execute_code` call, `kb-shell` SHALL call the `on_pre_tool_call` and `on_post_tool_call` of the loaded
`git-hook`, handing each the folders of `GIT_HOOK_ROOTS` as the `workdir`, so a file the shell writes in the KB is
committed and pushed with the turn. Before it hands over a folder that holds a `.git`, it SHALL drop `git-hook`'s
memory that the folder is no repository. `kb-shell` SHALL find `git-hook` among the loaded modules, and SHALL do
nothing, saying so once in the log, when `git-hook`, `GIT_HOOK_ROOTS` or a name it uses of `git-hook` is missing. An
error in `kb-shell` or in the hook it calls SHALL NOT fail the agent's tool call or turn. `kb-shell` SHALL NOT change a
file of `git-hook`.

#### Scenario: A shell write with no path is pushed
- **WHEN** a `terminal` call with no `path`, `file_path` or `workdir` writes a Markdown file under the KB, in a
  process whose own folder is outside it, and the turn ends
- **THEN** the remote holds a commit with that file, and the KB's tree is clean

#### Scenario: Without kb-shell the same write stays local
- **WHEN** the same call runs and only `git-hook`'s own hooks are called
- **THEN** the remote holds no commit with that file

#### Scenario: A secret-looking name is not pushed
- **WHEN** a `terminal` call writes a file named `.env` under the KB and the turn ends
- **THEN** the remote holds no commit with that file

#### Scenario: Another tool is left alone
- **WHEN** a tool other than `terminal` and `execute_code` is called
- **THEN** `kb-shell` calls no `on_pre_tool_call` or `on_post_tool_call` of `git-hook`

#### Scenario: No git-hook, or no root
- **WHEN** `git-hook` is not among the loaded modules, or `GIT_HOOK_ROOTS` is unset
- **THEN** a `terminal` call passes, `kb-shell` raises nothing, and the log holds one line saying it does nothing

#### Scenario: A git-hook without a name kb-shell uses
- **WHEN** the loaded `git-hook` lacks one of those names
- **THEN** `kb-shell` does nothing, and the log holds one line naming it

#### Scenario: A lookup that failed once
- **WHEN** `git-hook`'s first lookup of the KB fails and a later `terminal` call writes a note there
- **THEN** the note is pushed with the turn, and the log says once that the lookup is tried again

#### Scenario: A failing hook does not fail the call
- **WHEN** a hook of `git-hook` raises
- **THEN** `kb-shell` returns, and the tool call goes on

### Requirement: The agent is told where a note goes
The base `config.yaml` SHALL list the image's own `llm-wiki` skill folder, `/opt/hermes/optional-skills/research/llm-wiki`,
under `skills.external_dirs`. The base `SOUL.md` and the example's SHALL say that when the person asks the agent to
note, note down, write down, remember, save or keep something, it is a Markdown file under `/opt/data/kb`, written
there before the agent says it is saved; that the memory tool is for how the agent works with the person, never the
place for what they ask to be kept; that the `llm-wiki` skill says how the KB is ordered; and that the commit and the
push happen by themselves.

#### Scenario: The skill is enabled
- **WHEN** the base `config.yaml` is read
- **THEN** `skills.external_dirs` holds `/opt/hermes/optional-skills/research/llm-wiki`, and `plugins.enabled` lists
  `git-hook` and then `kb-shell`

#### Scenario: Both souls name the place
- **WHEN** the base `SOUL.md` and the example's are read
- **THEN** each names `/opt/data/kb`, a Markdown file, the asking words, the order of writing it before saying it is
  saved, the memory tool's place, and the `llm-wiki` skill

### Requirement: The knowledge base is pulled once a turn
`kb-shell` SHALL let the loaded `git-hook` pull each folder of `GIT_HOOK_ROOTS` that holds a `.git` once in each turn:
it SHALL clear `git-hook`'s pull mark for the session when a turn starts and when it ends, and before a write tool
whose path lies under such a folder it SHALL have `git-hook` pull, within the time `git-hook` allows a hook. As
`git-hook` pulls only a clean tree, a folder with an uncommitted change is not pulled.

#### Scenario: A write after the remote moved is pushed
- **WHEN** another clone has pushed to the remote and a turn's first call is `write_file` on a note in the KB
- **THEN** the KB is pulled before the write, and at the turn's end the remote holds both changes

#### Scenario: A later turn sees the client's edit
- **WHEN** a session has read the KB, another clone pushes, and the session reads it again in a later turn
- **THEN** the KB holds the other clone's change before the read

#### Scenario: A turn that was interrupted
- **WHEN** a turn ends with no `post_llm_call` and the next turn starts
- **THEN** the next turn pulls again

### Requirement: What a turn leaves ahead is merged and pushed
At each turn's end, after `git-hook`'s own commit and push, `kb-shell` SHALL fetch each such folder whose branch is
ahead of its upstream, merge the upstream when the branch is also behind, and push. It SHALL NOT rebase, force or
prompt, SHALL hold `git-hook`'s repository lock, and SHALL give the whole of it 20 seconds, with 10 seconds more to
abort a merge; what does not fit, a held lock or a failed network is logged and tried again at the next turn. It SHALL do none of this for a branch `git-hook`
has marked closed to direct pushes, or when `git-hook`'s commit or push is turned off.

#### Scenario: The remote moved inside the turn
- **WHEN** another clone pushes after the turn's pull and the turn writes a different note
- **THEN** at the turn's end the KB and the remote are level and hold both notes

#### Scenario: A diverged box heals
- **WHEN** the KB is ahead and behind its upstream and a turn ends
- **THEN** the KB and the remote are level

#### Scenario: A note the shell commits itself
- **WHEN** a `terminal` call writes a note under the KB and commits it, and the turn ends
- **THEN** the remote holds the note

#### Scenario: A failure is tried again
- **WHEN** the remote is out of reach, or another process holds the repository lock, at a turn's end
- **THEN** the log says so, and a later turn's end pushes the commits

#### Scenario: A closed branch is left alone
- **WHEN** `git-hook` has marked the branch closed to direct pushes
- **THEN** `kb-shell` neither merges nor pushes

#### Scenario: A folder renamed on the other side
- **WHEN** another clone renames a folder of notes after the turn's pull, and the box adds a note to it under the old
  name
- **THEN** the merge finishes without a conflict, and the remote holds the box's note

### Requirement: A note changed on both sides is kept twice
When the merge finds a file changed in the same lines on both sides, or added under one name on both, the upstream's
version SHALL keep the name and the box's SHALL be written beside it, `.box-` and the UTC time before the extension,
in the merge commit. A file the upstream deleted and the box changed SHALL be kept as that copy alone.

#### Scenario: The same lines on both sides
- **WHEN** another clone and the box change the same line of `note.md` and the turn ends
- **THEN** the remote holds `note.md` with the other clone's line and a `note.box-<time>.md` with the box's

#### Scenario: Deleted on the remote, changed on the box
- **WHEN** another clone deletes `note.md`, the box changes it and the turn ends
- **THEN** the remote holds `note.box-<time>.md` with the box's content, and no `note.md`

### Requirement: A merge that cannot be finished is told to the agent
When a file in the tree is in the merge's way, a conflict is of another kind, or a step of the merge fails for another
reason than running out of time, `kb-shell`
SHALL abort the merge, leave the box's commits local and log it at each turn. It SHALL give the agent, once a session,
a line of context at the start of its next turn saying that the KB's notes are not reaching the remote and that the
person should know. Once no folder is stuck any more, it SHALL give the line again, to a session told before too, when a
later merge sticks. It SHALL do the same, aborting nothing, for a merge or a rebase it finds already in progress. A merge
that ran out of time is aborted too, and the agent is told of it only when the abort leaves it in progress.

#### Scenario: A merge left in progress
- **WHEN** the KB holds an unfinished merge at a turn's end
- **THEN** the merge is left as it is, the log says so, and the next turn gets the line

#### Scenario: A file in the way
- **WHEN** an uncommitted change in the KB stands where the merge would write
- **THEN** no merge is in progress, the file is unchanged, and the branch stays ahead and behind

#### Scenario: Told once
- **WHEN** the merge could not be finished and two turns of one session start
- **THEN** the first gets the line and the second gets none

#### Scenario: Stuck again in one session
- **WHEN** a session was told, a later turn's end heals the KB, and a later merge cannot be finished
- **THEN** that session gets the line again

#### Scenario: A conflict of another kind
- **WHEN** the box deleted a note the other clone changed
- **THEN** the merge is aborted and the box's commit stays local

### Requirement: A script sets up the client's vault
The repository SHALL carry `contrib/setup-obsidian.sh`, a POSIX sh script for macOS, run as
`setup-obsidian.sh <KB repo URL> [<vault folder>]`; the vault SHALL default to `<repo>-vault` in the `Documents` folder
of the client's home. It SHALL make the vault folder, clone the KB into it with the client's own access, and install
release `2.45.0` of the Git plugin into the vault's `.obsidian/plugins/obsidian-git`, each file fetched over https and
held to its pinned sha256. It SHALL write the plugin's `data.json` with `basePath` the clone's folder,
`autoPullInterval` 1 and `autoSaveInterval` 5, `community-plugins.json` naming the plugin, and `.obsidian/app.json`
with `newFileLocation` `folder`, `newFileFolderPath` the clone's folder and `attachmentFolderPath` `./`, and SHALL end
by telling the client to open the folder as a vault and to trust it.

It SHALL stop, changing nothing, on a system that is not macOS, with no `git`, `curl` or `shasum`, with no Obsidian
app, or when the vault folder is itself a git work tree. It SHALL leave a clone, a `data.json`, a
`community-plugins.json` and an `app.json` that are already there, saying what to set by hand, and SHALL install neither
Obsidian nor git. An `app.json` whose whole content is `{}`, with any whitespace, SHALL count as none. `docs/kb.md`
SHALL fetch the script by a URL that names the collection's version.

#### Scenario: A fresh vault
- **WHEN** the client runs it with the KB's URL on a Mac with Obsidian and git
- **THEN** the vault holds the clone, the pinned plugin, its `data.json`, `community-plugins.json` and `app.json`, and
  `.obsidian/` lies outside the clone

#### Scenario: A file with another hash
- **WHEN** a fetched plugin file does not match its pinned sha256
- **THEN** the script stops, and nothing is installed

#### Scenario: A second run
- **WHEN** it runs again on a vault whose `data.json` and `app.json` the client changed
- **THEN** the clone, `data.json`, `community-plugins.json` and `app.json` are unchanged, and it says what to set by hand

#### Scenario: A vault Obsidian has opened
- **WHEN** the vault's `app.json` holds only `{}`
- **THEN** the script writes its settings over it

#### Scenario: A vault that is a clone
- **WHEN** the vault folder given is itself a git work tree
- **THEN** the script stops, changing nothing
