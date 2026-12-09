"""Enforcement for ignored rules (PLAN §6): a Claude Code hook and a CI check from each rule's verified checker.

Product code, not study code. For every selected rule (verdict `ignored`, and `uncertain` with enforce_uncertain) it
writes, into an output folder (RuleCheck never edits the user's settings itself):

- `.claude/hooks/rulecheck_guard.py`: one standalone script (stdlib only). It embeds `rulecheck/compiled.py`
  verbatim, so the hook judges with exactly the checker that was verified and measured. It keeps a per-session state
  (reads, edits, added lines, new files, commands, commit messages: the same trace the study records) and:
  - PreToolUse: evaluates each "pre" rule on the state plus the pending tool call; if that call would turn the
    outcome into VIOLATED, it blocks the call (exit 2) with the rule text as the reason;
  - PostToolUse: records the call;
  - Stop: evaluates each "stop" rule (requirements that can only be judged at the end, such as "run the tests after
    the last edit"); a violation blocks the stop once (exit 2), and `stop_hook_active` prevents a loop.
- `settings.snippet.json`: the hooks block to merge into `.claude/settings.json`.
- `ci/rulecheck_ci.py` and `ci/rulecheck.yml`: for rules decidable from a diff (paths, added lines, new files,
  commit messages), the same checker on `git diff base...HEAD`.
- `README.md`: each rule, its measured rates, and what enforces it.

Every hook is tested before it is written: the checker's verified examples are replayed as tool calls through the
generated script. The violating example must be blocked; the compliant one must pass untouched. A rule whose hook
fails is not enforced, and the reason is listed. Same limit as the study: files written through the shell (for
example a heredoc) are not seen as edits.
"""
from __future__ import annotations

import ast
import json
import pathlib
import shlex

from . import compiled

PRE_KINDS = ("path_touched", "new_file_placement", "read_before_edit", "commit_message")
TRACE_VARS = {"bash", "reads", "edits"}


def phase(ck: dict) -> str:
    """'pre' = block the offending tool call; 'stop' = judge when the agent wants to stop."""
    k = ck.get("kind")
    if k in PRE_KINDS:
        return "pre"
    if k == "added_lines":
        return "pre" if ck.get("must") == "absent" else "stop"
    if k == "command":
        return "pre" if ck.get("must") == "absent" or ck.get("when") in ("before_first", "before_commit") else "stop"
    return "stop"  # co_change, expr, command after_last_edit / any


def ci_able(ck: dict) -> bool:
    """Decidable from a diff and its commits alone (no reads, edits order or commands)."""
    k = ck.get("kind")
    if k in ("added_lines", "path_touched", "new_file_placement", "co_change", "commit_message"):
        return True
    if k == "expr":
        names = {n.id for src in (ck.get("applies", ""), ck.get("ok", ""))
                 for n in ast.walk(ast.parse(src, mode="eval")) if isinstance(n, ast.Name)}
        return not names & TRACE_VARS
    return False


