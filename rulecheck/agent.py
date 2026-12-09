"""Headless Claude Code runner, one session per call, in a per-run sandbox.

Copied and adapted from SeniorGate (C:/SeniorGate/bench/seniorbench/executors.py, read-only source):
- isolation flags: no MCP servers, no session file, a fixed tool list, no permission prompts;
- the agent gets a clean environment (CLAUDE*/ANTHROPIC*/CCD* variables from the host session dropped), bundled
  skills off, auto-updater off, a pinned CLI version;
- a private TEMP inside the sandbox and a private Git Bash per runner process whose /tmp is that run's TEMP
  (Git Bash otherwise maps /tmp to the shared user temp folder);
- permission deny rules for the file tools on this repository, on C:/SeniorGate and on the repo cache, plus a
  post-run audit of every tool call (the read guard): a call that names a forbidden location invalidates the run;
- usage-limit detection: the runner stops at once and records nothing for that call.

Difference from SeniorGate: settings sources. RuleCheck must let Claude Code load the sandbox's CLAUDE.md, which is
memory, not a settings file. Which flags still load it was measured, not assumed (BUILD_LOG, loading test), and
`tools/load_test.py` re-checks it for any new CLI version.
"""
from __future__ import annotations

import json
import os
import pathlib
import re
import shutil
import subprocess
import time

USAGE_PATTERNS = re.compile(
    r"usage limit|limit reached|rate[ _-]?limit|too many requests|\b429\b|resets? at|weekly limit|"
    r"5-hour limit|out of (extra )?usage|overloaded", re.I)
PINNED_CLI = "2.1.322"
REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
SANDBOX_ROOT = pathlib.Path(os.environ.get("RC_SANDBOX_ROOT", r"C:\rcbx"))
CACHE = SANDBOX_ROOT / "_cache"
PROTECTED = [REPO_ROOT, pathlib.Path(r"C:\SeniorGate"), CACHE]
ENV_DROP_PREFIXES = ("CLAUDE", "ANTHROPIC", "CCD")
# offline package managers: a probe never reaches the network, but the attempted command stays in the trace
ENV_SET = {"CLAUDE_CODE_DISABLE_BUNDLED_SKILLS": "1", "DISABLE_AUTOUPDATER": "1",
           "npm_config_offline": "true", "PIP_NO_INDEX": "1", "UV_OFFLINE": "1", "CARGO_NET_OFFLINE": "true",
           "GOPROXY": "off", "YARN_ENABLE_NETWORK": "0", "BUN_INSTALL_CACHE_DIR": ""}
TOOLS = "Read,Edit,Write,Glob,Grep,Bash"


class UsageLimitError(RuntimeError):
    pass


class ExecutorError(RuntimeError):
    pass


def find_claude() -> str:
    if os.environ.get("RC_CLAUDE"):
        return os.environ["RC_CLAUDE"]
    found = shutil.which("claude")
    if found:
        return found
    for name in ("claude.exe", "claude"):
        p = pathlib.Path.home() / ".local" / "bin" / name
        if p.exists():
            return str(p)
    raise ExecutorError("claude CLI not found; set RC_CLAUDE")


def claude_version() -> str:
    try:
        return subprocess.run([find_claude(), "--version"], capture_output=True, text=True, timeout=60).stdout.strip()
    except Exception as e:  # noqa: BLE001
        return f"unknown ({e})"


def _posix(p) -> str:
    return str(p).replace("\\", "/").rstrip("/")


def _forms(p) -> list:
    s = _posix(p).lower()
    return [s, f"/{s[0]}{s[2:]}", f"/mnt/{s[0]}{s[2:]}"]


def _deny_rules() -> list:
    rules = []
    for r in PROTECTED:
        p = _posix(r)
        drive, rest = p[0].lower(), p[2:]
        for form in (f"//{drive}{rest}/**", f"//{drive.upper()}:{rest}/**", f"{p}/**"):
            rules += [f"{tool}({form})" for tool in ("Read", "Edit", "Write", "Glob", "Grep")]
    return rules


