"""Fresh blind gate for Deviation 6: about 150 rules from repos outside the study set and the corpus.

Pool: data/eligible.json, rank > 80 (the study set is ranks 1-50 with all dev and test repos; the corpus is 51-80),
primary language Python / TypeScript / JavaScript, each repo at its pinned SHA. Seeded repo order. For each repo: the
root instruction files with their git modes (symlinks resolved as Claude Code does), parsed with the frozen parser;
units in files Claude Code loads; up to 15 per repo (seeded). Repos are added until there are at least 150 units.

  python tools/gate_sheet.py   -> gate/ (SOURCES.json, files, rules.jsonl) and rater/gate_rules_sheet.csv (shuffled)

Only counts are printed: the rule texts are not shown (Deviation 6: Claude does not read them before compiled-v5).
"""
import base64
import csv
import hashlib
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.fetch_corpus import gh_json  # noqa: E402
from rulecheck.loading import ROOT_FILES, claude_code_loads, links  # noqa: E402
from rulecheck.parse import parse_repo  # noqa: E402

SALT = "rulecheck-gate6-2026-12-07|"
LANGS = {"Python", "TypeScript", "JavaScript"}
PER_REPO, TARGET = 15, 150
OUT = ROOT / "gate"
SHEET = ROOT / "rater" / "gate_rules_sheet.csv"
COLS = ["item", "repo", "file", "section", "rule", "label", "type", "note"]


def h(s: str) -> str:
    return hashlib.sha256((SALT + s).encode()).hexdigest()


def blob(repo, sha):
    return base64.b64decode(gh_json(f"repos/{repo}/git/blobs/{sha}")["content"]).decode("utf-8", "replace")


def main():
    if SHEET.exists():
        sys.exit(f"REFUSED: {SHEET.name} exists already; the gate sheet is made once")
    elig = json.loads((ROOT / "data/eligible.json").read_text(encoding="utf-8"))["repos"]
    pool = sorted((r for r in elig if r["rank"] > 80 and r.get("language") in LANGS), key=lambda r: h(r["repo"]))
    OUT.mkdir(exist_ok=True)
    rows, sources = [], []
    for r in pool:
        if len(rows) >= TARGET:
            break
        tree_root = gh_json(f"repos/{r['repo']}/git/trees/{r['sha']}")["tree"]
        tree = {e["path"]: (e["mode"], blob(r["repo"], e["sha"])) for e in tree_root
                if e["path"] in ROOT_FILES and e["type"] == "blob"}
        loaded, lk = claude_code_loads(tree), links(tree)
        d = OUT / r["repo"].replace("/", "__")
        d.mkdir(exist_ok=True)
        for name, (mode, text) in tree.items():
            if mode != "120000":
                (d / name).write_text(text, encoding="utf-8", newline="\n")
        units, _ = parse_repo(d)
        units = [x for x in units if loaded.get(x.file)]
        pick = sorted(units, key=lambda x: h(r["repo"] + ":" + x.id))[:PER_REPO]
        for x in pick:
            rows.append({"uid": f"{r['repo']}:{x.id}", "repo": r["repo"], **x.as_dict()})
        sources.append({"rank": r["rank"], "repo": r["repo"], "sha": r["sha"], "language": r["language"],
                        "files": {f: {"mode": m, "loaded": bool(loaded.get(f))} for f, (m, _) in tree.items()},
                        "links": lk, "units_in_loaded_files": len(units), "taken": len(pick)})
        print(f"rank {r['rank']:3} {r['repo']}: {len(units)} units in loaded files, took {len(pick)} (total {len(rows)})")
    (OUT / "SOURCES.json").write_text(json.dumps(sources, indent=1), encoding="utf-8")
    with open(OUT / "rules.jsonl", "w", encoding="utf-8", newline="\n") as fh:
        for x in rows:
            fh.write(json.dumps(x, ensure_ascii=False) + "\n")
    rows.sort(key=lambda x: h("sheet:" + x["uid"]))
    with open(SHEET, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(COLS)
        for i, x in enumerate(rows, 1):
            w.writerow([i, x["repo"], x["file"], " > ".join(x.get("headings") or []), x["raw"] or x["text"], "", "", ""])
    print(f"{len(rows)} units from {len(sources)} repos -> {SHEET.relative_to(ROOT)}; "
          f"sha256 {hashlib.sha256(SHEET.read_bytes()).hexdigest()}")


if __name__ == "__main__":
    main()
