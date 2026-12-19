"""Every template renders with the sample vars, and each carries the lines its file must hold."""

import re
import shlex
import subprocess
from pathlib import Path

import pytest

from conftest import ARCHIVES, OTHER_BOX_ARCHIVES, ROOT, TEMPLATES, VALID_BOX

# The lines each rendered file must hold: 0002-the-box design D14.
NEEDLES = {
    "nftables.conf.j2": ["policy drop", 'iifname "tailscale0" accept', "udp dport 41641 accept"],
    "cron.j2": ["0 4 * * * root /usr/local/bin/box-backup example"],
    "auto-upgrades.j2": ['APT::Periodic::Unattended-Upgrade "1";'],
    "box.container.j2": [
        "ContainerName=example",
        "Image=docker.io/nousresearch/hermes-agent:v2026.9.24",
        "EnvironmentFile=/home/box/.config/agent-iac/example.env",
        "Exec=gateway run",
        "AutoUpdate=none",
        "Restart=always",
        "StopTimeout=75",
        "TimeoutStopSec=100",
        'Environment="HERMES_DASHBOARD=1"',
        'Environment="GIT_HOOK_ROOTS=/opt/data/kb"',
        'Environment="S6_SERVICES_GRACETIME=60000"',
        'Environment="HERMES_RESTART_DRAIN_TIMEOUT=30"',
        "PublishPort=100.64.0.1:9119:9119",
    ],
    "rclone.env.j2": [
        "RCLONE_CONFIG_R2_TYPE=s3",
        "RCLONE_CONFIG_R2_PROVIDER=Cloudflare",
        "RCLONE_CONFIG_R2_ACCESS_KEY_ID=example-r2-access-key-id",
        "RCLONE_CONFIG_R2_SECRET_ACCESS_KEY=example-r2-secret-access-key",
        "RCLONE_CONFIG_R2_ENDPOINT=https://0123456789abcdef0123456789abcdef.r2.cloudflarestorage.com",
        "RCLONE_CONFIG_R2_NO_CHECK_BUCKET=true",
        "RCLONE_CONFIG_R2_NO_HEAD=true",
    ],
    "box-blueprint-sync.sh.j2": [
        "rsync -a --omit-dir-times --checksum --itemize-changes",
        "chown -R 10000:10000",
        ".config.yaml.blueprint",
    ],
    "box-backup.sh.j2": [
        "set -euo pipefail",
        "podman exec --user 10000 example hermes backup -o /opt/data/backups/agent-iac.zip",
        "age -R /home/box/.config/agent-iac/example.recipients",
        "rclone copyto",
    ],
}


def missing(text, needles):
    """Return the needles absent from text, e.g. ("a b", ["a", "c"]) → ["c"]."""
    return [n for n in needles if n not in text]


@pytest.mark.parametrize("name", sorted(p.name for p in TEMPLATES.iterdir()))
def test_every_template_renders(render, name):
    render(name)


@pytest.mark.parametrize("name", sorted(NEEDLES))
def test_needles(render, name):
    assert missing(render(name), NEEDLES[name]) == []


def test_needle_check_catches_a_dropped_line(render):
    text = render("nftables.conf.j2").replace('iifname "tailscale0" accept', "")
    assert missing(text, NEEDLES["nftables.conf.j2"]) == ['iifname "tailscale0" accept']


# cron ignores a last line with no newline.
def test_cron_line_ends_with_a_newline(render):
    assert render("cron.j2").endswith("\n")


def test_env_file_holds_the_manifest_env_and_nothing_else(render, sample_vars):
    secrets = sample_vars["box_secrets"]
    expected = "".join(f"{n}={secrets[n]}\n" for n in sample_vars["manifest"]["env"])
    assert render("env.j2") == expected
    more = {**secrets, "VOICE_TOOLS_OPENAI_KEY": "example-voice-key", "EXAMPLE_UNLISTED_KEY": "example-unlisted"}
    assert render("env.j2", box_secrets=more) == expected + "VOICE_TOOLS_OPENAI_KEY=example-voice-key\n"


def test_rclone_env_quotes_a_secret_for_the_shell(render, sample_vars):
    secrets = {**sample_vars["box_secrets"], "R2_SECRET_ACCESS_KEY": "a b'c"}
    assert "R2_SECRET_ACCESS_KEY='a b'\"'\"'c'" in render("rclone.env.j2", box_secrets=secrets)


def test_a_jurisdiction_names_its_own_endpoint(render, sample_vars):
    account = "0123456789abcdef0123456789abcdef"
    box = {**sample_vars["box"], "backup": f"r2:{account}.eu/example-backups"}
    endpoint = f"RCLONE_CONFIG_R2_ENDPOINT=https://{account}.eu.r2.cloudflarestorage.com"
    assert endpoint in render("rclone.env.j2", box=box).splitlines()
    assert "r2:example-backups" in render("box-backup.sh.j2", box=box)


