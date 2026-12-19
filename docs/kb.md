# agent-iac — the knowledge base

How a box keeps a knowledge base (**KB**) the client reads in Obsidian, and how Hermes Desktop reaches the box. The
operator does section 1 once per box; the client does sections 2 and 3 on their own devices.

```
 agent ──writes──▶ /opt/data/kb ◀──pull, merge, push──▶ private KB repo ◀──pull, commit-and-sync──▶ Obsidian
 Hermes Desktop ──tailnet──▶ <target>:9119 (dashboard login)
```

The box clones the KB once, at the first `make apply` with `kb:` set, and `apply` leaves the clone alone after.
`make restore` and `make migrate` delete `/opt/data/kb`, rebuild it from the archive's bundle, `kb.bundle`, then fetch
the remote, so a commit never pushed on the branch the box had checked out comes back. One on another branch does not
come back as a branch, though the archive's bundle holds it. A file never committed is not restored. A plain `.zip`, or
an archive with no bundle, clones from the remote.

A restore from the bundle also brings back history the remote dropped since the archive, e.g. rewritten to remove a
secret, and the box pushes it again at a turn's end. To get the remote's KB alone, send the agent no message after the
restore, run `podman exec example rm -rf /opt/data/kb`, as the box user, then `make apply`, which clones it afresh. That
also drops the commits never pushed.

The box syncs the KB in the agent's turns, with two plugins:

- **Pull:** once a turn, before the first shell call or the first tool call on a file in the KB, a write included. A
  KB with an uncommitted change is not pulled.
- **Push:** at the turn's end `git-hook` commits and pushes the files the turn changed, under the box's name: for the
  box `example`, `example <example@box.invalid>`. `kb-shell` hands it the notes the agent writes with the shell, which
  name no path.
- **Merge:** then, when the KB is still ahead of the remote, `kb-shell` fetches, merges and pushes. What fails on the
  network or runs out of time is tried again at the next turn's end.

Where the KB sits among the repos: [architecture](architecture.md).

A deployment's own `blueprint/config.yaml` is merged over the base: a mapping key by key, a list or a plain value
whole, save that a key left with no value keeps the base's mapping under it. So a base key can be given another value,
not taken out. A list replaces the base's: a file that sets
`plugins.enabled` keeps `git-hook` and `kb-shell` in it, or the KB is never pushed, and one that sets
`skills.external_dirs` keeps `/opt/hermes/optional-skills/research/llm-wiki`. A deployment's own `SOUL.md` replaces the
base file whole: keep in it the base paragraph naming `/opt/data/kb` and the base voice paragraph.

The model is named in the `model` block of the deployment's `blueprint/config.yaml`, e.g. `model.default`. A login is
made in Hermes Desktop or at the terminal, and stays through `apply`. Taking a login's provider out of that block reads
as a change and puts the base's provider back.

A setting the agent or the dashboard saves in `config.yaml` survives `apply` until the merged blueprint file changes,
e.g. with a value changed in the deployment's file or in the base's. The sync then replaces the file: of the saved
settings it keeps the `model` block, unless the blueprint's own `model` block changed. To undo a saved setting, change a
value in the deployment's `blueprint/config.yaml`; to undo a saved `model` block, change its `model` block. Reload an
open dashboard page after an `apply` that changed `config.yaml`: a save from the stale page can write the old file back,
and no later `apply` repairs it. A restore that fails loses the saved settings at the next `apply`.

## 1 — The operator: the KB repo and its deploy key

1. Make a **private** GitHub repo for the client's KB, e.g. `example/example-kb`. GitHub is the only host the box
   trusts: its host keys are pinned in `blueprints/base/.ssh/kb_known_hosts`, and `blueprints/base/.ssh/config`
   makes every ssh of the agent to GitHub, the plugin's pushes included, use them and the deploy key.
2. Make a key pair for the box alone: `ssh-keygen -t ed25519 -N '' -C example-kb -f kb_deploy`.
3. In the repo's **Settings → Deploy keys**, add `kb_deploy.pub` and tick **Allow write access**. Then, in
   **Settings → Rules → Rulesets**, add a branch ruleset on the default branch, set its **Enforcement status** to
   **Active**, and tick **Restrict deletions** and **Block force pushes**: the deploy key cannot bypass it, so an
   agent steered by a prompt injection cannot erase the KB's history, and the plugin's ordinary pushes still pass.
   A private repo's rulesets need a paid GitHub plan; on the free plan, skip the ruleset and do step 4.
4. On the free plan, nothing stops a rewrite of the history on GitHub, so keep a second clone of the KB repo on your
   own machine. Once, in that clone, run `git config remote.origin.fetch 'refs/heads/*:refs/remotes/origin/*'`, which
   drops the `+` from the fetch rule so that the fetch itself refuses any rewrite, a cut-back included. Then run
   `git pull --ff-only` in it weekly. A rewritten history is refused, which is the alarm, and the clone still holds
   the old history. A note pushed since the last pull can be missing from that clone. Each nightly archive holds the
   KB's history, under the bucket's lock: [RESTORE.md](../examples/box/RESTORE.md) gives the way back from a wiped KB.
