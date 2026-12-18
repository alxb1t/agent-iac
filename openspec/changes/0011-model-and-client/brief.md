# The model and the client · a patch · hard · 2026-12-18

**A deployment names its model in a blueprint file merged over the base, a model and a login saved on the box survive a blueprint change, and a script sets up the client's Obsidian.**

At 126690c, 2026-12-18.

## Facts

- The base config names a provider and no model, and says a deployment's file replaces it (`blueprints/base/config.yaml:2-4` at `126690c`)
- The staging copies files, the deployment's folder first, so a deployment's config replaces the base's whole (`roles/box/tasks/box.yml:32-58` at `126690c`)
- When the staged config differs from the last-synced copy, the sync replaces the live file whole, and writes the copy last (`roles/box/templates/box-blueprint-sync.sh.j2:23-30`, `roles/box/templates/box-blueprint-sync.sh.j2:45-50` at `126690c`)
- Apply calls the sync as the box user, once the volume and the image exist (`roles/box/tasks/box.yml:114-146` at `126690c`)
- A restore removes the last-synced copy, imports, then runs the same sync (`playbooks/restore.yml:72-78`, `playbooks/restore.yml:96-98` at `126690c`)
- The KB document says a deployment's file replaces the base file whole, and a saved setting lasts until the blueprint's config changes (`docs/kb.md:27-33` at `126690c`)
- The architecture document says a model choice lives in the blueprint, and the box file holds nothing of the runtime (`docs/architecture.md:98-100` at `126690c`)
- The box file's keys are five and an optional one (`plugins/module_utils/box_schema.py:14-15` at `126690c`)
- The hand-over names a provider login at a terminal only (`docs/host.md:110-118` at `126690c`)
- The client's steps for Obsidian are by hand: install the plugin, clone, set three settings (`docs/kb.md:63-69` at `126690c`)
- The example's blueprint holds one file, the soul file (`examples/box/blueprint/SOUL.md:5-7` at `126690c`)
- The example pins a Hermes tag of another scheme, and so do the test fixtures (`examples/box/box.yaml:5`, `tests/conftest.py:20` at `126690c`)
- The bootstrap is fetched by a URL that names the version, and its tests run the script (`docs/host.md:82`, `tests/test_bootstrap.py:14-51` at `126690c`)
- A test pins the vendored files by hash (`tests/test_vendored.py:10-23` at `126690c`)
- The host gets eight packages, none of them a YAML parser; the gate's tools hold one (`roles/box/defaults/main.yml:24-32`, `./pyproject.toml:8-15` at `126690c`)
- Card 0007·R2 names a comment of the sync script (`roles/box/templates/box-blueprint-sync.sh.j2:47` at `126690c`)
- Cards 0008·S4 and 0008·S5 are paid by two tests of `0.5.4` (`tests/test_kb_shell.py:257`, `tests/test_kb_shell.py:411` at `126690c`)
- The version is named in three places (`./galaxy.yml:4`, `examples/box/requirements.yml:5`, `docs/host.md:82` at `126690c`)

## Checked before the plan

Read on 2026-12-18 on this machine; nothing on a Pi, nothing in Obsidian, nothing in Hermes Desktop.

- **Image `v1.0.6`:** the gateway takes the provider and the model from the `model` block of `config.yaml`. With no `model.default` it takes the provider's first catalogue model and logs `No model configured`. The env names `HERMES_MODEL` and `HERMES_INFERENCE_MODEL` are read by the TUI and the one-shot only, and a provider in the config beats the env. The image's `python3` has no `yaml` module.
- **The Git plugin, release `2.45.0`,** published 2026-12-18: the setting's label is **Repository folder within the vault**, its key `basePath`; the intervals are `autoPullInterval` and `autoSaveInterval`, in minutes; its `loadSettings` merges `data.json` over the defaults, so a file with three keys is enough; the plugin's id is `obsidian-git`, and `minAppVersion` is `1.13.0`.
- **The release's files,** by GitHub's release API: `main.js` sha256 `5254eb00e0340bc51040ec35d90bdbb56b0a838d32d107bd259ca9d6a89cefd7`; `manifest.json` sha256 `7b2ad18cbd77e197b983e643a1d85052ed831e672259805a65d646f35748e2e3`; `styles.css` sha256 `fba5d58915b034f9a16662c75ebea8ee1df1ba1d4441af0b022981d59827bb36`. They are at `https://github.com/Vinzent03/obsidian-git/releases/download/2.45.0/<file>`.
- **From the findings, not checked here:** Hermes Desktop saves a ChatGPT login as `provider`, `default`, `base_url` and `api_mode` in the `model` block, with the tokens in `auth.json` (F16); the Hermes app's Artifacts show the box's clone of the KB (F14); `anthropic/claude-haiku-5.5` answered on the test box through OpenRouter (F15).
- **Not checked:** how Obsidian treats a vault that already holds a plugin and a `community-plugins.json`; Hermes `v1.0.7`, which is not on this machine.