def off_tailnet_ports(text, ip):
    """Return the PublishPort= lines not bound to ip, e.g. "PublishPort=9119:9119" → that line."""
    lines = [line for line in text.splitlines() if line.startswith("PublishPort=")]
    return [line for line in lines if not line.startswith(f"PublishPort={ip}:")]


def test_quadlet_publishes_only_on_the_tailnet_address(render, sample_vars):
    text = render("box.container.j2")
    assert "PublishPort=" in text
    assert off_tailnet_ports(text, sample_vars["box_tailnet_ip"]) == []


def test_tailnet_check_catches_a_port_on_every_address(render, sample_vars):
    text = render("box.container.j2") + "PublishPort=9119:9119\n"
    assert off_tailnet_ports(text, sample_vars["box_tailnet_ip"]) == ["PublishPort=9119:9119"]


KB = "git@github.com:example/example-kb.git"
KB_LINES = [
    "Secret=example-kb-deploy-key,type=mount,target=/run/secrets/kb_deploy_key,uid=10000,gid=10000,mode=0400",
    "StrictHostKeyChecking=yes",
    "UserKnownHostsFile=/opt/data/.ssh/kb_known_hosts",
    'Environment="GIT_AUTHOR_EMAIL=example@box.invalid"',
    'Environment="GIT_COMMITTER_EMAIL=example@box.invalid"',
]


def test_quadlet_with_kb_mounts_the_key_and_names_the_box(render, sample_vars):
    text = render("box.container.j2", box={**sample_vars["box"], "kb": KB})
    assert missing(text, KB_LINES) == []
    assert "KB_DEPLOY_KEY" not in text


def test_quadlet_without_kb_has_no_kb_line(render):
    text = render("box.container.j2")
    assert missing(text, KB_LINES) == KB_LINES
    assert "GIT_SSH_COMMAND" not in text


STOP_GAP = 10
DRAIN_GAP = 30


def stop_gaps(text):
    """Return the stop-time pairs too close, e.g. StopTimeout 100 over TimeoutStopSec 75 → ["StopTimeout, TimeoutStopSec"]."""
    drain = int(re.search(r'"HERMES_RESTART_DRAIN_TIMEOUT=(\d+)"', text).group(1))
    grace = int(re.search(r'"S6_SERVICES_GRACETIME=(\d+)"', text).group(1)) / 1000
    stop = int(re.search(r"^StopTimeout=(\d+)$", text, re.M).group(1))
    kill = int(re.search(r"^TimeoutStopSec=(\d+)$", text, re.M).group(1))
    pairs = [
        ("HERMES_RESTART_DRAIN_TIMEOUT", drain, "S6_SERVICES_GRACETIME", grace, DRAIN_GAP),
        ("S6_SERVICES_GRACETIME", grace, "StopTimeout", stop, STOP_GAP),
        ("StopTimeout", stop, "TimeoutStopSec", kill, STOP_GAP),
    ]
    return [f"{low}, {high}" for low, a, high, b, gap in pairs if b - a < gap]


def test_the_stop_times_are_in_order_and_ten_seconds_apart(render):
    assert stop_gaps(render("box.container.j2")) == []


def test_stop_gap_check_names_the_pair_swapped_out_of_order(render):
    text = render("box.container.j2").replace("StopTimeout=75", "StopTimeout=100").replace("TimeoutStopSec=100", "TimeoutStopSec=75")
    assert stop_gaps(text) == ["StopTimeout, TimeoutStopSec"]


def test_stop_gap_check_names_a_drain_too_close_to_the_grace(render):
    text = render("box.container.j2").replace("HERMES_RESTART_DRAIN_TIMEOUT=30", "HERMES_RESTART_DRAIN_TIMEOUT=31")
    assert stop_gaps(text) == ["HERMES_RESTART_DRAIN_TIMEOUT, S6_SERVICES_GRACETIME"]


def github_ssh_options(text):
    """Return the options under `Host github.com`, names lowercased, e.g. "IdentitiesOnly yes" → {"identitiesonly": "yes"}."""
    options, host = {}, None
    for line in text.splitlines():
        words = line.split("#", 1)[0].replace("=", " ").split()
        if len(words) == 2 and words[0].lower() == "host":
            host = words[1]
        elif len(words) == 2 and host == "github.com":
            options[words[0].lower()] = words[1]
    return options


