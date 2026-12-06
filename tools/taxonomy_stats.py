"""Shares per class/type from corpus/labels/batch_*.jsonl, plus reliability vs the blind second rater."""
import collections, json, math, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
rules = {json.loads(l)["uid"]: json.loads(l) for l in open(ROOT/"corpus/rules.jsonl", encoding="utf-8")}
lab = {}
for p in sorted((ROOT/"corpus/labels").glob("batch_*.jsonl")):
    for l in open(p, encoding="utf-8"):
        if l.strip():
            d = json.loads(l); lab[d["uid"]] = d
missing = set(rules) - set(lab); extra = set(lab) - set(rules)
cls = collections.Counter(d["cls"] for d in lab.values())
n_rules = sum(v for k, v in cls.items() if k != "NR")
def wilson(k, n, z=1.96):
    if n == 0: return (0, 0)
    p = k/n; d = 1+z*z/n; c = (p+z*z/(2*n))/d; h = z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return (c-h, c+h)
out = {"units": len(lab), "missing": len(missing), "extra": len(extra), "classes": dict(cls), "rules": n_rules}
out["shares"] = {k: {"n": cls[k], "share": round(cls[k]/n_rules, 3), "wilson95": [round(x, 3) for x in wilson(cls[k], n_rules)]} for k in "CJU"}
types = collections.Counter(d["type"] for d in lab.values() if d["cls"] == "C")
out["checkable_types"] = types.most_common()
# per-repo: share of rules checkable, and repos with >=1 checkable rule of each type
per_repo = collections.defaultdict(collections.Counter); repo_types = collections.defaultdict(set)
for u, d in lab.items():
    r = rules[u]["repo"]; per_repo[r][d["cls"]] += 1
    if d["cls"] == "C": repo_types[d["type"]].add(r)
out["repos_with_type"] = sorted(((t, len(s)) for t, s in repo_types.items()), key=lambda x: -x[1])
shares = sorted(round(c["C"]/max(1, c["C"]+c["J"]+c["U"]), 2) for c in per_repo.values())
out["per_repo_checkable_share"] = {"min": shares[0], "median": shares[len(shares)//2], "max": shares[-1]}
out["per_batch_classes"] = {}
for p in sorted((ROOT/"corpus/labels").glob("batch_*.jsonl")):
    out["per_batch_classes"][p.stem] = dict(collections.Counter(json.loads(l)["cls"] for l in open(p, encoding="utf-8") if l.strip()))
# reliability
r2 = [json.loads(l) for l in open(ROOT/"corpus/labels/rater2_sample.jsonl")]
pairs = [(lab[d["uid"]]["cls"], d["cls"]) for d in r2 if d["uid"] in lab]
agree = sum(a == b for a, b in pairs)/len(pairs)
cats = "NR C J U".split()
pa = collections.Counter(a for a, _ in pairs); pb = collections.Counter(b for _, b in pairs); n = len(pairs)
pe = sum(pa[c]*pb[c] for c in cats)/(n*n)
conf = collections.Counter(pairs)
# binary C vs not-C among both-say-rule
cb = [(a == "C", b == "C") for a, b in pairs]
out["reliability"] = {"n": n, "agreement": round(agree, 3), "kappa": round((agree-pe)/(1-pe), 3),
                      "confusion(rater1,rater2)": {f"{a}>{b}": v for (a, b), v in sorted(conf.items())},
                      "C_vs_notC_agreement": round(sum(a == b for a, b in cb)/n, 3)}
(ROOT/"corpus/taxonomy_stats.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
