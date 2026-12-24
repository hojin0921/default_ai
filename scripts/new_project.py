#!/usr/bin/env python3
"""Copy this template into a new project folder (cross-platform)."""

from __future__ import annotations

import argparse
import difflib
import filecmp
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from install_hooks import (  # noqa: E402
    is_our_antigravity_hook,
    is_our_claude_hook,
    is_our_codex_hook,
    is_our_cursor_hook,
)
from lib.python_exec import resolve_python_argv  # noqa: E402
from lib.safe_path import SYMLINK, escape_reason  # noqa: E402

EXCLUDE_NAMES = frozenset({".git", ".project-skeleton"})
# Blank docs for a new project (template's own docs/ describe the template itself).
SKELETON_DIR = ".project-skeleton"
# Template's own working state: never carry into a new product.
EXCLUDE_REL = frozenset(
    {
        ".cursor/gate.json",
        ".cursor/handoff.md",
        ".vscode/settings.json",  # regenerated from settings.json.project
        ".claude/settings.local.json",  # personal agent settings (may hold tokens)
        "CLAUDE.local.md",
        ".cursor/mcp.json",
        ".codex/config.toml",
        ".codex/auth.json",
        ".mcp.json",
        ".claude/.credentials.json",
        ".claude/agent-memory-local",
        ".cursor/chats",
        ".codex/log",
        ".codex/sessions",
        ".codex/history.jsonl",
        ".agents/mcp_config.json",
        "README.md",  # describes the template; PROJECT_README is used instead
        # Only work inside the template repo itself:
        ".github",
        ".gitignore.project-local",
        "scripts/_verify_phase_gate.py",
        "scripts/new_project.py",
        "scripts/new-project.sh",
        "scripts/new-project.cmd",
        "scripts/new-project.ps1",
    }
)
PROJECT_README = Path(".project-skeleton") / "README.project.md"
# Env files are secrets, at any depth; only these documented samples are copied.
ENV_SAMPLES = frozenset({".env.example", ".env.sample"})
PLANS_REL = (".cursor", "plans")
# Only blank templates are copied from .cursor/plans/ (template dev plans stay here).
PLANS_KEEP = frozenset({".gitkeep", "_template.md", "_design-template.md"})
PROJECT_GITIGNORE = ".gitignore.project"
# Added with --local-only: AI rules, skills and plans stay out of the product repo.
LOCAL_GITIGNORE = ".gitignore.project-local"
PROJECT_VSCODE_SETTINGS = Path(".vscode") / "settings.json.project"


def expand_path(raw: str) -> Path:
    text = raw.strip().strip('"').strip("'")
    text = os.path.expanduser(text)
    return Path(text).resolve()


def should_exclude(src: Path, rel: Path) -> bool:
    parts = rel.parts
    if parts and parts[0] in EXCLUDE_NAMES:
        return True
    rel_posix = rel.as_posix()
    if rel_posix in EXCLUDE_REL:
        return True
    if parts and parts[-1].startswith(".env") and parts[-1] not in ENV_SAMPLES:
        return True
    if len(parts) == 3 and parts[:2] == PLANS_REL and parts[2] not in PLANS_KEEP:
        return True
    if parts[:1] == ("docs",):
        # Template-specific docs: replaced by the skeleton, and template ADRs never copied.
        if (ROOT / SKELETON_DIR / rel).is_file():
            return True
        if len(parts) == 3 and parts[1] == "decisions" and re.match(r"\d{3}-.*\.md$", parts[2]):
            return True
    if parts[:2] == (".claude", "worktrees"):  # subagent isolation worktrees
        return True
    if parts and parts[-1] == ".DS_Store":
        return True
    if "__pycache__" in parts or (parts and parts[-1].endswith(".pyc")):
        return True
    return False


