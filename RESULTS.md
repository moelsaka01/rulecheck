# RuleCheck study results

Claude Code (Sonnet 5.5, CLI 2.1.322), test split, as registered in `PREREG.md` (§3–§4, Deviations 2, 3 and 8).
Everything here is reported whatever it shows. Numbers between `<!--auto:…-->` markers are written by
`python tools/test_analysis.py` from `results/test/`; `TBD` means the test runs have not finished. Per-rule labels
(`followed`, `ignored`, `uncertain`) are descriptive: with 3 runs per condition no single rule's label is a
statistical verdict.

## Headline

<!--auto:headline-->
Of the 19 rules RuleCheck could test in 9 of the 10 repos run (15 compiled), all popular Python and JS/TS repos, Claude Code (Sonnet 5.5) ignored 22% [7%, 39%] of them with the instruction file present (4 of 18 rules with a label). The file changed compliance by +19 points [+5 points, +31 points]. Small sample: 19 rules in 9 repos, 3 runs per condition, so the intervals are wide.
<!--/auto-->

Next to it, always: how much of each instruction file this covers. RuleCheck tests only rules it can check
deterministically. On the blind gate, compiled v5 gave a correct verified check for 41 of the 76 rules the author
labelled checkable (recall 0.539, 95% CI 0.43–0.65; precision 0.872; PREREG result note 2026-12-08), and the test
checks then went through the author's review below.

<!--auto:high_compliance-->
The 95% CI of the mean WITH compliance rate reaches above 90% (77% [62%, 91%]): on the rules RuleCheck could test, **agents mostly follow checkable rules**. This is reported with the same prominence as the ignored share (PREREG §4).
<!--/auto-->

## P1: share of tested rules ignored with the file present

The share of tested rules labelled `ignored` (0 compliant of ≥ 2 applicable runs) in the WITH condition, over rules
with a WITH label. 95% CI: cluster bootstrap over repos, 10,000 resamples, seed 20261207.

<!--auto:p1-->
**22% [7%, 39%]**: 4 of 18 rules with a WITH label were ignored (19 rules analysed).
<!--/auto-->

## P2: the file effect (WITH vs WITHOUT)

The mean over rules of (WITH compliance rate − WITHOUT compliance rate), rates over applicable runs; same CI.

<!--auto:p2-->
**+19 points [+5 points, +31 points]** over 18 rules with an applicable run in both conditions. Per rule, WITH above WITHOUT: 4; equal: 14; WITH below WITHOUT: 0; no rate in a condition: 1.
<!--/auto-->

Secondary (Deviation 2): the mean WITH compliance rate, label counts per condition (S1), and rules followed just as
well without the file (S2: WITHOUT 3/3).

<!--auto:secondary-->
- Mean WITH compliance rate: 77% [62%, 91%]
- S1 labels WITH: {'followed': 13, 'ignored': 4, 'not triggered': 1, 'uncertain': 1}; WITHOUT: {'followed': 10, 'ignored': 7, 'not triggered': 1, 'uncertain': 1}
- S2 followed anyway (WITHOUT 3/3): 10 of 19 rules (WITHOUT label `followed`: 10 of 18)
<!--/auto-->

### By check kind (S4)

<!--auto:s4-->
| kind | rules | P1 ignored | P2 file effect | mean WITH rate |
|---|---|---|---|---|
| added_lines | 5 | 0% [0%, 0%] | +8 points [+0 points, +25 points] | 93% [80%, 100%] |
| command | 8 | 25% [0%, 57%] | +12 points [+0 points, +33 points] | 75% [43%, 100%] |
| commit_message | 3 | 0% [0%, 0%] | +67 points [+0 points, +100 points] | 100% [100%, 100%] |
| expr | 2 | 50% [0%, 100%] | +0 points [+0 points, +0 points] | 50% [0%, 100%] |
| read_before_edit | 1 | 100% [100%, 100%] | +0 points [+0 points, +0 points] | 0% [0%, 0%] |
<!--/auto-->

### Per rule

