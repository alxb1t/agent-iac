"""kb-shell: a note the shell writes in the KB is pushed with the turn, run against git-hook's real sync.py."""

import ast
import logging
import re
import subprocess
import sys
import types

import pytest
import yaml

from conftest import ROOT

PLUGINS = ROOT / "blueprints" / "base" / "plugins"
GIT_HOOK = PLUGINS / "git-hook" / "sync.py"
KB_SHELL = PLUGINS / "kb-shell"
SESSION = "session-one"


def load(monkeypatch, name, path):
    """Return the module `name` made from `path` as Hermes would, with no bytecode written beside it."""
    module = types.ModuleType(name)
    module.__file__ = str(path)
    exec(compile(path.read_text(), str(path), "exec"), module.__dict__)
    monkeypatch.setitem(sys.modules, name, module)
    return module


def git(*args, cwd):
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=True).stdout


@pytest.fixture
def kb(tmp_path, monkeypatch):
    """Return a KB clone, its bare remote and the client's clone, in a process folder outside them."""
    for key, value in {
        "GIT_AUTHOR_NAME": "example",
        "GIT_AUTHOR_EMAIL": "example@example.invalid",
        "GIT_COMMITTER_NAME": "example",
        "GIT_COMMITTER_EMAIL": "example@example.invalid",
        "GIT_CONFIG_GLOBAL": "/dev/null",
        "GIT_CONFIG_SYSTEM": "/dev/null",
        "HERMES_HOME": str(tmp_path / "home"),
        "PROJECTS_ROOT": str(tmp_path),
    }.items():
        monkeypatch.setenv(key, value)
    remote, clone, elsewhere = tmp_path / "remote.git", tmp_path / "kb", tmp_path / "elsewhere"
    git("init", "--bare", "-b", "main", str(remote), cwd=tmp_path)
    git("clone", str(remote), str(clone), cwd=tmp_path)
    (clone / "index.md").write_text("# KB\n")
    git("add", "index.md", cwd=clone)
    git("commit", "-m", "start", cwd=clone)
    git("push", "-u", "origin", "main", cwd=clone)
    client = tmp_path / "client"
    git("clone", str(remote), str(client), cwd=tmp_path)
    elsewhere.mkdir()
    monkeypatch.chdir(elsewhere)
    monkeypatch.setenv("GIT_HOOK_ROOTS", str(clone))
    return types.SimpleNamespace(clone=clone, remote=remote, client=client)


@pytest.fixture
def sync(monkeypatch):
    return load(monkeypatch, "hermes_plugins.git_hook.sync", GIT_HOOK)


@pytest.fixture
def shell(monkeypatch):
    return load(monkeypatch, "hermes_plugins.kb_shell", KB_SHELL / "__init__.py")


def turn(hooks, sync, write, tool="terminal", args=None, interrupted=False):
    """Run one turn of `tool` through each of `hooks`, git-hook's end of turn before kb-shell's."""
    call = {"tool_name": tool, "args": args or {"command": "echo"}, "session_id": SESSION}
    others = [hook for hook in hooks if hook is not sync]
    for hook in others:
        hook.on_pre_llm_call(session_id=SESSION)
    for hook in hooks:
        hook.on_pre_tool_call(**call)
    write()
    for hook in hooks:
        hook.on_post_tool_call(**call, status="ok")
    if interrupted:
        return
    sync.on_post_llm_call(session_id=SESSION)
    for hook in others:
        hook.on_post_llm_call(session_id=SESSION)


def pushed(kb):
    return set(git("ls-tree", "-r", "--name-only", "main", cwd=kb.remote).split())


def client_pushes(kb, message, change):
    """Run `change` in the client's clone, pulled first, then commit what it left and push."""
    git("pull", "--ff-only", cwd=kb.client)
    change()
    git("add", "-A", cwd=kb.client)
    git("commit", "-m", message, cwd=kb.client)
    git("push", cwd=kb.client)


def client_writes(kb, name, text):
    """Commit `name` in the client's clone and push it."""

    def change():
        path = kb.client / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    client_pushes(kb, f"client {name}", change)


def writes(kb, rel):
    """Return a write of the box's note at `rel`, making its folder."""

    def write():
        path = kb.clone / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("a note\n")

    return write


def test_a_shell_write_with_no_path_is_pushed(kb, sync, shell):
    turn([sync, shell], sync, lambda: (kb.clone / "note.md").write_text("a note\n"))
    assert "note.md" in pushed(kb)
    assert git("status", "--porcelain", cwd=kb.clone) == ""