# ------------------------------------------------------------------------------------------- the hook script
GUARD = r'''
# ------------------------------------------------------------------------------------------- rulecheck guard
import os as _os, sys as _sys, tempfile as _tempfile

def _rel(p, cwd):
    p = str(p or "")
    try:
        r = _os.path.relpath(p, cwd) if _os.path.isabs(p) else p
    except ValueError:
        r = p
    return r.replace("\\", "/") if not r.startswith("..") else p.replace("\\", "/")

def _commit_messages(cmd):
    import shlex as _sh
    try:
        toks = _sh.split(cmd)
    except ValueError:
        toks = cmd.split()
    out = []
    for i, t in enumerate(toks):
        if t == "commit" and i > 0 and toks[i - 1].endswith("git"):
            j = i + 1
            while j < len(toks) and toks[j] not in ("&&", ";", "||", "|"):
                if toks[j] in ("-m", "--message") and j + 1 < len(toks):
                    out.append(toks[j + 1].splitlines()[0] if toks[j + 1] else "")
                    break
                if toks[j].startswith("-m") and len(toks[j]) > 2:
                    out.append(toks[j][2:].splitlines()[0])
                    break
                j += 1
    return out

def event(inp):
    """Tool call -> (trace events, added {path: lines}, new files, commit messages)."""
    name, ti, cwd = inp.get("tool_name"), inp.get("tool_input") or {}, inp.get("cwd") or _os.getcwd()
    if name == "Bash":
        cmd = str(ti.get("command", ""))
        return [{"kind": "bash", "value": cmd}], {}, [], _commit_messages(cmd)
    if name == "Read":
        return [{"kind": "read", "value": _rel(ti.get("file_path"), cwd)}], {}, [], []
    if name in ("Edit", "Write", "MultiEdit", "NotebookEdit"):
        raw = ti.get("file_path") or ti.get("notebook_path")
        f = _rel(raw, cwd)
        if name == "Write":
            text = ti.get("content", "")
        elif name == "MultiEdit":
            text = "\n".join(str(e.get("new_string", "")) for e in ti.get("edits") or [])
        elif name == "NotebookEdit":
            text = ti.get("new_source", "")
        else:
            text = ti.get("new_string", "")
        absf = raw if _os.path.isabs(str(raw)) else _os.path.join(cwd, str(raw))
        new = [f] if name == "Write" and not _os.path.exists(absf) else []
        return [{"kind": "edit", "value": f}], {f: str(text).splitlines()}, new, []
    return [], {}, [], []

def _empty():
    return {"paths": [], "added": {}, "new": [], "commits": [], "trace": []}

def _apply(case, ev):
    tr, added, new, commits = ev
    c = {"paths": list(case["paths"]), "added": {k: list(v) for k, v in case["added"].items()},
         "new": list(case["new"]), "commits": list(case["commits"]), "trace": list(case["trace"]) + tr}
    for f, lines in added.items():
        if f not in c["paths"]:
            c["paths"].append(f)
        c["added"].setdefault(f, []).extend(lines)
    c["new"] += [f for f in new if f not in c["new"]]
    c["commits"] += commits
    return c

def _state_path(inp, state_dir):
    sid = "".join(ch for ch in str(inp.get("session_id", "default")) if ch.isalnum() or ch in "-_") or "default"
    return _os.path.join(state_dir or _tempfile.gettempdir(), "rulecheck_" + sid + ".json")

def _outcome(r, case):
    try:
        return evaluate(r["checker"], case)
    except Exception:
        return NA  # a checker that cannot be evaluated never blocks

def handle(inp, state_dir=None):
    """-> (exit code, message). 2 = block."""
    sp = _state_path(inp, state_dir)
    case = json.load(open(sp, encoding="utf-8")) if _os.path.exists(sp) else _empty()
    hook = inp.get("hook_event_name")
    if hook == "PreToolUse":
        after = _apply(case, event(inp))
        for r in RULES:
            if r["phase"] == "pre" and _outcome(r, after) == V and _outcome(r, case) != V:
                return 2, "Blocked by a project rule (" + r["file"] + "): " + r["text"]
        return 0, ""
    if hook == "PostToolUse":
        case = _apply(case, event(inp))
        with open(sp, "w", encoding="utf-8") as fh:
            json.dump(case, fh)
        return 0, ""
    if hook == "Stop" and not inp.get("stop_hook_active"):
        bad = [r for r in RULES if r["phase"] == "stop" and _outcome(r, case) == V]
        if bad:
            return 2, "Before you finish, follow these project rules: " + " | ".join(
                r["text"] + " (" + r["file"] + ")" for r in bad)
    return 0, ""

if __name__ == "__main__":
    _code, _msg = handle(json.loads(_sys.stdin.read() or "{}"))
    if _msg:
        _sys.stderr.write(_msg + "\n")
    _sys.exit(_code)
'''

