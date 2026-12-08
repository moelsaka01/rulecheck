r"""Rule compiler (PREREG Deviation 4): one headless Haiku call per rule, verified, frozen per repo.

  python tools/compile_rules.py --set tune --sample 40 --limit 20   prompt development on a seeded tuning sample
  python tools/compile_rules.py --set tune --limit 50               a batch of the full tuning half (resumable)
  python tools/compile_rules.py --set hold --limit 50               the one held-out run (after the freeze tag)
  python tools/compile_rules.py --set dev  --limit 50               only once rater/dev_rules_labelled.csv exists
  python tools/compile_rules.py --set tune --dry-run                counts only, no calls

Outputs: compiled/<owner>__<name>@<sha>.json (model, CLI, prompt and schema hashes; per rule text: the raw response,
the parsed output, the verification) and C:\rcbx\_ctr\<prompt hash>\ (stream-json per call, not committed).
Stops before the next call if STOP exists, on a usage-limit error, or when disk falls under 15 GB.
"""
import argparse
import datetime as dt
import glob
import hashlib
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from rulecheck import agent, compiled, sandbox  # noqa: E402

PROMPT = ROOT / "compiled" / "PROMPT.md"
SCHEMA = ROOT / "compiled" / "schema.json"
OUT = ROOT / "compiled"
SPLIT_SALT = "rulecheck-recall-2026-12-07|"   # the tune/hold split of tools/matcher_precision.py
SAMPLE_SALT = "rulecheck-compile-sample-2026-12-07|"
WORK = agent.SANDBOX_ROOT / "_compile"


def sha256(p: pathlib.Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def text_key(text: str) -> str:
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:16]


def rules_for(which: str):
    """[(repo, sha, rule)] for the corpus halves or the dev repos."""
    if which == "gate":  # PREREG Deviation 6: only after compiled-v5 is tagged and the gate labels' hash is recorded
        import subprocess
        if subprocess.run(["git", "-C", str(ROOT), "rev-parse", "-q", "--verify", "refs/tags/compiled-v5"],
                          capture_output=True).returncode != 0:
            sys.exit("REFUSED: gate rules are compiled only after compiled-v5 is tagged (PREREG Deviation 6)")
        if "gate labels sha256" not in (ROOT / "PREREG.md").read_text(encoding="utf-8"):
            sys.exit("REFUSED: record the gate labels' sha256 in PREREG first (PREREG Deviation 6)")
        shas = {s["repo"]: s["sha"] for s in json.loads((ROOT / "gate/SOURCES.json").read_text(encoding="utf-8"))}
        rows = [json.loads(l) for l in open(ROOT / "gate/rules.jsonl", encoding="utf-8")]
        return [(r["repo"], shas[r["repo"]], r) for r in rows]
    if which == "dev":
        if not (ROOT / "rater" / "dev_rules_labelled.csv").exists():
            sys.exit("REFUSED: dev rules are compiled only after the author's blind labels are in (PREREG Deviation 4).")
        shas = {r["repo"]: r["sha"] for r in json.loads((ROOT / "data/reduced_set.json").read_text(encoding="utf-8"))["dev"]}
        rows = [json.loads(l) for l in open(ROOT / "dev/rules.jsonl", encoding="utf-8")]
        return [(r["repo"], shas[r["repo"]], r) for r in rows]
    rows = [json.loads(l) for l in open(ROOT / "corpus/rules.jsonl", encoding="utf-8")]
    shas = {s["repo"]: s["sha"] for s in json.loads((ROOT / "corpus/SOURCES.json").read_text(encoding="utf-8"))}
    repos = sorted({r["uid"].split(":")[0] for r in rows}, key=lambda x: hashlib.sha256((SPLIT_SALT + x).encode()).hexdigest())
    half = set(repos[:15]) if which == "tune" else set(repos[15:])
    return [(r["uid"].split(":")[0], shas[r["uid"].split(":")[0]], r) for r in rows if r["uid"].split(":")[0] in half]


def frozen_path(repo: str, sha: str, out: pathlib.Path = OUT) -> pathlib.Path:
    # 12-character commit prefix: the full SHA is inside the file, and long names pass Windows' 260-character limit
    return out / f"{repo.replace('/', '__')}@{sha[:12]}.json"