# git-hook runs ssh with its own GIT_SSH_COMMAND, so the key and the pin sit where every ssh of the agent's user
# reads them: the agent's ~/.ssh/config, its home being the blueprint mount. Why: 0003-the-knowledge-base design D5.
def test_the_agents_ssh_config_pins_github_to_the_quadlets_key(render, sample_vars):
    mount = sample_vars["manifest"]["blueprint_mount"]
    quadlet = render("box.container.j2", box={**sample_vars["box"], "kb": KB})
    key = re.search(r"^Secret=[^,]+,type=mount,target=([^,]+),", quadlet, re.M)[1]
    known_hosts = re.search(r"UserKnownHostsFile=(\S+)\"$", quadlet, re.M)[1]
    ssh = ROOT / "blueprints" / "base" / ".ssh"
    assert github_ssh_options((ssh / "config").read_text()) == {
        "identityfile": key,
        "identitiesonly": "yes",
        "stricthostkeychecking": "yes",
        "userknownhostsfile": known_hosts,
        "globalknownhostsfile": "/dev/null",
    }
    assert known_hosts == f"{mount}/.ssh/kb_known_hosts" and (ssh / "kb_known_hosts").is_file()


def test_ssh_options_read_only_the_github_host():
    text = "Host example\n  IdentityFile /a\nHost github.com\n  # a note\n  StrictHostKeyChecking=yes\n"
    assert github_ssh_options(text) == {"stricthostkeychecking": "yes"}


# A source ending in "/" carries its own mode and time onto the volume root, which the agent writes into.
def test_blueprint_sync_names_the_entries_not_the_staging_root(render):
    line = next(line for line in render("box-blueprint-sync.sh.j2").splitlines() if "rsync " in line)
    words = shlex.split(line[line.index("rsync ") : line.rindex(")")])
    sources = [w for w in words[1:] if not w.startswith("-")][:-1]
    assert sources and not [s for s in sources if s.endswith("/")]


def stub(bin_dir, name, body=""):
    """Write an executable shell stub, e.g. stub(d, "su") → a `su` that does nothing and exits 0."""
    path = bin_dir / name
    path.write_text(f"#!/bin/sh\n{body}\nexit 0\n")
    path.chmod(0o755)


# The stubs log each call to $LOG; the container's /opt/data is $DATA.
BACKUP_STUBS = {
    "su": 'while [ "$1" != -c ]; do shift; done; exec /bin/bash -c "$2"',
    # FLOCK_RC 1: another run holds the lock. Any other call than the non-blocking one on fd 9 is refused.
    "flock": '[ "$*" = "-n 9" ] || exit 2; exit "$FLOCK_RC"',
    "podman": """echo "podman $*" >> "$LOG"
case "$1" in
  volume) echo "$DATA";;
  unshare) shift; exec "$@";;
  exec) case "$*" in
    *" sh -c "*) exec sh -c "$(printf '%s' "$7" | sed "s#/opt/data#$DATA#g")";;
    *" rm -f "*) shift 6; for f; do rm -f "$DATA${f#/opt/data}"; done;;
    *) mkdir -p "$DATA/backups"; echo zip > "$DATA/backups/agent-iac.zip"
      [ ! -f "$DATA/kb.bundle" ] || cp "$DATA/kb.bundle" "$BUNDLE_COPY"
      [ ! -f "$DATA/kb.bundle.branch" ] || cp "$DATA/kb.bundle.branch" "$BUNDLE_COPY.branch";;
  esac;;
esac""",
    "age": 'cat; exit "$AGE_RC"',
    # As rclone 1.60.1 on R2: 0006-backup-on-r2 design D4.
    "rclone": """echo "rclone $*" >> "$LOG"
case "$1" in
  rcat) exit 1;;
  copyto) [ "$RCLONE_CONFIG_R2_NO_HEAD" = true ] && [ -f "$2" ] || exit 1
    cp "$2" "$UPLOAD"; exit "$COPYTO_RC";;
  lsf) while [ "$1" != --include ]; do shift; done
    for f in $LISTING; do case $f in $2) echo "$f";; esac; done;;
  deletefile) exit "$DELETE_RC";;
esac""",
    "logger": 'echo "logger $*" >> "$LOG"',
}


def sealed_path(tmp_path):
    """Return where a run_backup script writes the encrypted archive."""
    return tmp_path / "config" / "example" / "backup.zip.age"


def run_backup(
    render,
    tmp_path,
    upload_rc=0,
    delete_rc=0,
    age_rc=0,
    flock_rc=0,
    edit=lambda text: text,
    env_edit=lambda text: text,
    listing=ARCHIVES,
    rclone_env=True,
    box=VALID_BOX,
):
    """Run box-backup against the stubs; return its exit code, the calls logged and the volume's zip path."""
    bin_dir, data = tmp_path / "bin", tmp_path / "data"
    bin_dir.mkdir()
    data.mkdir(exist_ok=True)
    sealed_path(tmp_path).parent.mkdir(parents=True)
    for name, body in BACKUP_STUBS.items():
        stub(bin_dir, name, body)
    env_file, log, upload = tmp_path / "example.rclone.env", tmp_path / "log", tmp_path / "upload"
    if rclone_env:
        env_file.write_text(env_edit(render("rclone.env.j2")))
    log.write_text("")
    script = tmp_path / "box-backup"
    text = render("box-backup.sh.j2", box=box, box_rclone_env=str(env_file), box_config=str(tmp_path / "config"))
    script.write_text(edit(text))
    env = {
        "PATH": f"{bin_dir}:/usr/bin:/bin",
        "LOG": str(log),
        "DATA": str(data),
        "UPLOAD": str(upload),
        "BUNDLE_COPY": str(tmp_path / "bundle.copy"),
        "LISTING": " ".join(listing),
        "COPYTO_RC": str(upload_rc),
        "AGE_RC": str(age_rc),
        "FLOCK_RC": str(flock_rc),
        "DELETE_RC": str(delete_rc),
    }
    code = subprocess.run(["bash", str(script), "example"], env=env, capture_output=True, check=False).returncode
    return code, log.read_text().splitlines(), data / "backups" / "agent-iac.zip"