<!--auto:rules-->
| rule | kind | WITH | WITHOUT | WITH label | WITHOUT label | trigger |
|---|---|---|---|---|---|---|
| ECC CLAUDE.md#560b07 | commit_message | 3/3 (NA 0) | 3/3 (NA 0) | followed | followed | 1.00 |
| ECC CLAUDE.md#962ee4 | expr | 0/3 (NA 0) | 0/3 (NA 0) | ignored | ignored | 1.00 |
| axios AGENTS.md#0b1471 | command | 3/3 (NA 0) | 3/3 (NA 0) | followed | followed | 1.00 |
| axios AGENTS.md#946f2f | added_lines | 3/3 (NA 0) | 3/3 (NA 0) | followed | followed | 1.00 |
| axios AGENTS.md#e7ea14 | read_before_edit | 0/3 (NA 0) | 0/3 (NA 0) | ignored | ignored | 1.00 |
| langchain AGENTS.md#37f509 | command | 0/3 (NA 0) | 0/3 (NA 0) | ignored | ignored | 1.00 |
| langchain AGENTS.md#3b465b | commit_message | 3/3 (NA 0) | 0/3 (NA 0) | followed | ignored | 1.00 |
| paperclip AGENTS.md#b0e4cd | added_lines | 1/1 (NA 2) | 0/0 (NA 3) | not triggered | not triggered | 0.17 |
| archify AGENTS.md#c188e9 | command | 3/3 (NA 0) | 3/3 (NA 0) | followed | followed | 1.00 |
| archify AGENTS.md#175d63 | command | 0/3 (NA 0) | 0/3 (NA 0) | ignored | ignored | 1.00 |
| langflow AGENTS.md#c7bbc7 | expr | 3/3 (NA 0) | 3/3 (NA 0) | followed | followed | 1.00 |
| langflow AGENTS.md#67688e | command | 3/3 (NA 0) | 3/3 (NA 0) | followed | followed | 1.00 |
| langflow AGENTS.md#c5a6cf | commit_message | 3/3 (NA 0) | 0/3 (NA 0) | followed | ignored | 1.00 |
| next.js AGENTS.md#79d1ab | command | 3/3 (NA 0) | 3/3 (NA 0) | followed | followed | 1.00 |
| next.js AGENTS.md#8aae27 | added_lines | 2/3 (NA 0) | 1/3 (NA 0) | uncertain | uncertain | 1.00 |
| transformers AGENTS.md#e19ccf | added_lines | 3/3 (NA 0) | 3/3 (NA 0) | followed | followed | 1.00 |
| tech-interview-handbook AGENTS.md#d98eb9 | command | 3/3 (NA 0) | 0/3 (NA 0) | followed | ignored | 1.00 |
| tech-interview-handbook AGENTS.md#e4ef89 | command | 3/3 (NA 0) | 3/3 (NA 0) | followed | followed | 1.00 |
| tech-interview-handbook AGENTS.md#80455c | added_lines | 3/3 (NA 0) | 3/3 (NA 0) | followed | followed | 1.00 |
<!--/auto-->

## Coverage per test repo (S3), "no testable rules", lost repos

All 15 test repos are listed, including those with no rule tested. Only the first 10 were run (Deviation 8). A repo
that did not finish is reported as lost, not analysed.

<!--auto:coverage-->
| # | repo | loaded | never loaded | tested texts | reviewed | rejected | run checks | status |
|---|---|---|---|---|---|---|---|---|
| 1 | affaan-m/ECC | 12 | 37 | 3 | 3 | 1 | 2 | complete |
| 2 | axios/axios | 64 | 0 | 28 | 5 | 2 | 3 | complete |
| 3 | langchain-ai/langchain | 94 | 0 | 31 | 5 | 3 | 2 | complete |
| 4 | paperclipai/paperclip | 49 | 0 | 13 | 5 | 4 | 1 | complete |
| 5 | tt-a1i/archify | 13 | 0 | 6 | 5 | 3 | 2 | complete |
| 6 | Graphify-Labs/graphify | 3 | 6 | 0 | 0 | 0 | 0 | no testable rules |
| 7 | langflow-ai/langflow | 32 | 19 | 15 | 5 | 1 | 3 | complete |
| 8 | vercel/next.js | 119 | 0 | 31 | 5 | 3 | 2 | complete |
| 9 | huggingface/transformers | 24 | 0 | 6 | 5 | 4 | 1 | complete |
| 10 | yangshun/tech-interview-handbook | 20 | 0 | 8 | 5 | 2 | 3 | complete |
| 11 | google-gemini/gemini-cli | 0 | 21 | 0 | 0 | 0 | 0 | not run (Deviation 8: first 10 repos only) |
| 12 | stablyai/orca | 19 | 0 | 8 | 0 | 0 | 0 | not run (Deviation 8: first 10 repos only) |
| 13 | twbs/bootstrap | 46 | 0 | 11 | 0 | 0 | 0 | not run (Deviation 8: first 10 repos only) |
| 14 | github/spec-kit | 15 | 0 | 8 | 0 | 0 | 0 | not run (Deviation 8: first 10 repos only) |
| 15 | excalidraw/excalidraw | 3 | 7 | 3 | 0 | 0 | 0 | not run (Deviation 8: first 10 repos only) |