5. Run `sops secrets.sops.yaml` and add the private half as a block: a line `KB_DEPLOY_KEY: |`, then every line
   of `kb_deploy`, indented two spaces. Then delete `kb_deploy` and `kb_deploy.pub`.
6. Add the repo's SSH URL to `box.yaml`: `kb: git@github.com:example/example-kb.git`. On a box that ran without
   `kb:`, the agent may already have written `/opt/data/kb`; git clones only into an empty folder, so move it aside
   first: `podman exec example mv /opt/data/kb /opt/data/kb.old`, as the box user.
7. Run `make apply`. It stores the key as a Podman secret of the box user, restarts a running box so the key is
   mounted, and clones the KB into `/opt/data/kb`.

A clone GitHub refuses fails `apply` with the repository and git's message; check the deploy key in step 3.

## 2 — The client: Obsidian

On a Mac, install [Obsidian](https://obsidian.md), then fetch the script and run it with the KB repo's URL, with the
client's own GitHub access:

```sh
curl -fsSLO https://raw.githubusercontent.com/alxb1t/agent-iac/v0.5.8/contrib/setup-obsidian.sh
sh setup-obsidian.sh git@github.com:example/example-kb.git
```

It makes the vault, `~/Documents/example-kb-vault` or the folder given as a second argument, clones the KB repo into it,
and installs release `2.45.0` of the **Git** plugin, set to the clone. It also sets a new note to go in the clone and an
attachment beside its note, writing over an `app.json` of `{}`.

Then open the vault folder in Obsidian and trust it. The script needs git, e.g. from the Command Line Tools, and installs
neither git nor Obsidian. A second run writes the plugin's pinned files again, leaves the clone and the client's
settings, and says what to set by hand. Quit Obsidian before a second run: an open vault may save its own settings over
the ones the script writes.

Where iCloud Drive syncs `Documents`, give a folder outside it as the second argument: iCloud's copies can break the
clone's `.git`.

The steps by hand, e.g. on another system:

1. Install [Obsidian](https://obsidian.md) and, in its community plugins, **Git**.
2. Make a folder for the vault, e.g. `example-vault`, and clone the KB repo into it with the client's own GitHub
   access. Open `example-vault` as the vault, not the clone.
3. In the Git plugin's settings, set **Repository folder within the vault**, as release `2.45.0` of the plugin names it,
   to the clone's folder, e.g. `example-kb`. Then set **Auto pull interval** to `1` minute and **Auto commit-and-sync
   interval** to `5` minutes.
4. In Obsidian's settings, under **Files and links**, set
   **Default location for new notes** to **In the folder specified below**,
   **Folder to create new notes in** to the clone's folder, e.g. `example-kb`, and
   **Default location for new attachments** to **Same folder as current file**, as Obsidian `1.15.1` names them.

A note outside the clone's folder is in no repository and is never pushed.

An iPhone gets no Obsidian and no git client: the Hermes app's Artifacts show the KB as the box holds it, so an edit
from Obsidian shows there after the box's next pull.

The vault is around the clone because the box can write the KB repo. Obsidian keeps its settings and each plugin's
code in the vault's `.obsidian/`, and runs that code on the client's machine, so `.obsidian/` stays outside the
repository. A clone opened as a vault puts it inside, where the box can change it.

Both sides write. The Git plugin pushes an edit made in Obsidian, and the box pulls it in a later turn of the agent.

When the box's merge finds the same lines of a note changed on both sides, or a note added under one name on both, the
remote's version keeps the name and the box's is written beside it, e.g. `note.box-20261218T101500Z.md`. A note the
client deleted and the box changed is kept as that copy alone.

A merge the box cannot finish, e.g. of a note the box deleted and the client changed, or with a file in its way, is
aborted. The box's commits stay on the box, its log says `not merged` at each turn, and the agent is told once a
session to tell the person, and again when the sync gets stuck anew after it healed. A merge or a rebase left in
progress, e.g. by a killed process, stops the sync too, and the agent is told the same way: it stays until a person
ends it in `/opt/data/kb`, e.g. with `git merge --abort`.

## 3 — The client: Hermes Desktop

The dashboard listens on port `9119` of the box's tailnet address only, so the device running Hermes Desktop is on
the tailnet.

1. In Hermes Desktop, add a **Remote gateway** at `http://<target>:9119`, e.g. `http://example-pi.tailnet.example:9119`.
2. Log in with `HERMES_DASHBOARD_BASIC_AUTH_USERNAME` and the password whose hash is
   `HERMES_DASHBOARD_BASIC_AUTH_PASSWORD_HASH`; the [README](../README.md) shows how to make the hash.
