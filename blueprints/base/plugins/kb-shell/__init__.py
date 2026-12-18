"""Hand the KB's folder to git-hook around each shell call, so a note the shell writes is pushed with the turn."""

import functools
import logging
import os
import sys
import time
from pathlib import Path

log = logging.getLogger("plugins.kb_shell")

TOOLS = frozenset({"terminal", "execute_code"})
# why: a later pin of git-hook that drops one of these must fail the gate, not the box (0009 design D2)
NAMES = (
    "on_pre_tool_call",
    "on_post_tool_call",
    "disabled",
    "git_root",
    "pull_if_clean",
    "_pulled",
    "_lock",
    "_root_cache",
    "_WRITE_TOOLS",
    "_PATCH_FILE_RE",
    "_timeout",
    "_HOOK_BUDGET_S",
)
_said = set()


def _say_once(line):
    if line not in _said:
        _said.add(line)
        log.info(line)


def _fail_open(hook):
    """Return `hook` made to log its error and return None, as Hermes refuses a tool call whose hook raised."""

    @functools.wraps(hook)
    def safe(*args, **kwargs):
        try:
            return hook(*args, **kwargs)
        except Exception:
            log.warning("kb-shell: %s failed; the turn goes on", hook.__name__, exc_info=True)
            return None

    return safe


def _git_hook():
    """Return the loaded git-hook `sync` module holding every name of NAMES, or None, saying why once."""
    for name, module in list(sys.modules.items()):
        if name.startswith("hermes_plugins.") and name.endswith("git_hook.sync"):
            missing = [used for used in NAMES if not hasattr(module, used)]
            if not missing:
                return module
            _say_once(f"kb-shell: git-hook lacks {', '.join(missing)}; doing nothing")
            return None
    _say_once("kb-shell: git-hook is not loaded; doing nothing")
    return None


def _roots():
    """Return the folders of GIT_HOOK_ROOTS, e.g. `/opt/data/kb::*` → ["/opt/data/kb"]."""
    entries = (entry.strip() for entry in os.environ.get("GIT_HOOK_ROOTS", "").split(":"))
    return [entry for entry in entries if entry and entry != "*"]


def _setup():
    """Return git-hook and its roots, or (None, []) when either is missing, saying which once."""
    module = _git_hook()
    if module is None:
        return None, []
    roots = _roots()
    if not roots:
        _say_once("kb-shell: GIT_HOOK_ROOTS is empty; doing nothing")
        return None, []
    return module, roots


def _forget_miss(module, root):
    """Drop git-hook's memory that `root`, which holds a `.git`, is no repository."""
    key = str(Path(root).resolve())
    if Path(root, ".git").exists() and module._root_cache.get(key, "") is None:
        module._root_cache.pop(key, None)
        _say_once(f"kb-shell: git-hook held no repository for {root}; asking again")


def _repo(module, root):
    """Return the KB repo of `root`, or None when it holds no `.git` or git-hook leaves it alone."""
    if not Path(root, ".git").exists():
        return None
    _forget_miss(module, root)
    return module.git_root(root)


def _hand_over(hook, tool_name, **call):
    """Call git-hook's `hook` once per root as that root's workdir."""
    module, roots = _setup()
    for root in roots:
        _forget_miss(module, root)
        getattr(module, hook)(tool_name, {"workdir": root}, **call)


def _written(module, args):
    """Return the resolved paths a write tool's `args` name, e.g. {"path": "/kb/a.md"} → [Path("/kb/a.md")]."""
    args = args if isinstance(args, dict) else {}
    named = [args.get("path"), args.get("file_path")]
    patch = args.get("patch")
    if isinstance(patch, str):
        matches = (module._PATCH_FILE_RE.match(line) for line in patch.splitlines())
        named += [match.group(1) for match in matches if match]
    return [Path(text.strip()).expanduser().resolve() for text in named if isinstance(text, str) and text.strip()]


def _pull_before_write(tool_name, args, session_id):
    """Have git-hook pull each KB repo a write tool is about to write in; git-hook itself pulls before no write."""
    module, roots = _setup()
    if module is None or module.disabled() or tool_name not in module._WRITE_TOOLS:
        return
    paths = _written(module, args)
    deadline = time.monotonic() + module._timeout("GIT_HOOK_HOOK_BUDGET_S", module._HOOK_BUDGET_S)
    for root in roots:
        folder = Path(root).resolve()
        if any(path == folder or folder in path.parents for path in paths):
            repo = _repo(module, root)
            if repo:
                module.pull_if_clean(repo, session_id, deadline)


def _clear_pull_marks(session_id):
    """Drop git-hook's pull mark of `session_id` on each KB repo, so the next call there pulls again."""
    module, roots = _setup()
    if module is None or module.disabled():
        return
    for root in roots:
        repo = _repo(module, root)
        if repo:
            with module._lock:
                module._pulled.discard((session_id, repo))


@_fail_open
def on_pre_tool_call(tool_name="", args=None, session_id="", **_kwargs):
    if tool_name in TOOLS:
        _hand_over("on_pre_tool_call", tool_name, session_id=session_id)
    else:
        _pull_before_write(tool_name, args, session_id)


@_fail_open
def on_post_tool_call(tool_name="", args=None, status="", session_id="", **_kwargs):
    if tool_name in TOOLS:
        _hand_over("on_post_tool_call", tool_name, status=status, session_id=session_id)


@_fail_open
def on_pre_llm_call(session_id="", **_kwargs):
    # why: an interrupted turn gets no post_llm_call, and the next one must still pull (0009 design D4)
    _clear_pull_marks(session_id)


@_fail_open
def on_post_llm_call(session_id="", **_kwargs):
    _clear_pull_marks(session_id)


def register(ctx):
    ctx.register_hook("pre_tool_call", on_pre_tool_call)
    ctx.register_hook("post_tool_call", on_post_tool_call)
    ctx.register_hook("pre_llm_call", on_pre_llm_call)
    ctx.register_hook("post_llm_call", on_post_llm_call)
