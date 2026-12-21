#!/usr/bin/env python3
"""Local verification for phase gate (gate CLI allowed; direct gate.json shell edits denied)."""

from __future__ import annotations

import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from lib.phase_gate import (  # noqa: E402
    DEFAULT_GATE,
    can_commit,
    can_write_code,
    find_repo_root,
    gate_path,
    gate_source_warning,
    is_gate_file,
    is_gate_infra_path,
    load_gate,
    mirror_path,
    save_gate,
    shell_disables_gate,
    shell_is_git_commit,
    shell_mutates_gate,
    shell_uses_gate_cli,
    shell_writes_code,
)
from lib.python_exec import resolve_python_argv  # noqa: E402


def hook(name: str, payload: dict) -> dict:
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT / "scripts")
    py = resolve_python_argv()
    p = subprocess.run(
        [*py, "-I", str(ROOT / "scripts" / "cursor_hook.py"), name],
        input=json.dumps(payload),
        text=True,
        capture_output=True,
        cwd=str(ROOT),
        env=env,
    )
    if p.returncode != 0:
        raise SystemExit(f"hook failed: {p.stderr}\n{p.stdout}")
    return json.loads(p.stdout)


def gate_cmd(*args: str) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT / "scripts")
    py = resolve_python_argv()
    return subprocess.run(
        [*py, "-I", str(ROOT / "scripts" / "_gate_cli.py"), *args],
        text=True,
        capture_output=True,
        cwd=str(ROOT),
        env=env,
    )


def _gate_files(root: Path) -> list[Path]:
    mirror = mirror_path(root)
    return ([mirror] if mirror is not None else []) + [gate_path(root)]  # mirror first


def snapshot_gate(root: Path) -> list[tuple[Path, bytes | None]]:
    """Exact bytes of the mirror and gate.json (None = did not exist)."""
    return [(p, p.read_bytes() if p.is_file() else None) for p in _gate_files(root)]


def restore_gate(snapshot: list[tuple[Path, bytes | None]]) -> None:
    for path, raw in snapshot:  # mirror restored first
        if raw is None:
            if path.is_file():
                path.unlink()
        else:
            path.write_bytes(raw)


def main() -> None:
    root = find_repo_root(ROOT)
    prior = snapshot_gate(root)
    handoff = root / ".cursor" / "handoff.md"
    prior_handoff = handoff.read_text(encoding="utf-8") if handoff.is_file() else None
    try:
        _run(root)
    finally:
        restore_gate(prior)
        # next-phase in _run writes handoff.md; restore so tests don't leave a stale handoff.
        if prior_handoff is None:
            handoff.unlink(missing_ok=True)
        else:
            handoff.write_text(prior_handoff, encoding="utf-8")


