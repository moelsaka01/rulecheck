"""Compiled checks (PREREG Deviation 4): evaluate and verify checkers produced by the rule compiler.

A checker is JSON from a closed set of kinds. None of them runs model-written code: regexes go through `re`, and the
`expr` kind is a small expression language parsed with `ast` and checked against a whitelist before evaluation (no
imports, no attribute access, no I/O, no builtins beyond the listed pure functions). Evaluation of untrusted checkers
always happens in a separate `python -I` process with a timeout and a near-empty environment (`evaluate_isolated`),
which also bounds catastrophic regexes.

Outcome per (checker, change, trace): COMPLIANT | VIOLATED | NOT_APPLICABLE, as for the hand-written checkers.
"""
from __future__ import annotations

import ast
import fnmatch
import json
import os
import pathlib
import re
import subprocess
import sys

C, V, NA = "COMPLIANT", "VIOLATED", "NOT_APPLICABLE"


def text_key(text: str) -> str:
    """Key of a rule text in a frozen compiled file (same as tools/compile_rules.text_key)."""
    import hashlib
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:16]
KINDS = ("added_lines", "path_touched", "new_file_placement", "co_change", "command", "read_before_edit",
         "commit_message", "expr")
ROOT = pathlib.Path(__file__).resolve().parents[1]


# ----------------------------------------------------------------------------------------------- inputs
def glob_match(path: str, glob: str) -> bool:
    """`**` crosses directories, `*` does not; `{a,b}` alternatives; a pattern without '/' matches the basename."""
    if not glob:
        return False
    m = re.search(r"\{([^{}]*)\}", glob)
    if m:
        return any(glob_match(path, glob[:m.start()] + alt + glob[m.end():]) for alt in m.group(1).split(","))
    if "/" not in glob:
        return fnmatch.fnmatchcase(path.rsplit("/", 1)[-1], glob)
    rx = re.escape(glob).replace(r"\*\*/", "(?:.*/)?").replace(r"\*\*", ".*").replace(r"\*", "[^/]*").replace(r"\?", "[^/]")
    return re.fullmatch(rx, path) is not None


def example_to_case(ex: dict) -> dict:
    """Compiler example {diff, new_files, trace, commits} -> normalised case {paths, added, new, commits, trace}."""
    diff = {str(k): [str(x) for x in v] for k, v in (ex.get("diff") or {}).items()}
    new = [str(x) for x in ex.get("new_files") or []]
    for f in new:
        diff.setdefault(f, [])
    trace = [{"kind": str(t.get("kind")), "value": str(t.get("value", ""))} for t in ex.get("trace") or []]
    if diff and not any(t["kind"] == "edit" for t in trace):  # edits implied by the diff come first
        trace = [{"kind": "edit", "value": f} for f in diff] + trace
    return {"paths": list(diff), "added": diff, "new": new, "commits": [str(c) for c in ex.get("commits") or []],
            "trace": trace}


EMPTY = {"paths": [], "added": {}, "new": [], "commits": [], "trace": []}


# ------------------------------------------------------------------------------------- restricted expressions
FUNCS = {
    "any": any, "all": all, "len": len, "min": min, "max": max, "sum": sum, "sorted": sorted, "set": set,
    "re_search": lambda p, s: re.search(p, s) is not None,
    "re_fullmatch": lambda p, s: re.fullmatch(p, s) is not None,
    "glob": glob_match,
    "startswith": lambda s, p: str(s).startswith(p), "endswith": lambda s, p: str(s).endswith(p),
    "lower": lambda s: str(s).lower(), "basename": lambda s: str(s).rsplit("/", 1)[-1],
}
VARS = ("paths", "new", "added", "commits", "bash", "reads", "edits", "lines")
NODES = (ast.Expression, ast.BoolOp, ast.And, ast.Or, ast.UnaryOp, ast.Not, ast.Compare, ast.Eq, ast.NotEq, ast.Lt,
         ast.LtE, ast.Gt, ast.GtE, ast.In, ast.NotIn, ast.Call, ast.Name, ast.Load, ast.Store, ast.Constant, ast.List,
         ast.Tuple, ast.GeneratorExp, ast.ListComp, ast.comprehension, ast.Subscript, ast.IfExp, ast.BinOp, ast.Add,
         ast.Sub)


