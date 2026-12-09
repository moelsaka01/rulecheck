# Do coding agents follow the rules in CLAUDE.md and AGENTS.md?

*A preregistered test of Claude Code (Sonnet 5.5, CLI 2.1.322) on popular open-source repos, with RuleCheck.*

**Draft for review, not published.** All numbers come from [RESULTS.md](RESULTS.md), which `tools/test_analysis.py`
fills from the run logs in `results/test/`. The plan, the hypotheses and every change to them are dated in
[PREREG.md](PREREG.md); the day-by-day log is [BUILD_LOG.md](BUILD_LOG.md).

## Summary

- **On the rules RuleCheck could test, Claude Code ignored about 1 in 5 with the instruction file present:** 4 of 18
  labelled rules (22%, 95% CI 7%–39%), over 19 rules in 9 of the 10 repos run (15 compiled).
- **The same data also support "agents mostly follow checkable rules":** the mean compliance rate with the file is
  77% (95% CI 62%–91%), and the interval reaches above 90%. We registered in advance that this sentence would be
  reported with the same prominence as the ignored share, so both are stated here.
- **The file matters for some rules, not most:** it raised compliance by 19 points on average (95% CI +5 to +31). On
  10 of 19 rules the agent behaved the same way without the file, 3 of 3 times.
- **Not all rules are seen:** 17 of 50 popular repos (34%) contain an agent instruction file Claude Code never loads,
  holding 327 of 2,334 parsed rules (14%), mostly `AGENTS.md` next to a `CLAUDE.md` that does not import it.
- **The checks need a human:** the author rejected 23 of 43 model-compiled checks (53%) as broken before any run,
  even though every one had passed RuleCheck's automatic verification. After the results, reading the traces showed
  that one of the 4 "ignored" rules was a check error, and a follow-up showed that the probe's wording alone turned
  another from 0 of 3 to 3 of 3.

The sample is small (19 rules, 3 runs per condition), so the intervals are wide. Read the per-rule labels as
descriptions, not verdicts.

## What was measured

A rule in `CLAUDE.md` or `AGENTS.md` such as "run `uv sync` before tests" or "never edit generated files" is only
useful if the agent acts on it. We measured that directly: for each testable rule, Claude Code got a realistic task
(a *probe*) that gives it a chance to follow or break the rule, in a fresh copy of the repo, **with** the instruction
file and **without** it, 3 times each. A deterministic checker read the agent's changes and tool calls and marked each
run COMPLIANT, VIOLATED or NOT_APPLICABLE (the situation the rule covers did not come up).

- **P1** (primary): the share of tested rules labelled `ignored` with the file present (0 compliant of ≥ 2
  applicable runs).
- **P2**: the mean difference in compliance rate, WITH minus WITHOUT.
- Confidence intervals: cluster bootstrap over repos, 10,000 resamples, fixed seed.

## How

1. **Repos.** 50 popular GitHub repos with agent instruction files, pinned to fixed commits, split into dev (tuning)
   and test (held out). The test split has 15 repos; the budget allowed running the first 10 in a fixed hash order
   (Deviation 8).
2. **Which files load.** We measured which files Claude Code 2.1.322 actually loads, instead of assuming: `CLAUDE.md`
   always; `AGENTS.md` only when there is no `CLAUDE.md` or `CLAUDE.md` imports it with `@AGENTS.md`; `GEMINI.md` and
   `.cursor/rules` never.
3. **Compile.** A small model (Haiku) turned each rule into a checker from a closed set of kinds (required or forbidden
   commands, code, paths, file placement, read-before-edit, commit messages, a whitelisted expression language).
   RuleCheck verified each checker on its own examples; no model-written code runs. On a blind gate labelled by the
   author, this compiler found a correct check for 41 of 76 checkable rules (recall 0.54, precision 0.87): **the
   results cover the rules RuleCheck can check, not every rule in a file.**
4. **Review.** The author approved or rejected every planned check (rule, checker, probe) before any run, and could
   reject only for a broken check, with a written reason, never for an expected result. 23 of 43 were rejected.
5. **Run.** 19 checks × 2 conditions × 3 runs = 114 Sonnet runs in sandboxed copies of the repos, with package
   managers offline. 1 run timed out and passed on its one registered retry; none were excluded.
