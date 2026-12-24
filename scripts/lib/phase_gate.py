#!/usr/bin/env python3
"""Phase gate helpers (chat choice → gate.sh).

Source of truth: the mirror `<git-common-dir>/phase-gate.json` (outside the work tree, so
git stash/checkout/reset or `rm -rf .cursor` cannot switch the gate off). `.cursor/gate.json`
is an untracked view of the same state. Outside a git repo, gate.json alone is used.
"""

from __future__ import annotations

import fnmatch
import functools
import json
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path
from typing import Any

VALID_STEPS = (
    "explore",
    "document",
    "plan",
    "implement",
    "verify",
    "review",
    "human_verify",
)

VALID_KICKOFF_STEPS = (
    "discover",
    "design",
    "docs",
    "phase_plan",
    "done",
)

# Relative path prefixes treated as application code (blocked before implement).
CODE_PREFIXES = (
    "src/",
    "apps/",
    "packages/",
    "lib/",
    "app/",
    "backend/",
    "frontend/",
    "server/",
    "client/",
    "web/",
    "tests/",
    "test/",
    "__tests__/",
    # Go layout, mobile apps, CI workflows
    "cmd/",
    "internal/",
    "pkg/",
    "ios/",
    "android/",
    ".github/workflows/",
    "components/",
    "pages/",
    "api/",
    "public/",
)

# Code outside those folders (`index.html`, `main.py`, `myapp/views.py`) is recognised by
# file name or extension, except in documentation, dot and dependency/build folders.
CODE_EXTENSIONS = frozenset(
    "astro c cc cjs cpp cs css cts dart ex exs go gql graphql h hpp htm html ipynb java js jsx "
    "kt kts less lua mjs mts php prisma proto ps1 py r rb rs sass scala scss sh sql svelte "
    "swift tf ts tsx vue".split()
)
CODE_FILENAMES = frozenset(
    {
        "build.gradle", "cargo.toml", "composer.json", "deno.json", "docker-compose.yaml",
        "docker-compose.yml", "dockerfile", "gemfile", "go.mod", "makefile", "package.json",
        "pom.xml", "procfile", "pubspec.yaml", "pyproject.toml", "requirements.txt",
        "tsconfig.json",
    }
)
NON_CODE_DIRS = frozenset(
    {"docs", "node_modules", "dist", "build", "coverage", "venv", "__pycache__"}
)

GATE_REL = ".cursor/gate.json"
MIRROR_NAME = "phase-gate.json"
MIRROR_REL = ".git/" + MIRROR_NAME  # as seen from the main work tree

DEFAULT_GATE: dict[str, Any] = {
    "enabled": False,
    "plan_approved": False,
    "design_approved": False,
    "explore_approved": False,
    "document_approved": False,
    "plan_body_approved": False,
    "phase_has_ui": False,
    "design_spec_approved": False,
    "verify_approved": False,
    "phase": 1,
    "step": "explore",
    "kickoff_step": "done",
    "allow_commit": False,
    "note": "승인 지점(설계·전체 계획·상세 Plan·Review 뒤 사람 확인)은 사람 결정으로만 통과. 채팅 선택→Agent가 gate CLI 대행 (macOS/Linux: ./scripts/gate.sh, Windows: .\\scripts\\gate.cmd 또는 python scripts/_gate_cli.py), 또는 사람이 동일 명령 실행. Agent는 이 파일을 직접 수정하지 않는다.",
}

# Used when gate state exists but cannot be read: everything locked until a gate CLI
# command rewrites the state. `_source` is informational and never persisted.
FAIL_CLOSED_GATE: dict[str, Any] = {
    **DEFAULT_GATE,
    "enabled": True,
    "_source": "fail_closed",
}

_PHASE_DELIVERY_FLAG_KEYS = (
    "explore_approved",
    "document_approved",
    "plan_body_approved",
    "phase_has_ui",
    "design_spec_approved",
    "verify_approved",
)


def reset_phase_delivery_flags(gate: dict[str, Any]) -> None:
    """Reset per-Phase specialist approval flags (Delivery Phase boundary)."""
    gate["explore_approved"] = False
    gate["document_approved"] = False
    gate["plan_body_approved"] = False
    gate["phase_has_ui"] = False
    gate["design_spec_approved"] = False
    gate["verify_approved"] = False
    gate["allow_commit"] = False


def find_repo_root(start: Path | None = None) -> Path:
    cur = (start or Path.cwd()).resolve()
    for p in [cur, *cur.parents]:
        if (p / ".cursor").is_dir() or (p / ".git").exists():
            return p
    return cur


def gate_path(root: Path | None = None) -> Path:
    return (root or find_repo_root()) / GATE_REL


_GIT_ENV_DROP = ("GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_INDEX_FILE")


