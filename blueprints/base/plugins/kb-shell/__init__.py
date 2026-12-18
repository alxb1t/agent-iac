"""Hand the KB's folder to git-hook around each shell call, and sync the KB with a remote the client writes too.

The sync has git-hook pull once a turn, and at the turn's end merges and pushes what is ahead (0009 design D4, D5).
"""

import contextlib
import functools
import logging
import os
import subprocess
import sys
import time
from pathlib import Path

log = logging.getLogger("plugins.kb_shell")

TOOLS = frozenset({"terminal", "execute_code"})
SYNC_BUDGET_S = 20.0
MERGE_FLOOR_S = 5.0
ABORT_S = 10.0
LITERAL = ("--literal-pathspecs",)
IDENTITY = ("-c", "user.useConfigOnly=true")
# why: the stages and modes of a conflict kb-shell resolves by keeping both versions (0009 design D6)
KEPT_STAGES = ({1, 2, 3}, {2, 3}, {1, 2})
KEPT_MODES = {"100644", "100755"}
STUCK_LINE = (
    "kb-shell: the knowledge base's notes are not reaching the remote: a merge with it cannot be finished. "
    "Tell the person."
)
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
    "_truthy",
    "_has_upstream",
    "_branch",
    "_protected_branch",
    "_busy",
    "_with_repo_lock",
    "_git",
    "_NO_PROMPT_ENV",
)
_said = set()
_stuck = set()
_told = set()


class _Failed(Exception):
    """Carry why a sync or a merge stopped, in the words of its log line."""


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
        if any(path.is_relative_to(folder) for path in paths):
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


def _run(module, repo, deadline, *args, options=()):
    """Return the finished `git <options> <args>` in `repo`, given the time left before `deadline`."""
    left = deadline - time.monotonic()
    if left <= 0:
        raise subprocess.TimeoutExpired(args, 0)
    return module._git([*options, *args], repo, left, module._NO_PROMPT_ENV)


def _must(module, repo, deadline, *args, options=()):
    """Return the output of that git call, raising _Failed when it exits above 0."""
    done = _run(module, repo, deadline, *args, options=options)
    if done.returncode != 0:
        raise _Failed(f"git {args[0]} failed")
    return done.stdout


def _count(module, repo, deadline, span):
    """Return how many commits `span` holds, e.g. "@{u}..HEAD" → 1 in a repo a commit ahead."""
    return int(_must(module, repo, deadline, "rev-list", "--count", span))


def _unmerged(module, repo, deadline):
    """Return each unmerged path with its stages and modes, e.g. {"note.md": ({1, 2, 3}, {"100644"})}."""
    paths = {}
    listed = _must(module, repo, deadline, "ls-files", "-u", "-z", options=LITERAL)
    for entry in filter(None, listed.split("\0")):
        meta, path = entry.split("\t", 1)
        mode, _sha, stage = meta.split()
        stages, modes = paths.setdefault(path, (set(), set()))
        stages.add(int(stage))
        modes.add(mode)
    return paths


def _keep_both(module, repo, deadline, copies):
    """Resolve each unmerged path by keeping the box's version as a copy, listed in `copies`, and commit the merge."""
    unmerged = _unmerged(module, repo, deadline)
    if not unmerged:
        raise _Failed("git merge failed")
    stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    kept = []
    for path, (stages, modes) in unmerged.items():
        if stages not in KEPT_STAGES or not modes <= KEPT_MODES:
            raise _Failed(f"the conflict in {path} is not one kb-shell resolves")
        copy = str(Path(path).with_name(f"{Path(path).stem}.box-{stamp}{Path(path).suffix}"))
        if os.path.lexists(Path(repo, copy)):
            raise _Failed(f"{copy} is already there")
        kept.append((path, copy, 3 in stages))
    for path, copy, on_remote in kept:
        _must(module, repo, deadline, "checkout", "--ours", "--", path, options=LITERAL)
        Path(repo, path).rename(Path(repo, copy))
        copies.append(Path(repo, copy))
        if on_remote:
            _must(module, repo, deadline, "checkout", "--theirs", "--", path, options=LITERAL)
            _must(module, repo, deadline, "add", "--", path, copy, options=LITERAL)
        else:
            _must(module, repo, deadline, "rm", "--cached", "-q", "--", path, options=LITERAL)
            _must(module, repo, deadline, "add", "--", copy, options=LITERAL)
    _must(module, repo, deadline, "commit", "-q", "-m", "merge the remote's notes", options=(*LITERAL, *IDENTITY))