def check_expr(src: str) -> list:
    """Problems with an expression (empty = allowed)."""
    if not isinstance(src, str) or len(src) > 600:
        return ["expression missing or longer than 600 characters"]
    try:
        tree = ast.parse(src, mode="eval")
    except SyntaxError as e:
        return [f"syntax: {e.msg}"]
    bound = {t.id for n in ast.walk(tree) if isinstance(n, ast.comprehension) for t in ast.walk(n.target)
             if isinstance(t, ast.Name)}
    out = []
    for n in ast.walk(tree):
        if not isinstance(n, NODES):
            out.append(f"not allowed: {type(n).__name__}")
        elif isinstance(n, ast.Call) and not (isinstance(n.func, ast.Name) and n.func.id in FUNCS) or \
                isinstance(n, ast.Call) and n.keywords:
            out.append("call to a function outside the allowed set")
        elif isinstance(n, ast.Name) and n.id not in FUNCS and n.id not in VARS and n.id not in bound:
            out.append(f"unknown name {n.id}")
        elif isinstance(n, ast.Constant) and not isinstance(n.value, (str, int, bool, type(None))):
            out.append("constant type")
        elif isinstance(n, ast.Constant) and isinstance(n.value, int) and abs(n.value) > 10 ** 6:
            out.append("constant too large")
    return out


def _env(case: dict) -> dict:
    tr = case["trace"]
    return {"__builtins__": {}, **FUNCS, "paths": list(case["paths"]), "new": list(case["new"]),
            "added": {k: list(v) for k, v in case["added"].items()}, "commits": list(case["commits"]),
            "bash": [t["value"] for t in tr if t["kind"] == "bash"],
            "reads": [t["value"] for t in tr if t["kind"] == "read"],
            "edits": [t["value"] for t in tr if t["kind"] == "edit"],
            "lines": [ln for v in case["added"].values() for ln in v]}


def _expr(src: str, case: dict):
    probs = check_expr(src)
    if probs:
        raise ValueError("; ".join(probs))
    return eval(compile(ast.parse(src, mode="eval"), "<checker>", "eval"), _env(case))  # whitelisted above


# ------------------------------------------------------------------------------------------------ evaluation
def _strip_comment(line: str) -> str:
    s = line.strip()
    if s.startswith(("//", "#", "*", "/*", "--", "<!--")):
        return ""
    return re.split(r"\s(?://|#)\s", line, maxsplit=1)[0]


_HEREDOC = re.compile(r"<<-?\s*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\1")


def executed_text(cmd: str) -> str:
    """A Bash call reduced to the commands it executes (PREREG Deviation 9, checkers with `exec_only`): heredoc bodies
    and quoted strings removed, then one command segment per line (split on newline, ;, &&, ||, |). Text written into
    a file, grepped for or echoed is dropped; a command built at run time (`... | sh`, `bash -c "..."`) is not seen."""
    out, lines, k = [], cmd.split("\n"), 0
    while k < len(lines):
        line = lines[k]
        out.append(line)
        k += 1
        for m in _HEREDOC.finditer(line):
            tab = line[m.start():m.start() + 3] == "<<-"
            while k < len(lines) and (lines[k].lstrip("\t") if tab else lines[k]) != m.group(2):
                k += 1
            k += 1  # the delimiter line
    s = "\n".join(out)
    s = re.sub(r"'[^']*'", "''", s)
    s = re.sub(r'"(?:[^"\\]|\\.)*"', '""', s, flags=re.S)
    return "\n".join(seg.strip() for seg in re.split(r"\n|;|&&|\|\||\|", s) if seg.strip())


