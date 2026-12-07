"""AI labels for the 179 dev rules, by the corpus protocol (docs/TAXONOMY_PROTOCOL.md), so the author's labels can be
compared with the AI standard on the same rules.

One headless Sonnet call per dev repo, no tools, like rater 1 of the corpus (Sonnet, one batch per whole repo, strict
tie-breaks). The call sees only item number, file, section and rule text from the sheet; **never the author's labels**.
Output: rater/ai_dev_labels.jsonl ({"item", "repo", "cls", "type", "why", "model", "prompt_sha256"}).

  python tools/ai_label_dev.py [--model sonnet]
"""
import argparse
import collections
import csv
import hashlib
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from rulecheck import agent  # noqa: E402
from tools.compile_rules import parse_output  # noqa: E402

SHEET = ROOT / "rater" / "dev_rules_sheet.csv"   # same rows as the labelled file; only the rule columns are read
OUT = ROOT / "rater" / "ai_dev_labels.jsonl"
PROTOCOL = ROOT / "docs" / "TAXONOMY_PROTOCOL.md"
SCHEMA = {"type": "object", "properties": {"labels": {"type": "array", "items": {
    "type": "object", "properties": {"item": {"type": "string"}, "cls": {"enum": ["NR", "C", "J", "U"]},
                                     "type": {"type": "string"}, "why": {"type": "string"}},
    "required": ["item", "cls", "type", "why"], "additionalProperties": False}}},
    "required": ["labels"], "additionalProperties": False}
TEMPLATE = """You are rater 1 in a rule classification study. Follow this protocol exactly, including its conservative
tie-breaks.

{protocol}

Classify every unit below. They all come from the repository {repo}. Use the `item` value as the id. Do not use any
tools. Reply with JSON only: {{"labels": [{{"item": "...", "cls": "NR|C|J|U", "type": "<type or empty>",
"why": "<= 12 words"}}, ...]}}, one entry per unit, in the same order.

Units:
{units}
"""


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="sonnet")
    a = ap.parse_args(argv)
    cli = agent.claude_version()
    if not cli.startswith(agent.PINNED_CLI + " "):
        sys.exit(f"REFUSED: CLI {cli!r}")
    rows = list(csv.DictReader(open(SHEET, encoding="utf-8-sig", newline="")))
    by_repo = collections.defaultdict(list)
    for r in rows:
        by_repo[r["repo"]].append({"item": r["item"], "file": r["file"], "section": r["section"], "text": r["rule"]})
    protocol = PROTOCOL.read_text(encoding="utf-8")
    done = {json.loads(l)["item"] for l in OUT.read_text(encoding="utf-8").splitlines() if l.strip()} if OUT.exists() else set()
    ws = agent.SANDBOX_ROOT / "_ailabel" / "ws"
    ws.mkdir(parents=True, exist_ok=True)
    for repo, units in by_repo.items():
        if all(u["item"] in done for u in units):
            continue
        prompt = TEMPLATE.format(protocol=protocol, repo=repo, units="\n".join(json.dumps(u, ensure_ascii=False) for u in units))
        ph = hashlib.sha256(TEMPLATE.encode() + protocol.encode()).hexdigest()
        trace = agent.SANDBOX_ROOT / "_ctr" / f"ailabel_{ph[:12]}" / f"{hashlib.sha1(repo.encode()).hexdigest()[:8]}.jsonl"
        ex = agent.run(ws, prompt, a.model, trace, max_turns=2, timeout=900, profile="vote", json_schema=json.dumps(SCHEMA))
        out = parse_output(ex) or {}
        got = {x["item"]: x for x in out.get("labels", [])}
        missing = [u["item"] for u in units if u["item"] not in got]
        with OUT.open("a", encoding="utf-8") as fh:
            for u in units:
                if u["item"] in got:
                    x = got[u["item"]]
                    fh.write(json.dumps({"item": u["item"], "repo": repo, "cls": x["cls"], "type": x["type"], "why": x["why"],
                                         "model": a.model, "prompt_sha256": ph}, ensure_ascii=False) + "\n")
        print(f"{repo}: {len(got)}/{len(units)} labelled, ${ex['cost_usd_list'] or 0:.3f}, {ex['wall_s']}s"
              + (f", MISSING {missing}" if missing else ""))


if __name__ == "__main__":
    main()
