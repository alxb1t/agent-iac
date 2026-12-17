# Config and restarts — design

The sync stops fighting Hermes over `config.yaml`, a stop leaves the agent time to end an answer, and a restore lands the blueprint. Verdict: ready to build, in the phases of [tasks](tasks.md).

## Context

```
 apply ──▶ stage blueprint ──▶ box-blueprint-sync ──▶ volume ◀── Hermes rewrites config.yaml
                                  │ every file vs the live file (today)
                                  └─ config.yaml differs after every rewrite → copy → restart

 stop ──▶ systemd ──▶ Podman (10 s) ──▶ the image's s6 (3 s, then kill 3 s later)
```

`roles/box/templates/box-blueprint-sync.sh.j2` runs one `rsync --checksum` over every staged entry, as the volume's root through `podman unshare`. Its output is the change signal of the task *Copy the blueprint into the volume* (`roles/box/tasks/box.yml`), which notifies *Restart the box*.

`playbooks/restore.yml` imports an archive, removes the archive's KB and, for a plain `.zip`, the old `.env`, then starts the box in `always:`. It runs no sync, and reads the volume's path only with `kb` or a migration. Card 0005-R5 asks for the zip's removal first in `always:`.

Hermes, run on v1.0.5, adds `_config_version` and `voice` to `config.yaml` at the start and `onboarding` at the first chat. `HERMES_SKIP_CONFIG_MIGRATION=1` stops the first two only. With a fake Telegram and a slow model, a stop during an answer ended in exit 137 with the image's 3 s grace, and ended by itself in 20 s with 60 s.

## Goals / Non-Goals

Goals:

- A second `apply` reports the sync task unchanged, whatever Hermes wrote to `config.yaml`.
- A stop during an answer ends by itself.
- A migrated box starts on the blueprint's `config.yaml` and `SOUL.md`.
- The zip is off the box on every exit.

Non-Goals: see `## Not in this change` of the [proposal](proposal.md).

## Decisions