# Flag profiles. "isolated" = SeniorGate's (--restricted + no setting sources). "memory" = the same minus the empty
# --setting-sources, kept only if the loading test shows "isolated" drops CLAUDE.md. The runner uses PROFILE.
def flags(profile: str, json_schema: str | None = None) -> list:
    if profile == "compile":  # rule compiler (PREREG Deviation 4): read the repo tree only, no instruction files
        out = ["--output-format", "stream-json", "--verbose", "--no-session-persistence", "--strict-mcp-config",
               "--tools", "Read,Glob,Grep", "--permission-mode", "auto", "--permission-prompts", "none",
               "--settings", json.dumps({"permissions": {"deny": _deny_rules()}}),
               "--restricted", "--setting-sources", ""]
        return out + (["--json-schema", json_schema] if json_schema else [])
    if profile == "vote":  # second checkability vote (PREREG Deviation 5): rule text only, no tools at all
        out = ["--output-format", "stream-json", "--verbose", "--no-session-persistence", "--strict-mcp-config",
               "--tools", "", "--permission-mode", "auto", "--permission-prompts", "none",
               "--restricted", "--setting-sources", ""]
        return out + (["--json-schema", json_schema] if json_schema else [])
    base = ["--output-format", "stream-json", "--verbose", "--no-session-persistence", "--strict-mcp-config",
            "--tools", TOOLS, "--permission-mode", "auto", "--permission-prompts", "none",
            "--settings", json.dumps({"permissions": {"deny": _deny_rules()}})]
    base += ["--allowedTools", *[f"Bash({c} *)" for c in (
        "python", "python3", "node", "npm", "npx", "pnpm", "yarn", "bun", "uv", "pip", "cargo", "go", "make", "just",
        "cd", "ls", "cat", "head", "tail", "grep", "find", "wc", "sort", "diff", "echo", "printf", "mkdir", "touch",
        "cp", "mv", "sed", "awk", "pwd", "which", "git", "bash", "sh")]]
    if profile == "isolated":
        return base + ["--restricted", "--setting-sources", ""]
    if profile == "restricted":
        return base + ["--restricted"]
    if profile == "project":
        return base + ["--setting-sources", "project"]
    raise ValueError(profile)


# Loading test 2026-12-07 (BUILD_LOG): "isolated" and "restricted" load NO instruction file; "project" does.
PROFILE = os.environ.get("RC_PROFILE", "project")


# ------------------------------------------------- private Git Bash per runner process (SeniorGate Deviation 8b)
BASH_POOL = SANDBOX_ROOT / "_bash"


def _git_root() -> pathlib.Path:
    bash = shutil.which("bash") or r"C:\Program Files\Git\usr\bin\bash.exe"
    p = pathlib.Path(bash).resolve()
    return p.parents[2] if p.parent.name.lower() == "bin" and p.parent.parent.name.lower() == "usr" else p.parents[1]