def test_the_control_git_hook_alone_pushes_nothing(kb, sync):
    turn([sync], sync, lambda: (kb.clone / "note.md").write_text("a note\n"))
    assert pushed(kb) == {"index.md"}


def test_a_secret_looking_name_is_not_pushed(kb, sync, shell):
    def write():
        (kb.clone / ".env").write_text("TOKEN=example\n")
        (kb.clone / "note.md").write_text("a note\n")

    turn([sync, shell], sync, write)
    assert pushed(kb) == {"index.md", "note.md"}


def spy(monkeypatch, sync):
    """Return the calls git-hook's two tool hooks get, as (hook, tool, args, extra)."""
    calls = []
    for hook in ("on_pre_tool_call", "on_post_tool_call"):
        monkeypatch.setattr(
            sync, hook, lambda tool, args, _hook=hook, **extra: calls.append((_hook, tool, args, extra))
        )
    return calls


def test_another_tool_reaches_no_hook_of_git_hook(kb, sync, shell, monkeypatch):
    calls = spy(monkeypatch, sync)
    turn([shell], sync, lambda: None, tool="read_file")
    assert calls == []


@pytest.mark.parametrize("tool", ["terminal", "execute_code"])
def test_each_root_is_the_workdir_with_the_session_and_status_unchanged(kb, sync, shell, monkeypatch, tool):
    monkeypatch.setenv("GIT_HOOK_ROOTS", f"{kb.clone}::*:/second")
    calls = spy(monkeypatch, sync)
    turn([shell], sync, lambda: None, tool=tool)
    assert calls == [
        ("on_pre_tool_call", tool, {"workdir": str(kb.clone)}, {"session_id": SESSION}),
        ("on_pre_tool_call", tool, {"workdir": "/second"}, {"session_id": SESSION}),
        ("on_post_tool_call", tool, {"workdir": str(kb.clone)}, {"session_id": SESSION, "status": "ok"}),
        ("on_post_tool_call", tool, {"workdir": "/second"}, {"session_id": SESSION, "status": "ok"}),
    ]


@pytest.mark.parametrize("roots", [None, "", "*", ":"])
def test_without_a_root_the_call_passes_and_the_log_says_so_once(kb, sync, shell, monkeypatch, caplog, roots):
    if roots is None:
        monkeypatch.delenv("GIT_HOOK_ROOTS")
    else:
        monkeypatch.setenv("GIT_HOOK_ROOTS", roots)
    calls = spy(monkeypatch, sync)
    caplog.set_level(logging.INFO, logger="plugins.kb_shell")
    for _ in range(3):
        turn([shell], sync, lambda: None)
    assert calls == []
    assert [r.getMessage() for r in caplog.records] == ["kb-shell: GIT_HOOK_ROOTS is empty; doing nothing"]


def test_without_git_hook_the_call_passes_and_the_log_says_so_once(kb, shell, caplog):
    caplog.set_level(logging.INFO, logger="plugins.kb_shell")
    for _ in range(3):
        assert shell.on_pre_tool_call(tool_name="terminal", args={}, session_id=SESSION) is None
        assert shell.on_post_tool_call(tool_name="terminal", args={}, session_id=SESSION, status="ok") is None
    assert [r.getMessage() for r in caplog.records] == ["kb-shell: git-hook is not loaded; doing nothing"]


def test_a_failing_hook_does_not_reach_the_caller(kb, sync, shell, monkeypatch):
    called = []

    def fail(*_args, **_kwargs):
        called.append(True)
        raise RuntimeError("example")

    monkeypatch.setattr(sync, "on_pre_tool_call", fail)
    monkeypatch.setattr(sync, "on_post_tool_call", fail)
    assert shell.on_pre_tool_call(tool_name="terminal", args={}, session_id=SESSION) is None
    assert shell.on_post_tool_call(tool_name="terminal", args={}, session_id=SESSION, status="ok") is None
    assert len(called) == 2


@pytest.mark.parametrize("name", ["git_hook.sync", "hermes_plugins.git_hook.other"])
def test_a_module_without_the_name_hermes_gives_git_hook_is_not_used(kb, shell, monkeypatch, caplog, name):
    calls = []
    stand_in = types.ModuleType(name)
    stand_in.on_pre_tool_call = stand_in.on_post_tool_call = lambda *args, **kwargs: calls.append(args)
    monkeypatch.setitem(sys.modules, name, stand_in)
    caplog.set_level(logging.INFO, logger="plugins.kb_shell")
    shell.on_pre_tool_call(tool_name="terminal", args={}, session_id=SESSION)
    assert calls == []
    assert [r.getMessage() for r in caplog.records] == ["kb-shell: git-hook is not loaded; doing nothing"]


