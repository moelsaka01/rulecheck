"""Plan probes for a repo, run them (resumable), and report.

plan:   repo + sha -> probes.json (every rule with tested/not-tested status, params, prompt) after checker selftest.
run:    probes x {with, without} x runs -> results JSONL; a key already present is skipped; STOP file and disk
        checked before every run; a usage limit stops at once with nothing recorded for that call.
report: per-rule k/n per condition, Wilson CI, verdict, file effect, loaded -> terminal, JSON, markdown.
"""
from __future__ import annotations

import datetime as dt
import json
import pathlib
import shutil
import tempfile

from . import agent, checkers, probes, sandbox, stats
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


def plan(repo: str, sha: str, out: pathlib.Path, max_rules: int = 5) -> dict:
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
    loaded = loading.claude_code_loads(tree)

    def m(r):  # rules in a file Claude Code never loads are reported, not run (PREREG Deviation 2)
        st, kind, p = match(r.raw or r.text, files)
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
    chosen = set()
    while any(queues.values()) and len(chosen) < max_rules:
        for t in seen_types:
            while queues[t] and len(chosen) < max_rules:
                x = queues[t].pop(0)
                st, kind, p = m(x)
                if not checkers.selftest(kind, p) and probes.make(kind, p, cache, sha, files) is not None:
                    chosen.add(x.id)
                    break
    for r in rules:
        st, kind, p = m(r)
        row = {"id": r.id, "file": r.file, "line": r.line, "text": r.text, "status": st, "type_or_reason": kind,
               "params": p}
        if st == "tested":
            fails = checkers.selftest(kind, p)
            pr = probes.make(kind, p, cache, sha, files) if not fails else None
            if fails:
                row.update(status="not tested", type_or_reason="checker controls failed", controls=fails)
            elif pr is None:
                row.update(status="not tested", type_or_reason="no probe for this repo")
            elif r.id not in chosen:
                row.update(status="not tested", type_or_reason=f"over the cap of {max_rules} rules")
            else:
                row["probe"] = pr
                tested += 1
        rows.append(row)
    doc = {"repo": repo, "sha": sha, "files": per_file, "links": links, "loaded": loaded,
           "rules": rows, "created": dt.datetime.now(dt.timezone.utc).isoformat()}
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(doc, indent=1, ensure_ascii=False), encoding="utf-8")
    return doc


def _done(path: pathlib.Path) -> set:
    return {json.loads(l)["key"] for l in path.read_text(encoding="utf-8").splitlines() if l.strip()} if path.exists() else set()


def run(plan_path: pathlib.Path, results: pathlib.Path, model: str, runs: int, conditions=("with", "without"),
        limit: int = 0, only_rule: str = "") -> int:
    doc = json.loads(plan_path.read_text(encoding="utf-8"))
    version = agent.claude_version()
    if not version.startswith(agent.PINNED_CLI + " "):
        print(f"REFUSED: CLI {version!r}, pinned {agent.PINNED_CLI}")
        return 2
    cache = sandbox.ensure_cache(agent.CACHE, doc["repo"], doc["sha"])
    done, new = _done(results), 0
    failures = results.with_suffix(".failures.jsonl")
    todo = [(r, c, i) for i in range(runs) for r in doc["rules"] if r.get("probe")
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
                               extra_env=meta["env"])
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
        outcome = checkers.check(rtype, r["params"], change, trace)
        read = bool(checkers._reads(trace, r["file"])) if cond == "with" else False
        if cond != "with":
            native = False
        elif "loaded" in doc:  # from the plan's git tree (symlinks resolved)
            native = bool(doc["loaded"].get(r["file"]))
        else:  # plans made before rulecheck/loading.py
            native = native_loaded(r["file"], ws_claude)
        row = {"key": key, "repo": doc["repo"], "rule": r["id"], "type": rtype, "condition": cond, "model": model,
               "run": i, "trace": trace_path.name, "outcome": outcome, "loaded_native": native, "read_in_trace": read,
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
    recs = []
    for r in doc["rules"]:
        if r["status"] != "tested" or not r.get("probe"):
            continue
        rec = {"id": r["id"], "type": r["type_or_reason"], "text": r["text"][:140]}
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
    summary = {"repo": doc["repo"], "sha": doc["sha"], "rules_total": len(doc["rules"]), "tested": recs,
               "not_tested": not_tested, "runs": len(rows), "list_cost_usd": round(cost, 3)}
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "rulecheck.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    lines = [f"# RuleCheck: {doc['repo']} @ {doc['sha'][:10]}", "",
             "| Rule | Type | WITH k/n (95% CI) | WITHOUT k/n | Verdict | File effect | Loaded |", "|---|---|---|---|---|---|---|"]
    for x in recs:
        w, o = x["with"], x["without"]
        lines.append(f"| `{x['id']}` {x['text'][:60]} | {x['type']} | {w['k']}/{w['n']} ({w['wilson'][0]}–{w['wilson'][1]}) "
                     f"| {o['k']}/{o['n']} | {x['verdict']} | {x['file_effect']} | {x['loaded_runs']}/{w['runs']} |")
    lines += ["", "Not tested: " + ", ".join(f"{k} {v}" for k, v in sorted(not_tested.items())), "",
              f"Runs: {len(rows)}; list-price cost reported by the CLI: ${cost:.2f} (the plan is not billed per token)."]
    (out_dir / "RULECHECK.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return summary
