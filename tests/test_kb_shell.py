"""kb-shell: a note the shell writes in the KB is pushed with the turn, run against git-hook's real sync.py."""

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
    """Return a KB clone with a bare remote, and the environment git-hook reads, in a process folder outside it."""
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
    elsewhere.mkdir()
    monkeypatch.chdir(elsewhere)
    monkeypatch.setenv("GIT_HOOK_ROOTS", str(clone))
    return types.SimpleNamespace(clone=clone, remote=remote)


@pytest.fixture
def sync(monkeypatch):
    return load(monkeypatch, "hermes_plugins.git_hook.sync", GIT_HOOK)


@pytest.fixture
def shell(monkeypatch):
    return load(monkeypatch, "hermes_plugins.kb_shell", KB_SHELL / "__init__.py")


def turn(hooks, sync, write, tool="terminal"):
    """Run one turn of `tool` through each of `hooks`, then git-hook's end of turn, which commits and pushes."""
    call = {"tool_name": tool, "args": {"command": "echo"}, "session_id": SESSION}
    for hook in hooks:
        hook.on_pre_tool_call(**call)
    write()
    for hook in hooks:
        hook.on_post_tool_call(**call, status="ok")
    sync.on_post_llm_call(session_id=SESSION)


def pushed(kb):
    return set(git("ls-tree", "-r", "--name-only", "main", cwd=kb.remote).split())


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
    assert registered == {"pre_tool_call": shell.on_pre_tool_call, "post_tool_call": shell.on_post_tool_call}
    assert sorted(registered) == sorted(provided)