def test_register_registers_the_hooks_plugin_yaml_provides(shell):
    registered = {}
    shell.register(types.SimpleNamespace(register_hook=lambda name, hook: registered.update({name: hook})))
    provided = yaml.safe_load((KB_SHELL / "plugin.yaml").read_text())["provides_hooks"]
    assert registered == {
        "pre_tool_call": shell.on_pre_tool_call,
        "post_tool_call": shell.on_post_tool_call,
        "pre_llm_call": shell.on_pre_llm_call,
        "post_llm_call": shell.on_post_llm_call,
    }
    assert sorted(registered) == sorted(provided)


def test_every_name_is_in_the_pinned_sync(sync, shell):
    assert [name for name in shell.NAMES if not hasattr(sync, name)] == []
    used = {
        node.attr
        for node in ast.walk(ast.parse((KB_SHELL / "__init__.py").read_text()))
        if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id == "module"
    }
    assert used and used <= set(shell.NAMES)


def test_a_missing_name_does_nothing(kb, sync, shell, monkeypatch, caplog):
    calls = spy(monkeypatch, sync)
    monkeypatch.delattr(sync, "pull_if_clean")
    caplog.set_level(logging.INFO, logger="plugins.kb_shell")
    for _ in range(2):
        turn([shell], sync, lambda: None)
        turn([shell], sync, lambda: None, tool="write_file", args={"path": str(kb.clone / "note.md")})
    assert calls == []
    assert [r.getMessage() for r in caplog.records] == ["kb-shell: git-hook lacks pull_if_clean; doing nothing"]


def test_a_lookup_that_failed_once_is_tried_again(kb, sync, shell, monkeypatch, caplog):
    run, missed = sync._git, []

    def slow_once(args, cwd, timeout, extra_env=None):
        if args == ["rev-parse", "--show-toplevel"] and not missed:
            missed.append(cwd)
            raise subprocess.TimeoutExpired(args, timeout)
        return run(args, cwd, timeout, extra_env)

    monkeypatch.setattr(sync, "_git", slow_once)
    caplog.set_level(logging.INFO, logger="plugins.kb_shell")
    assert sync.git_root(str(kb.clone)) is None
    assert sync.git_root(str(kb.clone)) is None
    turn([sync, shell], sync, writes(kb, "note.md"))
    assert "note.md" in pushed(kb)
    assert [r.getMessage() for r in caplog.records] == [
        f"kb-shell: git-hook held no repository for {kb.clone}; asking again"
    ]


@pytest.mark.parametrize(
    "tool, args",
    [("write_file", {"path": "{}"}), ("patch", {"patch": "*** Begin Patch\n*** Add File: {}\n+a note\n*** End Patch"})],
)
def test_a_write_after_the_remote_moved_is_pushed(kb, sync, shell, tool, args):
    client_writes(kb, "client.md", "from the client\n")
    args = {key: value.format(kb.clone / "note.md") for key, value in args.items()}
    turn([sync, shell], sync, writes(kb, "note.md"), tool=tool, args=args)
    assert {"client.md", "note.md"} <= pushed(kb)


def test_a_write_into_a_new_folder_pulls_first(kb, sync, shell):
    client_writes(kb, "client.md", "from the client\n")
    args = {"path": str(kb.clone / "new" / "folder" / "note.md")}
    turn([sync, shell], sync, writes(kb, "new/folder/note.md"), tool="write_file", args=args)
    assert {"client.md", "new/folder/note.md"} <= pushed(kb)


def test_git_hook_alone_leaves_that_write_behind(kb, sync):
    client_writes(kb, "client.md", "from the client\n")
    args = {"path": str(kb.clone / "note.md")}
    turn([sync], sync, writes(kb, "note.md"), tool="write_file", args=args)
    assert "note.md" not in pushed(kb)
    git("fetch", cwd=kb.clone)
    assert git("rev-list", "--left-right", "--count", "HEAD...@{u}", cwd=kb.clone).split() == ["1", "1"]


