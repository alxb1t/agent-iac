"""kb-shell: a note the shell writes in the KB is pushed with the turn, run against git-hook's real sync.py."""

import ast
import logging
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


def client_writes(kb, name, text):
    """Commit `name` in the client's clone and push it."""
    git("pull", "--ff-only", cwd=kb.client)
    (kb.client / name).write_text(text)
    git("add", name, cwd=kb.client)
    git("commit", "-m", f"client {name}", cwd=kb.client)
    git("push", cwd=kb.client)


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