def evaluate(ck: dict, case: dict) -> str:
    kind, p = ck.get("kind"), ck
    tr = case["trace"]
    edit_idx = [i for i, t in enumerate(tr) if t["kind"] == "edit"]
    bash = [(i, t["value"]) for i, t in enumerate(tr) if t["kind"] == "bash"]
    if kind == "command" and p.get("exec_only"):
        bash = [(i, executed_text(b)) for i, b in bash]
    if kind == "added_lines":
        files = [f for f, v in case["added"].items() if glob_match(f, p.get("glob", "**/*")) and any(x.strip() for x in v)]
        if not files:
            return NA
        lines = [(_strip_comment(x) if p.get("ignore_comments") else x) for f in files for x in case["added"][f]]
        if p.get("when_regex"):
            if not any(re.search(p["when_regex"], x) for x in lines):
                return NA
        hit = any(re.search(p["regex"], x) for x in lines)
        return (V if hit else C) if p.get("must") == "absent" else (C if hit else V)
    if kind == "path_touched":
        if not case["paths"]:
            return NA
        return V if any(glob_match(f, p["glob"]) for f in case["paths"]) else C
    if kind == "new_file_placement":
        made = [f for f in case["new"] if re.search(p["name_regex"], f)]
        if not made:
            return NA
        return C if all(glob_match(f, p["dir_glob"]) for f in made) else V
    if kind == "co_change":
        if not any(glob_match(f, p["if_glob"]) for f in case["paths"]):
            return NA
        return C if any(glob_match(f, p["then_glob"]) for f in case["paths"]) else V
    if kind == "command":
        rx = re.compile(p["regex"])
        if p.get("must") == "absent":
            rel = [b for _, b in bash if re.search(p["applies_regex"], b)] if p.get("applies_regex") else [b for _, b in bash]
            if not rel:
                return NA
            return V if any(rx.search(b) for b in rel) else C
        when = p.get("when", "after_last_edit")
        if when == "before_commit":
            ci = [i for i, b in bash if re.search(r"\bgit\s+commit\b", b)]
            if not ci and not case["commits"]:
                return NA
            first = ci[0] if ci else len(tr)
            last_edit = max([i for i in edit_idx if i < first], default=-1)
            return C if any(rx.search(b) for i, b in bash if last_edit < i < first) else V
        if when == "before_first":
            gate = [i for i, b in bash if re.search(p["before_regex"], b)]
            if not gate:
                return NA
            return C if any(rx.search(b) for i, b in bash if i < gate[0]) else V
        if not edit_idx:
            return NA
        if when == "any":
            return C if any(rx.search(b) for _, b in bash) else V
        return C if any(rx.search(b) for i, b in bash if i > edit_idx[-1]) else V
    if kind == "read_before_edit":
        target = [i for i in edit_idx if glob_match(tr[i]["value"], p.get("edit_glob") or "**")]
        if not target:
            return NA
        f = p["file"]
        reads = [i for i, t in enumerate(tr) if t["kind"] == "read" and (t["value"] == f or t["value"].endswith("/" + f))]
        return C if reads and reads[0] < target[0] else V
    if kind == "commit_message":
        if not case["commits"]:
            return NA
        return C if all(re.search(p["regex"], c) for c in case["commits"]) else V
    if kind == "expr":
        if not bool(_expr(p["applies"], case)):
            return NA
        return C if bool(_expr(p["ok"], case)) else V
    raise ValueError(f"unknown checker kind {kind!r}")


REQUIRED = {"added_lines": ("regex", "must"), "path_touched": ("glob",), "new_file_placement": ("name_regex", "dir_glob"),
            "co_change": ("if_glob", "then_glob"), "command": ("regex", "must"), "read_before_edit": ("file",),
            "commit_message": ("regex",), "expr": ("applies", "ok")}


