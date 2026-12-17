# Backup on r2 — tasks

The upload through a file, then the jurisdiction, then the documents and `0.5.1`; why: [design](design.md).

## Progress

- [x] 1 — the upload through an encrypted file · moderate
- [x] 2 — the jurisdiction in `backup` · moderate
- [x] 3 — the documents and the version 0.5.1 · moderate

## 1 — the upload through an encrypted file

- [x] 1.1 In `roles/box/templates/box-backup.sh.j2`, set Jinja `sealed` to `<box_config>/<name>/backup.zip.age`; `>`
  `age` into it, `fail "the encryption of $archive failed"`; `rclone copyto` it, the upload's `fail` kept ([D1](design.md#d1)).
  Verify: `grep -q 'rclone copyto' roles/box/templates/box-backup.sh.j2` exits `0`.
- [x] 1.2 Same file: the one-line `EXIT` trap also runs `rm -f {{ sealed }}`; the comments at the top and over the trap
  say the encrypted file, and why the upload needs a file, without the words `rclone rcat`.
  Verify: `grep -q '^trap .*sealed' roles/box/templates/box-backup.sh.j2` exits `0`.
- [x] 1.3 In `roles/box/defaults/main.yml`, `box_rclone` gains `RCLONE_CONFIG_R2_NO_HEAD: "true"`, with a comment
  naming R2's `501` on the `HEAD` after an upload.
  Verify: `grep -q 'RCLONE_CONFIG_R2_NO_HEAD' roles/box/defaults/main.yml` exits `0`.
- [x] 1.4 In `tests/test_templates.py`'s `BACKUP_STUBS` ([D4](design.md#d4)): the `rclone` stub's `rcat` fails; add a
  `copyto` that copies `$2` to `$UPLOAD` only when `RCLONE_CONFIG_R2_NO_HEAD` is `true` and `$2` is a file.
  Verify: `grep -q 'copyto)' tests/test_templates.py` exits `0`.
- [x] 1.5 Same file: add `COPYTO_RC`, the exit of `copyto`, in place of `RCAT_RC`, and `AGE_RC`, the exit of the `age`
  stub after its `cat`; `run_backup`'s env passes both.
  Verify: `git grep -c 'RCAT_RC' -- tests` prints nothing.
- [x] 1.6 Same file: `rcat_rc` becomes `upload_rc` at `run_backup` and its callers; add `age_rc`, `env_edit` over the
  rendered `rclone.env.j2` as the env file, `box_config` under `tmp_path`, and `sealed_path(tmp_path)`.
  Verify: `git grep -c 'rcat_rc' -- tests` prints nothing.
- [x] 1.7 Same file: the `box-backup.sh.j2` needle is `rclone copyto`; `rclone.env.j2`'s needles gain
  `RCLONE_CONFIG_R2_NO_HEAD=true`.
  Verify: `grep -q 'RCLONE_CONFIG_R2_NO_HEAD=true' tests/test_templates.py` exits `0`.
- [x] 1.8 Same file, `test_backup_uploads_the_encrypted_archive_and_keeps_five`: the logged `rclone rcat` line becomes
  `rclone copyto`, its source `sealed_path(tmp_path)`, a file gone after the run.
  Verify: `git grep -c 'rclone rcat' -- tests/test_templates.py` prints nothing.
- [x] 1.9 Same file: `test_a_failed_upload_fails_logs_and_removes_the_zip` also asserts `upload` in the error line and
  no encrypted file; `test_zip_check_catches_a_dropped_trap` also asserts `sealed_path(tmp_path).exists()`.
  Verify: `grep -q 'assert sealed_path(tmp_path).exists()' tests/test_templates.py` exits `0`.
- [x] 1.10 Same file: add `test_a_failed_encryption_uploads_nothing_and_logs` (non-zero, `encryption` logged, no
  `rclone` call, neither file left) and `test_an_upload_without_no_head_fails` (`env_edit` drops the `NO_HEAD` line).
  Verify: `uv run pytest -q tests/test_templates.py -k "failed_encryption or without_no_head"` exits `0`.

## 2 — the jurisdiction in `backup`

- [x] 2.1 In `plugins/module_utils/box_schema.py`, `R2_URL` takes an optional `.eu`, `.us` or `.fedramp` after the
  account id ([D2](design.md#d2), [D3](design.md#d3)); its comment and the error message name them.
  Verify: `grep -q 'fedramp' plugins/module_utils/box_schema.py` exits `0`.
- [x] 2.2 In `tests/test_box_schema.py`, add `test_a_box_with_a_jurisdiction_is_accepted` over `eu`, `us` and `fedramp`,
  and to `test_bad_value_is_refused` a `backup` ending the account id in `.de`, in `.EU` and in a bare `.`.
  Verify: `uv run pytest -q tests/test_box_schema.py -k box_with_a_jurisdiction` exits `0`.
- [x] 2.3 In `tests/test_templates.py`, add `test_a_jurisdiction_names_its_own_endpoint`: for an `.eu` `backup`,
  `rclone.env.j2` holds `https://<account id>.eu.r2.cloudflarestorage.com` and `box-backup.sh.j2` names `r2:<bucket>`.
  Verify: `uv run pytest -q tests/test_templates.py -k own_endpoint` exits `0`.
- [x] 2.4 In `roles/box/defaults/main.yml`, the comment over `box_r2_account` gives both forms of `backup`, and says the
  value keeps the jurisdiction.
  Verify: `grep -q 'jurisdiction' roles/box/defaults/main.yml` exits `0`.

## 3 — the documents and the version 0.5.1

- [x] 3.1 In `docs/host.md` § 1, the bucket's creation says a jurisdiction is chosen there, when the bucket is made, and
  that you cannot change it later.
  Verify: `grep -q 'cannot change' docs/host.md` exits `0`.
- [x] 3.2 In `docs/host.md` § 1, the `box.yaml` step gives `r2:<account id>.<jurisdiction>/<bucket>` with `eu`, `us` and
  `fedramp`, and an `.eu` example.
  Verify: `grep -q 'r2:<account id>.<jurisdiction>/<bucket>' docs/host.md` exits `0`.
- [x] 3.3 In `README.md`'s step on `box.yaml`, `backup` names the optional jurisdiction.
  Verify: `grep -q 'jurisdiction' README.md` exits `0`.
- [x] 3.4 In `docs/architecture.md`, the comment on `box.yaml`'s `backup` names the optional jurisdiction.
  Verify: `grep -q 'jurisdiction' docs/architecture.md` exits `0`.
- [x] 3.5 In `docs/architecture.md`'s *Backups*, the night's archive is encrypted into a file, uploaded with
  `rclone copyto` and removed ([D1](design.md#d1)).
  Verify: `grep -q 'rclone copyto' docs/architecture.md` exits `0`.
- [x] 3.6 In `galaxy.yml`, `version` is `0.5.1`.
  Verify: `grep -q '^version: 0.5.1$' galaxy.yml` exits `0`.
- [x] 3.7 In `examples/box/requirements.yml`, the pin is `v0.5.1`.
  Verify: `grep -q 'version: v0.5.1' examples/box/requirements.yml` exits `0`.
