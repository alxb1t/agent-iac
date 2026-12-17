# the backup · a patch · hard · 2026-12-17

**`make backup` ends clean on R2 and keeps five archives, and a bucket with a jurisdiction can be used.**

At c35564e, 2026-12-17.

## Facts

- The archive is streamed, `podman unshare cat | age | rclone rcat`, and a failure there ends the script before the prune (`roles/box/templates/box-backup.sh.j2:25-33` at `c35564e`)
- The host's `rclone` is the distribution's package, with no version named (`roles/box/defaults/main.yml:21-29` at `c35564e`)
- The remote is read wholly from env, one mapping for the box's script, `status` and the restore's fetch (`roles/box/defaults/main.yml:12-19`, `playbooks/status.yml:18`, `roles/box/tasks/fetch.yml:72`, `roles/box/tasks/fetch.yml:108` at `c35564e`)
- The box user has a `0700` folder per box on the disk, where restore puts its zip (`roles/box/tasks/box.yml:19`, `playbooks/restore.yml:46` at `c35564e`)
- The spec forbids an unencrypted copy outside the state volume, and says nothing of an encrypted one (`openspec/specs/box-backup/spec.md:71-76` at `c35564e`)
- The tests' stub `rclone` accepts every `rcat`, so the gate could not see the fault (`tests/test_templates.py:183-189` at `c35564e`)
- `backup` must match `r2:<32 hex>/<bucket>`, with no place for a jurisdiction (`plugins/module_utils/box_schema.py:23`, `plugins/module_utils/box_schema.py:68-69` at `c35564e`)
- The endpoint is built from all the text between `r2:` and the first `/`, so `r2:<account id>.eu/<bucket>` already yields the right host; only the pattern refuses it (`roles/box/defaults/main.yml:8`, `roles/box/defaults/main.yml:18` at `c35564e`)
- The form of `backup` is stated in the spec, the documents and line 27 of the root `README.md` (`openspec/specs/box-contracts/spec.md:30`, `docs/architecture.md:106`, `docs/host.md:26-28` at `c35564e`)
- The example pins 0.5.0, the version line 4 of the root `galaxy.yml` holds (`examples/box/requirements.yml:5` at `c35564e`)

## Decisions

| # | decision | the reason that settled it |
|---|---|---|
| 0 | one patch, `0.5.1`, holds both fixes | the person's word: three patches, this is the first, and a jurisdiction is a patch, not docs alone |
| 1 | before the cut, one commit on `main` outside this change: `CLAUDE.md` becomes `AGENTS.md`, a `CLAUDE.md` holding `@AGENTS.md` stays, and `AGENTS.md` gains a `**Worktrees:**` line naming the parent folder | the cut halts with no root `AGENTS.md`, and the ship run with no `Worktrees:` |
| 2 | `box-backup` encrypts to `<box_config>/<name>/backup.zip.age`, then uploads it with `rclone copyto`; the file goes on every exit, beside the volume's zip; the encryption and the upload each fail with their own line in the log; `box_rclone` gains `RCLONE_CONFIG_R2_NO_HEAD: "true"` | `rclone` 1.60.1, Debian 13's, follows each upload with a `HEAD` naming the version id R2 returned, and R2 answers `501`; its `no_head` skips that only for a size known up front, which a stream has not and a file has; read in its `backend/s3/s3.go`. Rejected: `rclone` from upstream (1.61.0 fixed it, but no security updates from the distribution); a larger streaming cutoff (the archive in memory); `/tmp` (may be memory on Debian 13) |
| 3 | a jurisdiction is written `r2:<account id>.<jurisdiction>/<bucket>`, and stays optional | it mirrors Cloudflare's own host, `<account id>.<jurisdiction>.r2.cloudflarestorage.com`; no new key, and every valid `box.yaml` stays valid |
| 4 | the jurisdictions accepted are exactly `eu`, `us` and `fedramp` | the three of Cloudflare's *Data location* page, read 2026-12-17; a typo is refused before any connection |
| 5 | before the cut, `copyto` with `no_head` is run by 1.60.1 against a real bucket, once single-part and once multipart (above 200 MiB); both must exit 0; done, and both passed | decision 2 is read from the source, not run, and the gate reaches no bucket; a failure reopens decision 2 |
| 6 | the tests' stub `rclone` behaves as 1.60.1 on R2: `rcat` fails, and `copyto` fails unless `RCLONE_CONFIG_R2_NO_HEAD` is `true` and its source is a file | the stub that accepts everything let the fault ship |
| 7 | `docs/host.md` § 1 says where a jurisdiction is chosen, that it cannot be changed later, and how `backup` names it | a client picks it when the bucket is made |

## Dependencies

None.

## Phases

1  the upload through an encrypted file · moderate
2  the jurisdiction in `backup` · moderate
3  the documents and the version 0.5.1 · moderate

## Not in this

- A host that is also a Tailscale exit node: a later version
- The config, the restarts and 0005·R5: the second patch
- The notes and the docs, the bootstrap URL's version included: the third patch

## For the cut

1. **backup-on-r2** · patch · after: none · debt: none · decide: recommended
   - models: build claude-sonnet-5-5 high · converge claude-sonnet-5-5 high · release claude-sonnet-5-5 medium · cut claude-sonnet-5-5 high · conformance claude/claude-sonnet-5-5 high · adversarial claude/claude-fable-5-2 high · fix claude/claude-sonnet-5-5 medium
   - **Acceptance:** `make gate`; `uv run pytest -q tests/test_templates.py tests/test_box_schema.py`; `! grep -q 'rclone rcat' roles/box/templates/box-backup.sh.j2`; `grep -q 'RCLONE_CONFIG_R2_NO_HEAD' roles/box/defaults/main.yml`; `grep -q '^version: 0.5.1$' galaxy.yml`
