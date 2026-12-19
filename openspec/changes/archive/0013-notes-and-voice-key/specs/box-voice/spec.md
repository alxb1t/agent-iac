## ADDED Requirements

### Requirement: The base turns on a voice call that tries the ChatGPT sign-in first
The base `config.yaml` SHALL set `voice.voice_chat_mode` to `gpt-live` and `voice.gpt_live.auth` to `auto`, which
tries the ChatGPT sign-in, then an OpenAI API key, then a Nous account with paid access, skipping each the box does
not hold. It SHALL hold no other `voice` key, no `stt` block and no `tts` block.

#### Scenario: The base config names the engine and the auth
- **WHEN** the base `config.yaml` is read
- **THEN** its `voice` block is `voice_chat_mode: gpt-live` with `gpt_live.auth: auto`, and nothing else
- **AND** it holds no `stt` and no `tts` block

#### Scenario: An empty voice key keeps the base's block
- **WHEN** a deployment's `config.yaml` holds a `voice` key with no value under it
- **THEN** the merged `config.yaml` holds the base's `voice` block

## REMOVED Requirements

### Requirement: The base turns on a voice call on the ChatGPT sign-in alone

**Reason:** a refused sign-in now goes on to a key a deployment may set; replaced by *The base turns on a voice call
that tries the ChatGPT sign-in first*.
**Migration:** a deployment that wants the sign-in alone sets `voice.gpt_live.auth: subscription` in its
`blueprint/config.yaml`.
