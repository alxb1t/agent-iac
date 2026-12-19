---
bump: patch
version: v0.5.7
---

# Voice live

The base turns on Hermes' GPT-Live voice call on the ChatGPT sign-in alone, and both souls say a voice message is the person speaking, answered in their language.

Reading map: [design](design.md) the decisions and the exact texts, [tasks](tasks.md) the phases.

## Why

A person wants to talk to their box on the ChatGPT plan they already pay for. Hermes has that engine, and the base does not turn it on.

A voice message was also read as someone else's: the box drafted a reply to a third party, and once answered Russian speech in Kyrgyz. Neither soul says what a voice message is.

## What Changes

- **The base turns on a voice call on the ChatGPT sign-in alone** (new, `box-voice`): the base `config.yaml` sets `voice.voice_chat_mode: gpt-live` and `voice.gpt_live.auth: subscription`.
- **The agent is told how to take a voice message** (new, `box-voice`): the base `SOUL.md` and the example's gain the same paragraph.
- `docs/host.md` and `docs/kb.md` say both, `CHANGELOG.md` says what a deployment copies, and the version is `0.5.7`.

## Capabilities

### New Capabilities

- `box-voice`: the voice call the base turns on, and how a soul takes a voice message.

### Modified Capabilities

## Impact

- Blueprint: `blueprints/base/config.yaml`, `blueprints/base/SOUL.md`, `examples/box/blueprint/SOUL.md`.
- Tests: `tests/test_blueprint.py`.
- Documents and version: `docs/host.md`, `docs/kb.md`, `CHANGELOG.md`, `galaxy.yml`, `pyproject.toml`, `uv.lock`, `examples/box/requirements.yml`.
- Data: the first `apply` on `0.5.7` replaces each box's `config.yaml` once and restarts the box.

## Not in this change

- Clearing voice notes from the agent's attachments folder, or keeping them out of the backup: a version of its own, on the person's retention rule for a client's voice. With the live call, push-to-talk is the lesser path
- Fixing Hermes' own transcription on the box, an `stt` or `tts` block, a Russian voice or a fixed language
- Any change to the test deployment: taking its `voice.voice_chat_mode: chained` out is the operator's, after the release
- Grok-Live, Gemini-Live or ElevenLabs-Live; an API key or Nous credits for a call
- A claim that the iPhone app holds the call
- Any role, template, play, plugin or Hermes version change
- The paydown of the debt cards: the next version
