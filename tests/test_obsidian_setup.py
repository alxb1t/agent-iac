"""setup-obsidian.sh: the vault it lays out, its pinned plugin, its stops, and what a second run leaves."""

import hashlib
import json
import os
import re
import shutil
import subprocess
import types

import pytest

from conftest import ROOT

SCRIPT = ROOT / "contrib" / "setup-obsidian.sh"
RELEASE = "https://github.com/Vinzent03/obsidian-git/releases/download/2.45.0"
# The pins of 0011-model-and-client design D6.
PINS = {
    "main.js": "5254eb00e0340bc51040ec35d90bdbb56b0a838d32d107bd259ca9d6a89cefd7",
    "manifest.json": "7b2ad18cbd77e197b983e643a1d85052ed831e672259805a65d646f35748e2e3",
    "styles.css": "fba5d58915b034f9a16662c75ebea8ee1df1ba1d4441af0b022981d59827bb36",
}
STAND_INS = {name: f"stand-in {name}\n".encode() for name in PINS}
FETCH = """  curl -fsSL --proto '=https' -o "$tmp/$file" "$release/$file\""""
PIN_CHECK = """printf '%s\\n' "$pins" | (cd "$tmp" && shasum -a 256 -c - >/dev/null)"""
APPS = "\napps=/Applications\n"
# The KB and the vault as the script is given them, from the folder it runs in.
KB, VAULT = "example-kb.git", "mac/vault"
DATA = {"basePath": "example-kb", "autoPullInterval": 1, "autoSaveInterval": 5}
APP = {"newFileLocation": "folder", "newFileFolderPath": "example-kb", "attachmentFolderPath": "./"}
# The two halves of the guard that leaves an app.json as it is.
APP_THERE = '[ -e "$app" ] && '
APP_SET = """[ "$(tr -d '[:space:]' <"$app")" != '{}' ]"""
# Writes the stand-in of the URL's file where `-o` says, e.g. `-o /tmp/x/main.js <release>/main.js`.
CURL = """printf '%s\\n' "$*" >>"$CALLS"
while [ $# -gt 1 ]; do
  [ "$1" != -o ] || out=$2
  shift
done
printf 'stand-in %s\\n' "${1##*/}" >"$out\""""


def script_tag_faults(kb_text, galaxy_text):
    """Return how the script's tag in the KB doc parts from the collection, e.g. v0.5.5 against 0.5.6 → ["tag v0.5.5, version 0.5.6"]."""
    url = re.search(r"agent-iac/(v[^/\s]+)/contrib/setup-obsidian\.sh", kb_text)
    version = re.search(r"^version: (\S+)$", galaxy_text, re.M)
    if not url or not version:
        return ["url" if not url else "version"]
    return [] if url[1] == f"v{version[1]}" else [f"tag {url[1]}, version {version[1]}"]


# 0011-model-and-client design D9.
def test_the_kb_document_fetches_the_script_of_the_collections_version():
    assert script_tag_faults((ROOT / "docs" / "kb.md").read_text(), (ROOT / "galaxy.yml").read_text()) == []
    stale = "curl -fsSLO https://raw.githubusercontent.com/alxb1t/agent-iac/v0.5.5/contrib/setup-obsidian.sh\n"
    assert script_tag_faults(stale, "version: 0.5.6\n") == ["tag v0.5.5, version 0.5.6"]
    assert script_tag_faults("no curl line\n", "version: 0.5.6\n") == ["url"]
    assert script_tag_faults(stale, "no version\n") == ["version"]


def stub(bin_dir, name, body):
    path = bin_dir / name
    path.write_text(f"#!/bin/sh\n{body}\n")
    path.chmod(0o755)


