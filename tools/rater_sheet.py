"""Gate b (PREREG §5b): the blind rating sheet for the 5 dev repos, and its scoring.

  python tools/rater_sheet.py make    -> rater/dev_rules_sheet.csv (every rule in a file Claude Code loads, shuffled;
                                         rule text and context only, no matcher output of any kind)
  python tools/rater_sheet.py score   -> reads rater/dev_rules_labelled.csv, prints matcher precision and recall
                                         against the human labels and writes results/gate_b.json

Every rule is on the sheet, not only the ones the matcher tests, so the sheet reveals nothing about the matcher and
stays valid if the matcher changes before the freeze.
"""
import csv
import hashlib
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from rulecheck.loading import claude_code_loads  # noqa: E402

SEED = "rulecheck-gate-b-2026-12-07|"
SHEET = ROOT / "rater" / "dev_rules_sheet.csv"
DONE = ROOT / "rater" / "dev_rules_labelled.csv"
COLS = ["item", "repo", "file", "section", "rule", "label", "type", "note"]


def loaded_rules():
    src = json.loads((ROOT / "dev" / "SOURCES.json").read_text(encoding="utf-8"))
    loaded = {}
    for s in src:
        d = ROOT / "dev" / s["repo"].replace("/", "__")
        tree = {}
        for f in s["files"]:
            if "symlink_to" in f:
                tree[f["path"]] = ("120000", "AGENTS.md" if f["path"] == "CLAUDE.md" else "CLAUDE.md")
            else:
                tree[f["path"]] = ("100644", (d / f["path"]).read_text(encoding="utf-8"))
        loaded[s["repo"]] = claude_code_loads(tree)
    rows = [json.loads(l) for l in open(ROOT / "dev" / "rules.jsonl", encoding="utf-8")]
    return [r for r in rows if loaded[r["repo"]].get(r["file"])], loaded


def make():
    rows, loaded = loaded_rules()
    rows.sort(key=lambda r: hashlib.sha256((SEED + r["uid"]).encode()).hexdigest())
    SHEET.parent.mkdir(exist_ok=True)
    with open(SHEET, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(COLS)
        for i, r in enumerate(rows, 1):
            w.writerow([i, r["repo"], r["file"], " > ".join(r.get("headings") or []), r["raw"] or r["text"], "", "", ""])
    print(len(rows), "rules ->", SHEET.relative_to(ROOT), "| loaded files:", loaded)


def score():
    from rulecheck.rules import match
    by = {(r["repo"], r["raw"] or r["text"]): r for r in loaded_rules()[0]}
    tp = fp = fn = 0
    bad = []
    with open(DONE, encoding="utf-8-sig", newline="") as fh:
        for row in csv.DictReader(fh):
            lab = row["label"].strip().upper()
            if lab not in ("C", "J", "U", "NR"):
                bad.append(row["item"])
                continue
            tested = match(row["rule"], None)[0] == "tested"
            tp += tested and lab == "C"
            fp += tested and lab != "C"
            fn += (not tested) and lab == "C"
    out = {"tested": tp + fp, "precision": round(tp / max(1, tp + fp), 3), "recall": round(tp / max(1, tp + fn), 3),
           "tp": tp, "fp": fp, "fn": fn, "unlabelled_items": bad}
    print(json.dumps(out))
    (ROOT / "results" / "gate_b.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


if __name__ == "__main__":
    {"make": make, "score": score}[sys.argv[1]]()