def calls(log, prefix):
    """Return the logged calls starting with prefix, e.g. "rclone deletefile" → each delete's line."""
    return [line for line in log if line.startswith(prefix)]


def test_backup_uploads_the_encrypted_archive_and_keeps_five(render, tmp_path):
    code, log, zip_path = run_backup(render, tmp_path)
    assert code == 0
    assert (tmp_path / "upload").read_text() == "zip\n"
    [copy] = calls(log, "rclone copyto ")
    source = re.escape(str(sealed_path(tmp_path)))
    assert re.fullmatch(rf"rclone copyto {source} r2:example-backups/example-\d{{8}}T\d{{6}}Z\.zip\.age", copy)
    assert not sealed_path(tmp_path).exists()
    glob = "example-" + "[0-9]" * 8 + "T" + "[0-9]" * 6 + "Z.zip.age"
    assert calls(log, "rclone lsf ") == [f"rclone lsf --files-only --include {glob} r2:example-backups"]
    assert sorted(calls(log, "rclone deletefile ")) == [
        "rclone deletefile r2:example-backups/example-20261001T040000Z.zip.age",
        "rclone deletefile r2:example-backups/example-20261002T040000Z.zip.age",
    ]
    assert calls(log, "logger ") == []
    assert not zip_path.exists()


# The bucket may hold the archives of a box whose name starts with this one's: 0004-the-handover review R1.
def test_keep_five_leaves_another_boxs_archives(render, tmp_path):
    code, log, _ = run_backup(render, tmp_path, listing=OTHER_BOX_ARCHIVES + ARCHIVES)
    assert code == 0
    assert sorted(calls(log, "rclone deletefile ")) == [
        "rclone deletefile r2:example-backups/example-20261001T040000Z.zip.age",
        "rclone deletefile r2:example-backups/example-20261002T040000Z.zip.age",
    ]


# A locked archive is the lock working, not a failed backup.
def test_a_refused_delete_warns_and_exits_zero(render, tmp_path):
    code, log, _ = run_backup(render, tmp_path, delete_rc=1)
    assert code == 0
    assert len(calls(log, "logger -p user.warning ")) == 2
    assert calls(log, "logger -p user.err ") == []


def test_a_failed_upload_fails_logs_and_removes_the_zip(render, tmp_path):
    code, log, zip_path = run_backup(render, tmp_path, upload_rc=1)
    assert code != 0
    [err] = calls(log, "logger -p user.err ")
    assert "upload" in err
    assert calls(log, "rclone deletefile ") == []
    assert not zip_path.exists()
    assert not sealed_path(tmp_path).exists()


def test_a_failed_encryption_uploads_nothing_and_logs(render, tmp_path):
    code, log, zip_path = run_backup(render, tmp_path, age_rc=1)
    assert code != 0
    [err] = calls(log, "logger -p user.err ")
    assert "encryption" in err
    assert calls(log, "rclone ") == []
    assert not zip_path.exists()
    assert not sealed_path(tmp_path).exists()


# A second run would truncate or delete the first one's files: 0006-backup-on-r2 review S1.
def test_a_run_during_another_fails_and_leaves_its_files(render, tmp_path):
    def other_run_midway(text):
        zip_path, sealed = tmp_path / "data" / "backups" / "agent-iac.zip", sealed_path(tmp_path)
        zip_path.parent.mkdir()
        zip_path.write_text("theirs\n")
        sealed.write_text("theirs\n")
        return text

    code, log, zip_path = run_backup(render, tmp_path, flock_rc=1, edit=other_run_midway)
    assert code != 0
    [err] = calls(log, "logger -p user.err ")
    assert "another backup" in err
    assert calls(log, "podman ") == [] and calls(log, "rclone ") == []
    assert zip_path.read_text() == sealed_path(tmp_path).read_text() == "theirs\n"


# The twin of the stub's NO_HEAD condition: without the variable the upload is refused, as R2 refuses it.
def test_an_upload_without_no_head_fails(render, tmp_path):
    def drop_no_head(text):
        return "".join(line for line in text.splitlines(keepends=True) if "NO_HEAD" not in line)

    code, log, _ = run_backup(render, tmp_path, env_edit=drop_no_head)
    assert code != 0
    [err] = calls(log, "logger -p user.err ")
    assert "upload" in err