def _abort(module, repo, copies):
    """Abort the merge in `repo` within ABORT_S, then remove each of `copies` still there."""
    try:
        module._git(["merge", "--abort"], repo, ABORT_S, module._NO_PROMPT_ENV)
    except (OSError, subprocess.TimeoutExpired):
        log.warning("kb-shell: %s: git merge --abort did not end", repo, exc_info=True)
    for copy in copies:
        with contextlib.suppress(OSError):
            copy.unlink(missing_ok=True)


def _merge(module, repo, deadline):
    """Return whether the upstream is merged into `repo`; a merge that cannot be finished is aborted and logged."""
    if deadline - time.monotonic() < MERGE_FLOOR_S:
        raise _Failed("too little time is left for a merge")
    copies = []
    try:
        # why: with directoryRenames off, a note added to a folder the remote renamed is no conflict (0009 design D5)
        options = (*IDENTITY, "-c", "merge.directoryRenames=false")
        merge = ("merge", "--ff", "--no-edit", "--no-autostash", "@{u}")
        if _run(module, repo, deadline, *merge, options=options).returncode:
            _keep_both(module, repo, deadline, copies)
        return True
    except Exception as error:
        _abort(module, repo, copies)
        timed_out = isinstance(error, subprocess.TimeoutExpired)
        if timed_out and not module._busy(repo):
            raise
        _stuck.add(repo)
        why = "the time ran out" if timed_out else str(error) or repr(error)
        log.warning("kb-shell: %s not merged: %s; its commits stay local", repo, why)
        return False


def _sync(module, repo, deadline):
    """Fetch, merge and push `repo` when it is ahead of its upstream, raising _Failed with why it waits a turn."""
    if module._busy(repo):
        _stuck.add(repo)
        raise _Failed("a merge or a rebase is in progress")
    if not module._has_upstream(repo) or module._protected_branch(repo, module._branch(repo)):
        return
    if _count(module, repo, deadline, "@{u}..HEAD"):
        _must(module, repo, deadline, "fetch", "--quiet")
        if _count(module, repo, deadline, "HEAD..@{u}") and not _merge(module, repo, deadline):
            return
        _must(module, repo, deadline, "push", "--quiet")
    _stuck.discard(repo)
    if not _stuck:
        _told.clear()


def _sync_under_lock(module, repo, deadline):
    """Sync `repo` under git-hook's lock, and log why when it waits for the next turn."""
    try:
        with contextlib.ExitStack() as held:
            try:
                held.enter_context(module._with_repo_lock(repo))
            except OSError:
                raise _Failed("git-hook's lock is held") from None
            _sync(module, repo, deadline)
    except (_Failed, subprocess.TimeoutExpired) as error:
        why = str(error) if isinstance(error, _Failed) else "the time ran out"
        log.info("kb-shell: %s not synced: %s; trying again at the next turn", repo, why)


def _sync_at_turn_end():
    """Sync each KB repo, all of them within SYNC_BUDGET_S, unless git-hook's commit or push is turned off."""
    module, roots = _setup()
    if module is None or module.disabled() or not module._truthy("GIT_HOOK_PUSH", True):
        return
    deadline = time.monotonic() + SYNC_BUDGET_S
    for root in roots:
        repo = _repo(module, root)
        if repo:
            _sync_under_lock(module, repo, deadline)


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
    if _stuck and session_id not in _told:
        _told.add(session_id)
        return {"context": STUCK_LINE}
    return None


@_fail_open
def on_post_llm_call(session_id="", **_kwargs):
    _clear_pull_marks(session_id)
    _sync_at_turn_end()


def register(ctx):
    ctx.register_hook("pre_tool_call", on_pre_tool_call)
    ctx.register_hook("post_tool_call", on_post_tool_call)
    ctx.register_hook("pre_llm_call", on_pre_llm_call)
    ctx.register_hook("post_llm_call", on_post_llm_call)
