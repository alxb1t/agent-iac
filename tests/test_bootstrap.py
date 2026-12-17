"""bootstrap-pi.sh: its usage, the auth key kept off the command line, the keyring checked before apt sees it."""

import re
import subprocess

import pytest

from conftest import ROOT

SCRIPT = ROOT / "contrib" / "bootstrap-pi.sh"


@pytest.mark.parametrize("args", [[], ["tskey-example", "ssh-ed25519 AAAA example"]])
def test_anything_but_one_argument_prints_usage_and_exits_one(args):
    done = subprocess.run(["sh", str(SCRIPT), *args], capture_output=True, text=True, check=False)
    assert done.returncode == 1
    assert done.stderr.startswith("usage: ")


def auth_key_faults(text):
    """Return how the auth key could reach a command line, e.g. `authkey=$1` → ["argument"]."""
    read = re.search(r"read -r (\w+) </dev/tty", text)
    if not read:
        return ["tty"]
    return ["argument"] if re.search(rf"^\s*{read[1]}=\"?\$\{{?[0-9@*]", text, re.M) else []


# An argument shows in ps and the shell history; the terminal does not (0002·R16).
def test_the_auth_key_is_read_from_the_terminal_never_an_argument():
    assert auth_key_faults(SCRIPT.read_text()) == []


def test_auth_key_check_catches_an_argument():
    assert auth_key_faults("authkey=$1\nIFS= read -r authkey </dev/tty\n") == ["argument"]
    assert auth_key_faults("authkey=$1\n") == ["tty"]


def keyring_faults(text):
    """Return how a cut-short download could reach apt's keyring path, e.g. `curl -o "$keyring"` → ["mktemp"]."""
    curl = re.search(r'curl [^\n]*-o "\$(\w+)" [^\n]*\.gpg', text)
    if not curl:
        return ["curl"]
    var = curl[1]
    faults = [] if re.search(rf"^\s*{var}=\$\(mktemp\)$", text, re.M) else ["mktemp"]
    check = text.find("sha256sum -c", curl.end())
    install = text.find(f'install -m 0644 "${var}" "$keyring"', curl.end())
    return faults + ([] if -1 < check < install else ["install after the check"])


# A download cut short never sits where apt trusts keyrings (0002·S8).
def test_the_keyring_is_checked_before_it_is_installed():
    assert keyring_faults(SCRIPT.read_text()) == []


def test_keyring_check_catches_a_download_straight_to_the_keyring():
    text = 'curl -fsSL -o "$keyring" "https://example.invalid/x.gpg"\necho h | sha256sum -c -\n'
    assert keyring_faults(text) == ["mktemp", "install after the check"]


APT_STEP = re.compile(r"^apt_step\(\) \{\n.*?^\}\n", re.M | re.S)
IPV4 = "-o Acquire::ForceIPv4=true"


def run_apt_step(tmp_path, exit_codes):
    """Run `apt_step install -y x` against a stub `apt-get`, e.g. [1, 0] → (done, ["install -y x", "-o … install -y x"])."""
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    log = tmp_path / "calls"
    stub = bin_dir / "apt-get"
    stub.write_text(f'#!/bin/sh\necho "$*" >>"{log}"\nn=$(wc -l <"{log}")\nset -- {" ".join(map(str, exit_codes))}\nshift $((n - 1))\nexit "$1"\n')
    stub.chmod(0o755)
    function = APT_STEP.search(SCRIPT.read_text())[0]
    env = {"PATH": f"{bin_dir}:/usr/bin:/bin"}
    done = subprocess.run(
        ["sh", "-c", f'set -eu\n{function}\napt_step "$@"\necho went on', "sh", "install", "-y", "x"],
        capture_output=True, text=True, check=False, env=env,
    )
    return done, log.read_text().splitlines()


def test_a_step_that_passes_runs_once_with_no_option(tmp_path):
    done, calls = run_apt_step(tmp_path, [0])
    assert (done.returncode, calls) == (0, ["install -y x"])
    assert "went on" in done.stdout