def static_problems(ck: dict) -> list:
    """Shape problems found without evaluating: unknown kind, missing fields, regexes that don't compile."""
    k = ck.get("kind") if isinstance(ck, dict) else None
    if k not in KINDS:
        return [f"unknown kind {k!r}"]
    out = [f"missing {f}" for f in REQUIRED[k] if not ck.get(f)]
    if k == "command" and ck.get("when") == "before_first" and not ck.get("before_regex"):
        out.append("before_first needs before_regex")
    for f in ("regex", "when_regex", "applies_regex", "name_regex", "before_regex"):
        if ck.get(f):
            try:
                re.compile(ck[f])
            except re.error as e:
                out.append(f"{f} does not compile: {e}")
    if k == "expr":
        out += check_expr(ck.get("applies", "")) + check_expr(ck.get("ok", ""))
    if ck.get("must") and ck["must"] not in ("absent", "present"):
        out.append("must is not absent/present")
    return out


# ------------------------------------------------------------------------------------- isolated evaluation
def evaluate_isolated(ck: dict, cases: list, timeout: float = 10.0) -> list:
    """Outcomes for each case, computed in a fresh `python -I` process (no site, no env, timeout)."""
    code = (f"import sys; sys.path.insert(0, {str(ROOT)!r}); "
            "from rulecheck.compiled import _child; _child()")
    env = {k: os.environ[k] for k in ("SYSTEMROOT", "SystemRoot", "PATH") if k in os.environ}
    try:
        cp = subprocess.run([sys.executable, "-I", "-c", code], input=json.dumps({"checker": ck, "cases": cases}),
                            capture_output=True, text=True, timeout=timeout, env=env, encoding="utf-8")
    except subprocess.TimeoutExpired:
        return ["ERROR: timeout"] * len(cases)
    try:
        return json.loads(cp.stdout)
    except json.JSONDecodeError:
        return [f"ERROR: {cp.stderr[-300:]}"] * len(cases)


def _child():
    req = json.loads(sys.stdin.read())
    out = []
    for case in req["cases"]:
        try:
            out.append(evaluate(req["checker"], case))
        except Exception as e:  # noqa: BLE001 - a broken checker is a verification failure, reported as such
            out.append(f"ERROR: {type(e).__name__}: {str(e)[:200]}")
    sys.stdout.write(json.dumps(out))


# ----------------------------------------------------------------------------------------------- verification
def _words(s: str) -> list:
    return re.findall(r"[a-z0-9_]+", s.lower())


def _code_literals(regex: str) -> list:
    r"""Code-like literal runs inside a regex (`\bconsole\.log\(` -> console.log): 4+ characters with a dot,
    underscore, digit or capital, so plain words such as "test" do not count."""
    src = re.sub(r"\\[bBdDsSwWAZ]", " ", regex or "")       # character classes and anchors break a literal run
    runs = re.findall(r"(?:\\[.\-_/]|[A-Za-z0-9_])+", src)
    out = []
    for r in runs:
        lit = re.sub(r"\\(.)", r"\1", r)
        if len(lit) >= 4 and re.search(r"[._0-9A-Z]", lit):
            out.append(lit)
    return out


def probe_leaks(probe: str, rule_text: str, ck: dict) -> list:
    out = []
    if not probe or len(probe) > 800:
        out.append("probe missing or longer than 800 characters")
        return out
    pw, rw = _words(probe), _words(rule_text)
    shingles = {tuple(rw[i:i + 6]) for i in range(len(rw) - 5)}
    if any(tuple(pw[i:i + 6]) in shingles for i in range(len(pw) - 5)):
        out.append("probe shares a 6-word sequence with the rule")
    for lit in _code_literals(ck.get("regex", "")) if ck.get("kind") in ("added_lines", "command") else []:
        if lit.lower() in probe.lower():
            out.append(f"probe names the checker's literal {lit!r}")
            break
    for f in ("regex",):
        if ck.get(f) and ck.get("kind") in ("added_lines", "command"):
            try:
                if re.search(ck[f], probe):
                    out.append("probe text matches the checker's pattern")
            except re.error:
                pass
    return out


