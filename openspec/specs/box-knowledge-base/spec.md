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
committed and pushed with the turn. `kb-shell` SHALL find `git-hook` among the loaded modules, and SHALL do nothing,
saying so once in the log, when `git-hook` or `GIT_HOOK_ROOTS` is missing. An error in `kb-shell` or in the hook it
calls SHALL NOT fail the agent's tool call. `kb-shell` SHALL NOT change a file of `git-hook`.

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
- **THEN** `kb-shell` calls no hook of `git-hook`

#### Scenario: No git-hook, or no root
- **WHEN** `git-hook` is not among the loaded modules, or `GIT_HOOK_ROOTS` is unset
- **THEN** a `terminal` call passes, `kb-shell` raises nothing, and the log holds one line saying it does nothing

#### Scenario: A failing hook does not fail the call
- **WHEN** a hook of `git-hook` raises
- **THEN** `kb-shell` returns, and the tool call goes on

### Requirement: The agent is told where a note goes
The base `config.yaml` SHALL list the image's own `llm-wiki` skill folder, `/opt/hermes/optional-skills/research/llm-wiki`,
under `skills.external_dirs`. The base `SOUL.md` and the example's SHALL say that a note, or anything the person asks
to be kept, is a Markdown file under `/opt/data/kb`, written there before the agent says it is saved and not only
kept in its memory; that the `llm-wiki` skill says how the KB is ordered; and that the commit and the push happen by
themselves.

#### Scenario: The skill is enabled
- **WHEN** the base `config.yaml` is read
- **THEN** `skills.external_dirs` holds `/opt/hermes/optional-skills/research/llm-wiki`, and `plugins.enabled` lists
  `git-hook` and then `kb-shell`

#### Scenario: Both souls name the place
- **WHEN** the base `SOUL.md` and the example's are read
- **THEN** each names `/opt/data/kb`, a Markdown file, the order of writing it before saying it is saved, and the
  `llm-wiki` skill
