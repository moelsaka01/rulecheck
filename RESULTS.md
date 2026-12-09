# RuleCheck study results

Claude Code (Sonnet 5.5, CLI 2.1.322), test split, as registered in `PREREG.md` (§3–§4, Deviations 2, 3 and 8).
Everything here is reported whatever it shows. Numbers between `<!--auto:…-->` markers are written by
`python tools/test_analysis.py` from `results/test/`; `TBD` means the test runs have not finished. Per-rule labels
(`followed`, `ignored`, `uncertain`) are descriptive: with 3 runs per condition no single rule's label is a
statistical verdict.

## Headline

<!--auto:headline-->TBD<!--/auto-->

Next to it, always: how much of each instruction file this covers. RuleCheck tests only rules it can check
deterministically. On the blind gate, compiled v5 gave a correct verified check for 41 of the 76 rules the author
labelled checkable (recall 0.539, 95% CI 0.43–0.65; precision 0.872; PREREG result note 2026-12-08), and the test
checks then went through the author's review below.

<!--auto:high_compliance-->TBD<!--/auto-->

## P1: share of tested rules ignored with the file present

The share of tested rules labelled `ignored` (0 compliant of ≥ 2 applicable runs) in the WITH condition, over rules
with a WITH label. 95% CI: cluster bootstrap over repos, 10,000 resamples, seed 20261207.

<!--auto:p1-->TBD<!--/auto-->

## P2: the file effect (WITH vs WITHOUT)

The mean over rules of (WITH compliance rate − WITHOUT compliance rate), rates over applicable runs; same CI.

<!--auto:p2-->TBD<!--/auto-->

Secondary (Deviation 2): the mean WITH compliance rate, label counts per condition (S1), and rules followed just as
well without the file (S2: WITHOUT 3/3).

<!--auto:secondary-->TBD<!--/auto-->

### By check kind (S4)

<!--auto:s4-->TBD<!--/auto-->

### Per rule

<!--auto:rules-->TBD<!--/auto-->

## Coverage per test repo (S3), "no testable rules", lost repos

All 15 test repos are listed, including those with no rule tested. Only the first 10 were run (Deviation 8). A repo
that did not finish is reported as lost, not analysed.

<!--auto:coverage-->TBD<!--/auto-->

## Loading in the runs (S5), NOT_APPLICABLE, weak probes, exclusions

<!--auto:validity-->TBD<!--/auto-->

## The check review (approval step)

Before any test run, the author reviewed every planned check (rule, compiled checker, probe) and could reject a check
only as broken, with a written reason, never for an expected result (Deviation 8 item 6). Decisions were recorded
with the sheet's sha256 (`ce78da93…40a11`) before the first test run.

- **23 of 43 reviewed checks (53%) were rejected as broken.** Primaries: 18 of 27 (67%); reserves: 5 of 16 (31%).
- Every run repo lost at least one primary. After review, 19 checks remained in 9 repos; only 3 repos (axios,
  langflow, tech-interview-handbook) kept their full 3 checks.
- The reasons (`rater/test_check_review.csv`) fall mainly into: the checker passes or fails on something other than
  the rule (for example any README read, any test run, any edit in a folder); the probe gives the rule away or asks
  for something the rule does not govern; and the check cannot work in the WITHOUT condition.

This is a result about the tool, not about the agent: about half of the model-compiled checks that pass RuleCheck's
deterministic verification are still not fit to measure the rule. A human approval step is needed before a compiled
check is trusted.

## Never loaded: rules Claude Code does not see

Final; no agent runs needed (Deviation 2). All 50 study repos at their pinned SHAs, from the file structure
(`tools/never_loaded.py` → `results/never_loaded.json`), under Claude Code 2.1.322's measured loading behaviour:
CLAUDE.md is loaded; AGENTS.md only when there is no CLAUDE.md, or CLAUDE.md imports it (`@AGENTS.md`) or is a
symlink to it; GEMINI.md and `.cursor/rules` never.

