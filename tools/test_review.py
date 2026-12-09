r"""Test plans and the author's check review (PREREG Deviation 8 items 3, 5, 6).

  python tools/test_review.py prepare    plans (5 checks: 3 primaries + 2 reserves, in pick order) for the 10 run repos,
                                         probes rewritten (rulecheck/reprobe.py), then the review sheet
                                         rater/test_check_review.csv (+ .md to read) and results/test/coverage.json
  python tools/test_review.py apply FILE the author's decided sheet -> results/test/<name>/run_plan.json (the first 3
                                         unrejected checks in pick order) and its approvals file; refuses unless the
                                         sheet's sha256 is recorded in PREREG.md

The sheet's `decision` column takes `keep` or `reject`; a reject needs a `reason` (broken check only: wrong path, probe
gives the rule away, ...). Reserves (pick 4–5) are used only to replace a rejected primary, in pick order.
"""
import csv
import hashlib
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from rulecheck import approval, compiled, reprobe, runner  # noqa: E402

RUN_REPOS = 10
COLS = ["item", "repo", "role", "pick", "rule_id", "file", "line", "rule", "check_kind", "checker", "probe",
        "decision", "reason"]


def test_set():
    return json.loads((ROOT / "data/reduced_set.json").read_text(encoding="utf-8"))["test"]


def name(repo):
    return repo.split("/")[1]


def cfile(x):
    return ROOT / "compiled" / "test" / f"{x['repo'].replace('/', '__')}@{x['sha'][:12]}.json"


def prepare():
    ph = reprobe._sha(reprobe.PROBE_PROMPT)[:12]
    cov, sheet = [], []
    for i, x in enumerate(test_set()):
        doc = json.loads(cfile(x).read_text(encoding="utf-8"))
        bt = doc["by_text"]
        loaded_keys = set(doc["rules"].values())
        row = {"order": i + 1, "repo": x["repo"], "run": i < RUN_REPOS,
               "rules_loaded": len(doc["rules"]), "never_loaded": len(doc.get("never_loaded", [])),
               "unique_texts": len(loaded_keys),
               "tested_texts": sum(1 for k in loaded_keys if bt.get(k, {}).get("tested")),
               "compile_failures": sum(1 for k in loaded_keys if bt.get(k, {}).get("error"))}
        if i < RUN_REPOS:
            d = ROOT / "results" / "test" / name(x["repo"])
            p5 = d / "plan.json"
            plan = runner.plan(x["repo"], x["sha"], p5, max_rules=5, compiled_file=cfile(x))
            if any(r["status"] == "tested" for r in plan["rules"]):
                dst = ROOT / "compiled" / "probe" / ph / cfile(x).name
                reprobe.reprobe(p5, cfile(x), dst)
                old = plan
                plan = runner.plan(x["repo"], x["sha"], p5, max_rules=5, compiled_file=dst)
                sig = lambda q: [(r["id"], json.dumps(r["params"].get("checker"), sort_keys=True))
                                 for r in q["rules"] if r["status"] == "tested"]
                if sig(old) != sig(plan):
                    sys.exit(f"REFUSED: {x['repo']}: reprobed plan's checks differ")
            picked = sorted((r for r in plan["rules"] if r["status"] == "tested"), key=lambda r: r["pick"])
            row["planned"] = len(picked)
            for r in picked:
                ck = r["params"]["checker"]
                sheet.append({"item": f"{name(x['repo'])}#{r['pick']}", "repo": x["repo"],
                              "role": "primary" if r["pick"] <= 3 else "reserve", "pick": r["pick"], "rule_id": r["id"],
                              "file": r["file"], "line": r["line"], "rule": r["text"], "check_kind": ck["kind"],
                              "checker": json.dumps({k: v for k, v in ck.items() if k != "kind"}, ensure_ascii=False),
                              "probe": r["probe"]["prompt"], "decision": "", "reason": ""})
        cov.append(row)
    (ROOT / "results" / "test").mkdir(parents=True, exist_ok=True)
    (ROOT / "results" / "test" / "coverage.json").write_text(json.dumps(cov, indent=1), encoding="utf-8")
    out = ROOT / "rater" / "test_check_review.csv"
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        w.writerows(sheet)
    md = ["# Test check review (PREREG Deviation 8 item 6)", "",
          "Fill `decision` (keep / reject) and, for a reject, `reason` in `rater/test_check_review.csv`. Reject only a "
          "broken check (wrong path, probe gives the rule away, check cannot work), never for an expected result. "
          "Reserves are used only to replace rejected primaries, in pick order.", ""]
    for s in sheet:
        md += [f"## {s['item']} ({s['role']}) — {s['repo']} `{s['file']}:{s['line']}`", "",
               f"**Rule:** {s['rule']}", "", f"**Check:** `{s['check_kind']}` `{s['checker']}`", "",
               f"**Probe:** {s['probe']}", ""]
    (ROOT / "rater" / "test_check_review.md").write_text("\n".join(md), encoding="utf-8")
    for c in cov:
        print(c)
    print(f"{len(sheet)} checks on the sheet ({sum(s['role'] == 'primary' for s in sheet)} primaries)")


def apply(path):
    path = pathlib.Path(path)
    h = hashlib.sha256(path.read_bytes()).hexdigest()
    if h not in (ROOT / "PREREG.md").read_text(encoding="utf-8"):
        sys.exit(f"REFUSED: record the decided sheet's sha256 ({h}) in PREREG.md first")
    rows = list(csv.DictReader(open(path, encoding="utf-8")))
    for r in rows:
        if r["decision"] not in ("keep", "reject"):
            sys.exit(f"REFUSED: {r['item']}: decision must be keep or reject")
        if r["decision"] == "reject" and not r["reason"].strip():
            sys.exit(f"REFUSED: {r['item']}: a reject needs a reason")
    for x in test_set()[:RUN_REPOS]:
        d = ROOT / "results" / "test" / name(x["repo"])
        plan = json.loads((d / "plan.json").read_text(encoding="utf-8"))
        mine = sorted((r for r in rows if r["repo"] == x["repo"]), key=lambda r: int(r["pick"]))
        keep = [r["rule_id"] for r in mine if r["decision"] == "keep"][:3]
        dec = {r["rule_id"]: r for r in mine}
        for r in plan["rules"]:
            if r["status"] != "tested":
                continue
            if r["id"] not in keep:
                why = ("rejected in review: " + dec[r["id"]]["reason"]) if dec[r["id"]]["decision"] == "reject" \
                    else "reserve, not needed"
                r.update(status="not tested", type_or_reason=why, review=dec[r["id"]]["decision"])
                r.pop("probe", None)
        plan["review_sheet_sha256"] = h
        (d / "run_plan.json").write_text(json.dumps(plan, indent=1, ensure_ascii=False), encoding="utf-8")
        appr = {"plan": "run_plan.json", "decisions": {}}
        for r in approval.checks(plan):
            approval.decide(plan, appr, r["id"], approval.APPROVED, note="kept in review", how="review sheet " + h[:12],
                            by="author")
        approval.save(d / "run_plan.json", appr)
        print(x["repo"], "run checks:", keep)


if __name__ == "__main__":
    if sys.argv[1:2] == ["prepare"]:
        prepare()
    elif sys.argv[1:2] == ["apply"] and len(sys.argv) == 3:
        apply(sys.argv[2])
    else:
        sys.exit(__doc__)