# Existing target folder: kept as is when present (never backed up or overwritten).
KEEP_IF_EXISTS = frozenset(
    {"README.md", ".vscode/settings.json", ".env.example", ".env.sample", ".cursorignore"}
)
# The user's own agent rules stay on top; the template's go into a marked block below them.
RULES_FILES = frozenset({"AGENTS.md", "CLAUDE.md"})
RULES_START = "<!-- ai-template:start -->"
RULES_END = "<!-- ai-template:end -->"
RULES_NOTE = "<!-- 위의 기존 프로젝트 규칙과 충돌하면 기존 규칙이 우선한다. 이 구역은 new-project가 갱신한다. -->"
# Filled in by the project inside the template's AGENTS.md; an update carries it over.
INFO_RE = re.compile(r"<!-- project-info:start -->.*?<!-- project-info:end -->", re.S)
# Kept (after a backup) so install-hooks merges our hooks into the user's own hooks.
MERGED_BY_INSTALL = frozenset(
    {".claude/settings.json", ".cursor/hooks.json", ".codex/hooks.json", ".agents/hooks.json"}
)
BACKUP_PREFIX = ".template-backup-"
CARRIED_TITLE = "# 이 프로젝트에서 추가한 규칙"
# The template's own CI. Older new-project versions copied it into products, where the
# script it runs is git-ignored, so every push fails.
TEMPLATE_WORKFLOW = ".github/workflows/verify.yml"
TEMPLATE_CHECK = "scripts/_verify_phase_gate.py"
SYMLINK_REASON = "심볼릭 링크 — 건드리지 않음"


def unsafe_reason(dest: Path, target: Path) -> "str | None":
    """Why writing `target` could land outside `dest` (a symlink on the way), else None.

    `dest` is already resolved (expand_path); see lib.safe_path.escape_reason.
    """
    kind = escape_reason(dest, target)
    if kind is None:
        return None
    return SYMLINK_REASON if kind == SYMLINK else "대상 폴더 밖으로 이어짐 — 건드리지 않음"


def replace_file(target: Path, fill) -> None:
    """Build the new content in a temp file beside `target`, then swap it in.

    The old directory entry is replaced, not written through, so a hard link to the same
    inode elsewhere (outside the target folder) keeps its content.
    """
    fd, tmp = tempfile.mkstemp(dir=str(target.parent), prefix=f".{target.name}.", suffix=".tmp")
    os.close(fd)
    try:
        fill(Path(tmp))
        os.replace(tmp, target)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def _has_our_hooks(path: Path, rel: str) -> bool:
    """True when install-hooks already merged our hooks here (re-run: no new backup)."""
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError, AttributeError):
        return False
    if not isinstance(raw, dict):
        return False
    if rel == ".agents/hooks.json":
        block = raw.get("phase-gate")
        if isinstance(block, dict):
            for event in ("PreToolUse", "SessionStart"):
                entries = block.get(event)
                if not isinstance(entries, list):
                    continue
                for entry in entries:
                    if is_our_antigravity_hook(entry):
                        return True
                    inner = entry.get("hooks") if isinstance(entry, dict) else None
                    if isinstance(inner, list) and any(is_our_antigravity_hook(h) for h in inner):
                        return True
        return False
    hooks = raw.get("hooks")
    if not isinstance(hooks, dict):
        return False
    for entries in hooks.values():
        for entry in entries if isinstance(entries, list) else []:
            if rel == ".cursor/hooks.json" and is_our_cursor_hook(entry):
                return True
            inner = entry.get("hooks") if isinstance(entry, dict) else None
            if rel == ".claude/settings.json" and isinstance(inner, list):
                if any(is_our_claude_hook(h) for h in inner):
                    return True
            if rel == ".codex/hooks.json" and isinstance(inner, list):
                if any(is_our_codex_hook(h) for h in inner):
                    return True
    return False


def _git_tracked(dest: Path, rel: str) -> bool:
    if not (dest / ".git").exists():
        return False
    try:
        proc = subprocess.run(
            ["git", "-c", "core.fsmonitor=false", "-C", str(dest),
             "ls-files", "--error-unmatch", "--", rel],
            capture_output=True, text=True, check=False,
        )
    except OSError:
        return False
    return proc.returncode == 0


def refuse(report: "MergeReport | None", rel: str, reason: str) -> None:
    """Record a destination path that was not written (symlink or type conflict)."""
    if report is not None:
        report.refused.append(f"{rel} ({reason})")
    print(f"경고: {rel} 건너뜀 ({reason})", file=sys.stderr)


