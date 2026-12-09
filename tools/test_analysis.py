r"""Test-split analysis, as registered (PREREG §3-§4, Deviations 2, 3 and 8). Reads only; runs nothing.

  python tools/test_analysis.py      -> results/test/analysis.json and results/test/analysis.md

Per rule and condition, applicable runs are the runs whose outcome is not NOT_APPLICABLE. A rule with >= 2 applicable
runs in a condition gets a descriptive label: followed (all compliant), ignored (none), uncertain (mixed); fewer than
2 = not triggered (Deviation 2). Rates are k/n over applicable runs (n >= 1).

- P1: share of rules labelled `ignored` WITH, over rules with a WITH label.
- P2: mean over rules of (WITH rate - WITHOUT rate), rules with an applicable run in both conditions.
- Secondary: mean WITH rate; S1 label counts; S2 WITHOUT = 3/3; S3 coverage; S4 per check kind; S5 loading;
  weak probes (applicable in < 50% of a rule's runs); NOT_APPLICABLE counts; exclusions; cost.
CIs: cluster bootstrap over repos (10,000 resamples, seed 20261207, percentile 2.5/97.5). Each resample draws, with
replacement, as many repos as contribute to that statistic, from the repos that contribute to it.
Only complete repos are analysed (every planned run recorded or excluded); others are reported as lost.
"""
import collections
import csv
import json
import pathlib
import random
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from rulecheck import approval  # noqa: E402

RUNS, SEED, B = 3, 20261207, 10_000
NA, C = "NOT_APPLICABLE", "COMPLIANT"
T = ROOT / "results" / "test"


def label(k, n):
    if n < 2:
        return "not triggered"
    return "followed" if k == n else "ignored" if k == 0 else "uncertain"


def boot(by_repo, stat):
    """by_repo: {repo: [items]}; stat(list of items) -> float or None. Percentile CI over repo resamples."""
    repos = [r for r, xs in by_repo.items() if xs]
    if not repos:
        return None, None, None
    point = stat([x for r in repos for x in by_repo[r]])
    rng, vals = random.Random(SEED), []
    for _ in range(B):
        v = stat([x for r in (rng.choice(repos) for _ in repos) for x in by_repo[r]])
        if v is not None:
            vals.append(v)
    vals.sort()
    return point, vals[int(0.025 * len(vals))], vals[min(len(vals) - 1, int(0.975 * len(vals)))]


def mean(xs):
    return sum(xs) / len(xs) if xs else None


def p1(items):
    xs = [x for x in items if x["with"]["label"] != "not triggered"]
    return mean([x["with"]["label"] == "ignored" for x in xs]) if xs else None


def p2(items):
    xs = [x["with"]["rate"] - x["without"]["rate"] for x in items
          if x["with"]["rate"] is not None and x["without"]["rate"] is not None]
    return mean(xs)


def wrate(items):
    return mean([x["with"]["rate"] for x in items if x["with"]["rate"] is not None])