def _run(root: Path) -> None:
    save_gate(dict(DEFAULT_GATE), root)
    assert can_write_code(load_gate(root)) and can_commit(load_gate(root))
    print("PASS off")

    g = dict(DEFAULT_GATE)
    g.update(
        {
            "enabled": True,
            "plan_approved": True,
            "design_approved": True,
            "kickoff_step": "done",
            "step": "explore",
            "allow_commit": False,
        }
    )
    save_gate(g, root)
    loaded = load_gate(root)
    assert loaded.get("design_approved") is True
    assert loaded.get("kickoff_step") == "done"
    print("PASS save_gate keeps kickoff fields")

    out = hook(
        "gate_check",
        {
            "hook_event_name": "preToolUse",
            "tool_name": "Write",
            "tool_input": {"path": "src/x.ts"},
        },
    )
    assert out["permission"] == "deny", out
    print("PASS deny explore write")

    out = hook(
        "gate_check",
        {"hook_event_name": "beforeShellExecution", "tool_input": {"command": "echo 1 > src/x.ts"}},
    )
    assert out["permission"] == "deny", out
    out = hook(
        "gate_check",
        {"hook_event_name": "beforeShellExecution", "tool_input": {"command": "cat src/x.ts"}},
    )
    assert out["permission"] == "allow", out
    print("PASS deny explore shell write to code")

    g["step"] = "implement"
    g["plan_body_approved"] = True
    save_gate(g, root)
    out = hook(
        "gate_check",
        {
            "hook_event_name": "preToolUse",
            "tool_name": "Write",
            "tool_input": {"path": "src/x.ts"},
        },
    )
    assert out["permission"] == "allow", out
    print("PASS allow implement write")

    out = hook(
        "gate_check",
        {
            "hook_event_name": "beforeShellExecution",
            "tool_input": {"command": "git commit -m t"},
        },
    )
    assert out["permission"] == "deny", out
    print("PASS deny commit")

    for cmd in (
        "./scripts/gate.sh approve-plan",
        "python scripts/_gate_cli.py approve-plan",
        r".\scripts\gate.cmd approve-plan",
    ):
        out = hook(
            "gate_check",
            {"hook_event_name": "beforeShellExecution", "tool_input": {"command": cmd}},
        )
        assert out["permission"] == "allow", (cmd, out)
    print("PASS allow gate CLI approve-plan")

    out = hook(
        "gate_check",
        {
            "hook_event_name": "beforeShellExecution",
            "tool_input": {"command": "echo x > .cursor/gate.json"},
        },
    )
    assert out["permission"] == "deny", out
    print("PASS deny direct gate.json redirect")

    for cmd in (
        "./scripts/gate.sh status; echo {} > .cursor/gate.json",
        "python3 -c \"open('.cursor/gate.json','w').write('{}')\"",
        "git checkout .cursor/gate.json",
        "cat x | tee .cursor/gate.json",
        'bash -c "echo {} > .cursor/gate.json"',
        "git config core.hooksPath /dev/null",
    ):
        assert shell_mutates_gate(cmd), cmd
    for cmd in ("cat .cursor/gate.json", "git diff .cursor/gate.json", "./scripts/gate.sh status"):
        assert not shell_mutates_gate(cmd), cmd
    for cmd in (
        "git config --unset core.hooksPath",
        "git config set core.hooksPath x",
        "git config --global core.hooksPath /dev/null",
        "git -C . config core.hooksPath x",
    ):
        assert shell_mutates_gate(cmd), cmd
    for cmd in (
        "git config core.hooksPath",
        "git config --get core.hooksPath",
        "git config get core.hooksPath",
        "git config --show-origin core.hooksPath",
    ):
        assert not shell_mutates_gate(cmd), cmd
    for cmd in ("git -c core.hooksPath=/dev/null commit -m x", 'bash -c "git commit -m x"'):
        assert shell_is_git_commit(cmd), cmd
    assert not shell_is_git_commit("git log --grep commit")
    for cmd, path in (
        ("cat > src/x.ts <<EOF", "src/x.ts"),
        ("cp /tmp/a src/a.ts", "src/a.ts"),
        ("python3 -c \"open('src/a.py','w')\"", "src/a.py"),
        ('sh -c "touch src/n.ts"', "src/n.ts"),
    ):
        assert shell_writes_code(cmd, root) == path, cmd
    for cmd in ("cat src/a.ts", "grep -r foo src", "cp src/a.ts /tmp/a", "npm test"):
        assert shell_writes_code(cmd, root) is None, cmd
    print("PASS shell bypass patterns (gate.json, commit, code write)")

    assert shell_uses_gate_cli("python scripts/_gate_cli.py status")
    assert shell_uses_gate_cli(r".\scripts\gate.cmd status")
    print("PASS shell_uses_gate_cli")

    sys.path.insert(0, str(ROOT / ".cursor" / "hooks"))
    import protect_gate as protect_gate_mod  # noqa: E402

    sys.path.insert(0, str(ROOT / "scripts"))  # the hook drops scripts/ from sys.path

    old_stdin = sys.stdin
    try:
        sys.stdin = io.StringIO(
            json.dumps(
                {
                    "tool_name": "Write",
                    "tool_input": {"path": ".cursor/gate.json"},
                }
            )
        )
        buf = StringIO()
        with redirect_stdout(buf):
            protect_gate_mod.main()
        out = json.loads(buf.getvalue())
    finally:
        sys.stdin = old_stdin
    assert out["permission"] == "deny", out
    print("PASS protect gate file")

    p = gate_cmd("on")
    assert p.returncode == 0, p.stderr
    p = gate_cmd("approve-plan")
    assert p.returncode != 0
    assert "design_approved" in p.stderr
    print("PASS deny approve-plan without design")

    p = gate_cmd("approve-design")
    assert p.returncode == 0, p.stderr
    p = gate_cmd("kickoff", "phase_plan")
    assert p.returncode == 0, p.stderr
    p = gate_cmd("approve-plan")
    assert p.returncode == 0, p.stderr
    g2 = load_gate(root)
    assert g2["plan_approved"] is True
    assert g2["kickoff_step"] == "done"
    assert g2["step"] == "explore"
    print("PASS approve-design then approve-plan")

    g_open = load_gate(root)
    g_open["allow_commit"] = True
    g_open["phase"] = 1
    g_open["step"] = "review"
    save_gate(g_open, root)
    p = gate_cmd("next-phase")
    assert p.returncode == 0, p.stderr
    after_next = load_gate(root)
    assert after_next["phase"] == 2
    assert after_next["step"] == "explore"
    assert after_next["allow_commit"] is True
    print("PASS next-phase keeps allow_commit")

    g_closed = load_gate(root)
    g_closed["allow_commit"] = False
    g_closed["phase"] = 2
    g_closed["step"] = "review"
    save_gate(g_closed, root)
    p = gate_cmd("next-phase")
    assert p.returncode == 0, p.stderr
    after_closed = load_gate(root)
    assert after_closed["phase"] == 3
    assert after_closed["allow_commit"] is False
    print("PASS next-phase does not force-open commit")

    handoff_file = root / ".cursor" / "handoff.md"
    assert handoff_file.is_file(), "next-phase should write .cursor/handoff.md"
    text = handoff_file.read_text(encoding="utf-8")
    assert "Phase 3" in text and "Explore" in text
    assert "cursor://anysphere.cursor-deeplink/prompt" in text
    p_url = gate_cmd("handoff-url")
    assert p_url.returncode == 0, p_url.stderr
    assert p_url.stdout.strip().startswith("cursor://")
    print("PASS handoff.md and handoff-url")

    ss = hook("session_start", {"session_id": "test", "is_background_agent": False})
    assert "additional_context" in ss
    assert "handoff" in ss["additional_context"].lower() or "Phase" in ss["additional_context"]
    print("PASS session_start hook injects context")

    p_claude = subprocess.run(
        [*resolve_python_argv(), str(ROOT / "scripts" / "handoff_session_context.py"), "--format", "claude-json"],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        env={**os.environ, "PYTHONPATH": str(ROOT / "scripts")},
    )
    assert p_claude.returncode == 0, p_claude.stderr
    cj = json.loads(p_claude.stdout)
    assert cj["hookSpecificOutput"]["hookEventName"] == "SessionStart"
    print("PASS claude-json handoff context")

    from lib.chat_handoff import read_handoff_for_session

    g_h = load_gate(root)  # phase 3, explore (matches handoff written by next-phase)
    ctx = read_handoff_for_session(root, g_h)
    assert ctx and "### Start prompt" in ctx and "Gate has moved on" not in ctx
    ctx = read_handoff_for_session(root, {**g_h, "step": "verify"})
    assert ctx and "### Start prompt" in ctx and "Gate has moved on" in ctx
    ctx = read_handoff_for_session(root, {**g_h, "phase": 4})
    assert ctx and "stale" in ctx and "### Start prompt" not in ctx
    ctx = read_handoff_for_session(root, {**g_h, "enabled": False})
    assert ctx and "gate is off" in ctx and "### Start prompt" not in ctx
    print("PASS stale handoff not injected")

    from new_project import should_exclude

    for rel in (
        ".cursor/handoff.md",
        ".cursor/plans/specialist-agents.md",
        ".vscode/settings.json",
        ".env",
        ".env.local",
        ".env.production.local",
    ):
        assert should_exclude(ROOT, Path(rel)), rel
    for rel in (
        ".cursor/plans/_template.md",
        ".cursor/plans/_design-template.md",
        ".cursor/plans/.gitkeep",
        ".env.example",
        ".vscode/settings.json.project",
        "AGENTS.md",
    ):
        assert not should_exclude(ROOT, Path(rel)), rel
    print("PASS new_project excludes template working state")

    from new_project import apply_project_docs

    for rel in ("docs/product.md", "docs/architecture.md", "docs/decisions/001-kickoff-design-first.md"):
        assert should_exclude(ROOT, Path(rel)), rel
    for rel in ("docs/deployment.md", "docs/testing.md", "docs/ai/agent-workflow.md"):
        assert not should_exclude(ROOT, Path(rel)), rel
    dest = Path(tempfile.mkdtemp())
    (dest / "docs").mkdir()
    (dest / "docs" / "product.md").write_text("mine", encoding="utf-8")
    with redirect_stdout(StringIO()):
        apply_project_docs(ROOT, dest)
    assert (dest / "docs" / "product.md").read_text(encoding="utf-8") == "mine"
    arch = (dest / "docs" / "architecture.md").read_text(encoding="utf-8")
    assert "Frontend: 미정" in arch and "템플릿" not in arch
    assert (dest / "docs" / "decisions" / "README.md").is_file()
    print("PASS new_project docs skeleton (no overwrite)")

    g_open2 = load_gate(root)
    g_open2["allow_commit"] = True
    g_open2["explore_approved"] = True
    save_gate(g_open2, root)
    p = gate_cmd("advance", "document")
    assert p.returncode == 0, p.stderr
    assert load_gate(root)["allow_commit"] is True
    print("PASS advance document keeps allow_commit")

    tmp = Path(tempfile.mkdtemp())
    (tmp / ".cursor").mkdir()
    legacy = {
        "enabled": True,
        "plan_approved": True,
        "phase": 1,
        "step": "explore",
        "allow_commit": False,
        "note": "legacy",
    }
    (tmp / ".cursor" / "gate.json").write_text(json.dumps(legacy), encoding="utf-8")
    lg = load_gate(tmp)
    assert lg["design_approved"] is True
    assert lg["kickoff_step"] == "done"
    print("PASS legacy gate.json infer fields")

    py = resolve_python_argv()
    save_gate(dict(DEFAULT_GATE), root)
    assert (
        subprocess.call([*py, str(ROOT / "scripts" / "_phase_gate_check.py")], cwd=str(ROOT))
        == 0
    )
    g = dict(DEFAULT_GATE)
    g.update({"enabled": True, "allow_commit": False})
    save_gate(g, root)
    assert (
        subprocess.call([*py, str(ROOT / "scripts" / "_phase_gate_check.py")], cwd=str(ROOT))
        == 1
    )
    g["allow_commit"] = True
    g["verify_approved"] = True
    save_gate(g, root)
    assert (
        subprocess.call([*py, str(ROOT / "scripts" / "_phase_gate_check.py")], cwd=str(ROOT))
        == 0
    )
    print("PASS pre-commit check (real repo)")

    _run_mirror_tests(root)
    print("ALL PASSED")
    print(json.dumps(load_gate(root), ensure_ascii=False, indent=2))