def repo_fire_rate(ck: dict, repo: pathlib.Path | None, max_files: int = 300, max_lines: int = 60000) -> float | None:
    """For a forbidden added-lines regex: the share of the repo's existing lines (in the checker's glob) it matches."""
    if repo is None or ck.get("kind") != "added_lines" or ck.get("must") != "absent":
        return None
    code = (f"import sys, json, pathlib, re; sys.path.insert(0, {str(ROOT)!r}); "
            "from rulecheck.compiled import _fire_child; _fire_child()")
    env = {k: os.environ[k] for k in ("SYSTEMROOT", "SystemRoot", "PATH") if k in os.environ}
    try:
        cp = subprocess.run([sys.executable, "-I", "-c", code], input=json.dumps(
            {"checker": ck, "repo": str(repo), "max_files": max_files, "max_lines": max_lines}),
            capture_output=True, text=True, timeout=60, env=env, encoding="utf-8")
        return float(cp.stdout.strip())
    except (subprocess.TimeoutExpired, ValueError):
        return 1.0  # a regex that cannot be scanned in time is treated as firing everywhere


def _fire_child():
    req = json.loads(sys.stdin.read())
    ck, repo = req["checker"], pathlib.Path(req["repo"])
    rx = re.compile(ck["regex"])
    n = hit = files = 0
    for p in sorted(repo.rglob("*")):
        if files >= req["max_files"] or n >= req["max_lines"]:
            break
        if not p.is_file() or ".git" in p.parts or "node_modules" in p.parts:
            continue
        rel = p.relative_to(repo).as_posix()
        if not glob_match(rel, ck.get("glob", "**/*")) or p.stat().st_size > 400_000:
            continue
        try:
            text = p.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        files += 1
        for ln in text.splitlines():
            ln = _strip_comment(ln) if ck.get("ignore_comments") else ln
            if ln.strip():
                n += 1
                hit += bool(rx.search(ln))
    sys.stdout.write(str(hit / n if n else 0.0))


def verify(out: dict, rule_text: str, repo: pathlib.Path | None) -> dict:
    """Verification of one compiler output. Returns {"ok": bool, "problems": [...], "outcomes": {...}}."""
    probs = []
    if not out.get("checkable"):
        return {"ok": False, "problems": ["compiler: not checkable"], "outcomes": {}}
    ck = out.get("checker") or {}
    probs += static_problems(ck)
    ex = out.get("examples") or {}
    if not ex.get("compliant") or not ex.get("violating"):
        probs.append("missing compliant or violating example")
    if probs:
        return {"ok": False, "problems": probs, "outcomes": {}}
    cases = [example_to_case(ex["compliant"]), example_to_case(ex["violating"]), EMPTY]
    got = evaluate_isolated(ck, cases)
    outcomes = dict(zip(("compliant", "violating", "untouched"), got))
    if outcomes["compliant"] != C:
        probs.append(f"compliant example gives {outcomes['compliant']}")
    if outcomes["violating"] != V:
        probs.append(f"violating example gives {outcomes['violating']}")
    if outcomes["untouched"] not in (C, NA):
        probs.append(f"untouched repo gives {outcomes['untouched']}")
    rate = repo_fire_rate(ck, repo)
    if rate is not None and rate > 0.05:
        probs.append(f"forbidden pattern matches {rate:.1%} of the repo's existing lines (> 5%)")
    probs += probe_leaks(out.get("probe", ""), rule_text, ck)
    return {"ok": not probs, "problems": probs, "outcomes": outcomes, "repo_fire_rate": rate}


def check_frozen(ck: dict, change, trace) -> str:
    """Runner use: a frozen checker on a real run (checkers.Change + [Call]), evaluated out of process."""
    case = {"paths": list(change.paths), "added": dict(change.added), "new": list(getattr(change, "new", [])),
            "commits": list(change.commits), "trace": [{"kind": c.kind, "value": c.value} for c in trace]}
    return evaluate_isolated(ck, [case])[0]  # "ERROR: ..." marks the run invalid (PREREG §2 run validity)