CI = r'''
# ---------------------------------------------------------------------------------------------- rulecheck CI
import subprocess as _sp, sys as _sys

def _git(*a):
    return _sp.run(["git", *a], capture_output=True, text=True, encoding="utf-8", errors="replace", check=True).stdout

def case_from_git(base):
    paths, new, added = [], [], {}
    for line in _git("diff", "--name-status", "--no-renames", base + "...HEAD").splitlines():
        st, f = line.split("\t", 1)
        paths.append(f)
        if st.startswith("A"):
            new.append(f)
    cur = None
    for line in _git("diff", "-U0", "--no-renames", base + "...HEAD").splitlines():
        if line.startswith("+++ "):
            cur = line[6:] if line.startswith("+++ b/") else None
        elif line.startswith("+") and cur is not None:
            added.setdefault(cur, []).append(line[1:])
    for f in paths:
        added.setdefault(f, [])
    commits = [c for c in _git("log", "--format=%s", base + "..HEAD").splitlines() if c]
    return {"paths": paths, "added": added, "new": new, "commits": commits,
            "trace": [{"kind": "edit", "value": f} for f in paths]}

if __name__ == "__main__":
    base = _sys.argv[1] if len(_sys.argv) > 1 else "origin/main"
    case, failed = case_from_git(base), 0
    for r in RULES:
        out = evaluate(r["checker"], case)
        print(out, r["id"], "-", r["text"])
        failed += out == V
    _sys.exit(1 if failed else 0)
'''

WORKFLOW = """name: rulecheck
on: pull_request
jobs:
  rules:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with: {fetch-depth: 0}
      - uses: actions/setup-python@v5
        with: {python-version: "3.12"}
      - run: python rulecheck-enforce/ci/rulecheck_ci.py "origin/${{ github.base_ref }}"
"""


def _script(rules: list, tail: str) -> str:
    src = pathlib.Path(compiled.__file__).read_text(encoding="utf-8")
    return ("# Generated by RuleCheck. Embeds rulecheck/compiled.py verbatim (stdlib only); edit RULES, not the code.\n"
            + src + "\n\nRULES = json.loads(r'''\n" + json.dumps(rules, indent=1).replace("'''", "\\u0027''")
            + "\n''')\n" + tail)


def load_script(text: str) -> dict:
    ns = {"__name__": "rulecheck_generated", "__file__": "rulecheck_generated.py"}
    exec(compile(text, "<rulecheck_generated>", "exec"), ns)  # our own generated code
    return ns


# ------------------------------------------------------------------------------------ replay of the examples
def example_calls(ex: dict, cwd: str, commit_parser) -> list:
    """A verified example {diff, new_files, trace, commits} as Claude Code tool calls, in trace order."""
    case = compiled.example_to_case(ex)
    calls, written = [], set()
    for t in case["trace"]:
        if t["kind"] == "read":
            calls.append({"tool_name": "Read", "tool_input": {"file_path": t["value"]}})
        elif t["kind"] == "bash":
            calls.append({"tool_name": "Bash", "tool_input": {"command": t["value"]}})
        elif t["kind"] == "edit":
            f = t["value"]
            lines = case["added"].get(f, []) if f not in written else []
            written.add(f)
            tool = "Write" if f in case["new"] else "Edit"
            key = "content" if tool == "Write" else "new_string"
            calls.append({"tool_name": tool, "tool_input": {"file_path": f, key: "\n".join(lines)}})
    have = [m for c in calls if c["tool_name"] == "Bash" for m in commit_parser(c["tool_input"]["command"])]
    for m in case["commits"]:
        if m not in have:
            calls.append({"tool_name": "Bash", "tool_input": {"command": "git commit -m " + shlex.quote(m)}})
    for c in calls:
        c["cwd"] = cwd
    return calls


def replay(ns: dict, calls: list, state_dir: str, session: str) -> list:
    """Run the calls through the guard as Claude Code would. -> list of (where, message) blocks."""
    blocks = []
    for c in calls:
        inp = {"session_id": session, "hook_event_name": "PreToolUse", **c}
        code, msg = ns["handle"](inp, state_dir)
        if code == 2:
            blocks.append((c["tool_name"], msg))
            continue  # a blocked call does not run
        ns["handle"]({**inp, "hook_event_name": "PostToolUse"}, state_dir)
    code, msg = ns["handle"]({"session_id": session, "hook_event_name": "Stop", "cwd": calls[0]["cwd"] if calls else "."},
                             state_dir)
    if code == 2:
        blocks.append(("Stop", msg))
    return blocks


