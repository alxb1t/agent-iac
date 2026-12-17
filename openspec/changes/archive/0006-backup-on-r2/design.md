# Backup on r2 — design

How the nightly upload gets past R2, and how `backup` names a jurisdiction. Verdict: ready to build, in the phases of
[tasks](tasks.md).

## Context

`box-backup` streams `podman unshare cat | age | rclone rcat`, and a failed upload ends the script before the prune.
Debian 13's `rclone` 1.60.1 follows each upload with a `HEAD` naming the version id R2 returned, and R2 answers `501`.
Its `no_head` option skips that `HEAD` only for a size known up front: a file has one, a stream has not.

```
 volume zip ──age──▶ <box_config>/<name>/backup.zip.age ──rclone copyto, no_head──▶ R2 ──▶ prune to five
      └────────── both removed by the EXIT trap ─────────┘
```

## Goals / Non-Goals

**Goals:** the backup exits zero against R2 and prunes; a bucket with a jurisdiction is accepted; `0.5.1`.

**Non-Goals:** another `rclone` than the distribution's; another object store; anything in
[the proposal](proposal.md#not-in-this-change).

## Decisions

| id | decision | because | rejected |
|---|---|---|---|
| [D1](#d1) | encrypt to a file, upload it with `rclone copyto` and `no_head` | R2 refuses the `HEAD` after an upload, and `no_head` needs a known size | `rclone` from upstream; a larger streaming cutoff; `/tmp` |
| [D2](#d2) | `r2:<account id>.<jurisdiction>/<bucket>`, the jurisdiction optional | it mirrors Cloudflare's own host, and every valid `box.yaml` stays valid | a new `box.yaml` key |
| [D3](#d3) | the jurisdictions are exactly `eu`, `us`, `fedramp` | a typo is refused before any connection | any word |
| [D4](#d4) | the tests' stub `rclone` behaves as 1.60.1 on R2 | the stub that accepted every upload let the fault ship | a stub that accepts everything |

### D1

`box-backup` writes `age`'s output to `<box_config>/<name>/backup.zip.age`, then runs `rclone copyto` on it.
`box_rclone` gains `RCLONE_CONFIG_R2_NO_HEAD: "true"`, so the env file carries it to the script.

- The folder is the box user's `0700` one on the disk, made by `roles/box/tasks/box.yml`, where restore puts its zip.
- The `EXIT` trap removes the file beside the volume's zip.
- Every run uses those two files, so a run first takes a non-blocking `flock` on `backup.lock` in that folder, before
  the trap is set, and fails with `another backup is running` when it is held.
- The encryption and the upload each `fail` with their own line: `the encryption of $archive failed`, `the upload of
  $archive failed`.

`copyto` with `no_head` was run by 1.60.1 against a real R2 bucket before the cut, single-part and multipart, and both
exited zero. The gate reaches no bucket.

Rejected: `rclone` from upstream (1.61.0 fixed it, but no security updates from the distribution); a larger streaming
cutoff (the archive in memory); `/tmp` (may be memory on Debian 13).

### D2

`backup` is `r2:<account id>/<bucket>` or `r2:<account id>.<jurisdiction>/<bucket>`.
`box_r2_account` in `roles/box/defaults/main.yml` already takes all the text between `r2:` and the first `/`, so the
endpoint is right as built: only `R2_URL` in `plugins/module_utils/box_schema.py` changes.

### D3

The accepted jurisdictions are those of Cloudflare's *Data location* page, read at the grilling: `eu`, `us`,
`fedramp`.

### D4

In `tests/test_templates.py`, the stub `rclone` fails every `rcat`, and fails a `copyto` unless
`RCLONE_CONFIG_R2_NO_HEAD` is `true` and its source is a file. The test's env file is the rendered `rclone.env.j2`, so
the variable reaches the stub the way it reaches the box.

## Tests

Every new test is a unit test of a rendered template or of the validator. No test is deleted or merged, and the change
adds no end-to-end run.

| layer | added | removed | tests |
|---|---|---|---|
| unit, `tests/test_templates.py` | 3 | 0 | a failed encryption; an upload without `no_head`; a jurisdiction's endpoint |
| unit, `tests/test_box_schema.py` | 1 | 0 | a box with a jurisdiction is accepted |
| end-to-end | 0, so 0 runs | 0 | none |

The counts are the test functions [tasks](tasks.md) adds; after the build, `git diff main -U0 -- tests` shows each as a
`+def test_` line. Unknown jurisdictions are new cases of `test_bad_value_is_refused`.

`test_a_failed_upload_fails_logs_and_removes_the_zip`, `test_zip_check_catches_a_dropped_trap` and
`test_backup_uploads_the_encrypted_archive_and_keeps_five` are edited for the file upload, not replaced.

## Dependencies

None.

## Risks / Trade-offs

- The encrypted file needs free disk the size of the archive. A full disk fails the encryption with its own line.
- A power loss leaves the encrypted file on the disk. It is ciphertext, and the next run overwrites it.
- Runs of `box-backup` that overlap share the file, as they already share the volume's zip.
- The gate reaches no bucket: the stub holds what was read of 1.60.1, and [D1](#d1)'s run by hand holds R2.

## Migration Plan

A box in service takes the new script and env file from `make apply`, after its deployment pins `v0.5.1` and installs
it. No `box.yaml` changes, and the bucket's archives stay as they are.

## Verdict

Ready to build.