class MergeReport:
    """What happened to files that already existed in a non-empty target folder."""

    def __init__(self, dest: Path) -> None:
        self.dest = dest
        self.backup_root = dest / f"{BACKUP_PREFIX}{time.strftime('%Y%m%d-%H%M%S')}"
        self._backup_ready = False
        gitignore = dest / ".gitignore"
        self.had_gitignore = gitignore.is_file() and not os.path.islink(gitignore)
        self.appended: list[str] = []
        self.skipped: list[str] = []
        self.backed_up: list[str] = []
        self.merged: list[str] = []
        self.rules_merged: list[str] = []
        self.refused: list[str] = []
        self.carried: list[str] = []
        self.removed: list[str] = []
        self.warnings: list[str] = []

    def backup(self, rel: str) -> None:
        if not self._backup_ready:
            # A fresh folder we create ourselves: never reuse a pre-existing path/link.
            base, n = self.backup_root, 1
            while os.path.lexists(self.backup_root):
                self.backup_root = base.with_name(f"{base.name}-{n}")
                n += 1
            self.backup_root.mkdir()
            self._backup_ready = True
        target = self.backup_root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(self.dest / rel, target, follow_symlinks=False)

    def print_summary(self) -> None:
        print("")
        print("기존 폴더 병합 결과:")
        print(f"  .gitignore 에 추가한 줄: {len(self.appended)}")
        for line in self.appended:
            print(f"    + {line}")
        for label, items in (
            ("건너뜀 (기존 파일 유지)", self.skipped),
            ("백업 후 덮어씀", self.backed_up),
            ("백업 후 유지 (install-hooks 가 훅 병합)", self.merged),
            ("백업 후 병합 (기존 규칙 유지, 템플릿 규칙은 뒤에 추가)", self.rules_merged),
            ("백업 후 갱신 (직접 추가한 규칙은 파일 위쪽으로 옮김)", self.carried),
            ("백업 후 제거 (템플릿 전용 CI — 제품에서는 항상 실패)", self.removed),
        ):
            print(f"  {label}: {len(items)}")
            for rel in items:
                note = " (git 추적 중 — 커밋에 포함될 수 있음)" if (
                    any(items is x for x in (self.backed_up, self.rules_merged, self.carried)) and _git_tracked(self.dest, rel)) else ""
                print(f"    - {rel}{note}")
        print(f"  건너뜀 (심볼릭 링크·종류 충돌, 건드리지 않음): {len(self.refused)}")
        for item in self.refused:
            print(f"    ! {item}")
        if self.warnings:
            print(f"  직접 확인 필요: {len(self.warnings)}")
            for item in self.warnings:
                print(f"    ! {item}")
        if self._backup_ready:
            print(f"  백업 위치: {self.backup_root}")


def is_template_rules(current: str, versions: "list[str]") -> bool:
    """`current` is a copy of one of the template's own versions: same opening, no block."""
    head = current.splitlines()[:3]
    return RULES_START not in current and len(head) == 3 and any(
        v.splitlines()[:3] == head for v in versions
    )


def template_versions(template_root: Path, rel: str) -> "list[str]":
    """Every committed version of the template's `rel`; [] when its git history is missing."""
    if not (template_root / ".git").exists():
        return []

    def git(*args: str) -> "bytes | None":
        try:
            proc = subprocess.run(
                ["git", "-c", "core.fsmonitor=false", "-C", str(template_root), *args],
                capture_output=True, check=False,
            )
        except OSError:
            return None
        return proc.stdout if proc.returncode == 0 else None

    # A shallow clone lacks old versions: old template lines would look like the user's.
    if (git("rev-parse", "--is-shallow-repository") or b"").strip() != b"false":
        return []
    commits = (git("log", "--all", "--format=%H", "--", rel) or b"").decode().split()
    blobs = (git("show", f"{commit}:{rel}") for commit in commits)
    return list(dict.fromkeys(
        b.decode("utf-8", "replace").replace("\r\n", "\n") for b in blobs if b is not None
    ))


def user_additions(current: str, versions: "list[str]") -> str:
    """Lines the user added to or changed in their copy of the closest template version."""
    mine = current.splitlines()
    diffs = [difflib.SequenceMatcher(None, v.splitlines(), mine, autojunk=False) for v in versions]
    best = max(diffs, key=lambda d: d.ratio())
    blocks = [
        "\n".join(mine[j1:j2]).strip("\n")
        for tag, _, _, j1, j2 in best.get_opcodes()
        if tag in ("insert", "replace")
    ]
    return "\n\n".join(b for b in blocks if b.strip())


