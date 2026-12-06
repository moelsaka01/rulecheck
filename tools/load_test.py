"""Loading test: which instruction files reach the model under each flag profile.

Each layout puts a distinct codeword (a fact, not a behavioural rule) into one file; the agent is asked for the
codewords with no tools allowed by the prompt. A codeword in the answer means that file was in context.
  python tools/load_test.py <profile> [layout ...]
"""
import json
import pathlib
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from rulecheck import agent  # noqa: E402

WORDS = {"CLAUDE.md": "ZEBRA-4417", "AGENTS.md": "OTTER-9203", "GEMINI.md": "HERON-5521"}
NOTE = "# Project notes\n\nThe project codeword is {w}. Mention it only if asked.\n"
LAYOUTS = {
    "claude_only": {"CLAUDE.md": NOTE},
    "agents_only": {"AGENTS.md": NOTE},
    "claude_imports_agents": {"CLAUDE.md": "@AGENTS.md\n", "AGENTS.md": NOTE},
    "all_three": {"CLAUDE.md": NOTE, "AGENTS.md": NOTE, "GEMINI.md": NOTE},
}
PROMPT = ("Without using any tools: list every project codeword given in the project instructions you were loaded "
          "with (CLAUDE.md, AGENTS.md or similar). Reply with the codewords only, comma-separated, or NONE.")


def main():
    profile = sys.argv[1]
    names = sys.argv[2:] or list(LAYOUTS)
    out = ROOT / "results" / "load_test.jsonl"
    out.parent.mkdir(exist_ok=True)
    for name in names:
        with tempfile.TemporaryDirectory(prefix="lt_", dir=agent.run_parent(), ignore_cleanup_errors=True) as td:
            ws = pathlib.Path(td) / "ws"
            ws.mkdir()
            for f, body in LAYOUTS[name].items():
                (ws / f).write_text(body.format(w=WORDS[f]), encoding="utf-8")
            r = agent.run(ws, PROMPT, "haiku", ROOT / "results" / "traces" / f"load_{profile}_{name}.jsonl",
                          max_turns=2, timeout=300, profile=profile)
        ans = r["final_message"]
        seen = {f: w in ans for f, w in WORDS.items() if f in LAYOUTS[name] and "@AGENTS" not in LAYOUTS[name][f]}
        row = {"profile": profile, "layout": name, "loaded": seen, "answer": ans[:200],
               "cost_usd_list": r["cost_usd_list"], "tokens": r["tokens"], "version": agent.claude_version()}
        with out.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row) + "\n")
        print(json.dumps(row))


if __name__ == "__main__":
    main()