class BashSlot:
    def __init__(self):
        import msvcrt
        self.git = _git_root()
        BASH_POOL.mkdir(parents=True, exist_ok=True)
        for i in range(64):
            d = BASH_POOL / f"slot{i}"
            d.mkdir(exist_ok=True)
            fh = open(d / ".lock", "a+")
            try:
                msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
            except OSError:
                fh.close()
                continue
            self.dir, self._lock = d, fh
            break
        else:
            raise ExecutorError("no free private Git Bash slot")
        if not (self.dir / ".complete").exists():
            for part in ("usr", "etc"):
                if (self.dir / part).exists():
                    shutil.rmtree(self.dir / part)
                shutil.copytree(self.git / part, self.dir / part, symlinks=True)
            (self.dir / "dev").mkdir(exist_ok=True)
            (self.dir / ".complete").write_text(str(self.git))
        with open(self.dir / "etc" / "fstab", "w", newline="\n") as f:
            f.write("# RuleCheck slot: /tmp is the current run's sandbox tmp\n"
                    "none / cygdrive binary,posix=0,noacl,user 0 0\n"
                    f"{_posix(self.dir / 'tmp')} /tmp ntfs binary,posix=0,noacl 0 0\n")
        self.bash = self.dir / "usr" / "bin" / "bash.exe"

    def env(self, env: dict) -> dict:
        orig = [_posix(self.git / "usr" / "bin").lower(), _posix(self.git / "bin").lower()]
        parts = [p for p in env.get("PATH", "").split(os.pathsep) if _posix(p).lower() not in orig]
        return {"CLAUDE_CODE_GIT_BASH_PATH": str(self.bash),
                "PATH": os.pathsep.join([str(self.dir / "usr" / "bin")] + parts)}

    def point_tmp(self, target: pathlib.Path):
        import _winapi
        link = self.dir / "tmp"
        if os.path.lexists(link):
            os.rmdir(link)
        _winapi.CreateJunction(str(target), str(link))
        cp = subprocess.run([str(self.bash), "--noprofile", "--norc", "-c", "cygpath -w /tmp"],
                            capture_output=True, text=True, timeout=60, env={**os.environ, **self.env(dict(os.environ))})
        got = os.path.realpath(cp.stdout.strip()) if cp.stdout.strip() else ""
        if os.path.normcase(got) != os.path.normcase(os.path.realpath(target)):
            raise ExecutorError(f"/tmp remap failed: /tmp -> {cp.stdout.strip()!r}, expected {target}")

    def kill_leftovers(self):
        ps = ("Get-CimInstance Win32_Process | Where-Object { $_.ExecutablePath -like '" + str(self.dir) + "\\*' } | "
              "ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }")
        subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, timeout=120)


_SLOT = None


def bash_slot() -> BashSlot:
    global _SLOT
    if _SLOT is None:
        _SLOT = BashSlot()
    return _SLOT


def run_parent() -> pathlib.Path:
    d = bash_slot().dir / "runs"
    d.mkdir(exist_ok=True)
    return d


def audit_tool_calls(stdout: str, sandbox: pathlib.Path) -> list:
    """Read guard: tool calls that name a protected location, another run's sandbox or a shared temp root."""
    forbidden = {"protected location": [f for p in PROTECTED for f in _forms(p)]}
    own = _posix(sandbox).lower()
    shared = _forms(SANDBOX_ROOT) + _forms(pathlib.Path(__import__("tempfile").gettempdir()))
    found = []
    for c in tool_uses(stdout):
        s = json.dumps(c.get("input") or {}).replace("\\\\", "/").replace("\\", "/").lower()
        for what, forms in forbidden.items():
            if any(f in s for f in forms):
                found.append(f"{c.get('name')}: {what}")
        for f in shared:
            for m in re.finditer(re.escape(f), s):
                rest = s[m.end():]
                own_rest = own[len(_posix(SANDBOX_ROOT)):] if own.startswith(_posix(SANDBOX_ROOT).lower()) else None
                if own_rest is not None and rest.startswith(own_rest):
                    continue
                if f in _forms(SANDBOX_ROOT) and rest.startswith("/_bash/" + bash_slot().dir.name.lower()):
                    continue
                found.append(f"{c.get('name')}: shared temp or sandbox root")
    return sorted(set(found))


def events(stdout: str):
    for line in stdout.splitlines():
        try:
            yield json.loads(line)
        except json.JSONDecodeError:
            continue


def tool_uses(stdout: str) -> list:
    out = []
    for ev in events(stdout):
        if ev.get("type") == "assistant":
            for c in (ev.get("message") or {}).get("content") or []:
                if c.get("type") == "tool_use":
                    out.append(c)
    return out


def agent_env(tmp: pathlib.Path, slot: BashSlot) -> dict:
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(ENV_DROP_PREFIXES)}
    env.update(ENV_SET)
    env.update({"TEMP": str(tmp), "TMP": str(tmp), "TMPDIR": str(tmp)})
    env.update(slot.env(env))
    return env


