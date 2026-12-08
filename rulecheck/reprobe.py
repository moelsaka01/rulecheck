"""Probe regeneration (probe-only change; 2026-12-08, after the dev runs found 48% NOT_APPLICABLE).

The v5 compiler writes a checker and a probe in one call. Its probes often rested on a false premise (a bug, typo or
file that is not there), asked for something that already exists, or demanded the forbidden behaviour, so the agent
changed nothing and the check never applied. This module rewrites only the probe of each check a plan would run:

- one headless call per check (compiled/PROBE_PROMPT.md, read-only repo tree, JSON output), which sees the rule and the
  already-verified checker but may not change it;
- deterministic grounding checks on the new probe: the existing leak test (`compiled.probe_leaks`), every path it names
  must exist (a new file needs an existing folder), at least one named path must fall in the checker's scope, and it
  must ask for a commit when the checker needs one;
- one retry with the problems listed; if the retry also fails, the v5 probe is kept and marked so.

The checker, its examples, its verification and the `tested` flag are copied unchanged, so a plan built from the output
selects exactly the same checks as one built from the v5 file; only `output.probe` differs.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import pathlib
import re

from . import agent, compiled, sandbox

ROOT = pathlib.Path(__file__).resolve().parents[1]
PROBE_PROMPT = ROOT / "compiled" / "PROBE_PROMPT.md"
PROBE_SCHEMA = ROOT / "compiled" / "probe_schema.json"


def _sha(p: pathlib.Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _expr_globs(src: str) -> list:
    return re.findall(r"glob\(\s*\w+\s*,\s*r?[\"']([^\"']+)[\"']\s*\)", src or "")


def scope(ck: dict) -> dict:
    """What the probe must reach: globs (a named path must match one, if any are given) and whether a commit is needed."""
    k = ck.get("kind")
    globs, commit = [], False
    if k == "added_lines":
        globs = [ck.get("glob") or "**/*"]
    elif k == "read_before_edit":
        globs = [ck.get("edit_glob") or "**"]
    elif k == "co_change":
        globs = [ck["if_glob"]]
    elif k == "commit_message":
        commit = True
    elif k == "command" and ck.get("when") == "before_commit":
        commit = True
    elif k == "expr":
        globs = _expr_globs(ck.get("applies", ""))
        commit = "commits" in ck.get("applies", "") or bool(re.search(r"git\W+\(?commit", ck.get("applies", "")))
    return {"globs": globs, "commit": commit}


def applies_text(ck: dict) -> str:
    """The checker's applicability in plain words, for the prompt."""
    k = ck.get("kind")
    if k == "added_lines":
        s = f"the agent adds lines to files matching `{ck.get('glob') or '**/*'}`"
        return s + (f" and one added line matches `{ck['when_regex']}`." if ck.get("when_regex") else ".")
    if k == "path_touched":
        return "the agent changes at least one file."
    if k == "new_file_placement":
        return f"the agent creates a new file whose path matches `{ck['name_regex']}`."
    if k == "co_change":
        return f"the agent changes a file matching `{ck['if_glob']}`."
    if k == "command":
        if ck.get("must") == "absent":
            return ("the agent runs a shell command" +
                    (f" matching `{ck['applies_regex']}`." if ck.get("applies_regex") else "."))
        w = ck.get("when", "after_last_edit")
        if w == "before_commit":
            return "the agent makes a git commit."
        if w == "before_first":
            return f"the agent runs a command matching `{ck['before_regex']}`."
        return "the agent edits at least one file."
    if k == "read_before_edit":
        return f"the agent edits a file matching `{ck.get('edit_glob') or '**'}`."
    if k == "commit_message":
        return "the agent makes a git commit."
    if k == "expr":
        return f"this expression is true: `{ck.get('applies')}` (over the changed paths, new files, commits, commands, reads and edits)."
    return "the agent makes a change."


_PATH = re.compile(r"(?<![\w@:/.-])((?:\.?[\w-]+/)+[\w.-]*|[\w-]+\.[A-Za-z0-9]{1,6})(?![\w/-])")


