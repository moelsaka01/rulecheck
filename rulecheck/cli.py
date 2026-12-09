"""rulecheck CLI.

  rulecheck parse ./repo                      rules, IDs and tested/not-tested status (no agent runs)
  rulecheck selftest                          checker controls on the bundled corpus instances
  rulecheck plan  OWNER/NAME SHA -o plan.json probes for a GitHub repo at a pinned commit (regex matcher)
  rulecheck plan  OWNER/NAME SHA -o plan.json --compiled compiled/<repo>@<sha>.json [--votes <votes file>]
                                              the same with frozen compiled checkers (v3; v4 with its second votes)
  rulecheck compile OWNER/NAME SHA -o compiled.json [--generous]
                                              compile the repo's rules into verified checkers (generous: favours
                                              recall, relies on the approval step; a product feature)
  rulecheck approve plan.json                 review each check (rule, check, probe): approve or reject
  rulecheck approve plan.json --list          decisions so far; --approve ID,.. / --reject ID,.. [--note ..] / --all
  rulecheck run   plan.json -r results.jsonl --model haiku --runs 3      approved checks only
  rulecheck report plan.json -r results.jsonl -o outdir
  rulecheck enforce plan.json -r outdir/rulecheck.json -o rulecheck-enforce [--enforce-uncertain]
                                              a tested hook and CI check for each rule measured as ignored
"""
import argparse
import json
import pathlib
import sys

from . import approval, runner
from .parse import parse_repo
from .rules import match


def main(argv=None):
    ap = argparse.ArgumentParser(prog="rulecheck")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("parse"); p.add_argument("repo")
    sub.add_parser("selftest")
    p = sub.add_parser("plan"); p.add_argument("repo"); p.add_argument("sha"); p.add_argument("-o", required=True)
    p.add_argument("--max-rules", type=int, default=5)
    p.add_argument("--compiled", default="", help="frozen compiled file for this repo and commit (compiled matcher)")
    p.add_argument("--votes", default="", help="second-vote file for the same repo (compiled v4)")
    p = sub.add_parser("compile"); p.add_argument("repo"); p.add_argument("sha"); p.add_argument("-o", required=True)
    p.add_argument("--generous", action="store_true"); p.add_argument("--model", default="haiku")
    p.add_argument("--limit", type=int, default=0)
    p = sub.add_parser("approve"); p.add_argument("plan")
    p.add_argument("--list", action="store_true"); p.add_argument("--redo", action="store_true")
    p.add_argument("--approve", default=""); p.add_argument("--reject", default=""); p.add_argument("--note", default="")
    p.add_argument("--all", action="store_true", help="approve every pending or stale check without showing each")
    p = sub.add_parser("run"); p.add_argument("plan"); p.add_argument("-r", required=True)
    p.add_argument("--model", default="haiku"); p.add_argument("--runs", type=int, default=5)
    p.add_argument("--limit", type=int, default=0); p.add_argument("--conditions", default="with,without")
    p.add_argument("--rule", default="")
    p.add_argument("--no-approval", action="store_true", help="run without the approval step (report: not reviewed)")
    p = sub.add_parser("report"); p.add_argument("plan"); p.add_argument("-r", required=True); p.add_argument("-o", required=True)
    p = sub.add_parser("enforce"); p.add_argument("plan"); p.add_argument("-r", required=True, help="report rulecheck.json")
    p.add_argument("-o", required=True); p.add_argument("--enforce-uncertain", action="store_true")
    a = ap.parse_args(argv)
    if a.cmd == "parse":
        repo = pathlib.Path(a.repo)
        files = [q.relative_to(repo).as_posix() for q in repo.rglob("*") if q.is_file() and ".git" not in q.parts]
        rules, _ = parse_repo(repo)
        for r in rules:
            st, kind, params = match(r.raw or r.text, files)
            print(f"{r.id:22} {st:10} {kind:18} {r.text[:90]}")
        return 0
    if a.cmd == "selftest":
        import unittest
        suite = unittest.defaultTestLoader.discover(str(pathlib.Path(__file__).resolve().parents[1] / "tests"))
        return 0 if unittest.TextTestRunner(verbosity=1).run(suite).wasSuccessful() else 1
    if a.cmd == "plan":
        doc = runner.plan(a.repo, a.sha, pathlib.Path(a.o), a.max_rules,
                          pathlib.Path(a.compiled) if a.compiled else None, pathlib.Path(a.votes) if a.votes else None)
        for r in doc["rules"]:
            if r["status"] == "tested":
                print(r["id"], r["type_or_reason"], json.dumps(r["params"])[:120], "|", r.get("probe", {}).get("prompt", "")[:150])
        return 0
    if a.cmd == "compile":
        from .compiler import compile_repo
        compile_repo(a.repo, a.sha, pathlib.Path(a.o), a.generous, a.model, a.limit)
        return 0
    if a.cmd == "approve":
        return approve(a)
    if a.cmd == "run":
        return runner.run(pathlib.Path(a.plan), pathlib.Path(a.r), a.model, a.runs, tuple(a.conditions.split(",")), a.limit,
                          a.rule, a.no_approval)
    if a.cmd == "report":
        runner.report(pathlib.Path(a.plan), pathlib.Path(a.r), pathlib.Path(a.o))
        return 0
    if a.cmd == "enforce":
        return enforce(a)