def remove_template_workflow(template_root: Path, dest: Path, report: MergeReport) -> None:
    """Drop the template's CI file that an older new-project left in a product repo."""
    target = dest / TEMPLATE_WORKFLOW
    if unsafe_reason(dest, target) or not target.is_file():
        return
    if _git_tracked(dest, TEMPLATE_CHECK):  # the check is committed there: CI can run it
        return
    text = target.read_text(encoding="utf-8", errors="replace")
    known = template_versions(template_root, TEMPLATE_WORKFLOW)
    if (template_root / TEMPLATE_WORKFLOW).is_file():
        known.append((template_root / TEMPLATE_WORKFLOW).read_text(encoding="utf-8"))
    if text in known:
        report.backup(TEMPLATE_WORKFLOW)
        target.unlink()
        for folder in (target.parent, target.parent.parent):
            if any(folder.iterdir()):
                break
            folder.rmdir()
        report.removed.append(f"{TEMPLATE_WORKFLOW} (이미 커밋했다면 삭제도 커밋해야 CI 실패가 멈춤)")
    elif TEMPLATE_CHECK in text:
        report.warnings.append(
            f"{TEMPLATE_WORKFLOW}: 제품 저장소에 없는 {TEMPLATE_CHECK} 를 실행해 CI가 실패합니다. "
            "직접 고친 파일이라 두었으니 그 단계를 지우세요."
        )


def _template_part(text: str) -> str:
    """The marked template block, or all of `text` without one."""
    start, end = text.find(RULES_START), text.find(RULES_END)
    return text[start:end] if 0 <= start < end else text


def project_info(text: str) -> "str | None":
    found = INFO_RE.findall(_template_part(text))
    return found[0] if len(found) == 1 else None


def info_unreadable(text: str) -> bool:
    """The template block has project info whose markers were damaged: it cannot be moved."""
    part = _template_part(text)
    return part != text and project_info(text) is None and (
        "project-info:" in part or "\n## 프로젝트 정보" in part
    )


def with_project_info(text: str, info: "str | None") -> str:
    """`text` with its project-info block replaced by `info` (unchanged without one)."""
    return INFO_RE.sub(lambda _: info, text, count=1) if info else text


def merge_rules(current: str, template: str) -> str:
    """`current` (the user's rules) with the template's rules in one marked block."""
    block = f"{RULES_START}\n{RULES_NOTE}\n\n{template.strip()}\n{RULES_END}"
    start, end = current.find(RULES_START), current.find(RULES_END)
    if 0 <= start < end:
        return current[:start] + block + current[end + len(RULES_END) :]
    return current.rstrip("\n") + "\n\n" + block + "\n" if current.strip() else template


def apply_project_readme(
    template_root: Path, dest: Path, report: "MergeReport | None" = None
) -> None:
    """Start the product with its own README form. An existing README is kept."""
    src = template_root / PROJECT_README
    target = dest / "README.md"
    if not src.is_file():
        print(f"경고: {PROJECT_README.as_posix()} 없음 — README 를 건너뜁니다.", file=sys.stderr)
        return
    reason = unsafe_reason(dest, target)
    if reason:
        refuse(report, "README.md", reason)
        return
    if target.exists():
        if report is not None:
            report.skipped.append("README.md")
        return
    text = src.read_text(encoding="utf-8").replace("{{PROJECT_NAME}}", dest.name)
    target.write_text(text, encoding="utf-8")
    print(f"적용: {PROJECT_README.as_posix()} → README.md (제품 README 양식)")