## The checks

- **Cards:** 0007·R2 is triggered (the change opens the sync script) and paid here. 0009·S7 is paid here: the script sets the key itself, and the document names the plugin's version beside the label. 0008·S4 and 0008·S5 were paid in `0.5.4` and are listed so the release deletes them.
- **The paydown line:** the pool holds 18 cards. The person's answer to Q13: the paydown waits until after the final run.
- **The bump:** a patch. The repo's rules say nothing on what a patch may hold.
- **Decisions touched:** the repo holds no decisions file and no threat model. The model stays in the blueprint, as `docs/architecture.md:98-100` says; the sentence that a deployment's config replaces the base whole is overturned for that one file.
- **A split:** this is the second of two versions, after `kb-history`.
- **Packages:** none for the gate. The Git plugin is a pinned download of the client's script, approved by the person in Q10.

## Decisions

| # | decision | the reason that settled it |
|---|---|---|
| 1 | a deployment's `blueprint/config.yaml` is merged over the base file, no longer in its place: a mapping is merged key by key, the deployment's value wins, and a list or a plain value replaces the base's whole. No key of the base can be taken out, only given another value. Every other blueprint file still replaces the base's whole | the person's yes to Q6, 2026-12-18. Mine, recommended, for the rule's details: a deployment that names only its model keeps the base's plugins and skills |
| 2 | the merged file is what is staged as the blueprint's `config.yaml`. A deployment with no file of its own gets the base file as it is, byte for byte. A deployment file that is no mapping fails `apply` before anything is staged, naming the file | Mine, recommended: a box with no file of its own must not see a change that is only a rewrite |
| 3 | the `model` block of the box's live `config.yaml` is kept when the sync replaces the file, unless the blueprint's own `model` block changed since the last-synced copy. Every other key is the blueprint's, as today | the person's yes to Q5: a login from Hermes Desktop or `hermes model` stays, and `plugins.enabled` is still reset |
| 4 | with no last-synced copy the blueprint's block wins: a new box, a migrated zip, an archive from before `0.5.2`, a restore that failed | Mine, recommended: without the copy nothing says what the blueprint held before |
| 5 | the choice is made on the machine running `make`, by pure functions in `plugins/module_utils`, tested in `tests/test_box_config.py`. The box's script stays a copier, and the host gets no new package | the person's yes to Q7 |
| 6 | the play reads the live file and the copy from the volume as the box user: a regular file only, never through a link, at most 1 MiB, with no log of the content. A file that does not parse, or a saved `model` block that is not a mapping of at most 16 plain values under plain keys, counts as no saved block | Mine, recommended: the agent writes that file, so what the operator's machine takes from it is bounded |
| 7 | the play stages the file to write as the live one beside the staged blueprint folder, not in it, readable by the box user alone; that task never reports a change. The sync writes it as the live file and the staged blueprint file as the copy; with none it writes the blueprint file as today | Mine, recommended: the copy must stay the blueprint's own, or the next sync reads a login as a change of the blueprint |
| 8 | the same tasks run before the sync in the restore | Mine, recommended: an archive brings its own live file and copy, and the same rule holds for them |
| 9 | the base `config.yaml` changes only its comment, which now says merged. The first `apply` on `0.5.6` therefore replaces `config.yaml` once on every box: a saved `model` block stays, any other saved setting is reset, and the box restarts | Mine, recommended: the comment would be false. The base names no model, so no box loses a login at the upgrade |
| 10 | `examples/box/blueprint/config.yaml` is new and holds only `model.default: anthropic/claude-haiku-5.5` | the person's yes to Q6. The model is mine, recommended: it answered on the test box |
| 11 | `docs/kb.md`, `docs/architecture.md` and `docs/host.md` say: the deployment's config is merged; where the model is named; that a login is made in Hermes Desktop or at the terminal and stays through `apply`; and that taking a login's provider out of the deployment's `model` block reads as a change and puts the base's provider back. No menu label of Hermes Desktop is named | the person's yes to Q8 |
| 12 | the `### Upgrade` paragraph of `0.5.6` says: a deployment's `config.yaml` is now merged over the base and may be cut down to what it sets; one that names a login's provider in `model` keeps that block; the first `apply` resets saved settings other than `model` once | Mine, recommended: the repo's rule for a base blueprint file a deployment may replace |
| 13 | `contrib/setup-obsidian.sh` is new, POSIX sh, for macOS, run by the client as `setup-obsidian.sh <KB repo URL> [<vault folder>]`; the vault's default is a folder named `<repo>-vault` in the Documents folder of the client's home. It makes the vault folder, clones the KB into it with the client's own access, installs the Git plugin into the vault's `.obsidian/plugins/obsidian-git`, writes `data.json` with `basePath` the clone's folder, `autoPullInterval` 1 and `autoSaveInterval` 5, and `community-plugins.json` naming the plugin. It ends by telling the client to open the folder as a vault and to trust it | the person's yes to Q9 |
| 14 | the script stops, changing nothing, on a system that is not macOS, with no `git`, `curl` or `shasum`, with no Obsidian app, or when the vault folder is itself a git work tree. It leaves a clone, a `data.json` and a `community-plugins.json` that are already there, and says what to set by hand. It installs neither Obsidian nor git | the person's yes to Q9. Mine, recommended, for the list: a second run must not undo the client's settings |
| 15 | the plugin is release `2.45.0`, its three files fetched over https from the plugin's GitHub release and held to the sha256 values of *Checked before the plan*. A mismatch stops the script with nothing installed. `tests/test_obsidian_setup.py` holds the three values | the person's yes to Q10; the repo's rule that every plugin is pinned |
| 16 | the script's tests run it as the bootstrap's do, with a scratch home, a local repository as the KB and stand-ins for the download: the layout, a hash that differs, a second run, each stop of decision 14 | Mine, recommended: the lowest layer that proves a shell script, with no network in the gate |
| 17 | `docs/kb.md` section 2 gives the script first, fetched by a URL that names `v0.5.6`, then the steps by hand for another system, naming the plugin's version `2.45.0` beside the setting's label. It says an iPhone gets no Obsidian and no git client: the Hermes app's Artifacts show the KB as the box holds it, so an edit from Obsidian shows there after the box's next pull | the person's yes to Q9, and their two decisions in F14 |
| 18 | `examples/box/box.yaml` names Hermes `v1.0.7`; the test fixtures keep their tag. Nothing ran on `v1.0.7`: the final run is its first proof. F17 itself is not built | the person's yes to Q11 |
| 19 | cards: 0007·R2 is paid by rewording the comment; 0009·S7 by decisions 13 and 17; 0008·S4 and 0008·S5 were paid in `0.5.4`. The release deletes the four | the person's yes to Q13 |
| 20 | the version is `0.5.6`: the collection, the example's pin and the bootstrap URL | Mine, recommended, as each patch so far |
| 21 | this version is cut after `0010-kb-history` is released | the person's yes to Q12: two versions, one after the other |
| 22 | models: build `claude-fable-5-2` high, the moderate phases `claude-sonnet-5-5` high; converge `claude-sonnet-5-5` high, with conformance on `claude-sonnet-5-5` high, adversarial on `claude-fable-5-2` high, and the fixer on `claude-sonnet-5-5` high; release `claude-sonnet-5-5` medium; cut `claude-sonnet-5-5` high. `decide: recommended` | Mine, recommended: as patch 4. The person asked for every question to be answered by its recommendation |
| C1 | decided by the cutter: the build sets `0.5.6` in the places decision 20 names and in the script's URL of `docs/kb.md`; `pyproject.toml` and `uv.lock` are left to the release | the fact *The version is named in three places* no longer holds as counted: `pyproject.toml` and `uv.lock` name it too, and the release bumped them for `0.5.5` in `aa1f2c0` |
| C2 | decided by the cutter: the upgrade note also says that where the merge adds to a deployment's `model` block, the first `apply` replaces a saved `model` block | decision 3 read as written: an added key is a change of the blueprint's block; decision 9's "no box loses a login" holds for a box with no file of its own |
| C3 | decided by the cutter: the script makes its download folder under `TMPDIR`, by a template | macOS `mktemp` with no template may ignore `TMPDIR`, and fails where only `TMPDIR` is writable |
| C4 | decided by the cutter: the script tests `git` by `git --version`, not by its presence | a Mac without the Command Line Tools holds a `git` stub, and decision 14 says it stops changing nothing |
| C5 | decided by the cutter: the `ansible-playbook` tests may skip in a sandbox, and `AGENTS.md` says that only a gate run outside one proves them | the repository's way for the fetch tests; a check that fails on a refused socket would halt the build for its host |
| C6 | decided by the cutter: the design names the tasks each `ansible-playbook` test runs, none needing `community.general` | two readings would build different tests |
| C7 | decided by the cutter: the script names the system's application folder on one line, and a test finds the app in the client's own | rewriting every `/Applications/` in the test's copy would leave the second folder untested |
| C8 | decided by the cutter: the upgrade note says to run `apply` before the next `restore` | a restore runs the sync the last `apply` installed |
| C9 | decided by the cutter: the script passes `--` to `git clone` before the URL | a URL that starts with `-` is no option |
| C10 | decided by the cutter: the unit tests also hold the paths and the argument order the task files set | the `ansible-playbook` tests set those variables themselves, so a wrong one would pass them |
| C11 | decided by the cutter: the check of the script's stop tests names the usage and home-folder tests too | it passed with either one missing |