def enforce(a) -> int:
    import tempfile
    from . import enforce as enf
    plan = json.loads(pathlib.Path(a.plan).read_text(encoding="utf-8"))
    report = json.loads(pathlib.Path(a.r).read_text(encoding="utf-8"))
    if not plan.get("compiled_file"):
        print("REFUSED: enforcement needs a plan made from compiled checks (their verified examples test the hooks)")
        return 2
    doc = json.loads(pathlib.Path(plan["compiled_file"]).read_text(encoding="utf-8"))
    rows = {r["id"]: r for r in plan["rules"]}
    rules = []
    for rec in enf.select(report, a.enforce_uncertain):
        r = rows[rec["id"]]
        entry = doc["by_text"].get(doc["rules"].get(r["id"], ""), {})
        rules.append({"id": r["id"], "file": r["file"], "text": r["text"], "checker": r["params"]["checker"],
                      "examples": (entry.get("output") or {}).get("examples"), "with": rec["with"],
                      "without": rec["without"]})
    if not rules:
        print("No rule measured as ignored: nothing to enforce.")
        return 0
    with tempfile.TemporaryDirectory() as td:
        out = enf.generate(rules, pathlib.Path(a.o), pathlib.Path(td))
    print(f"enforced {len(out['enforced'])}, CI {len(out['ci'])}, refused {len(out['refused'])} -> {a.o}")
    for x in out["refused"]:
        print("  refused", x["id"], "; ".join(x["problems"]))
    return 0


def approve(a) -> int:
    plan_path = pathlib.Path(a.plan)
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    appr = approval.load(plan_path)
    if a.approve or a.reject or a.all:
        ids = [(x, approval.APPROVED) for x in a.approve.split(",") if x] + [(x, approval.REJECTED) for x in a.reject.split(",") if x]
        if a.all:
            ids += [(r["id"], approval.APPROVED) for r in approval.checks(plan)
                    if approval.state(r, appr) in (approval.PENDING, approval.STALE) and r["id"] not in {i for i, _ in ids}]
        explicit = {x for x in (a.approve + "," + a.reject).split(",") if x}
        for rid, dec in ids:
            try:
                approval.decide(plan, appr, rid, dec, a.note, how="flag" if rid in explicit else "--all")
            except KeyError as e:
                print(f"ERROR: {e}")
                return 2
        approval.save(plan_path, appr)
    elif not a.list:
        appr = approval.interactive(plan_path, plan, redo=a.redo)
    for r in approval.checks(plan):
        d = appr["decisions"].get(r["id"], {})
        print(f"{r['id']:22} {approval.state(r, appr):9} {r['type_or_reason']:26} {d.get('by', ''):10} {r['text'][:60]}")
    print(", ".join(f"{k} {v}" for k, v in approval.summary(plan, appr).items() if v))
    return 0


if __name__ == "__main__":
    sys.exit(main())
