"""Gate b (PREREG Deviation 5): score the regex matcher, compiled v3 and compiled v4 once against the author's blind dev
labels. Written before the labels were opened.

  python tools/gate_score.py

Refuses unless the labels file has the sha256 recorded in PREREG and the tag `compiled-v4` exists. A rule counts as
tested by:
  regex  the frozen regex matcher (rulecheck.rules.match, as in tools/rater_sheet.py score);
  v3     its compiled checker passed verification (compiled/dev/, prompt ecd29a4d4798);
  v4     v3 tests it AND the frozen second vote (compiled/dev/votes_1fb69860639c_haiku/) says checkable.
Gates: precision >= 0.8 and recall >= 0.5 (C = testable). If more than one matcher passes, the one with the higher
recall is used (ties: higher precision). Writes results/gate_b_all.json.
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
from rulecheck.rules import match  # noqa: E402

LABELS = ROOT / "rater" / "dev_rules_labelled.csv"
LABELS_SHA = "4fe2a9c9344d717e411b8bf4aeac36ba1c829fff4d4d46b79dae103aee56fc69"
DEV = ROOT / "compiled" / "dev"
VOTES = DEV / "votes_1fb69860639c_haiku"
GATE_P, GATE_R = 0.8, 0.5


def frozen(folder: pathlib.Path, repo: str, sha: str) -> dict:
    p = folder / f"{repo.replace('/', '__')}@{sha[:12]}.json"
    return json.loads(p.read_text(encoding="utf-8"))["by_text"] if p.exists() else {}


def main():
    if hashlib.sha256(LABELS.read_bytes()).hexdigest() != LABELS_SHA:
        sys.exit("REFUSED: labels file hash differs from the one recorded in PREREG")
    if subprocess.run(["git", "-C", str(ROOT), "rev-parse", "-q", "--verify", "refs/tags/compiled-v4"],
                      capture_output=True).returncode != 0:
        sys.exit("REFUSED: compiled-v4 is not tagged yet")
    shas = {r["repo"]: r["sha"] for r in json.loads((ROOT / "data/reduced_set.json").read_text(encoding="utf-8"))["dev"]}
    v3 = {repo: frozen(DEV, repo, sha) for repo, sha in shas.items()}
    v4 = {repo: frozen(VOTES, repo, sha) for repo, sha in shas.items()}
    n = {m: {"tp": 0, "fp": 0, "fn": 0} for m in ("regex", "v3", "v4")}
    labels, unlabelled, missing = {}, [], []
    with open(LABELS, encoding="utf-8-sig", newline="") as fh:
        for row in csv.DictReader(fh):
            lab = (row.get("label") or "").strip().upper()
            if lab not in ("C", "J", "U", "NR"):
                unlabelled.append(row["item"])
                continue
            labels[lab] = labels.get(lab, 0) + 1
            repo, key = row["repo"], text_key(row["rule"])
            e = v3.get(repo, {}).get(key)
            if e is None:
                missing.append(row["item"])
            t3 = bool(e and e.get("tested"))
            v = v4.get(repo, {}).get(key)
            if t3 and v is None:
                missing.append(row["item"] + " (vote)")
            tested = {"regex": match(row["rule"], None)[0] == "tested", "v3": t3, "v4": t3 and bool(v and v.get("checkable"))}
            for m, t in tested.items():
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
           "chosen": passing[0] if passing else None,
           "note": "picked as the best of the passing matchers" if len(passing) > 1 else ""}
    (ROOT / "results" / "gate_b_all.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
