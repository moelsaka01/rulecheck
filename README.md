# RuleCheck (Phase 1: research and prototype)

Does your coding agent actually follow your `AGENTS.md` / `CLAUDE.md`? RuleCheck turns each checkable rule into a
small probe task, runs a headless agent on it several times **with and without** the instruction file, and
reports per-rule compliance. For rules the agent ignores, it writes a hook and a CI check, and tests both first.

Status: research, design and pre-registration are done. The prototype has the parser, two matchers (hand-written
regex checks, and compiled checks made by a model and verified deterministically), probes, checkers with controls,
an approval step, and the harness. Only pipeline and cost runs so far; no study result yet (BUILD_LOG.md).

- `RESEARCH.md`: prior art and the gap
- `TAXONOMY.md`: 1,068 rules from 30 repos; about 20–33% deterministically checkable
- `PLAN.md`: the design
- `PREREG.md`: the 50-repo study, fixed before any run
- `BUILD_LOG.md`: every step, failure and fix

```
python -m rulecheck.cli selftest
python -m rulecheck.cli parse path/to/repo
python -m rulecheck.cli compile OWNER/NAME SHA -o compiled.json [--generous]   # model-written checks, verified
python -m rulecheck.cli plan OWNER/NAME SHA -o plan.json [--compiled compiled.json]
python -m rulecheck.cli approve plan.json          # see each rule, check and probe; approve or reject
python -m rulecheck.cli run plan.json -r results.jsonl --model sonnet --runs 3   # approved checks only
python -m rulecheck.cli report plan.json -r results.jsonl -o out/                # records every approval
```

Third-party instruction files in `corpus/` are excerpts from MIT, Apache-2.0 and BSD licensed repositories,
with sources pinned in `corpus/SOURCES.json`. They remain under their own licences.
