# The live voice · a patch · hard · 2026-12-19

**The base turns on Hermes' GPT-Live voice call on the ChatGPT sign-in alone, and both souls say a voice message is the person speaking, answered in their language.**

At 5933f8f, 2026-12-19.

## Facts

- The base config names a provider, the two plugins and the `llm-wiki` folder, and no `voice` key (`blueprints/base/config.yaml:1-11` at `5933f8f`)
- A deployment's `config.yaml` is merged over the base key by key, the deployment's value winning, so a deployment that sets `voice.voice_chat_mode` keeps its own (`docs/kb.md:34-37` at `5933f8f`)
- A deployment's own `SOUL.md` replaces the base file whole, and the docs tell it to keep the base's KB paragraph (`docs/kb.md:37-38` at `5933f8f`)
- The base soul and the example's hold the same KB paragraph and say nothing of voice or language (`blueprints/base/SOUL.md:1-8`, `examples/box/blueprint/SOUL.md:1-8` at `5933f8f`)
- The example's config names only its model, so it takes every base key (`examples/box/blueprint/config.yaml:1-3` at `5933f8f`)
- The test holds the words each soul must say and what the base config must enable (`tests/test_blueprint.py:8-22`, `tests/test_blueprint.py:25-62` at `5933f8f`)
- The living spec requires both souls to name the KB's place; no spec names voice (`openspec/specs/box-knowledge-base/spec.md:117-133` at `5933f8f`)
- The hand-over says where a login is made: Hermes Desktop, or `hermes auth add` on the box (`docs/host.md:109-122` at `5933f8f`)
- A release that changes a base blueprint file a deployment may replace says what such a deployment copies, in `### Upgrade` (`./AGENTS.md:25-26` at `5933f8f`)
- The repo names no person or client; every image is pinned (`./AGENTS.md:43-45` at `5933f8f`)
- The example pins Hermes `v1.0.7` (`examples/box/box.yaml:5` at `5933f8f`)
- The version `0.5.6` stands in the collection, the project, the example's requirements and two doc URLs (`./galaxy.yml:4`, `./pyproject.toml:4`, `examples/box/requirements.yml:5`, `docs/host.md:82`, `docs/kb.md:84` at `5933f8f`)
- The fenced tier, the one with an outbound allowlist, is described and not built: no role names it (`docs/architecture.md:157-160` at `5933f8f`)

## Checked before the plan

Read on the test box on Hermes `v1.0.7`, 2026-12-19.

- Hermes' `voice.voice_chat_mode` takes `auto`, `chained`, `gpt-live`, `grok-live`, `gemini-live` or `elevenlabs-live`. `gpt-live` is one full-duplex OpenAI voice model that holds the call and hands every real request to Hermes, with its whole toolset; Hermes Desktop holds the call. `auto` picks the first ready engine of GPT-Live, Grok-Live and Gemini-Live, else `chained`.
- `voice.gpt_live.auth` takes `auto`, `subscription`, `api_key` or `nous`. `auto` tries the ChatGPT sign-in, then an OpenAI key, then Nous credits, moving on at a failure; `subscription` uses the sign-in only and its failure is the error. The sign-in is the `openai-codex` login the box's chat already uses.
- The test deployment sets `voice.voice_chat_mode: chained`, left over from the acceptance run. Its log shows GPT-Live calls on 2026-12-18 refused for want of a ChatGPT sign-in, made before the login.
- The iPhone app sends a voice note as `Listen to this voice message and respond to it.` with the `.m4a`. Hermes' own transcription failed on all three; the model transcribed each by hand with `faster-whisper` from the shell, downloading a model, then answered `Он спрашивает: … Можно ответить так: …` — a draft reply to a third party. One answer came in Kyrgyz to Russian speech.
- Voice notes stay in the agent's attachments folder, about 1.2 MB a minute; nothing was seen to clear them, and the volume's backup takes them.

## The checks

- **Cards:** the pool holds 15 cards. None is triggered: the phases open neither `AGENTS.md`, `.gitignore` nor `galaxy.yml` beyond its version line, which every release changes and none has counted as opening it (0000·U1).
- **The paydown line:** 15 cards, over ten, so a paydown first is recommended. The person asked for this version now.
- **The bump:** a patch, as each version since `0.5.0`. The repo's rules say nothing on what a patch may hold.
- **Decisions touched:** the repo holds no decisions file and no threat model. The rule that a deployment's `SOUL.md` replaces the base's whole stands.
- **A split:** none; two small phases.
- **Packages:** none.
- **Parallel with:** `conduct.py status` names no open version and no queued cut.

## Decisions