@functools.lru_cache(maxsize=None)
def _git_common_dir_cached(root_str: str) -> str | None:
    env = {k: v for k, v in os.environ.items() if k not in _GIT_ENV_DROP}
    try:
        proc = subprocess.run(
            ["git", "rev-parse", "--show-toplevel", "--git-common-dir"],
            cwd=root_str,
            capture_output=True,
            text=True,
            env=env,
            timeout=10,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    lines = proc.stdout.splitlines()
    if proc.returncode != 0 or len(lines) < 2:
        return None
    # A non-repo folder nested inside some other repo must not share that repo's gate.
    # samefile, not a string compare: on case-insensitive filesystems (macOS, Windows)
    # git prints the stored case, which may differ from the case of `root`.
    try:
        if not os.path.samefile(lines[0], root_str):
            return None
    except OSError:
        return None
    common = Path(lines[1])
    if not common.is_absolute():
        common = Path(lines[0]) / common  # git's spelling: one mirror path for any case
    return str(common.resolve())


def _git_common_dir(root: Path) -> Path | None:
    found = _git_common_dir_cached(str(root.resolve()))
    return Path(found) if found else None


def mirror_path(root: Path | None = None) -> Path | None:
    """`<git-common-dir>/phase-gate.json` (shared by worktrees), or None outside git."""
    common = _git_common_dir(root or find_repo_root())
    return common / MIRROR_NAME if common else None


def _read_json(path: Path | None) -> tuple[str, dict[str, Any] | None]:
    """("missing" | "ok" | "corrupt", data)."""
    if path is None or not os.path.lexists(path):
        return "missing", None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return "corrupt", None
    if not isinstance(data, dict):
        return "corrupt", None
    return "ok", data


def _with_defaults(data: dict[str, Any]) -> dict[str, Any]:
    out = dict(DEFAULT_GATE)
    out.update(data)
    if "kickoff_step" not in data:
        out["kickoff_step"] = "done" if data.get("plan_approved") else "discover"
    if "design_approved" not in data:
        out["design_approved"] = bool(data.get("plan_approved"))
    for key in _PHASE_DELIVERY_FLAG_KEYS:
        if key not in data:
            out[key] = False
    return out


def _without_note(data: dict[str, Any] | None) -> dict[str, Any] | None:
    if data is None:
        return None
    return {k: v for k, v in data.items() if k != "note"}


def load_gate(root: Path | None = None) -> dict[str, Any]:
    """Mirror wins over gate.json; unreadable state fails closed (see FAIL_CLOSED_GATE)."""
    root = root or find_repo_root()
    file_state, file_data = _read_json(gate_path(root))
    mirror_state, mirror_data = _read_json(mirror_path(root))
    if mirror_state == "corrupt":
        return dict(FAIL_CLOSED_GATE)
    if mirror_state == "ok" and mirror_data is not None:
        out = _with_defaults(mirror_data)
        if file_state != "ok" or _without_note(file_data) != _without_note(mirror_data):
            out["_source"] = "mirror"
        return out
    if file_state == "missing":
        return dict(DEFAULT_GATE)
    if file_state == "corrupt" or file_data is None:
        return dict(FAIL_CLOSED_GATE)
    return _with_defaults(file_data)


def _write_json_atomic(path: Path, data: dict[str, Any]) -> None:
    tmp = path.with_name(path.name + ".tmp")
    with tmp.open("w", encoding="utf-8", newline="\n") as f:  # the sh commit hook reads it
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")
    os.replace(str(tmp), str(path))


GIT_HOOK_MARK = "# phase-gate git hook"


def commit_hook_problem(root: Path) -> "str | None":
    """Why git would commit here without asking the gate, or None when the lock is installed."""
    env = {k: v for k, v in os.environ.items() if k not in _GIT_ENV_DROP}
    try:
        proc = subprocess.run(
            ["git", "rev-parse", "--git-path", "hooks/pre-commit"],
            cwd=str(root), env=env, capture_output=True, text=True, timeout=10, check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return "git does not answer"
    if proc.returncode != 0:
        return "not a git repository"
    hook = root / proc.stdout.strip()
    try:
        text = hook.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return f"{hook} is missing"
    # Older installs run the tracked .githooks/pre-commit directly.
    if GIT_HOOK_MARK in text or "_phase_gate_check.py" in text:
        return None
    return f"{hook} is not the phase gate's hook"


def gate_source_warning(gate: dict[str, Any], root: Path | None = None) -> str:
    """Human-facing note when load_gate did not simply read a consistent gate.json."""
    source = gate.get("_source")
    mirror = mirror_path(root) or MIRROR_REL
    if source == "mirror":
        return (
            f"phase-gate: {GATE_REL} is missing or differs from the mirror ({mirror}); "
            f"using the mirror. Any state-changing {gate_cli_hint()} command rewrites both."
        )
    if source == "fail_closed":
        return (
            f"phase-gate: gate state is unreadable (corrupt mirror {mirror} or {GATE_REL}); "
            "FAIL-CLOSED: enabled, all approvals false, commit blocked. "
            f"A human runs one state-changing {gate_cli_hint()} command "
            "(e.g. `on` or `off`) to rewrite both files."
        )
    return ""


def save_gate(data: dict[str, Any], root: Path | None = None) -> None:
    root = root or find_repo_root()
    path = gate_path(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    ordered = {
        "enabled": bool(data.get("enabled", False)),
        "plan_approved": bool(data.get("plan_approved", False)),
        "design_approved": bool(data.get("design_approved", False)),
        "explore_approved": bool(data.get("explore_approved", False)),
        "document_approved": bool(data.get("document_approved", False)),
        "plan_body_approved": bool(data.get("plan_body_approved", False)),
        "phase_has_ui": bool(data.get("phase_has_ui", False)),
        "design_spec_approved": bool(data.get("design_spec_approved", False)),
        "verify_approved": bool(data.get("verify_approved", False)),
        "phase": int(data.get("phase", 1)),
        "step": str(data.get("step", "explore")),
        "kickoff_step": str(data.get("kickoff_step", "done")),
        "allow_commit": bool(data.get("allow_commit", False)),
        "note": data.get("note", DEFAULT_GATE["note"]),
    }
    if ordered["step"] not in VALID_STEPS:
        raise SystemExit(f"invalid step: {ordered['step']}. valid: {', '.join(VALID_STEPS)}")
    if ordered["kickoff_step"] not in VALID_KICKOFF_STEPS:
        raise SystemExit(
            f"invalid kickoff_step: {ordered['kickoff_step']}. "
            f"valid: {', '.join(VALID_KICKOFF_STEPS)}"
        )
    mirror = mirror_path(root)
    if mirror is not None:
        _write_json_atomic(mirror, ordered)  # mirror first: it is the source of truth
    _write_json_atomic(path, ordered)


def normalize_rel(path: str, root: Path | None = None) -> str:
    root = root or find_repo_root()
    p = Path(path)
    if p.is_absolute():
        try:
            rel = p.resolve().relative_to(root.resolve())
        except ValueError:
            text = path.replace("\\", "/")
            return text[2:] if text.startswith("./") else text
        return str(rel).replace("\\", "/")
    text = path.replace("\\", "/")
    return text[2:] if text.startswith("./") else text


# Gate tooling: Agent edits are blocked while the gate is enabled (human runs `off` first).
# `scripts/` counts except a project's own files there (see _is_project_script): hooks and
# pre-commit run from it, so a planted `scripts/json.py` or `scripts/sitecustomize/` must not.
# `.claude/settings*.json` hold the Claude Code hooks (and `disableAllHooks`); the rest of
# `.claude/` (skills, agents, isolation worktrees) stays editable.
GATE_INFRA_DIRS = (".githooks/", ".git/hooks/", ".cursor/hooks/", "scripts/")
GATE_INFRA_FILES = (
    ".git/config",
    ".cursor/hooks.json",
    ".claude/settings.json",
    ".claude/settings.local.json",
    ".codex/hooks.json",
    ".agents/hooks.json",
)
# Claude Code isolation worktrees: `<root>/.claude/worktrees/<name>/` is a full work tree.
WORKTREES_REL = ".claude/worktrees/"
_CASE_INSENSITIVE_FS = sys.platform in ("darwin", "win32")
_GLOB_CHARS = set("*?[")


def _fold(text: str) -> str:
    return text.casefold() if _CASE_INSENSITIVE_FS else text


# Only these variables are expanded in shell paths (never a general expandvars).
_HOME_VAR_RE = re.compile(
    r"\$(?:\{(HOME|USERPROFILE|CLAUDE_CONFIG_DIR)\}|(HOME|USERPROFILE|CLAUDE_CONFIG_DIR)\b"
    r"|env:(HOME|USERPROFILE)\b)",
    re.I,
)


def _expand_home(text: str) -> str:
    """`$HOME`, `${HOME}`, `$USERPROFILE`, `$env:USERPROFILE` (and `$CLAUDE_CONFIG_DIR` when
    set) -> their value, then `~` -> home. Other `$VAR`s stay literal."""
    if "$" in text:
        home = os.path.expanduser("~")

        def repl(m: "re.Match[str]") -> str:
            name = next(g for g in m.groups() if g).upper()
            if name == "CLAUDE_CONFIG_DIR":
                return os.environ.get(name) or m.group(0)
            return os.environ.get(name) or home

        text = _HOME_VAR_RE.sub(repl, text)
    return os.path.expanduser(text)


def _infra_rel(path: str, root: Path | None = None, kernel: bool = False) -> str:
    """Folded repo-relative path after `..`/symlink/`~`/`$HOME` resolution.

    `kernel=True` resolves component by component like the OS does (`realpath` before any
    lexical `..` collapse), so `docs/link/../x` follows the link first.

    Paths inside the git common dir map to `.git/...` (worktrees); a path that contains
    the repo (e.g. `..`, `/`) maps to `.`; other outside paths stay absolute.
    """
    root = (root or find_repo_root()).resolve()
    text = _expand_home(path.replace("\\", "/"))
    if kernel:
        full = Path(os.path.realpath(str(root / text)))
    else:
        full = Path(os.path.normpath(str(root / text)))
    try:
        full = full.resolve()
    except (OSError, RuntimeError, ValueError):
        pass
    full_s = _fold(str(full).replace("\\", "/"))
    bases = [(str(root), "")]
    common = _git_common_dir(root)
    if common is not None:
        bases.append((str(common), ".git"))
    for base, prefix in bases:
        base_s = _fold(base.replace("\\", "/")).rstrip("/")
        if full_s == base_s or full_s.startswith(base_s + "/"):
            rest = full_s[len(base_s) :].lstrip("/")
            return "/".join(x for x in (prefix, rest) if x) or "."
        if base_s.startswith(full_s.rstrip("/") + "/"):
            return "."  # an ancestor of the repo (or of its git dir)
    return full_s


def _strip_worktree(rel: str) -> str | None:
    """`.claude/worktrees/<name>/rest` -> `rest` (None when `rel` is not inside one)."""
    prefix = _fold(WORKTREES_REL)
    if not rel.startswith(prefix):
        return None
    rest = rel[len(prefix) :].split("/", 1)
    return rest[1] if len(rest) == 2 and rest[0] and rest[1] else None


def user_claude_settings() -> str:
    """Folded absolute path of the user-level Claude Code settings (`~/.claude/settings.json`).

    It can switch every hook off (`disableAllHooks`). Resolved per call so tests can set HOME.
    """
    return _folded_abs(Path(os.path.expanduser("~")) / ".claude" / "settings.json")


def user_claude_settings_paths() -> tuple[str, ...]:
    """`~/.claude/settings.json` plus `$CLAUDE_CONFIG_DIR/settings.json` when that is set."""
    out = [user_claude_settings()]
    config_dir = os.environ.get("CLAUDE_CONFIG_DIR")
    if config_dir:
        out.append(_folded_abs(Path(os.path.expanduser(config_dir)) / "settings.json"))
    return tuple(out)


def _folded_abs(path: Path) -> str:
    try:
        path = path.resolve()
    except (OSError, RuntimeError, ValueError):
        pass
    return _fold(str(path).replace("\\", "/"))


def is_gate_file(path: str, root: Path | None = None) -> bool:
    """gate.json or its mirror (always protected, gate on or off)."""
    if normalize_rel(path, root) == GATE_REL:
        return True
    return _infra_rel(path, root) in (_fold(GATE_REL), _fold(MIRROR_REL))


def is_gate_infra_path(path: str, root: Path | None = None) -> bool:
    """Gate tooling (git hooks, .git/config, Cursor hooks, gate checker code)."""
    rel = _infra_rel(path, root)
    if rel in user_claude_settings_paths():
        return True
    inner = _strip_worktree(rel)
    return _is_infra_rel(rel) or (inner is not None and _is_infra_rel(inner))


# First name under scripts/ (before the first dot) that belongs to the template's tooling.
_TOOLING_STEMS = frozenset(
    {
        "antigravity_hook", "claude_hook", "codex_hook", "cursor_hook", "gate",
        "handoff_session_context", "install-hooks", "install_hooks", "lib", "new-project",
        "new_project", "phase-gate-check", "site", "sitecustomize", "usercustomize",
    }
)
_STDLIB_NAMES = frozenset(n.casefold() for n in getattr(sys, "stdlib_module_names", ()))


def _is_project_script(rel: str) -> bool:
    """`scripts/seed.py`, `scripts/db/x.sql`: a project's own file, not gate tooling.

    Only names the tooling could never run or import qualify: not a tooling file, not
    `lib`, no leading `_`/`.`, no glob or variable, and no standard-library module name
    (`json.py`, `subprocess/`). Python < 3.10 cannot list those names: nothing qualifies.
    """
    if not _STDLIB_NAMES or not rel.casefold().startswith("scripts/"):
        return False
    first = rel.split("/")[1]
    stem = first.split(".", 1)[0].casefold()
    if not re.fullmatch(r"[^\W_][\w-]*", stem) or not re.fullmatch(r"[\w.-]+", first):
        return False
    return stem not in _TOOLING_STEMS and stem not in _STDLIB_NAMES


def _is_infra_rel(rel: str) -> bool:
    if _is_project_script(rel):
        return False
    if rel in (_fold(f) for f in GATE_INFRA_FILES):
        return True
    return any(rel == _fold(d.rstrip("/")) or rel.startswith(_fold(d)) for d in GATE_INFRA_DIRS)


def _protected_paths() -> tuple[str, ...]:
    return (*GATE_INFRA_FILES, *(d.rstrip("/") for d in GATE_INFRA_DIRS), GATE_REL, MIRROR_REL)


def _protected_ancestors() -> set[str]:
    out = {"."}
    for rel in _protected_paths():
        parts = rel.split("/")
        for i in range(1, len(parts)):
            out.add(_fold("/".join(parts[:i])))
    return out


def _hits_gate_infra(path: str, root: Path | None, allow_dot: bool = False) -> bool:
    """True if writing/deleting `path` could touch gate state or tooling.

    Matches protected paths, their ancestors (`.`, `.cursor`, `scripts`, ...), and globs
    that match one of them or start inside a protected directory.
    """
    if not path:
        return False
    rel = _infra_rel(path, root)
    if allow_dot and (rel == "." or path.strip() in ("*", "./*")):
        return False  # `'.'` / `'~'` / `'*'` literals are common in inline code
    if is_gate_file(path, root) or is_gate_infra_path(path, root):
        return True
    if rel in _protected_ancestors():
        return True
    if rel.startswith("/") or re.match(r"[a-z]:/", rel, re.I):
        if any(s.startswith(rel.rstrip("/") + "/") for s in user_claude_settings_paths()):
            return True  # `rm -rf ~/.claude`
    if _GLOB_CHARS & set(path):
        targets = {_fold(p) for p in _protected_paths()} | _protected_ancestors()
        if any(fnmatch.fnmatchcase(t, rel) for t in targets if t != "."):
            return True
        cut = min(i for i, ch in enumerate(path) if ch in _GLOB_CHARS)
        prefix = path[:cut]
        if "/" in prefix.replace("\\", "/"):
            parent = prefix.replace("\\", "/").rsplit("/", 1)[0] or "/"
            if is_gate_infra_path(parent, root):
                return True
        # Expand against the real tree too, e.g. `rm scripts/n*` hits scripts/new_project.py.
        base = Path(_expand_home(path.replace("\\", "/")))
        pattern = str(base if base.is_absolute() else (root or find_repo_root()) / base)
        matches = _bounded_glob(pattern)
        if matches is None:
            return True  # too wide to expand in time (`/*/*/*/*/*/*/x`): treat as risky
        if any(is_gate_infra_path(m, root) for m in matches):
            return True
    return False


# Bounded glob: a pattern that needs more directory entries or matches than this is
# treated as risky instead of expanded (the hook must answer well before its timeout).
_GLOB_MAX_ENTRIES = 20000
_GLOB_MAX_MATCHES = 2000


def _bounded_glob(pattern: str) -> list[str] | None:
    """Like glob.glob (no `**`, `*` skips dotfiles), or None when over the limits."""
    text = pattern.replace("\\", "/")
    drive, rest = os.path.splitdrive(text)
    current = [drive + "/" if rest.startswith("/") else drive]
    parts = [p for p in rest.split("/") if p]
    budget = _GLOB_MAX_ENTRIES
    for i, part in enumerate(parts):
        last = i == len(parts) - 1
        found: list[str] = []
        for base in current:
            if not (_GLOB_CHARS & set(part)):
                cand = base + part if base.endswith("/") or not base else base + "/" + part
                if os.path.lexists(cand) and (last or os.path.isdir(cand)):
                    found.append(cand)
                continue
            try:
                entries = os.scandir(base or ".")
            except OSError:
                continue
            with entries:
                for entry in entries:
                    budget -= 1
                    if budget < 0:
                        return None
                    if entry.name.startswith(".") and not part.startswith("."):
                        continue
                    if not fnmatch.fnmatch(entry.name, part):
                        continue
                    try:
                        if not last and not entry.is_dir():
                            continue
                    except OSError:
                        continue
                    found.append(base + entry.name if base.endswith("/") or not base
                                 else base + "/" + entry.name)
        if len(found) > _GLOB_MAX_MATCHES:
            return None
        current = found
        if not current:
            return []
    return current


@functools.lru_cache(maxsize=None)
def _protected_suffixes(root_str: str) -> frozenset[str]:
    """Every trailing part (`gate.json`, `lib/phase_gate.py`, `hooks`, ...) of protected
    paths and of existing files under protected dirs, folded. Used when a `cd` target is
    unknown: the shell could then be in any directory."""
    root = Path(root_str)
    rels = set(_protected_paths())
    budget = _GLOB_MAX_ENTRIES
    for d in GATE_INFRA_DIRS:
        top = root / d
        for dirpath, dirnames, filenames in os.walk(str(top)):
            dirnames[:] = [n for n in dirnames if n != "__pycache__"]
            budget -= len(dirnames) + len(filenames)
            if budget < 0:
                break
            rel_dir = Path(dirpath).relative_to(root).as_posix()
            rels.update(f"{rel_dir}/{n}" for n in (*dirnames, *filenames))
    out: set[str] = set()
    for rel in rels:
        parts = _fold(rel).split("/")
        out.update("/".join(parts[i:]) for i in range(len(parts)))
    return frozenset(out)


def _unknown_dir_hits_infra(path: str, root: Path) -> bool:
    """After `cd "$X"` / `cd -`: could relative `path` name gate state or tooling?

    True for `.`/`..`/`*`, any path whose name (or leading dirs) matches the trailing part
    of a protected path, e.g. `phase-*`, `g*`, `settings.json`, `hooks/x`, `lib/phase_gate.py`.
    """
    text = _fold(path.replace("\\", "/"))
    while text.startswith("./"):
        text = text[2:]
    text = text.rstrip("/")
    parts = text.split("/")
    if not text or text == "." or ".." in parts:
        return True
    suffixes = _protected_suffixes(str(root.resolve()))
    glob_like = bool(_GLOB_CHARS & set(text))
    for i in range(1, len(parts) + 1):
        head = "/".join(parts[:i])
        if (head in suffixes) if not glob_like else any(
            fnmatch.fnmatchcase(s, head) for s in suffixes
        ):
            return True
    return False


def is_code_path(path: str, root: Path | None = None) -> bool:
    """True for paths under CODE_PREFIXES or with a code file name/extension (also inside
    an isolation worktree's copy).

    Judged twice and either match counts: the literal repo-relative path, and the
    `_infra_rel` forms, lexical and kernel-order (`..` collapsed, symlinks resolved, `~`/`$HOME` expanded, case
    folded on macOS/Windows), so `SRC/a.py`, `docs/../src/a.py` or a link into `cmd/`
    are code too. The second form only adds matches; it never clears the first.
    """
    rel = normalize_rel(path, root)
    if _is_code_rel(rel) or _is_code_rel(_strip_worktree_plain(rel) or ""):
        return True
    for kernel in (False, True):
        try:
            folded = _infra_rel(path, root, kernel=kernel)
        except (OSError, RuntimeError, ValueError):
            continue
        if _is_code_rel(folded) or _is_code_rel(_strip_worktree(folded) or ""):
            return True
    return False


def _strip_worktree_plain(rel: str) -> str | None:
    """Unfolded `.claude/worktrees/<name>/rest` -> `rest`."""
    if not rel.startswith(WORKTREES_REL):
        return None
    rest = rel[len(WORKTREES_REL) :].split("/", 1)
    return rest[1] if len(rest) == 2 and rest[0] and rest[1] else None


def _is_code_rel(rel: str) -> bool:
    if not rel:
        return False
    rel = _fold(rel)
    if rel in ("src", "apps", "packages", "lib", "app"):
        return True
    if any(rel == _fold(p.rstrip("/")) or rel.startswith(_fold(p)) for p in CODE_PREFIXES):
        return True
    return _has_code_name(rel)


def _has_code_name(rel: str) -> bool:
    """Repo-relative file recognised by name (`package.json`) or extension (`main.py`)."""
    if rel.startswith(("/", "~", "..")) or re.match(r"[A-Za-z]:", rel) or set(rel) & set("$`"):
        return False  # outside the repo, or a place that is not known
    parts = rel.casefold().split("/")
    if len(parts) > 1 and (parts[0].startswith(".") or NON_CODE_DIRS & set(parts[:-1])):
        return False
    name = parts[-1]
    return name in CODE_FILENAMES or ("." in name and name.rsplit(".", 1)[1] in CODE_EXTENSIONS)


def can_write_code(gate: dict[str, Any]) -> bool:
    if not gate.get("enabled"):
        return True
    if not gate.get("plan_approved"):
        return False
    step = gate.get("step")
    if step not in ("implement", "verify"):
        return False  # review reads verified code: advance implement to change it
    if step == "implement":
        if not gate.get("plan_body_approved"):
            return False
        if gate.get("phase_has_ui") and not gate.get("design_spec_approved"):
            return False
    if gate.get("verify_approved"):
        return False  # approved code stays as verified: advance implement to change it
    return True


def can_advance_to(gate: dict[str, Any], target_step: str) -> tuple[bool, str]:
    """Return (ok, error_message) for advance <target_step>."""
    current = gate.get("step")

    # Explore -> Document -> Plan needs no human approval, only the order. Kickoff still
    # does: nothing moves before the human approved the whole Phase Plan (K4).
    if target_step in ("document", "plan"):
        if gate.get("enabled") and not gate.get("plan_approved"):
            return (
                False,
                f"advance {target_step} blocked: plan_approved=false. "
                "The human approves the whole Phase Plan (K4, approve-plan) first.",
            )
        if target_step == "plan" and current == "explore" and not gate.get("document_approved"):
            return (
                False,
                "advance plan blocked: complete Document first "
                "(advance document; senior-architect or senior-pm).",
            )
        return True, ""

    if target_step == "implement":
        if current in ("explore", "document"):
            return (
                False,
                "advance implement blocked: complete Plan first "
                "(Explore→Document→Plan). Launch senior-pm; if UI, senior-design.",
            )
        if not gate.get("plan_body_approved"):
            return (
                False,
                "advance implement blocked: plan_body_approved=false. "
                "Launch senior-pm in Plan, then ./scripts/gate.sh approve-plan-body "
                "when the human approves the Plan body.",
            )
        if gate.get("phase_has_ui") and not gate.get("design_spec_approved"):
            return (
                False,
                "advance implement blocked: phase_has_ui=true but "
                "design_spec_approved=false. Launch senior-design in Plan, then "
                "./scripts/gate.sh approve-design-spec when the human approves.",
            )
        return True, ""

    if target_step == "verify":
        if current in ("explore", "document", "plan"):
            return (
                False,
                "advance verify blocked: complete Implement first (senior-dev).",
            )
        return True, ""

    if target_step == "review":
        if gate.get("enabled") and current not in ("verify", "review"):
            return (
                False,
                f"advance review blocked: step={current}; Review only follows Verify "
                "(advance verify, senior-qa and senior-security first).",
            )
        return True, ""

    if target_step == "human_verify":
        if current not in ("review", "human_verify"):
            return (
                False,
                "advance human_verify blocked: complete Review first "
                "(senior-qa then senior-architect).",
            )
        return True, ""

    return True, ""


def can_advance_to_implement(gate: dict[str, Any]) -> tuple[bool, str]:
    """Backward-compatible alias."""
    return can_advance_to(gate, "implement")


def code_write_block_hint(gate: dict[str, Any]) -> str:
    if not gate.get("plan_approved"):
        return "Whole Phase Plan not approved (approve-plan)."
    step = gate.get("step")
    if step in ("review", "human_verify") and not gate.get("verify_approved"):
        return (
            f"step={step}; Review reads verified code. To fix something, run "
            "./scripts/gate.sh advance implement first, then Verify and Review again."
        )
    if step not in ("implement", "verify", "review", "human_verify"):
        return f"step={step}; code only in implement or verify."
    if step == "implement" and not gate.get("plan_body_approved"):
        return "plan_body_approved=false; senior-pm Plan + approve-plan-body first."
    if gate.get("verify_approved"):
        return (
            "verify_approved=true: Verify already approved this code. To change it, run "
            "./scripts/gate.sh advance implement first (clears verify_approved and "
            "allow_commit), then Verify, Review and approve-verify again."
        )
    if gate.get("phase_has_ui") and not gate.get("design_spec_approved"):
        return "design_spec_approved=false; senior-design spec + approve-design-spec first."
    return ""


def can_commit(gate: dict[str, Any]) -> bool:
    if not gate.get("enabled"):
        return True
    if not gate.get("allow_commit"):
        return False
    if not gate.get("verify_approved"):
        return False
    return True


def extract_tool_path(tool_input: dict[str, Any] | None) -> str | None:
    if not tool_input:
        return None
    for key in ("path", "file_path", "target_file", "filePath", "notebook_path", "Path"):
        val = tool_input.get(key)
        if isinstance(val, str) and val:
            return val
    return None


def gate_cli_hint() -> str:
    """Human-facing gate CLI examples for error messages."""
    if sys.platform == "win32":
        return r".\scripts\gate.cmd or python scripts/_gate_cli.py"
    return "./scripts/gate.sh or python scripts/_gate_cli.py"


def shell_uses_gate_cli(command: str) -> bool:
    """True when shell invokes the supported gate CLI (not a direct gate.json edit)."""
    c = command.strip()
    if not c:
        return False
    patterns = (
        r"scripts[/\\]gate(?:\.sh|\.cmd|\.ps1)?\b",
        r"scripts[/\\]_gate_cli\.py\b",
        r"scripts[/\\]gate\.py\b",
        r"\bpython(?:3)?\s+[^\s;|&]*[/\\]_gate_cli\.py\b",
    )
    return any(re.search(p, c, re.I) for p in patterns)


# --- Shell command parsing (best-effort; a determined agent can still evade regex/lexing) ---

_OPS = set("&|;()<>\n")
_WRAPPERS = {"sudo", "env", "nohup", "time", "command", "exec", "xargs", "nice", "timeout"}
_SHELL_KEYWORDS = frozenset({"if", "then", "elif", "else", "while", "until", "do", "{", "!"})
_SHELLS = {"sh", "bash", "zsh", "dash", "ksh", "fish", "pwsh", "powershell", "cmd"}
_INTERPRETERS = {"python", "python3", "node", "ruby", "perl", "deno", "bun", "php"}
# Commands that only read their file args (when not given -i / redirect into the file).
_READ_ONLY = {"cat", "less", "more", "head", "tail", "grep", "rg", "egrep", "fgrep", "jq",
              "wc", "diff", "ls", "stat", "file", "bat", "awk", "gawk", "mawk", "nawk",
              "sed", "code", "open"}
_GIT_READ = {"diff", "log", "show", "status", "blame", "grep", "ls-files", "cat-file",
             "check-ignore", "ls-tree", "rev-parse"}
_GIT_GLOBAL_WITH_VALUE = ("-c", "-C", "--git-dir", "--work-tree", "--namespace", "--exec-path")
_WRITE_LAST_ARG = {"cp", "rsync", "install", "ln", "scp", "ditto"}
_WRITE_ALL_ARGS = {"touch", "tee", "rm", "rmdir", "truncate", "unlink", "shred",
                   "mv", "chmod", "chown", "chgrp", "mkdir"}
# `\` before a word char is a Windows path separator, not a shell escape (`.\scripts\x`).
# `\'`, `\"`, `\ ` etc. stay escapes so `don\'t` lexes like bash.
_WIN_SEP_RE = re.compile(r"\\(?=[\w.*?~-])")
_HEREDOC_RE = re.compile(
    r"(?<!<)<<(?!<)(-?)[ \t]*(?:'([^'\n]*)'|\"([^\"\n]*)\"|\\?([A-Za-z_][\w.-]*))"
)
_QUOTED_RE = re.compile(r"""['"]([^'"\s]+)['"]""")


class _Segment:
    def __init__(
        self, words: list[str], targets: list[str], heredocs: list[str] | None = None
    ) -> None:
        self.words = words  # command words, wrappers stripped
        self.targets = targets  # redirect targets (> >> &>)
        self.heredocs = heredocs or []  # heredoc / here-string bodies fed to stdin


def _split_heredocs(text: str) -> tuple[str, list[str]]:
    """Remove terminated heredoc bodies from `text`; return (rest, bodies in order)."""
    import bisect

    lines = text.split("\n")
    # Line index by content, so each `<<X` finds its delimiter in O(log n), not by a scan
    # (a command with thousands of unterminated `<<X` must not take quadratic time).
    exact: dict[str, list[int]] = {}
    tabbed: dict[str, list[int]] = {}
    for idx, raw in enumerate(lines):
        cand = raw.rstrip("\r")
        exact.setdefault(cand, []).append(idx)
        tabbed.setdefault(cand.lstrip("\t"), []).append(idx)
    kept: list[str] = []
    bodies: list[str] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        kept.append(line)
        i += 1
        for m in _HEREDOC_RE.finditer(line):
            delim = next(g for g in m.group(2, 3, 4) if g is not None)
            positions = (tabbed if m.group(1) == "-" else exact).get(delim, [])
            k = bisect.bisect_left(positions, i)
            if k >= len(positions):
                bodies.append("")  # unterminated: keep lines as commands (conservative)
                continue
            j = positions[k]
            bodies.append("\n".join(lines[i:j]))
            i = j + 1
    return "\n".join(kept), bodies


def _literal_heredocs(text: str) -> "tuple[str, list[str]] | None":
    """(_split_heredocs result) when every body is surely text to the shell, else None.

    Every delimiter must be plainly quoted (`<<'EOF'`) and the `<<` a real operator: not
    inside quotes, after a backslash, in a comment, `((` or `${`, and its line must end
    outside quotes and without a continuation. Otherwise a fake `<<'X'` hides commands.
    """
    rest, bodies = _split_heredocs(text)
    found = {m.start(): m for m in _HEREDOC_RE.finditer(rest)}
    if not found or re.search(r"\(\(|\$\{|\$['\"\[]|(?:^|[\s;&|()])#", rest):
        return None
    for m in found.values():
        delim = m.group(2) if m.group(2) is not None else m.group(3)
        after = rest[m.end() : m.end() + 1]
        if delim is None or not re.fullmatch(r"[\w.-]+", delim) or after not in ("", *" \t\n;&|)<>"):
            return None
    quote, i, on_line = "", 0, False
    while i < len(rest):
        ch = rest[i]
        if i in found:
            if quote:
                return None
            on_line = True
            i = found[i].end()
            continue
        if ch == "\n" and on_line:
            if quote:
                return None
            on_line = False
        if quote == "'":
            quote = "" if ch == "'" else quote
        elif ch == "\\":
            if on_line and rest[i + 1 : i + 2] in ("\n", "\r"):
                return None
            if i + 1 in found:
                return None
            i += 1
        elif ch == quote:
            quote = ""
        elif not quote and ch in "'\"":
            quote = ch
        i += 1
    return None if quote else (rest, bodies)


# Commands that cannot move the shell, set its variables, or run a script handed to them
# as shell text. The exceptions below apply only when a command is made of nothing else.
# Left out on purpose: cp, mv, ln (plant a program or a link), curl (`-K`, `--output-dir`),
# export, source, and every wrapper (`env -S bash`, `sudo -s`).
_PLAIN_CMDS = frozenset(
    "cat cd echo flask grep head kill ls lsof mkdir pip pip3 printf python python3 rm sleep "
    "tail touch wc".split()
)
_PLAIN_DIR_RE = re.compile(r"/bin/|/usr/bin/|(?:\./)?\.venv/bin/(?=(?:python|pip)3?$|flask$)")
_ASSIGN_WORD_RE = re.compile(r"([A-Za-z_]\w*)=")
_LONE_AMP_RE = re.compile(r"(?<![&<>])&(?![&>])")  # `cd /tmp && a & b`: b runs outside


def _is_plain(words: list[str]) -> bool:
    """`words` as typed (wrappers and `VAR=x` prefixes not stripped)."""
    names = [m and m.group(1) for m in map(_ASSIGN_WORD_RE.match, words)]
    if all(names):  # nothing but assignments, or an empty command
        return not any(_SHELL_MANAGED_RE.fullmatch(n) for n in names)
    cmd = _PLAIN_DIR_RE.sub("", words[0], count=1) if _PLAIN_DIR_RE.match(words[0]) else words[0]
    args = words[1:]
    if cmd == "sed":  # print lines only
        return len(args) > 1 and args[0] == "-n" and bool(re.fullmatch(r"[\d,$]+p", args[1]))
    if cmd == "git":
        return bool(args) and args[0] in ("status", "diff", "log")
    if cmd == "printf" and args and args[0].startswith("-"):
        return False  # `printf -v NAME`
    return cmd in _PLAIN_CMDS


def _only_plain_commands(command: str) -> bool:
    """Every command is a plain one: no function, `$cmd`, `./script`, `read`, `ln`, ..."""
    literal = _literal_heredocs(command)
    if literal is None and "<<" in command:
        return False
    shell_text, bodies = literal or (command, [])
    if re.search(r"\$['\"\[]|\(\s*\)|\bfunction\b|(?:^|[\s;&|()])#", shell_text):
        return False
    if _LONE_AMP_RE.search(shell_text):
        return False
    try:
        segs = _lex(shell_text.replace("\\\n", " "), bodies)
    except ValueError:
        return False
    return all(
        _is_plain(seg.words) and not any("/bin/" in t for t in seg.targets) for seg in segs
    )


def _lex(text: str, bodies: list[str]) -> list[_Segment]:
    """Lex the whole command once. Newline separates commands; quoted newlines stay.

    `#` only starts a comment at command position (handled in _unwrap), so `a#b; rm x`
    still sees `rm x`. Raises ValueError on unbalanced quotes.
    """
    import shlex

    lex = shlex.shlex(text, posix=True, punctuation_chars="();<>|&\n")
    lex.whitespace = " \t\r"
    lex.whitespace_split = True
    lex.commenters = ""
    queue = iter(bodies)
    segs: list[_Segment] = []
    words: list[str] = []
    targets: list[str] = []
    heredocs: list[str] = []
    want = ""  # "target" | "herestring" | "skip"
    for raw in lex:
        tok = raw.replace("\\", "/")
        if want:
            if want == "target":
                targets.append(tok)
            elif want == "herestring":
                heredocs.append(raw)
            want = ""
            continue
        if tok and set(tok) <= _OPS:
            if "(" in tok or ")" in tok:
                want = ""
            elif ">" in tok:
                want = "target"
                continue
            elif "<<<" in tok:
                want = "herestring"
                continue
            elif "<<" in tok:
                body = next(queue, None)
                if body is not None:
                    heredocs.append(body)
                want = "skip"  # delimiter word
                continue
            elif "<" in tok:
                want = "skip"  # input file
                continue
            segs.append(_Segment(words, targets, heredocs))
            words, targets, heredocs = [], [], []
            continue
        words.append(tok)
    segs.append(_Segment(words, targets, heredocs))
    return segs


def _unwrap(seg: _Segment) -> list[_Segment]:
    """Strip sudo/env/... and expand `bash -c "..."` / `eval ...` / `bash <<EOF` inline."""
    words = seg.words
    if words and words[0].startswith("#"):
        return [_Segment([], seg.targets)]  # comment line (redirects kept: conservative)
    pre: list[_Segment] = []  # `env -C dir cmd` runs cmd in dir: tracked like `cd dir`
    while words:
        if words[0] in _SHELL_KEYWORDS:  # `for ...; do rm x; done`, `{ rm x; }`, `! rm x`
            words = words[1:]
            continue
        head = Path(words[0]).name.lower()
        if head in _WRAPPERS:
            words = words[1:]
            while words and (words[0].startswith("-") or "=" in words[0]):
                flag = words[0]
                if head == "env" and flag in ("-C", "--chdir") and len(words) > 1:
                    pre.append(_Segment(["cd", words[1]], []))
                    words = words[1:]
                elif head == "env" and flag.startswith("--chdir="):
                    pre.append(_Segment(["cd", flag.split("=", 1)[1]], []))
                words = words[1:]
            continue
        if "=" in words[0] and not words[0].startswith("-"):  # VAR=x cmd
            words = words[1:]
            continue
        if _strip_exe(head) in _SHELLS:
            shell = _strip_exe(head)
            if _ps_encoded_index(shell, words) is not None:
                return [*pre, _Segment([_OPAQUE_CMD], seg.targets)]
            i = _inline_flag_index(shell, words)
            if i is not None:
                if shell in _POSIX_SHELLS and words[i + 1 : i + 2] == ["--"]:
                    i += 1  # `bash -c -- 'script'`
                rest = words[i + 1 :]
                if words[i].startswith("--") and "=" in words[i]:
                    rest = [words[i].split("=", 1)[1], *rest]  # `fish --command=CODE`
                inner = " ".join(rest)
                targets = list(seg.targets)
                if shell in ("pwsh", "powershell") and _CODE_WRITE_RE.search(inner):
                    # .NET / PHP-style write calls inside -Command (`[IO.File]::WriteAllText(
                    # 'src/a.ts', ...)`): their quoted literals are write targets.
                    targets += [m for m in _QUOTED_RE.findall(inner) if m not in (".", "./")]
                return [*pre, _Segment([], targets), *_segments(inner)]
            if seg.heredocs:  # `bash <<EOF` runs the body as a script
                out = [*pre, _Segment([], seg.targets)]
                for body in seg.heredocs:
                    out.extend(_segments(body))
                return out
        if head == "eval":
            return [*pre, _Segment([], seg.targets), *_segments(" ".join(words[1:]))]
        break
    return [*pre, _Segment(words, seg.targets, seg.heredocs)]


# A script the hook cannot read (PowerShell -EncodedCommand): denied gate on or off, and
# treated as a write of the repo root by every other check.
_OPAQUE_CMD = "\x00encoded-script"
_POSIX_SHELLS = frozenset({"sh", "bash", "zsh", "dash", "ksh", "fish"})


def _ps_name(word: str) -> str | None:
    """PowerShell parameter name (`-Com`, `--com`, `/Com` -> `com`), else None."""
    if len(word) < 2 or word[0] not in "-/":
        return None
    return word.lstrip("-/").lower() or None


def _ps_encoded_index(shell: str, words: list[str]) -> int | None:
    """Index of pwsh/powershell `-EncodedCommand` (any prefix, `-e`, `-ec`), else None.

    Stops at `-File` (`-f`, `-fi`, `-fil`): later words are the script's own arguments."""
    if shell not in ("pwsh", "powershell"):
        return None
    for i, word in enumerate(words[1:], 1):
        name = _ps_name(word)
        if name and "file".startswith(name):
            return None
        if name and (name == "ec" or "encodedcommand".startswith(name)):
            return i
    return None


def shell_runs_encoded_script(command: str) -> bool:
    """True when the command runs PowerShell `-EncodedCommand` (always denied)."""
    try:
        segs = _segments(command.strip())
    except ValueError:
        return False
    return any(seg.words[:1] == [_OPAQUE_CMD] for seg in segs)


def _inline_flag_index(shell: str, words: list[str]) -> int | None:
    """Index of the flag after which the rest of `words` is an inline script, else None.

    sh family: a short-flag cluster with `c` (`-c`, `-lc`, `-ec`; `-C` is noclobber).
    fish also: `-C` (init command), `--command[=]`, `--init-command[=]` and unique
    abbreviations (`--com`, `--ini`); for `--command=CODE` the index of that word.
    cmd: `/c`, `/k`. pwsh/powershell: `-c`, `-command`, `-CommandWithArgs`, `-cwa` or any
    prefix (`-com`).
    """
    for i, word in enumerate(words[1:], 1):
        if shell in _POSIX_SHELLS:
            if word.startswith("-") and not word.startswith("--") and "c" in word[1:]:
                return i
            if shell == "fish" and _fish_inline_flag(word):
                return i
        elif shell == "cmd":
            if word.lower() in ("/c", "/k"):
                return i
        else:
            name = _ps_name(word)
            if name and name.startswith("c") and (
                "command".startswith(name) or "commandwithargs".startswith(name)
                or name == "cwa"
            ):
                return i
    return None


def _fish_inline_flag(word: str) -> bool:
    if word.startswith("-") and not word.startswith("--"):
        return "C" in word[1:]
    name = word.split("=", 1)[0]
    return (len(name) >= 3 and "--command".startswith(name)) or (
        len(name) >= 5 and "--init-command".startswith(name)
    )


def _strip_exe(name: str) -> str:
    return name[:-4] if name.endswith(".exe") else name  # py3.8: no str.removesuffix


def _segments(command: str) -> list[_Segment]:
    """Split a shell command into simple commands. Raises ValueError on unbalanced quotes."""
    text = _WIN_SEP_RE.sub("/", command.replace("\\\n", " "))
    rest, bodies = _split_heredocs(text)
    out: list[_Segment] = []
    for seg in _lex(rest, bodies):
        out.extend(_unwrap(seg))
    if rest != text:
        # Also lex heredoc lines as commands, so a fake `<<X` inside quotes cannot hide them.
        try:
            extra = _lex(text, [])
        except ValueError:
            extra = []
        for seg in extra:
            out.extend(_unwrap(seg))
    return out


# Versioned / alternative interpreter names (`python3.12`, `pypy3`, `py -3`, `perl5.36`,
# `php8.2`) are judged as the plain interpreter.
_VERSIONED_RE = re.compile(r"^(python|pypy|py|node|ruby|perl|php)[\d.]*$")


def _norm_cmd(name: str) -> str:
    name = _strip_exe(name)
    m = _VERSIONED_RE.match(name)
    if not m:
        return name
    base = m.group(1)
    return "python" if base in ("pypy", "py") else base


def _cmd(words: list[str]) -> str:
    return _norm_cmd(Path(words[0]).name.lower()) if words else ""


def _non_flags(words: list[str]) -> list[str]:
    return [w for w in words[1:] if not w.startswith("-")]


def _git_sub_index(words: list[str]) -> int:
    """Index of the git subcommand, skipping global options (`-c k=v`, `-C dir`, ...)."""
    i = 1
    while i < len(words) and words[i].startswith("-"):
        if words[i] in _GIT_GLOBAL_WITH_VALUE:
            i += 1
        i += 1
    return i


_AWK_CMDS = frozenset({"awk", "gawk", "mawk", "nawk"})
_IN_PLACE_CMDS = frozenset({"sed", "perl", *_AWK_CMDS})
# perl switches whose argument is the rest of the cluster (`-Mstrict`, `-I.`, `-xdir`) ...
_PERL_REST_ARG = frozenset("eEMmIx")
# ... or, when the cluster ends there, the next word (`-e CODE`, `-I dir`). `-M`/`-x` never
# take the next word, and `-C`/`-d`/`-D`/`-l`/`-0` keep parsing switches (`-dpi`, `-C -pi`
# edit in place), so they are scanned through below.
_PERL_NEXT_WORD = frozenset("eEI")
_PERL_HEX = frozenset("0123456789xXabcdefABCDEF")  # `-0777pi`, `-l0pi`, `-0x1Fpi`
_PERL_UNICODE = frozenset("0123456789IOEioASDLa")  # `-CSD`, `-C7`
# Inline perl that may write or run hidden code even without a write API name (`open F,">"`,
# `$^I`, backticks, `&{"unl"."ink"}`, `->`, `CORE::`, `s//.../ee`, `eval`, module loads).
_PERL_UNSAFE_RE = re.compile(
    r"\b(?:open|sysopen|dbmopen|tie|eval|do|require|use|qx|syscall|pipe|fork|glob|goto)\b"
    r"|[`&]|->|::|\$\{|\$\^I|[/}#!|]\w*e\w*e"
    r"|(?m:^\s*#!)"  # perl applies switches from a `#!...perl -i` line inside `-e` code
)
# `<>` (-n/-p) opens file args with 2-arg open: `>f` truncates, `cmd|` runs a command.
_PERL_MAGIC_OPEN_RE = re.compile(r"^\s*[<>+|]|\|\s*$")


class _PerlArgs:
    """perl command line: `-i` anywhere in the switches, `-e`/`-E` code, other switches
    that load or pick code (`M m I x d D`), and whether a script file runs."""

    def __init__(self, words: list[str]) -> None:
        self.in_place = False
        self.code: list[str] = []
        self.switches: set[str] = set()
        self.script = False
        self.args: list[str] = []
        i = 1
        while i < len(words):
            w = words[i]
            i += 1
            if w == "--" or not w.startswith("-") or w == "-" or w.startswith("--"):
                self.script = not self.code  # first non-switch word is the script
                self.args = words[i:] if w == "--" else words[i - 1 :]
                return
            i = self._cluster(w[1:], words, i)

    def _cluster(self, cluster: str, words: list[str], i: int) -> int:
        j = 0
        while j < len(cluster):
            ch = cluster[j]
            j += 1
            if ch == "i":
                self.in_place = True
                return i  # the rest is the backup suffix (`-i.bak`)
            if ch == "F":
                return i  # the rest is the split pattern (`-Fe`), never the next word
            if ch in "0lC":  # optional value, then more switches (`-0pi`, `-lpi`, `-CSpi`)
                allowed = _PERL_UNICODE if ch == "C" else _PERL_HEX
                while j < len(cluster) and cluster[j] in allowed:
                    j += 1
                continue
            if ch in _PERL_REST_ARG:
                value = cluster[j:]
                if not value and ch in _PERL_NEXT_WORD and i < len(words):
                    value = words[i]
                    i += 1
                if ch in "eE":
                    self.code.append(value)
                else:
                    self.switches.add(ch)
                return i
            if ch in "dD":
                self.switches.add(ch)
        return i

    def reads_only(self) -> bool:
        """Inline `-e` code with no `-i`, no script file, no module/debugger switches and
        nothing in the code that can write (`perl -ne print f`, `perl -pe s/a/b/ f`)."""
        if self.in_place or self.script or not self.code or self.switches:
            return False
        if any(_PERL_MAGIC_OPEN_RE.search(a) for a in self.args):
            return False
        return not any(_CODE_WRITE_RE.search(c) or _PERL_UNSAFE_RE.search(c) for c in self.code)


def _edits_in_place(cmd: str, words: list[str]) -> bool:
    """sed -i/-I/--in-place (any cluster: `-Ei`, `-i.bak`, `--in`), perl -i (`-0pi`,
    `-i.bak`, `-C -pi`), awk/gawk/mawk/nawk `-i inplace` / `--include=inplace` (any
    abbreviation from `--inc`, or a path such as `/usr/share/awk/inplace.awk`).
    `words[0]` is the command."""
    rest = words[1:]
    if cmd == "sed":
        return any(
            w.startswith("--i")  # `--in-place` or any GNU abbreviation (`--in`, `--i=.b`)
            or (w.startswith("-") and not w.startswith("--") and set("iI") & set(w[1:]))
            for w in rest
        )
    if cmd == "perl":
        return _PerlArgs(words).in_place
    if cmd in _AWK_CMDS:
        for j, w in enumerate(rest):
            nxt = rest[j + 1] if j + 1 < len(rest) else ""
            name, eq, value = w.partition("=")
            if w == "-i" or (len(name) >= 3 and "--include".startswith(name)):
                value = value if eq else nxt  # `--inc=inplace`, `-i /usr/share/awk/inplace.awk`
            elif w.startswith("-i") and not w.startswith("--"):
                value = w[2:]  # `-iinplace`
            else:
                continue
            if "inplace" in value:
                return True
    return False


def _is_read_only(words: list[str]) -> bool:
    cmd = _cmd(words)
    if cmd == "git":
        sub = next((w for w in words[1:] if not w.startswith("-")), "")
        return sub in _GIT_READ
    if cmd in _IN_PLACE_CMDS and _edits_in_place(cmd, words):
        return False
    return cmd in _READ_ONLY


def _mentions_gate(text: str) -> bool:
    folded = text.replace("\\", "/").casefold()
    return "gate.json" in folded or MIRROR_NAME in folded  # gate.json and its mirror


def shell_mutates_gate(command: str) -> bool:
    """True when shell may rewrite gate.json / its mirror or disable the git hook.

    Always blocked (gate on or off), except via the gate CLI. Each simple command is
    checked separately, so `gate.sh status; echo {} > gate.json` is caught. Commands
    that mention gate.json are denied unless they only read it.
    """
    c = command.strip()
    if not c:
        return False
    try:
        segs = _segments(c)
    except ValueError:
        return _mentions_gate(c)  # unparseable: be conservative
    for seg in segs:
        if any(_mentions_gate(t) for t in seg.targets):
            return True
        words = seg.words
        if not words:
            continue
        if words[0] == _OPAQUE_CMD:
            return True
        joined = " ".join(words)
        if (
            _cmd(words) == "git"
            and any("hookspath" in w.lower() for w in words)
            and _git_config_writes(words)
        ):
            return True  # reads (`--get`, `get`, bare key) are fine
        if not _mentions_gate(joined):
            continue
        if shell_uses_gate_cli(joined):
            continue
        if _is_read_only(words):
            continue
        return True
    return False


# git subcommands that create commits (or move branch refs), with the flags that make a
# run create none. An empty set: always counts.
_GIT_COMMIT_SUBS: "dict[str, frozenset[str]]" = {
    "commit": frozenset(),
    "commit-tree": frozenset(),
    "update-ref": frozenset(),
    "merge": frozenset({"--ff-only", "--abort", "--quit"}),
    "pull": frozenset({"--ff-only"}),
    "cherry-pick": frozenset({"-n", "--no-commit", "--abort", "--quit"}),
    "revert": frozenset({"-n", "--no-commit", "--abort", "--quit"}),
    "rebase": frozenset({"--abort", "--quit"}),
    "am": frozenset({"--abort", "--quit"}),
}
# Builtins never resolve as aliases; any other subcommand is looked up as `alias.<name>`.
_GIT_BUILTINS = frozenset(
    """add am annotate apply archive bisect blame branch bundle cat-file check-attr
    check-ignore check-mailmap check-ref-format checkout checkout-index cherry cherry-pick
    citool clean clone column commit commit-graph commit-tree config count-objects
    credential daemon describe diff diff-files diff-index diff-tree difftool fast-export
    fast-import fetch fetch-pack filter-branch fmt-merge-msg for-each-ref for-each-repo
    format-patch fsck gc grep gui hash-object help hook index-pack init init-db
    interpret-trailers log ls-files ls-remote ls-tree mailinfo mailsplit maintenance merge
    merge-base merge-file merge-index merge-tree mergetool mktag mktree multi-pack-index mv
    name-rev notes pack-objects pack-refs patch-id prune pull push range-diff read-tree
    rebase reflog remote repack replace rerere reset restore rev-list rev-parse revert rm
    send-email shortlog show show-branch show-ref sparse-checkout stage stash status
    submodule switch symbolic-ref tag update-index update-ref var verify-commit verify-pack
    verify-tag version whatchanged worktree write-tree""".split()
)
_GIT_ALIAS_NAME_RE = re.compile(r"[A-Za-z0-9][\w.-]*")


def _git_alias(root: Path | None, name: str) -> str | None:
    """`git config --get alias.<name>` in the repo (read-only), or None."""
    if not _GIT_ALIAS_NAME_RE.fullmatch(name):
        return None
    env = {k: v for k, v in os.environ.items() if k not in _GIT_ENV_DROP}
    try:
        proc = subprocess.run(
            ["git", "config", "--get", "alias." + name],
            cwd=str(root or find_repo_root()),
            capture_output=True,
            text=True,
            env=env,
            timeout=5,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    value = proc.stdout.strip()
    return value if proc.returncode == 0 and value else None


def _git_creates_commit(words: list[str], root: Path | None, depth: int = 0) -> bool:
    i = _git_sub_index(words)
    if any("alias." in w.lower() for w in words[1:i]):
        return True  # `git -c alias.c=commit c`, `--config-env=alias.c=VAR`
    if i >= len(words):
        return False
    sub, rest = words[i], words[i + 1 :]
    if sub in _GIT_COMMIT_SUBS:
        return not _GIT_COMMIT_SUBS[sub] & set(rest)
    if sub in _GIT_BUILTINS or depth >= 5:
        return False
    alias = _git_alias(root, sub)
    if alias is None:
        return False  # not an alias (or git unavailable): unknown command, as before
    if alias.startswith("!"):
        return True  # shell alias: may run anything
    try:
        alias_words = shlex.split(alias)
    except ValueError:
        return True
    return _git_creates_commit(["git", *alias_words, *rest], root, depth + 1)


def shell_is_git_commit(command: str, root: Path | None = None) -> bool:
    """True when any simple command (incl. `bash -c`, `git -c k=v commit`) creates a git
    commit: commit, merge, pull, cherry-pick, revert, rebase, am (each unless a no-commit
    flag such as `--ff-only` / `-n` / `--abort`), commit-tree, update-ref, a `-c alias.*`
    on the command line, or an alias (looked up in `root`'s git config) that resolves to
    one of these or to a shell command (`!...`)."""
    try:
        segs = _segments(command)
    except ValueError:
        return bool(re.search(
            r"\bgit\b.*\b(?:commit|merge|pull|cherry-pick|revert|rebase|am|update-ref)\b",
            command,
        ))
    return any(_cmd(seg.words) == "git" and _git_creates_commit(seg.words, root) for seg in segs)


# Write/delete/exec APIs in inline code (Python, Node, Ruby, Perl, ...). Code without one
# (e.g. `os.listdir('scripts')`, `open('.git/config').read()`) only reads.
_CODE_WRITE_RE = re.compile(
    # `{0,1000}` (not `*`): unbounded, `open(open(open(...` backtracks quadratically.
    r"\bopen\w*\s*\([^)]{0,1000},\s*(?:mode\s*=\s*|flags\s*:\s*)?['\"][rbtU]*[wax+]"
    r"|\.open\s*\(\s*(?:mode\s*=\s*)?['\"][rbt]*[wax+]"
    r"|\bO_(?:WRONLY|RDWR|CREAT|TRUNC|APPEND)\b"
    r"|\b(?:write\w*|append\w*|remove\w*|unlink\w*|rmtree|rmdir\w*|rm(?:Sync|_\w+)?"
    r"|rename\w*|replace|truncate\w*|chmod\w*|chown\w*|lchown|symlink\w*|link\w*"
    r"|copy\w*|cp(?:Sync|_\w+)?|move|mv|mkdir\w*|makedirs|touch|delete|utime\w*"
    r"|system|popen|Popen|exec\w*|spawn\w*|run|call|check_call|check_output"
    r"|getoutput|getstatusoutput)\b"
    # .NET File APIs, PowerShell cmdlets, PHP: `[IO.File]::WriteAllText(...)`, `Out-File`.
    r"|\b(?:WriteAll\w*|AppendAll\w*|file_put_contents)\b"
    r"|(?i:\b(?:set-content|add-content|out-file)\b)"
)


def _code_strings(seg: _Segment) -> list[str]:
    """Quoted literals in interpreter inline code (`-c`/`-e`) or a heredoc fed to it.

    Only code that calls a write/delete/exec API counts; read-only code yields nothing.
    """
    words = seg.words
    cmd = _cmd(words)
    if cmd not in _INTERPRETERS:
        return []
    parts = list(seg.heredocs)
    if any(f in words for f in ("-c", "-e", "--eval")) or _inline_code_flag(cmd, words):
        parts.append(" ".join(words[1:]))
    parts = [part.replace("\\", "/") for part in parts]
    return [m for part in parts if _CODE_WRITE_RE.search(part) for m in _QUOTED_RE.findall(part)]


def _short_cluster_has(word: str, letters: str, stop: str = "") -> bool:
    """`word` is a short-flag cluster (`-Ic`) with one of `letters` before any of `stop`."""
    if not word.startswith("-") or word.startswith("--"):
        return False
    for ch in word[1:]:
        if ch in letters:
            return True
        if ch in stop:
            return False
    return False


def _inline_code_flag(cmd: str, words: list[str]) -> bool:
    """Interpreter flag that runs code from the command line: python `-c` in a cluster
    (`-Ic`, `-c"..."`), node/bun `-e`/`-p`/`--eval[=]`/`--print[=]`, ruby `-e`, perl
    `-e`/`-E` (`-pe`, `-ne`), php `-r`, `deno eval`."""
    rest = words[1:]
    if cmd in ("python", "python3"):
        return any(_short_cluster_has(w, "c", stop="mWX") for w in rest)
    if cmd in ("node", "bun"):
        return any(
            _short_cluster_has(w, "ep", stop="r")
            or w.split("=", 1)[0] in ("--eval", "--print")
            for w in rest
        )
    if cmd == "ruby":
        return any(_short_cluster_has(w, "e", stop="IrCEFx") for w in rest)
    if cmd == "perl":
        return bool(_PerlArgs(words).code)
    if cmd == "php":
        return any(_short_cluster_has(w, "r") for w in rest)
    if cmd == "deno":
        return next((w for w in rest if not w.startswith("-")), "") == "eval"
    return False


def _dest_is_cwd(path: str) -> bool:
    return path.replace("\\", "/").rstrip("/") in (".", "")


def _into_cwd(sources: list[str]) -> list[str]:
    """`cp a/x .` writes `./x`: map each source to its basename in the cwd."""
    return ["./" + (Path(s.rstrip("/")).name or s) for s in sources]


class _DirWrite(str):
    """A directory a command writes into under names the command line does not show
    (archive members, `cp -R src/. dir`, `find dir -delete`), or a link target (after
    `ln -s scripts s`, writes through `s` land in `scripts`). The directory itself is the
    candidate, so a protected directory or ancestor (`.git`, `.cursor`, `scripts`) hits.

    `contents`: when the directory is the repo root, the root itself is not checked (it
    is an ancestor of everything, so every `cp -R tmpl/. .` would be denied). Instead the
    top-level entries of these source directories are checked (`cp -R /tmp/f/. .` with a
    `/tmp/f/scripts`). None means the names cannot be known (archive, link, find): see
    _targets_in for what the callers do then.
    """

    contents: "tuple[str, ...] | None" = None


def _dir_write(path: str, contents: "tuple[str, ...] | None" = None) -> _DirWrite:
    out = _DirWrite(path)
    out.contents = contents
    return out


def _short_flags(words: list[str]) -> str:
    return "".join(w[1:] for w in words[1:] if w.startswith("-") and not w.startswith("--"))


def _copies_tree(cmd: str, words: list[str]) -> bool:
    """cp/scp -R/-r/-a, rsync (any mode), ditto (always copies directory contents)."""
    if cmd in ("rsync", "ditto"):
        return True
    if cmd not in ("cp", "scp"):
        return False
    longs = {w.split("=", 1)[0] for w in words[1:] if w.startswith("--")}
    return bool(set("Rra") & set(_short_flags(words))) or bool(
        longs & {"--recursive", "--archive"}
    )


def _is_contents_src(path: str) -> bool:
    """`src/`, `src/.`, `.`: the directory's entries are copied, not the directory."""
    text = path.replace("\\", "/")
    return text in (".", "./") or text.endswith(("/", "/."))


def _target_dir(words: list[str]) -> str | None:
    """GNU `-t DIR` / `--target-directory=DIR` (cp, mv, ln, install)."""
    for i, w in enumerate(words[1:], 1):
        if w.startswith("--target-directory="):
            return w.split("=", 1)[1]
        if w in ("-t", "--target-directory") and i + 1 < len(words):
            return words[i + 1]
        if w.startswith("-t") and not w.startswith("--") and len(w) > 2:
            return w[2:]
    return None


def _link_targets(cmd: str, words: list[str], sources: list[str], dest: str) -> list[str]:
    """`ln [-s] TARGET... LINK` (and `cp -s`/`cp -l`): the link targets. A relative symlink
    target resolves from the link's directory, so it is also joined to that (both the
    dest's parent and the dest itself, when the dest is a directory)."""
    if cmd == "cp":
        longs = {w for w in words[1:] if w.startswith("--")}
        if not (set("sl") & set(_short_flags(words)) or longs & {"--link", "--symbolic-link"}):
            return []
    out: list[str] = []
    base = dest.replace("\\", "/").rstrip("/")
    for src in sources:
        out.append(_dir_write(src))
        if base and not os.path.isabs(_expand_home(src)):
            parent = os.path.dirname(base)
            if parent:
                out.append(_dir_write(os.path.join(parent, src)))
            out.append(_dir_write(os.path.join(base, src)))
    return out


def _tar_extract_dirs(words: list[str]) -> list[str] | None:
    """tar/bsdtar/gtar `-x`/`x`/`--extract`/`--get`: the `-C`/`--directory` values (or `.`);
    None when the command does not extract."""
    first = words[1] if len(words) > 1 else ""
    extracting = (
        (first and not first.startswith("-") and "x" in first)
        or "x" in _short_flags(words)
        or any(w in ("--extract", "--get") for w in words[1:])
    )
    if not extracting:
        return None
    dirs: list[str] = []
    for i, w in enumerate(words[1:], 1):
        if w in ("-C", "--directory", "--cd") and i + 1 < len(words):
            dirs.append(words[i + 1])
        elif w.startswith(("--directory=", "--cd=")):
            dirs.append(w.split("=", 1)[1])
        elif w.startswith("-C") and len(w) > 2:
            dirs.append(w[2:])
    return dirs or ["."]


def _unzip_extract_dirs(words: list[str]) -> list[str] | None:
    """unzip: the `-d` value (or `.`); None for list/test/pipe modes (`-l`, `-t`, `-p`, ...)."""
    flags = set(_short_flags([w for w in words if not w.startswith("-d")]))  # `-d.git`
    if flags & set("lptvzZc"):
        return None
    for i, w in enumerate(words[1:], 1):
        if w == "-d" and i + 1 < len(words):
            return [words[i + 1]]
        if w.startswith("-d") and len(w) > 2:
            return [w[2:]]
    return ["."]


def _cpio_extract_dirs(words: list[str]) -> list[str] | None:
    """cpio -i / --extract (into `-D`/`--directory` or `.`), cpio -p DEST (pass-through)."""
    flags = _short_flags(words)
    longs = [w for w in words[1:] if w.startswith("--")]
    dirs: list[str] = []
    for i, w in enumerate(words[1:], 1):
        if w in ("-D", "--directory") and i + 1 < len(words):
            dirs.append(words[i + 1])
        elif w.startswith("--directory="):
            dirs.append(w.split("=", 1)[1])
    if "p" in flags or "--pass-through" in longs:
        args = _non_flags(words)
        return dirs + args[-1:] or ["."]
    if "i" in flags or "--extract" in longs:
        return dirs or ["."]
    return None


_FIND_EXEC_ACTIONS = {"-exec", "-execdir", "-ok", "-okdir"}
_FIND_WRITE_ACTIONS = {"-delete", *_FIND_EXEC_ACTIONS}
_FIND_FILE_ACTIONS = {"-fprint", "-fprint0", "-fprintf", "-fls"}
# Commands treated as writers when run by find -exec / xargs / parallel, or next to `$(...)`.
_WRITER_CMDS = {
    "cp", "mv", "rm", "ln", "install", "rsync", "ditto", "scp", "tar", "bsdtar", "gtar",
    "unzip", "cpio", "tee", "dd", "truncate", "touch", "mkdir", "rmdir", "chmod", "chown",
    "chgrp", "unlink", "shred", "eval", *_SHELLS, *_INTERPRETERS,
}
_PIECE_SPLIT_RE = re.compile(r"[;&|\n]")


def _bare_cmd(token: str) -> str:
    return _norm_cmd(token.strip("'\"\\").replace("\\", "/").rsplit("/", 1)[-1].lower())


def _runs_writer_after(text: str, triggers: "set[str] | frozenset[str]") -> bool:
    """A trigger word (`-exec`, `xargs`, `parallel`) followed, in the same simple command
    (split on `; & | newline`, quotes ignored), by a writer, a shell, or `sed|perl -i`.

    Plain text, not the lexer: `sh -c 'cp a b'` and `\\;` are judged by their words.
    """
    for piece in _PIECE_SPLIT_RE.split(text):
        tokens = piece.split()
        start = next((i for i, t in enumerate(tokens) if _bare_cmd(t) in triggers), None)
        if start is None:
            continue
        rest = [_bare_cmd(t) for t in tokens[start + 1 :]]
        if any(t in _WRITER_CMDS for t in rest):
            return True
        words = [t.strip("'\"") for t in tokens[start + 1 :]]
        if any(t in _IN_PLACE_CMDS and _edits_in_place(t, words[j:]) for j, t in enumerate(rest)):
            return True
    return False


def _find_writes(words: list[str]) -> list[str]:
    """`find ROOT... -delete|-exec|-execdir|-ok`: the search roots (`.` when none), and the
    files of `-fprint`/`-fls`. Read-only `find` yields nothing."""
    i = 1
    while i < len(words) and words[i].startswith("-") and words[i] not in _FIND_WRITE_ACTIONS:
        if words[i] in ("-H", "-L", "-P", "-E", "-X", "-d", "-s", "-x") or words[i].startswith("-O"):
            i += 1
        elif words[i] in ("-D", "-f") and i + 1 < len(words):
            if words[i] == "-f":  # BSD `find -f path`
                break
            i += 2
        else:
            break
    roots: list[str] = []
    if i < len(words) and words[i] == "-f":
        i += 1
    while i < len(words) and not words[i].startswith(("-", "(", "!", ")", ",")):
        roots.append(words[i])
        i += 1
    expr = words[i:]
    out: list[str] = []
    # `-exec grep ...` only reads; `-delete` and `-exec rm|cp|sh ...` write under the roots.
    if "-delete" in expr or _runs_writer_after(" ".join(expr), _FIND_EXEC_ACTIONS):
        out.extend(_dir_write(r) for r in roots or ["."])
    for j, w in enumerate(expr[:-1]):
        if w in _FIND_FILE_ACTIONS:
            out.append(expr[j + 1])
    return out


# PowerShell cmdlets that write/delete/move files, plus aliases that are not POSIX commands
# (`rm`/`cp`/`mv` are handled as POSIX: their non-flag args are already candidates).
_PS_WRITE_CMDS = {
    "set-content", "add-content", "clear-content", "out-file", "tee-object", "new-item",
    "remove-item", "copy-item", "move-item", "rename-item", "set-item",
    "sc", "ac", "clc", "ni", "ri", "del", "erase", "rd", "cpi", "copy", "mi", "move",
    "rni", "ren",
}
_PS_PATH_PARAMS = ("path", "literalpath", "destination", "filepath", "newname", "pspath")
# Parameters whose value is content, not a path. Matched only by a >= 3 letter prefix that
# is not also a prefix of a path parameter; anything else counts as a path (conservative).
_PS_VALUE_PARAMS = ("value", "inputobject", "encoding", "itemtype", "type", "stream",
                    "delimiter", "target", "credential", "filter", "include", "exclude")


def _ps_param(key: str, names: tuple[str, ...]) -> bool:
    return any(n.startswith(key) for n in names)


def _ps_path_args(words: list[str]) -> list[str]:
    """`-Path`/`-LiteralPath`/`-Destination`/`-FilePath`/`-NewName` values, positional args,
    and `<path>/<name>` for `New-Item -Name`. Switches (`-Force`) take no value."""
    paths: list[str] = []
    names: list[str] = []
    i = 1
    while i < len(words):
        word = words[i]
        i += 1
        if not word.startswith("-") or len(word) < 2:
            paths.append(word)
            continue
        key, sep, value = word[1:].partition(":")
        key = key.lower()
        is_path = _ps_param(key, _PS_PATH_PARAMS)
        is_name = key in ("n", "na", "nam", "name")
        is_value = len(key) >= 3 and not is_path and _ps_param(key, _PS_VALUE_PARAMS)
        if not (is_path or is_name or is_value):
            continue  # switch
        if not sep:
            if i >= len(words):
                break
            value = words[i]
            i += 1
        if is_path:
            paths.append(value)
        elif is_name:
            names.append(value)
    joined = [f"{p.rstrip('/')}/{n}" for p in paths or ["."] for n in names]
    return paths + joined


# Commands whose output file is an option value: (short letter, long names).
_OUTPUT_OPTS = {
    "curl": ("o", ("--output",)),
    "wget": ("O", ("--output-document",)),
    "sort": ("o", ("--output",)),
}


def _opt_values(words: list[str], short: str, longs: "tuple[str, ...]") -> list[str]:
    """Values of `-o F`, `-oF`, `-sSo F`, `--output F`, `--output=F`."""
    out: list[str] = []
    for i, w in enumerate(words[1:], 1):
        nxt = words[i + 1] if i + 1 < len(words) else ""
        if w.startswith("--"):
            name, eq, value = w.partition("=")
            if name in longs:
                out.append(value if eq else nxt)
        elif w.startswith("-") and short in w[1:]:
            out.append(w[w.index(short, 1) + 1 :] or nxt)
    return [v for v in out if v]


def _git_short_has(rest: list[str], letter: str) -> bool:
    return any(a.startswith("-") and not a.startswith("--") and letter in a[1:] for a in rest)


def _write_candidates(seg: _Segment) -> list[str]:
    """Paths a simple command may write, delete, move, or chmod."""
    candidates = list(seg.targets)
    words = seg.words
    cmd = _cmd(words)
    if cmd == _OPAQUE_CMD:
        return [*candidates, _dir_write(".")]
    args = _non_flags(words)
    tdir = _target_dir(words) if cmd in ("cp", "mv", "ln", "install") else None
    if cmd in _WRITE_LAST_ARG and args:
        if tdir is not None:  # `cp -t DIR src...`: DIR is not the last arg
            dest, sources = tdir, [a for a in args if a != tdir]
        else:
            dest, sources = args[-1], args[:-1]
        if sources and _dest_is_cwd(dest):
            candidates.extend(_into_cwd(sources))
        else:
            candidates.append(dest)
        links = _link_targets(cmd, words, sources, dest) if cmd in ("ln", "cp") else []
        candidates.extend(links)
        if sources and not links and _copies_tree(cmd, words):
            # `cd .git && cp -R /tmp/f/. .`: the entries of f land in the cwd, not `./f`.
            contents = tuple(s for s in sources if cmd == "ditto" or _is_contents_src(s))
            candidates.append(_dir_write(dest, contents))
    elif cmd == "mv" and len(args) > 1 and _dest_is_cwd(args[-1]) and tdir is None:
        candidates.extend(args[:-1] + _into_cwd(args[:-1]))
    elif cmd in _WRITE_ALL_ARGS:
        candidates.extend(args)
        if tdir is not None:
            candidates.append(tdir)
    elif cmd in ("tar", "bsdtar", "gtar", "unzip", "cpio"):
        parse = {"unzip": _unzip_extract_dirs, "cpio": _cpio_extract_dirs}.get(
            cmd, _tar_extract_dirs
        )
        candidates.extend(_dir_write(d) for d in parse(words) or [])
    elif cmd == "find":
        candidates.extend(_find_writes(words))
    elif cmd in _PS_WRITE_CMDS:
        candidates.extend(_ps_path_args(words))
    elif cmd == "perl" and not _PerlArgs(words).reads_only():
        candidates.extend(args)  # any perl script may write its args (`unlink @ARGV`)
        for a in args:  # <> 2-arg open: `>f` / `+<f` write f; `cmd|` / `|cmd` run a shell
            if a.strip().startswith("|") or a.strip().endswith("|"):
                candidates.append(_dir_write("."))
            elif _PERL_MAGIC_OPEN_RE.search(a):
                candidates.append(a.strip().lstrip("<>+&= \t"))
    elif cmd in _IN_PLACE_CMDS and _edits_in_place(cmd, words):
        candidates.extend(args)
    elif cmd == "dd":
        candidates.extend(a[3:] for a in args if a.startswith("of="))
    elif cmd in _OUTPUT_OPTS:
        candidates.extend(_opt_values(words, *_OUTPUT_OPTS[cmd]))
    elif cmd == "git":
        i = _git_sub_index(words)
        sub, rest = (words[i], words[i + 1 :]) if i < len(words) else ("", [])
        index_only = (
            sub == "restore"
            and ("--staged" in rest or _git_short_has(rest, "S"))
            and not ("--worktree" in rest or _git_short_has(rest, "W"))
        ) or (sub == "rm" and "--cached" in rest)
        if sub in ("checkout", "restore", "rm", "mv", "clean") and not index_only:
            candidates.extend(w for w in rest if not w.startswith("-"))
    candidates.extend(_code_strings(seg))
    return candidates


# --- Tools that write files the command line does not name (patches, formatters,
# scaffolders). They count as code writes wherever they run: allowed only when code
# writing is (implement, or verify before approve-verify).

_RUNNERS = frozenset({"npx", "bunx", "pnpx", "uvx"})
_RUNNER_SUBS = frozenset({"exec", "dlx", "x", "run"})
_PKG_MANAGERS = frozenset({"npm", "pnpm", "yarn", "bun"})
_GIT_APPLY_READ = frozenset({"--check", "--stat", "--numstat", "--summary"})


def _first_arg(words: list[str], start: int = 1) -> int:
    return next((j for j in range(start, len(words)) if not words[j].startswith("-")), len(words))


def _runner_inner(words: list[str]) -> list[str] | None:
    """Words of the tool a package runner starts: `npx|bunx|pnpx|uvx X`, `npm exec|x X`,
    `pnpm|yarn exec|dlx X`, `bun x|run X`, `uv|poetry|pipx run X`, `yarn|pnpm X`."""
    cmd = _cmd(words)
    if cmd in _RUNNERS:
        start = 1
    elif cmd in (*_PKG_MANAGERS, "uv", "poetry", "pipx"):
        i = _first_arg(words)
        if i < len(words) and words[i] in _RUNNER_SUBS:
            start = i + 1
        elif cmd in ("pnpm", "yarn"):
            start = i  # `yarn prettier --write .` runs the bin
        else:
            return None
    else:
        return None
    j = _first_arg(words, start)
    if j >= len(words):
        return None
    name = words[j]  # `prettier@3`, `@biomejs/biome@1`: drop the version
    name = "@" + name[1:].split("@", 1)[0] if name.startswith("@") else name.split("@", 1)[0]
    return [name, *words[j + 1 :]]


def _formatter_writes(words: list[str]) -> bool:
    cmd = _cmd(words)
    rest = words[1:]
    i = _first_arg(words)
    sub = words[i] if i < len(words) else ""
    if cmd == "prettier":
        return "--write" in rest or "-w" in rest
    if cmd == "eslint":
        return "--fix" in rest
    if cmd == "black":
        return not set(rest) & {"--check", "--diff", "--version", "--help", "-h"}
    if cmd == "ruff":
        if "--diff" in rest:
            return False
        return "--check" not in rest if sub == "format" else "--fix" in rest
    if cmd == "gofmt":
        return "-w" in rest
    if cmd in ("cargo", "go") and sub == "fmt":
        return "--check" not in rest
    return False


def _scaffolds(words: list[str]) -> bool:
    cmd = _cmd(words)
    i = _first_arg(words)
    sub = words[i] if i < len(words) else ""
    if cmd in _PKG_MANAGERS and sub in ("create", "init"):
        return True
    if cmd == "cargo" and sub in ("new", "init"):
        return True
    return cmd in ("django-admin", "django-admin.py") and sub in ("startproject", "startapp")


def _tool_writes_code(words: list[str]) -> str | None:
    """Label of a patch / formatter / scaffolder run that writes files, else None.

    `git apply` (not --check/--stat/--numstat/--summary), `patch` (not --dry-run),
    prettier --write, eslint --fix, black, ruff --fix / ruff format, gofmt -w, cargo|go
    fmt (each without --check/--diff), npm|pnpm|yarn|bun create|init, `npx create-*`,
    cargo new|init, django-admin startproject|startapp; also via npx / pnpm exec / yarn /
    bunx / uv run / poetry run.
    """
    cmd = _cmd(words)
    if cmd == "git":
        i = _git_sub_index(words)
        rest = words[i + 1 :]
        if words[i : i + 1] == ["apply"] and ("--apply" in rest or not _GIT_APPLY_READ & set(rest)):
            return "git apply (writes the files named in the patch)"
        return None
    if cmd == "patch" and "--dry-run" not in words[1:]:
        return "patch (writes the files named in the patch)"
    for _ in range(3):  # `pnpm exec npx prettier --write`
        if _scaffolds(words):
            return f"{_cmd(words)} scaffolder (creates project files)"
        if _formatter_writes(words):
            return f"{_cmd(words)} formatter in write mode"
        inner = _runner_inner(words)
        if not inner:
            return None
        if Path(inner[0]).name.lower().startswith("create-"):
            return f"{inner[0]} scaffolder (creates project files)"
        words = inner
    return None


_CODE_PATH_RE = re.compile(
    r"(?:^|[\s'\"=:;&|()<>`])(?:\./)?((?:\.claude/worktrees/[^/\s'\";&|()<>`]+/)?(?:"
    + "|".join(re.escape(p) for p in CODE_PREFIXES)
    + r")[^\s'\";&|()<>`]*)"
)


# --- Working directory of each simple command (payload `cwd` + `cd`/`pushd`/`git -C`) ---

_CD_CMDS = {"cd", "chdir", "pushd", "set-location", "sl", "push-location"}
_MAX_DIRS = 16  # beyond this the directory counts as unknown (conservative)
_UNKNOWN_DIR_CHARS = set("$`*?[{")


def _cd_target(words: list[str]) -> str | None:
    """Directory a `cd`-like command moves to (home when none), or None when unknown."""
    args: list[str] = []
    i = 1
    while i < len(words):
        word = words[i]
        i += 1
        low = word.lower()
        if low in ("-path", "-literalpath", "-lp") and i < len(words):
            args.append(words[i])
            i += 1
        elif low.startswith(("-path:", "-literalpath:")):
            args.append(word.split(":", 1)[1])
        elif low in ("-l", "-p", "-e", "-@", "/d", "--"):
            continue
        else:
            args.append(word)
    if not args:
        return os.path.expanduser("~")
    if len(args) != 1:
        return None  # `cd a b` (zsh substitution), `pushd +1 x`, ...
    target = _expand_home(args[0])
    if target.startswith(("-", "+", "~")) or _UNKNOWN_DIR_CHARS & set(target):
        return None  # `cd -`, `pushd +1`, `cd ~user`, `cd "$X"`, `cd $(...)`, globs
    return target


def _git_c_dirs(words: list[str]) -> list[str] | None:
    """`git -C a -C b ...` -> ["a", "b"] (cumulative); None when a value is unknown."""
    out: list[str] = []
    i = 1
    while i < len(words) and words[i].startswith("-"):
        if words[i] == "-C" and i + 1 < len(words):
            target = _expand_home(words[i + 1])
            if target.startswith("~") or _UNKNOWN_DIR_CHARS & set(target):
                return None
            out.append(target)
        if words[i] in _GIT_GLOBAL_WITH_VALUE:
            i += 1
        i += 1
    return out


def _join_dir(base: str, target: str) -> str:
    return os.path.normpath(os.path.join(base, target))


def _walk_dirs(
    segs: list[_Segment], root: Path, cwd: str | None
) -> "list[tuple[_Segment, list[str], bool]]":
    """(segment, directories it may run in, unknown) in order.

    Directories are a growing set: the repo root, the payload `cwd`, and every `cd`
    target seen so far (relative targets joined to each known one). A set, not a single
    current dir, so subshells `(cd x)`, `popd`, and `bash -c` boundaries cannot hide the
    real directory. `unknown` turns on after `cd "$X"`, `cd -`, `cd $(...)`, `CDPATH`, or
    when the set grows past _MAX_DIRS: the shell could then be anywhere.
    """
    root_s = os.path.realpath(str(root))
    dirs = [root_s]
    if cwd and os.path.isabs(cwd):
        start = os.path.normpath(cwd)
        if os.path.realpath(start) != root_s:
            dirs.append(start)
    unknown = False
    out = []
    for seg in segs:
        words = seg.words
        cmd = _cmd(words)
        if any(w.upper().startswith("CDPATH") for w in words):
            unknown = True  # `cd name` may then resolve through CDPATH
        seg_dirs, seg_unknown = list(dirs), unknown
        if cmd == "git":
            c_dirs = _git_c_dirs(words)
            if c_dirs is None:
                seg_unknown = True
            else:
                for c in c_dirs:
                    seg_dirs = list(dict.fromkeys([*seg_dirs, *(_join_dir(d, c) for d in seg_dirs)]))
        out.append((seg, seg_dirs, seg_unknown))
        if cmd in _CD_CMDS:
            target = _cd_target(words)
            if target is None:
                unknown = True
            elif os.path.isabs(target) or re.match(r"[A-Za-z]:/", target):
                dirs = list(dict.fromkeys([*dirs, os.path.normpath(target)]))
            else:
                dirs = list(dict.fromkeys([*dirs, *(_join_dir(d, target) for d in dirs)]))
            if len(dirs) > _MAX_DIRS:
                # Keep the root and the newest targets: the shell is most likely in the
                # last `cd` (unknown also turns on, for everything that was dropped).
                dirs, unknown = [dirs[0], *dirs[-(_MAX_DIRS - 1) :]], True
    return out


def _in_dir(path: str, directory: str, root_s: str) -> str:
    """`path` as the shell resolves it in `directory` (relative paths stay relative at root)."""
    text = _expand_home(path)
    if os.path.isabs(text) or re.match(r"[A-Za-z]:/", text):
        return text  # `$HOME/...`, `~/...`, `/abs`: the same in every directory
    if directory == root_s or not text:
        return path
    return os.path.join(directory, text)


def _is_fd_target(path: str) -> bool:
    return path.isdigit() or path in ("-", "/dev/null")


_LIST_MAX = 1000


def _abs_in(path: str, root_s: str) -> str:
    text = _expand_home(path)
    return os.path.normpath(text if os.path.isabs(text) else os.path.join(root_s, text))


def _is_root_dir(path: str, root_s: str) -> bool:
    return _fold(os.path.realpath(_abs_in(path, root_s))) == _fold(root_s)


def _list_names(path: str, root_s: str) -> list[str] | None:
    """Entry names of directory `path` (None when missing, not a directory, or too big)."""
    try:
        with os.scandir(_abs_in(path, root_s)) as entries:
            names = []
            for entry in entries:
                names.append(entry.name)
                if len(names) > _LIST_MAX:
                    return None
            return names
    except OSError:
        return None


def _targets_in(path: str, dirs: list[str], root_s: str) -> "tuple[list[str], bool]":
    """(`path` resolved in each directory, unknown_root).

    A _DirWrite that resolves to the repo root is replaced by the root entries its
    `contents` sources would create (each again a _DirWrite path). `unknown_root` is True
    when those names cannot be known: a source that is not a listable directory (it may
    be created earlier in the same command), or no `contents` at all (archive extracted
    at the root, `find . -delete`, `ln -s . x`). Callers deny that while the gate is
    enabled; gate off only checks gate state, which never sits at the root itself.
    """
    out: list[str] = []
    unknown_root = False
    for d in dirs:
        resolved = _in_dir(path, d, root_s)
        if not (isinstance(path, _DirWrite) and _is_root_dir(resolved, root_s)):
            out.append(resolved)
            continue
        if path.contents is None:
            unknown_root = True
            continue
        for src in path.contents:
            # `cd docs && cp -R ai/. .`: the root is only one of the candidate directories,
            # so read the source wherever it exists (names from every listable copy).
            listed = [_list_names(_in_dir(src, d2, root_s), root_s) for d2 in dirs]
            if all(names is None for names in listed):
                unknown_root = True
            for names in listed:
                out.extend(os.path.join(root_s, n) for n in names or [])
    return out, unknown_root


# `$VAR`, `${VAR...}`, `$(...)`, `` `...` `` left after _expand_home (HOME etc. are expanded).
_SHELL_VAR_RE = re.compile(r"\$\{[^}]*\}|\$\([^)]*\)|\$[A-Za-z_]\w*|\$[0-9@*#?$!-]|`[^`]*`")


def _var_suffix(path: str) -> str | None:
    """Part of `path` after its last unknown shell expansion, as a relative path for
    _unknown_dir_hits_infra (None when `path` has no expansion).

    `$D/lib/gate_hook.py` -> `lib/gate_hook.py`; `${D}ts/x` -> `*ts/x` (the first name is
    only partly known); `$D` -> `` (the whole path is unknown).
    """
    text = _expand_home(path.replace("\\", "/"))
    last = None
    for last in _SHELL_VAR_RE.finditer(text):
        pass
    if last is None:
        return "" if ("`" in text or "$(" in text) else None
    rest = text[last.end() :]
    if rest.startswith("/"):
        return rest.lstrip("/")
    return "*" + rest if rest else ""


def _unknown_dir_writes_code(path: str) -> bool:
    """After an unknown `cd`: relative `path` starting with a code dir name, `..`, or `*`."""
    text = path.replace("\\", "/")
    while text.startswith("./"):
        text = text[2:]
    if not text or os.path.isabs(_expand_home(text)) or _is_fd_target(text):
        return False
    parts = text.split("/")
    names = {p.rstrip("/") for p in CODE_PREFIXES}
    return ".." in parts or any(fnmatch.fnmatchcase(n, parts[0]) for n in names)


_ASSIGN_RE = re.compile(r"(?:^|[\s;&|(])([A-Za-z_]\w*)=(\"[^\"]*\"|'[^']*'|[^\s;&|()]*)")
_FOR_RE = re.compile(r"\bfor\s+([A-Za-z_]\w*)\s+in\s+([^;\n]*)")


def _assigned_vars(command: str) -> "dict[str, set[str]]":
    """Values given to shell variables in the command itself (`D=src; ...`,
    `export D=src`, `for D in src lib; do ...`)."""
    found: "dict[str, set[str]]" = {}
    for name, value in _ASSIGN_RE.findall(command):
        found.setdefault(name, set()).add(value.strip("'\""))
    for name, values in _FOR_RE.findall(command):
        found.setdefault(name, set()).update(v.strip("'\"") for v in values.split())
    return found


def _with_vars(path: str, assigned: "dict[str, set[str]]") -> list[str]:
    """`$D/a.py` with each value assigned to D in the command (`src/a.py`)."""
    out = []
    for name, values in assigned.items():
        pattern = re.compile(r"\$(?:\{" + name + r"\}|" + name + r"(?!\w))")
        if pattern.search(path):
            out.extend(pattern.sub(lambda _m, v=v: v, path) for v in values)
    return out


# --- Scratch folders outside the repo (checking a premise before a plan is approved) ---
# Only shapes whose meaning is certain are opened up: a literal temp path assigned at the
# very start of the command, and a `cd` to a real temp folder before anything else.
_SCRATCH_ROOTS = ("/tmp/", "/private/tmp/", "/var/folders/", "/private/var/folders/")
_LEAD_ASSIGN_RE = re.compile(
    r"\s*([A-Za-z_]\w*)=([\"']?)((?:/private)?/(?:tmp|var/folders)/[\w./-]+)\2[ \t]*(?:;|&&|\n)"
)
_LEAD_MKDIR_RE = re.compile(r"\s*mkdir[ \t]+-p((?:[ \t]+\"?/[\w./-]+\"?)+)[ \t]*(?:;|&&|\n)")
_LEAD_CD_RE = re.compile(r"\s*cd[ \t]+(\"?)(/[\w./-]+)\1[ \t]*(?:;|&&|\n)")


# Anything that could lead from the scratch folder back to the repo (or cannot be read here).
_LEAVES_SCRATCH_RE = re.compile(
    r"\.\.|~|`|\$[{(]|\b(?:OLDPWD|HOME|PWD|DIRSTACK)\b|\bgit\b|\b\w*(?:cd|chdir|pushd|popd|set-location|push-location)\b"
    r"|\b(?:eval|source|alias|builtin|chroot|sh|bash|zsh|dash|ksh|fish)\b|(?:^|[\s;&|])(?:\.|sl|env)\s"
    r"|(?:^|\s)(?:(?-i:-C)|--chdir|--directory)",
    re.I,
)


# Names the shell itself changes while a command runs.
_SHELL_MANAGED_RE = re.compile(
    r"_|PWD|OLDPWD|REPLY|OPT\w+|MATCH|MBEGIN|MEND|IFS|RANDOM|SRANDOM|SECONDS|LINENO|EPOCH\w+"
    r"|HIST\w+|DIRSTACK|FUNCNAME|PIPESTATUS|BASH\w*|ZSH\w*|COLUMNS|LINES|PPID|E?UID|E?GID"
    r"|status|argv|pipestatus|dirstack|\w*path|\w*PATH"
)


def _expand_scratch_vars(command: str) -> str:
    """`D=/tmp/x; rm -rf $D` -> `D=/tmp/x; rm -rf /tmp/x`, only when `$D` is sure to hold it.

    The assignment must be a statement of its own at the start of the command (so it always
    runs), the only mention of the name, and every use a plain `$D` / `${D}` before `/`, a
    quote, or a separator (zsh gives `$D[1]` and `$D:h` another meaning). Otherwise the
    command is returned as it was and the variable stays unknown.
    """
    if "$" not in command or not _LEAD_ASSIGN_RE.match(command):
        return command
    if _NESTED_SHELL_RE.search(command) or not _only_plain_commands(command):
        return command
    if any(op in (_literal_heredocs(command) or (command,))[0] for op in _SUBST_OPENERS):
        return command  # `"$( ... )"` starts a new quoting level that _lex cannot follow
    pos, values = 0, {}
    while m := _LEAD_ASSIGN_RE.match(command, pos):
        name, value = m.group(1), m.group(3)
        if _SHELL_MANAGED_RE.fullmatch(name) or ".." in value or name in values or len(
            re.findall(rf"(?<![\w$])(?<!\$\{{){name}\b", command)
        ) != 1:
            return command
        values[name] = value
        pos = m.end()
    out = command
    for name, value in values.items():
        uses = len(re.findall(rf"\$\{{?[#!=~^]*{name}\b", out))
        out, done = re.subn(
            rf"\$(?:{name}|\{{{name}\}})(?=[/\s;\"')&|]|$)", lambda _m, v=value: v, out
        )
        if done != uses:
            return command
    return out


def _lead_assignments_end(command: str) -> int:
    pos = 0
    while m := _LEAD_ASSIGN_RE.match(command, pos):
        pos = m.end()
    return pos


def _is_scratch_dir(path: str, root_s: str) -> bool:
    """A temp folder that neither is, holds, nor lies inside the repo."""
    real = os.path.realpath(path) + "/"
    return real.startswith(_SCRATCH_ROOTS) and not (
        real.startswith(root_s + "/") or (root_s + "/").startswith(real)
    )


def _leading_scratch_cd(command: str, segs: list[_Segment], root_s: str) -> str | None:
    """Temp folder the whole rest of `command` runs in, else None.

    The command must start with `cd /tmp/...` (after nothing but literal assignments and
    `mkdir -p`), hold nothing that could lead back to the repo (another `cd`, `..`,
    `git`, a nested shell, the repo path), and the `cd` must be sure to succeed: the
    folder is there, or `mkdir -p` right before makes it below a writable folder.
    """
    pos, made = 0, set()
    while m := _LEAD_ASSIGN_RE.match(command, pos) or _LEAD_MKDIR_RE.match(command, pos):
        if m.re is _LEAD_MKDIR_RE:
            made.update(os.path.normpath(w.strip('"')) for w in m.group(1).split())
        pos = m.end()
    m = _LEAD_CD_RE.match(command, pos)
    if not m or ".." in m.group(2):
        return None
    target = os.path.normpath(m.group(2))
    rest = command[m.end() :]
    if not _only_plain_commands(command):
        return None
    literal = _literal_heredocs(rest)
    if literal and all(_cmd(seg.words) == "cat" for seg in segs if seg.heredocs):
        # `cat > app.py <<'EOF'`: file text. `..` and `~` in it mean nothing to the shell.
        if any(_fold(root_s) in _fold(b) or "chdir" in b for b in literal[1]):
            return None
        rest = literal[0]
    try:
        if any("cd" in seg.words for seg in _lex(rest, [])):  # `c\\d -`, `c""d -`
            return None
    except ValueError:
        return None
    if _LEAVES_SCRATCH_RE.search(rest) or _fold(root_s) in _fold(rest):
        return None
    moves = [seg for seg in segs if _cmd(seg.words) in _CD_CMDS]
    if any(_cd_target(seg.words) != m.group(2) for seg in moves):  # `c""d -`
        return None
    if not _is_scratch_dir(target, root_s):
        return None
    if os.path.isdir(target):
        return target if os.access(target, os.X_OK) else None
    if not any(d == target or d.startswith(target + "/") for d in made):
        return None
    # It does not exist yet, so `mkdir` or `cd` may still fail: `&&` must hold back the rest.
    chain = command[_lead_assignments_end(command) : m.end()] + rest.rstrip()
    if re.search(r"[;\n&|]", chain.replace("&&", "").replace("2>&1", "")):
        return None
    parent = target
    while not os.path.lexists(parent):
        parent = os.path.dirname(parent)
    return target if os.path.isdir(parent) and os.access(parent, os.W_OK | os.X_OK) else None


def shell_writes_code(
    command: str, root: Path | None = None, cwd: str | None = None
) -> str | None:
    """First application-code path a shell command would write/delete, else None.

    Relative paths are resolved in every directory the command may run in (see
    _walk_dirs). Unparseable commands fall back to the first code-looking path in the
    text (fail closed). After a leading `cd` to a scratch folder only that folder counts.
    """
    command = _expand_scratch_vars(command)
    try:
        segs = _segments(command)
    except ValueError:
        m = _CODE_PATH_RE.search(command.replace("\\", "/"))
        return m.group(1) if m else None
    root = root or find_repo_root()
    root_s = os.path.realpath(str(root))
    assigned = _assigned_vars(command) if "$" in command else {}
    scratch = _leading_scratch_cd(command, segs, root_s)
    moved = False
    for seg, dirs, unknown in _walk_dirs(segs, root, cwd):
        narrowed = scratch and moved and not _code_strings(seg)  # code may build any path
        if narrowed:
            dirs = [scratch]
        moved = moved or _cmd(seg.words) in _CD_CMDS
        tool = _tool_writes_code(seg.words)
        if tool:
            return tool
        for path in _write_candidates(seg):
            if not path:
                continue
            if narrowed and _GLOB_CHARS & set(path.rpartition("/")[0]):
                # `*/src/a.py` may go through a link into the repo.
                if is_code_path(re.sub(r"^.*?[*?\[][^/]*/", "", path), root):
                    return path
            paths, unknown_root = _targets_in(path, dirs, root_s)
            if narrowed:  # `/tmp/x/src` may be a link into the repo
                paths += [os.path.realpath(p) for p in paths]
            for variant in _with_vars(path, assigned) if "$" in path else []:
                paths += _targets_in(variant, dirs, root_s)[0]
            if unknown_root or any(is_code_path(p, root) for p in paths):
                return path
            if unknown and _unknown_dir_writes_code(path):
                return path
    return None


def _glob_names(pattern: str, rel: str) -> bool:
    """Shell-like match of folded repo-relative `pattern` against `rel`: part by part
    (`*` never crosses `/`), and a leading `*`/`?` does not match a dotfile."""
    pat_parts, rel_parts = pattern.split("/"), rel.split("/")
    if len(pat_parts) != len(rel_parts):
        return False
    for pat, name in zip(pat_parts, rel_parts):
        if name.startswith(".") and not pat.startswith("."):
            return False
        if not fnmatch.fnmatchcase(name, pat):
            return False
    return True


def _hits_gate_file(path: str, root: Path) -> bool:
    if is_gate_file(path, root):
        return True
    if not (_GLOB_CHARS & set(path)):
        return False
    rel = _infra_rel(path, root)
    return any(_glob_names(rel, _fold(t)) for t in (GATE_REL, MIRROR_REL))


def shell_writes_gate_file(
    command: str, root: Path | None = None, cwd: str | None = None
) -> bool:
    """True when a shell write/delete target is gate.json or its mirror in any directory
    the command may run in (`cd .git && rm phase-*`, payload cwd `.cursor` + `rm g*`).

    Checked gate on or off, like shell_mutates_gate (which only sees the literal names).
    """
    try:
        segs = _segments(command)
    except ValueError:
        return False  # shell_mutates_gate already falls back to the text
    root = root or find_repo_root()
    root_s = os.path.realpath(str(root))
    for seg, dirs, _unknown in _walk_dirs(segs, root, cwd):
        for path in _write_candidates(seg):
            if not path or _is_fd_target(path):
                continue
            # The repo root itself (unknown_root) is ignored here: gate state never sits at
            # the root, and denying every `tar -xf x.tar` / `find . -delete` with the gate
            # off would over-block. Directories that hold it (`.git`, `.cursor`) do count.
            paths, _unknown_root = _targets_in(path, dirs, root_s)
            dir_write = isinstance(path, _DirWrite)
            for p in paths:
                if _hits_gate_file(p, root) or (dir_write and _holds_gate_file(p, root)):
                    return True
    return False


def _holds_gate_file(path: str, root: Path) -> bool:
    """`path` is a directory that contains gate.json or its mirror (or an ancestor)."""
    rel = _infra_rel(path, root)
    return rel in (".", _fold(".git"), _fold(".cursor"))


_GIT_CONFIG_WRITE_FLAGS = {
    "--add", "--unset", "--unset-all", "--replace-all", "--rename-section",
    "--remove-section", "-e", "--edit",
}
_GIT_CONFIG_READ_FLAGS = {
    "--get", "--get-all", "--get-regexp", "--get-urlmatch", "--get-color",
    "--get-colorbool", "--list", "-l",
}
_GIT_CONFIG_VALUE_OPTS = {"-f", "--file", "--blob", "-t", "--type", "--default", "--comment"}
_GIT_CONFIG_WRITE_SUBS = {"set", "unset", "rename-section", "remove-section", "edit"}
_GIT_CONFIG_READ_SUBS = {"get", "list", "get-color", "get-colorbool"}


def _git_config_writes(words: list[str]) -> bool:
    """`git config` that changes config (`k v`, --add/--unset/-e/..., `set`/`unset`/...).

    Reads (`--get*`, `--list`/`-l`, a bare key, `get`/`list`) are allowed. `include.path`,
    `core.worktree`, `core.hooksPath`, ... can all switch the pre-commit hook off.
    """
    i = _git_sub_index(words)
    if i >= len(words) or words[i] != "config":
        return False
    rest = words[i + 1 :]
    flags = {a.split("=", 1)[0] for a in rest if a.startswith("-")}
    if flags & _GIT_CONFIG_WRITE_FLAGS:
        return True
    if flags & _GIT_CONFIG_READ_FLAGS:
        return False
    positional: list[str] = []
    skip = False
    for a in rest:
        if skip:
            skip = False
        elif a.startswith("-"):
            skip = a in _GIT_CONFIG_VALUE_OPTS  # `--file x` (not `--file=x`)
        else:
            positional.append(a)
    if positional and positional[0] in _GIT_CONFIG_WRITE_SUBS:
        return True
    if positional and positional[0] in _GIT_CONFIG_READ_SUBS:
        return False
    return len(positional) >= 2  # `key value` sets; `key` alone reads


def _stash_moves_tooling(root: Path) -> bool:
    """Would `git stash [-u]` revert or remove gate tooling? Only when it has uncommitted
    changes or is untracked (not when committed or git-ignored). Unknown counts as yes."""
    paths = ["scripts/lib", "scripts/gate.*", "scripts/_*.py", "scripts/*_hook.py", "scripts/*hooks*",
             "scripts/handoff_session_context.py", "scripts/phase-gate-check.sh",
             ".githooks", ".cursor/hooks", *GATE_INFRA_FILES[1:]]
    try:
        proc = subprocess.run(
            ["git", "--no-optional-locks", "-c", "core.fsmonitor=false", "-C", str(root),
             "status", "--porcelain", "--untracked-files=all", "--", *paths],
            capture_output=True, text=True, timeout=3, check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return True
    return proc.returncode != 0 or bool(proc.stdout.strip())


# `find . -name '*.pyc' -delete`: names that are never code, docs or gate tooling.
_JUNK_PATTERNS = frozenset(
    {"*.pyc", "*.pyo", "*.log", "*.tmp", "*.swp", "*.bak", "*.orig", "*~", ".DS_Store", "Thumbs.db"}
)


def _find_deletes_junk_only(words: list[str]) -> bool:
    """`find ROOT... [-type f] -name <junk> [-print] -delete`, nothing else, in that order."""
    if _cmd(words) != "find" or words[-1] != "-delete":
        return False
    i = 1
    while i < len(words) and not words[i].startswith(("-", "(", "!", ")", ",")):
        i += 1
    expr = words[i:-1]
    named = False
    while expr:
        if expr[:2] == ["-type", "f"]:
            expr = expr[2:]
        elif expr[0] == "-print":
            expr = expr[1:]
        elif expr[0] == "-name" and len(expr) > 1 and expr[1] in _JUNK_PATTERNS:
            named, expr = True, expr[2:]
        else:
            return False
    return named


def _git_discards(words: list[str], root: Path) -> bool:
    """git stash (push/save/default) that touches gate tooling, reset --hard, clean -x/-X
    (not dry-run)."""
    i = _git_sub_index(words)
    if i >= len(words):
        return False
    sub, rest = words[i], words[i + 1 :]
    if sub == "stash":
        if rest and not rest[0].startswith("-") and rest[0] not in ("push", "save"):
            return False
        short = "".join(a[1:] for a in rest if a.startswith("-") and not a.startswith("--"))
        takes_ignored = "a" in short or any(a.startswith("--a") for a in rest)
        return takes_ignored or _stash_moves_tooling(root)
    if sub == "reset":
        return "--hard" in rest
    if sub == "clean":
        short = [a[1:] for a in rest if a.startswith("-") and not a.startswith("--")]
        dry = "--dry-run" in rest or any("n" in a for a in short)
        return not dry and any("x" in a or "X" in a for a in short)
    return False


_DISABLES_FALLBACK_RE = re.compile(
    r"\.githooks|\.git[/\\](?:hooks|config)|\.cursor[/\\]hooks|cursor_hook\.py"
    r"|_phase_gate_check\.py|phase_gate\.py|claude_hook\.py|\bscripts[/\\]"
    r"|\.claude[/\\]settings"
    r"|\bgit\b[^\n;&|]*\bconfig\b"
    r"|\bgit\b[^\n;&|]*\b(?:stash|reset|clean|checkout|restore)\b"
    r"|\b(?:rm|mv|rmdir)\b[^\n;&|]*(?:\.cursor|\.git|\.claude|scripts|\*)",
    re.I,
)


# --- Blanket denials while the gate is enabled (security re-check 2, "block, don't parse") ---
# These shapes are denied outright instead of being resolved precisely: command
# substitution next to a write, a recursive copy into the root after another write in the
# same command, find -exec / xargs / parallel running a writer, archive members with
# absolute or rewritten names, rsync file lists into the root.

_SUBST_OPENERS = ("$(", "<(", ">(", "`")
_NESTED_SHELL_RE = re.compile(r"(?:^|[\s;&|(`'\"/])(?:sh|bash|zsh|dash|ksh|fish|eval)\b")
_ARCHIVE_NAME_LONGS = ("--absolute-names", "--transform", "--xform")
_RSYNC_LIST_LONGS = ("--files-from", "--include-from", "--relative")


def _has_substitution(text: str) -> bool:
    """`$(`, `<(`, `>(` or a backtick outside single quotes. Inside a nested shell
    (`bash -c '...'`, `eval '...'`) single quotes do not protect, so all are counted."""
    if _NESTED_SHELL_RE.search(text):
        return any(op in text for op in _SUBST_OPENERS)
    in_single = in_double = False
    i = 0
    while i < len(text):
        ch = text[i]
        if in_single:
            in_single = ch != "'"
        elif ch == "\\":
            i += 1  # escaped char (conservative: `\$(` still counts via the next check)
        elif ch == "'" and not in_double:
            in_single = True
        elif ch == '"':
            in_double = not in_double
        elif ch == "`" or text.startswith(("$(", "<(", ">("), i):
            return True
        i += 1
    return False


_RUNS_SHELL_RE = re.compile(r"system|popen|subprocess|spawn|exec|shell|pty|`\s*;|%x|qx", re.I)


def _shell_substitutes(command: str) -> bool:
    """_has_substitution without heredoc bodies the shell leaves alone (`<<'EOF'`).

    Markdown backticks in such a body are text, for `cat` and Python only: node, ruby and
    perl give them a meaning. Python code that starts processes still counts.
    """
    if "<<" not in command:
        return _has_substitution(command)
    literal = _literal_heredocs(command)
    if literal is None:
        if any(m.group(4) is not None for m in _HEREDOC_RE.finditer(command)):
            # `<<EOF`: the shell expands that body, also between single quotes.
            live = re.sub(r"\\.", "", "\n".join(_split_heredocs(command)[1]))
            if "`" in live or "$(" in live:
                return True
        return _has_substitution(command)
    rest, bodies = literal
    if not _only_plain_commands(command) or any(_RUNS_SHELL_RE.search(b) for b in bodies):
        return _has_substitution(command)
    if any(
        (seg.heredocs and _cmd(seg.words) not in ("cat", "python", "python3"))
        or any(".venv/" in w for w in seg.words[:1])  # a program the body may have replaced
        for seg in _lex(rest, bodies)
    ):
        return _has_substitution(command)
    return _has_substitution(rest)


# `T=$(mktemp -d)`, `kill $(lsof -ti:3000)`: a substitution that only reads something is
# judged like a variable whose value is not known, instead of being denied outright.
_READER_CMDS = frozenset(
    "base64 basename cat cut date grep head hostname id jq ls lsof od pgrep ps seq shasum tail tr "
    "uname wc whoami".split()
)
_CURL_READ_RE = re.compile(
    r"-[sSfLkIivG]*[XHdwuAem]?|--(?:silent|show-error|fail|location|head|include|request|"
    r"header|data|write-out|user|max-time|connect-timeout|retry)(?:=.*)?"
)
_GIT_READS = (
    ["rev-parse"], ["branch", "--show-current"],
)
_SIMPLE_SUBST_RE = re.compile(r"\$\(([^()`<>;&\n\\]*)\)")
_ARITHMETIC_RE = re.compile(r"\$\(\([\w\s+\-*/%$]*\)\)")
_MKTEMP_ASSIGN_RE = re.compile(
    r"(?<![\w$])([A-Za-z_]\w*)=(\"?)\$\(\s*mktemp(?:\s+-[dq]+)*(?:\s+/tmp/[\w.-]+)?\s*\)\2(?=[\s;&]|$)"
)
_TEMP_ASSIGN_RE = re.compile(
    r"(?<![\w$])([A-Za-z_]\w*)=(\"?)(/tmp/_mktemp_(?:/[\w./-]*)?)\2(?=[\s;&]|$)"
)
_UNKNOWN_VALUE = "$_unknown_"


def _only_reads(inner: str) -> bool:
    """A pipeline of plain read commands (the inside of `$(...)`)."""
    try:
        lex = shlex.shlex(inner, posix=True, punctuation_chars="|")
        lex.whitespace_split = True
        lex.commenters = ""
        tokens = list(lex)
    except ValueError:
        return False
    parts: "list[list[str]]" = [[]]
    for tok in tokens:
        if tok == "|":
            parts.append([])
        else:
            parts[-1].append(tok)
    for words in parts:
        if not words:
            return False
        cmd, args = words[0], words[1:]
        if cmd == "mktemp":
            if any(a not in ("-d", "-q", "-dq", "-qd") for a in args):
                return False
        elif cmd == "git":
            sub = next((g for g in _GIT_READS if args[: len(g)] == g), None)
            if sub is None or set(args[len(sub):]) - {"--short", "--abbrev-ref", "--verify", "HEAD"}:
                return False
        elif cmd == "curl":
            for prev, arg in zip([""] + args, args + [""]):
                into = arg == "/dev/null" or (arg.startswith("/tmp/_mktemp_/") and ".." not in arg)
                if prev in ("-o", "-c", "-D"):
                    if not into:
                        return False
                elif prev.startswith("-") and not _CURL_READ_RE.fullmatch(prev):
                    return False
        elif cmd not in _READER_CMDS or any(a.startswith(("-o", "--output")) for a in args):
            return False
    return True


def _neutralize_substitutions(command: str) -> str:
    """Replace read-only `$(...)` with an unknown variable, and `$T` from a single plain
    `T=$(mktemp -d)` with a temp path. Anything else stays and is denied next to a write."""
    if "$(" not in command or _NESTED_SHELL_RE.search(command):
        return command
    if "TMPDIR" not in command:
        command = _MKTEMP_ASSIGN_RE.sub(r"\1=/tmp/_mktemp_", command)
        # `$T`, then variables made from it (`J="$T/jar"`): put the temp path in their place.
        for _ in range(8):
            before = command
            for m in _TEMP_ASSIGN_RE.finditer(before):
                name, value = m.group(1), m.group(3)
                # Set only here: no second assignment, `read T`, `for T in`, `unset T`, ...
                if ".." not in value and len(
                    re.findall(rf"(?<![\w$])(?<!\$\{{){name}\b", before)
                ) == 1:
                    command = re.sub(
                        rf"\$(?:{name}\b|\{{{name}\}})", lambda _m: value, command
                    )
            if command == before:
                break

    def swap(m: "re.Match[str]") -> str:
        return _UNKNOWN_VALUE if _only_reads(m.group(1)) else m.group(0)

    quiet = re.sub(r"(\$\([^()`;&\n\\]*?)\s+2>\s?/dev/null(?=[^()]*\))", r"\1", command)
    return _SIMPLE_SUBST_RE.sub(swap, _ARITHMETIC_RE.sub("0", quiet))


def _seg_writes(seg: _Segment) -> bool:
    """The simple command writes something: a writer command, `sed|perl -i`, a redirect
    to a file, or inline code with a write API. Read-only archive listing does not count."""
    words = seg.words
    cmd = _cmd(words)
    if any(t and not _is_fd_target(t) for t in seg.targets):
        return True
    if cmd in ("tar", "bsdtar", "gtar"):
        first = words[1] if len(words) > 1 and not words[1].startswith("-") else ""
        modes = set(_short_flags(words) + first) & set("xcruA")
        longs = {"--extract", "--get", "--create", "--append", "--update", "--concatenate"}
        return bool(modes) or any(w.split("=", 1)[0] in longs for w in words[1:])
    if cmd == "unzip":
        return _unzip_extract_dirs(words) is not None
    if cmd == "cpio":
        return _cpio_extract_dirs(words) is not None
    if cmd in _WRITER_CMDS - _SHELLS - _INTERPRETERS:
        return True
    if cmd == _OPAQUE_CMD or cmd == "perl":  # perl: any script may write (as before)
        return True
    if cmd in _IN_PLACE_CMDS and _edits_in_place(cmd, words):
        return True
    return bool(_code_strings(seg))


def _archive_renames(words: list[str]) -> bool:
    """tar/bsdtar/gtar -P/--absolute-names/-s/--transform/--xform, unzip -:/-^,
    cpio -i/-p without --no-absolute-filenames: member names may leave the target dir."""
    cmd = _cmd(words)
    longs = [w.split("=", 1)[0] for w in words[1:] if w.startswith("--")]
    short = set(_short_flags(words))
    if cmd in ("tar", "bsdtar", "gtar"):
        first = words[1] if len(words) > 1 and not words[1].startswith("-") else ""
        return bool(({"P", "s"} & (short | set(first)))) or any(
            lg in _ARCHIVE_NAME_LONGS for lg in longs
        )
    if cmd == "unzip":
        return bool({":", "^"} & short)
    if cmd == "cpio":
        extracting = bool({"i", "p"} & short) or bool({"--extract", "--pass-through"} & set(longs))
        return extracting and "--no-absolute-filenames" not in longs
    return False


def _rsync_list_into(words: list[str]) -> bool:
    """rsync --files-from/--include-from/-R/--relative: the copied names come from a list
    or the source path, not from what the command line shows."""
    if _cmd(words) != "rsync":
        return False
    longs = {w.split("=", 1)[0] for w in words[1:] if w.startswith("--")}
    return "R" in _short_flags(words) or bool(longs & set(_RSYNC_LIST_LONGS))


def substitution_next_to_write(command: str) -> bool:
    """The command is denied for the shape `$(...)` + write, not for what it touches."""
    c = _neutralize_substitutions(_expand_scratch_vars(command.strip()))
    try:
        return _shell_substitutes(c) and any(_seg_writes(seg) for seg in _segments(c))
    except ValueError:
        return False


def _risky_construct(
    command: str, segs: list[_Segment], walked: "list[tuple[_Segment, list[str], bool]]",
    root_s: str, root: Path,
) -> bool:
    """Shapes denied outright while the gate is enabled (see the section comment)."""
    writers = [seg for seg in segs if _seg_writes(seg)]
    if writers and _shell_substitutes(command):
        return True  # `cp x $(echo scripts)/y`, `rm -rf $(echo .git/hooks)`
    if _runs_writer_after(command, {"xargs", "parallel"}):
        return True
    if _runs_writer_after(command, _FIND_EXEC_ACTIONS):
        return True
    for seg, dirs, _unknown in walked:
        words = seg.words
        if _archive_renames(words):
            return True
        if _rsync_list_into(words):
            dest = (_non_flags(words) or [""])[-1]
            for d in dirs:
                resolved = _in_dir(dest, d, root_s)
                if _is_root_dir(resolved, root_s) or _hits_gate_infra(resolved, root):
                    return True
        if len(writers) < 2:
            continue
        # Same-command TOCTOU: another write fills the source, then `cp -R src/. .`.
        for path in _write_candidates(seg):
            if isinstance(path, _DirWrite) and path.contents is not None and any(
                _is_root_dir(_in_dir(path, d, root_s), root_s) for d in dirs
            ):
                return True
    return False


def shell_disables_gate(
    command: str, root: Path | None = None, cwd: str | None = None
) -> bool:
    """True when shell may disable an enabled gate: touch gate tooling or discard state.

    Use only while the gate is enabled (see shell_mutates_gate for always-blocked edits).
    Blocks writes/deletes of gate tooling or an ancestor (`.`, `*`, `.cursor`, `scripts`),
    `git stash`, `git reset --hard`, `git clean -x`, `git checkout|restore .`, `git config`
    writes, and interpreter inline code that writes/deletes those paths. Relative paths
    are resolved in every directory the command may run in (payload `cwd`, `cd`, ...).
    """
    c = _neutralize_substitutions(_expand_scratch_vars(command.strip()))
    if not c:
        return False
    try:
        segs = _segments(c)
    except ValueError:
        return bool(_DISABLES_FALLBACK_RE.search(c))
    root = root or find_repo_root()
    root_s = os.path.realpath(str(root))
    walked = _walk_dirs(segs, root, cwd)
    if _risky_construct(c, segs, walked, root_s, root):
        return True
    for seg, dirs, unknown in walked:
        if _cmd(seg.words) == "git" and (
            _git_discards(seg.words, root) or _git_config_writes(seg.words)
        ):
            return True
        if _find_deletes_junk_only(seg.words):
            continue
        code = set(_code_strings(seg))
        for path in _write_candidates(seg):
            if not path or _is_fd_target(path):
                continue
            allow_dot = path in code
            paths, unknown_root = _targets_in(path, dirs, root_s)
            if unknown_root or any(_hits_gate_infra(p, root, allow_dot) for p in paths):
                return True
            if unknown and not os.path.isabs(_expand_home(path)) and (
                _unknown_dir_hits_infra(path, root)
            ):
                return True
            # `D=scripts; echo x > $D/lib/gate_hook.py`: the variable may name any
            # directory, so judge what follows it like a path after an unknown `cd`.
            suffix = _var_suffix(path)
            if suffix is not None and _unknown_dir_hits_infra(suffix, root):
                return True
    return False


def deny(msg: str) -> dict[str, str]:
    return {
        "permission": "deny",
        "user_message": msg,
        "agent_message": msg,
    }


def allow() -> dict[str, str]:
    return {"permission": "allow"}


def emit(obj: dict[str, Any]) -> None:
    sys.stdout.write(json.dumps(obj, ensure_ascii=False))
    sys.stdout.flush()


def read_stdin_json() -> dict[str, Any]:
    raw = sys.stdin.read()
    if not raw.strip():
        return {}
    return json.loads(raw)