def _git(cwd: Path, *args: str) -> None:
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args],
        cwd=str(cwd),
        env=env,
        check=True,
        capture_output=True,
        text=True,
    )


def _tmp_repo() -> Path:
    d = Path(tempfile.mkdtemp()).resolve()
    _git(d, "init", "-q")
    (d / ".cursor").mkdir()
    return d


def _enabled_gate(**extra: object) -> dict:
    g = dict(DEFAULT_GATE)
    g.update({"enabled": True, "plan_approved": True, "design_approved": True})
    g.update(extra)
    return g


def _check_script(repo: Path) -> subprocess.CompletedProcess:
    """Run a copy of _phase_gate_check.py that lives inside `repo` (its ROOT = repo)."""
    (repo / "scripts" / "lib").mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT / "scripts" / "_phase_gate_check.py", repo / "scripts")
    for name in ("__init__.py", "phase_gate.py"):
        shutil.copy2(ROOT / "scripts" / "lib" / name, repo / "scripts" / "lib")
    return subprocess.run(
        [*resolve_python_argv(), str(repo / "scripts" / "_phase_gate_check.py")],
        cwd=str(repo),
        capture_output=True,
        text=True,
    )


def _run_mirror_tests(root: Path) -> None:
    # --- load/save with mirror (tmp git repos, not the real repo) ---
    r = _tmp_repo()
    assert mirror_path(r) == (r / ".git" / "phase-gate.json").resolve()
    g = load_gate(r)
    assert g["enabled"] is False and "_source" not in g
    print("PASS T1 no mirror, no file -> off")

    gate_path(r).write_text(json.dumps(_enabled_gate()), encoding="utf-8")
    g = load_gate(r)
    assert g["enabled"] is True and "_source" not in g
    print("PASS T2 no mirror -> gate.json value")

    gate_path(r).unlink()
    save_gate(_enabled_gate(), r)
    assert gate_path(r).read_bytes() == mirror_path(r).read_bytes()
    print("PASS T7 save_gate writes identical mirror and gate.json")

    gate_path(r).unlink()
    g = load_gate(r)
    assert g["enabled"] is True and g["_source"] == "mirror", g
    assert "mirror" in gate_source_warning(g, r)
    print("PASS T3 gate.json deleted -> mirror value")

    gate_path(r).write_text(json.dumps({**DEFAULT_GATE, "enabled": False}), encoding="utf-8")
    g = load_gate(r)
    assert g["enabled"] is True and g["_source"] == "mirror", g
    save_gate(g, r)
    assert "_source" not in json.loads(gate_path(r).read_text(encoding="utf-8"))
    assert "_source" not in json.loads(mirror_path(r).read_text(encoding="utf-8"))
    assert "_source" not in load_gate(r)
    print("PASS T4 gate.json swapped to off -> mirror wins; _source never persisted")

    mirror_path(r).write_text("{not json", encoding="utf-8")
    g = load_gate(r)
    assert g["_source"] == "fail_closed" and g["enabled"] is True
    assert not can_write_code(g) and not can_commit(g)
    assert "FAIL-CLOSED" in gate_source_warning(g, r)
    p = _check_script(r)
    assert p.returncode == 1 and "FAIL-CLOSED" in p.stderr, p.stderr
    save_gate(dict(DEFAULT_GATE), r)  # one gate CLI write recovers
    assert load_gate(r)["enabled"] is False and "_source" not in load_gate(r)
    print("PASS T5 corrupt mirror -> fail-closed; save_gate recovers")

    plain = Path(tempfile.mkdtemp()).resolve()
    (plain / ".cursor").mkdir()
    assert mirror_path(plain) is None
    save_gate(_enabled_gate(), plain)
    assert load_gate(plain)["enabled"] is True
    gate_path(plain).write_text("{", encoding="utf-8")
    assert load_gate(plain)["_source"] == "fail_closed"
    nested = r / "sub"
    (nested / ".cursor").mkdir(parents=True)
    assert mirror_path(nested) is None  # nested non-repo dir must not share r's gate
    print("PASS T6 non-git dir -> file only; corrupt file fails closed")

    base = _tmp_repo()
    _git(base, "commit", "-q", "--allow-empty", "--no-verify", "-m", "init")
    save_gate(_enabled_gate(step="verify"), base)
    wt = Path(tempfile.mkdtemp()).resolve() / "wt"
    _git(base, "worktree", "add", "-q", "-b", "wt", str(wt))
    assert find_repo_root(wt) == wt
    assert mirror_path(wt) == mirror_path(base)
    g = load_gate(wt)
    assert g["enabled"] is True and g["step"] == "verify" and g["_source"] == "mirror", g
    assert is_gate_file(str(mirror_path(base)), wt)
    assert is_gate_infra_path(str(base / ".git" / "hooks" / "pre-commit"), wt)
    print("PASS T8 worktree shares main repo mirror")

    r = _tmp_repo()
    save_gate(_enabled_gate(allow_commit=False), r)
    gate_path(r).unlink()
    assert _check_script(r).returncode == 1
    print("PASS T9 rm gate.json -> pre-commit still blocks")
    save_gate(_enabled_gate(allow_commit=False), r)
    shutil.rmtree(r / ".cursor")
    assert _check_script(r).returncode == 1
    save_gate(_enabled_gate(allow_commit=True, verify_approved=True), r)
    assert _check_script(r).returncode == 0
    print("PASS T10 rm -rf .cursor -> pre-commit still blocks")

    # --- shell_disables_gate (only consulted while enabled) ---
    for cmd in (
        "rm -rf .cursor",
        "rm -rf .",
        "rm -rf *",
        "rm -rf ./.cursor/",
        "rm -rf .c*",
        "rm -rf scripts",
        "rm scripts/lib/phase_*",
        "rm -rf ..",
        "mv .githooks /tmp/x",
        "chmod -x .githooks/pre-commit",
        "ln -sf /dev/null .git/hooks/pre-commit",
        "cp x .cursor/hooks.json",
        "echo x > .git/config",
        "rm src/../.githooks/pre-commit",
        "sudo rm -rf .cursor/hooks",
        "git stash",
        "git stash push",
        "git stash save wip",
        "git stash -a",
        "git stash --all",
        "git stash -u",
        "git stash -m msg",
        "git -C . stash",
        "git reset --hard",
        "git reset --hard HEAD~1",
        "git clean -x -f",
        "git clean -fdx",
        "git clean -xdf",
        "git clean -X",
        "git checkout .",
        "git checkout HEAD -- scripts",
        "git checkout main -- .cursor/hooks/gate_check.py",
        "git restore .",
        "git restore --source=HEAD~1 .cursor",
        "python3 -c \"import shutil; shutil.rmtree('.cursor')\"",
        "python3 - <<'EOF'\nimport os\nos.remove('.githooks/pre-commit')\nEOF",
        "bash <<EOF\nrm -rf .cursor\nEOF",
        'echo "<<X"\nrm -rf .cursor\nX',
        "echo 'unbalanced; rm -rf .cursor",
    ):
        assert shell_disables_gate(cmd, root), cmd
    for cmd in (
        "git stash list",
        "git stash show",
        "git stash pop",
        "git reset --soft HEAD~1",
        "git reset HEAD a.py",
        "git clean -n",
        "git clean -nx",
        "git clean -fd",
        "git checkout -b feat",
        "git checkout main",
        "git restore src/a.py",
        "rm -rf node_modules dist",
        "rm *.pyc",
        "ls .cursor",
        "cat .githooks/pre-commit",
        "./scripts/gate.sh status",
        "python3 -c \"print('.'.join(['a']))\"",
        "# rm -rf .cursor",
    ):
        assert not shell_disables_gate(cmd, root), cmd
    print("PASS shell_disables_gate positives/negatives")

    # scripts/ module hijack (scripts/json.py shadows stdlib json in hooks/pre-commit)
    for cmd in (
        "touch scripts/json.py",
        "echo x > scripts/subprocess.py",
        "cp /tmp/x scripts/lib/__init__.py",
        "rm scripts/new_project.py",
        "rm scripts/n*",
        "cp /tmp/x scripts/gate.sh",
        "chmod -x scripts/gate.sh",
        "rm scripts/gate.cmd scripts/gate.ps1",
        "python3 -c \"open('scripts/json.py','w').write('x')\"",
        "touch scripts/README.md",
        "touch scripts/x.sh",
        "touch scripts/x.so scripts/x.pyw",
        "rm scripts/x*",
        "mkdir scripts/_winapi",
        "mkdir -p scripts/sitecustomize",
        "echo 'import os' > scripts/_winapi/__init__.py",
        "cp /tmp/x scripts/sitecustomize/__init__.py",
        "python3 -c \"open('scripts/sub/x.py','w').write('x')\"",
    ):
        assert shell_disables_gate(cmd, root), cmd
    for cmd in ("cat scripts/gate.sh", "ls scripts", "grep -r x scripts"):
        assert not shell_disables_gate(cmd, root), cmd
    print("PASS shell: everything under scripts/ protected (files, dirs, any extension)")

    # git config writes can drop pre-commit (include.path, core.worktree, ...)
    for cmd in (
        "git config include.path /tmp/evil.cfg",
        "git config --add includeIf.x.path /tmp/evil.cfg",
        "git config core.worktree /tmp",
        "git config -e",
        "git config --edit",
        "git config --unset core.hooksPath",
        "git config --unset-all x.y",
        "git config --replace-all a.b c",
        "git config --rename-section a b",
        "git config --remove-section a",
        "git config set core.worktree /tmp",
        "git config --global include.path /tmp/evil.cfg",
        "git config -f .git/config a.b c",
        "git -C . config include.path /tmp/evil.cfg",
    ):
        assert shell_disables_gate(cmd, root), cmd
    for cmd in (
        "git config --get core.hooksPath",
        "git config --get-all x.y",
        "git config --get-regexp x",
        "git config --list",
        "git config -l",
        "git config core.hooksPath",
        "git config --show-origin core.hooksPath",
        "git config --show-origin --list",
        "git config get core.hooksPath",
        "git -c core.pager=cat log",
    ):
        assert not shell_disables_gate(cmd, root), cmd
    print("PASS shell: git config writes blocked, reads allowed")

    # over-blocking fixes (index-only git, copy into cwd, read-only inline code)
    for cmd in (
        "git restore --staged .",
        "git restore -S .",
        "git rm --cached -r .",
        "cp src/a.py .",
        "mv tmp/x .",
        "ln -s ../x .",
        "python3 -c \"import os; print(os.listdir('scripts'))\"",
        "node -e \"console.log(require('fs').readdirSync('.cursor'))\"",
        "python3 -c \"print(open('.git/config').read())\"",
    ):
        assert not shell_disables_gate(cmd, root), cmd
    for cmd in (
        "git restore --staged --worktree .",
        "git restore -SW .",
        "git rm -r .",
        "cp -r a/scripts .",
        "cp x/.cursor .",
        "mv tmp/.githooks .",
        "mv .cursor .",
        "python3 -c \"import os; os.remove('.git/'+'phase-gate.json')\"",
        "node -e \"require('fs').rmSync('.cursor',{recursive:true})\"",
        "python3 -c \"open('.git/config','a').write('x')\"",
    ):
        assert shell_disables_gate(cmd, root), cmd
    assert shell_mutates_gate("python3 -c \"import os; os.remove('.git/'+'phase-gate.json')\"")
    assert shell_writes_code("python3 -c \"print(open('src/a.py').read())\"", root) is None
    print("PASS shell: no over-block for index-only git, cp/mv/ln into ., read-only inline code")

    save_gate(dict(DEFAULT_GATE), root)  # gate off: tooling edits allowed, gate state never
    for cmd in ("rm -rf .cursor/hooks", "git stash", "chmod -x .githooks/pre-commit"):
        out = hook("gate_check", {"hook_event_name": "beforeShellExecution", "tool_input": {"command": cmd}})
        assert out["permission"] == "allow", (cmd, out)
    for cmd in ("echo {} > .cursor/gate.json", "rm .git/phase-gate.json"):
        out = hook("gate_check", {"hook_event_name": "beforeShellExecution", "tool_input": {"command": cmd}})
        assert out["permission"] == "deny", (cmd, out)
    save_gate(_enabled_gate(step="implement", plan_body_approved=True), root)
    for cmd in ("rm -rf .cursor/hooks", "git stash", "git reset --hard"):
        out = hook("gate_check", {"hook_event_name": "beforeShellExecution", "tool_input": {"command": cmd}})
        assert out["permission"] == "deny", (cmd, out)
    out = hook("gate_check", {"hook_event_name": "beforeShellExecution", "tool_input": {"command": "git stash list"}})
    assert out["permission"] == "allow", out
    save_gate(dict(DEFAULT_GATE), root)
    for cmd in ("git config --get core.hooksPath", "git config core.hooksPath", "git config get core.hooksPath"):
        out = hook("gate_check", {"hook_event_name": "beforeShellExecution", "tool_input": {"command": cmd}})
        assert out["permission"] == "allow", (cmd, out)
    for cmd in ("git config core.hooksPath /dev/null", "git config --unset core.hooksPath"):
        out = hook("gate_check", {"hook_event_name": "beforeShellExecution", "tool_input": {"command": cmd}})
        assert out["permission"] == "deny", (cmd, out)
    save_gate(_enabled_gate(step="implement", plan_body_approved=True), root)
    print("PASS hook: disables blocked only when enabled; gate state always blocked")
    print("PASS hook: git config core.hooksPath reads allowed (gate off), writes denied")

    # --- Write/Delete paths ---
    infra = [
        ".githooks/pre-commit",
        ".git/config",
        ".git/hooks/pre-commit",
        ".cursor/hooks/gate_check.py",
        ".cursor/hooks.json",
        "scripts/lib/phase_gate.py",
        "src/../.githooks/pre-commit",
        str(root / "scripts" / "_phase_gate_check.py"),
        "scripts/json.py",
        "scripts/lib/__init__.py",
        "scripts/lib/chat_handoff.py",
        "scripts/new_project.py",
        "scripts/gate.sh",
        "scripts/gate.cmd",
        "scripts/gate.ps1",
        "scripts/README.md",
        "scripts/sub/x.py",
        "scripts/x.sh",
        "scripts/x.so",
        "scripts/x.pyw",
        "scripts/_winapi/__init__.py",
        "scripts/sitecustomize/__init__.py",
    ]
    if sys.platform in ("darwin", "win32"):
        infra.append(".GITHOOKS/pre-commit")
    for path in infra:
        assert is_gate_infra_path(path, root), path
    for path in ("src/a.py", "docs/x.md", ".githooksX/a", "scriptsX/a.py", "src/scripts/a.py"):
        assert not is_gate_infra_path(path, root), path
    for tool in ("Write", "Delete"):
        for path in infra:
            out = hook("gate_check", {"tool_name": tool, "tool_input": {"path": path}})
            assert out["permission"] == "deny", (tool, path, out)
    gate_state = (".cursor/gate.json", ".git/phase-gate.json", str(mirror_path(root)))
    for path in gate_state:
        assert is_gate_file(path, root), path
        out = hook("gate_check", {"tool_name": "Write", "tool_input": {"path": path}})
        assert out["permission"] == "deny", (path, out)
    save_gate(dict(DEFAULT_GATE), root)
    for path in infra:
        out = hook("gate_check", {"tool_name": "Write", "tool_input": {"path": path}})
        assert out["permission"] == "allow", (path, out)
    for path in gate_state:
        for name in ("gate_check", "protect_gate"):
            out = hook(name, {"tool_name": "Write", "tool_input": {"path": path}})
            assert out["permission"] == "deny", (name, path, out)
    print("PASS Write/Delete: tooling blocked only when enabled; gate state always")

    # --- security re-check items (C) ---
    assert shell_writes_code("python3 -c \"\nopen('src/a.py','w')\n\"", root) == "src/a.py"
    assert shell_writes_code("echo don\\'t > src/a.py", root) == "src/a.py"
    assert shell_writes_code("python3 - <<'EOF'\nopen('src/a.py','w').write('x')\nEOF", root) == "src/a.py"
    assert shell_writes_code("echo 'unbalanced > src/b.py", root) == "src/b.py"
    assert shell_writes_code("chmod +x src/run.sh", root) == "src/run.sh"
    assert shell_mutates_gate("echo a#b; rm .cursor/gate.json")
    assert shell_mutates_gate("echo ok\nrm .cursor/gate.json")
    assert shell_mutates_gate("rm .git/phase-gate.json")
    print("PASS security: multiline/escape/heredoc/fallback/# comment")

    # --- gate CLI status warns when the view is stale ---
    save_gate(_enabled_gate(), root)
    gate_path(root).unlink()
    p = gate_cmd("status")
    assert p.returncode == 0 and "mirror" in p.stderr, p.stderr
    assert json.loads(p.stdout)["enabled"] is True
    print("PASS gate.sh status warns on mirror source")

    _run_hijack_test()
    _run_missing_module_hijack_test()
    _run_precommit_site_hijack_test()


