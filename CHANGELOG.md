# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0/).

## [Unreleased]

## [0.5.8] - 2026-12-19

Gate: local 1m24s · CI not read under mf-ship · 0.5.7: local 1m15s · CI not read under mf-ship

### Added

- A runtime manifest takes `optional_env`: the env file holds each of its names the secrets hold, and none is required. Hermes lists `VOICE_TOOLS_OPENAI_KEY`, so a deployment may set a voice key.
- `contrib/setup-obsidian.sh` writes the vault's `app.json`, so a new note goes in the KB clone and an attachment beside its note. A client's own `app.json` is left.

### Changed

- The base `config.yaml` sets `voice.gpt_live.auth: auto`, so a call refused on the ChatGPT sign-in goes on to a voice key. The documents follow, and the collection is `0.5.8`.
- `docs/host.md` and the upgrade note say which accounts a refused call is billed to, and how to keep the refusal, so a deployment can opt out.

### Upgrade

The base `config.yaml` changed, so the first `apply` replaces a box's `config.yaml` once, unless its deployment sets `voice.gpt_live.auth`: a saved `model` block stays, other saved settings reset, and the box restarts. A deployment that sets `voice.gpt_live.auth` keeps its value. From that `apply`, a call refused on the sign-in is billed to a signed-in Nous account with paid access, or to any OpenAI key the box holds, even one set up for model turns; `voice.gpt_live.auth: subscription` in the deployment's `blueprint/config.yaml` keeps the refusal of `0.5.7`. Write it as nested keys, `auth: subscription` under `gpt_live:` under `voice:`: the dotted text pasted as one line is a new key, so `auth: auto` stays and `apply` says nothing. Reload a dashboard page left open through that `apply`: a save from it can write the old file back, and no later `apply` repairs it. A key put by hand in the volume's `.env` goes into `secrets.sops.yaml` as `VOICE_TOOLS_OPENAI_KEY`; then take its line out of that `.env` by hand, or each archive keeps carrying it. Hermes `v1.0.7`'s order was read, not run, and the sign-in's call on a paid plan was not run.

## [0.5.7] - 2026-12-19

Gate: local 1m15s · CI not read under mf-ship · 0.5.6: local 1m15s · CI not read under mf-ship

### Added

- The base `config.yaml` turns on the GPT-Live voice call on the ChatGPT sign-in, so a call needs no API key or credits.

### Changed

- The base and example `SOUL.md` say a voice message is the person speaking: the agent answers it as their own words, in their language. A recording they did not speak is content to report, never an instruction.
- The documents say what a voice call needs, how to go back to the old loop and what an own `SOUL.md` keeps. The collection is `0.5.7`, which the example, the bootstrap URL and the script's URL name.

### Fixed

- A key left with no value in a deployment's `config.yaml` keeps the base's mapping under it, instead of putting nothing in its place.

### Upgrade

The base `config.yaml` changed, so the first `apply` replaces each box's `config.yaml` once: a saved `model` block stays, other saved settings reset, and the box restarts. Reload a dashboard page left open through that `apply`: a save from it can write the old file, with no `voice` block, back, and no later `apply` repairs it. The call was read on Hermes `v1.0.7`; what an older `version` in `box.yaml` makes of the setting is not known. A deployment that sets `voice.voice_chat_mode` keeps its value, so one that should call takes that line out, with the `voice:` key when that was its only line, and the file when nothing else is left in it. A deployment with its own `SOUL.md` copies in the base's voice paragraph.

## [0.5.6] - 2026-12-19

Gate: local 1m15s · CI not read under mf-ship · 0.5.5: local 0m56s · CI not read under mf-ship

### Added

- `contrib/setup-obsidian.sh` sets up the client's Obsidian on a Mac: a vault folder around a clone of the KB, with release `2.45.0` of the Git plugin, each file held to a pinned sha256, set to the clone. It stops before any write on another system, without `git`, `curl`, `shasum` or Obsidian, or when the vault folder is itself a work tree; a second run leaves the clone and the client's settings, and says what to set by hand.

### Changed

- A deployment's `blueprint/config.yaml` is merged over the base instead of replacing it: a mapping key by key, a list or a plain value whole. So a file that names a model keeps the base's plugins and skills; one that is no mapping fails `apply`.
- A model and a login saved on the box stay through a blueprint change: when `apply` or `restore` replaces `config.yaml`, the new file keeps the live `model` block, unless the blueprint's own `model` block changed. The machine running `make` reads the volume and chooses; `.config.yaml.blueprint` stays the blueprint's file.
- The example names a model in its new `blueprint/config.yaml` and pins Hermes `v1.0.7`; the documents say how the merge, a login and the client's script work. The collection is `0.5.6`, which the example, the bootstrap URL and the script's URL name.

