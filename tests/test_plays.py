"""The playbooks and the role's tasks, read as YAML: the commands that can lose state or wedge an apply."""

import base64
import fnmatch
import json
import os
import shlex
import shutil
import socket
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

import jinja2
import pytest
import yaml

from box_config import kept_config, merged_config
from conftest import ARCHIVES, OTHER_BOX_ARCHIVES, ROOT, jinja_env


def plays(path):
    return yaml.safe_load((ROOT / path).read_text())


def walk(items):
    """Yield every item and the tasks under it, blocks flattened, e.g. a block's `always` tasks too."""
    for item in items or []:
        yield item
        for key in ("tasks", "block", "rescue", "always"):
            yield from walk(item.get(key))


def tasks(path):
    """Yield every task in a playbook or a task file."""
    yield from walk(plays(path))


def task(path, name):
    return next(t for t in tasks(path) if t.get("name") == name)


def argv(t):
    return t["ansible.builtin.command"]["argv"]


def names(items):
    return [t.get("name") for t in items]


RESTORE_BLOCK = "Restore with the service stopped"


# A stopped service holds no database, and a failed import still leaves the agent up: 0004-the-handover design D8.
def test_restore_stops_before_the_import_and_starts_in_always():
    block = task("playbooks/restore.yml", RESTORE_BLOCK)
    steps = names(block["block"])
    assert steps.index("Hand the zip to the box") < steps.index("Stop the box") < steps.index("Import the archive")
    assert {"Start the box", "Remove the zip from the box"} <= set(names(block["always"]))


def import_words(path, sample_vars):
    """Return the import command of a playbook, rendered with the sample vars and split as `command` splits it."""
    env = jinja_env()
    play_vars = plays(path)[-1]["vars"]
    values = {**sample_vars, "box_zip": "/z/restore.zip", "box_in_container": play_vars["box_in_container"]}
    return shlex.split(env.from_string(task(path, "Import the archive")["ansible.builtin.command"]["cmd"]).render(values))


def expected_import(volume):
    return [
        *("podman", "run", "--rm", "--user", "10000", "--entrypoint", "hermes"),
        *("-v", f"{volume}:/opt/data", "-v", "/z/restore.zip:/tmp/agent-iac-restore.zip:ro"),
        *("docker.io/nousresearch/hermes-agent:v2026.9.24", "import", "--force", "/tmp/agent-iac-restore.zip"),
    ]


def test_restore_imports_in_a_one_off_container_as_the_agent(sample_vars):
    assert import_words("playbooks/restore.yml", sample_vars) == expected_import("example-data")


def test_the_drill_imports_into_its_scratch_volume_only(sample_vars):
    assert import_words("playbooks/restore_drill.yml", sample_vars) == expected_import("example-drill")


# The archive's kb/ has no .git; the clone after it brings the KB back with its history.
def test_restore_replaces_the_kb_only_with_kb():
    rm = task("playbooks/restore.yml", "Remove the archive's KB")
    assert rm["when"] == "box.kb is defined"
    assert argv(rm)[:4] == ["podman", "unshare", "rm", "-rf"] and argv(rm)[4].endswith("/kb")
    steps = plays("playbooks/restore.yml")[-1]["tasks"]
    clone = next(t for t in steps if t.get("ansible.builtin.include_role", {}).get("tasks_from") == "kb.yml")
    assert names(steps).index(RESTORE_BLOCK) < steps.index(clone)


def restore_when(name, values):
    """Evaluate a restore task's `when` over values and the play's box_migrates, as Ansible would; unset names chain."""
    env = jinja2.Environment(undefined=jinja2.ChainableUndefined)
    migrates = plays("playbooks/restore.yml")[-1]["vars"].get("box_migrates", "")
    scope = {**values, "box_migrates": env.from_string(migrates).render(values) == "True"}
    return bool(env.compile_expression(task("playbooks/restore.yml", name)["when"])(**scope))


MIGRATE_ZIP = {"box": {"name": "example"}, "box_archive_file": "/x/migrate.zip", "box_volume": {"stdout": "/v"}}
OWN_ARCHIVE = {**MIGRATE_ZIP, "box_archive_file": "/x/example-20261001T040000Z.zip.age"}


# An imported .env would shadow the sops secrets; a box's own .env holds keys `hermes auth add` wrote, and a box's own
# archive is a .zip.age, so only a plain .zip drops it. Why: 0005-the-migration design D2; security S1.
def test_restore_drops_the_env_of_a_plain_local_zip_only():
    rm = task("playbooks/restore.yml", "Remove the old install's env")
    assert argv(rm) == ["podman", "unshare", "rm", "-f", "{{ box_volume.stdout }}/.env"]
    assert restore_when(rm["name"], MIGRATE_ZIP)
    assert not restore_when(rm["name"], OWN_ARCHIVE)
    from_the_bucket = {k: v for k, v in MIGRATE_ZIP.items() if k != "box_archive_file"}
    assert not restore_when(rm["name"], from_the_bucket)
    assert "when" not in task("playbooks/restore.yml", "Read the volume's path")


# An import that writes .env and then fails must not start the agent on it; a run that stops before the service does
# leaves the volume alone. Why: 0005-the-migration design D2; review R2, security S2.
def test_a_failed_local_import_still_drops_the_env_before_the_start():
    block = task("playbooks/restore.yml", RESTORE_BLOCK)
    steps, after = names(block["block"]), names(block["always"])
    assert steps.index("Stop the box") < steps.index("Read the volume's path") < steps.index("Import the archive")
    assert after.index("Remove the zip from the box") < after.index("Remove the old install's env")
    assert after.index("Remove the old install's env") < after.index("Start the box")
    failed_import = {**MIGRATE_ZIP, "box_import": {"failed": True}}
    assert restore_when("Remove the old install's env", failed_import)
    before_the_stop = {k: v for k, v in MIGRATE_ZIP.items() if k != "box_volume"}
    assert not restore_when("Remove the old install's env", before_the_stop)
    # A failed read leaves no path, and `rm -f /.env` would fail the always and skip the start.
    assert not restore_when("Remove the old install's env", {**MIGRATE_ZIP, "box_volume": {"stdout": "", "rc": 125}})


