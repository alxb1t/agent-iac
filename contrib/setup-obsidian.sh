#!/bin/sh
# Set up an Obsidian vault around a clone of the KB on a Mac, with the Git plugin pinned and set to the clone.
# Run by the client; a second run leaves the clone and the client's settings. The steps by hand: docs/kb.md.
set -eu

usage() {
  echo 'usage: sh setup-obsidian.sh <KB repo URL> [<vault folder>]' >&2
  exit 1
}

stop() {
  echo "setup-obsidian: $1" >&2
  exit 1
}

[ $# -eq 1 ] || [ $# -eq 2 ] || usage
url=$1
repo=${url%/}
repo=${repo%.git}
repo=${repo##*[/:]}
case $repo in '' | .* | *[!A-Za-z0-9_.-]*) usage ;; esac
vault=${2:-$HOME/Documents/$repo-vault}

# Every stop comes before the first write.
[ "$(uname -s)" = Darwin ] || stop 'this script is for macOS'
git --version >/dev/null 2>&1 || stop 'git is not installed; install the Command Line Tools, then run this again'
command -v curl >/dev/null 2>&1 || stop 'curl is not installed'
command -v shasum >/dev/null 2>&1 || stop 'shasum is not installed'
apps=/Applications
[ -d "$apps/Obsidian.app" ] || [ -d "$HOME/Applications/Obsidian.app" ] || stop 'Obsidian is not installed; get it from https://obsidian.md, then run this again'
[ ! -e "$vault/.git" ] || stop "$vault is itself a git work tree; name a folder to hold the clone, not the clone"

# The Git plugin runs on the client's machine, so each file is held to its hash before it is installed.
release=https://github.com/Vinzent03/obsidian-git/releases/download/2.45.0
pins='5254eb00e0340bc51040ec35d90bdbb56b0a838d32d107bd259ca9d6a89cefd7  main.js
7b2ad18cbd77e197b983e643a1d85052ed831e672259805a65d646f35748e2e3  manifest.json
fba5d58915b034f9a16662c75ebea8ee1df1ba1d4441af0b022981d59827bb36  styles.css'
tmp=$(mktemp -d "${TMPDIR:-/tmp}/setup-obsidian.XXXXXX")
trap 'rm -rf "$tmp"' EXIT
for file in main.js manifest.json styles.css; do
  curl -fsSL --proto '=https' -o "$tmp/$file" "$release/$file"
done
printf '%s\n' "$pins" | (cd "$tmp" && shasum -a 256 -c - >/dev/null) || stop 'a fetched file of the Git plugin is not the pinned one; nothing is installed'

# The vault is around the clone, so .obsidian/ stays outside the repository: docs/kb.md, section 2.
mkdir -p -- "$vault"
if [ -e "$vault/$repo/.git" ]; then
  echo "left the clone $vault/$repo as it is"
else
  git clone -- "$url" "$vault/$repo"
fi

plugin=$vault/.obsidian/plugins/obsidian-git
mkdir -p -- "$plugin"
cp -- "$tmp"/* "$plugin/"
if [ -e "$plugin/data.json" ]; then
  echo "left $plugin/data.json as it is; in the Git plugin's settings, set Repository folder within the vault to $repo, the pull interval to 1 and the commit-and-sync interval to 5"
else
  printf '{"basePath": "%s", "autoPullInterval": 1, "autoSaveInterval": 5}\n' "$repo" >"$plugin/data.json"
fi
plugins=$vault/.obsidian/community-plugins.json
if [ -e "$plugins" ]; then
  echo "left $plugins as it is; in Obsidian's community plugins, turn the Git plugin on"
else
  echo '["obsidian-git"]' >"$plugins"
fi
# Obsidian writes `{}` at its first open, which holds no setting of the client's.
app=$vault/.obsidian/app.json
if [ -e "$app" ] && [ "$(tr -d '[:space:]' <"$app")" != '{}' ]; then
  echo "left $app as it is; under Files and links, set Default location for new notes to In the folder specified below, Folder to create new notes in to $repo, and Default location for new attachments to Same folder as current file"
else
  printf '{"newFileLocation": "folder", "newFileFolderPath": "%s", "attachmentFolderPath": "./"}\n' "$repo" >"$app"
fi

echo "open $vault as a vault in Obsidian, and trust it when Obsidian asks"
