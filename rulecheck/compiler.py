"""Product command `rulecheck compile`: compile a repo's rules into checkers at a pinned commit.

  rulecheck compile OWNER/NAME SHA -o compiled.json [--generous] [--model haiku] [--limit N]

One headless call per rule text in the files Claude Code loads (read-only repo tree, fixed prompt, JSON output), then
the same deterministic verification as the study (examples must give the right verdicts, an untouched repo must not
fire, no probe leaks; checkers are evaluated in an isolated process). The output has the frozen-file format that
`rulecheck plan --compiled` reads.

Modes:
  standard   compiled/PROMPT.md, the study's frozen compiler prompt.
  generous   compiled/PROMPT_GENEROUS.md, which favours recall: it writes a check whenever the rule names something
             concrete, and relies on the approval step to filter. A product feature, not a study result (PREREG
             Deviation 6): it is not gated and not used in study runs. Plans made from it cannot skip approval.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import pathlib

from . import agent, compiled, sandbox
from .runner import repo_rules

ROOT = pathlib.Path(__file__).resolve().parents[1]
PROMPTS = {"standard": ROOT / "compiled" / "PROMPT.md", "generous": ROOT / "compiled" / "PROMPT_GENEROUS.md"}
SCHEMA = ROOT / "compiled" / "schema.json"


def _sha(p: pathlib.Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def parse_output(ex: dict):
    if isinstance(ex.get("structured_output"), dict):
        return ex["structured_output"]
    msg = ex.get("final_message", "")
    start, end = msg.find("{"), msg.rfind("}")
    try:
        return json.loads(msg[start:end + 1]) if 0 <= start < end else None
    except json.JSONDecodeError:
        return None


def compile_repo(repo: str, sha: str, out: pathlib.Path, generous: bool = False, model: str = "haiku",
                 limit: int = 0, say=print) -> dict:
    mode = "generous" if generous else "standard"
    prompt_file = PROMPTS[mode]
    ph, sh = _sha(prompt_file), _sha(SCHEMA)
    cli = agent.claude_version()
    if not cli.startswith(agent.PINNED_CLI + " "):
        raise SystemExit(f"REFUSED: CLI {cli!r}, pinned {agent.PINNED_CLI}")
    doc = json.loads(out.read_text(encoding="utf-8")) if out.exists() else None
    if doc and (doc.get("mode", "standard"), doc["model"], doc["prompt_sha256"], doc["sha"]) != (mode, model, ph, sha):
        raise SystemExit(f"REFUSED: {out} was compiled with another mode/model/prompt/commit; use another -o")
    doc = doc or {"repo": repo, "sha": sha, "mode": mode, "model": model, "cli": cli, "prompt_sha256": ph,
                  "schema_sha256": sh, "by_text": {}, "rules": {}, "never_loaded": []}
    cache, files, rules, _, _, loaded = repo_rules(repo, sha)
    ws = agent.SANDBOX_ROOT / "_compile" / f"{repo.replace('/', '__')}@{sha[:12]}" / "ws"
    if not ws.exists():
        sandbox.make_workspace(cache, sha, ws, "with")
    template, schema = prompt_file.read_text(encoding="utf-8"), json.dumps(json.loads(SCHEMA.read_text(encoding="utf-8")))
    calls = 0
    for r in rules:
        text = r.raw or r.text
        key = compiled.text_key(text)
        if not loaded.get(r.file):
            if r.id not in doc["never_loaded"]:
                doc["never_loaded"].append(r.id)
            continue
        doc["rules"][r.id] = key
        if key in doc["by_text"]:
            continue
        if limit and calls >= limit:
            say(f"limit {limit} reached; run again to continue")
            break
        agent.check_disk()
        prompt = (template.replace("{{REPO}}", repo).replace("{{FILE}}", r.file)
                  .replace("{{SECTION}}", " > ".join(r.headings or []) or "(none)").replace("{{RULE}}", text))
        trace = agent.SANDBOX_ROOT / "_ctr" / f"{mode}_{ph[:12]}" / f"{hashlib.sha1(repo.encode()).hexdigest()[:8]}_{key}.jsonl"
        started = dt.datetime.now(dt.timezone.utc).isoformat()
        try:
            ex = agent.run(ws, prompt, model, trace, max_turns=10, timeout=300, profile="compile", json_schema=schema)
        except agent.UsageLimitError as e:
            say(f"USAGE LIMIT: {e}")
            break
        except agent.ExecutorError as e:
            doc["by_text"][key] = {"text": text, "error": str(e)[:500], "at": started, "tested": False}
            calls += 1
            continue
        calls += 1
        res = parse_output(ex)
        ver = compiled.verify(res, text, ws) if isinstance(res, dict) else {"ok": False, "problems": ["no JSON output"]}
        doc["by_text"][key] = {"text": text, "output": res, "verification": ver, "tested": bool(ver["ok"]), "at": started,
                               "cost": {k: ex[k] for k in ("wall_s", "num_turns", "cost_usd_list", "tokens")}}
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(doc, indent=1, ensure_ascii=False), encoding="utf-8")
        say(f"{r.id:22} checkable={bool(res and res.get('checkable'))} tested={ver['ok']} "
            f"{'; '.join(ver.get('problems', []))[:90]}")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(doc, indent=1, ensure_ascii=False), encoding="utf-8")
    n_t = sum(1 for k in set(doc["rules"].values()) if doc["by_text"].get(k, {}).get("tested"))
    say(f"{mode}: {len(set(doc['rules'].values()))} rule texts in loaded files, {n_t} with a verified check, "
        f"{len(doc['never_loaded'])} rules in files Claude Code never loads; {calls} calls -> {out}")
    return doc