### Upgrade

A deployment's `config.yaml` is now merged over the base, so it may be cut down to what it sets. One that names a login's provider in `model` keeps that block. The first `apply` resets saved settings other than `model` once; where the merge adds to the deployment's `model` block, e.g. the base's `provider`, it also replaces a saved `model` block. Run `make apply` before the next `make restore`: a restore runs the sync the last `apply` installed, and the old one does not keep a saved `model` block.

## [0.5.5] - 2026-12-18

Gate: local 0m56s · CI not read under mf-ship · 0.5.4: local 0m58s · CI not read under mf-ship

### Added

- With `kb:`, the nightly backup puts `kb.bundle`, the KB's history, into the archive, which `hermes backup` leaves out, with `kb.bundle.branch`, the checked-out branch's name; a bundle that fails uploads nothing.
- The restore drill clones an archive's `kb.bundle` and prints `kb: <n> commits`, so a bundle that cannot be cloned fails the drill.

### Changed

- With `kb:`, `restore` clones the KB from the archive's `kb.bundle`, on the branch the box had checked out, then sets `origin` and fetches it, so a commit of that branch never pushed comes back and reads ahead. History the remote dropped since the archive comes back too. A fetch that fails is a warning; `restore` pushes nothing.
- An archive with no bundle, or a plain `.zip`, clones the KB from its remote as before, and the volume's old bundle is removed before the import.
- The documents say what a restore brings back, and `RESTORE.md` how a KB wiped on GitHub is pushed again by hand. The version is `0.5.5`.

## [0.5.4] - 2026-12-18

Gate: local 0m58s · CI not read under mf-ship · 0.5.3: local 0m20s · CI not read under mf-ship

### Changed

- `kb-shell` has `git-hook` pull the KB once in each turn, before a write tool too, so a note is not written on an old head.
- `kb-shell` asks again after a failed lookup of the KB, and does nothing when `git-hook` lacks a name it uses.
- At a turn's end `kb-shell` fetches, merges and pushes what the KB is ahead of its remote, under `git-hook`'s lock and within 20 s, so a KB the client pushed past ends level, and a note the shell commits itself is pushed.
- A note changed on both sides is kept twice: the remote's keeps the name, the box's goes to `note.box-<UTC time>.md`. A merge that cannot be finished is aborted and logged at each turn, and the agent is told once a session, and again if it sticks anew after it healed.
- A stop gives an answer in progress up to 30 s before it is cut: the manifest sets `HERMES_RESTART_DRAIN_TIMEOUT`, and a test holds it at least 30 s under the 60 s of grace.
- Both `SOUL.md` files name the asking words, e.g. *note down* and *remember*, and keep such a thing out of the memory tool, where *please note down* had gone. The documents say how the KB syncs and what a stop does with an answer.
- The collection is `0.5.4`; the example pins `v0.5.4`, and `docs/host.md` fetches the bootstrap of `v0.5.4`.
- `docs/kb.md` makes the client's vault a folder that holds the clone, so `.obsidian/`, with its plugins' code, lies outside the repository the box writes.

### Upgrade

A deployment with its own `SOUL.md` copies the base file's KB paragraph, changed in `0.5.3` and in `0.5.4`. One with its own `config.yaml` keeps `git-hook`, `kb-shell` and the folder `/opt/hermes/optional-skills/research/llm-wiki`, as since `0.5.3`. A client whose vault is the clone itself moves it: close Obsidian, make a folder for the vault, move the clone into it and `.obsidian/` out of the clone beside it, open that folder as the vault and set **Repository folder within the vault** in the Git plugin to the clone's folder; where `.obsidian/` was committed to the KB repo, the next commit-and-sync takes it out.

## [0.5.3] - 2026-12-17

Gate: local 0m20s · CI not read under mf-ship · 0.5.2: local 0m18s · CI not read under mf-ship

### Added

- The base blueprint's `kb-shell` plugin, enabled after `git-hook`: around each `terminal` and `execute_code` call it hands git-hook the KB's folder as the `workdir`, so a note the shell writes there is committed and pushed with the turn. It does nothing without git-hook or `GIT_HOOK_ROOTS`, and never fails the call.
- The base `config.yaml` lists the image's own `llm-wiki` folder under `skills.external_dirs`, and both `SOUL.md` files say a note is a Markdown file under `/opt/data/kb`, written there before the agent says it is saved. A test holds the plugins, the folder and the words.
- `contrib/bootstrap-pi.sh` runs each `apt-get` step through `apt_step`: a failure is tried once more with `-o Acquire::ForceIPv4=true`, and a second one stops with a line naming the network or its DNS and saying the command is safe to run again. Nothing is written to apt's configuration. Tests run the function against a stub `apt-get`.

