## ADDED Requirements


### Requirement: A script sets up the client's vault
The repository SHALL carry `contrib/setup-obsidian.sh`, a POSIX sh script for macOS, run as
`setup-obsidian.sh <KB repo URL> [<vault folder>]`; the vault SHALL default to `<repo>-vault` in the `Documents` folder
of the client's home. It SHALL make the vault folder, clone the KB into it with the client's own access, and install
release `2.45.0` of the Git plugin into the vault's `.obsidian/plugins/obsidian-git`, each file fetched over https and
held to its pinned sha256. It SHALL write the plugin's `data.json` with `basePath` the clone's folder,
`autoPullInterval` 1 and `autoSaveInterval` 5, and `community-plugins.json` naming the plugin, and SHALL end by telling
the client to open the folder as a vault and to trust it.

It SHALL stop, changing nothing, on a system that is not macOS, with no `git`, `curl` or `shasum`, with no Obsidian
app, or when the vault folder is itself a git work tree. It SHALL leave a clone, a `data.json` and a
`community-plugins.json` that are already there, saying what to set by hand, and SHALL install neither Obsidian nor
git. `docs/kb.md` SHALL fetch it by a URL that names the collection's version.

#### Scenario: A fresh vault
- **WHEN** the client runs it with the KB's URL on a Mac with Obsidian and git
- **THEN** the vault holds the clone, the pinned plugin, its `data.json` and `community-plugins.json`, and `.obsidian/`
  lies outside the clone

#### Scenario: A file with another hash
- **WHEN** a fetched plugin file does not match its pinned sha256
- **THEN** the script stops, and nothing is installed

#### Scenario: A second run
- **WHEN** it runs again on a vault whose `data.json` the client changed
- **THEN** the clone, `data.json` and `community-plugins.json` are unchanged, and it says what to set by hand

#### Scenario: A vault that is a clone
- **WHEN** the vault folder given is itself a git work tree
- **THEN** the script stops, changing nothing