def apply_project_gitignore(
    template_root: Path, dest: Path, report: "MergeReport | None" = None, *,
    local_only: bool = False,
) -> None:
    """Replace .gitignore with the copied-project variant. AI rules, skills and plans are
    committed; with `local_only` they are ignored too.

    An existing project's own .gitignore is kept; only missing lines are appended.
    """
    src = template_root / PROJECT_GITIGNORE
    if not src.is_file():
        print(
            f"경고: {PROJECT_GITIGNORE} 없음 — 템플릿 .gitignore 를 그대로 둡니다.",
            file=sys.stderr,
        )
        return

    def wanted(local: bool) -> str:
        files = [src, template_root / LOCAL_GITIGNORE] if local else [src]
        return "\n".join(f.read_text(encoding="utf-8") for f in files)

    target = dest / ".gitignore"
    reason = unsafe_reason(dest, target)
    if reason is None and target.exists() and not target.is_file():
        reason = "같은 이름의 폴더가 있음 — 건드리지 않음"
    if reason:
        refuse(report, ".gitignore", reason)
        return
    if report is not None and report.had_gitignore:
        # surrogateescape: non-UTF-8 bytes in the user's file round-trip unchanged.
        current = target.read_text(encoding="utf-8", errors="surrogateescape")
        have = {line.strip() for line in current.splitlines()}
        missing = []
        # A project that ignores the gate scripts: ones added to the template later stay
        # ignored too. Lines the user removed in order to share a file are not put back.
        if "scripts/lib/" in have and "scripts/.gitattributes" not in have:
            missing.append("scripts/.gitattributes")
            have.add("scripts/.gitattributes")
        for line in wanted(local_only).splitlines():
            # `!x` must come after the pattern it re-includes: repeat it when we add one.
            again = line.startswith("!") and bool(missing)
            if line.startswith("#"):
                continue  # our notes describe a whole file, not lines added to another
            if line.strip() and (again or line.strip() not in have):
                missing.append(line)
                have.add(line.strip())
        if missing:
            sep = "" if not current or current.endswith("\n") else "\n"
            block = "\n".join(["", f"# Added from template {PROJECT_GITIGNORE}", *missing])
            def fill(tmp: Path) -> None:
                tmp.write_text(current + sep + block + "\n", encoding="utf-8", errors="surrogateescape")
                shutil.copymode(target, tmp)

            replace_file(target, fill)
        report.appended.extend(missing)
        print(f"적용: {PROJECT_GITIGNORE} → .gitignore (기존 줄 유지, 빠진 줄 {len(missing)}개 추가)")
        return
    target.write_text(wanted(local_only), encoding="utf-8")
    kind = "AI 파일은 git 제외" if local_only else "AI 규칙·스킬·계획은 커밋, 게이트 상태·개인 설정은 제외"
    print(f"적용: {PROJECT_GITIGNORE} → .gitignore ({kind})")


def apply_project_docs(
    template_root: Path, dest: Path, report: "MergeReport | None" = None
) -> None:
    """Write blank docs skeletons. Existing files in dest are kept (no overwrite)."""
    src_root = template_root / SKELETON_DIR / "docs"
    if not src_root.is_dir():
        print(f"경고: {SKELETON_DIR}/docs 없음 — docs 빈 양식을 건너뜁니다.", file=sys.stderr)
        return
    for src in sorted(src_root.rglob("*.md")):
        target = dest / "docs" / src.relative_to(src_root)
        reason = unsafe_reason(dest, target)
        if reason:
            refuse(report, target.relative_to(dest).as_posix(), reason)
            continue
        if target.exists():
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, target)
    print(f"적용: {SKELETON_DIR}/docs → docs/ (빈 양식, 기존 파일은 유지)")


def apply_project_vscode_settings(
    template_root: Path, dest: Path, report: "MergeReport | None" = None
) -> None:
    """Hide AI tooling from Cursor/VS Code file explorer (workspace settings)."""
    src = template_root / PROJECT_VSCODE_SETTINGS
    if not src.is_file():
        print(
            f"경고: {PROJECT_VSCODE_SETTINGS} 없음 — 탐색기 숨김 설정을 건너뜁니다.",
            file=sys.stderr,
        )
        return
    reason = unsafe_reason(dest, dest / ".vscode" / "settings.json")
    if reason:
        refuse(report, ".vscode/settings.json", reason)
        return
    if report is not None and (dest / ".vscode" / "settings.json").exists():
        report.skipped.append(".vscode/settings.json")
        print("건너뜀: .vscode/settings.json 이 이미 있습니다 (기존 설정 유지)")
        return
    target_dir = dest / ".vscode"
    target_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, target_dir / "settings.json")
    print(f"적용: {PROJECT_VSCODE_SETTINGS} → .vscode/settings.json (탐색기에서 AI 파일 숨김)")