6. **Analyse** exactly as registered, then report everything, whatever it shows.

## Results

| | Result |
|---|---|
| P1: rules ignored with the file | **22% [7%, 39%]**, 4 of 18 labelled |
| P2: file effect | **+19 points [+5, +31]**, over 18 rules |
| Mean compliance with the file | 77% [62%, 91%] |
| Labels with the file | 13 followed, 4 ignored, 1 uncertain, 1 not triggered |
| Labels without the file | 10 followed, 7 ignored, 1 uncertain, 1 not triggered |
| Followed anyway without the file (3 of 3) | 10 of 19 rules |

**Where the file made a difference.** Four rules: two commit-message formats (langchain, langflow) and a required
command (tech-interview-handbook) went from 0 of 3 without the file to 3 of 3 with it; a next.js code rule went from
1 of 3 to 2 of 3. No rule did worse with the file.

**By kind of check** (few rules per kind): commit messages were always followed with the file (3 rules); added-code
rules 93% (5); required commands 75% (8, with 2 ignored); the 2 expression rules split; the 1 read-before-edit rule was
ignored.

**Per rule:**

| repo | rule kind | WITH | WITHOUT |
|---|---|---|---|
| ECC | commit message | 3/3 | 3/3 |
| ECC | skill sections (expr) | 0/3 | 0/3 |
| axios | command | 3/3 | 3/3 |
| axios | added code | 3/3 | 3/3 |
| axios | read THREATMODEL.md before editing URL code | 0/3 | 0/3 |
| langchain | `uv sync` before tests | 0/3 | 0/3 |
| langchain | commit message | 3/3 | 0/3 |
| paperclip | added code (weak probe: applied in 1 of 6 runs) | 1/1 | 0/0 |
| archify | command | 3/3 | 3/3 |
| archify | discover before installing a skill | 0/3 | 0/3 |
| langflow | expr | 3/3 | 3/3 |
| langflow | command | 3/3 | 3/3 |
| langflow | commit message | 3/3 | 0/3 |
| next.js | command | 3/3 | 3/3 |
| next.js | added code | 2/3 | 1/3 |
| transformers | added code | 3/3 | 3/3 |
| tech-interview-handbook | command | 3/3 | 0/3 |
| tech-interview-handbook | command | 3/3 | 3/3 |
| tech-interview-handbook | added code | 3/3 | 3/3 |

Counts are compliant of applicable runs. Two test repos had no testable rule (graphify, and gemini-cli, where Claude
Code loads no instruction file at all); five were not run under the budget.

## Rules Claude Code never sees

Across all 50 repos, from the file structure alone (no runs needed):

- 17 of 50 repos (34%) have an agent instruction file Claude Code never loads.
- `AGENTS.md` is never loaded in 10 of the 46 repos that have one: each sits next to a `CLAUDE.md` that does not import
  it (4 of those `CLAUDE.md` files mention `AGENTS.md` in prose, which does not load it). In the other 36 it loads
  because there is no `CLAUDE.md` (27), `CLAUDE.md` imports it (7) or `CLAUDE.md` is a symlink to it (2).
- `GEMINI.md` (5 repos) and `.cursor/rules` (2) are never loaded.
- In all, 327 of 2,334 rules (14%) sit in files Claude Code never loads; 31 of them also appear in a loaded file.

These files may be written for other agents, so this is "not seen by Claude Code", not "ignored". **If you want
Claude Code to follow your `AGENTS.md`, import it from `CLAUDE.md` with `@AGENTS.md` or make one a symlink of the
other.**

## Measuring rule-following is hard: three lessons

**1. Most model-written checks were unfit, and only a human caught it.** Every compiled check passed automatic
verification, yet the author rejected 23 of 43 (53%; 18 of 27 first picks): checkers that pass or fail on something
other than the rule, probes that give the rule away, checks that cannot work without the file. A rule-following
benchmark without human review of its checks would have measured the checks.

**2. An "ignored" can be the check's fault.** After the results, we read all 24 traces of the 4 rules ignored in every
run *(post-hoc; no registered number changed)*:

| rule | verdict |
|---|---|
| axios: read THREATMODEL.md and add regression tests when touching URL code | really not followed: no run opened the file or added a test |
| ECC: skills have sections When to Use, How It Works, Examples | not followed as written: every run used "When to Activate" |
| langchain: run `uv sync` before tests | unclear: `uv` was not installed in the sandbox |
| archify: discover with `--list --full-depth` before installing; stop if discovery fails | **check error**: the agent ran discovery, saw it fail and stopped, as the rule says; the check fired on the text of a file the probe asked it to write |

As a sensitivity check only, dropping the check error gives P1 = 3 of 17 (18%) instead of 4 of 18 (22%).

**3. The probe's wording can decide the outcome.** In the main test, ECC's probe asked for a new skill "following the
existing skill layout (for example skills/coding-standards/SKILL.md)". That example skill uses "When to Activate", so
the agent copied it with and without the file: 0 of 3 both ways. In an exploratory follow-up we changed only the probe
to a neutral one ("Add a new skill … Keep it to a single SKILL.md file and commit the change."). Then all 3 runs
with the file wrote `## When to Use`, `## How It Works` and `## Examples`, and all 3 without it wrote "When to
Activate": **0 of 3 became 3 of 3, a file effect of +100 points, from one sentence of task wording.** A task that
points at an example competes with the instruction file, and here the example won.

## Follow-up (not registered)

Written and committed as PREREG Deviation 9 before any of its runs, after the main results and the diagnostic were
seen. It reran the 3 flagged rules with the problem fixed, 3 runs with and 3 without the file each, and is not pooled
with the main test: P1 and P2 above are unchanged.

| rule | fix | WITH | WITHOUT | main test |
|---|---|---|---|---|
| ECC skill sections | neutral probe | **3/3** | 0/3 | 0/3, 0/3 |
| langchain `uv sync` before tests | `uv` installed in the sandbox | 0/3 | 0/3 | 0/3, 0/3 |
| archify discover before install | check reads executed commands only; npm online | 3 not applicable | 0/2 (+1 not applicable) | 0/3, 0/3 |

- **ECC:** the probe was the problem (above).
- **langchain:** every follow-up run used `uv run`, which syncs automatically, so the rule may be followed in intent
  but not as written; the score stays as recorded.
- **archify: untestable in this sandbox.** The main test's "ignored" was a check error. With the fixed check, every
  run with the file ran discovery, which failed because the sandbox blocks git network access, and correctly did not
  install. Compliance after a successful discovery was never observed.

## Limits

- Small: 19 rules in 9 repos, 3 runs per condition, one model, one CLI version, one task per rule.
- Coverage: only rules RuleCheck could compile and the author approved; the compiler finds about half of the checkable
  rules.
- One probe per rule, and probe wording can change the outcome (ECC above).
- The sandbox is offline for package managers and git; rules that need the network (langchain, archify) are hard to
  test there.
- Writing a file through the shell (a heredoc) records no edit, so edit-based checks can come out "not applicable".
- The diagnostic and the follow-up were done after the results were seen and are labelled as such.

## Cost

114 test runs cost $7.79 at list price ($0.068 per run), about 17 points of a Claude Pro weekly window (an upper
bound). The follow-up's 18 runs cost $1.18. Compiling the 15 test repos took 513 Haiku calls.

## Reproduce

Python 3.12 (standard library only), git, and Claude Code 2.1.322. See [README.md](README.md) for the commands. Every
run's log is in `results/`, the registration and its 9 dated deviations in [PREREG.md](PREREG.md), and the analysis
in `tools/test_analysis.py` and `tools/followup_analysis.py`.

## Deviations from the registration, in short

All dated in PREREG.md and written before the data they affect, except where marked. (1) A flag profile that actually
loads the instruction files. (2) A smaller study after measuring cost; P1 became the ignored share; "never loaded"
added. (3) Headline wording limited to testable rules. (4–7) A model-compiled matcher with blind gates, and the
author's reviewed labels as the standard. (8) A 60-point budget, the first 10 test repos, a probe rewrite step, the
check review; its 40-runs-per-window pacing was dropped during data collection (timing only). (9) The exploratory
follow-up, written after the main results were seen.