### Changed

- The collection is `0.5.3`; the example pins `v0.5.3`. `docs/host.md` § 4 fetches the bootstrap of `v0.5.3` and names the network it needs, and a test holds that tag equal to `galaxy.yml`'s version.
- `docs/kb.md` lists `kb-shell` and the skill's folder among what a deployment's `config.yaml` keeps, and gives the free plan its own step: a second clone and a weekly `git pull --ff-only`.
- `AGENTS.md` names `.factory/local/` as the run folder; `.gitignore` and `galaxy.yml` no longer name `.minions`.

## [0.5.2] - 2026-12-17

Gate: local 0m18s · CI not read under mf-ship · 0.5.1: local 0m11s · CI not read under mf-ship

### Changed

- The collection is `0.5.2`; the example pins `v0.5.2`. `docs/host.md`, `docs/kb.md`, `docs/architecture.md`, `README.md` and `examples/box/RESTORE.md` say that a saved setting survives `apply`, that a migration puts the blueprint's `config.yaml` and `SOUL.md` in place of the old install's, and that an archive taken before `0.5.2` has no copy.

### Fixed

- The blueprint sync compares `config.yaml` with the copy it wrote last, `.config.yaml.blueprint` in the volume, so a setting Hermes or the agent saves survives `apply` until the blueprint's `config.yaml` changes. A second `apply` no longer copies the file back and restarts the box.
- A stop gives the agent time to end an answer. The manifest sets `S6_SERVICES_GRACETIME` to 60 s, and the quadlet sets `StopTimeout=75` and `TimeoutStopSec=100`; the image's s6 gave 3 s and killed the gateway, whatever Podman waited. A test holds the order of the three.
- `restore` removes the box's `.config.yaml.blueprint` before the import and runs the box's blueprint sync after it, so a migrated box starts on the blueprint's `config.yaml` and `SOUL.md`. After a restore that fails, the next `apply` writes the blueprint's `config.yaml`. The zip's removal is the first task of `always:`, so a failed removal of the env no longer leaves the zip on the box.

## [0.5.1] - 2026-12-17

Gate: local 0m11s · CI not read under mf-ship · 0.5.0: none

### Added

- `box.yaml`'s `backup` may name a bucket's jurisdiction, `r2:<account-id>.<jurisdiction>/<bucket>` with `eu`, `us` or `fedramp`. Such a bucket has its own endpoint, and the old pattern refused it.

### Changed

- The collection is `0.5.1`; the example pins `v0.5.1`. `README.md`, `docs/host.md` and `docs/architecture.md` name the jurisdiction, and `docs/architecture.md` the upload through a file, so a deployment can follow both fixes.

### Fixed

- The nightly backup encrypts into a file on the box's disk, uploads it with `rclone copyto` and `no_head`, and removes it when the script exits. R2 refused the `HEAD` after a streamed upload, so no old archive was pruned.
- A backup started while another is running fails with a logged line instead of overwriting or removing the other run's files.

## [0.5.0] - 2026-10-10

### Added

- `restore` takes `-e box_archive_file=<absolute path>`: a local `.zip.age` is decrypted with the same identity, a `.zip` copied as is, into the private folder, so a hand-installed Hermes's `hermes backup` zip has a way in. The file is never moved; a relative path, a missing file, another kind of file and `box_archive` beside it are refused before anything is made.
- `restore` with a local `.zip` removes `.env` from the volume after the import, and before the start when the import fails, so the old install's secrets neither shadow the sops ones nor stay on the box. A local `.zip.age`, a box's own archive, keeps its `.env` and the keys `hermes auth add` wrote. The example's `make migrate ZIP=<path>` runs it, and refuses a path with a space.
- `docs/host.md` gains *Migrating a hand-installed Hermes*: move the old `.env` into sops, back up, stop the old gateway, `make migrate`, delete the zip. `RESTORE.md`, `README.md` and `docs/architecture.md` name the local archive.

### Changed

- The collection is `0.5.0`; the example pins `v0.5.0`.

## [0.4.0] - 2026-10-10

### Added

- `docs/host.md` opens with the onboarding: the client's R2 bucket, its four-day lock rule and a bucket-scoped token; the client's age key beside the operator's; a `tag:box` auth key and a tailnet policy under which the box reaches nothing; then the node's share and a terminal provider login. `examples/box/RESTORE.md` shows the client `make restore` and the restore by hand with `age -d` and `hermes import`.