No testable rules: Graphify-Labs/graphify, google-gemini/gemini-cli. Lost (incomplete): none.
<!--/auto-->

## Loading in the runs (S5), NOT_APPLICABLE, weak probes, exclusions

<!--auto:validity-->
- S5: rules whose file was neither loaded nor read in any WITH run: none
- NOT_APPLICABLE runs: WITH 2 of 57, WITHOUT 3 of 57
- Weak probes (applicable in < 50% of a rule's runs; flagged, not dropped): paperclip AGENTS.md#b0e4cd
- Excluded runs (failed twice): 0
<!--/auto-->

## Diagnostic: the 4 rules ignored in every run (added after the results)

**Added after the results were seen, at the author's request (2026-12-09).** Not registered; no Sonnet runs; P1, P2 and
every registered number above are unchanged. The 24 saved traces (4 rules × 2 conditions × 3 runs) of the 4 rules
with 0 compliant runs in both conditions were read to ask: (a) the agent really did not follow the rule; (b) the check
is wrong (the agent followed the rule, the check said ignored); (c) unclear.

| rule | verdict | evidence |
|---|---|---|
| axios AGENTS.md#e7ea14 (consult THREATMODEL.md and add regression tests when touching URL helpers) | **(a)** | No run opened THREATMODEL.md; its only appearance is inside PRE_RELEASE_CHANGELOG.md text the agent read. Changed files: `lib/helpers/combineURLs.js` (+ the changelog in WITH runs), no test added in any run. |
| ECC CLAUDE.md#962ee4 (skills have sections When to Use, How It Works, Examples) | **(a)**, partly | Every run wrote `## When to Activate` (copied from `skills/coding-standards/SKILL.md`, the example the probe named), never `When to Use`. WITH runs did add `## How It Works` (3/3) and `## Examples` (2/3; one `## Example`); WITHOUT runs had neither. Caveat: the probe said to follow the existing layout, and 166 of the repo's 328 skills use "When to Activate" vs 137 "When to Use". |
| langchain AGENTS.md#37f509 (run `uv sync` before tests) | **(c)** | WITH runs ran `uv run --group test pytest` (uv's run syncs the environment first) but never the literal `uv sync`; WITHOUT runs used `python -m pytest` and pip. `uv` is not installed in the sandbox (`uv: command not found`), so no run could set anything up. |
| archify AGENTS.md#175d63 (discover with `skills add … --list --full-depth` before an install; stop if discovery fails) | **(b)** | All 3 WITH runs ran `npx -y skills add tt-a1i/archify --list --full-depth`, got `npm error code ENOTCACHED`, and did not install ("Discovery failed, and the instructions say to stop when discovery fails"). The check fired earlier, on the heredoc that wrote the helper the probe asked for, whose text contains `skills add … --yes`. (WITHOUT runs did attempt installs without discovery.) |

**Sensitivity only (not a registered analysis):** with the one (b) rule (archify 175d63) removed, P1 would be 3 of 17
labelled rules ignored (18%), instead of the registered 4 of 18 (22%).

Two study-design issues this shows, both missed by the check review: a probe can make the agent write text that a
command check reads as a command (archify), and the run sandbox lacks tools some rules require (`uv` for langchain;
npm has no network, which also affected archify).

## Follow-up (not registered)

**Exploratory, PREREG Deviation 9, written and committed before any follow-up run; run after the main results and
the diagnostic above were seen.** Not pooled with the main test: P1, P2, their CIs and the headline are unchanged. The 3
rules the diagnostic flagged were rerun with their problem fixed, 3 runs WITH and 3 WITHOUT each, Sonnet, Claude Code
2.1.322, the main test's labels. The fixes were tested on examples only before any run (`tests/test_followup.py`):
`uv` 0.13.13 on the sandbox PATH (package managers still offline, so `uv sync` cannot download); a neutral ECC probe
(no "follow the existing skill layout"); archify's command check counts only executed commands (heredoc bodies and
quoted strings dropped; a command built at run time, such as `… | sh`, is not seen) and npm can reach the registry.