def looks_twice(kb, sync, shell, **first):
    """Return whether the client's note is there at a read before the client pushes it and at a later turn's read."""
    seen = []
    read = {"tool": "read_file", "args": {"path": str(kb.clone / "index.md")}}

    def look():
        seen.append((kb.clone / "client.md").exists())

    turn([sync, shell], sync, look, **read, **first)
    marked = set(sync._pulled)
    client_writes(kb, "client.md", "from the client\n")
    turn([sync, shell], sync, look, **read)
    return seen, marked


def test_a_later_turn_sees_the_clients_edit(kb, sync, shell):
    assert looks_twice(kb, sync, shell) == ([False, True], set())


def test_a_turn_after_an_interrupted_one_pulls(kb, sync, shell):
    seen, marked = looks_twice(kb, sync, shell, interrupted=True)
    assert seen == [False, True]
    assert [session for session, _repo in marked] == [SESSION]


STUCK = {
    "context": "kb-shell: the knowledge base's notes are not reaching the remote: a merge with it cannot be finished. "
    "Tell the person."
}


def ahead_behind(kb):
    """Return how far the box's branch is ahead of and behind the remote, e.g. level → [0, 0]."""
    git("fetch", cwd=kb.clone)
    return [int(count) for count in git("rev-list", "--left-right", "--count", "HEAD...@{u}", cwd=kb.clone).split()]


def level(kb):
    """Return whether the box's clone is clean and level with the remote."""
    return git("status", "--porcelain", cwd=kb.clone) == "" and ahead_behind(kb) == [0, 0]


def left_ahead(kb):
    """Return whether the box's clone is clean, in no merge, and a commit ahead of and behind the remote."""
    in_merge = (kb.clone / ".git" / "MERGE_HEAD").exists()
    return not in_merge and git("status", "--porcelain", cwd=kb.clone) == "" and ahead_behind(kb) == [1, 1]


def notes(kb):
    """Return the remote's `note*` files, a copy's time as `<time>`, e.g. {"note.box-<time>.md": "box\\n"}."""
    return {
        re.sub(r"\.box-\d{8}T\d{6}Z\.", ".box-<time>.", name): git("show", f"main:{name}", cwd=kb.remote)
        for name in pushed(kb)
        if name.startswith("note")
    }


def said(caplog):
    return [record.getMessage() for record in caplog.records if record.name == "plugins.kb_shell"]


def shared(kb, name, text="one\n"):
    """Put `name` in the remote and in the box's clone."""
    client_writes(kb, name, text)
    git("pull", "--ff-only", cwd=kb.clone)


def commits(kb, rel, text="a note\n"):
    """Return a write of the box's note at `rel` that the shell also commits."""

    def write():
        (kb.clone / rel).write_text(text)
        git("add", rel, cwd=kb.clone)
        git("commit", "-m", f"shell {rel}", cwd=kb.clone)

    return write


def both_write(kb, sync, shell, name):
    """Run a turn in which the client pushes `name` after the turn's pull and the box writes it too."""

    def write():
        client_writes(kb, name, "client\n")
        (kb.clone / name).write_text("box\n")

    turn([sync, shell], sync, write)


def test_a_remote_that_moved_inside_the_turn_is_merged(kb, sync, shell):
    def write():
        client_writes(kb, "client.md", "from the client\n")
        (kb.clone / "note.md").write_text("a note\n")

    turn([sync, shell], sync, write)
    assert level(kb)
    assert {"client.md", "note.md"} <= pushed(kb)


def test_a_diverged_box_heals(kb, sync, shell):
    commits(kb, "note.md")()
    client_writes(kb, "client.md", "from the client\n")
    assert ahead_behind(kb) == [1, 1]
    turn([sync, shell], sync, lambda: None)
    assert level(kb)
    assert {"client.md", "note.md"} <= pushed(kb)


def test_a_note_the_shell_commits_is_pushed(kb, sync, shell):
    turn([sync, shell], sync, commits(kb, "note.md"))
    assert "note.md" in pushed(kb)


def test_git_hook_alone_keeps_a_shell_commit_local(kb, sync):
    turn([sync], sync, commits(kb, "note.md"))
    assert "note.md" not in pushed(kb)


def test_a_renamed_folder_merges_cleanly(kb, sync, shell):
    shared(kb, "old/first.md")

    def write():
        client_pushes(kb, "rename", lambda: (kb.client / "old").rename(kb.client / "new"))
        writes(kb, "old/note.md")()

    turn([sync, shell], sync, write)
    assert level(kb)
    assert {"new/first.md", "old/note.md"} <= pushed(kb)


