"""Matcher precision and recall vs the corpus labels (AI-assisted: rater 1 = Sonnet subagents; TAXONOMY.md).

Reported on the whole labelled set and on two fixed halves by repo: "tune" (the 15 repos whose misses were read while
designing matchers, from 2026-12-07 on) and "hold" (the other 15, never read for design). Precision = share of tested
rules labelled C; recall = share of C rules tested. Every tested parameter set must also pass its checker controls.
"""
import collections, glob, hashlib, json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from rulecheck.rules import match
from rulecheck.checkers import selftest

rules = [json.loads(l) for l in open(ROOT / "corpus/rules.jsonl", encoding="utf-8")]
lab = {}
for p in glob.glob(str(ROOT / "corpus/labels/batch_*.jsonl")):
    for l in open(p, encoding="utf-8"):
        if l.strip(): d = json.loads(l); lab[d["uid"]] = d
repos = sorted({r["uid"].split(":")[0] for r in rules},
               key=lambda x: hashlib.sha256(("rulecheck-recall-2026-12-07|" + x).encode()).hexdigest())
TUNE = set(repos[:15])
n = collections.Counter(); bytype = collections.defaultdict(collections.Counter); fps = []; ctl = []
for r in rules:
    st, kind, params = match(r["raw"] or r["text"], None)
    d = lab[r["uid"]]; c = d["cls"] == "C"
    half = "tune" if r["uid"].split(":")[0] in TUNE else "hold"
    for h in (half, "all"):
        n[(h, "C")] += c
        if st == "tested":
            n[(h, "T")] += 1; n[(h, "TP")] += c
    if st == "tested":
        bytype[kind]["tp" if c else "fp"] += 1
        if not c: fps.append((half, kind, d["cls"], r["text"][:120]))
        if selftest(kind, params): ctl.append(r["uid"])
out = {h: {"tested": n[(h, "T")], "tp": n[(h, "TP")], "c_rules": n[(h, "C")],
           "precision_vs_C": round(n[(h, "TP")] / max(1, n[(h, "T")]), 3), "recall_of_C": round(n[(h, "TP")] / n[(h, "C")], 3)}
       for h in ("all", "tune", "hold")}
out["by_type"] = {k: dict(v) for k, v in bytype.items()}
out["controls_failing"] = ctl
out["tune_repos"] = sorted(TUNE)
print(json.dumps({h: out[h] for h in ("all", "tune", "hold")}, indent=1), "\ncontrols failing:", len(ctl))
(ROOT / "corpus/matcher_precision.json").write_text(json.dumps({**out, "false_positives": fps}, indent=1, ensure_ascii=False),
                                                    encoding="utf-8")
