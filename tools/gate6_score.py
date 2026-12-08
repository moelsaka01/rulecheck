"""New blind gate (PREREG Deviation 6): score frozen v5 and frozen v3 once against the author's blind gate labels.
Written and committed before the gate rules are compiled and before the labels are opened.

  python tools/gate6_score.py

Refuses unless the labels file has the sha256 recorded in PREREG and the tag `compiled-v5` exists. A rule counts as
tested by a matcher when its compiled checker passed verification:
  v5  compiled/gate/v5/  (prompt 5f9788593d86 = compiled/PROMPT.md at compiled-v5)
  v3  compiled/gate/v3/  (prompt ecd29a4d4798 = compiled/prompt_versions/PROMPT_v3_ecd29a4d4798.md)
A failed compile call counts as not tested. Rules are matched by (repo, text key of the `rule` column).
Gates: precision >= 0.8 and recall >= 0.5 (C = testable). If both pass, the one with higher recall is used (ties:
higher precision); if neither passes, that is reported. Writes results/gate6.json.
"""
import csv
import hashlib
import json
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from rulecheck.compiled import text_key  # noqa: E402

LABELS = ROOT / "rater" / "gate_rules_labelled.csv"
LABELS_SHA = "d07854c251353aa1e23a9f185e32c83f5052945fef48d5d19d589df0e6bcda44"
MATCHERS = {"v5": (ROOT / "compiled/gate/v5", "5f9788593d86"), "v3": (ROOT / "compiled/gate/v3", "ecd29a4d4798")}
GATE_P, GATE_R = 0.8, 0.5


def main():
    if hashlib.sha256(LABELS.read_bytes()).hexdigest() != LABELS_SHA:
        sys.exit("REFUSED: gate labels hash differs from the one recorded in PREREG")
    if subprocess.run(["git", "-C", str(ROOT), "rev-parse", "-q", "--verify", "refs/tags/compiled-v5"],
                      capture_output=True).returncode != 0:
        sys.exit("REFUSED: compiled-v5 is not tagged yet")
    shas = {s["repo"]: s["sha"] for s in json.loads((ROOT / "gate/SOURCES.json").read_text(encoding="utf-8"))}
    by = {}
    for m, (folder, ph) in MATCHERS.items():
        by[m] = {}
        for repo, sha in shas.items():
            p = folder / f"{repo.replace('/', '__')}@{sha[:12]}.json"
            if p.exists():
                d = json.loads(p.read_text(encoding="utf-8"))
                if not d["prompt_sha256"].startswith(ph):
                    sys.exit(f"REFUSED: {p} was compiled with prompt {d['prompt_sha256'][:12]}, expected {ph}")
                by[m][repo] = d["by_text"]
    n = {m: {"tp": 0, "fp": 0, "fn": 0, "failed_calls": 0} for m in MATCHERS}
    labels, unlabelled, missing = {}, [], {m: [] for m in MATCHERS}
    with open(LABELS, encoding="utf-8-sig", newline="") as fh:
        for row in csv.DictReader(fh):
            lab = (row.get("label") or "").strip().upper()
            if lab not in ("C", "J", "U", "NR"):
                unlabelled.append(row["item"])
                continue
            labels[lab] = labels.get(lab, 0) + 1
            for m in MATCHERS:
                e = by[m].get(row["repo"], {}).get(text_key(row["rule"]))
                if e is None:
                    missing[m].append(row["item"])
                n[m]["failed_calls"] += bool(e and "error" in e)
                t = bool(e and e.get("tested"))
                n[m]["tp"] += t and lab == "C"
                n[m]["fp"] += t and lab != "C"
                n[m]["fn"] += (not t) and lab == "C"
    res = {}
    for m, c in n.items():
        p = c["tp"] / max(1, c["tp"] + c["fp"])
        r = c["tp"] / max(1, c["tp"] + c["fn"])
        res[m] = {**c, "tested": c["tp"] + c["fp"], "precision": round(p, 3), "recall": round(r, 3),
                  "passes": p >= GATE_P and r >= GATE_R}
    passing = sorted((m for m in res if res[m]["passes"]), key=lambda m: (-res[m]["recall"], -res[m]["precision"]))
    out = {"labels_sha256": LABELS_SHA, "label_counts": labels, "unlabelled_items": unlabelled,
           "not_compiled_items": missing, "gates": {"precision": GATE_P, "recall": GATE_R}, "matchers": res,
           "chosen": passing[0] if passing else None}
    (ROOT / "results" / "gate6.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