## Dependencies

None.

## Phases

1  the deployment's config merged over the base · moderate
2  a saved model block kept through a blueprint change · hard
3  the client's script and its pinned plugin · hard
4  the example, the documents, the upgrade note and the version 0.5.6 · moderate

## Not in this

- A `model` key in `box.yaml`
- A merge of any saved key but `model`: the blueprint still owns the rest
- A way to take a base key out of a deployment's config
- A YAML parser on the host, or any use of the image's Python
- Installing Obsidian or git; a script for Windows or Linux; a git client on the iPhone
- Updates of Hermes by themselves (F17): the version after v1
- Any change to the sync plugins or the vendored `git-hook`
- The paydown of the debt: after the final run

## For the cut

1. **model-and-client** · patch · after: 0010-kb-history · debt: [0007·R2, 0008·S4, 0008·S5, 0009·S7] · decide: recommended
   - models: build claude-fable-5-2 high · converge claude-sonnet-5-5 high · release claude-sonnet-5-5 medium · cut claude-sonnet-5-5 high · build-moderate claude-sonnet-5-5 high · conformance claude/claude-sonnet-5-5 high · adversarial claude/claude-fable-5-2 high · fix claude/claude-sonnet-5-5 high
   - **Acceptance:** `make gate`; `uv run pytest -q tests/test_box_config.py tests/test_obsidian_setup.py tests/test_templates.py tests/test_plays.py tests/test_blueprint.py`; `sh -n contrib/setup-obsidian.sh`; `grep -q '5254eb00e0340bc51040ec35d90bdbb56b0a838d32d107bd259ca9d6a89cefd7' contrib/setup-obsidian.sh`; `grep -q 'claude-haiku-5.5' examples/box/blueprint/config.yaml`; `grep -q '^version: v1.0.7$' examples/box/box.yaml`; `grep -q 'setup-obsidian.sh' docs/kb.md`; `grep -q 'Artifacts' docs/kb.md`; `grep -q 'agent-iac/v0.5.6/contrib/bootstrap-pi.sh' docs/host.md`; `grep -q '^version: 0.5.6$' galaxy.yml`; `git diff --quiet v0.5.5 -- blueprints/base/plugins`