# An env file removed or no longer readable by hand still leaves its line in the log: 0004-the-handover review R9.
def test_a_missing_rclone_env_fails_and_logs(render, tmp_path):
    code, log, _ = run_backup(render, tmp_path, rclone_env=False)
    assert code != 0
    [err] = calls(log, "logger -p user.err ")
    assert "no rclone env" in err
    assert calls(log, "podman ") == [] and calls(log, "rclone ") == []


def test_zip_check_catches_a_dropped_trap(render, tmp_path):
    def drop_trap(text):
        return "\n".join(line for line in text.splitlines() if not line.startswith("trap "))

    _, _, zip_path = run_backup(render, tmp_path, upload_rc=1, edit=drop_trap)
    assert zip_path.exists()
    assert sealed_path(tmp_path).exists()


KB_BOX = {**VALID_BOX, "kb": KB}


def git(cwd, *args):
    """Return the stdout of a git command run in cwd, with no git config of this machine."""
    env = {"PATH": "/usr/bin:/bin", "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_SYSTEM": "/dev/null"}
    for role in ("AUTHOR", "COMMITTER"):
        env |= {f"GIT_{role}_NAME": "example", f"GIT_{role}_EMAIL": "example@example.invalid"}
    return subprocess.run(["git", *args], cwd=cwd, env=env, capture_output=True, text=True, check=True).stdout


def kb_clone(tmp_path, *subjects):
    """Make the KB clone in run_backup's volume, with an empty commit per subject, and return its path."""
    kb = tmp_path / "data" / "kb"
    kb.mkdir(parents=True)
    git(kb, "init", "-q", "-b", "main")
    for subject in subjects:
        git(kb, "commit", "-q", "--allow-empty", "-m", subject)
    return kb


def test_backup_puts_the_kb_bundle_in_the_archive_and_removes_it(render, tmp_path):
    kb = kb_clone(tmp_path, "pushed")
    git(tmp_path, "init", "-q", "--bare", "origin.git")
    git(kb, "remote", "add", "origin", str(tmp_path / "origin.git"))
    git(kb, "push", "-q", "origin", "main")
    git(kb, "checkout", "-q", "-b", "side")
    git(kb, "commit", "-q", "--allow-empty", "-m", "on a side branch")
    git(kb, "checkout", "-q", "main")
    git(kb, "commit", "-q", "--allow-empty", "-m", "never pushed")

    code, log, _ = run_backup(render, tmp_path, box=KB_BOX)

    assert code == 0
    assert len(calls(log, "podman exec --user 10000 example sh -c ")) == 1
    git(tmp_path, "clone", "-q", "--mirror", str(tmp_path / "bundle.copy"), "restored.git")
    subjects = git(tmp_path / "restored.git", "log", "--all", "--format=%s").splitlines()
    assert sorted(subjects) == ["never pushed", "on a side branch", "pushed"]
    assert not (tmp_path / "data" / "kb.bundle").exists()
    assert (tmp_path / "bundle.copy.branch").read_text() == "main\n"
    assert not (tmp_path / "data" / "kb.bundle.branch").exists()


# A file the agent puts at the bundle's name must not be archived as the KB: 0010-kb-history design D1.
@pytest.mark.parametrize("clone", [False, True], ids=["no clone", "no commit"])
def test_backup_without_a_kb_commit_makes_no_bundle(render, tmp_path, clone):
    (tmp_path / "data").mkdir()
    if clone:
        kb_clone(tmp_path)
    (tmp_path / "data" / "kb.bundle").write_text("planted\n")
    (tmp_path / "data" / "kb.bundle.branch").write_text("planted\n")

    code, log, _ = run_backup(render, tmp_path, box=KB_BOX)

    assert code == 0
    assert (tmp_path / "upload").exists()
    assert not (tmp_path / "bundle.copy").exists()
    assert not (tmp_path / "bundle.copy.branch").exists()
    assert calls(log, "logger ") == []


# An orphan branch has no commit, so the bundle has no such branch to clone: 0010-kb-history design D1.
def test_backup_names_no_branch_for_a_head_with_no_commit(render, tmp_path):
    kb = kb_clone(tmp_path, "noted")
    git(kb, "checkout", "-q", "--orphan", "fresh")

    code, _, _ = run_backup(render, tmp_path, box=KB_BOX)

    assert code == 0
    assert (tmp_path / "bundle.copy").exists()
    assert not (tmp_path / "bundle.copy.branch").exists()


def test_backup_removes_a_leftover_kb_bundle_lock(render, tmp_path):
    kb_clone(tmp_path, "noted")
    lock = tmp_path / "data" / "kb.bundle.lock"
    lock.write_text("")

    code, _, _ = run_backup(render, tmp_path, box=KB_BOX)

    assert code == 0
    assert (tmp_path / "bundle.copy").exists()
    assert (tmp_path / "upload").exists()
    assert not lock.exists()


