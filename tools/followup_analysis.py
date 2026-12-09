"""PREREG Deviation 9: the exploratory follow-up (3 rules), scored like the main test, reported separately.

Reads results/followup/<name>/ and, for comparison, the same rules in results/test/<name>/. Writes
results/followup/analysis.json and fills the `<!--auto:followup-->` block of RESULTS.md. Never touches the main
test's numbers (P1, P2, CIs, headline).
"""
import collections
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.test_analysis import label  # noqa: E402  (the main test's labels)

C, NA = "COMPLIANT", "NOT_APPLICABLE"
RUNS = 3
FOLLOWUP = [("ECC", "CLAUDE.md#962ee4"), ("langchain", "AGENTS.md#37f509"), ("archify", "AGENTS.md#175d63")]


def side(recs, rid, cnd):
    rs = sorted([z for z in recs if z["rule"] == rid and z["condition"] == cnd], key=lambda z: z["run"])
    app = [z for z in rs if z["outcome"] != NA]
    k = sum(z["outcome"] == C for z in app)
    return {"runs": len(rs), "n": len(app), "k": k, "na": len(rs) - len(app), "rate": k / len(app) if app else None,
            "label": label(k, len(app)), "outcomes": [z["outcome"] for z in rs]}


def load(path):
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()] if path.exists() else []


def main():
    out = {"rules": [], "runs": 0, "cost_usd_list": 0.0, "failures": [], "excluded": []}
    for name, rid in FOLLOWUP:
        d = ROOT / "results/followup" / name
        plan = json.loads((d / "run_plan.json").read_text(encoding="utf-8"))
        recs, fl = load(d / "runs.jsonl"), load(d / "runs.failures.jsonl")
        keys = [f"{plan['repo']}|{rid}|{c}|sonnet|r{j}" for j in range(RUNS) for c in ("with", "without")]
        got, nfail = {r["key"] for r in recs}, collections.Counter(f["key"] for f in fl)
        out["failures"] += [{"key": f["key"], "error": f["error"][:200]} for f in fl]
        out["excluded"] += [k for k in keys if k not in got and nfail[k] >= 2]
        missing = [k for k in keys if k not in got and nfail[k] < 2]
        main_recs = load(ROOT / "results/test" / name / "runs.jsonl")
        item = {"repo": plan["repo"], "id": rid, "change": plan["followup"]["change"],
                "complete": not missing, "missing": missing,
                "with": side(recs, rid, "with"), "without": side(recs, rid, "without"),
                "main_with": side(main_recs, rid, "with"), "main_without": side(main_recs, rid, "without"),
                "loaded_native_runs": sum(1 for z in recs if z["condition"] == "with" and z["loaded_native"])}
        w, wo = item["with"]["rate"], item["without"]["rate"]
        item["effect"] = (w - wo) if w is not None and wo is not None else None
        out["rules"].append(item)
        out["runs"] += len(recs)
        out["cost_usd_list"] += sum(r.get("cost_usd_list") or 0 for r in recs)
    (ROOT / "results/followup/analysis.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    fill(out)
    print(json.dumps({k: v for k, v in out.items() if k != "rules"}, indent=1))
    for r in out["rules"]:
        print(r["repo"], r["id"], "WITH", r["with"]["outcomes"], "WITHOUT", r["without"]["outcomes"])


def frac(s):
    return f"{s['k']}/{s['n']} (NA {s['na']})"


def fill(out):
    rows = ["| rule | change | follow-up WITH | follow-up WITHOUT | labels (WITH / WITHOUT) | WITH − WITHOUT | "
            "main test WITH | main test WITHOUT |", "|---|---|---|---|---|---|---|---|"]
    for r in out["rules"]:
        eff = "n/a" if r["effect"] is None else f"{r['effect'] * 100:+.0f} points"
        rows.append(f"| {r['repo'].split('/')[1]} {r['id']} | {r['change']} | {frac(r['with'])} | {frac(r['without'])} "
                    f"| {r['with']['label']} / {r['without']['label']} | {eff} | {frac(r['main_with'])} "
                    f"({r['main_with']['label']}) | {frac(r['main_without'])} ({r['main_without']['label']}) |")
    rows += ["", f"{out['runs']} follow-up runs, ${out['cost_usd_list']:.3f} list; failures {len(out['failures'])}"
             f"{' (each retried once)' if out['failures'] else ''}, excluded {len(out['excluded'])}. Not pooled with the main test: P1, P2 and their CIs "
             "above are unchanged."]
    p = ROOT / "RESULTS.md"
    b = p.read_bytes()
    crlf = b"\r\n" in b
    s = b.decode("utf-8").replace("\r\n", "\n")
    block = "<!--auto:followup-->\n" + "\n".join(rows) + "\n<!--/auto-->"
    s, n = re.subn(r"<!--auto:followup-->\n.*?\n<!--/auto-->", lambda m: block, s, flags=re.S)
    if n != 1:
        raise SystemExit("RESULTS.md has no single <!--auto:followup--> block")
    if crlf:
        s = s.replace("\n", "\r\n")
    p.write_bytes(s.encode("utf-8"))


if __name__ == "__main__":
    main()