# An archive taken before the copy existed holds none, so the box's old copy goes before the import and the sync after
# it writes the blueprint's config.yaml. Why: 0007-config-and-restarts design D7.
def test_restore_syncs_the_blueprint_after_the_import():
    block = task("playbooks/restore.yml", RESTORE_BLOCK)
    steps = names(block["block"])
    drop, imported = "Remove the blueprint's last-synced copy", "Import the archive"
    sync, kb = "Copy the blueprint into the volume", "Remove the archive's KB"
    assert steps.index("Read the volume's path") < steps.index(drop) < steps.index(imported)
    assert steps.index(imported) < steps.index(kb) < steps.index(sync)
    assert argv(task("playbooks/restore.yml", drop)) == [
        *("podman", "unshare", "rm", "-rf"),
        "{{ box_volume.stdout }}/.config.yaml.blueprint",
    ]
    assert task("playbooks/restore.yml", sync)["ansible.builtin.command"] == "/usr/local/bin/box-blueprint-sync"
    assert sync not in names(block["always"])


# A copy put back after a failed import could vouch for a config.yaml the import half wrote, and no apply would repair
# it; with no copy, the next apply writes the blueprint's. Why: 0007-config-and-restarts design D12.
def test_restore_never_writes_the_last_synced_copy_back():
    block = task("playbooks/restore.yml", RESTORE_BLOCK)
    touching = [t["name"] for t in walk([block]) if ".config.yaml.blueprint" in str({**t, "block": 0, "always": 0, "rescue": 0})]
    assert touching == ["Remove the blueprint's last-synced copy", "Remove the copy a failed import left"]


# The import may write the archive's own copy before it fails; the rescue removes it again before the box starts.
# Why: 0007-config-and-restarts design D12.
def test_a_failed_restore_removes_the_copy_again_and_still_fails():
    block = task("playbooks/restore.yml", RESTORE_BLOCK)
    assert names(block["rescue"]) == ["Remove the copy a failed import left", "Fail the restore"]
    assert argv(task("playbooks/restore.yml", "Remove the copy a failed import left")) == [
        *("podman", "unshare", "rm", "-rf"),
        "{{ box_volume.stdout }}/.config.yaml.blueprint",
    ]
    assert "ansible.builtin.fail" in block["rescue"][-1]


EXAMPLE = ROOT / "examples" / "box"


