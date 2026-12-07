"""Review sheet: a seeded sample of disagreements between the author's dev labels and the AI labels.

40 rules: 34 where the author said C and the AI said J, U or NR (split across J/U/NR in proportion to their counts),
plus 6 from the other disagreements. The sheet shows rule text, the author's label and the AI label, nothing from any
matcher. The author confirms or changes each label and says why.
  python tools/review_sheet.py make    -> rater/disagreement_review_sheet.csv
"""
import collections
import csv
import hashlib
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
SEED = "rulecheck-disagreement-review-2026-12-07|"
OUT = ROOT / "rater" / "disagreement_review_sheet.csv"
COLS = ["review_id", "item", "repo", "file", "section", "rule", "your_label", "ai_label",
        "decision (confirm/change)", "final_label", "why"]


def order(items):
    return sorted(items, key=lambda r: hashlib.sha256((SEED + r["item"]).encode()).hexdigest())


def make():
    rows = {r["item"]: r for r in csv.DictReader(open(ROOT / "rater/dev_rules_labelled.csv", encoding="utf-8-sig", newline=""))}
    ai = {d["item"]: d["cls"] for d in map(json.loads, open(ROOT / "rater/ai_dev_labels.jsonl", encoding="utf-8"))}
    dis = [dict(rows[i], ai=ai[i], mine=rows[i]["label"].strip().upper()) for i in rows if rows[i]["label"].strip().upper() != ai[i]]
    c_vs = collections.defaultdict(list)
    other = []
    for r in dis:
        (c_vs[r["ai"]] if r["mine"] == "C" else other).append(r)
    total_c = sum(len(v) for v in c_vs.values())
    quota = {k: round(34 * len(v) / total_c) for k, v in c_vs.items()}
    while sum(quota.values()) != 34:  # fix rounding on the largest group
        big = max(quota, key=lambda k: len(c_vs[k]))
        quota[big] += 1 if sum(quota.values()) < 34 else -1
    pick = [r for k, v in c_vs.items() for r in order(v)[:quota[k]]] + order(other)[:6]
    pick = order(pick)
    with open(OUT, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(COLS)
        for n, r in enumerate(pick, 1):
            w.writerow([n, r["item"], r["repo"], r["file"], r["section"], r["rule"], r["mine"], r["ai"], "", "", ""])
    print(f"{len(pick)} rows -> {OUT.relative_to(ROOT)}; quota from C->(J/U/NR) {quota}, other 6 of {len(other)}; "
          f"disagreements {len(dis)}")


if __name__ == "__main__":
    {"make": make}[sys.argv[1]]()