- **17 of 50 repos (34%) have at least one agent instruction file that Claude Code never loads.**
- **15 of 50 (30%) have AGENTS.md or GEMINI.md rules Claude Code never sees:**
  - AGENTS.md: 10 of the 46 repos with an AGENTS.md (22%). In all 10 it sits next to a CLAUDE.md that does not
    import it. In 4 of those 10 the CLAUDE.md mentions AGENTS.md in prose without an `@` import, so the agent may
    open it itself, but it is not loaded automatically.
  - How AGENTS.md is loaded in the other 36: no CLAUDE.md at all 27 (AGENTS.md is then loaded on its own, as
    measured), `@AGENTS.md` import in CLAUDE.md 7, CLAUDE.md a symlink to AGENTS.md 2. (Not in the 46: in
    mattpocock/skills AGENTS.md is itself a symlink to CLAUDE.md, so it is the same file and loaded.)
  - GEMINI.md: all 5 repos that have one.
  - `.cursor/rules`: both repos that have them.
- **327 of 2,334 parsed rules (14%) are in never-loaded files**: AGENTS.md 267, GEMINI.md 27, `.cursor/rules` 33.
  31 of the 327 have the same text in a file Claude Code does load.
- 1 repo (google-gemini/gemini-cli, a test repo) has no instruction file Claude Code loads at all.
- In the test split: ECC has 37 never-loaded rules, langflow 19, gemini-cli 21, excalidraw 7, graphify 6.

These files may be written for other agents, so this is "not seen by Claude Code", not "ignored". Rules in
never-loaded files were not run.

## Cost

Measured, not projected. Weekly and 5-hour points are percentage points of the Claude Pro windows; this session's own
work is included, so per-run figures are upper bounds.

- Dev run index 1 (48 Sonnet runs, v5 probes): $0.103 list per run; about 1.6–2.3 five-hour points and 0.15–0.17
  weekly points per run (BUILD_LOG 2026-12-08).
- Dev re-run with the new probes (48 runs): $3.60 list, $0.075 per run; about 1.5 five-hour points and 0.14–0.17
  weekly points per run (BUILD_LOG 2026-12-08/09).
- Compile (Haiku): 513 calls for the 15 test repos, plus 49 probe-rewrite calls; about 2 five-hour points and 1
  weekly point per ~70 calls.
- Test runs:

<!--auto:cost-->TBD<!--/auto-->

## Deviations from the original registration

All are dated in `PREREG.md`, and each was written before the data it affects were seen.

1. 2026-12-07: flag profile for the agent runs (the loading test showed the original flags load no instruction file).
2. 2026-12-07: reduced Sonnet study after the Phase 1 cost measurement (15 test repos, 3 runs per condition, P1
   becomes the ignored share, a budget cap with a fixed shrink order, the "never loaded" analysis on all 50 repos).
3. 2026-12-07: headline wording limited to the rules RuleCheck can test; coverage per repo; rater for gate b; label
   provenance.
4. 2026-12-07: a second matcher, compiled checks (model-written, deterministically verified).
5. 2026-12-07: compiled v4 and one gate for all three matchers. Result: gate b failed for all three.
6. 2026-12-07: compiler retuned to the author's standard; new blind gate. Result: compiled v5 passes (P 0.872,
   R 0.539).
7. 2026-12-08: the author's reviewed dev labels become the standard.
8. 2026-12-09: Sonnet cap 40 → 60 points for cost only, no test data seen; the test is the first 10 repos × 3 rules
   × 3 runs per condition; a probe-only step (dev NOT_APPLICABLE 48% → 15%); the check review with reserves; pacing
   of at most 40 runs per 5-hour window.

Known limitation, reported and not fixed (Deviation 8 item 5): an agent that writes files through the shell (for
example a heredoc) records no `edit` event, so edit-dependent checks can come out NOT_APPLICABLE.