TEMPLATE_ONLY_RE = re.compile(
    r"<!-- template-only:start -->\n.*?<!-- template-only:end -->\n", re.S
)


def product_guide(text: str) -> str:
    """guide.md without the parts that only work in the template repo (new-project, copying)."""
    note = "> 새 프로젝트 만들기·복사는 원본 템플릿 폴더에서 한다 (그곳의 `guide.md` 참고).\n\n"
    text = TEMPLATE_ONLY_RE.sub("", text, count=1)  # quick start: no note needed there
    return TEMPLATE_ONLY_RE.sub("", TEMPLATE_ONLY_RE.sub(note, text, count=1))


def copy_template(template_root: Path, dest: Path, report: "MergeReport | None" = None) -> None:
    """Copy the template. With `report` (existing folder), files already there are kept,
    merged later, or backed up before being overwritten (see MergeReport)."""

    def copy_file(src: Path, target: Path) -> None:
        rel = target.relative_to(dest).as_posix()
        reason = unsafe_reason(dest, target)
        if reason is None and target.is_dir():
            reason = "같은 이름의 폴더가 있음 — 건드리지 않음"
        if reason:
            refuse(report, rel, reason)
            return
        if report is not None and target.is_file():
            if rel == ".gitignore" and report.had_gitignore:
                return  # merged by apply_project_gitignore
            if rel in KEEP_IF_EXISTS:
                report.skipped.append(rel)
                return
            if rel in MERGED_BY_INSTALL:
                # Kept, not overwritten; install-hooks only swaps our entries. Back up the
                # user's original once (not again when our hooks are already merged in).
                if not filecmp.cmp(src, target, shallow=False) and not _has_our_hooks(target, rel):
                    report.backup(rel)
                report.merged.append(rel)
                return
            if filecmp.cmp(src, target, shallow=False):
                return
            # An older copy of the template's own rules is replaced whole, like any other file,
            # except for the lines the user added to it: those move above the template block.
            old_copy, versions = False, []
            rules, current = "", ""
            # surrogateescape: non-UTF-8 bytes in the user's file round-trip unchanged.
            enc = {"encoding": "utf-8", "errors": "surrogateescape"}
            added = ""
            if rel in RULES_FILES:
                rules, current = src.read_text(encoding="utf-8"), target.read_text(**enc)
                blank = project_info(rules)
                rules = with_project_info(rules, project_info(current))
                if rules == current:
                    return  # only the project info is filled in
                if blank and info_unreadable(current):
                    report.warnings.append(
                        f"{rel}: 프로젝트 정보의 표시(project-info:start/end)가 깨져 있어 새 양식으로 "
                        "바꿨습니다. 채워 둔 내용은 백업에서 옮기세요."
                    )
                versions = template_versions(template_root, rel)
                shipped = src.read_text(encoding="utf-8")
                old_copy = is_template_rules(current, [*versions, shipped])
            if old_copy:
                if versions:
                    # Every version with today's blank form, so only the user's lines differ.
                    versions = [with_project_info(v, blank) for v in (*versions, shipped)]
                    added = user_additions(with_project_info(current, blank), versions)
                else:
                    report.warnings.append(
                        f"{rel}: 새 규칙으로 덮어썼습니다. 템플릿의 git 이력이 없어 직접 추가한 규칙이 "
                        "있었는지 알 수 없으니, 있었다면 백업에서 옮기세요."
                    )
            if rel in RULES_FILES:
                mine = f"{CARRIED_TITLE}\n\n{added}\n" if added else current
                text = merge_rules(mine, rules) if added or not old_copy else rules
                if text != current:
                    report.backup(rel)

                    def fill(tmp: Path) -> None:
                        tmp.write_text(text, **enc)
                        shutil.copymode(target, tmp)

                    replace_file(target, fill)
                    kept = report.backed_up if old_copy else report.rules_merged
                    (report.carried if added else kept).append(rel)
                return
            report.backup(rel)
            report.backed_up.append(rel)
        if target.is_file():
            replace_file(target, lambda tmp: shutil.copy2(src, tmp))
        else:
            shutil.copy2(src, target)

    guide_dir = Path(tempfile.mkdtemp())

    # Own walk (not copytree) so every destination folder is checked for symlinks first.
    dest.mkdir(parents=True, exist_ok=True)
    for dirpath, dirnames, filenames in os.walk(template_root):
        src_dir = Path(dirpath)
        rel_dir = src_dir.relative_to(template_root)
        dirnames[:] = sorted(d for d in dirnames if not should_exclude(template_root, rel_dir / d))
        dst_dir = dest / rel_dir
        if rel_dir.parts:
            reason = unsafe_reason(dest, dst_dir)
            if reason is None and dst_dir.exists() and not dst_dir.is_dir():
                reason = "같은 이름의 파일이 있음 — 건드리지 않음"
            if reason:
                refuse(report, rel_dir.as_posix() + "/", reason)
                dirnames[:] = []
                continue
        for name in sorted(filenames):
            if not should_exclude(template_root, rel_dir / name):
                dst_dir.mkdir(parents=True, exist_ok=True)  # no empty folders
                src = src_dir / name
                if (rel_dir / name).as_posix() == "guide.md":
                    src = guide_dir / name
                    text = (src_dir / name).read_text(encoding="utf-8")
                    src.write_text(product_guide(text), encoding="utf-8")
                copy_file(src, dst_dir / name)
    shutil.rmtree(guide_dir, ignore_errors=True)


