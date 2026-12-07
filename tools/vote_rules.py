r"""Second checkability vote for compiled v4 (PREREG Deviation 5).

One headless call per rule text, no tools, with the fixed prompt compiled/VOTE.md; it sees only the repository name, the
file, the section and the rule text. v4 tests a rule only if v3 tests it AND this vote says checkable, so by default only
rules that v3 tests are voted on.

  python tools/vote_rules.py --set tune --src compiled/iter/ecd29a4d4798 --model sonnet --limit 20
  python tools/vote_rules.py --set dev  --src compiled/dev --model sonnet --limit 200
  python tools/vote_rules.py --set tune --src ... --dry-run

Votes go to <src>/votes_<vote prompt hash 12>_<model>/<owner>__<name>@<sha12>.json (model, CLI, prompt and schema hashes; per
rule text the vote and its cost). Traces: C:\rcbx\_ctr\vote_<hash12>\ (not committed).
Stops before the next call if STOP exists, on a usage-limit error, or when disk falls under 15 GB.
"""
import argparse
import datetime as dt
import hashlib
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from rulecheck import agent  # noqa: E402
from tools.compile_rules import ex_from_trace, frozen_path, parse_output, rules_for, sha256, text_key  # noqa: E402

VOTE = ROOT / "compiled" / "VOTE.md"
VSCHEMA = ROOT / "compiled" / "vote_schema.json"
WORK = agent.SANDBOX_ROOT / "_vote"


def votes_dir(src: pathlib.Path, vh: str, model: str) -> pathlib.Path:
    return src / f"votes_{vh[:12]}_{model}"


def load_votes(path: pathlib.Path, repo, sha, model, cli, vh, vsh):
    if path.exists():
        doc = json.loads(path.read_text(encoding="utf-8"))
        if (doc["model"], doc["vote_prompt_sha256"], doc["vote_schema_sha256"]) != (model, vh, vsh):
            sys.exit(f"REFUSED: {path} was voted with another model/prompt/schema")
        return doc
    return {"repo": repo, "sha": sha, "model": model, "cli": cli, "vote_prompt_sha256": vh, "vote_schema_sha256": vsh,
            "by_text": {}}


def prompt_for(template: str, repo: str, r: dict) -> str:
    return (template.replace("{{REPO}}", repo).replace("{{FILE}}", r["file"])
            .replace("{{SECTION}}", " > ".join(r.get("headings") or []) or "(none)")
            .replace("{{RULE}}", r["raw"] or r["text"]))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", required=True, choices=["tune", "dev"])  # never the held-out half (Deviation 5)
    ap.add_argument("--src", required=True, help="folder with the v3 compiled files for this set")
    ap.add_argument("--model", default="sonnet")
    ap.add_argument("--limit", type=int, default=20)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--prompt", default="", help="a saved vote prompt version (default compiled/VOTE.md)")
    a = ap.parse_args(argv)
    vote = pathlib.Path(a.prompt) if a.prompt else VOTE
    vh, vsh = sha256(vote), sha256(VSCHEMA)
    src = pathlib.Path(a.src).resolve()
    vdir = votes_dir(src, vh, a.model)
    template, schema = vote.read_text(encoding="utf-8"), json.dumps(json.loads(VSCHEMA.read_text(encoding="utf-8")))
    cli = agent.claude_version() if not a.dry_run else "?"
    if not a.dry_run and not cli.startswith(agent.PINNED_CLI + " "):
        sys.exit(f"REFUSED: CLI {cli!r}, pinned {agent.PINNED_CLI}")
    v3docs, vdocs, todo, seen = {}, {}, [], set()
    for repo, sha, r in rules_for(a.set):
        if repo not in v3docs:
            fp = frozen_path(repo, sha, src)
            v3docs[repo] = json.loads(fp.read_text(encoding="utf-8")) if fp.exists() else {"by_text": {}}
            vdocs[repo] = load_votes(frozen_path(repo, sha, vdir), repo, sha, a.model, cli, vh, vsh)
        key = text_key(r["raw"] or r["text"])
        if not (v3docs[repo]["by_text"].get(key) or {}).get("tested") or (repo, key) in seen:
            continue
        seen.add((repo, key))
        if key not in vdocs[repo]["by_text"]:
            todo.append((repo, sha, key, r))
    print(f"{len(seen)} v3-tested rule texts, {len(todo)} not yet voted (vote prompt {vh[:12]}, schema {vsh[:12]}, {a.model})")
    if a.dry_run:
        return 0
    vdir.mkdir(parents=True, exist_ok=True)
    ws = WORK / "ws"
    ws.mkdir(parents=True, exist_ok=True)
    calls, cost = 0, 0.0
    for repo, sha, key, r in todo:
        if (ROOT / "STOP").exists():
            print("STOP file present: stopping before the next call")
            break
        if calls >= a.limit:
            print(f"batch limit {a.limit} reached")
            break
        agent.check_disk()
        doc = vdocs[repo]
        trace = WORK.parent / "_ctr" / f"vote_{vh[:12]}_{a.model}" / f"{hashlib.sha1(repo.encode()).hexdigest()[:8]}_{key}.jsonl"
        started = dt.datetime.now(dt.timezone.utc).isoformat()
        try:
            ex = ex_from_trace(trace) or agent.run(ws, prompt_for(template, repo, r), a.model, trace, max_turns=2,
                                                   timeout=180, profile="vote", json_schema=schema)
        except agent.UsageLimitError as e:
            print(f"USAGE LIMIT: {e}\nStopped; nothing recorded for this call.")
            break
        except agent.ExecutorError as e:
            doc["by_text"][key] = {"error": str(e)[:300], "checkable": False, "at": started}
            print(f"FAILED {repo} {key}: {e}")
            calls += 1
            continue
        calls += 1
        out = parse_output(ex)
        ok = isinstance(out, dict) and out.get("checkable") is True
        doc["by_text"][key] = {"checkable": ok, "output": out, "at": started,
                               "cost": {k: ex[k] for k in ("wall_s", "num_turns", "cost_usd_list", "tokens")}}
        cost += ex["cost_usd_list"] or 0
        frozen_path(repo, sha, vdir).write_text(json.dumps(doc, indent=1, ensure_ascii=False), encoding="utf-8")
        print(f"{repo} {key}: vote={ok} failed={(out or {}).get('failed')} ${ex['cost_usd_list'] or 0:.4f} "
              f"{ex['wall_s']}s {(out or {}).get('reason', '')[:80]}")
    for repo, doc in vdocs.items():
        if doc["by_text"]:
            frozen_path(repo, doc["sha"], vdir).write_text(json.dumps(doc, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"{calls} calls made, ${cost:.3f} list")
    return 0


if __name__ == "__main__":
    sys.exit(main())
