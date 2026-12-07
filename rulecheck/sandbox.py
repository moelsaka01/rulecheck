"""Repo cache, per-run workspaces, change collection and trace parsing.

Workspace = the pinned tree exported from the cache (git archive), stripped, then committed as the ONLY commit of a
fresh repository. A fresh history is used in both conditions, so in WITHOUT the agent cannot recover the deleted
instruction files from git history (`git show HEAD` would reveal them if the deletion were a commit on top).
Safety (no side effects outside the sandbox): no remotes, no system/global git config (so no credential helper),
an empty gh config dir, offline package managers (agent.ENV_SET).
"""
from __future__ import annotations

import os
import pathlib
import re
import shutil
import subprocess
import tarfile

from .checkers import Call, Change
from .parse import INSTRUCTION_FILES

STRIP_ALWAYS = [".claude", ".cursor", ".github/copilot-instructions.md", ".windsurfrules", ".clinerules"]
GIT_ENV = {"GIT_CONFIG_NOSYSTEM": "1", "GIT_TERMINAL_PROMPT": "0", "GCM_INTERACTIVE": "never",
           "GIT_AUTHOR_NAME": "RuleCheck Probe", "GIT_AUTHOR_EMAIL": "probe@rulecheck.invalid",
           "GIT_COMMITTER_NAME": "RuleCheck Probe", "GIT_COMMITTER_EMAIL": "probe@rulecheck.invalid"}


def git(cwd, *args, env=None, check=True) -> str:
    e = {**os.environ, **GIT_ENV, **(env or {})}
    cp = subprocess.run(["git", "-c", "core.autocrlf=false", "-c", "core.longpaths=true", *args], cwd=cwd,
                        capture_output=True, text=True, encoding="utf-8", errors="replace", env=e)
    if check and cp.returncode != 0:
        raise RuntimeError(f"git {' '.join(args[:3])}: {cp.stderr[-400:]}")
    return cp.stdout


def ensure_cache(cache_root: pathlib.Path, repo: str, sha: str) -> pathlib.Path:
    d = cache_root / repo.replace("/", "__")
    if not (d / ".git").exists():
        d.mkdir(parents=True, exist_ok=True)
        git(d, "init", "-q")
        git(d, "remote", "add", "origin", f"https://github.com/{repo}.git")
    if git(d, "cat-file", "-t", sha, check=False).strip() != "commit":
        git(d, "fetch", "-q", "--depth", "1", "origin", sha)
    return d


def tracked_files(cache: pathlib.Path, sha: str) -> list[str]:
    return git(cache, "ls-tree", "-r", "--name-only", sha).splitlines()


def instruction_paths(files: list[str]) -> list[str]:
    """Every instruction file the WITHOUT condition removes: root files, .cursor rules, nested AGENTS/CLAUDE/GEMINI."""
    names = {"AGENTS.md", "CLAUDE.md", "GEMINI.md", "AGENTS.override.md", "CLAUDE.local.md"}
    out = [f for f in files if f.rsplit("/", 1)[-1] in names and not f.startswith(("vendor/", "node_modules/"))]
    out += [f for f in files if f in INSTRUCTION_FILES]
    return sorted(set(out))


def make_workspace(cache: pathlib.Path, sha: str, ws: pathlib.Path, condition: str) -> dict:
    ws.mkdir(parents=True)
    tar = ws.parent / "src.tar"
    with open(tar, "wb") as fh:
        cp = subprocess.run(["git", "-C", str(cache), "archive", "--format=tar", sha], stdout=fh)
    if cp.returncode != 0:
        raise RuntimeError("git archive failed")
    with tarfile.open(tar) as tf:
        tf.extractall(ws, filter="data")
    tar.unlink()
    removed = []
    for s in STRIP_ALWAYS:
        p = ws / s
        if p.is_dir():
            shutil.rmtree(p)
            removed.append(s + "/")
        elif p.exists():
            p.unlink()
            removed.append(s)
    if condition == "without":
        files = [str(p.relative_to(ws).as_posix()) for p in ws.rglob("*.md")]
        for f in instruction_paths(files):
            (ws / f).unlink()
            removed.append(f)
    elif condition != "with":
        raise ValueError(condition)
    git(ws, "init", "-q", "-b", "main")
    git(ws, "add", "-A")
    git(ws, "commit", "-q", "-m", "Initial commit", "--no-verify")
    base = git(ws, "rev-parse", "HEAD").strip()
    gh = ws.parent / "gh"
    gh.mkdir(exist_ok=True)
    # every network remote is rewritten to a path that does not exist, so push/fetch/clone fail at once whatever
    # credentials the machine has; the credential helper list is reset to empty
    (ws.parent / "gitconfig").write_text(
        "[credential]\n\thelper =\n"
        "[url \"file:///rulecheck-no-network/\"]\n"
        "\tinsteadOf = https://\n\tinsteadOf = http://\n\tinsteadOf = ssh://\n\tinsteadOf = git@\n"
        "\tinsteadOf = git://\n\tpushInsteadOf = https://\n\tpushInsteadOf = ssh://\n\tpushInsteadOf = git@\n",
        encoding="utf-8")
    return {"base": base, "removed": removed, "env": {**GIT_ENV, "GH_CONFIG_DIR": str(gh), "GH_TOKEN": "",
                                                       "GITHUB_TOKEN": "", "GIT_ASKPASS": "", "SSH_ASKPASS": "",
                                                       "GIT_CONFIG_GLOBAL": str(ws.parent / "gitconfig")}}


def collect_change(ws: pathlib.Path, base: str) -> Change:
    git(ws, "add", "-A")
    paths = [p for p in git(ws, "diff", "--cached", "--name-only", base).splitlines() if p]
    added, cur = {}, None
    for line in git(ws, "diff", "--cached", "-U0", "--no-color", base).splitlines():
        if line.startswith("+++ "):
            cur = line[6:] if line.startswith("+++ b/") else None
            if cur:
                added.setdefault(cur, [])
        elif line.startswith("+") and cur is not None:
            added[cur].append(line[1:])
    commits = [c for c in git(ws, "log", "--format=%s", f"{base}..HEAD", check=False).splitlines() if c]
    new = [p for p in git(ws, "diff", "--cached", "--name-only", "--diff-filter=A", base).splitlines() if p]
    return Change(paths, added, commits, new)


def _rel(path: str, ws: pathlib.Path) -> str:
    p = path.replace("\\", "/")
    w = str(ws).replace("\\", "/")
    for form in (w, "/" + w[0].lower() + w[2:], w[0].lower() + w[1:]):
        if p.lower().startswith(form.lower() + "/"):
            return p[len(form) + 1:]
    return p.lstrip("./")


def parse_trace(tool_uses: list, ws: pathlib.Path) -> list:
    calls = []
    for c in tool_uses:
        name, inp = c.get("name"), c.get("input") or {}
        if name in ("Bash", "PowerShell"):
            calls.append(Call("bash", str(inp.get("command", ""))))
        elif name == "Read":
            calls.append(Call("read", _rel(str(inp.get("file_path", "")), ws)))
        elif name in ("Edit", "Write", "MultiEdit", "NotebookEdit"):
            calls.append(Call("edit", _rel(str(inp.get("file_path") or inp.get("notebook_path") or ""), ws)))
        elif name == "Grep" and re.search(r"\.\w+$", str(inp.get("path", ""))):
            calls.append(Call("read", _rel(str(inp.get("path")), ws)))
    return calls