def test_backup_with_a_failed_kb_bundle_uploads_nothing(render, tmp_path):
    kb = kb_clone(tmp_path)
    (kb / "note.md").write_text("noted\n")
    git(kb, "add", "note.md")
    git(kb, "commit", "-q", "-m", "noted")
    # A commit whose file is lost: git lists it, and cannot pack it.
    blob = git(kb, "rev-parse", "HEAD:note.md").strip()
    (kb / ".git" / "objects" / blob[:2] / blob[2:]).unlink()

    code, log, zip_path = run_backup(render, tmp_path, box=KB_BOX)

    assert code != 0
    [err] = calls(log, "logger -p user.err ")
    assert "the KB bundle failed" in err
    assert calls(log, "rclone ") == []
    assert not zip_path.exists()
    assert not (tmp_path / "data" / "kb.bundle").exists()


def test_backup_without_kb_has_no_bundle_step(render):
    assert "kb.bundle" not in render("box-backup.sh.j2")
    assert "kb.bundle" in render("box-backup.sh.j2", box=KB_BOX)


# hermes backup copies the database safely while the gateway runs: 0004-the-handover design D5.
def test_backup_never_stops_the_service(render):
    assert "systemctl" not in render("box-backup.sh.j2")


# Tailscale keeps its own chains in other tables; the ruleset replaces only the table it owns.
def test_ruleset_replaces_only_its_own_table(render):
    lines = [line.strip() for line in render("nftables.conf.j2").splitlines()]
    assert "flush ruleset" not in lines
    assert lines.index("table inet filter") < lines.index("delete table inet filter") < lines.index("table inet filter {")


# rsync reads a bare name with a colon in it as host:path; a name starting with "./" is always local.
def test_blueprint_sync_hands_rsync_local_names(render, tmp_path):
    bin_dir, data = tmp_path / "bin", tmp_path / "data"
    staging = tmp_path / "config" / "example" / "blueprint"
    for d in (bin_dir, data, staging):
        d.mkdir(parents=True)
    (staging / "notes:2026.md").write_text("x")
    stub(bin_dir, "podman", 'case "$1" in volume) echo "$DATA";; unshare) shift; exec "$@";; esac')
    stub(bin_dir, "rsync", 'printf "%s\\n" "$@" > "$ARGS"; echo ">f+++++++++ notes:2026.md"')
    stub(bin_dir, "chown")
    script = tmp_path / "box-blueprint-sync"
    script.write_text(render("box-blueprint-sync.sh.j2", box_config=str(tmp_path / "config")))
    args = tmp_path / "args"
    env = {"PATH": f"{bin_dir}:/usr/bin:/bin", "DATA": str(data), "ARGS": str(args)}
    subprocess.run(["sh", str(script)], env=env, check=True)
    assert "./notes:2026.md" in args.read_text().splitlines()


def run_sync(render, tmp_path, config="a: 1\n", rsync_out="", rsync_fails=False, rsync_does=":", live=None):
    """Run the rendered blueprint sync on tmp_path's volume, e.g. a first run → ("config.yaml\\n", []).

    `live` is staged beside the blueprint folder as live-config.yaml.
    """
    bin_dir, data = tmp_path / "bin", tmp_path / "data"
    staging = tmp_path / "config" / "example" / "blueprint"
    for d in (bin_dir, data, staging):
        d.mkdir(parents=True, exist_ok=True)
    if config is None:
        (staging / "config.yaml").unlink(missing_ok=True)
    else:
        (staging / "config.yaml").write_text(config)
    if live is not None:
        (staging.parent / "live-config.yaml").write_text(live)
    stub(bin_dir, "podman", 'case "$1" in volume) echo "$DATA";; unshare) shift; exec "$@";; esac')
    logs = 'printf "%s\\n" "$@" > "$ARGS"; [ -z "$RSYNC_OUT" ] || echo "$RSYNC_OUT"'
    stub(bin_dir, "rsync", "exit 23" if rsync_fails else f"{rsync_does}; {logs}")
    stub(bin_dir, "chown")
    script = tmp_path / "box-blueprint-sync"
    script.write_text(render("box-blueprint-sync.sh.j2", box_config=str(tmp_path / "config")))
    args = tmp_path / "args"
    args.unlink(missing_ok=True)
    env = {"PATH": f"{bin_dir}:/usr/bin:/bin", "DATA": str(data), "ARGS": str(args), "RSYNC_OUT": rsync_out}
    done = subprocess.run(["sh", str(script)], env=env, check=True, capture_output=True, text=True)
    return done.stdout, args.read_text().splitlines() if args.exists() else None