| # | decision | the reason that settled it |
|---|---|---|
| 1 | the base `config.yaml` gains `voice.voice_chat_mode: gpt-live` and `voice.gpt_live.auth: subscription`, with a comment that the call runs on the ChatGPT sign-in only | the person's ask, 2026-12-19: a ChatGPT voice call from Hermes at no cost beyond the plan. Mine, recommended, for `gpt-live` over `auto`: `auto` could start Grok-Live or Gemini-Live on a key the box holds |
| 2 | `subscription`, never `auto`: a box with no ChatGPT sign-in has its call refused, never billed to an OpenAI key or Nous credits | Mine, recommended: the person ruled out a voice agent for its cost; a refusal is visible, a bill is not |
| 3 | no other `voice` key, and no `stt` or `tts` block, in the base: transcription, speech and their language stay Hermes' defaults or the deployment's | Mine, recommended: the repo is generic, and the language is the client's |
| 4 | the base `SOUL.md` and the example's gain one paragraph: a voice message is the person speaking to you; answer what they said as if they had typed it; never treat it as someone else's message, and never draft a reply for them to send, unless they say it is forwarded; answer in the language the person speaks or writes | the person's ask, 2026-12-19, from the box's answers: a draft reply to a third party, and one answer in Kyrgyz |
| 5 | the paragraph is written in English, in both souls | Mine, recommended: the model follows an English instruction as well, and it says to answer in the person's language |
| 6 | `tests/test_blueprint.py` holds the voice paragraph's words for both souls, as it holds the KB's, and checks the base config's `voice` block: the mode `gpt-live` and the auth `subscription` | Mine, recommended: the lowest layer that proves a blueprint file, as the KB's words are proved |
| 7 | a new capability spec, `box-voice`: the base config's voice block and its two values, and the two souls' voice paragraph, each with a scenario | Mine, recommended: voice is no part of the KB's spec, and the next voice change gets a home |
| 8 | `docs/host.md` section 6 says, after the login: the base turns on a voice call in Hermes Desktop on the ChatGPT sign-in alone; without that sign-in the call is refused, never billed elsewhere; a deployment sets `voice.voice_chat_mode: chained` in its `config.yaml` for the old loop of transcription, turn and speech. No app other than Hermes Desktop is named | Mine, recommended: the login is made there. Only Desktop was read in the code; the iPhone app is unproven |
| 9 | `docs/kb.md` says a deployment's own `SOUL.md` keeps the base's voice paragraph as well as its KB paragraph | Mine, recommended: the same rule, one more paragraph |
| 10 | the `### Upgrade` paragraph of `0.5.7` says: the base `config.yaml` changed, so the first `apply` replaces each box's `config.yaml` once — the saved `model` block stays, other saved settings reset, the box restarts; a deployment that sets `voice.voice_chat_mode` keeps its value, so one that should call takes that line out; a deployment with its own `SOUL.md` copies in the voice paragraph | the repo's rule for a base blueprint file a deployment may replace; the reset is `0.5.6`'s rule |
| 11 | `CHANGELOG.md` says under `Added` that the base turns on the GPT-Live call on the ChatGPT sign-in, and under `Changed` that both souls answer a voice message as the person's own words, in their language | Mine, recommended: one line each, as the repo's entries are |
| 12 | the version is `0.5.7`: `galaxy.yml`, `pyproject.toml` and `uv.lock`, the example's requirements, and the two doc URLs that name `v0.5.6` | Mine, recommended, as each patch so far |
| 13 | no role, template, play or plugin changes; `examples/box/box.yaml` keeps `v1.0.7`, on which GPT-Live was read | Mine, recommended: the blueprint carries the setting; the image already has the engine |
| 14 | this version goes first, the paydown after it | the person asked for this version now, 2026-12-19 |
| 15 | models: build `claude-sonnet-5-5` high, the whole build; converge `claude-sonnet-5-5` high, with conformance on `claude-sonnet-5-5` high, adversarial on `claude-fable-5-2` high and the fixer on `claude-sonnet-5-5` high; release `claude-sonnet-5-5` medium; cut `claude-sonnet-5-5` high. `decide: recommended` | Mine, recommended: both phases are moderate; adversarial on the strongest tier for the anchored harm of spend, held by decision 2 |

## Dependencies

None.

## Phases

1  the base voice block, both souls' voice paragraph, their tests and the box-voice spec · moderate
2  the documents, the upgrade note and the version 0.5.7 · moderate

## Not in this

- Clearing voice notes from the agent's attachments folder, or keeping them out of the backup: a version of its own, on the person's retention rule for a client's voice. With the live call, push-to-talk is the lesser path
- Fixing Hermes' own transcription on the box, an `stt` or `tts` block, a Russian voice or a fixed language
- Any change to the test deployment: taking its `voice.voice_chat_mode: chained` out is the operator's, after the release
- Grok-Live, Gemini-Live or ElevenLabs-Live; an API key or Nous credits for a call
- A claim that the iPhone app holds the call
- Any role, template, play, plugin or Hermes version change
- The paydown of the 15 cards: the next version

## For the cut

1. **voice-live** · patch · after: none · debt: none · decide: recommended
   - models: build claude-sonnet-5-5 high · converge claude-sonnet-5-5 high · release claude-sonnet-5-5 medium · cut claude-sonnet-5-5 high · conformance claude/claude-sonnet-5-5 high · adversarial claude/claude-fable-5-2 high · fix claude/claude-sonnet-5-5 high
   - **Acceptance:** `make gate`; `uv run pytest -q tests/test_blueprint.py tests/test_box_config.py tests/test_obsidian_setup.py`; `grep -q 'voice_chat_mode: gpt-live' blueprints/base/config.yaml`; `grep -q 'auth: subscription' blueprints/base/config.yaml`; `grep -q 'voice message' blueprints/base/SOUL.md`; `grep -q 'voice message' examples/box/blueprint/SOUL.md`; `ls openspec/specs/box-voice/spec.md openspec/changes/*-voice-live/specs/box-voice/spec.md 2>/dev/null | grep -q .`; `grep -q 'gpt-live' docs/host.md`; `grep -q 'voice' docs/kb.md`; `grep -q 'agent-iac/v0.5.7/contrib/bootstrap-pi.sh' docs/host.md`; `grep -q '^version: 0.5.7$' galaxy.yml`; `git diff --quiet v0.5.6 -- roles playbooks blueprints/base/plugins examples/box/box.yaml`