| id | decision | because | rejected |
|---|---|---|---|
| [D1](#d1) | `config.yaml` alone is compared with the blueprint's copy as last synced, kept in the volume as `.config.yaml.blueprint`, written after `config.yaml`. The staged file equals the copy and `config.yaml` exists → nothing is done. Else both are written and the change is printed | Hermes rewrites the file on its own, so a comparison with the live file never settles | `HERMES_SKIP_CONFIG_MIGRATION=1` (stops the start-up rewrites, not the onboarding one); ignoring `config.yaml` in the sync (a changed blueprint never lands) |
| [D2](#d2) | every other blueprint file stays compared with the live file, by checksum, as today | Hermes never changed them, and `SOUL.md`, the plugins and the pinned host keys must return to the blueprint's when the agent edits them | the copy for every file |
| [D3](#d3) | a setting the agent or the dashboard saves in `config.yaml` survives `apply` until the blueprint's `config.yaml` changes; that replaces the file whole. The documents say so | the blueprint stays the one source of a change; a merge of two YAML files is agent-iac parsing the agent's config, which [the architecture](../../../docs/architecture.md) refuses | a merge of the blueprint's file with the live one |
| [D4](#d4) | `config.yaml` and its copy are written so that a symlink the agent put at either name is replaced, never followed, and an interrupted write is repeated at the next sync: the copy is removed first, then `config.yaml` is written, then the copy | the script writes as the volume's root into a folder the agent owns; a removed copy cannot equal the staged file, so a write that stops anywhere is repeated whole at the next sync | writing in place; leaving the stale copy (a blueprint that returns to its text is never repaired) |
| [D5](#d5) | the manifest's `environment` gains `S6_SERVICES_GRACETIME: "60000"`; the quadlet gains `StopTimeout=75` and, under `[Service]`, `TimeoutStopSec=100` | the kill comes from inside the image, so Podman's timeout alone changes nothing; an idle stop still takes 6 s, as s6 waits only until the service is down | `S6_KILL_GRACETIME` (every stop waits it out); Podman's timeout alone |
| [D6](#d6) | a test holds the order of the three: the grace is below `StopTimeout`, and `StopTimeout` below `TimeoutStopSec`, each by at least 10 s | any of them alone, too short, brings the fault back with no other sign | none |
| [D7](#d7) | restore removes `.config.yaml.blueprint` from the volume before every import, and runs the box's installed `box-blueprint-sync` after the import and before the start. The volume's path is read on every restore | an old install's zip holds no copy, so the blueprint's `config.yaml` and `SOUL.md` land, with the plugin enabled; a box's own archive taken after a sync of this version carries its copy beside its `config.yaml` (`hermes backup` and `import --force` keep the file, checked on v1.0.5 and v1.0.6), so its saved settings stay unless the blueprint changed since | a sync only for a migration (a box's own archive may hold a blueprint older than the box's) |
| [D8](#d8) | the removal of the zip becomes the first task of restore's `always:`; the test asserts it comes before the env's removal and the start | card 0005-R5: a failed env removal skips the rest of `always:` | none |
| [D9](#d9) | `docs/host.md` § 7 says the migration puts the blueprint's `config.yaml` and `SOUL.md` in place of the old install's, so a setting to keep goes into the deployment's `blueprint/` first | it is what happened at the next apply already, and nothing said so | none |
| [D10](#d10) | the collection is `0.5.2` in `galaxy.yml`, and the example's `requirements.yml` pins `v0.5.2`; `pyproject.toml` and `uv.lock` are the release's | the person's word for the version; the release moved `pyproject.toml` and `uv.lock` in `0.5.1` | none |
| [D11](#d11) | the sync compares with `cmp -s`, writes `config.yaml` and its copy with `cp` to a temporary name beside the target, `rm -f` of the target and `mv -f` into its place, and prints `config.yaml` whenever it writes | `rm -f` removes a link and `mv -f` onto a link to a folder would move the file into it; `cp` onto a link follows it; the tools are POSIX, so a test runs the real script; printing on every write keeps the restart whenever a retry finds the live file already equal | `rsync` for `config.yaml` and its copy (a test needs a real `rsync`) |
| [D12](#d12) | a restore that fails, or is cut off, after the removal of the copy leaves it removed: the next `apply` writes the blueprint's `config.yaml`, and the settings saved in the box's own are lost. Nothing is set aside, and nothing is put back | the import may have half written `config.yaml`, with no plugin enabled, and only a missing copy makes the next `apply` repair it; up to `0.5.1` every `apply` overwrote the file so. The loss is accepted, and the documents say it. Three rounds of a put-back each opened a new loss, or a race with the agent (converge S6, S8, S9, S10) | setting `config.yaml` and its copy aside and putting them back (files that outlive a cut-off run, and moves in a folder a running agent writes) |

### D1

The inner script is a single-quoted `sh -c` of the template: no single quote may appear in it. The staged `config.yaml` is left out of the entries given to `rsync`. The compare and the writes run only when the staged `config.yaml` exists; the base blueprint always stages one, and a test of the sync may stage none.

### D2

The entries other than `config.yaml` go to the `rsync` line as today, with `--checksum`, and are chowned as today.

### D3

The documents that say so: [host](../../../docs/host.md), [kb](../../../docs/kb.md), [architecture](../../../docs/architecture.md) and the README. A setting to undo goes into the deployment's blueprint.

### D4

```
 staged == copy and live config.yaml exists  ──▶ nothing
 else:  remove the copy ──▶ write config.yaml ──▶ write copy     (an interruption leaves no copy)
```

The temporary names are `.config.yaml.sync` and `.config.yaml.blueprint.sync` in the volume root; each is removed with `rm -f` before `cp` writes it, so a stale file or a link the agent put there is never read or followed.

### D5

`S6_SERVICES_GRACETIME` is in milliseconds, so the grace is 60 s. `StopTimeout` is a `[Container]` key, `TimeoutStopSec` a `[Service]` key of the quadlet.

### D6

The test reads the three from the rendered quadlet, the grace as `S6_SERVICES_GRACETIME` over 1000. Its twin hands the same function swapped values and expects it to name the pair that is too close.

### D7

```
 Stop ─ Read path ─ Remove copy ─ Import ─ Remove KB ─ Sync ─┐        always: Remove zip ─ Remove env ─ Start
                                                             └ block                              
```

A failed import skips the sync, as it skips the KB's removal; `always:` still starts the box, as today.

### D8

The order of `always:` becomes the zip's removal, the env's removal, the start. The zip holds the old install's `.env` in clear, so it goes first.

### D9

[host](../../../docs/host.md) § 7 gets the sentence in its intro and in step 5, where `make migrate` is run.

### D10

`pyproject.toml` and `uv.lock` hold `0.5.1`. The `0.5.1` release moved them, not the build, so this build leaves them.

### D11

```
 cmp -s staged copy ─ equal and live config.yaml exists ──▶ nothing
 rm -f the copy
 cp staged .config.yaml.sync ─ chown ─ rm -f config.yaml ─ mv -f into place ──▶ print "config.yaml"
 cp staged .config.yaml.blueprint.sync ─ chown ─ rm -f the copy ─ mv -f into place
```

A missing copy is a write of both files, whether or not the live file already equals the staged one: a retry after an interruption then still prints, and the box restarts.

### D12

```
 import fails, or the run is cut off ──▶ no copy ──▶ next apply or restore: blueprint's config.yaml, copy, restart
```

The removal is one `rm -rf` of one name, with the service stopped, and a `rescue:` of the restore block runs it again when a step fails, since the import may have written the archive's own copy before it failed; the run then fails. A run cut off during the import runs no `rescue:` and may keep that copy. No state outlives the run but the missing copy, which every sync already repairs.

## Tests

The plan to `T1`–`T6`: every new test is a unit test of a script or a YAML file; none is end-to-end.

| layer | before | added | command |
|---|---|---|---|
| tests collected | 173 | the tests below | `uv run pytest --collect-only -q`, its last line |
| end-to-end | 0 | 0 | none boots a browser or a container |

Added to `tests/test_templates.py`, each running the rendered `box-blueprint-sync.sh.j2` against stubs of `podman`, `rsync` and `chown` and a temporary volume, with the real `cmp`, `cp`, `mv` and `rm`:

| test | holds |
|---|---|
| first sync | `config.yaml` and the copy are written and `config.yaml` is printed; a second run prints nothing |
| a rewrite by the agent | the live file with added keys is left as it is, and nothing is printed |
| a changed blueprint config | the file is replaced whole, the copy follows, and `config.yaml` is printed |
| a copy missing | both written and `config.yaml` printed, whether live equals staged or differs |
| a link at either name, or at a temporary name | a regular file replaces a link to a file and a link to a folder, and what the link pointed at is unchanged |
| no staged `config.yaml` | the script exits 0, writes neither file and hands `rsync` the other entries |
| an interrupted sync | the new `config.yaml` with no copy: both files are written again and `config.yaml` is printed |
| the other entries | `rsync` is handed `./SOUL.md` and never `./config.yaml` |
| a link planted in the gap | a link put at a temporary name right after its removal is refused and what it points at is unchanged; one put at the copy's name while `rsync` runs is replaced |
| the stop times | the grace, `StopTimeout` and `TimeoutStopSec` differ by 10 s or more, in order; a twin on swapped values names the fault |

Changed, not removed (`T5` has nothing to delete): the needles of `box.container.j2` and `box-blueprint-sync.sh.j2`, and in `tests/test_plays.py` the restore tests that read *Read the volume's path* and the order of `always:`. Added to `tests/test_plays.py`: the order of the copy's removal, the import and the sync, and the order of the zip's removal, the env's removal and the start.

Tests deleted or merged (`I16`): none.

## Dependencies

None.

## Risks / Trade-offs

- A deployment that relied on the overwrite to undo a setting must edit its `blueprint/config.yaml`: [D3](#d3), said in the documents.
- The first `apply` on `0.5.2` restarts the box once: the quadlet and the manifest's environment change, and the copy is new. A box at `0.5.1` whose live `config.yaml` Hermes has rewritten gets the blueprint's file back once.
- An archive taken before `0.5.2` holds no copy, so a restore of it puts the blueprint's `config.yaml` in place of the archive's: the settings that archive saved are not kept. An archive taken after a `0.5.2` sync keeps them, while the blueprint is unchanged. [RESTORE.md](../../../examples/box/RESTORE.md) says so.
- A failed restore costs the settings saved in `config.yaml` at the next `apply`: [D12](#d12), accepted, said in the documents.
- A stop of an idle agent takes about 6 s, as today; only a stop during an answer waits longer, up to 60 s.
- The sync tests need `cmp`, `cp`, `mv` and `rm` on `PATH`, which Debian and macOS hold.
- Between the `rm -f` of a name and the `mv -f` into it, the agent, which writes in the same folder, can plant a link to a folder there, and the file lands in that folder. The agent already owns the folder and `config.yaml`, so the gap gives it nothing it lacks; it is accepted.

## Verdict

Ready to build, in the phases of [tasks](tasks.md).