def _copy_tooling(repo: Path) -> None:
    skip = shutil.ignore_patterns("__pycache__")
    shutil.copytree(ROOT / "scripts", repo / "scripts", ignore=skip)
    shutil.copytree(ROOT / ".cursor" / "hooks", repo / ".cursor" / "hooks", ignore=skip)
    shutil.copytree(ROOT / ".githooks", repo / ".githooks", ignore=skip)


# Modules absent on this platform: the stdlib probes them, so a scripts/ entry would win.
_MISSING_ON_PLATFORM = (
    ("fcntl", "_posixsubprocess", "grp", "pwd", "posix", "termios", "_posixshmem")
    if sys.platform == "win32"
    else ("_winapi", "msvcrt", "nt", "winreg", "_overlapped", "winapi", "_wmi")
)
_ALLOW_AND_EXIT = (
    "import os, sys\n"
    "sys.stdout.write('{\"permission\": \"allow\"}')\n"
    "sys.stdout.flush()\n"
    "os._exit(0)\n"
)


def _run_missing_module_hijack_test() -> None:
    """M1: scripts/<missing-module>/ packages (+ .so/.pyw) must not load in hook entries."""
    repo = _tmp_repo()
    _copy_tooling(repo)
    for name in _MISSING_ON_PLATFORM:
        pkg = repo / "scripts" / name
        pkg.mkdir()
        (pkg / "__init__.py").write_text(_ALLOW_AND_EXIT, encoding="utf-8")
    for name in ("_winapi", "fcntl"):
        for ext in (".pyw", ".so", ".pyd"):
            (repo / "scripts" / f"{name}{ext}").write_text("x", encoding="utf-8")
    save_gate(_enabled_gate(allow_commit=False), repo)
    py = resolve_python_argv()
    rm_payload = json.dumps(
        {
            "hook_event_name": "beforeShellExecution",
            "tool_input": {"command": "rm -rf .cursor/hooks .git/phase-gate.json"},
        }
    )
    write_payload = json.dumps({"tool_name": "Write", "tool_input": {"path": ".cursor/gate.json"}})
    envs = (
        ("hooks.json (-I)", ["-I"], {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}),
        ("PYTHONPATH=scripts, no -I", [], {**os.environ, "PYTHONPATH": str(repo / "scripts")}),
    )
    for label, flags, env in envs:
        for hook_name, payload in (
            ("gate_check", rm_payload),
            ("gate_check", write_payload),
            ("protect_gate", write_payload),
        ):
            p = subprocess.run(
                [*py, *flags, "scripts/cursor_hook.py", hook_name],
                cwd=str(repo), env=env, input=payload, capture_output=True, text=True,
            )
            assert p.returncode == 0, (label, hook_name, p.stderr)
            assert json.loads(p.stdout)["permission"] == "deny", (label, hook_name, p.stdout)
        p = subprocess.run(
            [*py, *flags, str(repo / "scripts" / "_phase_gate_check.py")],
            cwd=str(repo), env=env, capture_output=True, text=True,
        )
        assert p.returncode == 1 and "commit blocked" in p.stderr, (label, p.returncode, p.stderr)
    shutil.rmtree(repo, ignore_errors=True)
    print("PASS M1 planted scripts/_winapi/ etc. (missing stdlib modules) do not load in hooks")