@pytest.fixture
def mac(tmp_path):
    """Return a scratch Mac in tmp_path: a `PATH` of its own, a home, Obsidian in the apps folder, a bare KB beside it."""
    bin_dir, root, work = tmp_path / "bin", tmp_path / "mac", tmp_path / "work"
    for folder in (bin_dir, root / "home", root / "tmp", root / "apps" / "Obsidian.app"):
        folder.mkdir(parents=True)
    stub(bin_dir, "uname", "echo Darwin")
    stub(bin_dir, "curl", CURL)
    for tool in ("git", "shasum"):
        stub(bin_dir, tool, f'exec {shutil.which(tool)} "$@"')
    # The system's own, whatever stands before them on the caller's `PATH`.
    for tool in ("mktemp", "mkdir", "cp", "rm", "tr"):
        stub(bin_dir, tool, f'exec {shutil.which(tool, path=os.defpath)} "$@"')
    env = {**os.environ, "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_SYSTEM": "/dev/null"}
    identity = ["-c", "user.name=example", "-c", "user.email=example@example.invalid"]
    for words in (
        ["init", "-q", "-b", "main", str(work)],
        ["-C", str(work), "commit", "-q", "--allow-empty", "-m", "a note"],
        ["clone", "-q", "--bare", str(work), str(tmp_path / KB)],
    ):
        subprocess.run(["git", *identity, *words], check=True, capture_output=True, env=env)
    return types.SimpleNamespace(cwd=tmp_path, bin=bin_dir, root=root, calls=tmp_path / "calls")


def pins(text):
    """Return the script's pinned hash of each file, e.g. `<sha256>  main.js` → {"main.js": "<sha256>"}."""
    return {name: digest for digest, name in re.findall(r"\b([0-9a-f]{64})  ([\w.]+)", text)}


def without(text, instead):
    """Return an edit of the script that swaps text out, e.g. a guard for `true`, its twin."""

    def edit(script):
        assert text in script
        return script.replace(text, instead)

    return edit


def run(mac, *args, edit=lambda script: script, real_pins=()):
    """Run a copy of the script on the scratch Mac, each pin but real_pins the stand-in's, e.g. KB → exit 0, a vault."""
    text = SCRIPT.read_text()
    assert APPS in text
    text = text.replace(APPS, f"\napps={mac.root / 'apps'}\n")
    for name, pin in pins(text).items():
        if name not in real_pins:
            text = text.replace(pin, hashlib.sha256(STAND_INS[name]).hexdigest())
    copy = mac.cwd / "setup-obsidian.sh"
    copy.write_text(edit(text))
    env = {
        "PATH": str(mac.bin),
        "HOME": str(mac.root / "home"),
        "TMPDIR": str(mac.root / "tmp"),
        "CALLS": str(mac.calls),
        "GIT_CONFIG_GLOBAL": "/dev/null",
        "GIT_CONFIG_SYSTEM": "/dev/null",
    }
    return subprocess.run(["/bin/sh", str(copy), *args], cwd=mac.cwd, env=env, capture_output=True, text=True, check=False)


def tree(root):
    """Return each path under root with a file's bytes, e.g. {"home": None, "home/note.md": b"a note\\n"}."""
    return {str(p.relative_to(root)): p.read_bytes() if p.is_file() else None for p in sorted(root.rglob("*"))}


def test_the_script_lays_out_the_vault(mac):
    done = run(mac, KB)
    assert done.returncode == 0, done.stderr
    vault = mac.root / "home" / "Documents" / "example-kb-vault"
    # .obsidian/ lies outside the clone, where the box cannot write it.
    assert sorted(p.name for p in vault.iterdir()) == [".obsidian", "example-kb"]
    log = subprocess.run(["git", "-C", str(vault / "example-kb"), "log", "--format=%s"], check=True, capture_output=True, text=True)
    assert log.stdout == "a note\n"
    plugin = vault / ".obsidian" / "plugins" / "obsidian-git"
    assert {p.name: p.read_bytes() for p in plugin.iterdir() if p.name != "data.json"} == STAND_INS
    assert json.loads((plugin / "data.json").read_text()) == DATA
    assert json.loads((vault / ".obsidian" / "community-plugins.json").read_text()) == ["obsidian-git"]
    assert json.loads((vault / ".obsidian" / "app.json").read_text()) == APP
    assert done.stdout.splitlines()[-1] == f"open {vault} as a vault in Obsidian, and trust it when Obsidian asks"
    assert "left" not in done.stdout
    # Each file comes from the release into a folder of the script's own, gone when it ends.
    scratch = rf" -o {re.escape(str(mac.root / 'tmp'))}/setup-obsidian\.\w{{6}}/"
    fetched = [re.sub(scratch, " -o ", call) for call in mac.calls.read_text().splitlines()]
    assert fetched == [f"-fsSL --proto =https -o {name} {RELEASE}/{name}" for name in PINS]
    assert list((mac.root / "tmp").iterdir()) == []


