"""Hand the KB's folder to git-hook around each shell call, so a note the shell writes is pushed with the turn."""

import logging
import os
import sys

log = logging.getLogger("plugins.kb_shell")

TOOLS = frozenset({"terminal", "execute_code"})
_said = set()


def _say_once(line):
    if line not in _said:
        _said.add(line)
        log.info(line)


def _git_hook():
    """Return the loaded git-hook `sync` module, or None, e.g. `hermes_plugins.git_hook.sync` → the module."""
    for name, module in list(sys.modules.items()):
        if name.startswith("hermes_plugins.") and name.endswith("git_hook.sync"):
            return module
    return None


def _roots():
    """Return the folders of GIT_HOOK_ROOTS, e.g. `/opt/data/kb::*` → ["/opt/data/kb"]."""
    entries = (entry.strip() for entry in os.environ.get("GIT_HOOK_ROOTS", "").split(":"))
    return [entry for entry in entries if entry and entry != "*"]


def _hand_over(hook, tool_name, **call):
    """Call git-hook's `hook` once per root as that root's workdir; never raise."""
    if tool_name not in TOOLS:
        return
    try:
        module = _git_hook()
        if module is None:
            _say_once("kb-shell: git-hook is not loaded; doing nothing")
            return
        roots = _roots()
        if not roots:
            _say_once("kb-shell: GIT_HOOK_ROOTS is empty; doing nothing")
            return
        for root in roots:
            getattr(module, hook)(tool_name, {"workdir": root}, **call)
    except Exception:
        log.warning("kb-shell: %s failed; tool call proceeds", hook, exc_info=True)


def on_pre_tool_call(tool_name="", args=None, session_id="", **_kwargs):
    _hand_over("on_pre_tool_call", tool_name, session_id=session_id)


def on_post_tool_call(tool_name="", args=None, status="", session_id="", **_kwargs):
    _hand_over("on_post_tool_call", tool_name, status=status, session_id=session_id)


def register(ctx):
    ctx.register_hook("pre_tool_call", on_pre_tool_call)
    ctx.register_hook("post_tool_call", on_post_tool_call)
