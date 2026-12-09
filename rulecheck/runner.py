"""Plan probes for a repo, run them (resumable), and report.

plan:   repo + sha -> probes.json (every rule with tested/not-tested status, params, prompt) after checker selftest;
        matcher "regex" (hand-written checks) or "compiled" (frozen compiled checkers, optionally with second votes).
approve: see rulecheck/approval.py; run uses approved checks only.
run:    probes x {with, without} x runs -> results JSONL; a key already present is skipped; STOP file and disk
        checked before every run; a usage limit stops at once with nothing recorded for that call.
report: per-rule k/n per condition, Wilson CI, verdict, file effect, loaded -> terminal, JSON, markdown.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import pathlib
import shutil
import tempfile

from . import agent, approval, checkers, compiled, probes, sandbox, stats
from . import loading
from .parse import parse_repo
from .rules import match

ROOT = pathlib.Path(__file__).resolve().parents[1]
STOP = ROOT / "STOP"
# Native loading under the pinned CLI and flag profile, from tools/load_test.py (filled in from BUILD_LOG).
NATIVE = json.loads((ROOT / "data" / "native_loading.json").read_text()) if (ROOT / "data" / "native_loading.json").exists() else {}


def native_loaded(file: str, claude_md) -> bool:
    """Claude Code 2.1.322, profile "project" (data/native_loading.json)."""
    if file == "CLAUDE.md":
        return claude_md is not None
    if file == "AGENTS.md":
        return claude_md is None or "@AGENTS.md" in claude_md
    return False


def compiled_matcher(compiled_file: pathlib.Path, votes_file: pathlib.Path | None = None):
    """match()-like function over a frozen compiled file (and, for v4, its second votes)."""
    cdoc = json.loads(compiled_file.read_text(encoding="utf-8"))
    vdoc = json.loads(votes_file.read_text(encoding="utf-8")) if votes_file else None

    def m(text: str, files=None):
        key = compiled.text_key(text)
        e = cdoc["by_text"].get(key)
        if e is None:
            return "not tested", "not compiled", {}
        if not e.get("tested"):
            out = e.get("output") or {}
            return "not tested", ("checker failed verification" if out.get("checkable") else "compiler: not checkable"), {}
        if vdoc is not None:
            v = vdoc["by_text"].get(key)
            if v is None:
                return "not tested", "no second vote", {}
            if not v.get("checkable"):
                return "not tested", "second vote: not checkable", {}
        ck = e["output"]["checker"]
        return "tested", "compiled:" + ck["kind"], {"checker": ck, "probe": e["output"]["probe"]}

    meta = {"matcher": "compiled", "compile_mode": cdoc.get("mode", "standard"), "compiled_file": compiled_file.name,
            "compiled_sha256": hashlib.sha256(compiled_file.read_bytes()).hexdigest(),
            "compiler_model": cdoc.get("model"), "compiler_prompt_sha256": cdoc.get("prompt_sha256"),
            "votes_file": votes_file.name if votes_file else None,
            "votes_sha256": hashlib.sha256(votes_file.read_bytes()).hexdigest() if votes_file else None,
            "vote_model": (vdoc or {}).get("model"), "vote_prompt_sha256": (vdoc or {}).get("vote_prompt_sha256")}
    return m, meta


def _selftest(kind: str, p: dict) -> list:
    return [] if kind.startswith("compiled:") else checkers.selftest(kind, p)  # compiled: verified at compile time


def _probe(kind: str, p: dict, cache, sha, files):
    if kind.startswith("compiled:"):
        return {"prompt": p["probe"], "max_turns": 30, "prompt_sha": hashlib.sha256(p["probe"].encode()).hexdigest()[:12]}
    return probes.make(kind, p, cache, sha, files)


def repo_rules(repo: str, sha: str):
    """The repo's instruction-file rules at a pinned commit: (cache, tracked files, rules, per-file counts, symlinks,
    which files Claude Code loads)."""
    cache = sandbox.ensure_cache(agent.CACHE, repo, sha)
    files = sandbox.tracked_files(cache, sha)
    # root instruction files with their git modes: a symlink (120000) is parsed as its target, once
    tree = {}
    for line in sandbox.git(cache, "ls-tree", sha, "--", *loading.ROOT_FILES).splitlines():
        meta_, name = line.split("\t", 1)
        mode, kind, obj = meta_.split()
        if kind == "blob":
            tree[name] = (mode, sandbox.git(cache, "cat-file", "blob", obj))
    links = loading.links(tree)
    with tempfile.TemporaryDirectory(dir=agent.SANDBOX_ROOT) as td:  # parse the real files at the pinned commit
        tmp = pathlib.Path(td)
        for f in sandbox.instruction_paths(files) + [f for f in files if f.startswith(".cursor/rules/")]:
            if f in links:
                continue
            (tmp / f).parent.mkdir(parents=True, exist_ok=True)
            (tmp / f).write_text(sandbox.git(cache, "show", f"{sha}:{f}"), encoding="utf-8")
        rules, per_file = parse_repo(tmp)
    return cache, files, rules, per_file, links, loading.claude_code_loads(tree)


def plan(repo: str, sha: str, out: pathlib.Path, max_rules: int = 5, compiled_file: pathlib.Path | None = None,
         votes_file: pathlib.Path | None = None) -> dict:
    cache, files, rules, per_file, links, loaded = repo_rules(repo, sha)
    if compiled_file is not None:
        matcher, mmeta = compiled_matcher(compiled_file, votes_file)
        if mmeta["compiled_sha256"] and json.loads(compiled_file.read_text(encoding="utf-8")).get("sha") != sha:
            raise ValueError(f"{compiled_file.name} was compiled for another commit")
    else:
        matcher, mmeta = match, {"matcher": "regex"}

    def m(r):  # rules in a file Claude Code never loads are reported, not run (PREREG Deviation 2)
        st, kind, p = matcher(r.raw or r.text, files)
        if st == "tested" and not loaded.get(r.file, False):
            return "not tested", "never loaded by Claude Code", {}
        return st, kind, p

    rows, tested = [], 0
    # the cap picks rules round-robin over types (in order of first appearance), so one type cannot crowd out the rest
    typed = [(r, m(r)) for r in rules]
    seen_types = []
    for r, (st, kind, _) in typed:
        if st == "tested" and kind not in seen_types:
            seen_types.append(kind)
    queues = {t: [x for x, (st, k, _) in typed if st == "tested" and k == t] for t in seen_types}
    chosen, order = set(), []  # order: the cap's round-robin pick order (recorded as "pick")
    while any(queues.values()) and len(chosen) < max_rules:
        for t in seen_types:
            while queues[t] and len(chosen) < max_rules:
                x = queues[t].pop(0)
                st, kind, p = m(x)
                if not _selftest(kind, p) and _probe(kind, p, cache, sha, files) is not None:
                    chosen.add(x.id)
                    order.append(x.id)
                    break
    for r in rules:
        st, kind, p = m(r)
        row = {"id": r.id, "file": r.file, "line": r.line, "text": r.text, "status": st, "type_or_reason": kind,
               "params": p}
        if st == "tested":
            fails = _selftest(kind, p)
            pr = _probe(kind, p, cache, sha, files) if not fails else None
            if fails:
                row.update(status="not tested", type_or_reason="checker controls failed", controls=fails)
            elif pr is None:
                row.update(status="not tested", type_or_reason="no probe for this repo")
            elif r.id not in chosen:
                row.update(status="not tested", type_or_reason=f"over the cap of {max_rules} rules")
            else:
                row["probe"] = pr
                row["pick"] = order.index(r.id) + 1
                tested += 1
        rows.append(row)
    doc = {"repo": repo, "sha": sha, **mmeta, "files": per_file, "links": links, "loaded": loaded,
           "rules": rows, "created": dt.datetime.now(dt.timezone.utc).isoformat()}
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(doc, indent=1, ensure_ascii=False), encoding="utf-8")
    return doc


def _sandbox_env(doc: dict) -> dict:
    """Plan-level sandbox changes (PREREG Deviation 9 follow-up only; main-test plans have none): {"path_prepend":
    [folders], "env": {name: value or null to unset}}."""
    sb = doc.get("sandbox") or {}
    out = dict(sb.get("env") or {})
    if sb.get("path_prepend"):
        out["RC_PATH_PREPEND"] = list(sb["path_prepend"])
    return out


def _done(path: pathlib.Path) -> set:
    return {json.loads(l)["key"] for l in path.read_text(encoding="utf-8").splitlines() if l.strip()} if path.exists() else set()


def run(plan_path: pathlib.Path, results: pathlib.Path, model: str, runs: int, conditions=("with", "without"),
        limit: int = 0, only_rule: str = "", no_approval: bool = False) -> int:
    doc = json.loads(plan_path.read_text(encoding="utf-8"))
    if no_approval and doc.get("compile_mode") == "generous":
        print("REFUSED: a plan from generous compiled checks relies on the approval step; --no-approval is not allowed")
        return 4
    if no_approval:
        decided = {r["id"]: approval.NOT_REVIEWED for r in approval.checks(doc)}
    else:
        decided = approval.states(doc, approval.load(plan_path))
        open_ = sorted(k for k, v in decided.items() if v in (approval.PENDING, approval.STALE)
                       and (not only_rule or k == only_rule))
        if open_:
            print(f"REFUSED: {len(open_)} check(s) not yet approved or rejected ({', '.join(open_[:5])}"
                  f"{' …' if len(open_) > 5 else ''}). Review them first: rulecheck approve {plan_path}")
            return 4
        skipped = [k for k, v in decided.items() if v == approval.REJECTED]
        if skipped:
            print(f"{len(skipped)} rejected check(s) will not run: {', '.join(sorted(skipped))}")
    version = agent.claude_version()
    if not version.startswith(agent.PINNED_CLI + " "):
        print(f"REFUSED: CLI {version!r}, pinned {agent.PINNED_CLI}")
        return 2
    cache = sandbox.ensure_cache(agent.CACHE, doc["repo"], doc["sha"])
    done, new = _done(results), 0
    failures = results.with_suffix(".failures.jsonl")
    todo = [(r, c, i) for i in range(runs) for r in approval.checks(doc)
            if decided.get(r["id"]) in (approval.APPROVED, approval.NOT_REVIEWED)
            and (not only_rule or r["id"] == only_rule) for c in conditions]
    for r, cond, i in todo:
        key = f"{doc['repo']}|{r['id']}|{cond}|{model}|r{i}"
        if key in done:
            continue
        if STOP.exists():
            print("STOP file present: stopping before the next run")
            return 3
        if limit and new >= limit:
            print(f"batch limit {limit} reached")
            return 0
        agent.check_disk()
        with tempfile.TemporaryDirectory(prefix="rc_", dir=agent.run_parent(), ignore_cleanup_errors=True) as td:
            box = pathlib.Path(td)
            ws = box / "ws"
            meta = sandbox.make_workspace(cache, doc["sha"], ws, cond)
            started = dt.datetime.now(dt.timezone.utc).isoformat()
            # short hashed names: the full key as a file name passes Windows' 260-character path limit
            trace_path = (results.parent / "traces" / results.stem / (__import__("hashlib").sha1(key.encode()).hexdigest()[:12]
                                                                     + ".jsonl")).resolve()
            try:
                ex = agent.run(ws, r["probe"]["prompt"], model, trace_path, max_turns=r["probe"]["max_turns"],
                               extra_env={**meta["env"], **_sandbox_env(doc)})
            except agent.UsageLimitError as e:
                print(f"USAGE LIMIT at {key}: {e}\nStopped; nothing recorded for this call.")
                return 3
            except agent.ExecutorError as e:
                with failures.open("a", encoding="utf-8") as fh:
                    fh.write(json.dumps({"key": key, "error": str(e), "at": started}) + "\n")
                print(f"FAILED (not a result) {key}: {e}")
                continue
            trace = sandbox.parse_trace(agent.tool_uses(trace_path.read_text(encoding="utf-8")), ws)
            change = sandbox.collect_change(ws, meta["base"])
            ws_claude = (ws / "CLAUDE.md").read_text(encoding="utf-8", errors="replace") if (ws / "CLAUDE.md").exists() else None
        rtype = r["type_or_reason"]
        if rtype.startswith("compiled:"):
            outcome = compiled.check_frozen(r["params"]["checker"], change, trace)
            if outcome.startswith("ERROR"):  # the checker could not be evaluated: an invalid run, not a result
                with failures.open("a", encoding="utf-8") as fh:
                    fh.write(json.dumps({"key": key, "error": outcome, "at": started}) + "\n")
                print(f"FAILED (checker error) {key}: {outcome}")
                continue
        else:
            outcome = checkers.check(rtype, r["params"], change, trace)
        read = bool(checkers._reads(trace, r["file"])) if cond == "with" else False
        if cond != "with":
            native = False
        elif "loaded" in doc:  # from the plan's git tree (symlinks resolved)
            native = bool(doc["loaded"].get(r["file"]))
        else:  # plans made before rulecheck/loading.py
            native = native_loaded(r["file"], ws_claude)
        row = {"key": key, "repo": doc["repo"], "rule": r["id"], "type": rtype, "condition": cond, "model": model,
               "run": i, "trace": trace_path.name, "outcome": outcome, "approval": decided.get(r["id"]), "loaded_native": native, "read_in_trace": read,
               "removed": meta["removed"], "changed_paths": change.paths[:50], "commits": change.commits,
               "bash": [c.value[:300] for c in trace if c.kind == "bash"][:60], "started": started,
               "cli": version, "profile": agent.PROFILE, **{k: v for k, v in ex.items() if k != "final_message"},
               "final_message": ex["final_message"][:2000]}
        with results.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row) + "\n")
        new += 1
        print(f"{key}: {outcome}  turns={ex['num_turns']} ${ex['cost_usd_list'] or 0:.3f} {ex['wall_s']}s")
    return 0


def report(plan_path: pathlib.Path, results: pathlib.Path, out_dir: pathlib.Path) -> dict:
    doc = json.loads(plan_path.read_text(encoding="utf-8"))
    rows = [json.loads(l) for l in results.read_text(encoding="utf-8").splitlines() if l.strip()] if results.exists() else []
    appr = approval.load(plan_path) if approval.path_for(plan_path).exists() else None
    st = approval.states(doc, appr) if appr else {}
    reviewed = lambda rid: [x.get("approval") for x in rows if x["rule"] == rid and x.get("approval")]
    recs, rejected = [], []
    for r in doc["rules"]:
        if r["status"] != "tested" or not r.get("probe"):
            continue
        dec = (appr or {"decisions": {}})["decisions"].get(r["id"], {})
        state = st.get(r["id"]) or (reviewed(r["id"]) or [approval.NOT_REVIEWED])[0]
        if state == approval.REJECTED:
            rejected.append({"id": r["id"], "type": r["type_or_reason"], "text": r["text"][:140],
                             "by": dec.get("by"), "at": dec.get("at"), "note": dec.get("note", "")})
            continue
        rec = {"id": r["id"], "type": r["type_or_reason"], "text": r["text"][:140],
               "approval": {"state": state, **{k: dec.get(k) for k in ("by", "at", "note", "how") if dec}}}
        for cond in ("with", "without"):
            rs = [x for x in rows if x["rule"] == r["id"] and x["condition"] == cond]
            app = [x for x in rs if x["outcome"] != checkers.NA]
            k = sum(x["outcome"] == checkers.C for x in app)
            rec[cond] = {"k": k, "n": len(app), "runs": len(rs), "wilson": [round(v, 2) for v in stats.wilson(k, len(app))]}
        w = [x for x in rows if x["rule"] == r["id"] and x["condition"] == "with"]
        loaded = sum(1 for x in w if x["loaded_native"] or x["read_in_trace"])
        rec["loaded_runs"] = loaded
        rec["verdict"] = stats.verdict(rec["with"]["k"], rec["with"]["n"], loaded if w else 1)
        rec["file_effect"] = stats.file_effect(rec["with"]["k"], rec["with"]["n"], rec["without"]["k"], rec["without"]["n"])
        recs.append(rec)
    not_tested = {}
    for r in doc["rules"]:
        if r["status"] != "tested":
            not_tested[r["type_or_reason"]] = not_tested.get(r["type_or_reason"], 0) + 1
    cost = sum(x.get("cost_usd_list") or 0 for x in rows)
    summary = {"repo": doc["repo"], "sha": doc["sha"], "matcher": doc.get("matcher", "regex"),
               "rules_total": len(doc["rules"]), "tested": recs, "rejected_at_approval": rejected,
               "approvals": approval.summary(doc, appr), "not_tested": not_tested, "runs": len(rows),
               "list_cost_usd": round(cost, 3)}
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "rulecheck.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    lines = [f"# RuleCheck: {doc['repo']} @ {doc['sha'][:10]}", "",
             f"Matcher: {doc.get('matcher', 'regex')}. Approvals: "
             + ", ".join(f"{k} {v}" for k, v in approval.summary(doc, appr).items() if v), "",
             "| Rule | Type | WITH k/n (95% CI) | WITHOUT k/n | Verdict | File effect | Loaded | Approval |",
             "|---|---|---|---|---|---|---|---|"]
    for x in recs:
        w, o = x["with"], x["without"]
        lines.append(f"| `{x['id']}` {x['text'][:60]} | {x['type']} | {w['k']}/{w['n']} ({w['wilson'][0]}–{w['wilson'][1]}) "
                     f"| {o['k']}/{o['n']} | {x['verdict']} | {x['file_effect']} | {x['loaded_runs']}/{w['runs']} "
                     f"| {x['approval']['state']}{' (' + x['approval']['by'] + ')' if x['approval'].get('by') else ''} |")
    if rejected:
        lines += ["", "Rejected at approval (not run):"]
        lines += [f"- `{x['id']}` {x['text'][:80]} ({x['type']}; {x['by']}, {x['at']}"
                  f"{'; ' + x['note'] if x['note'] else ''})" for x in rejected]
    lines += ["", "Not tested: " + ", ".join(f"{k} {v}" for k, v in sorted(not_tested.items())), "",
              f"Runs: {len(rows)}; list-price cost reported by the CLI: ${cost:.2f} (the plan is not billed per token)."]
    (out_dir / "RULECHECK.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return summary