# An `update` that reached no server exits 0 with no lists, so an install's second try refreshes them over IPv4 first (0008·S1).
def test_a_step_that_fails_once_is_tried_over_ipv4_after_an_ipv4_update(tmp_path):
    done, calls = run_apt_step(tmp_path, [1, 0, 0])
    assert (done.returncode, calls) == (0, ["install -y x", f"{IPV4} update", f"{IPV4} install -y x"])
    assert "went on" in done.stdout
    assert "trying once more over IPv4" in done.stderr


@pytest.mark.parametrize(
    ("exit_codes", "calls"),
    [
        ([1, 1], ["install -y x", f"{IPV4} update"]),
        ([1, 0, 1], ["install -y x", f"{IPV4} update", f"{IPV4} install -y x"]),
    ],
)
def test_a_step_that_fails_twice_stops_with_an_answer(tmp_path, exit_codes, calls):
    done, seen = run_apt_step(tmp_path, exit_codes)
    assert (done.returncode, seen) == (1, calls)
    assert "went on" not in done.stdout
    for words in ("cannot reach the package servers", "network or DNS", "safe to run again", "held lock"):
        assert words in done.stderr


def bare_apt_faults(text):
    """Return each `apt-get` line outside `apt_step`, e.g. `  apt-get update` → ["apt-get update"]."""
    outside = APT_STEP.sub("", text)
    return [line.strip() for line in outside.splitlines() if re.match(r"\s*apt-get\b", line)]


def test_no_apt_get_runs_outside_apt_step():
    assert bare_apt_faults(SCRIPT.read_text()) == []


def test_bare_apt_check_catches_a_line_outside_the_function():
    text = "apt_step() {\n  apt-get \"$@\"\n}\napt-get update\n  apt_step install -y x\n"
    assert bare_apt_faults(text) == ["apt-get update"]


def apt_setting_faults(text):
    """Return each line that writes apt's configuration, e.g. `tee /etc/apt/apt.conf.d/x` → that line."""
    writes = re.compile(r"(?<![0-9&])>(?!&)|\btee\b")
    return [line.strip() for line in text.splitlines() if re.search(r"apt\.conf|Acquire::", line) and writes.search(line)]


def test_no_line_writes_an_apt_conf_file_or_an_acquire_setting():
    assert apt_setting_faults(SCRIPT.read_text()) == []


@pytest.mark.parametrize(
    "line",
    ['echo \'Acquire::ForceIPv4 "true";\' >/etc/apt/apt.conf.d/99ipv4', "printf x | tee /etc/apt/apt.conf.d/99x"],
)
def test_apt_setting_check_catches_a_written_setting(line):
    assert apt_setting_faults(f"{line}\napt-get -o Acquire::ForceIPv4=true update\n") == [line]


def bootstrap_tag_faults(host_text, galaxy_text):
    """Return how the bootstrap's tag in the host doc parts from the collection, e.g. v0.4.0 against 0.5.3 → ["tag v0.4.0, version 0.5.3"]."""
    url = re.search(r"agent-iac/(v[^/\s]+)/contrib/bootstrap-pi\.sh", host_text)
    version = re.search(r"^version: (\S+)$", galaxy_text, re.M)
    if not url or not version:
        return ["url" if not url else "version"]
    return [] if url[1] == f"v{version[1]}" else [f"tag {url[1]}, version {version[1]}"]


# A tag left behind fetches a script the collection no longer ships (0008 design D9).
def test_the_bootstrap_url_of_the_host_doc_is_the_collections_version():
    host, galaxy = ROOT / "docs" / "host.md", ROOT / "galaxy.yml"
    assert bootstrap_tag_faults(host.read_text(), galaxy.read_text()) == []


def test_bootstrap_tag_check_catches_a_stale_tag_and_a_missing_line():
    host = "curl -fsSL https://raw.githubusercontent.com/alxb1t/agent-iac/v0.4.0/contrib/bootstrap-pi.sh | sudo sh\n"
    assert bootstrap_tag_faults(host, "version: 0.5.3\n") == ["tag v0.4.0, version 0.5.3"]
    assert bootstrap_tag_faults("no curl line\n", "version: 0.5.3\n") == ["url"]
    assert bootstrap_tag_faults(host, "version: 0.4.0\n") == []
