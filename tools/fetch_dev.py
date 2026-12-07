"""Fetch the root instruction files of the 5 DEV repos only (data/reduced_set.json "dev"), at their pinned SHAs, and
segment them into dev/rules.jsonl. Test repos are never fetched here. Symlinks are recorded and parsed as their
target (rulecheck/loading.py)."""
import base64
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.fetch_corpus import gh_json  # noqa: E402
from rulecheck.parse import parse_repo  # noqa: E402

FILES = ["AGENTS.md", "CLAUDE.md", "GEMINI.md", ".cursorrules"]


def main():
    red = json.loads((ROOT / "data" / "reduced_set.json").read_text(encoding="utf-8"))
    out = ROOT / "dev"
    out.mkdir(exist_ok=True)
    rows, sources = [], []
    for r in red["dev"]:
        d = out / r["repo"].replace("/", "__")
        d.mkdir(exist_ok=True)
        got = []
        for p in [f for f in FILES if f in r["files"]]:
            j = gh_json(f"repos/{r['repo']}/contents/{p}?ref={r['sha']}")
            if j.get("type") == "symlink":
                got.append({"path": p, "symlink_to": j.get("target")})
                continue
            text = base64.b64decode(j["content"]).decode("utf-8", "replace")
            if len(text.encode("utf-8")) != r["files"][p]:  # the API followed a symlink (tree size = link size)
                got.append({"path": p, "symlink_to": j.get("name") or j.get("path"), "followed_bytes": len(text.encode("utf-8"))})
                continue
            (d / p).write_text(text, encoding="utf-8", newline="\n")
            got.append({"path": p, "bytes": len(text.encode("utf-8")), "blob_sha": j["sha"]})
        rules, _ = parse_repo(d)
        for x in rules:
            rows.append({"uid": f"{r['repo']}:{x.id}", "repo": r["repo"], **x.as_dict()})
        sources.append({"repo": r["repo"], "sha": r["sha"], "files": got})
        print(r["repo"], got, len(rules), file=sys.stderr)
    (out / "SOURCES.json").write_text(json.dumps(sources, indent=1), encoding="utf-8")
    with open(out / "rules.jsonl", "w", encoding="utf-8", newline="\n") as fh:
        for x in rows:
            fh.write(json.dumps(x, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
