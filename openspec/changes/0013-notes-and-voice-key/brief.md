# notes in the clone and a key for the voice call · a patch · hard · 2026-12-19

**The script's vault puts a new note inside the KB clone, and a voice call refused on the ChatGPT sign-in goes on to an OpenAI API key a deployment may set.**

At f65c28a, 2026-12-19.

## Facts

- The script writes the Git plugin's `data.json` and `community-plugins.json` only where none exists, and prints what to set by hand where one does; it writes no `app.json` (`contrib/setup-obsidian.sh:55-67` at `f65c28a`)
- Every stop of the script comes before its first write (`contrib/setup-obsidian.sh:24-31`, `contrib/setup-obsidian.sh:48` at `f65c28a`)
- The script's tests hold the vault's layout, a stop that changes nothing and a second run that leaves the client's settings (`tests/test_obsidian_setup.py:128`, `tests/test_obsidian_setup.py:223`, `tests/test_obsidian_setup.py:236` at `f65c28a`)
- `docs/kb.md` section 2 gives the script, then three steps by hand; none names where a new note goes (`docs/kb.md:79-104` at `f65c28a`)
- The installed Obsidian 1.15.1 keeps `newFileLocation` (`root` by default, or `current`, `folder`), `newFileFolderPath` (default `/`) and `attachmentFolderPath` (default `/`; `./` is the current file's folder) in the vault's `app.json`; its English labels are **Default location for new notes**, **In the folder specified below**, **Folder to create new notes in**, **Default location for new attachments** and **Same folder as current file**. Read from the app's bundle on the operator's Mac, not run; the line it bears on (`contrib/setup-obsidian.sh:1-3` at `f65c28a`)
- The base `config.yaml` sets `voice.voice_chat_mode: gpt-live` and `voice.gpt_live.auth: subscription` (`blueprints/base/config.yaml:11-15` at `f65c28a`)
- Hermes `v1.0.7`'s `speech/voice/live_auth.py`, read on GitHub at the tag: `auto`, also what an unset value means, tries the ChatGPT sign-in, then an OpenAI API key, then a Nous account with paid access, skipping each the box does not hold; any failure moves on; the last one's failure is the error. With the sign-in alone, `auto` tries the sign-in alone, and its refusal is the same message as under `subscription`: "Add an OpenAI API key to keep talking (billed per minute by OpenAI)". Read, not run; the line it bears on (`blueprints/base/config.yaml:15` at `f65c28a`)
- Hermes `v1.0.7` reads the voice key as `VOICE_TOOLS_OPENAI_KEY`, then `OPENAI_API_KEY` under its `openai-api` provider (`tools/tool_backend_helpers.py`, `resolve_openai_audio_api_key_source`); its docs name `VOICE_TOOLS_OPENAI_KEY` for Whisper and OpenAI TTS. Its defaults leave TTS on `edge` and STT unset, "Nous if signed in, else local", so the key changes neither pick. Read, not run; the line it bears on (`runtimes/hermes.yaml:6-12` at `f65c28a`)
- The runtime's `env` list is fixed, and `env.j2` writes exactly those names; every one is required by `missing_secrets` (`runtimes/hermes.yaml:6-12`, `roles/box/templates/env.j2:1-3`, `plugins/module_utils/box_schema.py:134-138` at `f65c28a`)
- The manifest has eight keys, validated as a closed set; `AGENTS.md`, `docs/architecture.md` and the living spec say "eight" (`plugins/module_utils/box_schema.py:16`, `./AGENTS.md:54`, `docs/architecture.md:61`, `openspec/specs/box-contracts/spec.md:64` at `f65c28a`)
- The env file notifies *Restart the box* when it changes (`roles/box/tasks/box.yml:22-30` at `f65c28a`)
- `docs/host.md` section 6 step 5 says the call runs "on the ChatGPT sign-in alone … Without that sign-in the call is refused, never billed elsewhere" (`docs/host.md:121-127` at `f65c28a`)
- OpenAI's pages, read 2026-12-19: voice is listed for Plus, Pro, Business, Edu and Enterprise, with no Free or Go (learn.chatgpt.com/docs/features/voice, /docs/pricing); on a plan, voice in Desktop "uses your existing Codex usage budget at $0.05 per minute"; on the API, `gpt-live-1.1` is $0.05 a minute of active audio and $0.02 a minute of standby, billed per second, the model's turns billed apart (developers.openai.com/api/docs/pricing, /guides/live). No page says a Free plan gets a 404; the line it bears on (`docs/host.md:121` at `f65c28a`)
- The collection is `0.5.7` (`galaxy.yml:4` at `f65c28a`); no `THREAT_MODEL.md` and no `docs/decisions.md` at the ref (`./AGENTS.md:1-3` at `f65c28a`)
- The debt pool holds 16 cards; 0012·R1's trigger is "now" (`openspec/changes/archive/` holds its design); 0000·U1's is "the next version that opens" `AGENTS.md` (`./AGENTS.md:54` at `f65c28a`)

## Decisions
| # | decision | the reason that settled it |
|---|---|---|
| 1 | `contrib/setup-obsidian.sh` writes `.obsidian/app.json` as `{"newFileLocation": "folder", "newFileFolderPath": "<repo>", "attachmentFolderPath": "./"}`, `<repo>` the clone's folder, where no `app.json` exists; a new note then lands in the clone, and an attachment beside its note. | The person, Q1: a note made the default way lands in the vault's root, in no repository (F18); the keys are the ones Obsidian 1.15.1's bundle holds. |
| 2 | An `app.json` whose whole content is `{}`, with any whitespace, counts as none and is written over; any other `app.json` is left as it is, and the script prints, in its own line, the settings to set by hand: **Files and links** → **Default location for new notes** → **In the folder specified below**, **Folder to create new notes in** → `<repo>`, and **Default location for new attachments** → **Same folder as current file**. | The person, Q2: Obsidian writes `{}` at the first open, so a vault already opened is repaired by a second run, and a client's own settings are kept. |
| 3 | The script keeps its rules: every stop before the first write; `app.json` is written after `community-plugins.json`, with `printf`, as the other files; the script's header and its last line are unchanged. | The person, Q2: the rules of `v0.5.6`. |
| 4 | `tests/test_obsidian_setup.py` holds: a first run writes that `app.json`; an `app.json` of `{}` is written over; any other `app.json` is left byte for byte, and the run prints **Default location for new notes**; a stop writes no `app.json`. | The person, Q1, Q2. |
| 5 | `docs/kb.md` section 2: the script's paragraph says it also sets where a new note and an attachment go; the steps by hand gain a step 4 naming **Files and links**, **Default location for new notes**, **In the folder specified below**, **Folder to create new notes in** (the clone's folder) and **Default location for new attachments** → **Same folder as current file**, as Obsidian 1.15.1 names them; and one sentence says a note outside the clone's folder is in no repository and is never pushed. | The person, Q3. |
| 6 | The base `config.yaml` sets `voice.gpt_live.auth: auto`, written out; its comment says the call tries the ChatGPT sign-in, then an OpenAI API key when the box holds one. `voice_chat_mode` stays `gpt-live`. | The person, Q4: on Hermes `v1.0.7`, `auto` with the sign-in alone fails with the same message as `subscription` and bills nothing else; read, not run. |
| 7 | The key's name is `VOICE_TOOLS_OPENAI_KEY`; `OPENAI_API_KEY` is not offered. | The person, Q5: Hermes reads it for audio alone; `OPENAI_API_KEY` also feeds its `openai-api` provider. |
| 8 | The manifest gains a ninth field, `optional_env`: a list of environment variable names, validated as `env` is, none of them also in `env`; `runtimes/hermes.yaml` sets `optional_env: [VOICE_TOOLS_OPENAI_KEY]`. `validate_manifest` refuses a manifest without it, as for every field. | The person, Q6: the name is the runtime's, so it lives in the runtime's manifest. |
| 9 | `env.j2` writes each `env` name, then each `optional_env` name the decrypted secrets hold, in the manifest's order; `missing_secrets` requires no `optional_env` name; a secret named in neither list is never written. A box whose secrets lack the key gets the same env file as on `0.5.7`, so `apply` reports no change and restarts nothing; adding or removing the key changes the file and restarts the box once. | The person, Q6: optional, and idempotent. |
| 10 | Tests: `tests/test_box_schema.py` holds `optional_env`'s validation (a list of names; a name also in `env` is refused; a missing field is refused) and that `missing_secrets` needs no optional name; `tests/test_templates.py` holds that the env file has the optional line when the secret is there and is the `env` names alone when it is not. | The person, Q6. |
| 11 | "eight" becomes "nine" where the manifest is counted: `AGENTS.md`'s vocabulary, `docs/architecture.md` (the field list and the `runtimes/hermes.yaml` sample, with `optional_env` and a comment) and the living spec `box-contracts` through the change's spec delta. | The person, Q6. |
| 12 | Card 0012·R1 is paid: `openspec/changes/archive/0012-voice-live/design.md` says the one code change is the merge keeping the base's mapping under an empty key, and takes `tests/test_box_config.py` out of the unedited readers. Card 0000·U1 is not paid. | The person, Q7: 0012·R1 is one line, triggered now; 0000·U1 is sized a design change. |
| 13 | `docs/host.md` section 6 step 5 says: the base calls with `auth: auto`, the ChatGPT sign-in first, then an OpenAI API key when one is set, then a Nous account with paid access when one is signed in, billed from its credits; the sign-in's call needs a paid ChatGPT plan by OpenAI's list, Plus, Pro, Business, Edu or Enterprise, not Free or Go, as read on 2026-12-19; the sign-in's route is undocumented and may stop; the key is billed by OpenAI, about $0.05 a minute of call, plus the model's turns, as read on 2026-12-19; how to set it: `VOICE_TOOLS_OPENAI_KEY` in the deployment's `secrets.sops.yaml`, then `make apply`; with neither key nor paid plan the call is refused, never billed elsewhere. The step never says the sign-in's call works: it was not run on a paid plan. | The person, Q8. |
| 14 | `CHANGELOG.md`'s `### Upgrade` for `0.5.8`: the base `config.yaml` changed, so the first `apply` replaces each box's `config.yaml` once — a saved `model` block stays, other saved settings reset, the box restarts; a deployment that sets `voice.gpt_live.auth` keeps its value; a key put by hand in the volume's `.env` goes into `secrets.sops.yaml` as `VOICE_TOOLS_OPENAI_KEY`, and its line is then taken out of that `.env` by hand, or each archive keeps carrying it. The entry says "read" or "not run" where it holds: the sign-in's call on a paid plan was not run. | The person, Q9. |
| 15 | The collection is `0.5.8`: `galaxy.yml`, `pyproject.toml`, the example, the bootstrap URL in `docs/host.md` and the script's URL in `docs/kb.md`. | The person, Q10. |
| 16 | Three phases, all moderate, no `**HUMAN` phase; models as `v0.5.6`, the build on Sonnet 5.5 high. | The person, Q10. |
| C1 | decided by the cutter: the refusal sentence of `docs/host.md` reads "with no paid plan, no key and no Nous account with paid access" | `auto` also tries a signed-in Nous account and bills it, as decision 13 itself says, so "neither key nor paid plan" alone would be false |
| C2 | decided by the cutter: the `### Upgrade` paragraph says a deployment that sets `voice.gpt_live.auth` keeps its value and this release's change does not replace its box's `config.yaml` | its merged file is the same bytes as before, so decision 14's "each box's `config.yaml`" would be false for it |
| C3 | decided by the cutter: the `### Upgrade` paragraph also says to reload a dashboard page left open through that `apply` | a save from a stale page can write the old `voice` block back, which no later `apply` repairs, as the `0.5.7` note says |
| C4 | decided by the cutter: the paragraph's first sentence reads "replaces a box's `config.yaml` once, unless its deployment sets `voice.gpt_live.auth`" | the second review: with decision 14's "each box's" the paragraph contradicts itself |

