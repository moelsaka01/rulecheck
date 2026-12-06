# RuleCheck (Phase 1: research and prototype)

Does your coding agent actually follow your `AGENTS.md` / `CLAUDE.md`? RuleCheck turns each checkable rule into a
small probe task, runs a headless agent on it several times **with and without** the instruction file, and
reports per-rule compliance. For rules the agent ignores, it writes a hook and a CI check, and tests both first.

Status: research, design and pre-registration are done. The prototype has the parser, type matchers, probes,
checkers with controls, and the harness. **No agent run has happened yet** (BUILD_LOG.md).

- `RESEARCH.md`: prior art and the gap
- `TAXONOMY.md`: 1,068 rules from 30 repos; about 20–33% deterministically checkable
- `PLAN.md`: the design
- `PREREG.md`: the 50-repo study, fixed before any run
- `BUILD_LOG.md`: every step, failure and fix

```
python -m rulecheck.cli selftest
python -m rulecheck.cli parse path/to/repo
```

Third-party instruction files in `corpus/` are excerpts from MIT, Apache-2.0 and BSD licensed repositories,
with sources pinned in `corpus/SOURCES.json`. They remain under their own licences.