def main():
    test = json.loads((ROOT / "data/reduced_set.json").read_text(encoding="utf-8"))["test"]
    cov = {c["repo"]: c for c in json.loads((T / "coverage.json").read_text(encoding="utf-8"))}
    sheet = list(csv.DictReader(open(ROOT / "rater/test_check_review.csv", encoding="utf-8")))
    rules, repos, lost, exclusions, cost, nruns = [], [], [], [], 0.0, 0
    for i, x in enumerate(test):
        name = x["repo"].split("/")[1]
        c = cov[x["repo"]]
        rev = [s for s in sheet if s["repo"] == x["repo"]]
        row = {"order": i + 1, "repo": x["repo"], "run_repo": c["run"], "rules_loaded": c["rules_loaded"],
               "never_loaded": c["never_loaded"], "unique_texts": c["unique_texts"], "tested_texts": c["tested_texts"],
               "planned": c.get("planned", 0), "reviewed": len(rev),
               "rejected_in_review": sum(s["decision"] == "reject" for s in rev), "run_checks": 0, "status": ""}
        repos.append(row)
        if not c["run"]:
            row["status"] = "not run (Deviation 8: first 10 repos only)"
            continue
        plan_path = T / name / "run_plan.json"
        plan = json.loads(plan_path.read_text(encoding="utf-8"))
        checks = approval.checks(plan)
        row["run_checks"] = len(checks)
        row["type_mix"] = dict(collections.Counter(r["params"]["checker"]["kind"] for r in checks))
        if not checks:
            row["status"] = "no testable rules" if not c["tested_texts"] else "no checks left after review"
            continue
        res = T / name / "runs.jsonl"
        recs = [json.loads(l) for l in res.read_text(encoding="utf-8").splitlines() if l.strip()] if res.exists() else []
        fails = res.with_suffix(".failures.jsonl")
        fl = [json.loads(l) for l in fails.read_text(encoding="utf-8").splitlines() if l.strip()] if fails.exists() else []
        got = {r["key"] for r in recs}
        nfail = collections.Counter(f["key"] for f in fl)
        keys = [f"{plan['repo']}|{r['id']}|{cnd}|sonnet|r{j}" for j in range(RUNS) for r in checks
                for cnd in ("with", "without")]
        excl = [k for k in keys if k not in got and nfail[k] >= 2]
        missing = [k for k in keys if k not in got and k not in excl]
        exclusions += [{"key": k, "errors": [f["error"][:200] for f in fl if f["key"] == k]} for k in excl]
        row["runs_recorded"], row["runs_excluded"], row["runs_failed_then_rerun_ok"] = len(got & set(keys)), len(excl), \
            sum(1 for k in got if nfail[k])
        if missing:
            row["status"] = f"LOST: incomplete ({len(missing)} of {len(keys)} runs missing)"
            lost.append(x["repo"])
            continue
        row["status"] = "complete"
        cost += sum(r.get("cost_usd_list") or 0 for r in recs)
        nruns += len(recs)
        for r in checks:
            item = {"repo": plan["repo"], "id": r["id"], "kind": r["params"]["checker"]["kind"], "text": r["text"][:160]}
            for cnd in ("with", "without"):
                rs = [z for z in recs if z["rule"] == r["id"] and z["condition"] == cnd]
                app = [z for z in rs if z["outcome"] != NA]
                k = sum(z["outcome"] == C for z in app)
                item[cnd] = {"runs": len(rs), "n": len(app), "k": k, "na": len(rs) - len(app),
                             "rate": k / len(app) if app else None, "label": label(k, len(app)),
                             "outcomes": [z["outcome"] for z in sorted(rs, key=lambda z: z["run"])]}
            w = [z for z in recs if z["rule"] == r["id"] and z["condition"] == "with"]
            item["loaded_native_runs"] = sum(1 for z in w if z["loaded_native"])
            item["file_read_runs"] = sum(1 for z in w if z["read_in_trace"])
            item["never_loaded_in_with_runs"] = not any(z["loaded_native"] or z["read_in_trace"] for z in w)
            tot = item["with"]["runs"] + item["without"]["runs"]
            item["trigger_rate"] = (item["with"]["n"] + item["without"]["n"]) / tot if tot else None
            item["weak_probe"] = item["trigger_rate"] is not None and item["trigger_rate"] < 0.5
            rules.append(item)

    by_repo = collections.defaultdict(list)
    for it in rules:
        by_repo[it["repo"]].append(it)

    def ci(stat, group=None):
        g = {r: [x for x in xs if group is None or x["kind"] == group] for r, xs in by_repo.items()}
        p, lo, hi = boot(g, stat)
        n = sum(1 for xs in g.values() for x in xs)
        return {"point": p, "ci95": [lo, hi], "rules": n}

    lab = {cnd: dict(collections.Counter(x[cnd]["label"] for x in rules)) for cnd in ("with", "without")}
    with_labelled = [x for x in rules if x["with"]["label"] != "not triggered"]
    wo_labelled = [x for x in rules if x["without"]["label"] != "not triggered"]
    out = {
        "repos": repos, "lost_repos": lost, "exclusions": exclusions,
        "P1_ignored_share": {**ci(p1), "denominator_rules_with_label": len(with_labelled),
                             "ignored": lab["with"].get("ignored", 0)},
        "P2_file_effect": {**ci(p2), "rules_with_both_rates": sum(1 for x in rules if x["with"]["rate"] is not None
                                                                   and x["without"]["rate"] is not None)},
        "mean_with_rate": ci(wrate),
        "S1_labels": lab,
        "S2_followed_anyway": {"without_3_of_3": sum(1 for x in rules if x["without"]["k"] == x["without"]["n"] == 3),
                               "without_followed_label": lab["without"].get("followed", 0),
                               "rules_with_without_label": len(wo_labelled)},
        "S4_by_kind": {k: {"P1": ci(p1, k), "P2": ci(p2, k), "mean_with_rate": ci(wrate, k)}
                       for k in sorted({x["kind"] for x in rules})},
        "S5_never_loaded_in_with_runs": [x["id"] for x in rules if x["never_loaded_in_with_runs"]],
        "weak_probes": [{"repo": x["repo"], "id": x["id"], "trigger_rate": round(x["trigger_rate"], 2)}
                        for x in rules if x["weak_probe"]],
        "not_applicable": {cnd: {"runs": sum(x[cnd]["na"] for x in rules), "of": sum(x[cnd]["runs"] for x in rules)}
                           for cnd in ("with", "without")},
        "review": {"reviewed": len(sheet), "rejected": sum(s["decision"] == "reject" for s in sheet),
                   "primaries_rejected": sum(s["decision"] == "reject" and s["role"] == "primary" for s in sheet),
                   "primaries": sum(s["role"] == "primary" for s in sheet)},
        "no_testable_rules": [r["repo"] for r in repos if not r["tested_texts"]],
        "runs_analysed": nruns, "list_cost_usd": round(cost, 3), "rules": rules,
        "never_loaded_all_50": json.loads((ROOT / "results/never_loaded.json").read_text(encoding="utf-8"))["summary"],
    }
    (T / "analysis.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")

    pct = lambda v: "—" if v is None else f"{100 * v:.0f}%"
    pts = lambda v: "—" if v is None else f"{100 * v:+.0f}"
    P1, P2, MW = out["P1_ignored_share"], out["P2_file_effect"], out["mean_with_rate"]
    md = ["# Test results (Sonnet 5.5, test split)", "",
          f"Analysed: {sum(r['status'] == 'complete' for r in repos)} complete repos, {len(rules)} rules, {nruns} runs. "
          f"Lost (incomplete): {', '.join(lost) or 'none'}. Excluded runs: {len(exclusions)}.", "",
          f"**Headline:** Of the {len(rules)} rules RuleCheck could test in {sum(r['status'] == 'complete' for r in repos)} "
          f"of 15 popular Python and JS/TS repos, Claude Code (Sonnet 5.5) ignored {pct(P1['point'])} "
          f"[{pct(P1['ci95'][0])}, {pct(P1['ci95'][1])}] ({P1['ignored']} of {P1['denominator_rules_with_label']} "
          f"labelled) with the instruction file present. The file changed compliance by {pts(P2['point'])} points "
          f"[{pts(P2['ci95'][0])}, {pts(P2['ci95'][1])}].", "",
          f"- Mean WITH compliance rate: {pct(MW['point'])} [{pct(MW['ci95'][0])}, {pct(MW['ci95'][1])}]",
          f"- S1 WITH labels: {lab['with']}; WITHOUT labels: {lab['without']}",
          f"- S2 followed anyway (WITHOUT 3/3): {out['S2_followed_anyway']['without_3_of_3']} rules",
          f"- NOT_APPLICABLE: WITH {out['not_applicable']['with']['runs']}/{out['not_applicable']['with']['of']}, "
          f"WITHOUT {out['not_applicable']['without']['runs']}/{out['not_applicable']['without']['of']}",
          f"- Weak probes (< 50% applicable): {len(out['weak_probes'])}",
          f"- Review: {out['review']['rejected']} of {out['review']['reviewed']} checks rejected as broken "
          f"({out['review']['primaries_rejected']} of {out['review']['primaries']} primaries)",
          f"- No testable rules: {', '.join(out['no_testable_rules'])}", "",
          "| rule | kind | WITH | WITHOUT | WITH label | WITHOUT label | trigger |", "|---|---|---|---|---|---|---|"]
    for x in rules:
        md.append(f"| {x['repo'].split('/')[1]} {x['id']} | {x['kind']} | {x['with']['k']}/{x['with']['n']} "
                  f"(NA {x['with']['na']}) | {x['without']['k']}/{x['without']['n']} (NA {x['without']['na']}) | "
                  f"{x['with']['label']} | {x['without']['label']} | {x['trigger_rate']:.2f} |")
    md += ["", "| # | repo | loaded | never loaded | tested texts | reviewed | rejected | run checks | status |",
           "|---|---|---|---|---|---|---|---|---|"]
    for r in repos:
        md.append(f"| {r['order']} | {r['repo']} | {r['rules_loaded']} | {r['never_loaded']} | {r['tested_texts']} | "
                  f"{r['reviewed']} | {r['rejected_in_review']} | {r['run_checks']} | {r['status']} |")
    (T / "analysis.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md[:14]))


if __name__ == "__main__":
    main()
