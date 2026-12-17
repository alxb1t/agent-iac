# the config and restarts · a patch · hard · 2026-12-17

**A second `apply` changes nothing, a restart during an answer does not leave the chat stuck, and a migrated box runs on its blueprint at once.**

At 63ca998, 2026-12-17.

## Facts

- The sync compares every staged file with the live one by checksum, and copies on any difference (`roles/box/templates/box-blueprint-sync.sh.j2:19` at `63ca998`)
- A copy reports changed and restarts the box (`roles/box/tasks/box.yml:142-146`, `roles/box/handlers/main.yml:8-16` at `63ca998`)
- The staged files are the base blueprint and the deployment's over it; the base `config.yaml` sets the provider and one plugin (`blueprints/base/config.yaml:1-7` at `63ca998`)
- The spec asks that a second apply report zero changed (`openspec/specs/box-apply/spec.md:21-23` at `63ca998`)
- The quadlet names no stop timeout, so Podman's 10 s holds (`roles/box/templates/box.container.j2:5-29` at `63ca998`)
- Every variable of the manifest's `environment` reaches the container (`roles/box/templates/box.container.j2:10-12`, `runtimes/hermes.yaml:14-18` at `63ca998`)
- Restore runs no blueprint sync: after the import it removes the archive's KB, then the old env, then starts the box (`playbooks/restore.yml:73-102` at `63ca998`)
- The volume's path is read only with a KB or for a migration (`playbooks/restore.yml:66-71` at `63ca998`)
- In the `always:` of restore the env's removal comes first and the zip's removal last, so a failed first task leaves the box stopped and the zip on it; card 0005-R5 names this (`playbooks/restore.yml:88-107` at `63ca998`)
- The test of that order asserts only the env's removal before the start (`tests/test_plays.py:124-137` at `63ca998`)
- The migration's section ends at the start of the agent, with no apply (`docs/host.md:116-129` at `63ca998`)
- The example pins 0.5.1, the version line 4 of the root `galaxy.yml` holds (`examples/box/requirements.yml:5` at `63ca998`)

## Decisions

| # | decision | the reason that settled it |
|---|---|---|
| 1 | `config.yaml` alone is compared with the blueprint's copy **as last synced**, not with the live file. The sync keeps that copy in the volume as `.config.yaml.blueprint`, written after `config.yaml`. The staged file equals the copy and `config.yaml` exists → nothing is done. Else both are written and the change is printed | Mine, recommended. Hermes rewrites the file on its own: run on v1.0.5, it adds `_config_version` and `voice` at the start, and `onboarding` at the first chat. `HERMES_SKIP_CONFIG_MIGRATION=1` was tried and stops only the first two, so it is not enough |
| 2 | every other blueprint file stays compared with the live file, by checksum, as today | Mine, recommended. Hermes never changed them in the same runs, and `SOUL.md`, the plugins and the pinned host keys must return to the blueprint's when the agent edits them |
| 3 | a setting the agent or the dashboard saves in `config.yaml` now survives `apply`, until the blueprint's `config.yaml` itself changes; that replaces the file whole. The documents say so | Mine, recommended. The blueprint stays the one source of a change, and a merge of two YAML files would be agent-iac parsing the agent's config, which the architecture refuses |
| 4 | the two files are written so that a symlink the agent put at either name is replaced, never followed, and an interrupted write is repeated at the next sync | Mine, recommended. The script writes as the volume's root into a folder the agent owns; `rsync` renames over the target, as it does today |
| 5 | the manifest's `environment` gains `S6_SERVICES_GRACETIME: "60000"`; the quadlet gains `StopTimeout=75` and, under `[Service]`, `TimeoutStopSec=100` | Mine, recommended. Run on v1.0.5 with a fake Telegram and a fake slow model: the image's s6 gives the gateway 3 s, then kills all 3 s later. Slowed so the shutdown needs longer, a stop during an answer ends in exit 137, and the chat answers only "paused … send /discard". With 60 s and the same slowdown the shutdown took 20 s, ended by itself, and the chat went on. An idle stop still takes 6 s, as s6 waits only until the service is down. `S6_KILL_GRACETIME` was rejected: every stop waits it out. Podman's timeout alone changes nothing, the kill comes from inside the image |
| 6 | a test holds the order of the three: the grace is below `StopTimeout`, and `StopTimeout` below `TimeoutStopSec`, each by at least 10 s | Mine, recommended. Any of them alone, too short, brings the fault back with no other sign |
| 7 | restore removes `.config.yaml.blueprint` from the volume before every import, and runs the box's installed `box-blueprint-sync` after the import and before the start. The volume's path is then read on every restore | Mine, recommended. An old install's zip holds no such copy, so the blueprint's `config.yaml` and `SOUL.md` land, with the plugin enabled. A box's own archive carries its copy beside its `config.yaml` (checked: `hermes backup` and `import --force` keep the file on v1.0.5 and v1.0.6), so its saved settings stay unless the blueprint changed since |
| 8 | the removal of the zip becomes the first task of restore's `always:`, and the test asserts it comes before the env's removal and the start | card 0005-R5, its own fix |
| 9 | `docs/host.md` § 7 says the migration puts the blueprint's `config.yaml` and `SOUL.md` in place of the old install's, so a setting to keep goes into the deployment's `blueprint/` first | Mine, recommended. It is what happened at the next apply already, and nothing said so |
| 10 | the version is `0.5.2`, and the example pins it | the person's word: three patches, this is the second |
| C1 | decided by the cutter: the sync writes `config.yaml` and its copy with `cmp -s`, `cp` to a temporary name, `rm -f` of the target and `mv -f`, not with `rsync`; it removes the copy first and prints `config.yaml` on every write | a test runs the real script with no real `rsync`; `rm -f` makes a link to a folder at a name replaceable; a removed copy cannot equal the staged file, so an interrupted write is repeated whole and the restart is not lost (plan review) |
| C2 | decided by the cutter: a box's own archive taken before the copy existed gets the blueprint's `config.yaml`, said in the restore requirement and in `RESTORE.md` | such an archive holds no copy to compare with, and the brief's reason covers only archives that carry one (plan review) |

## Dependencies

None.

## Phases

1  the config compared with its last-synced copy · moderate
2  the time to stop · moderate
3  the blueprint after an import, and the zip removed first · moderate
4  the documents and the version 0.5.2 · moderate

## Not in this

- The notes written by the shell, the skill, and the documents' other gaps: the third patch
- A host that is also a Tailscale exit node: a later version
- A stop that waits for the agent's answer to end: Hermes interrupts it, and the chat goes on at the next message
- A merge of the blueprint's `config.yaml` with the live one

## For the cut

1. **config-and-restarts** · patch · after: none · debt: [0005-R5] · decide: recommended
   - models: build claude-sonnet-5-5 high · converge claude-sonnet-5-5 high · release claude-sonnet-5-5 medium · cut claude-sonnet-5-5 high · conformance claude/claude-sonnet-5-5 high · adversarial claude/claude-fable-5-2 high · fix claude/claude-sonnet-5-5 medium
   - **Acceptance:** `make gate`; `uv run pytest -q tests/test_templates.py tests/test_plays.py tests/test_box_schema.py`; `grep -q 'config.yaml.blueprint' roles/box/templates/box-blueprint-sync.sh.j2`; `grep -q 'S6_SERVICES_GRACETIME: "60000"' runtimes/hermes.yaml`; `grep -q '^StopTimeout=75$' roles/box/templates/box.container.j2`; `grep -q 'box-blueprint-sync' playbooks/restore.yml`; `grep -q '^version: 0.5.2$' galaxy.yml`
