"""PREREG Deviation 2: the reduced Sonnet study set (5 dev + 15 test), from data/eligible.json + data/study_split.json.

Rule: keep the 50 study repos whose GitHub primary language is Python, JavaScript or TypeScript; order each split by the
pre-registered hash sha256(salt + repo). Dev = the first Python dev repo plus the first 4 JavaScript/TypeScript dev
repos (so both language families are covered in dev). Test = the first 15 qualifying test repos. No other input.
"""
import hashlib, json, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
LANGS = {"Python", "JavaScript", "TypeScript"}
elig = json.loads((ROOT / "data/eligible.json").read_text(encoding="utf-8"))
split = json.loads((ROOT / "data/study_split.json").read_text(encoding="utf-8"))
by = {r["repo"]: r for r in elig["repos"][:50]}
h = lambda repo: hashlib.sha256((split["salt"] + repo).encode()).hexdigest()


def pool(name):
    return sorted((by[d["repo"]] for d in split[name] if by[d["repo"]]["language"] in LANGS), key=lambda r: h(r["repo"]))


dev_pool = pool("dev")
dev = [r for r in dev_pool if r["language"] == "Python"][:1]
dev += [r for r in dev_pool if r["language"] != "Python"][:5 - len(dev)]
dev.sort(key=lambda r: h(r["repo"]))
test = pool("test")[:15]
row = lambda r: {"rank": r["rank"], "repo": r["repo"], "language": r["language"], "sha": r["sha"], "files": r["files"],
                 "order_hash": h(r["repo"])[:12]}
out = {"rule": __doc__.strip(), "source": ["data/eligible.json", "data/study_split.json"],
       "dev": [row(r) for r in dev], "test": [row(r) for r in test]}
p = ROOT / "data/reduced_set.json"
p.write_text(json.dumps(out, indent=1), encoding="utf-8", newline="\n")
print("sha256", hashlib.sha256(p.read_bytes()).hexdigest())
for k in ("dev", "test"):
    print(k, len(out[k]), ", ".join(f"{r['repo']} ({r['language']})" for r in out[k]))