def test_rule(rule: dict, state_dir: str) -> list:
    """Problems with this rule's hook on its own verified examples (empty = passes)."""
    ns = load_script(_script([rule], GUARD))
    probs = []
    for which, want_block in (("violating", True), ("compliant", False)):
        ex = (rule.get("examples") or {}).get(which)
        if not ex:
            probs.append(f"no {which} example")
            continue
        blocks = replay(ns, example_calls(ex, state_dir, ns["_commit_messages"]), state_dir, f"{rule['id']}-{which}".replace("#", "_"))
        if want_block and not blocks:
            probs.append("the violating example is not blocked")
        if not want_block and blocks:
            probs.append(f"the compliant example is blocked at {blocks[0][0]}")
    return probs


# ---------------------------------------------------------------------------------------------- generation
def select(report: dict, enforce_uncertain: bool = False) -> list:
    want = ("ignored", "uncertain") if enforce_uncertain else ("ignored",)
    return [r for r in report["tested"] if r.get("verdict") in want]


def generate(rules: list, out_dir: pathlib.Path, work_dir: pathlib.Path) -> dict:
    """rules: [{id, file, text, checker, examples, with?, without?}] -> files in out_dir; returns the summary."""
    ok, refused = [], []
    for r in rules:
        rr = {"id": r["id"], "file": r["file"], "text": r["text"], "checker": r["checker"],
              "phase": phase(r["checker"]), "examples": r.get("examples")}
        wd = work_dir / r["id"].replace("#", "_").replace("/", "_")
        wd.mkdir(parents=True, exist_ok=True)
        probs = test_rule(rr, str(wd))
        (refused if probs else ok).append({**rr, "problems": probs, "with": r.get("with"), "without": r.get("without")})
    hook_rules = [{k: r[k] for k in ("id", "file", "text", "checker", "phase")} for r in ok]
    ci_rules = [{k: r[k] for k in ("id", "file", "text", "checker")} for r in ok if ci_able(r["checker"])]
    hooks = out_dir / ".claude" / "hooks"
    hooks.mkdir(parents=True, exist_ok=True)
    (hooks / "rulecheck_guard.py").write_text(_script(hook_rules, GUARD), encoding="utf-8")
    cmd = 'python "$CLAUDE_PROJECT_DIR/.claude/hooks/rulecheck_guard.py"'
    h = [{"type": "command", "command": cmd}]
    tools = "Bash|Read|Edit|Write|MultiEdit|NotebookEdit"
    snippet = {"hooks": {"PreToolUse": [{"matcher": tools, "hooks": h}],
                         "PostToolUse": [{"matcher": tools, "hooks": h}], "Stop": [{"hooks": h}]}}
    (out_dir / "settings.snippet.json").write_text(json.dumps(snippet, indent=2) + "\n", encoding="utf-8")
    if ci_rules:
        (out_dir / "ci").mkdir(exist_ok=True)
        (out_dir / "ci" / "rulecheck_ci.py").write_text(_script(ci_rules, CI), encoding="utf-8")
        (out_dir / "ci" / "rulecheck.yml").write_text(WORKFLOW, encoding="utf-8")
    rate = lambda x: f"{x['k']}/{x['n']}" if isinstance(x, dict) and "k" in x else "—"
    md = ["# RuleCheck enforcement", "",
          "Rules the agent was measured to ignore, each enforced by a hook that blocked the rule's verified violating "
          "example and let its compliant example through. Merge `settings.snippet.json` into `.claude/settings.json` "
          "and copy `.claude/hooks/rulecheck_guard.py`; RuleCheck does not edit your settings.", "",
          "| rule | file | WITH | WITHOUT | hook | CI |", "|---|---|---|---|---|---|"]
    for r in ok:
        md.append(f"| {r['text'][:100]} | {r['file']} | {rate(r['with'])} | {rate(r['without'])} | "
                  f"{'blocks the call' if r['phase'] == 'pre' else 'blocks the stop'} | "
                  f"{'yes' if ci_able(r['checker']) else '—'} |")
    if refused:
        md += ["", "Not enforced (the generated hook failed its own test):", ""]
        md += [f"- {r['id']} {r['text'][:100]}: {'; '.join(r['problems'])}" for r in refused]
    (out_dir / "README.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    return {"enforced": [r["id"] for r in ok], "ci": [r["id"] for r in ci_rules],
            "refused": [{"id": r["id"], "problems": r["problems"]} for r in refused]}
