"""Deviation 6/7: the reviewed dev standard, and scoring a compile of the dev rules against it.

  python tools/v5_score.py standard                 write rater/dev_labels_reviewed.csv (the Deviation 7 standard)
  python tools/v5_score.py score FOLDER [--show]    precision/recall of a dev compile folder against that standard

The standard is the author's original labels (rater/dev_rules_labelled.csv, sha256 checked) with the 40 reviewed rows
replaced by their final_label (rater/disagreement_reviewed.csv, sha256 checked; rows matched by item). Dev only: this
tool never reads the gate sheet or the gate labels. A rule counts as tested when its compiled checker passed
verification. --show prints the misses and false positives (tuning diagnostics, dev rules only).
"""
import csv
import hashlib
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from rulecheck.compiled import text_key  # noqa: E402

LABELS = ROOT / "rater" / "dev_rules_labelled.csv"
LABELS_SHA = "4fe2a9c9344d717e411b8bf4aeac36ba1c829fff4d4d46b79dae103aee56fc69"
REVIEW = ROOT / "rater" / "disagreement_reviewed.csv"
REVIEW_SHA = "cd571b610a111da23fc1bd7104a202e0313be1a373d02267da418a1fd52aa631"
STANDARD = ROOT / "rater" / "dev_labels_reviewed.csv"
COLS = ["item", "repo", "file", "section", "rule", "original_label", "label", "changed_in_review"]


def rows(p):
    with open(p, encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def check(p, want):
    if hashlib.sha256(p.read_bytes()).hexdigest() != want:
        sys.exit(f"REFUSED: {p.name} hash differs from the one recorded in PREREG")


def build():
    check(LABELS, LABELS_SHA)
    check(REVIEW, REVIEW_SHA)
    final = {r["item"]: r["final_label"].strip().upper() for r in rows(REVIEW)}
    out = []
    for r in rows(LABELS):
        orig = r["label"].strip().upper()
        lab = final.get(r["item"], orig)
        out.append({"item": r["item"], "repo": r["repo"], "file": r["file"], "section": r["section"], "rule": r["rule"],
                    "original_label": orig, "label": lab, "changed_in_review": "yes" if lab != orig else ""})
    assert len(final) == 40 and all(i in {o["item"] for o in out} for i in final)
    with open(STANDARD, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, COLS)
        w.writeheader()
        w.writerows(out)
    counts = {c: sum(o["label"] == c for o in out) for c in ("C", "J", "U", "NR")}
    print(f"{len(out)} rules, {sum(bool(o['changed_in_review']) for o in out)} changed; {counts} -> {STANDARD.name}")


def standard():
    if not STANDARD.exists():
        sys.exit("run `standard` first")
    return rows(STANDARD)


def score(folder: pathlib.Path, show=False):
    shas = {r["repo"]: r["sha"] for r in json.loads((ROOT / "data/reduced_set.json").read_text(encoding="utf-8"))["dev"]}
    by = {}
    meta = {}
    for repo, sha in shas.items():
        p = folder / f"{repo.replace('/', '__')}@{sha[:12]}.json"
        if p.exists():
            d = json.loads(p.read_text(encoding="utf-8"))
            by[repo] = d["by_text"]
            meta[repo] = (d.get("model"), (d.get("prompt_sha256") or "")[:12])
    tp = fp = fn = 0
    missing, misses, fps, notchk = [], [], [], 0
    for r in standard():
        e = by.get(r["repo"], {}).get(text_key(r["rule"]))
        if e is None:
            missing.append(r["item"])
            continue
        t = bool(e.get("tested"))
        c = r["label"] == "C"
        tp += t and c
        fp += t and not c
        fn += (not t) and c
        if c and not t:
            out = e.get("output") or {}
            why = ("not checkable: " if out.get("checkable") is False else "verification: ") + (
                out.get("reason") or "; ".join((e.get("verification") or {}).get("problems", [])) or e.get("error", ""))
            misses.append((r["item"], r["repo"], r["rule"], why))
            notchk += out.get("checkable") is False
        if t and not c:
            fps.append((r["item"], r["repo"], r["label"], r["rule"], (e.get("output") or {}).get("checker")))
    p = tp / max(1, tp + fp)
    rc = tp / max(1, tp + fn)
    res = {"folder": str(folder.relative_to(ROOT)) if folder.is_relative_to(ROOT) else str(folder),
           "prompts": sorted(set(meta.values())), "tested": tp + fp, "tp": tp, "fp": fp, "fn": fn,
           "precision": round(p, 3), "recall": round(rc, 3), "c_missed_as_not_checkable": notchk,
           "not_compiled": missing}
    if show:
        print("--- reviewed-C rules not tested ---")
        for m in misses:
            print(f"[{m[0]} {m[1].split('/')[1]}] {m[2][:300]}\n    -> {m[3][:200]}")
        print("--- tested but not C ---")
        for f in fps:
            print(f"[{f[0]} {f[1].split('/')[1]} {f[2]}] {f[3][:300]}\n    -> {json.dumps(f[4])[:200]}")
    print(json.dumps(res, indent=1))
    return res


if __name__ == "__main__":
    if sys.argv[1:2] == ["standard"]:
        build()
    elif sys.argv[1:2] == ["score"]:
        score(pathlib.Path(sys.argv[2]).resolve(), "--show" in sys.argv)
    else:
        sys.exit(__doc__)
