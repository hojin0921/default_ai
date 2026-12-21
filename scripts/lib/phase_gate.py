#!/usr/bin/env python3
"""Phase gate helpers (chat choice → gate.sh).

Source of truth: the mirror `<git-common-dir>/phase-gate.json` (outside the work tree, so
git stash/checkout/reset or `rm -rf .cursor` cannot switch the gate off). `.cursor/gate.json`
is an untracked view of the same state. Outside a git repo, gate.json alone is used.
"""

from __future__ import annotations

import fnmatch
import functools
import glob
import json
import os
import re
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
    "note": "사람 결정으로만 전진. 채팅 선택→Agent가 gate CLI 대행 (macOS/Linux: ./scripts/gate.sh, Windows: .\\scripts\\gate.cmd 또는 python scripts/_gate_cli.py), 또는 사람이 동일 명령 실행. Agent는 이 파일을 직접 수정하지 않는다.",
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
    root = Path(root_str)
    # A non-repo folder nested inside some other repo must not share that repo's gate.
    if os.path.normcase(str(Path(lines[0]).resolve())) != os.path.normcase(str(root)):
        return None
    common = Path(lines[1])
    if not common.is_absolute():
        common = root / common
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
    with tmp.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")
    os.replace(str(tmp), str(path))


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
# All of `scripts/` counts (any file, extension, or new subdirectory such as a planted
# `scripts/json.py` or `scripts/sitecustomize/`): hooks and pre-commit run from there.
GATE_INFRA_DIRS = (".githooks/", ".git/hooks/", ".cursor/hooks/", "scripts/")
GATE_INFRA_FILES = (".git/config", ".cursor/hooks.json")
_CASE_INSENSITIVE_FS = sys.platform in ("darwin", "win32")
_GLOB_CHARS = set("*?[")


def _fold(text: str) -> str:
    return text.casefold() if _CASE_INSENSITIVE_FS else text


def _infra_rel(path: str, root: Path | None = None) -> str:
    """Folded repo-relative path after `..`/symlink/`~` resolution.

    Paths inside the git common dir map to `.git/...` (worktrees); a path that contains
    the repo (e.g. `..`, `/`) maps to `.`; other outside paths stay absolute.
    """
    root = (root or find_repo_root()).resolve()
    text = os.path.expanduser(path.replace("\\", "/"))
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


def is_gate_file(path: str, root: Path | None = None) -> bool:
    """gate.json or its mirror (always protected, gate on or off)."""
    if normalize_rel(path, root) == GATE_REL:
        return True
    return _infra_rel(path, root) in (_fold(GATE_REL), _fold(MIRROR_REL))


def is_gate_infra_path(path: str, root: Path | None = None) -> bool:
    """Gate tooling (git hooks, .git/config, Cursor hooks, gate checker code)."""
    rel = _infra_rel(path, root)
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
        base = Path(os.path.expanduser(path.replace("\\", "/")))
        pattern = str(base if base.is_absolute() else (root or find_repo_root()) / base)
        if any(is_gate_infra_path(m, root) for m in glob.glob(pattern)):
            return True
    return False


def is_code_path(path: str, root: Path | None = None) -> bool:
    rel = normalize_rel(path, root)
    if rel in ("src", "apps", "packages", "lib", "app"):
        return True
    return any(rel == p.rstrip("/") or rel.startswith(p) for p in CODE_PREFIXES)


def can_write_code(gate: dict[str, Any]) -> bool:
    if not gate.get("enabled"):
        return True
    if not gate.get("plan_approved"):
        return False
    step = gate.get("step")
    if step not in ("implement", "verify", "review"):
        return False
    if step == "implement":
        if not gate.get("plan_body_approved"):
            return False
        if gate.get("phase_has_ui") and not gate.get("design_spec_approved"):
            return False
    return True