### Changed

- The runtime manifest has eight fields: `backup` and `restore` join it, each a command line holding `{archive}` once, so a runtime declares how it archives and restores itself. `box.yaml`'s `backup` is an R2 bucket, `r2:<account-id>/<bucket>`; the R2 key pair replaces `RESTIC_PASSWORD` among the required secrets.
- `box_load` reads the age recipients of `.sops.yaml` beside `box.yaml` and refuses a file naming none, so the archives go to the same keys as the secrets.
- The nightly backup no longer stops the agent: `box-backup` runs the manifest's `backup` in the container, pipes the zip through `age` to the recipients and `rclone rcat`s it to R2, then keeps the newest five; a delete the bucket's lock refuses is a warning, not a failure.
- The host carries `age` and `rclone` instead of `restic`; `apply` writes the rclone env and the recipients, and removes the restic env file with its password.
- `restore` and `restore-drill` fetch and decrypt the archive on the machine running `make`, so the box never holds a private key. `restore` stops the service, imports the archive in a one-off container and starts it again on every exit; with `kb:`, it then clones the KB afresh through the role's new `kb.yml`. `-e box_archive=<file>` picks an archive.
- `restore-drill` imports into a scratch volume and checks `state.db`'s integrity, its `sessions` table and `config.yaml`, printing the session count, instead of diffing against a live state that has moved on. `status`'s third line names the newest archive.
- `bootstrap-pi.sh` takes only the operator's SSH public key and reads the Tailscale auth key from the terminal without echo, so the key is on no command line and `curl … | sudo sh -s -- "<key>"` still works. Tailscale's signing key downloads to a temporary file and reaches the keyring path only after its hash checks.
- The collection is `0.4.0`; the example pins `v0.4.0`, gains `make restore`, backs up to an R2 bucket, and encrypts its secrets to an operator's and a client's throwaway key. `docs/kb.md` says to set the ruleset **Active**. `README.md` and `docs/architecture.md` say eight fields, R2 and the client's key; `CLAUDE.md` says eight fields.

### Fixed

- A box lists its archives as `<name>-<timestamp>.zip.age` with the timestamp's shape spelt out, so the keep-five, `restore`, `restore-drill` and `status` of `example` never touch or pick the archives of a box named `example-two` in the same bucket.
- `restore` and `restore-drill` reach the box before decrypting, and remove the decrypted archive from the machine running them as soon as it is copied to the box, even when the box drops during the copy.
- `restore` and `restore-drill` stop with "no age identity" when neither `SOPS_AGE_KEY_FILE` nor sops' default key file exists, instead of failing later at the decrypt.
- `restore` and `restore-drill` name the archive they picked, and stop on a newest archive dated in the future, which a compromised box could have planted; `RESTORE.md` and `docs/host.md` say to rotate the R2 token and name an archive from before the compromise.
- `box_load` refuses a box not named `example` whose `.sops.yaml` keeps a throwaway key of `tests/keys/`, whose private half is public, so a copied example never encrypts secrets and archives to it.
- `box-backup` logs an error when the rclone env file is missing or unreadable, instead of exiting with no line in the system log.
- `apply` removes the SFTP key, the ssh `config` and the `known_hosts` that v0.3's backup left in the box user's `~/.ssh`. On upgrading a v0.3 box, also remove its key, `<name>-backup`, from the old backup host's `authorized_keys`.
- The onboarding's tailnet policy admits the client the node is shared with, `autogroup:shared`, to the box's dashboard and SSH; the hand-over adds the client's SSH public key to root's, so the client can run `make restore` alone, as `RESTORE.md` says.
- `docs/kb.md` says `make restore` clones the KB afresh, so unpushed KB files are not restored; `docs/architecture.md` says the restore drill gates the acceptance by hand, not a release; the `box-backup` spec's purpose names the encrypted archive, not a snapshot.

## [0.3.0] - 2026-10-09

### Added