def load_frozen(repo, sha, model, cli, ph, sh, out=OUT):
    p = frozen_path(repo, sha, out)
    if p.exists():
        doc = json.loads(p.read_text(encoding="utf-8"))
        if (doc["model"], doc["prompt_sha256"], doc["schema_sha256"]) == (model, ph, sh):
            return doc
        sys.exit(f"REFUSED: {p.name} was compiled with another model/prompt/schema; move it aside first.")
    return {"repo": repo, "sha": sha, "model": model, "cli": cli, "prompt_sha256": ph, "schema_sha256": sh,
            "by_text": {}, "rules": {}}


def checkout(repo: str, sha: str) -> pathlib.Path:
    ws = WORK / f"{repo.replace('/', '__')}@{sha[:12]}" / "ws"
    if not ws.exists():
        cache = sandbox.ensure_cache(agent.CACHE, repo, sha)
        sandbox.make_workspace(cache, sha, ws, "with")
    return ws


def ex_from_trace(trace: pathlib.Path):
    """A finished call recovered from its saved stream-json trace (so a crash after the call costs no second call)."""
    if not trace.exists():
        return None
    result = None
    for ev in agent.events(trace.read_text(encoding="utf-8")):
        if ev.get("type") == "result":
            result = ev
    if not result or result.get("is_error"):
        return None
    return {"wall_s": None, "num_turns": result.get("num_turns"), "cost_usd_list": result.get("total_cost_usd"),
            "tokens": {k: (result.get("usage") or {}).get(k) for k in ("input_tokens", "output_tokens",
                                                                       "cache_read_input_tokens", "cache_creation_input_tokens")},
            "structured_output": result.get("structured_output"), "final_message": str(result.get("result") or "")[:8000],
            "recovered_from_trace": True}


