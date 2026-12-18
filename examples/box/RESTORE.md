# Restore this box

How the client, or the operator, brings the box back from its bucket with their own age key, with or without the
operator. Every night the box uploads an encrypted archive, `<name>-<UTC timestamp>.zip.age`, and keeps the newest
five.

```
 R2 bucket ──rclone──▶ your machine ──age -d, your key──▶ backup.zip ──▶ hermes import
```

## With this repo: `make restore`

On a machine that reaches the box as root over SSH, with `ansible-core`, `sops`, `age` and `rclone` installed. The
operator's machine does; the client's does once the operator has added the client's SSH public key at the hand-over,
or once the client has bootstrapped a re-flashed Pi with their own key.

1. Point `SOPS_AGE_KEY_FILE` at your age key file, e.g. `export SOPS_AGE_KEY_FILE=$HOME/client.age`, or put the key
   where sops looks by default. The same key decrypts `secrets.sops.yaml`.
2. Run `make restore`. It downloads the newest archive, decrypts it on your machine, stops the agent, imports the
   archive, runs the blueprint's sync and starts the agent again. With `kb:`, it then rebuilds the knowledge base from
   the archive's `kb.bundle`, its history, and fetches its repo, so a commit never pushed on the branch the box had
   checked out comes back; one on another branch does not come back as a branch, and a file never committed does not
   come back. A plain `.zip`, or an archive with no `kb.bundle`, clones it from the repo. History the repo dropped since
   the archive, e.g. rewritten to remove a secret, also comes back, and the box pushes it again at a turn's end: to get
   the repo's KB alone, send the agent no message, run `podman exec <name> rm -rf /opt/data/kb` on the box, as the box
   user, then `make apply`, which clones it afresh and drops the commits never pushed. The decrypted copy is
   removed from your machine and from the box. An archive taken before `0.5.2` has no copy of the blueprint's
   `config.yaml`, so the blueprint's file replaces the archive's own. When a restore fails, run it again: the next
   `make apply` would otherwise put the blueprint's `config.yaml` in place, without the settings saved in it.

`make status` names the newest archive. To restore an older one, name it:

```sh
ansible-playbook alxb1t.agent_iac.restore -e box_file=$PWD/box.yaml -e box_archive=example-20261001T040000Z.zip.age
```

`make restore` names the archive it picked before it downloads it, and stops on a newest archive dated in the
future: no nightly run wrote it, so the box that uploaded it was compromised. Rotate the R2 token, then name an
archive from before the compromise, as above.

An archive already on your machine, `.zip` or `.zip.age`, restores with `make migrate ZIP=<path>`, a path with no
space in it. A `.zip.age`, e.g. one downloaded from the bucket, keeps its `.env`. A `.zip` is a hand-installed Hermes's
`hermes backup` zip, per section 7 of the [host checklist](../../docs/host.md): its `.env` is removed, so the secrets
come from sops.

## By hand: the dashboard, `age` and `hermes`

Without this repo or the box, on any machine with `age` and Hermes installed:

1. In the Cloudflare dashboard, open the R2 bucket and download the archive, e.g. `example-20261001T040000Z.zip.age`.
2. Decrypt it with your key:

   ```sh
   age -d -i <key> -o backup.zip example-20261001T040000Z.zip.age
   ```

3. Import it into Hermes: `hermes import backup.zip`. Then delete `backup.zip`: it is your agent's state in clear.

## A KB wiped on GitHub

The knowledge base's history comes back from an archive. Do this on your own machine, with your own GitHub access, never
through the box.

1. Pick an archive from before the wipe, and do it soon: the box keeps its newest five.
2. Download it from the R2 bucket, decrypt it with your key, and take `kb.bundle` out of the zip:

   ```sh
   age -d -i <key> -o backup.zip example-20261001T040000Z.zip.age
   unzip backup.zip kb.bundle
   ```

3. Clone the bundle and point the clone at the KB repo:

   ```sh
   git clone --branch <branch> kb.bundle <folder>
   git -C <folder> remote set-url origin <the KB repo>
   ```

4. Push the history back:

   ```sh
   git -C <folder> push --force origin <branch>
   ```

   Where a ruleset blocks force pushes, set it to **Disabled** for this push and **Active** again after.
5. Delete `backup.zip`: it is your agent's state in clear. Keep the downloaded `.zip.age` until the KB is back.
6. When the box's clone is damaged too, run `make migrate ZIP=<the .zip.age>`, which also takes the agent back to that
   archive; `make restore` takes no archive's name. A box whose agent had a turn since the wipe may have pulled it and
   would push it again: count its clone as damaged, and send the agent no message from step 4 until this step is done.