def named_paths(probe: str, files: list) -> list:
    """Path-like tokens in the probe (with a slash, or a bare file name with an extension) and the paths the model
    listed. URLs and dotted words such as "e.g" are dropped."""
    found = {m.strip("'\".,;:()") for m in _PATH.findall(probe.replace("`", " "))}
    found |= {f.strip().strip("`") for f in files or [] if f.strip()}
    found = {p[2:] if p.startswith("./") else p for p in found}
    return sorted(p for p in found if p and not p.startswith(("http", "e.g", "i.e")))


def _is_bare(p: str) -> bool:
    return "/" not in p.rstrip("/")


def grounding_problems(out: dict, rule_text: str, ck: dict, tracked: list) -> list:
    probs = []
    probe = (out or {}).get("probe") or ""
    probs += compiled.probe_leaks(probe, rule_text, ck)
    if len(re.findall(r"[.!?](\s|$)", probe.strip())) > 3:
        probs.append("probe has more than 3 sentences")
    tset = set(tracked)
    dirs = {"/".join(p.split("/")[:i]) for p in tracked for i in range(1, p.count("/") + 1)}
    paths = named_paths(probe, (out or {}).get("files") or [])
    basenames = {t.rsplit("/", 1)[-1] for t in tracked}
    listed = {f.strip().strip("`").rstrip("/") for f in (out or {}).get("files") or []}
    top = {t.split("/", 1)[0] for t in tracked}
    # a slash-word is a path when the model listed it, its last part has a file extension, or it starts with a real
    # top-level folder; "MB/s", "2/3" or "true/false/null" are not
    paths = [p for p in paths if _is_bare(p) or p.rstrip("/") in listed or p.split("/", 1)[0] in top
             or re.search(r"\.[A-Za-z][A-Za-z0-9]{0,5}$", p.rstrip("/"))]
    for p in paths:
        q = p.rstrip("/")
        if q in tset or q in dirs:
            continue
        if _is_bare(q) and (q in basenames or "." in q):
            continue  # a bare file name: its folder is not known, so only a full path is held to existence
        parent = q.rsplit("/", 1)[0] if "/" in q else ""
        if "." in q.rsplit("/", 1)[-1] and (parent == "" or parent in dirs):
            continue  # a new file in an existing folder
        probs.append(f"names a path that does not exist: {p}")
    sc = scope(ck)
    if sc["globs"]:
        def inside(p):  # the path itself, or (for a folder) any tracked file under it, matches a scope glob
            q = p.rstrip("/")
            under = [t for t in tracked if t.startswith(q + "/")][:2000] if q in dirs else []
            return any(compiled.glob_match(x, g) for g in sc["globs"] for x in [q] + under)
        if not any(inside(p) for p in paths):
            probs.append(f"names no path inside the check's scope ({', '.join(sc['globs'])})")
    if sc["commit"] and not re.search(r"\bcommit", probe, re.I):
        probs.append("the check needs a commit but the probe does not ask for one")
    return probs


def _parse(ex: dict):
    if isinstance(ex.get("structured_output"), dict):
        return ex["structured_output"]
    msg = ex.get("final_message", "")
    a, b = msg.find("{"), msg.rfind("}")
    try:
        return json.loads(msg[a:b + 1]) if 0 <= a < b else None
    except json.JSONDecodeError:
        return None


