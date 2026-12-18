# Model and client — design

The machine running `make` merges the blueprint and chooses the saved `model` block; the box only copies. Verdict:
ready to build, in the phases of [tasks](tasks.md).

## Context

*Stage the blueprint* in `roles/box/tasks/box.yml` copies the deployment's files over the base's, whole file.
`box-blueprint-sync` replaces the live `config.yaml` when the staged file differs from `.config.yaml.blueprint`, the
copy it wrote last. Hermes keeps the provider and the model, and a login's choice of them, in that file's `model`
block.

```
 base config.yaml ──┐
 deployment's  ─────┴─ merge ──▶ staged blueprint/config.yaml ──────────────▶ .config.yaml.blueprint
                                      │
 volume: copy, live ── read ──▶ choose ──▶ live-config.yaml, or none ── sync ──▶ config.yaml
```

## Goals / Non-Goals

**Goals:** name a model without copying the base file; keep a saved model and login through a blueprint change; set
up the client's vault with one command.

**Non-Goals:** the list in [proposal](proposal.md#not-in-this-change).

## Decisions

| id | decision | because | rejected |
|---|---|---|---|
| [D1](#d1) | the deployment's `config.yaml` is merged over the base on the operator's machine | naming a model must keep the base's plugins and skills | replacing the file whole |
| [D2](#d2) | the live `model` block is kept unless the blueprint's own block changed | a login stays, the blueprint still wins when it speaks | merging every saved key |
| [D3](#d3) | the play reads the volume, chooses, and stages the file to write | the host has no YAML parser | a parser on the box, the image's Python |
| [D4](#d4) | the sync writes the staged live file, and the blueprint's file as the copy | a copy with a login would read as a blueprint change | the copy of what was written |
| [D5](#d5) | the base `config.yaml` changes its comment only | the comment would be false | leaving it |
| [D6](#d6) | `contrib/setup-obsidian.sh` sets up the vault around the clone | the steps by hand are easy to get wrong | a clone opened as the vault |
| [D7](#d7) | the script's tests run a copy against stand-ins, with no network | the lowest layer that proves a shell script | a download in the gate |
| [D8](#d8) | the example names a model and `v1.0.7`; the documents say how it works | the person's choices | a `model` key in `box.yaml` |
| [D9](#d9) | the upgrade note and the version `0.5.6` | the repo's upgrade-note rule | no note |
| [D10](#d10) | cards 0007·R2, 0008·S4, 0008·S5 and 0009·S7 are paid here | each is met by this change or `0.5.4` | a paydown change |

### D1

**The merge.** `merged_config(base: str, own: str, where: str) -> str`, in the new
`plugins/module_utils/box_config.py`, is pure. Where both values of a key are mappings it merges them key by key, else
the deployment's value wins, so no base key can be taken out.

`own` that does not parse, or is no mapping, raises `ValueError` naming `where`; an empty file is no mapping. The
result is `yaml.safe_dump(..., sort_keys=False, default_flow_style=False, allow_unicode=True)`, the same text each run.

The new `plugins/filter/box_config.py` gives it as `alxb1t.agent_iac.box_merged_config`, used as
`base_text | alxb1t.agent_iac.box_merged_config(own_text, own_path)`, and turns `ValueError` into
`AnsibleFilterError`. It imports the pure functions from
`ansible_collections.alxb1t.agent_iac.plugins.module_utils.box_config`.

In *Stage the blueprint* of `roles/box/tasks/box.yml`, the block's `vars` add
`box_base_config: "{{ role_path }}/../../blueprints/base/config.yaml"` and
`box_own_config: "{{ box_dir }}/blueprint/config.yaml"`.

| task, in order | does |
|---|---|
| *Merge the deployment's config.yaml over the base* | first in the block, `when: box_own_config is file`: `set_fact` `box_staged_config`, from `lookup('ansible.builtin.file', …)` of both |
| *Stage the blueprint directories* | as today |
| *Stage the blueprint files* | as today, but skips the item `config.yaml` when `box_own_config is file` |
| *Stage the merged config.yaml* | `copy` of `content: "{{ box_staged_config }}"` to `blueprint/config.yaml`, the box user's, `0600`, same `when` as the merge |

With no file of its own, the deployment gets the base file by `src`, byte for byte.

### D2

**The choice.** `kept_config(staged: bytes, copy: bytes, live: bytes) -> str`, in `box_config.py`, is pure. It returns
the text the sync writes as the live file, or `""`, meaning the blueprint's file as it is; empty bytes mean no file.

It returns `""` when any of these holds:

- `staged`, `copy` or `live` is empty, does not parse, or is no mapping;
- the `model` value of `staged` differs from that of `copy`, parsed, not as text;
- `live` has no `model`, or one that is not a mapping of at most 16 values, each key a string, each value a string, a
  number, a boolean or null;
- `live`'s `model` equals `staged`'s.

Else it returns `staged` with `model` set to `live`'s, dumped as [D1](#d1) dumps. "Does not parse" is any exception of
`yaml.safe_load`: the agent writes `live` and `copy`, and a bad tag raises more than `yaml.YAMLError`, e.g.
`!!timestamp x`.

The filter `alxb1t.agent_iac.box_kept_config` takes the list `[staged, copy, live]` of base64 strings and calls it.

### D3

**The tasks**, in the new `roles/box/tasks/model.yml`: one block *Keep the saved model block*, with `become`,
`become_user`, `environment` as `kb.yml` sets them. Its `vars` hold the reader script, `box_read_configs`, and
`box_live_file: "{{ box_config }}/{{ box.name }}/live-config.yaml"`, beside the staged `blueprint` folder.

| task | does |
|---|---|
| *Read the data volume's path* | `podman volume inspect` with the `Mountpoint` format, register `box_data`, no change |
| *Read the config files* | `argv`: `podman unshare python3 -I -c "{{ box_read_configs }}"`, then the staged `config.yaml`, the volume's `.config.yaml.blueprint` and its `config.yaml`; register `box_configs`, no change, `no_log` |
| *Choose the model block to keep* | `set_fact` `box_live_config` from `box_configs.stdout \| from_json \| alxb1t.agent_iac.box_kept_config`, `no_log` |
| *Stage the live config.yaml* | `copy` of `box_live_config` to `box_live_file`, the box user's, `0600`, `changed_when: false`, `no_log`, when not empty |
| *Drop the staged live config.yaml* | `file` `state: absent`, `changed_when: false`, when empty, so no older choice is used |

**The reader** prints one JSON list, a base64 string per argument. It opens with `O_NOFOLLOW` and `O_NONBLOCK`, checks
the open file is regular, and reads at most 1 MiB; a missing file, a link, any other kind or a longer file gives `""`.

`roles/box/tasks/box.yml` imports `model.yml` just before *Copy the blueprint into the volume*. `playbooks/restore.yml`
includes it, `tasks_from: model.yml`, just before its sync, after the import.

### D4

**The sync.** `box-blueprint-sync.sh.j2` passes `{{ box_config }}/{{ box.name }}/live-config.yaml` to the `sh -c` as
`$3`. When it replaces the live file, its source is that file if it is a regular file, else the staged `config.yaml`;
the copy is always the staged `config.yaml`, and the compare that decides to replace is unchanged. After that step it
removes the staged live file, written or not, so a later sync that no choice preceded takes no older one.

The comment before the second `rm -rf` of the copy says "while the entries were copied", which pays card 0007·R2. The
`sh -c` body keeps no single quote.

### D5

The first comment of `blueprints/base/config.yaml` says a deployment's `blueprint/config.yaml` is merged over it. The
first `apply` on `0.5.6` therefore replaces `config.yaml` once on every box: a saved `model` block stays per
[D2](#d2), any other saved setting is reset, and the box restarts.

### D6

**The script**, `contrib/setup-obsidian.sh`: POSIX sh, `set -eu`, run as
`setup-obsidian.sh <KB repo URL> [<vault folder>]`. `<repo>` is the URL's last part, after `/` or `:`, without a
trailing `/` or `.git`.

The script prints `usage:` to stderr and exits `1` on another count of arguments, or a `<repo>` that is empty, starts
with `.` or holds a character outside `A-Za-z0-9_.-`. The vault defaults to `$HOME/Documents/<repo>-vault`.

**Stops**, each before any write, exit `1` with a line naming the reason:

- `uname -s` is not `Darwin`;
- `git --version` fails, as with the stub a Mac has before its Command Line Tools;
- `command -v` finds no `curl` or `shasum`;
- neither `$apps/Obsidian.app` nor `$HOME/Applications/Obsidian.app` is a folder, `apps=/Applications` being a line of
  its own;
- the vault folder holds a `.git`, so it is itself a work tree.

**The steps**, in order:

1. Fetch `main.js`, `manifest.json` and `styles.css` into `mktemp -d "${TMPDIR:-/tmp}/setup-obsidian.XXXXXX"`, removed
   on exit, with `curl -fsSL --proto '=https'` from
   `https://github.com/Vinzent03/obsidian-git/releases/download/2.45.0/<file>`.
2. Hold each to its pin with `shasum -a 256 -c`; a mismatch stops with nothing installed.
3. Make the vault folder, and `git clone -- <URL> <vault>/<repo>`, unless that folder holds a `.git`.
4. Copy the fetched files into `<vault>/.obsidian/plugins/obsidian-git`, again on a later run.
5. Write `data.json` there, and `<vault>/.obsidian/community-plugins.json` as `["obsidian-git"]`, each only if absent.
6. End by telling the client to open `<vault>` as a vault and to trust it.

| file | sha256 |
|---|---|
| `main.js` | `5254eb00e0340bc51040ec35d90bdbb56b0a838d32d107bd259ca9d6a89cefd7` |
| `manifest.json` | `7b2ad18cbd77e197b983e643a1d85052ed831e672259805a65d646f35748e2e3` |
| `styles.css` | `fba5d58915b034f9a16662c75ebea8ee1df1ba1d4441af0b022981d59827bb36` |

`data.json` is `{"basePath": "<repo>", "autoPullInterval": 1, "autoSaveInterval": 5}`. A clone, `data.json` or
`community-plugins.json` found there is left, with a line naming what to set by hand: **Repository folder within the
vault** `<repo>`, pull interval `1`, commit-and-sync interval `5`, the **Git** plugin turned on. The script installs
neither Obsidian nor git.

### D7

`tests/test_obsidian_setup.py` runs a copy of the script with its `apps=/Applications` line pointed into a scratch
folder, with a scratch `HOME` and `TMPDIR`, a local bare repository as the KB and a `PATH` of its own. `uname` and
`curl` are stubs; `git` and `shasum` run for real behind wrappers.

A run that must pass also has the pins in the copy replaced by the stand-ins' hashes. The hash test keeps the real
pins, and `test_the_script_pins_the_release_and_its_hashes` reads them from the script itself.

### D8

- `examples/box/blueprint/config.yaml` is new: `---`, then `model.default: anthropic/claude-haiku-5.5` and no other
  key.
- `examples/box/box.yaml` names `version: v1.0.7`; the test fixtures keep their tag.
- `docs/kb.md` section 2 gives the script first, by `curl -fsSLO` of
  `https://raw.githubusercontent.com/alxb1t/agent-iac/v0.5.6/contrib/setup-obsidian.sh`, then `sh setup-obsidian.sh`
  with the KB's URL. The steps by hand follow, for another system, naming the plugin's release `2.45.0` beside
  **Repository folder within the vault**.
- The same section says an iPhone gets no Obsidian and no git client: the Hermes app's Artifacts show the KB as the
  box holds it, so an edit from Obsidian shows there after the box's next pull.

`docs/kb.md`, `docs/architecture.md` and `docs/host.md` each say:

- the deployment's `config.yaml` is merged over the base;
- the model is named in the `model` block of the deployment's `blueprint/config.yaml`;
- a login is made in Hermes Desktop or at the terminal, and stays through `apply`;
- taking a login's provider out of that block reads as a change and puts the base's provider back.

No menu label of Hermes Desktop is named. The rest each file says today changes where the merge makes it false:
`docs/kb.md`'s paragraphs on a deployment's own files, `docs/architecture.md`'s *Library, not template* and restore
bullets, `docs/host.md`'s sections 6 and 7, and step 4 of `README.md`.

### D9

The `### Upgrade` paragraph of `0.5.6`, under `## [Unreleased]` in `CHANGELOG.md`, says:

- a deployment's `config.yaml` is now merged over the base and may be cut down to what it sets;
- one that names a login's provider in `model` keeps that block;
- the first `apply` resets saved settings other than `model` once;
- where the merge adds to a deployment's `model` block, e.g. the base's `provider`, that first `apply` also replaces a
  saved `model` block;
- run `make apply` before the next `make restore`: a restore runs the sync the last `apply` installed, and the old one
  does not keep a saved `model` block.

The version is `0.5.6` in `galaxy.yml`, `examples/box/requirements.yml`, the bootstrap URL of `docs/host.md` and the
script's URL of `docs/kb.md`. `pyproject.toml` and `uv.lock` are the release's, as in `aa1f2c0`.

### D10

- 0007·R2: the comment is reworded, [D4](#d4).
- 0009·S7: the script sets `basePath` itself, [D6](#d6), and the document names the release beside the label,
  [D8](#d8).
- 0008·S4 and 0008·S5: paid in `0.5.4` by `tests/test_kb_shell.py:257` and `tests/test_kb_shell.py:411`; no task.

## Tests

No test is deleted or merged, and no expectation of an existing test changes.

| layer | file | added | for |
|---|---|---|---|
| unit, pure functions | `tests/test_box_config.py` | `test_a_deployments_mapping_is_merged_key_by_key` · `test_a_list_or_a_plain_value_replaces_the_bases_whole` · `test_a_config_that_is_no_mapping_is_refused_naming_it` | [D1](#d1) |
| unit, pure functions | `tests/test_box_config.py` | `test_a_saved_model_block_is_kept_while_the_blueprints_is_unchanged` · `test_the_blueprints_block_wins` · `test_a_live_block_that_cannot_be_taken_counts_as_none` · `test_a_live_block_equal_to_the_blueprints_leaves_its_file` | [D2](#d2) |
| unit, the example's file over the base | `tests/test_box_config.py` | `test_the_examples_config_names_a_model_and_keeps_the_bases_rest` | [D8](#d8) |
| unit, the tasks read as YAML | `tests/test_plays.py` | `test_the_merge_runs_before_anything_of_the_blueprint_is_staged` · `test_apply_and_restore_choose_the_live_config_before_the_sync` · `test_the_config_tasks_log_no_content_and_report_no_change` | [D1](#d1), [D3](#d3) |
| unit, the reader script run here | `tests/test_plays.py` | `test_the_config_reader_reads_a_regular_file` · `test_the_config_reader_never_follows_a_link` | [D3](#d3) |
| integration, `ansible-playbook` on this machine | `tests/test_plays.py` | `test_ansible_merges_a_deployments_config_with_the_collections_filter` · `test_ansible_stages_the_live_config_with_the_collections_filter` | [D1](#d1), [D3](#d3) |
| unit, the rendered script against stubs | `tests/test_templates.py` | `test_blueprint_sync_writes_the_staged_live_file_and_the_blueprints_copy` · `test_blueprint_sync_leaves_an_unchanged_config_whatever_is_staged` | [D4](#d4) |
| unit, the script against stubs and real git | `tests/test_obsidian_setup.py` | `test_the_script_lays_out_the_vault` · `test_the_script_pins_the_release_and_its_hashes` · `test_a_file_with_another_hash_installs_nothing` · `test_a_second_run_leaves_the_clients_settings` · `test_a_stop_changes_nothing` · `test_a_wrong_argument_prints_usage` · `test_an_app_in_the_home_applications_folder_counts` | [D6](#d6), [D7](#d7) |
| unit, the document against `galaxy.yml` | `tests/test_obsidian_setup.py` | `test_the_kb_document_fetches_the_script_of_the_collections_version` | [D9](#d9) |

The integration tests link the repository into a scratch collections path and set `ANSIBLE_COLLECTIONS_PATH` to it.
They run tasks read from the task files, `owner` and `group` dropped, with each variable they name, `box_base_config`
and `box_configs` included, set by the test's play.

| test | runs |
|---|---|
| `test_ansible_merges_a_deployments_config_with_the_collections_filter` | *Merge the deployment's config.yaml over the base*, *Stage the merged config.yaml* |
| `test_ansible_stages_the_live_config_with_the_collections_filter` | *Choose the model block to keep*, *Stage the live config.yaml*, *Drop the staged live config.yaml* |

They need no `community.general`; `test_the_merge_runs_before_anything_of_the_blueprint_is_staged` covers the file
loop, whose `when` it evaluates for `config.yaml`. They use `short_tmp`, so they skip in a sandbox that refuses a local
socket, as the `test_fetch_*` tests do.

The test's play sets the variables, so the unit tests hold the wiring. The merge-order test renders `box_base_config`
and `box_own_config` and finds the base file and the deployment's; `test_apply_and_restore_choose_the_live_config_before_the_sync`
also finds `box_live_file` to be the sync's `$3`, and the reader's arguments in the order staged, copy, live.

End-to-end runs added: none, as the repo has no browser test (`git ls-files tests` lists no page test). Tests removed:
none.

## Dependencies

None.

## Risks / Trade-offs

- A sync cut off after it removed the copy, e.g. a failed `rsync`, leaves no copy, so the next run takes the
  blueprint's `model` block and the saved one is lost. [D2](#d2) keeps it so: without the copy nothing says what the
  blueprint held.
- The agent may rewrite `config.yaml` between the read and the sync; that rewrite is lost when the sync replaces the
  file.
- A merged or chosen `config.yaml` is dumped anew, so it holds no comment.
- The 1 MiB bound does not bound parse time: a live file built of nested YAML merge keys could stall `apply`. The
  operator stops the run.
- Hermes `v1.0.7` has run nowhere, the shape of a Desktop login comes from the findings, and Obsidian's handling of a
  vault that already holds a plugin was not checked. The final run is their first proof.
- A second run of the script writes the pinned plugin files again, over a plugin the client updated in Obsidian.

## Migration Plan

`apply` once. It replaces `config.yaml` on each box and restarts it, per [D5](#d5); the upgrade note of [D9](#d9)
says what a deployment may change first.

## Verdict

Ready to build.