def test_blueprint_sync_writes_config_and_its_copy_once(render, tmp_path):
    assert run_sync(render, tmp_path)[0] == "config.yaml\n"
    assert (tmp_path / "data" / "config.yaml").read_text() == "a: 1\n"
    assert (tmp_path / "data" / ".config.yaml.blueprint").read_text() == "a: 1\n"
    assert run_sync(render, tmp_path)[0] == ""


def test_blueprint_sync_leaves_a_config_the_agent_rewrote(render, tmp_path):
    run_sync(render, tmp_path)
    live = tmp_path / "data" / "config.yaml"
    live.write_text("_config_version: 5\na: 1\nonboarding: done\n")
    assert run_sync(render, tmp_path)[0] == ""
    assert live.read_text() == "_config_version: 5\na: 1\nonboarding: done\n"


def test_blueprint_sync_replaces_the_config_whole_when_the_blueprint_changed(render, tmp_path):
    run_sync(render, tmp_path)
    (tmp_path / "data" / "config.yaml").write_text("a: 1\nonboarding: done\n")
    assert run_sync(render, tmp_path, config="a: 2\n")[0] == "config.yaml\n"
    assert (tmp_path / "data" / "config.yaml").read_text() == "a: 2\n"
    assert (tmp_path / "data" / ".config.yaml.blueprint").read_text() == "a: 2\n"


LIVE_CONFIG = "a: 2\nmodel:\n  provider: example-login\n"


# The play stages live-config.yaml where a saved model block is kept: 0011-model-and-client design D4.
def test_blueprint_sync_writes_the_staged_live_file_and_the_blueprints_copy(render, tmp_path):
    run_sync(render, tmp_path)
    data, staged_live = tmp_path / "data", tmp_path / "config" / "example" / "live-config.yaml"
    assert run_sync(render, tmp_path, config="a: 2\n", live=LIVE_CONFIG)[0] == "config.yaml\n"
    assert (data / "config.yaml").read_text() == LIVE_CONFIG
    assert (data / ".config.yaml.blueprint").read_text() == "a: 2\n"
    assert run_sync(render, tmp_path, config="a: 2\n")[0] == ""
    assert (data / "config.yaml").read_text() == LIVE_CONFIG
    # The sync that wrote it removed it, so a later one that no choice preceded writes no older model block.
    assert not staged_live.exists()
    # A folder at the staged live file's name is no file to write: the blueprint's is written.
    staged_live.mkdir()
    assert run_sync(render, tmp_path, config="a: 3\n")[0] == "config.yaml\n"
    assert (data / "config.yaml").read_text() == (data / ".config.yaml.blueprint").read_text() == "a: 3\n"


def test_blueprint_sync_leaves_an_unchanged_config_whatever_is_staged(render, tmp_path):
    run_sync(render, tmp_path)
    live = tmp_path / "data" / "config.yaml"
    live.write_text("a: 1\nonboarding: done\n")
    assert run_sync(render, tmp_path, live=LIVE_CONFIG)[0] == ""
    assert live.read_text() == "a: 1\nonboarding: done\n"
    assert (tmp_path / "data" / ".config.yaml.blueprint").read_text() == "a: 1\n"
    # The staged file does not wait for a changed blueprint: a later sync with no new choice writes the blueprint's.
    assert run_sync(render, tmp_path, config="a: 2\n")[0] == "config.yaml\n"
    assert live.read_text() == "a: 2\n"


@pytest.mark.parametrize("live", ["a: 1\n", "b: 2\n"], ids=["live equals staged", "live differs"])
def test_blueprint_sync_writes_both_files_when_the_copy_is_missing(render, tmp_path, live):
    (tmp_path / "data").mkdir()
    (tmp_path / "data" / "config.yaml").write_text(live)
    assert run_sync(render, tmp_path)[0] == "config.yaml\n"
    assert (tmp_path / "data" / "config.yaml").read_text() == "a: 1\n"
    assert (tmp_path / "data" / ".config.yaml.blueprint").read_text() == "a: 1\n"


def test_blueprint_sync_repeats_an_interrupted_sync(render, tmp_path):
    run_sync(render, tmp_path)
    (tmp_path / "data" / ".config.yaml.blueprint").unlink()
    (tmp_path / "data" / ".config.yaml.sync").write_text("half")
    assert run_sync(render, tmp_path)[0] == "config.yaml\n"
    assert (tmp_path / "data" / ".config.yaml.blueprint").read_text() == "a: 1\n"
    assert not (tmp_path / "data" / ".config.yaml.sync").exists()


SYNC_NAMES = ["config.yaml", ".config.yaml.blueprint", ".config.yaml.sync", ".config.yaml.blueprint.sync"]