def parse_output(ex: dict):
    if isinstance(ex.get("structured_output"), dict):
        return ex["structured_output"]
    msg = ex.get("final_message", "")
    start, end = msg.find("{"), msg.rfind("}")
    if start < 0 or end <= start:
        return None
    try:
        return json.loads(msg[start:end + 1])
    except json.JSONDecodeError:
        return None


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", required=True, choices=["tune", "hold", "dev", "gate"])
    ap.add_argument("--sample", type=int, default=0, help="seeded sample of this many unique rules (prompt development)")
    ap.add_argument("--limit", type=int, default=20, help="max compile calls in this batch")
    ap.add_argument("--model", default="haiku")
    ap.add_argument("--stratified", type=int, default=0,
                    help="tune only: every C-labelled rule plus this many others (seeded); scored with re-weighting")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--out", default="", help="output folder (prompt development: compiled/iter/<prompt hash>)")
    ap.add_argument("--prompt", default="", help="compile with this saved prompt version instead of compiled/PROMPT.md")
    a = ap.parse_args(argv)
    prompt_file = pathlib.Path(a.prompt).resolve() if a.prompt else PROMPT
    ph, sh = sha256(prompt_file), sha256(SCHEMA)
    out_dir = (pathlib.Path(a.out) if a.out else OUT).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    template, schema = prompt_file.read_text(encoding="utf-8"), json.dumps(json.loads(SCHEMA.read_text(encoding="utf-8")))
    todo = rules_for(a.set)
    if a.sample:
        uniq = {}
        for repo, sha, r in todo:
            uniq.setdefault((repo, text_key(r["raw"] or r["text"])), (repo, sha, r))
        keep = set(sorted(uniq, key=lambda k: hashlib.sha256((SAMPLE_SALT + k[0] + k[1]).encode()).hexdigest())[:a.sample])
        todo = [(repo, sha, r) for repo, sha, r in todo if (repo, text_key(r["raw"] or r["text"])) in keep]
    if a.stratified:
        if a.set != "tune":
            sys.exit("REFUSED: label-stratified samples are for the tuning half only")
        lab = {}
        for fp in glob.glob(str(ROOT / "corpus/labels/batch_*.jsonl")):
            for l in open(fp, encoding="utf-8"):
                if l.strip():
                    d = json.loads(l); lab[d["uid"]] = d["cls"]
        uniq = {}
        for repo, sha, r in todo:
            uniq.setdefault((repo, text_key(r["raw"] or r["text"])), lab[r["uid"]])
        others = sorted((k for k, c in uniq.items() if c != "C"),
                        key=lambda k: hashlib.sha256((SAMPLE_SALT + k[0] + k[1]).encode()).hexdigest())[:a.stratified]
        keep = {k for k, c in uniq.items() if c == "C"} | set(others)
        todo = [(repo, sha, r) for repo, sha, r in todo if (repo, text_key(r["raw"] or r["text"])) in keep]
    cli = agent.claude_version() if not a.dry_run else "?"
    if not a.dry_run and not cli.startswith(agent.PINNED_CLI + " "):
        sys.exit(f"REFUSED: CLI {cli!r}, pinned {agent.PINNED_CLI}")
    calls = 0
    docs = {}
    pending = set()
    for repo, sha, r in todo:
        doc = docs.get(repo) or docs.setdefault(repo, load_frozen(repo, sha, a.model, cli, ph, sh, out_dir))
        key = text_key(r["raw"] or r["text"])
        doc["rules"][r["uid"] if "uid" in r else f"{repo}:{r['id']}"] = key
        if key not in doc["by_text"]:
            pending.add((repo, key))
    print(f"{len(todo)} rules, {len(pending)} unique texts not yet compiled (prompt {ph[:12]}, schema {sh[:12]})")
    if a.dry_run:
        return 0
    for repo, sha, r in todo:
        doc = docs[repo]
        text = r["raw"] or r["text"]
        key = text_key(text)
        if key in doc["by_text"]:
            continue
        if (ROOT / "STOP").exists():
            print("STOP file present: stopping before the next call")
            break
        if calls >= a.limit:
            print(f"batch limit {a.limit} reached")
            break
        agent.check_disk()
        ws = checkout(repo, sha)
        prompt = (template.replace("{{REPO}}", repo).replace("{{FILE}}", r["file"])
                  .replace("{{SECTION}}", " > ".join(r.get("headings") or []) or "(none)").replace("{{RULE}}", text))
        # short path outside the repo (Windows 260-character limit), one folder per prompt hash so a new prompt
        # never recovers an answer made with an older one
        trace = WORK.parent / "_ctr" / ph[:12] / f"{hashlib.sha1(repo.encode()).hexdigest()[:8]}_{key}.jsonl"
        started = dt.datetime.now(dt.timezone.utc).isoformat()
        try:
            ex = ex_from_trace(trace) or agent.run(ws, prompt, a.model, trace, max_turns=10, timeout=300, profile="compile",
                                                   json_schema=schema)
        except agent.UsageLimitError as e:
            print(f"USAGE LIMIT: {e}\nStopped; nothing recorded for this call.")
            break
        except agent.ExecutorError as e:
            doc["by_text"][key] = {"text": text, "error": str(e)[:500], "at": started, "tested": False}
            print(f"FAILED {repo} {key}: {e}")
            calls += 1
            frozen_path(repo, sha, out_dir).write_text(json.dumps(doc, indent=1, ensure_ascii=False), encoding="utf-8")
            continue
        calls += 1
        out = parse_output(ex)
        ver = compiled.verify(out, text, ws) if isinstance(out, dict) else {"ok": False, "problems": ["no JSON output"]}
        doc["by_text"][key] = {"text": text, "output": out, "raw": ex["final_message"][:6000], "verification": ver,
                               "tested": bool(ver["ok"]), "at": started,
                               "cost": {k: ex[k] for k in ("wall_s", "num_turns", "cost_usd_list", "tokens")}}
        frozen_path(repo, sha, out_dir).write_text(json.dumps(doc, indent=1, ensure_ascii=False), encoding="utf-8")
        print(f"{repo} {key}: checkable={bool(out and out.get('checkable'))} tested={ver['ok']} "
              f"turns={ex['num_turns']} ${ex['cost_usd_list'] or 0:.4f} {ex['wall_s']}s "
              f"{'(recovered) ' if ex.get('recovered_from_trace') else ''}"
              f"{'; '.join(ver.get('problems', []))[:120]}")
    for repo, doc in docs.items():
        if doc["by_text"]:
            frozen_path(repo, doc["sha"], out_dir).write_text(json.dumps(doc, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"{calls} calls made")
    return 0


if __name__ == "__main__":
    sys.exit(main())
