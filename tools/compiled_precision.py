"""Compiled matcher precision/recall against the corpus labels (AI-assisted), for one half (tune | hold).

A rule counts as tested only if its frozen checker passed verification. Rules not yet compiled are reported as
coverage, not counted as misses, so a partial run is never mistaken for low recall.
  python tools/compiled_precision.py tune [compiled/iter/<prompt hash>] [votes folder]
With a votes folder (compiled v4, PREREG Deviation 5) a rule counts as tested only if v3 tests it AND the vote says
checkable. The held-out half is never scored with votes.
"""
import collections
import glob
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.compile_rules import rules_for, text_key, frozen_path  # noqa: E402


def main(which: str, out: pathlib.Path, votes: pathlib.Path | None = None):
    if votes is not None and which == "hold":
        sys.exit("REFUSED: v4 is never scored on the held-out half (PREREG Deviation 5)")
    vdocs = {}
    lab = {}
    for p in glob.glob(str(ROOT / "corpus/labels/batch_*.jsonl")):
        for l in open(p, encoding="utf-8"):
            if l.strip():
                d = json.loads(l); lab[d["uid"]] = d
    docs, n = {}, collections.Counter()
    reasons = collections.Counter()
    for repo, sha, r in rules_for(which):
        fp = frozen_path(repo, sha, out)
        if repo not in docs:
            docs[repo] = json.loads(fp.read_text(encoding="utf-8")) if fp.exists() else {"by_text": {}}
        e = docs[repo]["by_text"].get(text_key(r["raw"] or r["text"]))
        c = lab[r["uid"]]["cls"] == "C"
        n["rules"] += 1
        if e is None:
            n["not compiled"] += 1
            continue
        n["compiled"] += 1; n["C"] += c
        tested = bool(e.get("tested"))
        if tested and votes is not None:
            if repo not in vdocs:
                vp = frozen_path(repo, sha, votes)
                vdocs[repo] = json.loads(vp.read_text(encoding="utf-8")) if vp.exists() else {"by_text": {}}
            v = vdocs[repo]["by_text"].get(text_key(r["raw"] or r["text"]))
            if v is None:
                n["v3 tested, not yet voted"] += 1
                tested = False
            elif not v.get("checkable"):
                n["vote_rejected"] += 1; n["vote_rejected_C"] += c
                tested = False
        if tested:
            n["tested"] += 1; n["tp"] += c
        elif e.get("output", {}) and (e.get("output") or {}).get("checkable"):
            reasons["rejected: " + ((e.get("verification") or {}).get("problems") or ["?"])[0][:40]] += 1
            n["fn_rejected"] += c
    # re-weighted to the half's real class mix (for label-stratified samples): recall on C and the false-accept rate on
    # non-C are each unbiased; population precision = R*C_all / (R*C_all + F*nonC_all)
    c_all = sum(lab[r["uid"]]["cls"] == "C" for _, _, r in rules_for(which))
    non_all = n["rules"] - c_all
    fp = n["tested"] - n["tp"]
    non_compiled = n["compiled"] - n["C"]
    R = n["tp"] / max(1, n["C"]); F = fp / max(1, non_compiled)
    est = (R * c_all) / max(1e-9, R * c_all + F * non_all)
    res = {"set": which, "votes": str(votes) if votes else None, **n, "false_accept_rate_nonC": round(F, 3),
           "precision_reweighted_to_half": round(est, 3), "precision_vs_C": round(n["tp"] / max(1, n["tested"]), 3),
           "recall_of_C": round(n["tp"] / max(1, n["C"]), 3), "rejections": reasons.most_common(12)}
    print(json.dumps(res, indent=1))
    (out / (f"score_{which}_{votes.name}.json" if votes else f"score_{which}.json")).write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1], pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "compiled",
         pathlib.Path(sys.argv[3]).resolve() if len(sys.argv) > 3 else None)