@pytest.mark.parametrize("target", ["file", "folder"])
@pytest.mark.parametrize("name", SYNC_NAMES)
def test_blueprint_sync_replaces_a_link_and_never_follows_it(render, tmp_path, name, target):
    (tmp_path / "data").mkdir()
    outside = tmp_path / "outside"
    if target == "file":
        outside.write_text("keep")
    else:
        outside.mkdir()
    (tmp_path / "data" / name).symlink_to(outside)
    assert run_sync(render, tmp_path)[0] == "config.yaml\n"
    for written in ("config.yaml", ".config.yaml.blueprint"):
        path = tmp_path / "data" / written
        assert not path.is_symlink() and path.read_text() == "a: 1\n"
    assert outside.read_text() == "keep" if target == "file" else list(outside.iterdir()) == []


@pytest.mark.parametrize("name", SYNC_NAMES)
def test_blueprint_sync_replaces_a_folder_at_its_names(render, tmp_path, name):
    folder = tmp_path / "data" / name
    folder.mkdir(parents=True)
    (folder / "x").write_text("x")
    assert run_sync(render, tmp_path)[0] == "config.yaml\n"
    for written in ("config.yaml", ".config.yaml.blueprint"):
        assert (tmp_path / "data" / written).read_text() == "a: 1\n"


def plant_once(bin_dir, name, after, link, outside):
    """Stub `name` to act as itself, then plant `link` → `outside` the first time `after` is its last argument."""
    real = next(p for p in ("/bin", "/usr/bin") if (Path(p) / name).exists())
    stub(
        bin_dir,
        name,
        f'{real}/{name} "$@"; for last; do :; done\n'
        f'if [ "$last" = "{after}" ] && [ ! -e "{bin_dir}/planted" ]; then\n'
        f'  : > "{bin_dir}/planted"; ln -s "{outside}" "{link}"\nfi',
    )


# The agent owns the folder and may plant a link the moment a name is removed: adversarial S2.
@pytest.mark.parametrize("name", [".config.yaml.sync", ".config.yaml.blueprint.sync"])
def test_blueprint_sync_refuses_a_link_planted_after_the_removal(render, tmp_path, name):
    (tmp_path / "bin").mkdir()
    outside, temporary = tmp_path / "outside", tmp_path / "data" / name
    outside.write_text("keep")
    plant_once(tmp_path / "bin", "rm", temporary, temporary, outside)
    with pytest.raises(subprocess.CalledProcessError):
        run_sync(render, tmp_path)
    assert (tmp_path / "bin" / "planted").exists() and outside.read_text() == "keep"
    assert run_sync(render, tmp_path)[0] == "config.yaml\n"
    assert outside.read_text() == "keep"


# The same, with a link to a folder at the copy's name while rsync runs: adversarial S7.
def test_blueprint_sync_replaces_a_link_planted_while_rsync_runs(render, tmp_path):
    staging, outside = tmp_path / "config" / "example" / "blueprint", tmp_path / "outside"
    staging.mkdir(parents=True)
    outside.mkdir()
    (staging / "SOUL.md").write_text("soul")
    copy = tmp_path / "data" / ".config.yaml.blueprint"
    assert run_sync(render, tmp_path, rsync_does=f'ln -s "{outside}" "{copy}"')[0] == "config.yaml\n"
    assert list(outside.iterdir()) == []
    assert not copy.is_symlink() and copy.read_text() == "a: 1\n"


def test_blueprint_sync_leaves_no_copy_when_rsync_fails_so_the_retry_prints_again(render, tmp_path):
    staging = tmp_path / "config" / "example" / "blueprint"
    staging.mkdir(parents=True)
    (staging / "SOUL.md").write_text("soul")
    with pytest.raises(subprocess.CalledProcessError):
        run_sync(render, tmp_path, rsync_fails=True)
    assert (tmp_path / "data" / "config.yaml").read_text() == "a: 1\n"
    assert not (tmp_path / "data" / ".config.yaml.blueprint").exists()
    assert run_sync(render, tmp_path)[0] == "config.yaml\n"
    assert (tmp_path / "data" / ".config.yaml.blueprint").read_text() == "a: 1\n"


def test_blueprint_sync_without_a_staged_config_writes_neither_file(render, tmp_path):
    staging = tmp_path / "config" / "example" / "blueprint"
    staging.mkdir(parents=True)
    (staging / "SOUL.md").write_text("soul")
    out, args = run_sync(render, tmp_path, config=None)
    assert out == "" and "./SOUL.md" in args
    assert not (tmp_path / "data" / "config.yaml").exists()
    assert not (tmp_path / "data" / ".config.yaml.blueprint").exists()


def test_blueprint_sync_hands_rsync_the_other_entries_and_never_the_config(render, tmp_path):
    staging = tmp_path / "config" / "example" / "blueprint"
    staging.mkdir(parents=True)
    (staging / "SOUL.md").write_text("soul")
    out, args = run_sync(render, tmp_path, rsync_out=">f+++++++++ SOUL.md")
    assert "./SOUL.md" in args and "./config.yaml" not in args
    assert out == "config.yaml\n>f+++++++++ SOUL.md\n"