def test_the_script_pins_the_release_and_its_hashes():
    text = SCRIPT.read_text()
    assert pins(text) == PINS
    assert f"\nrelease={RELEASE}\n" in text
    assert [line for line in text.splitlines() if re.match(r"\s*curl\b", line)] == [FETCH]
    assert PIN_CHECK in text


# A file is held to its own pin: 0011-model-and-client design D6, step 2.
@pytest.mark.parametrize("real_pins", [tuple(PINS), *((name,) for name in PINS)])
def test_a_file_with_another_hash_installs_nothing(mac, real_pins):
    before = tree(mac.root)
    done = run(mac, KB, real_pins=real_pins)
    assert done.returncode == 1
    assert "is not the pinned one; nothing is installed" in done.stderr
    assert tree(mac.root) == before
    unchecked = run(mac, KB, real_pins=real_pins, edit=without(PIN_CHECK, "true"))
    assert unchecked.returncode == 0
    assert (mac.root / "home" / "Documents" / "example-kb-vault" / ".obsidian" / "plugins" / "obsidian-git" / "main.js").is_file()


COUNT = "[ $# -eq 1 ] || [ $# -eq 2 ]"


# Each case is refused by one guard alone; without it the script goes on.
@pytest.mark.parametrize(
    ("args", "guard", "instead"),
    [
        ([], COUNT, "true"),
        ([KB, VAULT, "more"], COUNT, "true"),
        (["example/.git"], "'' | ", ""),
        (["example/.hidden"], ".* | ", ""),
        (["example/a b"], " | *[!A-Za-z0-9_.-]*", ""),
        (['example/a"b.git/'], " | *[!A-Za-z0-9_.-]*", ""),
    ],
)
def test_a_wrong_argument_prints_usage(mac, args, guard, instead):
    before = tree(mac.root)
    done = run(mac, *args)
    assert done.returncode == 1
    assert done.stderr == "usage: sh setup-obsidian.sh <KB repo URL> [<vault folder>]\n"
    assert tree(mac.root) == before
    assert not mac.calls.exists()
    assert not run(mac, *args, edit=without(guard, instead)).stderr.startswith("usage: ")


def test_an_app_in_the_home_applications_folder_counts(mac):
    (mac.root / "home" / "Applications").mkdir()
    (mac.root / "apps" / "Obsidian.app").rename(mac.root / "home" / "Applications" / "Obsidian.app")
    done = run(mac, KB, VAULT)
    assert done.returncode == 0, done.stderr
    assert (mac.root / "vault" / ".obsidian" / "community-plugins.json").is_file()


# What breaks the scratch Mac, the guard that stops on it, and the reason its line names.
STOPS = {
    "another system": (lambda mac: stub(mac.bin, "uname", "echo Linux"), '[ "$(uname -s)" = Darwin ]', "is for macOS"),
    "the stub of git": (lambda mac: stub(mac.bin, "git", "exit 1"), "git --version >/dev/null 2>&1", "git is not installed"),
    "no curl": (lambda mac: (mac.bin / "curl").unlink(), "command -v curl >/dev/null 2>&1", "curl is not installed"),
    "no shasum": (lambda mac: (mac.bin / "shasum").unlink(), "command -v shasum >/dev/null 2>&1", "shasum is not installed"),
    "no Obsidian": (
        lambda mac: (mac.root / "apps" / "Obsidian.app").rmdir(),
        '[ -d "$apps/Obsidian.app" ] || [ -d "$HOME/Applications/Obsidian.app" ]',
        "Obsidian is not installed",
    ),
    "a vault that is a work tree": (
        lambda mac: (mac.root / "vault" / ".git").mkdir(parents=True),
        '[ ! -e "$vault/.git" ]',
        "is itself a git work tree",
    ),
}