## Dependencies

None.

## Phases

1  the optional secret in the manifest and the env file · moderate
2  the vault's app.json and its tests · moderate
3  the base's voice auth, the documents, the upgrade note, card 0012·R1 and the version 0.5.8 · moderate

## Not in this

- Proving the sign-in's call on a paid ChatGPT plan: the operator checks it on the first client's box
- `OPENAI_API_KEY`, or any other optional name
- An optional host secret, or an optional `box.yaml` key
- Card 0000·U1 and the rest of the debt pool: after the final run
- A Desktop "Screen" (F19): after v1
- Any change to the Git plugin's pin or its settings

## For the cut

1. **notes-and-voice-key** · patch · after: none · debt: [0012·R1] · decide: recommended
   - models: build claude-sonnet-5-5 high · converge claude-sonnet-5-5 high · release claude-sonnet-5-5 medium · cut claude-sonnet-5-5 high · build-moderate claude-sonnet-5-5 high · conformance claude/claude-sonnet-5-5 high · adversarial claude/claude-fable-5-2 high · fix claude/claude-sonnet-5-5 high
   - **Acceptance:** `make gate`; `uv run pytest -q tests/test_box_schema.py tests/test_templates.py tests/test_obsidian_setup.py tests/test_blueprint.py`; `sh -n contrib/setup-obsidian.sh`; `grep -q 'newFileLocation' contrib/setup-obsidian.sh`; `grep -q 'optional_env' runtimes/hermes.yaml`; `grep -q 'VOICE_TOOLS_OPENAI_KEY' docs/host.md`; `grep -q 'auth: auto' blueprints/base/config.yaml`; `grep -q 'Default location for new notes' docs/kb.md`; `grep -q 'agent-iac/v0.5.8/contrib/bootstrap-pi.sh' docs/host.md`; `grep -q '^version: 0.5.8$' galaxy.yml`