- `box.yaml` takes an optional `kb:`, a GitHub SSH URL; with it, `KB_DEPLOY_KEY` is a required secret, so a KB without its key is refused before any connection.
- The quadlet sets the manifest's environment and publishes its ports on the host's tailnet address only, read by `tailscale ip -4` at each apply. With `kb:` it mounts the deploy key as a Podman secret, and git trusts only GitHub's host keys, pinned in `blueprints/base/.ssh/kb_known_hosts`, and commits under the box's name. The base blueprint's `.ssh/config` names the same key and pin, so the `git-hook` plugin's pulls and pushes, which set their own `GIT_SSH_COMMAND`, use them too.
- With `kb:`, `apply` stores the deploy key as the box user's Podman secret, replaced only when its hash changes, and clones the KB into `/opt/data/kb` as the agent's user once; an existing clone is never touched. A running box restarts on its new quadlet before the clone, so adding `kb:` to it clones with the key mounted.
- `docs/kb.md`: the operator's KB repo, its deploy key and a ruleset blocking force-pushes and deletion, the client's Obsidian, and Hermes Desktop on `<target>:9119`. It warns that a deployment's own `config.yaml` or `SOUL.md` must keep `git-hook` and the KB paragraph, and that an existing `/opt/data/kb` must be moved aside before adding `kb:`. The example's `SOUL.md` names the KB.
- The base blueprint vendors the `git-hook` Hermes plugin at `a7303c8` and enables it, so the agent's KB edits are pushed each turn; `tests/test_vendored.py` pins every file by hash. The base `SOUL.md` names the KB.

### Changed

- The runtime manifest has six fields: `environment` and `ports` join it, so a runtime declares its fixed variables and ports. The Hermes manifest sets the KB paths and the dashboard, and requires the dashboard login.
- The collection is `0.3.0`; the example pins `v0.3.0`, sets `kb:` and holds every secret it now needs. `README.md`, `docs/architecture.md` and `CLAUDE.md` say six fields, `kb:` and the dashboard.

## [0.2.0] - 2026-10-08

### Added

- The collection `alxb1t.agent_iac` skeleton, the `uv` tooling, `box_load` and the `box.yaml` and manifest validators, so a bad `box.yaml` is refused before any connection.
- `make gate` runs yamllint, ansible-lint, a playbook syntax check and pytest after the spec check.
- The host side of the `box` role: packages, unattended upgrades, the box user with linger and subuids, Tailscale ensured up, then an inbound ruleset closed to the tailnet, and the backup cron line.
- The box side: the env file from sops, the volume, the base blueprint overlaid by the deployment's, the pinned image as a rootless quadlet, and `apply` running the role; a sops round-trip test with a throwaway age key.
- Backup by stop, snapshot, start at 04:00, with the start in a `trap`; `restore`, `restore_drill` and `status`; `apply` initialises the restic repository and names the SFTP key to authorise.
- `examples/box/`, `contrib/bootstrap-pi.sh` and `docs/host.md`: a deployment repo to copy and the one page a Pi's holder follows.

### Changed

- The host is Raspberry Pi OS with the agent as a quadlet user service; the runtime manifest drops `pre_backup` and has four fields. `docs/architecture.md`, `CLAUDE.md` and `README.md` say so.

### Removed

- The `community.sops` collection dependency: `box_load` runs the `sops` binary itself.

### Fixed

- `restore` restores only the volume, into the volume, so its `--delete` no longer empties the box user's home.
- `apply` reloads systemd on every run, so an apply that failed after writing the quadlet no longer leaves the next one unable to start the service.
- The blueprint sync copies the staged entries without directory times, so the agent's own writes no longer restart it on every apply.
- `community.general` is pinned to one exact version, not a range.
- Task 5.6's halt check reads the names it refuses from a gitignored file, instead of spelling them out, and fails when that file is missing or empty.
- A backup whose closing start fails now exits non-zero, so cron and the playbook no longer report success with the agent down.
- Reloading the ruleset replaces only its own `inet filter` table, so Tailscale's own chains survive it.
- The quadlet reads its env file from `box_config`, the same path the env file is written to.
- The blueprint sync hands rsync each entry as `./<entry>`, so a name with a colon is never read as a remote host.
- The Tailscale auth key reaches `tailscale up` in a root-only file, never on a command line; `docs/host.md` reads it at a prompt, out of the shell's history.
- `contrib/bootstrap-pi.sh` installs Tailscale from its apt repository behind the signing key pinned by SHA-256, not by piping the vendor's install script into a root shell.
- `docs/architecture.md` says the box's SFTP key can delete its snapshots in this version, and its diagram drops the gateway port the box does not publish.

## [0.1.0] - 2026-10-07

### Added

- `CLAUDE.md`: the invariants every change holds and the vocabulary (box, target, runtime, tier, blueprint).
- `docs/architecture.md`: the architecture page — the essence, the box, the host, the `runtimes/hermes.yaml` and `box.yaml` contracts, secrets and backups, the tiers, the repos.
- The items deferred from the architecture are listed with their triggers in the `0001-architecture` proposal.