@pytest.mark.parametrize("case", STOPS)
def test_a_stop_changes_nothing(mac, case):
    breaks, guard, reason = STOPS[case]
    breaks(mac)
    before = tree(mac.root)
    done = run(mac, KB, VAULT)
    assert done.returncode == 1
    assert [line for line in done.stderr.splitlines() if reason in line] == [done.stderr.strip()]
    assert done.stderr.startswith("setup-obsidian: ")
    assert tree(mac.root) == before
    assert not mac.calls.exists()
    assert reason not in run(mac, KB, VAULT, edit=without(guard, "true")).stderr


def test_a_second_run_leaves_the_clients_settings(mac):
    first = run(mac, KB, VAULT)
    assert first.returncode == 0, first.stderr
    vault = mac.root / "vault"
    plugin = vault / ".obsidian" / "plugins" / "obsidian-git"
    enabled = vault / ".obsidian" / "community-plugins.json"
    (vault / "example-kb" / "note.md").write_text("the client's note\n")
    (plugin / "data.json").write_text('{"basePath": "example-kb", "autoPullInterval": 10}\n')
    enabled.write_text('["obsidian-git", "example"]\n')
    app = vault / ".obsidian" / "app.json"
    app.write_text('{"newFileLocation": "current"}\n')
    (plugin / "main.js").write_text("an update\n")
    before = tree(vault)

    again = run(mac, KB, VAULT)
    assert again.returncode == 0, again.stderr
    # The pinned files are written again; the clone and the client's settings stay.
    assert tree(vault) == {**before, ".obsidian/plugins/obsidian-git/main.js": STAND_INS["main.js"]}
    by_hand = (
        "set Repository folder within the vault to example-kb",
        "the pull interval to 1",
        "the commit-and-sync interval to 5",
        "turn the Git plugin on",
    )
    for words in by_hand:
        assert words in again.stdout
        assert words not in first.stdout
    assert f"left the clone {VAULT}/example-kb as it is" in again.stdout
    app_line = (
        f"left {VAULT}/.obsidian/app.json as it is; under Files and links, set Default location for new notes to "
        "In the folder specified below, Folder to create new notes in to example-kb, "
        "and Default location for new attachments to Same folder as current file"
    )
    assert app_line in again.stdout.splitlines()
    assert "app.json" not in first.stdout

    assert run(mac, KB, VAULT, edit=without('[ -e "$vault/$repo/.git" ]', "false")).returncode != 0
    assert run(mac, KB, VAULT, edit=without('[ -e "$plugin/data.json" ]', "false")).returncode == 0
    assert json.loads((plugin / "data.json").read_text()) == DATA
    assert run(mac, KB, VAULT, edit=without('[ -e "$plugins" ]', "false")).returncode == 0
    assert json.loads(enabled.read_text()) == ["obsidian-git"]
    assert run(mac, KB, VAULT, edit=without(APP_THERE + APP_SET, "false")).returncode == 0
    assert json.loads(app.read_text()) == APP

    # An empty file is not `{}`, and is left.
    app.write_text("")
    assert run(mac, KB, VAULT).returncode == 0
    assert app.read_text() == ""
    # With no file, the guard without its first half leaves what is not there.
    app.unlink()
    assert run(mac, KB, VAULT, edit=without(APP_THERE, "")).returncode == 0
    assert not app.exists()


@pytest.mark.parametrize("held", ["{}", " {\n\t}\n"])
def test_an_app_json_that_holds_no_setting_is_written_over(mac, held):
    app = mac.root / "vault" / ".obsidian" / "app.json"
    app.parent.mkdir(parents=True)
    app.write_text(held)
    done = run(mac, KB, VAULT)
    assert done.returncode == 0, done.stderr
    assert json.loads(app.read_text()) == APP
    assert "app.json" not in done.stdout

    app.write_text(held)
    assert run(mac, KB, VAULT, edit=without(f" && {APP_SET}", "")).returncode == 0
    assert app.read_text() == held
