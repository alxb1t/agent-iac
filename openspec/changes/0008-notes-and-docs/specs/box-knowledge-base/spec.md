## ADDED Requirements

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
