---
bump: patch
version: v0.5.1
---

# Backup on r2

`make backup` ends clean on R2 and keeps five archives, and a bucket with a jurisdiction can be used.

Reading map: [design](design.md) why the upload goes through a file, [tasks](tasks.md) the phases.

## Why

The nightly backup streams the encrypted archive into `rclone rcat`. Debian 13's `rclone` 1.60.1 then asks R2 for the
upload's version, R2 answers `501`, and the script ends before the prune, so old archives are never deleted.

A bucket with a Cloudflare jurisdiction has its own endpoint, and `box.yaml`'s `backup` pattern refuses it.

## What Changes

- *Nightly backup by archive, encrypt, upload* → the box encrypts into a file on its disk, uploads that file, and
  removes it on every exit.
- *box.yaml holds five fields and an optional kb* → `backup` may name a jurisdiction: `eu`, `us` or `fedramp`.
- The collection and the example's pin move to `0.5.1`, and the documents say both.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `box-backup`: the upload goes through an encrypted file.
- `box-contracts`: the form of `backup`.

## Impact

- Code: `roles/box/templates/box-backup.sh.j2`, `roles/box/defaults/main.yml`, `plugins/module_utils/box_schema.py`.
- Tests: `tests/test_templates.py`, `tests/test_box_schema.py`.
- Documents: `docs/host.md`, `docs/architecture.md`, `README.md`.
- Version: `galaxy.yml`, `examples/box/requirements.yml`.

A box in service takes the fix with `make apply`: [design](design.md#migration-plan).

## Not in this change

- A host that is also a Tailscale exit node: a later version
- The config, the restarts and 0005·R5: the second patch
- The notes and the docs, the bootstrap URL's version included: the third patch
