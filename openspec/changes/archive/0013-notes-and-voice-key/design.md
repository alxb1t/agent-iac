# Notes and voice key — design

The vault script writes `app.json`, the manifest takes an optional secret, and the base lets a voice call go on to that key. Verdict: ready to build, in the phases of [tasks](tasks.md).

## Context

`contrib/setup-obsidian.sh` writes the Git plugin's `data.json` and `community-plugins.json`, and no `app.json`. Obsidian's default then puts a new note in the vault's root, outside the clone.

The base `config.yaml` sets `voice.gpt_live.auth: subscription`. On Hermes `v1.0.7`, `auto` tries the ChatGPT sign-in, then an OpenAI API key, then a Nous account with paid access, skipping each the box does not hold; read, not run.

`env.j2` writes exactly the manifest's `env` names, and `missing_secrets` requires each one.

## Goals / Non-Goals

- Goal: a note made the default way is in the repository.
- Goal: a deployment may set a voice key, and one that sets none gets the env file it had.
- Non-goal: everything under [Not in this change](proposal.md#not-in-this-change).

## Decisions

| id | decision | because | rejected |
|---|---|---|---|
| [D1](#d1) | the script writes `app.json` where none exists, or where it holds only `{}` | Obsidian writes `{}` at the first open, so a second run repairs an opened vault | leaving every `app.json` |
| [D2](#d2) | any other `app.json` is left, and the script says what to set by hand | a client's own settings are kept | merging keys into it |
| [D3](#d3) | the manifest gains a ninth field, `optional_env` | the name is the runtime's | a fixed name in the role |
| [D4](#d4) | `env.j2` writes each `optional_env` name the secrets hold, after the `env` names | a box with no key gets the same file | writing an empty value |
| [D5](#d5) | the key is `VOICE_TOOLS_OPENAI_KEY` | Hermes reads it for audio alone | `OPENAI_API_KEY`, which also feeds a model provider |
| [D6](#d6) | the base sets `auth: auto`, written out | with the sign-in alone it refuses as `subscription` does | `subscription`, which never reaches a key |
| [D7](#d7) | `docs/kb.md`, `docs/host.md`, `docs/architecture.md` and `AGENTS.md` follow | the documents say what holds | leaving them |
| [D8](#d8) | an `### Upgrade` paragraph for `0.5.8` | the repo's upgrade-note rule | no note |
| [D9](#d9) | card 0012·R1 is paid, card 0000·U1 is not | one line, triggered now | paying 0000·U1, a design change |
| [D10](#d10) | the version is `0.5.8` | each patch so far | a minor |

### D1

The script writes `app.json` after `community-plugins.json`, with `printf`:

```json
{"newFileLocation": "folder", "newFileFolderPath": "<repo>", "attachmentFolderPath": "./"}
```

`<repo>` is the clone's folder. It counts as none when `tr -d '[:space:]'` of the file gives `{}`, so the tests' scratch `PATH` gains `tr`. An empty file is not `{}`, and is left.

Every stop stays before the first write. The header and the last line are unchanged.

### D2

The line starts `left $app as it is;` and names, under **Files and links**: **Default location for new notes** → **In the folder specified below**, **Folder to create new notes in** → `<repo>`, and **Default location for new attachments** → **Same folder as current file**. It is one line of output.

### D3

`MANIFEST_KEYS` holds `optional_env` after `env`. `validate_manifest` checks it as it checks `env`, and refuses each name `env` also lists: `manifest: optional_env names <name>, which env lists`.

`runtimes/hermes.yaml` sets `optional_env: [VOICE_TOOLS_OPENAI_KEY]`. A manifest without the field is refused, as for every field.

### D4

`env.j2`, after the loop over `manifest.env`:

```jinja
{% for name in manifest.optional_env if name in box_secrets %}
{{ name }}={{ box_secrets[name] }}
{% endfor %}
```

`missing_secrets` is unchanged: it requires no `optional_env` name. A secret in neither list is never written. Adding or removing the key changes the env file, which restarts the box once.

### D5

The key is `VOICE_TOOLS_OPENAI_KEY`. `OPENAI_API_KEY` is not offered.

### D6

The comment over `voice` says the call tries the ChatGPT sign-in, then an OpenAI API key when the box holds one. `voice_chat_mode` stays `gpt-live`. A deployment that sets `voice.gpt_live.auth` keeps its value.

### D7

`docs/kb.md` section 2:

- the script's paragraph says it also sets where a new note and an attachment go, writing over an `app.json` of `{}`;
- one sentence says to quit Obsidian before a second run of the script;
- the steps by hand gain a step 4 with the labels of [D2](#d2), as Obsidian 1.15.1 names them;
- one sentence says a note outside the clone's folder is in no repository and is never pushed.

`docs/host.md` section 6 step 5 says:

- the base calls with `auth: auto`: the ChatGPT sign-in first, then an OpenAI API key when one is set, then a Nous account with paid access when one is signed in, billed from its credits;
- the sign-in's call needs a paid ChatGPT plan by OpenAI's list, Plus, Pro, Business, Edu or Enterprise, not Free or Go, as read on 2026-12-19; the sign-in's route is undocumented and may stop;
- the key is billed by OpenAI, about $0.05 a minute of call, plus the model's turns, as read on 2026-12-19;
- to set it: `VOICE_TOOLS_OPENAI_KEY` in the deployment's `secrets.sops.yaml`, then `make apply`;
- with no paid plan, no key and no Nous account with paid access, the call is refused, never billed elsewhere.
- from the first `apply` on `0.5.8`, a call refused on the sign-in is billed to a Nous account with paid access the box has signed in, or to any OpenAI key it holds, the `VOICE_TOOLS_OPENAI_KEY` or one saved for the `openai-api` provider, even when it was set up for model turns, not for voice; a deployment that wants the refusal back sets `voice.gpt_live.auth: subscription` in its `blueprint/config.yaml`, with that text on one line.

The step never says the sign-in's call works: it was not run on a paid plan. Its other sentences stay: the `voice` block a stale dashboard page can drop, the call read on Hermes `v1.0.7`, and `chained`.

`docs/architecture.md` says nine fields, lists `optional_env` after `env`, and its `runtimes/hermes.yaml` sample holds it with a comment. `AGENTS.md`'s vocabulary says a nine-field manifest.

Fix note (2026-12-19, S3): the step also shows the opt-out as nested keys, since the dotted text pasted as one line is a new key that changes nothing.

### D8

The paragraph says:

- the base `config.yaml` changed, so the first `apply` replaces a box's `config.yaml` once, unless its deployment sets `voice.gpt_live.auth`: a saved `model` block stays, other saved settings reset, the box restarts;
- a deployment that sets `voice.gpt_live.auth` keeps its value;
- from that `apply`, a call refused on the sign-in is billed to a signed-in Nous account with paid access, or to any OpenAI key the box holds, even one set up for model turns; `voice.gpt_live.auth: subscription` in the deployment's `blueprint/config.yaml`, with that text on one line, keeps the refusal of `0.5.7`;
- reload a dashboard page left open through that `apply`: a save from it can write the old file back, and no later `apply` repairs it;
- a key put by hand in the volume's `.env` goes into `secrets.sops.yaml` as `VOICE_TOOLS_OPENAI_KEY`, and its line is then taken out of that `.env` by hand, or each archive keeps carrying it;
- Hermes `v1.0.7`'s order was read, not run, and the sign-in's call on a paid plan was not run.

Fix note (2026-12-19, S3): the paragraph also says the opt-out is written as nested keys, not as one dotted line.

### D9

`openspec/changes/archive/0012-voice-live/design.md` says the one code change is the merge keeping the base's mapping under an empty key. It no longer names `tests/test_box_config.py` among the unedited readers.

### D10

`0.5.8` stands in `galaxy.yml`, `pyproject.toml`, `uv.lock`, `examples/box/requirements.yml`, the bootstrap URL of `docs/host.md` and the script's URL of `docs/kb.md`.

## Tests

Each test goes to the lowest layer that can fail: the validator and the templates in unit tests, the script by running it on the scratch Mac.

| layer | test file | added | step added to |
|---|---|---|---|
| unit | `tests/test_box_schema.py` | `test_a_malformed_optional_env_is_refused`, `test_a_name_in_both_env_lists_is_refused`, `test_an_optional_secret_is_not_required` | `test_hermes_manifest_is_valid` |
| unit | `tests/test_templates.py` | none | `test_env_file_holds_the_manifest_env_and_nothing_else` |
| script | `tests/test_obsidian_setup.py` | `test_an_app_json_that_holds_no_setting_is_written_over` | `test_the_script_lays_out_the_vault`, `test_a_second_run_leaves_the_clients_settings` |
| unit | `tests/test_blueprint.py` | none | none |
| end-to-end | none | none: the repo has no browser, so 0 runs | none |

After the build, `git grep -n -E 'def test_(a_malformed_optional_env|a_name_in_both|an_optional_secret|an_app_json)' -- tests` prints the added functions, 4 of them. A missing `optional_env` is already held by `test_each_missing_manifest_key_is_named`, over `MANIFEST_KEYS`.

A stop writes no `app.json`: `test_a_stop_changes_nothing` and `test_a_file_with_another_hash_installs_nothing` already compare the whole tree.

| removed test | carried by |
|---|---|
| `test_the_base_config_turns_on_a_voice_call_on_the_sign_in_alone` | renamed to `test_the_base_config_turns_on_a_voice_call_that_tries_the_sign_in_first`, with its assertion, `auth` now `auto` |

## Dependencies

None.

## Risks / Trade-offs

- `auto` can bill an OpenAI key or a signed-in Nous account. `docs/host.md` says so.
- Hermes' order and Obsidian's keys were read, not run.
- A vault open in Obsidian during a run may keep its old settings until it is reopened; not run.
- An optional secret left with no value is written as `None`, as an `env` name is today.

## Migration Plan

The first `apply` on `0.5.8` replaces a box's `config.yaml` once, unless its deployment sets `voice.gpt_live.auth`, per [D8](#d8). A vault whose `app.json` is absent or `{}` is repaired by running the script again.

## Verdict

Ready to build, in the phases of [tasks](tasks.md).