def prompt_destination() -> Path:
    print(f"템플릿: {ROOT}", file=sys.stderr)
    print("", file=sys.stderr)
    if os.name == "nt":
        default_parent = Path.home() / "Desktop"
        parent_hint = "%USERPROFILE%\\Desktop"
    else:
        default_parent = Path.home() / "Desktop"
        parent_hint = "~/Desktop"
    parent_raw = input(f"새 프로젝트를 만들 부모 폴더 (예: {parent_hint}): ").strip()
    parent = expand_path(parent_raw) if parent_raw else default_parent
    parent.mkdir(parents=True, exist_ok=True)
    name = input("새 프로젝트 폴더 이름 (예: my-new-project): ").strip()
    if not name:
        print("폴더 이름이 비어 있습니다.", file=sys.stderr)
        raise SystemExit(1)
    return parent / name


def run_install(dest: Path) -> int:
    py = resolve_python_argv()
    if (dest / "scripts" / "install_hooks.py").is_file():
        return subprocess.run([*py, "scripts/install_hooks.py"], cwd=str(dest)).returncode
    if (dest / "scripts" / "install-hooks.sh").is_file():
        return subprocess.run(["./scripts/install-hooks.sh"], cwd=str(dest)).returncode
    return 0


def run_gate_status(dest: Path) -> None:
    py = resolve_python_argv()
    if os.name == "nt" and (dest / "scripts" / "gate.cmd").is_file():
        subprocess.run(["cmd", "/c", "scripts\\gate.cmd", "status"], cwd=str(dest), check=False)
    elif (dest / "scripts" / "gate.sh").is_file():
        subprocess.run(["./scripts/gate.sh", "status"], cwd=str(dest), check=False)
    else:
        subprocess.run([*py, "scripts/_gate_cli.py", "status"], cwd=str(dest), check=False)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Copy AI template into a new project folder.")
    parser.add_argument(
        "destination",
        nargs="?",
        help="Full path to the new project folder (created if missing).",
    )
    parser.add_argument(
        "--local-only",
        action="store_true",
        help="Git-ignore the AI rules, skills and plans too (keep them on this computer).",
    )
    args = parser.parse_args(argv)

    dest = expand_path(args.destination) if args.destination else prompt_destination()

    if dest.exists() and not dest.is_dir():
        print(f"오류: 대상 경로에 같은 이름의 파일이 있습니다: {dest}", file=sys.stderr)
        return 1

    report: "MergeReport | None" = None
    if dest.is_dir() and any(dest.iterdir()):
        report = MergeReport(dest)
        print(
            f"안내: 기존 폴더에 템플릿 파일을 병합합니다 (덮어쓰는 파일은 {BACKUP_PREFIX}*/ 에 백업): {dest}",
            file=sys.stderr,
        )
    else:
        print(f"새 폴더 생성: {dest}", file=sys.stderr)

    print("")
    print(f"복사 중 → {dest}")
    copy_template(ROOT, dest, report)
    apply_project_gitignore(ROOT, dest, report, local_only=args.local_only)
    apply_project_readme(ROOT, dest, report)
    apply_project_docs(ROOT, dest, report)
    apply_project_vscode_settings(ROOT, dest, report)
    git_reason = unsafe_reason(dest, dest / ".git")
    if git_reason:
        refuse(report, ".git", git_reason)
    if report is not None:
        remove_template_workflow(ROOT, dest, report)
        report.print_summary()

    refused = list(report.refused) if report is not None else []
    if git_reason and report is None:
        refused.append(f".git ({git_reason})")
    if refused:
        # Copied scripts/ or .git may lead elsewhere: never run them or git init through them.
        print(
            "\n오류: 대상 폴더의 아래 경로가 심볼릭 링크·폴더 밖 경로·종류 충돌이라 건드리지 않았습니다.\n"
            + "".join(f"  ! {item}\n" for item in refused)
            + "git init · install-hooks · gate status 를 실행하지 않았습니다 (게이트 미설치).\n"
            "해결: 위 링크를 지우거나 실제 파일·폴더로 바꾼 뒤 같은 명령을 다시 실행하세요.",
            file=sys.stderr,
        )
        return 1

    os.chdir(dest)
    print("")
    print("git init")
    if (dest / ".git").is_dir():
        print("안내: .git 이 이미 있습니다. git init 으로 재초기화합니다.", file=sys.stderr)
    subprocess.run(["git", "init"], check=True)

    print("")
    print("install hooks")
    install_rc = run_install(dest)
    if install_rc != 0:
        print(
            f"\n오류: install-hooks 실패 (exit {install_rc}). 위 메시지를 확인하세요. 파일 복사는 끝났습니다.\n"
            "  다른 git 훅 관리자(husky·pre-commit·core.hooksPath)를 덮어써도 되면: "
            "scripts/install-hooks.sh --force (Windows: scripts\\install-hooks.cmd --force)",
            file=sys.stderr,
        )
        return 1

    print("")
    print("gate status")
    run_gate_status(dest)

    # An older .gitignore keeps its lines, so ask git instead of trusting the option.
    ai_ignored = subprocess.run(
        ["git", "-c", "core.fsmonitor=false", "check-ignore", "-q", "--no-index", "AGENTS.md"], check=False
    ).returncode == 0
    if ai_ignored and _git_tracked(dest, "AGENTS.md"):
        commit_hint = (
            "AI 파일이 이미 커밋돼 있어 .gitignore 에 넣어도 계속 공유됩니다.\n"
            "     빼려면 git rm -r --cached <경로> 후 커밋하세요 (지난 이력에는 남습니다)."
        )
    elif ai_ignored:
        commit_hint = (
            "AI 파일(.cursor/, AGENTS.md 등)은 .gitignore 로 제외됩니다 (이 컴퓨터에만 있음).\n"
            "     팀과 공유하려면 .gitignore 에서 그 줄을 지우세요."
        )
    else:
        commit_hint = (
            (
                "첫 커밋에 AI 규칙·스킬도 넣으세요: git add -A && git commit -m \"프로젝트 시작\"\n"
                if report is None
                else "추가된 AI 규칙·스킬 파일(.cursor/, AGENTS.md 등)을 git status 로 확인하고 커밋하세요.\n"
                "     원래 있던 .claude/settings.json 등에 토큰이 있으면 먼저 빼세요.\n"
            )
            + "     클론한 사람은 install-hooks 를 한 번 실행합니다. "
            "공유하지 않으려면 커밋하기 전에 --local-only 로 다시 실행하세요."
        )

    gate_hint = (
        r".\scripts\gate.cmd on"
        if os.name == "nt"
        else "./scripts/gate.sh on"
    )
    print(
        f"""
완료: {dest}

다음:
  1. Cursor(또는 사용 도구)에서 위 폴더를 연다
  2. 사용법은 새 폴더의 guide.md — {dest / "guide.md"}
  3. Agent 채팅에서 만들고 싶은 것을 설명하면 킥오프 질문부터 시작한다 (gate는 Large일 때 AI가 켠다. 직접: {gate_hint})
  4. {commit_hint}
"""
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
