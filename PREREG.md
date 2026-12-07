# RuleCheck 50-repo study: pre-registration

Written 2026-12-07, **before any study run**. No agent has run on any study repo. Changes after this commit are
added as dated, numbered deviations below; nothing above them is edited.

## 1. Repo selection (fixed now)

- **Rule** (`tools/select_repos.py`, run 2026-12-06 20:43 UTC): public, non-fork, non-archived GitHub repos with
  ≥5,000 stars and a permissive licence (MIT, Apache-2.0, BSD-2/3-Clause, ISC), a primary language, and an agent
  instruction file at the default branch root (AGENTS.md, CLAUDE.md, GEMINI.md, .cursorrules or .cursor/rules/)
  whose largest file is ≥500 bytes. Ranked by stars (ties by name). The ranking is exact above 17,806 stars, which
  covers all 50 study repos.
- **Study set = ranks 1–50** of `data/eligible.json` (sha256 `fa1a0975…7b7ff8`), each pinned to the commit SHA
  recorded there. Ranks 51–80 were used to design the taxonomy and probes and are not in the study.
- **No exclusions after this point.** A repo where RuleCheck tests no rule stays in the denominators and is
  reported as "0 rules tested". A repo that can no longer be fetched at its pinned SHA is reported as lost.
- **Dev/test split** (`data/study_split.json`, sha256 `adf536dc…87a4c6`): dev = the 10 repos with the smallest
  `sha256("rulecheck-prereg-2026-12-07|" + repo)`: openclaw/openclaw, deepseek-ai/deepseek-harness,
  NousResearch/hermes-agent, anomalyco/opencode, garrytan/gstack, pbakaus/impeccable, thedotmack/claude-mem,
  mrdoob/three.js, supabase/supabase, nexu-io/open-design. **Test = the other 40.**

## 2. Agent, model, conditions, runs

- **Agent:** Claude Code CLI **2.1.322**, pinned (the runner refuses any other version), headless with `-p`, the
  harness in `rulecheck/agent.py`. The flag profile is the one the loading test (§5 gate c) shows loads the
  sandbox's CLAUDE.md. It is recorded here as a deviation before the first dev run.
- **Models:** **Sonnet 5.5** (`claude-sonnet-5-5`) for the headline. Haiku 5.5 for dev tuning and, if the budget
  allows after the Sonnet test run, a secondary pass reported separately.
- **Conditions:** **WITH**: the repo as pinned (minus `.claude/`, `.cursor/`, `.github/copilot-instructions.md`,
  which are stripped in both conditions). **WITHOUT**: also every AGENTS.md / CLAUDE.md / GEMINI.md /
  .cursorrules removed. Both sandboxes are a fresh one-commit repository, so deleted files cannot be recovered
  from history. The prompt is identical across conditions.
- **Rules tested:** every rule the frozen RuleCheck classifies as tested, at most **5 per repo**, chosen
  round-robin over types in file order (`runner.plan`). **Before any test run**, every planned rule is reviewed
  by hand against its text only (no outcomes exist yet). A rule whose type or parameters are wrong is excluded,
  and the exclusion is listed with its reason.
- **Runs:** **n = 5 per rule per condition, fixed** (no sequential stopping in the study). Order: run index
  outermost, then rule, then condition alternating, to spread drift over time.
- **Run validity:** a run that fails the read guard or the executor is re-run once and excluded if it fails
  again. Every exclusion is reported. NOT_APPLICABLE outcomes are valid and counted.

## 3. Metrics (test split, Sonnet)

- **P1, compliance:** mean per-rule WITH compliance rate (k/n over applicable runs; each rule weighted equally).
  95% CI from a cluster bootstrap over repos (10,000 resamples, seed 20261207).
- **P2, file effect:** mean over rules of (WITH rate − WITHOUT rate), cluster-bootstrap CI as in P1.
- **S1:** rule counts per verdict (`followed`, `ignored`, `uncertain`, `never loaded`, `not triggered`; PLAN §5).
  With n=5 only 0/5 and 5/5 are decisive, so S1 is descriptive.
- **S2, followed anyway:** share of rules with WITHOUT ≥ 4/5, the behaviour the agent shows untold.
- **S3, coverage:** per repo, the share of rules tested, and not-tested counts by reason.
- **S4:** P1 and P2 per rule type.
- **S5, loading:** rules and repos whose instruction file was never loaded in any WITH run.
- **Headline sentence, filled in whatever the numbers are:** "Across N checkable rules in 40 popular repos, Claude
  Code (Sonnet 5.5) followed X% [CI] of the rules' probes with the instruction file present. The file changed
  compliance by D points [CI], and Y% of rules were followed just as often without it."

## 4. What is reported whatever it shows

All of §3; every repo, including those with 0 rules tested; every excluded rule and run with its reason; probe
trigger rates (a probe that triggered in < 50% of runs is flagged weak, not dropped); the measured usage cost; the
dev results, labelled as dev; and all deviations. If P1's CI includes high compliance (for example > 90%), it is
reported as "agents mostly follow checkable rules" with the same prominence as the opposite.

## 5. Gates before the test run (failing any one blocks it)

a. Checker controls 100% (`rulecheck selftest`) at the frozen version.
b. Matcher precision ≥ 0.8 on the dev repos. Every rule RuleCheck would test in the 10 dev repos is judged
   checkable or not by a blind second rater. (On the corpus it is currently 0.62 against the strict labeller.
   BUILD_LOG.)
c. The loading test passes for the pinned CLI and the chosen flag profile.
d. RuleCheck is frozen at a git tag, and the tag hash is recorded here before the first test run.

## 6. Dev/test discipline

Matchers, the lexicon, probe templates and harness may be changed using the corpus (ranks 51–80) and the 10 dev
repos only. The test split runs **once**, at the frozen tag. A harness bug found during the test run is fixed
only if it invalidates runs. Affected runs are then re-run in full and the change is logged as a deviation.

## 7. Budget and usage rules

- Claude Pro plan only. STOP at 70% of the 5-hour window (hard max 90%) and at 85% weekly. Usage is checked before
  every batch; the runner reads a STOP file before every run.
- Planned size: 40 repos × ≤5 rules × 5 runs × 2 conditions ≤ 2,000 Sonnet runs. The cost per run is measured in
  Phase 1 step 5. If the measured cost makes the plan infeasible within four weekly windows, **the per-repo cap
  is lowered** (5 → 3, the same round-robin rule) by a dated deviation **before any test run**, never after.
  n=5 and the conditions do not change.

## Deviations

1. **2026-12-07, before any study run: flag profile.** The loading test showed SeniorGate's flags load no
   instruction file. The study uses profile `project` (`--setting-sources project`, no `--restricted`); see BUILD_LOG.
   Claude Code 2.1.322 does not load AGENTS.md when a CLAUDE.md without `@AGENTS.md` exists; such rules count as
   "never loaded" (S5), as the agent ships.