def test_a_closed_branch_is_left_alone(kb, sync, shell):
    commits(kb, "note.md")()
    client_writes(kb, "client.md", "from the client\n")
    sync._mark_protected(sync.git_root(str(kb.clone)), "main")
    turn([sync, shell], sync, lambda: None)
    assert ahead_behind(kb) == [1, 1]
    assert "note.md" not in pushed(kb)


def test_a_held_lock_is_tried_again(kb, sync, shell, caplog):
    caplog.set_level(logging.INFO, logger="plugins.kb_shell")
    repo = sync.git_root(str(kb.clone))
    with sync._with_repo_lock(repo):
        turn([sync, shell], sync, commits(kb, "note.md"))
    assert "note.md" not in pushed(kb)
    assert said(caplog) == [f"kb-shell: {repo} not synced: git-hook's lock is held; trying again at the next turn"]
    turn([sync, shell], sync, lambda: None)
    assert "note.md" in pushed(kb)


def test_a_remote_out_of_reach_is_tried_again(kb, sync, shell, caplog):
    caplog.set_level(logging.INFO, logger="plugins.kb_shell")
    repo, away = sync.git_root(str(kb.clone)), kb.remote.with_name("away.git")
    kb.remote.rename(away)
    turn([sync, shell], sync, commits(kb, "note.md"))
    away.rename(kb.remote)
    assert "note.md" not in pushed(kb)
    assert said(caplog) == [f"kb-shell: {repo} not synced: git fetch failed; trying again at the next turn"]
    turn([sync, shell], sync, lambda: None)
    assert "note.md" in pushed(kb)


@pytest.mark.parametrize(
    "budget, slow, why",
    [
        (0.0, None, "the time ran out"),
        (4.0, None, "too little time is left for a merge"),
        (20.0, "checkout", "the time ran out"),
    ],
    ids=["before the first call", "under the merge's floor", "inside the merge"],
)
def test_a_spent_budget_is_tried_again(kb, sync, shell, monkeypatch, caplog, budget, slow, why):
    run, repo = sync._git, sync.git_root(str(kb.clone))

    def timed(args, cwd, timeout, extra_env=None):
        if slow in args:
            raise subprocess.TimeoutExpired(args, timeout)
        return run(args, cwd, timeout, extra_env)

    shared(kb, "note.md")
    caplog.set_level(logging.INFO, logger="plugins.kb_shell")
    with monkeypatch.context() as patch:
        patch.setattr(shell, "SYNC_BUDGET_S", budget)
        patch.setattr(sync, "_git", timed)
        both_write(kb, sync, shell, "note.md")
    assert said(caplog) == [f"kb-shell: {repo} not synced: {why}; trying again at the next turn"]
    assert left_ahead(kb)
    assert shell.on_pre_llm_call(session_id="session-two") is None
    turn([sync, shell], sync, lambda: None)
    assert level(kb)
    assert notes(kb) == {"note.md": "client\n", "note.box-<time>.md": "box\n"}


@pytest.mark.parametrize("switch", ["GIT_HOOK_PUSH", "GIT_HOOK_COMMIT"])
def test_push_off_pushes_nothing(kb, sync, shell, monkeypatch, switch):
    monkeypatch.setenv(switch, "0")
    turn([sync, shell], sync, commits(kb, "note.md"))
    assert "note.md" not in pushed(kb)


def test_the_same_lines_are_kept_twice(kb, sync, shell):
    shared(kb, "note.md")
    both_write(kb, sync, shell, "note.md")
    assert level(kb)
    assert notes(kb) == {"note.md": "client\n", "note.box-<time>.md": "box\n"}
    assert git("log", "-1", "--format=%s", "main", cwd=kb.remote) == "merge the remote's notes\n"


def test_a_name_added_on_both_sides_is_kept_twice(kb, sync, shell):
    both_write(kb, sync, shell, "note.md")
    assert level(kb)
    assert notes(kb) == {"note.md": "client\n", "note.box-<time>.md": "box\n"}


def test_a_note_the_remote_deleted_is_kept_as_the_copy(kb, sync, shell):
    shared(kb, "note.md")

    def write():
        client_pushes(kb, "delete", (kb.client / "note.md").unlink)
        (kb.clone / "note.md").write_text("box\n")

    turn([sync, shell], sync, write)
    assert level(kb)
    assert notes(kb) == {"note.box-<time>.md": "box\n"}
    assert not (kb.clone / "note.md").exists()


