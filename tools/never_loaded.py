"""PREREG Deviation 2, "never loaded" analysis: all 50 study repos, file structure only, no agent runs.

For each repo at its pinned SHA: the root instruction files with their git modes (GitHub trees API; symlinks resolved
as on Linux/macOS), plus .cursor/rules/*.mdc; which of them Claude Code 2.1.322 (profile "project") loads
(rulecheck/loading.py); and the number of rules the frozen parser finds in each. Only counts are written
(results/never_loaded.json); rule texts are not printed.
"""
import base64
import collections
import json
import pathlib
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.fetch_corpus import gh_json  # noqa: E402
from rulecheck.loading import ROOT_FILES, claude_code_loads, links  # noqa: E402
from rulecheck.parse import parse_repo  # noqa: E402


def blob(repo, sha):
    return base64.b64decode(gh_json(f"repos/{repo}/git/blobs/{sha}")["content"]).decode("utf-8", "replace")


def main():
    elig = json.loads((ROOT / "data/eligible.json").read_text(encoding="utf-8"))["repos"][:50]
    rows = []
    for r in elig:
        tree_root = gh_json(f"repos/{r['repo']}/git/trees/{r['sha']}")["tree"]
        tree = {e["path"]: (e["mode"], blob(r["repo"], e["sha"])) for e in tree_root
                if e["path"] in ROOT_FILES and e["type"] == "blob"}
        loaded = claude_code_loads(tree)
        lk = links(tree)
        cursor = []
        if any(e["path"] == ".cursor" and e["type"] == "tree" for e in tree_root):
            try:
                sub = gh_json(f"repos/{r['repo']}/contents/.cursor/rules?ref={r['sha']}")
            except RuntimeError:  # a .cursor folder without rules/
                sub = []
            cursor = [x for x in (sub if isinstance(sub, list) else []) if x.get("name", "").endswith(".mdc")]
        with tempfile.TemporaryDirectory() as td:
            d = pathlib.Path(td)
            for name, (mode, text) in tree.items():
                if mode != "120000":
                    (d / name).write_text(text, encoding="utf-8")
            for x in cursor:
                (d / ".cursor/rules").mkdir(parents=True, exist_ok=True)
                (d / ".cursor/rules" / x["name"]).write_text(blob(r["repo"], x["sha"]), encoding="utf-8")
            rules, _ = parse_repo(d)
        per_file = collections.Counter(x.file for x in rules)
        seen_text = {" ".join(x.text.lower().split()) for x in rules if loaded.get(x.file)}
        dup_seen = sum(1 for x in rules if not loaded.get(x.file) and " ".join(x.text.lower().split()) in seen_text)
        files = {f: {"rules": per_file.get(f, 0), "loaded": bool(loaded.get(f, False))} for f in per_file}
        for f in tree:
            if f not in lk:
                files.setdefault(f, {"rules": 0, "loaded": bool(loaded.get(f, False))})
        imported = [x.file for x in rules if x.imported_by]
        rows.append({"rank": r["rank"], "repo": r["repo"], "links": lk, "files": files,
                     "agents_next_to_unimporting_claude": "AGENTS.md" in tree and "CLAUDE.md" in tree
                     and "AGENTS.md" not in lk and lk.get("CLAUDE.md") != "AGENTS.md" and not loaded.get("AGENTS.md"),
                     "rules_total": len(rules), "never_loaded_but_same_text_in_a_loaded_file": dup_seen,
                     "rules_never_loaded": sum(v["rules"] for v in files.values() if not v["loaded"])})
        print(r["rank"], r["repo"], {f: (v["rules"], v["loaded"]) for f, v in files.items()}, lk or "", file=sys.stderr)
    n = len(rows)
    by_file = collections.Counter(); by_file_rules = collections.Counter()
    for x in rows:
        for f, v in x["files"].items():
            if not v["loaded"]:
                key = ".cursor/rules" if f.startswith(".cursor/") else f
                by_file[key] += 1; by_file_rules[key] += v["rules"]
    summary = {
        "repos": n,
        "repos_with_a_never_loaded_agent_file": sum(any(not v["loaded"] for v in x["files"].values()) for x in rows),
        "repos_with_AGENTS_next_to_unimporting_CLAUDE": sum(x["agents_next_to_unimporting_claude"] for x in rows),
        "repos_where_claude_code_loads_nothing": sum(not any(v["loaded"] for v in x["files"].values()) for x in rows),
        "rules_total": sum(x["rules_total"] for x in rows),
        "rules_in_never_loaded_files": sum(x["rules_never_loaded"] for x in rows),
        "of_which_same_text_in_a_loaded_file": sum(x["never_loaded_but_same_text_in_a_loaded_file"] for x in rows),
        "agents_case_where_claude_md_mentions_agents_md_in_text": None,
        "never_loaded_by_file": {k: {"repos": by_file[k], "rules": by_file_rules[k]} for k in by_file},
        "symlinked_files": sum(len(x["links"]) for x in rows),
    }
    (ROOT / "results/never_loaded.json").write_text(json.dumps({"summary": summary, "repos": rows}, indent=1),
                                                    encoding="utf-8")
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