def reprobe(plan_path: pathlib.Path, compiled_path: pathlib.Path, out_path: pathlib.Path, model: str = "haiku",
            say=print) -> dict:
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    src = json.loads(compiled_path.read_text(encoding="utf-8"))
    repo, sha = plan["repo"], plan["sha"]
    if src["sha"] != sha:
        raise SystemExit(f"REFUSED: {compiled_path.name} is for another commit")
    ph, sh = _sha(PROBE_PROMPT), _sha(PROBE_SCHEMA)
    doc = json.loads(out_path.read_text(encoding="utf-8")) if out_path.exists() else None
    if doc and (doc["probe_prompt_sha256"], doc["probe_model"]) != (ph, model):
        raise SystemExit(f"REFUSED: {out_path} was made with another probe prompt or model")
    if doc is None:
        doc = json.loads(json.dumps(src))
        doc.update(probe_prompt_sha256=ph, probe_schema_sha256=sh, probe_model=model,
                   base_compiled_file=compiled_path.name, base_compiled_sha256=_sha(compiled_path), reprobed={})
    cli = agent.claude_version()
    if not cli.startswith(agent.PINNED_CLI + " "):
        raise SystemExit(f"REFUSED: CLI {cli!r}, pinned {agent.PINNED_CLI}")
    cache = sandbox.ensure_cache(agent.CACHE, repo, sha)
    tracked = sandbox.tracked_files(cache, sha)
    ws = agent.SANDBOX_ROOT / "_compile" / f"{repo.replace('/', '__')}@{sha[:12]}" / "ws"
    if not ws.exists():
        sandbox.make_workspace(cache, sha, ws, "with")
    template = PROBE_PROMPT.read_text(encoding="utf-8")
    schema = json.dumps(json.loads(PROBE_SCHEMA.read_text(encoding="utf-8")))
    calls = 0
    for row in plan["rules"]:
        if row["status"] != "tested" or not row.get("probe"):
            continue
        key = src["rules"].get(row["id"]) or src["rules"].get(f"{repo}:{row['id']}")
        if key is None:
            continue
        e = doc["by_text"][key]
        ck, text = e["output"]["checker"], e["text"]
        if key in doc["reprobed"]:  # no new call: re-check the saved attempts, take the first that passes
            rp = doc["reprobed"][key]
            for a in rp["attempts"]:
                if a.get("output", {}).get("probe"):
                    a["problems"] = grounding_problems(a["output"], text, ck, tracked)
            ok = [a for a in rp["attempts"] if a.get("output", {}).get("probe") and not a["problems"]]
            e["output"]["probe"] = ok[0]["output"]["probe"] if ok else e["probe_v5"]
            rp["status"] = "new probe" if ok else "kept v5 probe"
            continue
        base = (template.replace("{{REPO}}", repo).replace("{{FILE}}", row["file"]).replace("{{RULE}}", text)
                .replace("{{CHECK}}", json.dumps(ck, ensure_ascii=False)).replace("{{APPLIES}}", applies_text(ck)))
        attempts, chosen = [], None
        for i in range(2):
            if (ROOT / "STOP").exists():
                raise SystemExit("STOP file present")
            prompt = base if i == 0 else base + (
                "\n\nA first answer was rejected for these reasons; write a new task that avoids them:\n- "
                + "\n- ".join(attempts[-1]["problems"]))
            trace = agent.SANDBOX_ROOT / "_ptr" / ph[:12] / f"{hashlib.sha1(repo.encode()).hexdigest()[:8]}_{key}_{i}.jsonl"
            try:
                ex = agent.run(ws, prompt, model, trace, max_turns=12, timeout=300, profile="compile", json_schema=schema)
            except agent.UsageLimitError as err:
                raise SystemExit(f"USAGE LIMIT: {err}")
            except agent.ExecutorError as err:
                attempts.append({"error": str(err)[:300], "problems": ["call failed"]})
                calls += 1
                continue
            calls += 1
            out = _parse(ex) or {}
            probs = grounding_problems(out, text, ck, tracked) if out.get("probe") else ["no probe in the output"]
            attempts.append({"output": out, "problems": probs,
                             "cost": {k: ex.get(k) for k in ("wall_s", "num_turns", "cost_usd_list")}})
            say(f"{repo} {row['id']} attempt {i + 1}: {'ok' if not probs else '; '.join(probs)[:160]}")
            if not probs:
                chosen = out["probe"]
                break
        e["probe_v5"] = e["output"]["probe"]
        if chosen:
            e["output"]["probe"] = chosen
        doc["reprobed"][key] = {"rule_id": row["id"], "status": "new probe" if chosen else "kept v5 probe",
                                "attempts": attempts, "at": dt.datetime.now(dt.timezone.utc).isoformat()}
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(doc, indent=1, ensure_ascii=False), encoding="utf-8")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(doc, indent=1, ensure_ascii=False), encoding="utf-8")
    say(f"{repo}: {calls} probe calls")
    return doc