def can_advance_to(gate: dict[str, Any], target_step: str) -> tuple[bool, str]:
    """Return (ok, error_message) for advance <target_step>."""
    current = gate.get("step")

    if target_step == "document":
        if not gate.get("explore_approved"):
            return (
                False,
                "advance document blocked: explore_approved=false. "
                "Launch senior-architect in Explore, then "
                "./scripts/gate.sh approve-explore when the human approves.",
            )
        return True, ""

    if target_step == "plan":
        if not gate.get("document_approved"):
            return (
                False,
                "advance plan blocked: document_approved=false. "
                "Launch senior-architect or senior-pm in Document, then "
                "./scripts/gate.sh approve-document when the human approves.",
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
        if not gate.get("verify_approved"):
            return (
                False,
                "advance review blocked: verify_approved=false. "
                "Launch senior-qa in Verify (tests + 직접 확인 가이드), then "
                "./scripts/gate.sh approve-verify when the human approves.",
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
    if step not in ("implement", "verify", "review"):
        return f"step={step}; code only in implement|verify|review."
    if step == "implement" and not gate.get("plan_body_approved"):
        return "plan_body_approved=false; senior-pm Plan + approve-plan-body first."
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
    for key in ("path", "file_path", "target_file", "filePath"):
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
_SHELLS = {"sh", "bash", "zsh", "dash", "ksh", "fish", "pwsh", "powershell", "cmd"}
_INTERPRETERS = {"python", "python3", "node", "ruby", "perl", "deno", "bun", "php"}
# Commands that only read their file args (when not given -i / redirect into the file).
_READ_ONLY = {"cat", "less", "more", "head", "tail", "grep", "rg", "egrep", "fgrep", "jq",
              "wc", "diff", "ls", "stat", "file", "bat", "awk", "sed", "code", "open"}
_GIT_READ = {"diff", "log", "show", "status", "blame", "grep", "ls-files", "cat-file"}
_GIT_GLOBAL_WITH_VALUE = ("-c", "-C", "--git-dir", "--work-tree", "--namespace", "--exec-path")
_WRITE_LAST_ARG = {"cp", "rsync", "install", "ln", "scp"}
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
    lines = text.split("\n")
    kept: list[str] = []
    bodies: list[str] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        kept.append(line)
        i += 1
        for m in _HEREDOC_RE.finditer(line):
            strip_tabs = m.group(1) == "-"
            delim = next(g for g in m.group(2, 3, 4) if g is not None)
            j = i
            while j < len(lines):
                cand = lines[j].rstrip("\r")
                if (cand.lstrip("\t") if strip_tabs else cand) == delim:
                    break
                j += 1
            if j >= len(lines):
                bodies.append("")  # unterminated: keep lines as commands (conservative)
                continue
            bodies.append("\n".join(lines[i:j]))
            i = j + 1
    return "\n".join(kept), bodies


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
    queue = list(bodies)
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
                if queue:
                    heredocs.append(queue.pop(0))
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
    while words:
        head = Path(words[0]).name.lower()
        if head in _WRAPPERS:
            words = words[1:]
            while words and (words[0].startswith("-") or "=" in words[0]):
                words = words[1:]
            continue
        if "=" in words[0] and not words[0].startswith("-"):  # VAR=x cmd
            words = words[1:]
            continue
        if _strip_exe(head) in _SHELLS:
            for flag in ("-c", "/c", "-Command", "-command"):
                if flag in words[1:]:
                    i = words.index(flag)
                    inner = " ".join(words[i + 1 :])
                    return [_Segment([], seg.targets), *_segments(inner)]
            if seg.heredocs:  # `bash <<EOF` runs the body as a script
                out = [_Segment([], seg.targets)]
                for body in seg.heredocs:
                    out.extend(_segments(body))
                return out
        if head == "eval":
            return [_Segment([], seg.targets), *_segments(" ".join(words[1:]))]
        break
    return [_Segment(words, seg.targets, seg.heredocs)]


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


def _cmd(words: list[str]) -> str:
    return _strip_exe(Path(words[0]).name.lower()) if words else ""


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


def _is_read_only(words: list[str]) -> bool:
    cmd = _cmd(words)
    if cmd == "git":
        sub = next((w for w in words[1:] if not w.startswith("-")), "")
        return sub in _GIT_READ
    if cmd in ("sed", "perl") and any(w.startswith("-i") or w == "-pi" for w in words[1:]):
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


def shell_is_git_commit(command: str) -> bool:
    """True when any simple command (incl. `bash -c`, `git -c k=v commit`) is git commit."""
    try:
        segs = _segments(command)
    except ValueError:
        return bool(re.search(r"\bgit\b.*\bcommit\b", command))
    for seg in segs:
        words = seg.words
        if _cmd(words) != "git":
            continue
        i = _git_sub_index(words)
        if i < len(words) and words[i] == "commit":
            return True
    return False


# Write/delete/exec APIs in inline code (Python, Node, Ruby, Perl, ...). Code without one
# (e.g. `os.listdir('scripts')`, `open('.git/config').read()`) only reads.
_CODE_WRITE_RE = re.compile(
    r"\bopen\w*\s*\([^)]*,\s*(?:mode\s*=\s*|flags\s*:\s*)?['\"][rbtU]*[wax+]"
    r"|\.open\s*\(\s*(?:mode\s*=\s*)?['\"][rbt]*[wax+]"
    r"|\bO_(?:WRONLY|RDWR|CREAT|TRUNC|APPEND)\b"
    r"|\b(?:write\w*|append\w*|remove\w*|unlink\w*|rmtree|rmdir\w*|rm(?:Sync|_\w+)?"
    r"|rename\w*|replace|truncate\w*|chmod\w*|chown\w*|lchown|symlink\w*|link\w*"
    r"|copy\w*|cp(?:Sync|_\w+)?|move|mv|mkdir\w*|makedirs|touch|delete|utime\w*"
    r"|system|popen|Popen|exec\w*|spawn\w*|run|call|check_call|check_output"
    r"|getoutput|getstatusoutput)\b"
)


def _code_strings(seg: _Segment) -> list[str]:
    """Quoted literals in interpreter inline code (`-c`/`-e`) or a heredoc fed to it.

    Only code that calls a write/delete/exec API counts; read-only code yields nothing.
    """
    words = seg.words
    if _cmd(words) not in _INTERPRETERS:
        return []
    parts = list(seg.heredocs)
    if any(f in words for f in ("-c", "-e", "--eval")):
        parts.append(" ".join(words[1:]))
    parts = [part.replace("\\", "/") for part in parts]
    return [m for part in parts if _CODE_WRITE_RE.search(part) for m in _QUOTED_RE.findall(part)]


def _dest_is_cwd(path: str) -> bool:
    return path.replace("\\", "/").rstrip("/") in (".", "")


def _into_cwd(sources: list[str]) -> list[str]:
    """`cp a/x .` writes `./x`: map each source to its basename in the cwd."""
    return ["./" + (Path(s.rstrip("/")).name or s) for s in sources]


def _git_short_has(rest: list[str], letter: str) -> bool:
    return any(a.startswith("-") and not a.startswith("--") and letter in a[1:] for a in rest)


def _write_candidates(seg: _Segment) -> list[str]:
    """Paths a simple command may write, delete, move, or chmod."""
    candidates = list(seg.targets)
    words = seg.words
    cmd = _cmd(words)
    args = _non_flags(words)
    if cmd in _WRITE_LAST_ARG and args:
        if len(args) > 1 and _dest_is_cwd(args[-1]):
            candidates.extend(_into_cwd(args[:-1]))
        else:
            candidates.append(args[-1])
    elif cmd == "mv" and len(args) > 1 and _dest_is_cwd(args[-1]):
        candidates.extend(args[:-1] + _into_cwd(args[:-1]))
    elif cmd in _WRITE_ALL_ARGS:
        candidates.extend(args)
    elif cmd in ("sed", "perl") and not _is_read_only(words):
        candidates.extend(args)
    elif cmd == "dd":
        candidates.extend(a[3:] for a in args if a.startswith("of="))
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


_CODE_PATH_RE = re.compile(
    r"(?:^|[\s'\"=:;&|()<>`])(?:\./)?((?:"
    + "|".join(re.escape(p) for p in CODE_PREFIXES)
    + r")[^\s'\";&|()<>`]*)"
)


def shell_writes_code(command: str, root: Path | None = None) -> str | None:
    """First application-code path a shell command would write/delete, else None.

    Unparseable commands fall back to the first code-looking path in the text
    (fail closed).
    """
    try:
        segs = _segments(command)
    except ValueError:
        m = _CODE_PATH_RE.search(command.replace("\\", "/"))
        return m.group(1) if m else None
    for seg in segs:
        for path in _write_candidates(seg):
            if path and is_code_path(path, root):
                return path
    return None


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


def _git_discards(words: list[str]) -> bool:
    """git stash (push/save/default), reset --hard, clean -x/-X (not dry-run)."""
    i = _git_sub_index(words)
    if i >= len(words):
        return False
    sub, rest = words[i], words[i + 1 :]
    if sub == "stash":
        return not rest or rest[0].startswith("-") or rest[0] in ("push", "save")
    if sub == "reset":
        return "--hard" in rest
    if sub == "clean":
        short = [a[1:] for a in rest if a.startswith("-") and not a.startswith("--")]
        dry = "--dry-run" in rest or any("n" in a for a in short)
        return not dry and any("x" in a or "X" in a for a in short)
    return False


_DISABLES_FALLBACK_RE = re.compile(
    r"\.githooks|\.git[/\\](?:hooks|config)|\.cursor[/\\]hooks|cursor_hook\.py"
    r"|_phase_gate_check\.py|phase_gate\.py|\bscripts[/\\]"
    r"|\bgit\b[^\n;&|]*\bconfig\b"
    r"|\bgit\b[^\n;&|]*\b(?:stash|reset|clean|checkout|restore)\b"
    r"|\b(?:rm|mv|rmdir)\b[^\n;&|]*(?:\.cursor|\.git|scripts|\*)",
    re.I,
)


def shell_disables_gate(command: str, root: Path | None = None) -> bool:
    """True when shell may disable an enabled gate: touch gate tooling or discard state.

    Use only while the gate is enabled (see shell_mutates_gate for always-blocked edits).
    Blocks writes/deletes of gate tooling or an ancestor (`.`, `*`, `.cursor`, `scripts`),
    `git stash`, `git reset --hard`, `git clean -x`, `git checkout|restore .`, `git config`
    writes, and interpreter inline code that writes/deletes those paths.
    """
    c = command.strip()
    if not c:
        return False
    try:
        segs = _segments(c)
    except ValueError:
        return bool(_DISABLES_FALLBACK_RE.search(c))
    for seg in segs:
        if _cmd(seg.words) == "git" and (
            _git_discards(seg.words) or _git_config_writes(seg.words)
        ):
            return True
        code = set(_code_strings(seg))
        for path in _write_candidates(seg):
            if _hits_gate_infra(path, root, allow_dot=path in code):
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
