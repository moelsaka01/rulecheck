"""Fetch the instruction files (only those files) of the taxonomy corpus: ranks 51-80 of data/eligible.json, i.e.
the 30 eligible repos directly below the 50-repo study set, so that no study repo is used to design probes.
Files are fetched at the pinned commit through the GitHub contents API. Nothing is cloned.
Output: corpus/<owner>__<name>/<path with / replaced by __> and corpus/SOURCES.json."""
import base64
import json
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
FIRST, LAST = 51, 80
AGENT_FILES = ["AGENTS.md", "CLAUDE.md", "GEMINI.md", ".cursorrules"]


def gh_json(path):
    cp = subprocess.run(["gh", "api", path], capture_output=True, text=True, encoding="utf-8")
    if cp.returncode != 0:
        raise RuntimeError(f"{path}: {cp.stderr[-300:]}")
    return json.loads(cp.stdout)


def main():
    elig = json.loads((ROOT / "data" / "eligible.json").read_text(encoding="utf-8"))["repos"]
    out = ROOT / "corpus"
    out.mkdir(exist_ok=True)
    sources = []
    for r in elig:
        if not FIRST <= r["rank"] <= LAST:
            continue
        d = out / r["repo"].replace("/", "__")
        d.mkdir(exist_ok=True)
        paths = [f for f in AGENT_FILES if f in r["files"]] + [f".cursor/rules/{n}" for n in r["cursor_rules"]]
        got = []
        for p in paths:
            j = gh_json(f"repos/{r['repo']}/contents/{p}?ref={r['sha']}")
            text = base64.b64decode(j["content"]).decode("utf-8", "replace")
            (d / p.replace("/", "__")).write_text(text, encoding="utf-8", newline="\n")
            got.append({"path": p, "bytes": len(text.encode("utf-8")), "blob_sha": j["sha"]})
        sources.append({"rank": r["rank"], "repo": r["repo"], "sha": r["sha"], "licence": r["licence"],
                        "language": r["language"], "files": got})
        print(r["rank"], r["repo"], [g["path"] for g in got], file=sys.stderr)
    (out / "SOURCES.json").write_text(json.dumps(sources, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
