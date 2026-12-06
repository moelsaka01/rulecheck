"""Segment every corpus file into rules -> corpus/rules.jsonl and corpus/segment_stats.json."""
import json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from rulecheck.parse import segment

src = json.loads((ROOT / "corpus" / "SOURCES.json").read_text(encoding="utf-8"))
rows, stats = [], {}
for s in src:
    d = ROOT / "corpus" / s["repo"].replace("/", "__")
    for f in s["files"]:
        text = (d / f["path"].replace("/", "__")).read_text(encoding="utf-8")
        rules, st = segment(text, f["path"])
        stats[f"{s['repo']}:{f['path']}"] = st
        for r in rules:
            row = r.as_dict(); row["repo"] = s["repo"]; row["uid"] = f"{s['repo']}:{r.id}"
            rows.append(row)
with open(ROOT / "corpus" / "rules.jsonl", "w", encoding="utf-8") as fh:
    for r in rows: fh.write(json.dumps(r, ensure_ascii=False) + "\n")
(ROOT / "corpus" / "segment_stats.json").write_text(json.dumps(stats, indent=1), encoding="utf-8")
tot = lambda k: sum(v.get(k, 0) for v in stats.values())
print("files", len(stats), "lines", tot("lines"), "units", tot("units"), "non-directive", tot("non_directive_units"), "rules", len(rows))
import collections
c = collections.Counter(r["repo"] for r in rows)
print(sorted(c.items(), key=lambda x: -x[1]))
