"""rulecheck CLI.

  rulecheck parse ./repo                      rules, IDs and tested/not-tested status (no agent runs)
  rulecheck selftest                          checker controls on the bundled corpus instances
  rulecheck plan  OWNER/NAME SHA -o plan.json probes for a GitHub repo at a pinned commit
  rulecheck run   plan.json -r results.jsonl --model haiku --runs 3
  rulecheck report plan.json -r results.jsonl -o outdir
"""
import argparse
import json
import pathlib
import sys

from . import runner
from .parse import parse_repo
from .rules import match


def main(argv=None):
    ap = argparse.ArgumentParser(prog="rulecheck")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("parse"); p.add_argument("repo")
    sub.add_parser("selftest")
    p = sub.add_parser("plan"); p.add_argument("repo"); p.add_argument("sha"); p.add_argument("-o", required=True)
    p.add_argument("--max-rules", type=int, default=5)
    p = sub.add_parser("run"); p.add_argument("plan"); p.add_argument("-r", required=True)
    p.add_argument("--model", default="haiku"); p.add_argument("--runs", type=int, default=5)
    p.add_argument("--limit", type=int, default=0); p.add_argument("--conditions", default="with,without")
    p.add_argument("--rule", default="")
    p = sub.add_parser("report"); p.add_argument("plan"); p.add_argument("-r", required=True); p.add_argument("-o", required=True)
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
        doc = runner.plan(a.repo, a.sha, pathlib.Path(a.o), a.max_rules)
        for r in doc["rules"]:
            if r["status"] == "tested":
                print(r["id"], r["type_or_reason"], json.dumps(r["params"])[:120], "|", r.get("probe", {}).get("prompt", "")[:150])
        return 0
    if a.cmd == "run":
        return runner.run(pathlib.Path(a.plan), pathlib.Path(a.r), a.model, a.runs, tuple(a.conditions.split(",")), a.limit,
                          a.rule)
    if a.cmd == "report":
        runner.report(pathlib.Path(a.plan), pathlib.Path(a.r), pathlib.Path(a.o))
        return 0


if __name__ == "__main__":
    sys.exit(main())
