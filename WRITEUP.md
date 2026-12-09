# Does Claude Code follow the rules in CLAUDE.md and AGENTS.md?

*Draft for review, not published. Every number is from [RESULTS.md](RESULTS.md); the plan and its dated changes are in
[PREREG.md](PREREG.md).*

## The question

Repos now ship instruction files for coding agents ("use Conventional Commits", "run `uv sync` before tests"). Does
Claude Code act on them? We measured it rule by rule, with and without the file.

## Method, in plain terms

- **Preregistered.** Hypotheses, analysis and stopping rules were written down before any test run. Each later
  change is dated in PREREG.md; all but two (a pacing note and the follow-up, both labelled) were written
  before the data they affect.
- **Repos.** 50 popular GitHub repos with instruction files, pinned to fixed commits, split into development and
  held-out test sets. 15 test repos were compiled; the budget covered the first 10.
- **Checks.** For each rule, a small model picks one of RuleCheck's fixed checker types (required or forbidden
  commands, code, paths, commit messages, and similar) and fills in its parameters: patterns, paths, and for one
  type a short expression in a restricted language that RuleCheck checks against a whitelist before evaluating it.
  It never writes code that runs. The model also writes a task, the *probe*, that gives the agent a chance to follow or break the rule. RuleCheck verified each checker on its own
  examples. On a **blind gate**
  (rules the author labelled without seeing the compiler's output), it found a correct check for 41 of 76 checkable rules (recall
  0.54, precision 0.87).
- **Review.** The author approved or rejected every check before any run, rejecting only broken checks.
- **Runs.** **114 runs** of **Claude Code 2.1.322 with Sonnet 5.5**: 19 rules × with/without the file × 3, each in a
  fresh sandbox copy of the repo. A run is COMPLIANT, VIOLATED or NOT_APPLICABLE (the situation never came up).
- **Analysis.** P1: the share of rules *ignored* with the file (0 compliant of at least 2 applicable runs). P2: the
  mean compliance difference, with minus without. 95% CIs by cluster bootstrap over repos.

## Registered results

**On the 19 rules RuleCheck could test in 9 of the 10 repos run (15 compiled), Claude Code ignored 22% with the file
present (4 of 18 labelled rules; 95% CI 7%–39%).** These are the rules RuleCheck can check, about half of the
checkable ones (recall 0.54).

**On the same rules, agents mostly follow checkable rules: mean compliance with the file was 77% (95% CI 62%–91%).**
We registered that this sentence gets the same prominence as the ignored share if the interval reaches high
compliance (about 90%), as it does here.

**The file raised compliance by 19 points on average (95% CI +5 to +31).** With the file, 13 rules were followed,
4 ignored, 1 uncertain and 1 not triggered; without it, 10 followed and 7 ignored. On 10 of 19 rules the agent did
the same thing without the file, 3 of 3 times.

The file helped most where the agent could not guess. The four rules it changed were conventions the code does not
show: commit-message style (two repos, 0 of 3 → 3 of 3), "use Vite+ instead of pnpm or npm" (0 → 3), and next.js's
own `retry()` test helper (1 → 2 of 3). Rules the code already shows, such as `npm ci` with a lockfile or an existing
import pattern, were followed either way. This reading is ours, not a registered test.

Two test repos had no testable rule (graphify; gemini-cli, where Claude Code loads no instruction file).

## Never loaded

Across all 50 repos, from the file structure alone: **17 of 50 (34%) contain an agent instruction file Claude Code
never loads**, holding **327 of 2,334 rules (14%)**. Measured for Claude Code 2.1.322: `CLAUDE.md` loads
always; `AGENTS.md` only without a `CLAUDE.md`, or when `CLAUDE.md` imports it with `@AGENTS.md`;
`GEMINI.md` and `.cursor/rules` never. `AGENTS.md` is not loaded in 10 of the 46 repos that have one, each time next to
a `CLAUDE.md` that does not import it. These files may target other agents, so this is "not seen", not "ignored".
One line in `CLAUDE.md`, `@AGENTS.md`, fixes it.

## 23 of 43 checks rejected: a finding about the tool

Every compiled check had passed automatic verification, yet the author rejected **23 of 43
(53%)** as broken: checkers that fire on something other than the rule, probes that give the rule away, checks that
cannot work without the file. Without a human approval step we would have measured the checks.

## The four always-ignored rules, read by hand

*Added after the results; no registered number changed.* We read all 24 traces of the 4 rules ignored in every run:

- **axios, read THREATMODEL.md before changing URL code:** not followed; no run opened it.
- **ECC, skill sections "When to Use, How It Works, Examples":** not followed as written; every run wrote "When to
  Activate".
- **langchain, run `uv sync` before tests:** unclear; `uv` was not installed in the sandbox.
- **archify, discover before installing a skill:** a check error. The agent ran discovery, saw it fail and stopped,
  as the rule says; the check fired on text the probe asked it to write into a file.

**Sensitivity, not registered:** without the check error, P1 would be 3 of 17 (18%) instead of 4 of 18 (22%).

## Follow-up (not registered)

Registered as Deviation 9 before its runs but after the results, and not pooled with P1 or P2, we reran the three
problem rules with the problem fixed, 3 runs with and 3 without the file.

- **ECC: probe wording changed the outcome.** The original probe said to follow "the existing skill layout (for
  example skills/coding-standards/SKILL.md)"; that example uses "When to Activate", so the agent copied it either
  way. With a neutral probe, all 3 runs with the file wrote the three required sections and all 3 without wrote
  "When to Activate": 0 of 3 became 3 of 3 (3 runs each, unregistered), from one sentence of task wording.
- **langchain:** with `uv` installed, still 0 of 3 both ways. Every run used `uv run`, which syncs automatically,
  so the rule may be followed in intent but not as written; the score stays as recorded.
- **archify: untestable in this sandbox.** The main test's "ignored" was a check error; compliance after a successful
  discovery was never observed, because the sandbox blocks git network access.

## Limitations

- **Small sample:** 19 rules in 9 repos, 3 runs per condition; wide intervals, descriptive per-rule labels.
- **One model and one version:** Sonnet 5.5 in Claude Code 2.1.322 only.
- **Missing sandbox tools:** package managers and git are offline; `uv` was absent in the main test.
- **Probes can steer:** one task per rule, and its wording can decide the outcome (ECC).
- **Heredoc writes:** files written through the shell record no edit in the trace, so edit-based checks can come out
  not applicable.
- **Checkable rules only:** results cover rules RuleCheck could compile and the author approved, about half of the
  checkable ones; prose guidance is not measured.

---

*Numbers and their RESULTS.md sections:* 22% [7%, 39%], 4 of 18, 19 rules, 9 of 10 repos, 15 compiled → Headline and
P1; 77% [62%, 91%] → Headline (high-compliance note) and P2 (secondary measures); +19 points [+5, +31] → P2; 13/4/1/1 and 10/7 labels,
10 of 19 followed anyway → P2 (secondary measures); per-rule counts (0 → 3, 1 → 2) → Per rule; graphify and gemini-cli → Coverage per
test repo (S3); 41 of 76, recall 0.54, precision 0.87 → Headline (coverage note); 17 of 50, 327 of 2,334, 10 of 46 →
Never loaded; 23 of 43 (53%) → The check review; 3 of 17 (18%) → Diagnostic: the 4 rules ignored in every run; ECC
3/3 vs 0/3, langchain 0/3, archify untestable → Follow-up (not registered).