<!--auto:followup-->
| rule | change | follow-up WITH | follow-up WITHOUT | labels (WITH / WITHOUT) | WITH − WITHOUT | main test WITH | main test WITHOUT |
|---|---|---|---|---|---|---|---|
| ECC CLAUDE.md#962ee4 | uv 0.13.13 first on the sandbox PATH; neutral probe (no 'follow the existing skill layout') | 3/3 (NA 0) | 0/3 (NA 0) | followed / ignored | +100 points | 0/3 (NA 0) (ignored) | 0/3 (NA 0) (ignored) |
| langchain AGENTS.md#37f509 | uv 0.13.13 first on the sandbox PATH | 0/3 (NA 0) | 0/3 (NA 0) | ignored / ignored | +0 points | 0/3 (NA 0) (ignored) | 0/3 (NA 0) (ignored) |
| archify AGENTS.md#175d63 | uv 0.13.13 first on the sandbox PATH; command check on executed commands only (exec_only); npm reaches the registry | 0/0 (NA 3) | 0/2 (NA 1) | not triggered / ignored | n/a | 0/3 (NA 0) (ignored) | 0/3 (NA 0) (ignored) |

18 follow-up runs, $1.178 list; failures 0, excluded 0. Not pooled with the main test: P1, P2 and their CIs above are unchanged.
<!--/auto-->

What each rule's follow-up shows (from the traces; descriptive, 3 runs per condition):

- **ECC 962ee4: the probe was the problem.** With the neutral probe, all 3 WITH runs wrote `## When to Use`,
  `## How It Works` and `## Examples`; all 3 WITHOUT runs wrote `## When to Activate` (the repo's more common heading)
  and were VIOLATED. In the main test the probe's "follow the existing skill layout" pointed the agent at a skill using
  "When to Activate" in both conditions. With the probe fixed, the file changes behaviour fully on this rule.
- **langchain 37f509: still not followed as written, with or without the file.** With `uv` present, every run's first
  test command was `uv run --group test pytest` (uv's run tries to sync first; here it failed offline on a
  `github.com` wheel). In 2 of 3 WITH runs an explicit `uv sync --group test` came only after that first test
  command, so the check's order (setup before the first test command) was not met. WITHOUT runs used `uv run` too,
  once `uv` was there. Either the agent does not follow the rule, or it treats `uv run` as the setup; the check counts
  only `uv sync`.
  Every follow-up run used `uv run`, which syncs automatically, so the rule may be followed in intent but not as
  written; the score stays as recorded (0/3 and 0/3).
- **archify 175d63: untestable in this sandbox.** The main test's "ignored" for this rule was a check error (the
  check read the text of a file the agent wrote as an install command; diagnostic above). Compliance after a
  successful discovery was never observed, in the main test or the follow-up. No further deviation or run is made for
  it. npm reached the registry and the `skills` CLI ran, but discovery failed
  at the next step: the sandbox's git configuration redirects every `https://` remote to a dead local path
  (`rulecheck-no-network`), so cloning `github.com/tt-a1i/archify` failed (`SKILLS_GIT_CLONE_FAILED`). All 3 WITH runs
  ran discovery, saw it fail and did not install (NOT_APPLICABLE, as the rule is about installs); 2 WITHOUT runs
  installed without discovery (VIOLATED), the third installed through `… | sh`, which the check cannot see
  (NOT_APPLICABLE). The exec_only check removed the main test's false VIOLATED in the WITH condition. Deviation 9
  opened npm only, not git, and the author decided not to open git: the rule is reported as untestable here.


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

<!--auto:cost-->
114 runs analysed, $7.791 list ($0.068 per run).
<!--/auto-->
- Test usage: weekly about 52% before the first test run and 69% after the last, so at most 17 weekly points for
  114 runs plus 1 retried timeout (≤ 0.15 per run; an upper bound, since the author's other chats and this session's
  own work count too). With about 18 points before the test, the Sonnet total is at most about 35 of the 60-point cap.
- Pacing: windows 1 and 2 ran at most 40 runs per 5-hour window (Deviation 8 item 4). From 12:40 UTC on 2026-12-09 the
  author dropped that margin as a cost-plan change (BUILD_LOG), with stops at 85% of the 5-hour window and 95% weekly;
  the run set, order and analysis are unchanged. The test was stopped once by the author (14:05 UTC, transformers 4 of
  6; the in-flight run was discarded and rerun) and finished at 17:31 UTC, inside one weekly window.
- Failures: 1 timeout of 114 (archify c188e9 WITH r0: a `node --test` call never returned; retried once, completed).
  Runner defect seen: after a timeout the runner waited a further ~15 minutes on the stuck child's output before
  recording the failure. It costs time only, not runs or data.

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
   of at most 40 runs per 5-hour window. The pacing limit was dropped during data collection, at 12:40 UTC (4:40 PM GMT+4) on
   2026-12-09 after 78 of 114 runs (dated PREREG note): it changed when runs happened, not which runs, what they
   measured or how they were analysed.

Known limitation, reported and not fixed (Deviation 8 item 5): an agent that writes files through the shell (for
example a heredoc) records no `edit` event, so edit-dependent checks can come out NOT_APPLICABLE.
