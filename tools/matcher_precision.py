"""Matcher precision vs corpus labels (PLAN §10.2): of the rules RuleCheck would test, the share labelled C."""
import collections, glob, json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from rulecheck.rules import match
rules = [json.loads(l) for l in open(ROOT/"corpus/rules.jsonl", encoding="utf-8")]
lab = {}
for p in glob.glob(str(ROOT/"corpus/labels/batch_*.jsonl")):
    for l in open(p, encoding="utf-8"):
        if l.strip(): d = json.loads(l); lab[d["uid"]] = d
res = collections.Counter(); bytype = collections.defaultdict(collections.Counter); fps = []
for r in rules:
    st, kind, params = match(r["raw"] or r["text"], None)
    d = lab[r["uid"]]
    if st == "tested":
        ok = d["cls"] == "C"
        bytype[kind]["tp" if ok else "fp"] += 1
        if not ok: fps.append((kind, d["cls"], r["text"][:120]))
    res[(st, d["cls"])] += 1
tested = sum(v for (s, _), v in res.items() if s == "tested")
tp = res[("tested", "C")]; allc = sum(v for (_, c), v in res.items() if c == "C")
out = {"tested": tested, "precision_vs_C": round(tp/max(1, tested), 3), "recall_of_C": round(tp/allc, 3),
       "tested_by_label": {c: res[("tested", c)] for c in ["C", "J", "U", "NR"]},
       "by_type": {k: dict(v) for k, v in bytype.items()}}
print(json.dumps(out, indent=1))
(ROOT/"corpus/matcher_precision.json").write_text(json.dumps({**out, "false_positives": fps}, indent=1, ensure_ascii=False), encoding="utf-8")
for f in fps[:40]: print(f)