# `make restore -e …` hands -e to make, not Ansible; abspath makes a relative ZIP safe: 0005-the-migration design D3.
def test_make_migrate_restores_the_zip_by_its_absolute_path():
    done = subprocess.run(["make", "-n", "-C", EXAMPLE, "migrate", "ZIP=migrate.zip"], capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    assert f"-e box_archive_file={EXAMPLE / 'migrate.zip'}" in done.stdout
    assert "alxb1t.agent_iac.restore" in done.stdout


# make splits a path on its spaces, so `my migrate.zip` would reach the fetch as `<dir>/my`: review R4.
def test_make_migrate_refuses_a_zip_path_with_a_space():
    done = subprocess.run(["make", "-n", "-C", EXAMPLE, "migrate", "ZIP=my migrate.zip"], capture_output=True, text=True)
    assert done.returncode != 0
    assert "ZIP=my migrate.zip has a space; rename the file or its folder" in done.stderr
    assert "ansible-playbook" not in done.stdout


def test_make_migrate_without_a_zip_says_how():
    done = subprocess.run(["make", "-n", "-C", EXAMPLE, "migrate"], capture_output=True, text=True)
    assert done.returncode != 0
    assert "usage: make migrate ZIP=<path to the zip>" in done.stderr


FETCH = "roles/box/tasks/fetch.yml"


def runs_age_decrypt(t):
    return "'age', '-d'" in str(t.get("ansible.builtin.command", ""))


def decrypting_hosts(play_list):
    """Return the hosts of the plays that run `age -d` or include fetch.yml, e.g. a box play decrypting → {"box"}."""
    def decrypts(t):
        return runs_age_decrypt(t) or t.get("ansible.builtin.include_role", {}).get("tasks_from") == "fetch.yml"

    return {p["hosts"] for p in play_list if any(decrypts(t) for t in walk(p.get("tasks")))}


# The box holds public keys only, so the private key never leaves the machine running make: design D7.
def test_archives_are_decrypted_only_on_the_operators_machine():
    assert any(runs_age_decrypt(t) for t in tasks(FETCH))
    for path in ("playbooks/restore.yml", "playbooks/restore_drill.yml"):
        assert decrypting_hosts(plays(path)) == {"localhost"}


def test_decrypt_check_catches_a_decrypt_on_the_box():
    play = {"hosts": "box", "tasks": [{"ansible.builtin.command": {"argv": ["age", "-d", "x"]}}]}
    assert decrypting_hosts([play]) == {"box"}
    play = {"hosts": "box", "tasks": [{"ansible.builtin.include_role": {"tasks_from": "fetch.yml"}}]}
    assert decrypting_hosts([play]) == {"box"}


# Restore, the drill and status take the newest name rclone lists: never another box's: 0004-the-handover review R1.
def test_restore_drill_and_status_list_only_this_boxs_archives(sample_vars):
    listing = OTHER_BOX_ARCHIVES + ARCHIVES
    listed = [name for name in listing if fnmatch.fnmatchcase(name, sample_vars["box_archives_glob"])]
    assert sorted(listed) == sorted(ARCHIVES)
    assert sorted(listed)[-1] == "example-20261007T040000Z.zip.age"
    assert "{{ box_archives_glob }}" in argv(task(FETCH, "List the archives"))
    assert "--include '{{ box_archives_glob }}'" in argv(task("playbooks/status.yml", "List the archives"))[-1]


# rclone lists $LISTING and downloads a stand-in; age, like age, needs its identity file. Each logs to $LOG.
FETCH_STUBS = {
    "rclone": """echo "rclone $*" >> "$LOG"
case "$1" in
  lsf) for f in $LISTING; do echo "$f"; done;;
  copyto) echo archive > "$3";;
esac""",
    # age -d -i <identity> -o <out> <in>
    "age": """echo "age $*" >> "$LOG"
[ -f "$3" ] || { echo "age: no identity file $3" >&2; exit 1; }
cp "$6" "$5"
""",
}


def socket_refused():
    """Return whether the system forbids this process a local socket, as a sandbox with no network does."""
    with tempfile.TemporaryDirectory() as folder, socket.socket(socket.AF_UNIX) as probe:
        try:
            probe.bind(f"{folder}/s")
        except PermissionError:
            return True
    return False


@pytest.fixture
def short_tmp():
    """A temp folder with a short path: ansible-playbook's RPC socket lives in TMPDIR, and a socket path is short."""
    if socket_refused():
        pytest.skip("ansible-playbook opens a local socket, and this sandbox refuses one")
    path = Path(tempfile.mkdtemp(prefix="aiac-", dir="/tmp"))
    yield path
    shutil.rmtree(path)


def run_playbook(playbook, env, *extra):
    """Run a playbook file on this machine under env; return ansible-playbook's exit code and its output."""
    argv = [Path(sys.executable).parent / "ansible-playbook", "-i", "localhost,", "-c", "local"]
    argv += ["-e", f"ansible_python_interpreter={sys.executable}", *extra, playbook]
    done = subprocess.run(argv, env=env, capture_output=True, text=True, check=False)
    return done.returncode, done.stdout + done.stderr


def run_fetch(sample_vars, tmp_path, short_tmp, listing=ARCHIVES, identity=True, extra_vars=None):
    """Run fetch.yml on this machine against the stubs; return ansible-playbook's exit code, its output, the calls."""
    bin_dir, home, log = tmp_path / "bin", tmp_path / "home", tmp_path / "log"
    for d in (bin_dir, home):
        d.mkdir()
    for name, body in FETCH_STUBS.items():
        (bin_dir / name).write_text(f"#!/bin/sh\n{body}\n")
        (bin_dir / name).chmod(0o755)
    log.write_text("")
    (tmp_path / "vars.json").write_text(json.dumps({**sample_vars, **(extra_vars or {})}))
    play = [{"hosts": "localhost", "gather_facts": False, "tasks": [{"ansible.builtin.import_tasks": str(ROOT / FETCH)}]}]
    (tmp_path / "fetch.yml").write_text(yaml.safe_dump(play))
    env = {k: v for k, v in os.environ.items() if k != "SOPS_AGE_KEY_FILE"}
    env.update(PATH=f"{bin_dir}:{env['PATH']}", HOME=str(home), TMPDIR=str(short_tmp), LOG=str(log))
    env.update(LISTING=" ".join(listing), ANSIBLE_NOCOLOR="1", ANSIBLE_NOCOWS="1")
    if identity:
        (tmp_path / "key.txt").write_text("AGE-SECRET-KEY-EXAMPLE\n")
        env["SOPS_AGE_KEY_FILE"] = str(tmp_path / "key.txt")
    code, out = run_playbook(tmp_path / "fetch.yml", env, "-e", f"@{tmp_path / 'vars.json'}")
    return code, out, log.read_text().splitlines()


def test_fetch_names_and_decrypts_the_newest_archive(sample_vars, tmp_path, short_tmp):
    code, out, log = run_fetch(sample_vars, tmp_path, short_tmp)
    assert code == 0, out
    assert "archive: example-20261007T040000Z.zip.age" in out
    [age] = [line for line in log if line.startswith("age ")]
    assert age.endswith("/example-20261007T040000Z.zip.age")


# No SOPS_AGE_KEY_FILE and no key where sops looks: the run says so, not "decrypt failed": 0004-the-handover review R3.
def test_fetch_without_an_age_identity_stops_before_the_download(sample_vars, tmp_path, short_tmp):
    code, out, log = run_fetch(sample_vars, tmp_path, short_tmp, identity=False)
    assert code != 0
    assert "Stop without an age identity failed; the box was not touched" in out
    assert log == []


# A compromised box can upload a name that sorts after every nightly one: 0004-the-handover security S3.
def test_fetch_refuses_an_archive_dated_in_the_future(sample_vars, tmp_path, short_tmp):
    code, out, log = run_fetch(sample_vars, tmp_path, short_tmp, listing=[*ARCHIVES, "example-99991231T000000Z.zip.age"])
    assert code != 0
    assert "example-99991231T000000Z.zip.age is dated in the future" in out
    assert [line for line in log if not line.startswith("rclone lsf ")] == []


# A hand-installed Hermes's zip is copied as is: no bucket, no identity, and the file stays where it was.
def test_fetch_copies_a_local_zip_and_leaves_it(sample_vars, tmp_path, short_tmp):
    zip_file = tmp_path / "migrate.zip"
    zip_file.write_bytes(b"example zip")
    extra = {"box_archive_file": str(zip_file)}
    code, out, log = run_fetch(sample_vars, tmp_path, short_tmp, identity=False, extra_vars=extra)
    assert code == 0, out
    assert "archive: migrate.zip" in out
    assert log == []
    assert zip_file.read_bytes() == b"example zip"
    [folder] = short_tmp.glob("agent-iac-restore-*")
    assert (folder / "restore.zip").read_bytes() == b"example zip"


def test_fetch_decrypts_a_local_age_archive_without_the_bucket(sample_vars, tmp_path, short_tmp):
    archive = tmp_path / "migrate.zip.age"
    archive.write_bytes(b"example archive")
    code, out, log = run_fetch(sample_vars, tmp_path, short_tmp, extra_vars={"box_archive_file": str(archive)})
    assert code == 0, out
    [age] = log
    assert age.startswith("age -d ") and age.endswith(f" {archive}")
    assert archive.exists()


# Each refusal names its problem and stops before the private folder is made.
@pytest.mark.parametrize(
    ("extra", "problem"),
    [
        ({"box_archive_file": "{tmp}/migrate.tar"}, "is not a .zip or a .zip.age"),
        ({"box_archive_file": "migrate.zip"}, "is not an absolute path"),
        ({"box_archive_file": "{tmp}/missing.zip"}, "is not a file"),
        ({"box_archive_file": "{tmp}/migrate.zip", "box_archive": ARCHIVES[0]}, "not both"),
    ],
)
def test_fetch_refuses_a_bad_local_archive(sample_vars, tmp_path, short_tmp, extra, problem):
    for name in ("migrate.tar", "migrate.zip"):
        (tmp_path / name).write_bytes(b"example")
    extra = {k: v.format(tmp=tmp_path) for k, v in extra.items()}
    code, out, log = run_fetch(sample_vars, tmp_path, short_tmp, extra_vars=extra)
    assert code != 0
    assert problem in out
    assert "TASK [Make the private folder]" not in out
    assert log == []


# The files the v0.3 backup wrote for its SFTP host: 0002-the-box design D11 and D12; 0004-the-handover review R10.
V03_BACKUP_FILES = {
    "/home/box/.config/agent-iac/example.restic.env",
    "/home/box/.ssh/id_ed25519",
    "/home/box/.ssh/id_ed25519.pub",
    "/home/box/.ssh/config",
    "/home/box/.ssh/known_hosts",
}


def removed_paths(path, sample_vars):
    """Return the paths a task file sets absent, each loop item rendered, e.g. a loop over [a, b] → {.../a, .../b}."""
    env, paths = jinja_env(), set()
    for t in tasks(path):
        f = t.get("ansible.builtin.file", {})
        if f.get("state") == "absent":
            for item in t.get("loop", [None]):
                paths.add(env.from_string(f["path"]).render({**sample_vars, "item": item}))
    return paths


# An upgraded v0.3 box keeps no key its old backup host still accepts.
def test_apply_removes_what_the_v03_backup_left(sample_vars):
    assert removed_paths("roles/box/tasks/backup.yml", sample_vars) >= V03_BACKUP_FILES


SEND = "roles/box/tasks/send.yml"


def includes(t, tasks_from):
    return t.get("ansible.builtin.include_role", {}).get("tasks_from") == tasks_from


# The decrypted zip leaves this machine with its copy to the box, whatever the box does: 0004-the-handover review R2.
def test_the_decrypted_zip_is_removed_here_whatever_the_box_does():
    [hand] = plays(SEND)
    copy, check = hand["block"]
    assert copy["name"] == "Copy the zip to the box" and copy["ignore_unreachable"] is True
    assert check["ansible.builtin.assert"]["that"] == f"{copy['register']} is not unreachable"
    [rm] = hand["always"]
    assert rm["delegate_to"] == "localhost" and rm["become"] is False
    assert rm["ansible.builtin.file"] == {"path": "{{ box_local }}", "state": "absent"}


# An unreachable box stops the run before the decrypt; once decrypted, the zip's hand-over is the box's first task.
@pytest.mark.parametrize("path", ["playbooks/restore.yml", "playbooks/restore_drill.yml"])
def test_the_box_is_reached_before_the_decrypt_and_handed_the_zip_first(path):
    play_list = plays(path)
    fetch = next(i for i, p in enumerate(play_list) if any(includes(t, "fetch.yml") for t in walk(p["tasks"])))
    reach = [p for p in play_list[:fetch] if p["hosts"] == "box"]
    assert reach and any(includes(t, "user_env.yml") for t in walk(reach[0]["tasks"]))
    [box_play] = [p for p in play_list[fetch + 1 :] if p["hosts"] == "box"]
    first = next(t for t in walk(box_play["tasks"]) if "block" not in t)
    assert includes(first, "send.yml")


def test_the_drill_removes_its_scratch_volume_on_every_exit():
    block = task("playbooks/restore_drill.yml", "Drill in a scratch volume")
    rm = task("playbooks/restore_drill.yml", "Remove the scratch volume")
    assert rm in block["always"]
    assert argv(rm) == ["podman", "volume", "rm", "-f", "{{ box.name }}-drill"]
    assert "Remove the zip from the box" in names(block["always"])


# An apply that failed after writing the quadlet leaves it unchanged, so the reload cannot hang on that change.
def test_every_apply_reloads_systemd_before_the_start():
    start = task("roles/box/tasks/box.yml", "Start the service")["ansible.builtin.systemd_service"]
    assert start["daemon_reload"] is True
    assert not [t for t in tasks("roles/box/tasks/box.yml") if t.get("when") == "box_quadlet is changed"]


# /proc shows a command line to every local user, so the auth key reaches tailscale in a root-only file.
def test_the_join_keeps_the_auth_key_off_the_command_line():
    join = task("roles/box/tasks/host.yml", "Join the tailnet")["ansible.builtin.command"]
    assert "TAILSCALE_AUTH_KEY" not in join and "--auth-key=file:" in join


def secret_faults(t):
    """Return how a deploy-key task could leak the key, e.g. a task without no_log → ["no_log"]."""
    cmd = t["ansible.builtin.command"]
    faults = [] if t.get("no_log") is True else ["no_log"]
    return faults + ([] if "stdin" in cmd else ["stdin"])


# The key reaches podman on stdin and never shows in a log, so it stays off /proc and the operator's terminal.
def test_the_deploy_key_stays_off_the_command_line_and_the_log():
    assert secret_faults(task("roles/box/tasks/box.yml", "Store the deploy key")) == []


def test_secret_check_catches_a_logged_key():
    t = task("roles/box/tasks/box.yml", "Store the deploy key")
    cmd = {k: v for k, v in t["ansible.builtin.command"].items() if k != "stdin"}
    assert secret_faults({"ansible.builtin.command": cmd}) == ["no_log", "stdin"]


def clone_faults(look, clone):
    """Return how the KB clone could touch an existing clone or the wrong owner, e.g. no guard → ["guard"]."""
    faults = [] if "test -d {{ manifest.blueprint_mount }}/kb/.git" in look["ansible.builtin.command"] else ["test"]
    faults += [] if clone.get("when") == "box_kb_clone.rc == 1" else ["guard"]
    cmd = clone["ansible.builtin.command"]["cmd"]
    faults += [] if "podman exec --user 10000 " in cmd else ["user"]
    return faults + ([] if "git clone {{ box.kb }} {{ manifest.blueprint_mount }}/kb" in cmd else ["target"])


# An existing clone may hold unpushed commits, so apply clones only where no repository is, as the agent's user.
def test_the_kb_is_cloned_once_as_the_agent():
    look = task("roles/box/tasks/kb.yml", "Look for the KB clone")
    assert clone_faults(look, task("roles/box/tasks/kb.yml", "Clone the KB")) == []


def test_clone_check_catches_an_unguarded_clone():
    look = {"ansible.builtin.command": "podman exec example true"}
    clone = {"ansible.builtin.command": {"cmd": "podman exec example git clone x /tmp"}}
    assert clone_faults(look, clone) == ["test", "guard", "user", "target"]


def flush_before_clone(path):
    """Return whether handlers flush after the start and before kb.yml is imported, e.g. no flush → False."""
    steps = [t.get("ansible.builtin.meta") or t.get("ansible.builtin.import_tasks") or t.get("name") for t in tasks(path)]
    start, clone = steps.index("Start the service"), steps.index("kb.yml")
    return "flush_handlers" in steps[start + 1 : clone]


# A running box restarts only in a handler, so the clone must not run in the container the old quadlet started.
def test_the_kb_is_cloned_in_the_container_the_new_quadlet_starts():
    assert flush_before_clone("roles/box/tasks/box.yml")


def test_flush_check_catches_a_clone_before_the_restart(tmp_path):
    play = [{"name": "Start the service"}, {"ansible.builtin.import_tasks": "kb.yml"}, {"ansible.builtin.meta": "flush_handlers"}]
    (tmp_path / "box.yml").write_text(yaml.safe_dump(play))
    assert not flush_before_clone(tmp_path / "box.yml")


KB_BUNDLE = "roles/box/tasks/kb_bundle.yml"
BUNDLE_INCLUDE = "Rebuild the KB from the archive's bundle"
WITH_KB = {"name": "example", "kb": "git@github.com:example/example-kb.git"}


# The import overlays the volume, so an archive with no bundle must not meet the volume's old one.
# Why: 0010-kb-history design D2.
def test_restore_drops_the_volumes_kb_bundle_before_the_import():
    rm = task("playbooks/restore.yml", "Remove the volume's KB bundle")
    volume = "{{ box_volume.stdout }}"
    assert argv(rm) == ["podman", "unshare", "rm", "-rf", f"{volume}/kb.bundle", f"{volume}/kb.bundle.branch"]
    assert rm["when"] == "box.kb is defined"
    steps = names(task("playbooks/restore.yml", RESTORE_BLOCK)["block"])
    assert steps.index("Read the volume's path") < steps.index(rm["name"]) < steps.index("Import the archive")


# A plain .zip is a hand-installed Hermes's, so its kb.bundle, if any, is not the box's KB.
# Why: 0010-kb-history design D3.
def test_restore_clones_the_kb_bundle_only_with_kb_and_never_from_a_plain_zip():
    steps = plays("playbooks/restore.yml")[-1]["tasks"]
    bundle, remote = (next(t for t in steps if includes(t, name)) for name in ("kb_bundle.yml", "kb.yml"))
    assert bundle["name"] == BUNDLE_INCLUDE
    assert names(steps).index(RESTORE_BLOCK) < steps.index(bundle) < steps.index(remote)
    from_the_bucket = {k: v for k, v in OWN_ARCHIVE.items() if k != "box_archive_file"}
    assert restore_when(BUNDLE_INCLUDE, {**OWN_ARCHIVE, "box": WITH_KB})
    assert restore_when(BUNDLE_INCLUDE, {**from_the_bucket, "box": WITH_KB})
    assert not restore_when(BUNDLE_INCLUDE, {**MIGRATE_ZIP, "box": WITH_KB})
    assert not restore_when(BUNDLE_INCLUDE, OWN_ARCHIVE)
    look, use = plays(KB_BUNDLE)[0]["block"]
    assert look["name"] == "Look for the bundle" and use["when"] == f"{look['register']}.rc == 0"
    for t in use["block"]:
        if "ansible.builtin.command" in t:
            assert t["ansible.builtin.command"]["cmd"].startswith("podman exec --user 10000 {{ box.name }} "), t["name"]


BOX_TASKS = "roles/box/tasks/box.yml"
MERGE, STAGE_MERGED = "Merge the deployment's config.yaml over the base", "Stage the merged config.yaml"


def stages_the_file(when, item, own):
    """Evaluate the file loop's `when` for one item, box_own_config at own, as Ansible would."""
    env = jinja2.Environment(undefined=jinja2.StrictUndefined)
    env.tests["file"] = os.path.isfile
    return bool(env.compile_expression(when)(item={"path": item}, box_own_config=str(own)))


# A config.yaml that is no mapping fails the apply with nothing of the blueprint staged: 0011-model-and-client design D1.
def test_the_merge_runs_before_anything_of_the_blueprint_is_staged(tmp_path):
    block = task(BOX_TASKS, "Stage the blueprint")
    assert names(block["block"]) == [MERGE, "Stage the blueprint directories", "Stage the blueprint files", STAGE_MERGED]

    env, scope = jinja_env(), {"role_path": str(ROOT / "roles" / "box"), "box_dir": str(tmp_path)}
    base, own = (
        Path(env.from_string(block["vars"][name]).render(scope)).resolve() for name in ("box_base_config", "box_own_config")
    )
    assert base == ROOT / "blueprints" / "base" / "config.yaml"
    assert own == (tmp_path / "blueprint" / "config.yaml").resolve()

    when = task(BOX_TASKS, "Stage the blueprint files")["when"]
    (tmp_path / "config.yaml").write_text("model: {}\n")
    assert not stages_the_file(when, "config.yaml", tmp_path / "config.yaml")
    assert stages_the_file(when, "SOUL.md", tmp_path / "config.yaml")
    assert stages_the_file(when, "config.yaml", tmp_path / "missing.yaml")

    assert task(BOX_TASKS, MERGE)["when"] == task(BOX_TASKS, STAGE_MERGED)["when"] == "box_own_config is file"
    assert task(BOX_TASKS, STAGE_MERGED)["ansible.builtin.copy"] == {
        "content": "{{ box_staged_config }}",
        "dest": "{{ box_config }}/{{ box.name }}/blueprint/config.yaml",
        "owner": "{{ box_user }}",
        "group": "{{ box_user }}",
        "mode": "0600",
    }


def run_tasks(tmp_path, short_tmp, path, picked, play_vars):
    """Run the named tasks of a task file here, `owner` and `group` dropped; return the exit code and the output.

    The collection is this repository, linked into a scratch collections path.
    """
    collection = tmp_path / "collections" / "ansible_collections" / "alxb1t" / "agent_iac"
    if not collection.exists():
        collection.parent.mkdir(parents=True)
        collection.symlink_to(ROOT)
    steps = [dict(task(path, name)) for name in picked]
    for step in steps:
        if "ansible.builtin.copy" in step:
            copy = step["ansible.builtin.copy"]
            step["ansible.builtin.copy"] = {k: v for k, v in copy.items() if k not in ("owner", "group")}
    play = [{"hosts": "localhost", "gather_facts": False, "vars": play_vars, "tasks": steps}]
    (tmp_path / "tasks.yml").write_text(yaml.safe_dump(play, sort_keys=False))
    env = {**os.environ, "HOME": str(short_tmp), "TMPDIR": str(short_tmp), "ANSIBLE_HOME": str(short_tmp / ".ansible")}
    env.update(ANSIBLE_COLLECTIONS_PATH=str(tmp_path / "collections"), ANSIBLE_NOCOLOR="1", ANSIBLE_NOCOWS="1")
    return run_playbook(tmp_path / "tasks.yml", env)


def test_ansible_merges_a_deployments_config_with_the_collections_filter(tmp_path, short_tmp):
    base, own = ROOT / "blueprints" / "base" / "config.yaml", tmp_path / "config.yaml"
    staged = tmp_path / "example" / "blueprint" / "config.yaml"
    staged.parent.mkdir(parents=True)
    own.write_text("model:\n  default: example/model\n")
    play_vars = {"box": {"name": "example"}, "box_config": str(tmp_path)}
    play_vars |= {"box_base_config": str(base), "box_own_config": str(own)}

    code, out = run_tasks(tmp_path, short_tmp, BOX_TASKS, [MERGE, STAGE_MERGED], play_vars)

    assert code == 0, out
    assert staged.read_text() == merged_config(base.read_text(), own.read_text(), str(own))
    assert yaml.safe_load(staged.read_text())["model"] == {"provider": "openrouter", "default": "example/model"}
    assert staged.stat().st_mode & 0o777 == 0o600

    staged.unlink()
    own.write_text("- model\n")
    code, out = run_tasks(tmp_path, short_tmp, BOX_TASKS, [MERGE, STAGE_MERGED], play_vars)
    assert code != 0 and f"{own} does not parse as a YAML mapping" in out
    assert not staged.exists()


MODEL_TASKS = "roles/box/tasks/model.yml"
KEEP, READ = "Keep the saved model block", "Read the config files"
CHOOSE, STAGE_LIVE, DROP_LIVE = "Choose the model block to keep", "Stage the live config.yaml", "Drop the staged live config.yaml"
MIB = 1 << 20


def without(text, instead=""):
    """Return an edit of the config reader that swaps text out, e.g. a guard for its twin."""

    def edit(script):
        assert text in script
        return script.replace(text, instead)

    return edit


def read_configs(*paths, edit=lambda script: script, timeout=30):
    """Run the play's config reader here on paths; return what it read of each, e.g. a missing file → b""."""
    words = [sys.executable, "-I", "-c", edit(task(MODEL_TASKS, KEEP)["vars"]["box_read_configs"]), *map(str, paths)]
    done = subprocess.run(words, capture_output=True, text=True, check=True, timeout=timeout)
    return [base64.b64decode(text) for text in json.loads(done.stdout)]


# The agent owns the volume, so what the play reads of it is bounded: 0011-model-and-client design D3.
def test_the_config_reader_reads_a_regular_file(tmp_path):
    staged, at_the_limit, too_long, folder = (tmp_path / name for name in ("staged", "limit", "long", "folder"))
    staged.write_bytes("model:\n  default: é\n".encode())
    at_the_limit.write_bytes(b"a" * MIB)
    too_long.write_bytes(b"a" * (MIB + 1))
    folder.mkdir()
    read = read_configs(staged, tmp_path / "missing", at_the_limit, too_long, folder)
    assert read == [staged.read_bytes(), b"", b"a" * MIB, b"", b""]

    # A pipe with no writer would hold the open, and one with a writer would be read as the file.
    pipe = tmp_path / "pipe"
    os.mkfifo(pipe)
    assert read_configs(pipe) == [b""]
    with pytest.raises(subprocess.TimeoutExpired):
        read_configs(pipe, edit=without(" | os.O_NONBLOCK"), timeout=1)
    writer = os.open(pipe, os.O_RDWR | os.O_NONBLOCK)
    try:
        os.write(writer, b"model: {}\n")
        assert read_configs(pipe) == [b""]
        assert read_configs(pipe, edit=without("stat.S_ISREG(os.fstat(fd).st_mode)", "True")) == [b"model: {}\n"]
    finally:
        os.close(writer)


def test_the_config_reader_never_follows_a_link(tmp_path):
    target, link, dangling = tmp_path / "target", tmp_path / "link", tmp_path / "dangling"
    target.write_text("model:\n  provider: example\n")
    link.symlink_to(target)
    dangling.symlink_to(tmp_path / "missing")
    assert read_configs(link, dangling) == [b"", b""]
    assert read_configs(link, edit=without(" | os.O_NOFOLLOW")) == [target.read_bytes()]


# The files hold a login's choice, and a staged choice is no change of the box: 0011-model-and-client design D3.
def test_the_config_tasks_log_no_content_and_report_no_change():
    steps = task(MODEL_TASKS, KEEP)["block"]
    assert names(steps) == ["Read the data volume's path", READ, CHOOSE, STAGE_LIVE, DROP_LIVE]
    assert [t["name"] for t in steps if t.get("no_log") is True] == [READ, CHOOSE, STAGE_LIVE]
    # set_fact reports no change by itself.
    assert [t["name"] for t in steps if t.get("changed_when") is False] == [n for n in names(steps) if n != CHOOSE]
    assert task(MODEL_TASKS, STAGE_LIVE)["ansible.builtin.copy"] == {
        "content": "{{ box_live_config }}",
        "dest": "{{ box_live_file }}",
        "owner": "{{ box_user }}",
        "group": "{{ box_user }}",
        "mode": "0600",
    }
    assert task(MODEL_TASKS, DROP_LIVE)["ansible.builtin.file"] == {"path": "{{ box_live_file }}", "state": "absent"}
    env = jinja_env()
    for chosen, staged in (("model: {}\n", True), ("", False)):
        whens = (env.compile_expression(task(MODEL_TASKS, name)["when"]) for name in (STAGE_LIVE, DROP_LIVE))
        assert [bool(when(box_live_config=chosen)) for when in whens] == [staged, not staged]


def test_ansible_stages_the_live_config_with_the_collections_filter(tmp_path, short_tmp):
    staged = b"model:\n  provider: openrouter\nplugins:\n  enabled:\n  - git-hook\n"
    copy = b"model:\n  provider: openrouter\n"
    live = b"model:\n  provider: example-login\nonboarding: done\n"
    live_file = tmp_path / "example" / "live-config.yaml"
    live_file.parent.mkdir()

    def run(*files):
        read = json.dumps([base64.b64encode(file).decode() for file in files])
        play_vars = {"box_live_file": str(live_file), "box_configs": {"stdout": read}}
        return run_tasks(tmp_path, short_tmp, MODEL_TASKS, [CHOOSE, STAGE_LIVE, DROP_LIVE], play_vars)

    code, out = run(staged, copy, live)
    assert code == 0, out
    assert live_file.read_text() == kept_config(staged, copy, live) != ""
    assert live_file.stat().st_mode & 0o777 == 0o600
    assert "changed=0" in out and "example-login" not in out

    code, out = run(staged, copy, b"")
    assert code == 0, out
    assert not live_file.exists() and "changed=0" in out


SYNC = "Copy the blueprint into the volume"


# Restore chooses as apply does, and the sync writes the file the play staged: 0011-model-and-client design D3, D4.
def test_apply_and_restore_choose_the_live_config_before_the_sync(render, sample_vars):
    apply_steps = task(BOX_TASKS, "Run as the box user, on its bus")["block"]
    assert apply_steps[names(apply_steps).index(SYNC) - 1]["ansible.builtin.import_tasks"] == "model.yml"
    restore_steps = task("playbooks/restore.yml", RESTORE_BLOCK)["block"]
    choose = restore_steps[names(restore_steps).index(SYNC) - 1]
    assert choose["ansible.builtin.include_role"] == {"name": "alxb1t.agent_iac.box", "tasks_from": "model.yml"}
    assert names(restore_steps).index("Import the archive") < restore_steps.index(choose)

    sync = render("box-blueprint-sync.sh.j2").splitlines()
    assigned = dict(line.split("=", 1) for line in sync if line.startswith(("staging=", "live=")))
    assert sync[-1].split() == ["'", "sh", '"$data"', '"$staging"', '"$live"']
    env, scope = jinja_env(), {**sample_vars, "box_data": {"stdout": "/v"}}
    live_file = env.from_string(task(MODEL_TASKS, KEEP)["vars"]["box_live_file"]).render(scope)
    assert live_file == assigned["live"] and not live_file.startswith(f"{assigned['staging']}/")

    look = task(MODEL_TASKS, "Read the data volume's path")
    assert [env.from_string(word).render(scope) for word in argv(look)] == [
        *("podman", "volume", "inspect", "--format", "{{ .Mountpoint }}", "example-data"),
    ]
    assert look["register"] == "box_data"
    read = argv(task(MODEL_TASKS, READ))
    assert read[:6] == ["podman", "unshare", "python3", "-I", "-c", "{{ box_read_configs }}"]
    assert [env.from_string(word).render(scope) for word in read[6:]] == [
        f"{assigned['staging']}/config.yaml",
        "/v/.config.yaml.blueprint",
        "/v/config.yaml",
    ]


TASKS = "roles/box/tasks"


def reached(path):
    """Return the role's task files a playbook or a task file reaches, e.g. main.yml → {"host.yml", "box.yml", "kb.yml", …}."""
    found = set()
    for t in tasks(path):
        files = [t.get(f"ansible.builtin.{module}") for module in ("import_tasks", "include_tasks")]
        files += [t.get(f"ansible.builtin.{module}", {}).get("tasks_from") for module in ("import_role", "include_role")]
        for name in filter(None, files):
            found |= {name, *reached(f"{TASKS}/{name}")}
    return found


# A file the agent puts at the bundle's name must not become the KB at an apply: 0010-kb-history design D3.
def test_apply_never_reads_the_kb_bundle():
    assert plays("playbooks/apply.yml")[-1]["roles"] == ["alxb1t.agent_iac.box"]
    files = reached(f"{TASKS}/main.yml")
    assert "kb.yml" in files
    for path in ("playbooks/apply.yml", f"{TASKS}/main.yml", *(f"{TASKS}/{name}" for name in sorted(files))):
        text = (ROOT / path).read_text()
        assert "kb.bundle" not in text and "kb_bundle.yml" not in text, path
    assert "kb_bundle.yml" in reached("playbooks/restore.yml")
    assert "kb.bundle" in (ROOT / KB_BUNDLE).read_text()


GIT_ENV = {"PATH": "/usr/bin:/bin", "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_SYSTEM": "/dev/null"}
for _role in ("AUTHOR", "COMMITTER"):
    GIT_ENV |= {f"GIT_{_role}_NAME": "example", f"GIT_{_role}_EMAIL": "example@example.invalid"}
# Upstream git's default branch name, which a build of this machine's git may change: a clone's guess depends on it.
GIT_ENV |= {"GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "init.defaultBranch", "GIT_CONFIG_VALUE_0": "master"}


def git(cwd, *args):
    """Return the stdout of a git command run in cwd, with no git config of this machine."""
    return subprocess.run(["git", *args], cwd=cwd, env=GIT_ENV, capture_output=True, text=True, check=True).stdout


def guarded(items, guards=()):
    """Yield every task under items with the `when`s that guard it, its blocks' first."""
    for t in items:
        whens = (*guards, *([t["when"]] if "when" in t else []))
        if "block" in t:
            yield from guarded(t["block"], whens)
        else:
            yield t, whens


def run_kb_bundle(data, remote, edit=lambda t: t):
    """Run kb_bundle.yml here, the mount at data and box.kb at remote; return the failed task's name and what ran.

    A command runs without its `podman exec … example`; `when`, `register` and `failed_when` are read as Ansible does.
    """
    env, ran = jinja_env(), {}
    scope = {"box": {"name": "example", "kb": str(remote)}, "manifest": {"blueprint_mount": str(data)}}
    for t, whens in guarded(plays(KB_BUNDLE)):
        t = edit(t)
        if not all(env.compile_expression(when)(**scope) for when in whens):
            continue
        if "ansible.builtin.debug" in t:
            ran[t["name"]] = env.from_string(t["ansible.builtin.debug"]["msg"]).render(scope)
            continue
        cmd = t["ansible.builtin.command"]
        words = shlex.split(env.from_string(cmd if isinstance(cmd, str) else cmd["cmd"]).render(scope))
        assert words[:2] == ["podman", "exec"]
        done = subprocess.run(words[words.index("example") + 1 :], env=GIT_ENV, capture_output=True, text=True, check=False)
        # The command module strips the trailing newline of stdout.
        result = {"rc": done.returncode, "stdout": done.stdout.rstrip("\r\n"), "stderr": done.stderr}
        ran[t["name"]] = scope[t.get("register", "box_last")] = result
        failed_when = t.get("failed_when", done.returncode != 0)
        if failed_when if isinstance(failed_when, bool) else env.compile_expression(failed_when)(**scope):
            return t["name"], ran
    return None, ran


def bundled_kb(tmp_path):
    """Make a KB repo with one commit and a volume holding the bundle of a clone one commit ahead; return both paths."""
    data, remote, work = tmp_path / "data", tmp_path / "kb.git", tmp_path / "work"
    data.mkdir()
    git(tmp_path, "init", "-q", "--bare", "-b", "main", remote.name)
    git(tmp_path, "init", "-q", "-b", "main", work.name)
    git(work, "remote", "add", "origin", str(remote))
    git(work, "commit", "-q", "--allow-empty", "-m", "pushed")
    git(work, "push", "-q", "origin", "main")
    git(work, "commit", "-q", "--allow-empty", "-m", "never pushed")
    # A second branch on main's commit: the bundle's HEAD is a commit alone, so the branch is named beside it.
    git(work, "branch", "notes")
    git(work, "bundle", "create", "-q", str(data / "kb.bundle"), "--all")
    (data / "kb.bundle.branch").write_text("main\n")
    return data, remote


# After the fetch the unpushed commit reads ahead, so the box's sync pushes it at a turn's end: 0010-kb-history design D3.
def test_the_kb_bundle_clone_is_ahead_by_the_unpushed_commit(tmp_path):
    data, remote = bundled_kb(tmp_path)
    refs = git(remote, "for-each-ref")

    failed, ran = run_kb_bundle(data, remote)

    assert failed is None and "Warn that the fetch failed" not in ran
    kb = data / "kb"
    assert git(kb, "log", "--format=%s").splitlines() == ["never pushed", "pushed"]
    assert git(kb, "remote", "get-url", "origin").strip() == str(remote)
    assert git(kb, "status", "-sb").splitlines()[0] == "## main...origin/main [ahead 1]"
    assert not (data / "kb.bundle").exists()
    assert not (data / "kb.bundle.branch").exists()
    assert git(remote, "for-each-ref") == refs


# A detached HEAD has no branch name: the backup leaves the name file empty, and the clone is git's own.
@pytest.mark.parametrize("name_file", ["", None], ids=["empty", "missing"])
def test_a_kb_bundle_with_no_branch_name_still_clones(tmp_path, name_file):
    data, remote = bundled_kb(tmp_path)
    if name_file is None:
        (data / "kb.bundle.branch").unlink()
    else:
        (data / "kb.bundle.branch").write_text(name_file)

    failed, _ = run_kb_bundle(data, remote)

    assert failed is None
    assert git(data / "kb", "log", "--format=%s").splitlines() == ["never pushed", "pushed"]


def test_a_kb_bundle_clone_outlives_an_unreachable_remote(tmp_path):
    data, _ = bundled_kb(tmp_path)

    failed, ran = run_kb_bundle(data, tmp_path / "gone.git")

    assert failed is None
    assert git(data / "kb", "log", "--format=%s").splitlines() == ["never pushed", "pushed"]
    warning = ran["Warn that the fetch failed"]
    assert warning.startswith("warning:") and ran["Fetch the KB's remote"]["stderr"].strip() in warning
    assert not (data / "kb.bundle").exists()
    assert task(KB_BUNDLE, "Fetch the KB's remote")["failed_when"] is False


def test_the_bundle_run_catches_a_fetch_that_may_fail(tmp_path):
    data, _ = bundled_kb(tmp_path)
    failed, _ = run_kb_bundle(data, tmp_path / "gone.git", edit=lambda t: {k: v for k, v in t.items() if k != "failed_when"})
    assert failed == "Fetch the KB's remote"
    assert (data / "kb.bundle").exists()


# With no bundle the clone from the remote runs, as before: 0010-kb-history design D3.
def test_without_a_kb_bundle_nothing_is_cloned(tmp_path):
    (tmp_path / "data").mkdir()
    failed, ran = run_kb_bundle(tmp_path / "data", tmp_path / "kb.git")
    assert failed is None and list(ran) == ["Look for the bundle"]
    assert not (tmp_path / "data" / "kb").exists()


def run_drill_check(home):
    """Run the drill's check on a folder standing in for the imported volume; return the finished process."""
    script = plays("playbooks/restore_drill.yml")[-1]["vars"]["box_drill_check"]
    return subprocess.run([sys.executable, "-c", script, str(home)], env=GIT_ENV, capture_output=True, text=True, check=False)


def make_state(home, sessions=True):
    (home / "config.yaml").write_text("model: example\n")
    db = sqlite3.connect(home / "state.db")
    if sessions:
        db.execute("CREATE TABLE sessions (id TEXT)")
        db.execute("INSERT INTO sessions VALUES ('a'), ('b')")
    db.commit()
    db.close()


def test_the_drill_check_passes_a_sound_state_and_counts_its_sessions(tmp_path):
    make_state(tmp_path)
    done = run_drill_check(tmp_path)
    assert (done.returncode, done.stdout) == (0, "sessions: 2\nkb: no history in this archive\n")


# A bare clone proves the bundle can be cloned, and the count covers every branch: 0010-kb-history design D4.
def test_the_drill_counts_the_kb_bundle_commits(tmp_path):
    data, _ = bundled_kb(tmp_path)
    work = tmp_path / "work"
    git(work, "switch", "-q", "-c", "aside")
    git(work, "commit", "-q", "--allow-empty", "-m", "on a side branch")
    git(work, "switch", "-q", "main")
    git(work, "bundle", "create", "-q", str(data / "kb.bundle"), "--all")
    make_state(data)

    done = run_drill_check(data)

    assert (done.returncode, done.stdout) == (0, "sessions: 2\nkb: 3 commits\n")


def test_the_drill_fails_on_a_broken_kb_bundle(tmp_path):
    make_state(tmp_path)
    (tmp_path / "kb.bundle").write_text("not a bundle\n")

    done = run_drill_check(tmp_path)

    assert done.returncode != 0 and done.stderr.splitlines()[-1] == "drill failed: the KB bundle"


@pytest.mark.parametrize(
    ("damage", "named"),
    [
        (lambda home: (home / "config.yaml").unlink(), "config.yaml exists"),
        (lambda home: (home / "state.db").write_bytes(b"SQLite format 3\0" + b"\xff" * 4096), "PRAGMA integrity_check"),
        (lambda home: sqlite3.connect(home / "state.db").execute("DROP TABLE sessions").connection.commit(), "a sessions table"),
    ],
)
def test_the_drill_check_names_the_failed_check(tmp_path, damage, named):
    make_state(tmp_path)
    damage(tmp_path)
    done = run_drill_check(tmp_path)
    assert done.returncode != 0 and f"drill failed: {named}" in done.stderr