def test_a_file_in_the_way_aborts_and_tells_each_session_once(kb, sync, shell, caplog):
    caplog.set_level(logging.INFO, logger="plugins.kb_shell")
    line = f"kb-shell: {sync.git_root(str(kb.clone))} not merged: git merge failed; its commits stay local"
    client_writes(kb, "client.md", "from the client\n")
    (kb.clone / "client.md").write_text("half\n")
    turn([sync, shell], sync, writes(kb, "note.md"))
    assert said(caplog) == [line]
    assert not (kb.clone / ".git" / "MERGE_HEAD").exists()
    assert (kb.clone / "client.md").read_text() == "half\n"
    assert ahead_behind(kb) == [1, 1]
    for session in (SESSION, "session-two"):
        assert shell.on_pre_llm_call(session_id=session) == STUCK
        assert shell.on_pre_llm_call(session_id=session) is None
    turn([sync, shell], sync, lambda: None)
    assert said(caplog) == [line, line]
    (kb.clone / "client.md").unlink()
    turn([sync, shell], sync, lambda: None)
    assert level(kb)
    assert shell.on_pre_llm_call(session_id="session-three") is None
    shared(kb, "later.md")

    def delete_what_the_client_changed():
        client_writes(kb, "later.md", "client\n")
        (kb.clone / "later.md").unlink()

    turn([sync, shell], sync, delete_what_the_client_changed)
    assert left_ahead(kb)
    assert shell.on_pre_llm_call(session_id=SESSION) == STUCK


def test_a_note_the_box_deleted_aborts(kb, sync, shell, caplog):
    caplog.set_level(logging.INFO, logger="plugins.kb_shell")
    repo = sync.git_root(str(kb.clone))
    shared(kb, "note.md")

    def write():
        client_writes(kb, "note.md", "client\n")
        (kb.clone / "note.md").unlink()

    turn([sync, shell], sync, write)
    why = "the conflict in note.md is not one kb-shell resolves"
    assert said(caplog) == [f"kb-shell: {repo} not merged: {why}; its commits stay local"]
    assert left_ahead(kb)
    assert not (kb.clone / "note.md").exists()
    assert shell.on_pre_llm_call(session_id=SESSION) == STUCK


def test_an_ignored_copy_aborts_and_leaves_no_file(kb, sync, shell, caplog):
    caplog.set_level(logging.INFO, logger="plugins.kb_shell")
    repo = sync.git_root(str(kb.clone))
    shared(kb, ".gitignore", "*.box-*\n")
    shared(kb, "note.md")
    both_write(kb, sync, shell, "note.md")
    assert said(caplog) == [f"kb-shell: {repo} not merged: git add failed; its commits stay local"]
    assert left_ahead(kb)
    assert list(kb.clone.glob("note.box-*")) == []
    assert (kb.clone / "note.md").read_text() == "box\n"


def test_a_failed_merge_commit_aborts(kb, sync, shell, monkeypatch, caplog):
    run, repo = sync._git, sync.git_root(str(kb.clone))

    def refuse(args, cwd, timeout, extra_env=None):
        if "merge the remote's notes" in args:
            return subprocess.CompletedProcess(args, 1, "", "example")
        return run(args, cwd, timeout, extra_env)

    shared(kb, "note.md")
    caplog.set_level(logging.INFO, logger="plugins.kb_shell")
    monkeypatch.setattr(sync, "_git", refuse)
    both_write(kb, sync, shell, "note.md")
    assert said(caplog) == [f"kb-shell: {repo} not merged: git commit failed; its commits stay local"]
    assert left_ahead(kb)
    assert list(kb.clone.glob("note.box-*")) == []
    assert (kb.clone / "note.md").read_text() == "box\n"


def test_a_merge_left_in_progress_tells_the_agent(kb, sync, shell, caplog):
    caplog.set_level(logging.INFO, logger="plugins.kb_shell")
    repo = sync.git_root(str(kb.clone))
    shared(kb, "note.md")
    commits(kb, "note.md", "box\n")()
    client_writes(kb, "note.md", "client\n")
    git("fetch", cwd=kb.clone)
    assert subprocess.run(["git", "merge", "@{u}"], cwd=kb.clone, capture_output=True).returncode == 1
    turn([sync, shell], sync, lambda: None)
    assert (kb.clone / ".git" / "MERGE_HEAD").exists()
    why = "a merge or a rebase is in progress"
    assert said(caplog) == [f"kb-shell: {repo} not synced: {why}; trying again at the next turn"]
    assert shell.on_pre_llm_call(session_id=SESSION) == STUCK