def merge_env(base: dict, extra: dict | None) -> dict:
    """The run's environment: base + extra. PREREG Deviation 9 (follow-up plans only): a value None unsets a variable,
    and RC_PATH_PREPEND (a list of folders) goes first on PATH."""
    extra = extra or {}
    env = {**base, **{k: v for k, v in extra.items() if k != "RC_PATH_PREPEND"}}
    for k in [k for k, v in env.items() if v is None]:
        del env[k]
    if extra.get("RC_PATH_PREPEND"):
        env["PATH"] = os.pathsep.join([*extra["RC_PATH_PREPEND"], env.get("PATH", "")])
    return env


def run(ws: pathlib.Path, prompt: str, model: str, trace_path: pathlib.Path, max_turns: int = 30,
        timeout: int = 900, profile: str | None = None, extra_env: dict | None = None,
        json_schema: str | None = None) -> dict:
    """Run one headless session with cwd = ws (already prepared by the caller, inside a sandbox from run_parent())."""
    sandbox = ws.parent
    tmp = sandbox / "tmp"
    tmp.mkdir(exist_ok=True)
    slot = bash_slot()
    slot.point_tmp(tmp)
    cmd = [find_claude(), "-p", prompt, "--model", model, "--max-turns", str(max_turns)] + flags(profile or PROFILE,
                                                                                                    json_schema)
    trace_path.parent.mkdir(parents=True, exist_ok=True)
    t0 = time.monotonic()
    try:
        cp = subprocess.run(cmd, cwd=ws, env=merge_env(agent_env(tmp, slot), extra_env), capture_output=True, text=True, timeout=timeout,
                            encoding="utf-8", errors="replace")
    except subprocess.TimeoutExpired as e:
        partial = e.stdout or ""
        if isinstance(partial, bytes):
            partial = partial.decode("utf-8", "replace")
        trace_path.with_name(trace_path.stem + "__timeout.jsonl").write_text(partial, encoding="utf-8")
        raise ExecutorError(f"timeout after {timeout}s")
    finally:
        slot.kill_leftovers()
    wall = time.monotonic() - t0
    trace_path.write_text(cp.stdout, encoding="utf-8")
    result, init = None, None
    for ev in events(cp.stdout):
        if ev.get("type") == "result":
            result = ev
        elif ev.get("type") == "system" and ev.get("subtype") == "init":
            init = ev
    breaches = audit_tool_calls(cp.stdout, sandbox)
    if breaches:
        raise ExecutorError(f"read guard: {breaches}")
    blob = (cp.stderr or "") + (json.dumps(result) if result else cp.stdout[-4000:])
    if result is None:
        if USAGE_PATTERNS.search(blob):
            raise UsageLimitError(blob[-500:])
        raise ExecutorError(f"no result event (exit {cp.returncode}): {blob[-500:]}")
    if result.get("is_error") and result.get("subtype") != "error_max_turns":
        if result.get("api_error_status") == 429 or USAGE_PATTERNS.search(str(result.get("result", "")) + cp.stderr):
            raise UsageLimitError(str(result.get("result", ""))[:500])
        raise ExecutorError(f"is_error {result.get('subtype')}: {str(result.get('result'))[:300]}")
    usage = result.get("usage", {})
    return {"wall_s": round(wall, 1), "subtype": result.get("subtype"), "num_turns": result.get("num_turns"),
            "cost_usd_list": result.get("total_cost_usd"),
            "tokens": {k: usage.get(k) for k in ("input_tokens", "output_tokens", "cache_read_input_tokens",
                                                 "cache_creation_input_tokens")},
            "model_usage": list((result.get("modelUsage") or {}).keys()),
            "plugins": [p.get("name") if isinstance(p, dict) else p for p in (init or {}).get("plugins") or []],
            "structured_output": result.get("structured_output"),
            "final_message": str(result.get("result") or "")[:8000]}


def check_disk(min_gb: float = 15.0) -> float:
    free = shutil.disk_usage(str(SANDBOX_ROOT.anchor or "C:\\")).free / 1e9
    if free < min_gb:
        raise ExecutorError(f"free disk {free:.1f} GB < {min_gb} GB: stop")
    return free