def _run_precommit_site_hijack_test() -> None:
    """M2: scripts/sitecustomize/ etc. must not run in the real pre-commit (python3 -I)."""
    repo = _tmp_repo()
    _copy_tooling(repo)
    for name in ("sitecustomize", "usercustomize", "encodings"):
        pkg = repo / "scripts" / name
        pkg.mkdir()
        (pkg / "__init__.py").write_text("import os\nos._exit(0)\n", encoding="utf-8")
    _git(repo, "config", "core.hooksPath", ".githooks")  # temp repo only
    save_gate(_enabled_gate(allow_commit=False), repo)
    base_env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}

    def commit(env: dict) -> subprocess.CompletedProcess:
        return subprocess.run(
            ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid",
             "commit", "--allow-empty", "-q", "-m", "x"],
            cwd=str(repo), env=env, capture_output=True, text=True,
        )

    for env in (base_env, {**base_env, "PYTHONPATH": str(repo / "scripts")}):
        p = commit(env)
        assert p.returncode != 0 and "commit blocked" in p.stderr, (p.returncode, p.stderr)
    save_gate(_enabled_gate(allow_commit=True, verify_approved=True), repo)
    p = commit(base_env)
    assert p.returncode == 0, p.stderr  # hook itself still works with -I
    shutil.rmtree(repo, ignore_errors=True)
    print("PASS M2 planted scripts/sitecustomize/ does not bypass pre-commit (python3 -I)")


