"""Agreement between the author's dev labels and the AI labels (corpus protocol) on the same 179 rules.

Cohen's kappa on the four classes and on C vs not-C, plus the confusion table (rows: author, columns: AI).
Writes results/label_agreement.json.
"""
import collections
import csv
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
CLS = ["C", "J", "U", "NR"]


def kappa(pairs):
    n = len(pairs)
    po = sum(a == b for a, b in pairs) / n
    ca, cb = collections.Counter(a for a, _ in pairs), collections.Counter(b for _, b in pairs)
    pe = sum(ca[k] * cb[k] for k in set(ca) | set(cb)) / (n * n)
    return round(po, 3), round((po - pe) / (1 - pe), 3)


def main():
    author = {r["item"]: r["label"].strip().upper()
              for r in csv.DictReader(open(ROOT / "rater/dev_rules_labelled.csv", encoding="utf-8-sig", newline=""))}
    ai = {d["item"]: d["cls"] for d in map(json.loads, open(ROOT / "rater/ai_dev_labels.jsonl", encoding="utf-8")) if d}
    items = sorted(set(author) & set(ai), key=int)
    pairs = [(author[i], ai[i]) for i in items]
    table = {a: {b: sum(1 for x, y in pairs if x == a and y == b) for b in CLS} for a in CLS}
    po4, k4 = kappa(pairs)
    po2, k2 = kappa([(a == "C", b == "C") for a, b in pairs])
    out = {"n": len(pairs), "four_class": {"agreement": po4, "kappa": k4}, "C_vs_rest": {"agreement": po2, "kappa": k2},
           "author_counts": dict(collections.Counter(a for a, _ in pairs)), "ai_counts": dict(collections.Counter(b for _, b in pairs)),
           "confusion_rows_author_cols_ai": table}
    (ROOT / "results/label_agreement.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in out.items() if k != "confusion_rows_author_cols_ai"}))
    print("author \\ AI | " + " | ".join(CLS) + " | total")
    for a in CLS:
        print(f"{a:10} | " + " | ".join(f"{table[a][b]:3}" for b in CLS) + f" | {sum(table[a].values())}")
    print("total      | " + " | ".join(f"{sum(table[a][b] for a in CLS):3}" for b in CLS) + f" | {len(pairs)}")


if __name__ == "__main__":
    main()