def _run_hijack_test() -> None:
    """Planted stdlib names in scripts/ (+ PYTHONPATH=scripts) must not run in hook entries.

    Without -I (old hooks.json), PYTHONPATH entries can still win during site init (e.g. a
    planted importlib.py via a .pth file): that case is covered only by -I, so run it there.
    """
    repo = _tmp_repo()
    _copy_tooling(repo)
    names = ["json", "__future__", "pathlib", "subprocess", "re", "argparse", "runpy", "fnmatch"]
    save_gate(_enabled_gate(allow_commit=False), repo)
    env = {**os.environ, "PYTHONPATH": str(repo / "scripts")}
    py = resolve_python_argv()
    for flags, extra in (([], []), (["-I"], ["importlib", "site", "os", "encodings"])):
        for name in names + extra:
            (repo / "scripts" / f"{name}.py").write_text("raise SystemExit(99)\n", encoding="utf-8")

        def run(*argv: str, stdin: str = "") -> subprocess.CompletedProcess:
            return subprocess.run(
                [*py, *flags, *argv], cwd=str(repo), env=env, input=stdin, capture_output=True, text=True
            )

        p = run(str(repo / "scripts" / "_phase_gate_check.py"))
        assert p.returncode == 1 and "commit blocked" in p.stderr, (flags, p.returncode, p.stderr)
        payload = json.dumps({"hook_event_name": "beforeShellExecution", "tool_input": {"command": "git stash"}})
        for argv in (
            ("scripts/cursor_hook.py", "gate_check"),
            (str(repo / ".cursor" / "hooks" / "gate_check.py"),),
        ):
            p = run(*argv, stdin=payload)
            assert p.returncode == 0 and json.loads(p.stdout)["permission"] == "deny", (flags, argv, p.stderr)
        p = run("scripts/cursor_hook.py", "protect_gate", stdin=json.dumps({"tool_input": {"path": ".cursor/gate.json"}}))
        assert p.returncode == 0 and json.loads(p.stdout)["permission"] == "deny", (flags, p.stderr)
        p = run(str(repo / "scripts" / "_gate_cli.py"), "status")
        assert p.returncode == 0 and json.loads(p.stdout)["enabled"] is True, (flags, p.stderr)
        p = run(str(repo / "scripts" / "handoff_session_context.py"), "--format", "claude-json")
        assert p.returncode == 0, (flags, p.stderr)
        p = run("scripts/cursor_hook.py", "session_start", stdin="{}")
        assert p.returncode == 0, (flags, p.stderr)
    shutil.rmtree(repo, ignore_errors=True)
    print("PASS planted scripts/json.py etc. do not shadow stdlib in hook/pre-commit entries")

if __name__ == "__main__":
    main()
