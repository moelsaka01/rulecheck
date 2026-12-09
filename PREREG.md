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

2. **2026-12-07, before any study run: reduced Sonnet study (owner's decision after the Phase 1 cost measurement).**
   The measured cost (BUILD_LOG) rules out ~2,000 Sonnet runs on a Pro plan. This deviation **replaces** §1's study
   set, §2's runs, §3's primary metrics and §7's budget. It also overrides §7's "n=5 and the conditions do not
   change": n is lowered here, before any run, not after. Everything else above stands.
   - **Model.** Sonnet 5.5 (`claude-sonnet-5-5`) is the **only headline model**. Haiku 5.5 runs are optional, cheap
     breadth only. They are run only after the Sonnet test run is complete, are reported separately, and never
     enter P1, P2 or the headline.
   - **Repos: 20 (5 dev, 15 test), Python and JavaScript/TypeScript only.** No Go, `make`, Rust or C/C++ toolchains
     are installed on this machine, so probes in other languages could not build or test. Rule
     (`tools/select_reduced.py`): of the 50 study repos, keep those whose GitHub primary language (as recorded in
     `data/eligible.json`) is Python, JavaScript or TypeScript. Order each split by the hash already registered in
     §1. Dev = the first Python dev repo plus the first 4 JS/TS dev repos (dev must cover both language families).
     Test = the first 15 qualifying test repos. The list is published in `data/reduced_set.json`
     (sha256 `627b98b9ed92610cb97f96cd64a555d697c6695c6299df6df7c2736f2a74b23e`), each repo at its pinned SHA:
     - **dev:** anomalyco/opencode, thedotmack/claude-mem, supabase/supabase, deepseek-ai/deepseek-harness,
       NousResearch/hermes-agent;
     - **test:** affaan-m/ECC, axios/axios, langchain-ai/langchain, paperclipai/paperclip, tt-a1i/archify,
       Graphify-Labs/graphify, langflow-ai/langflow, vercel/next.js, huggingface/transformers,
       yangshun/tech-interview-handbook, google-gemini/gemini-cli, stablyai/orca, twbs/bootstrap, github/spec-kit,
       excalidraw/excalidraw.

     No replacements: a test repo with 0 rules tested stays in and is reported as such.
   - **Rules and runs.** Up to **5** checkable rules per repo (round-robin over types, as in §2, with the hand review
     before the test run). Each rule runs **WITH and WITHOUT the file, 3 runs each**. A rule in a file that Claude
     Code never loads (below) is **not run**. It is reported as "never loaded", and the 5-rule cap is filled from
     rules in loaded files (`runner.plan`). Run order on the test split: **repo by repo** in hash order; within a
     repo, run index outermost, then rule, then condition alternating. That way a budget stop leaves only complete
     repos. The run-validity rule in §2 is unchanged.
   - **Main claims are aggregate (test split, Sonnet).** A rule with at least 2 applicable runs in a condition gets
     a **descriptive** label: `followed` (all applicable runs compliant), `ignored` (none compliant) or `uncertain`
     (mixed). Fewer than 2 applicable runs = `not triggered`. These per-rule labels are descriptive only. With n=3 no
     single rule's label is a statistical verdict, and none is reported as one.
     - **P1, ignored share:** the share of tested rules labelled `ignored` WITH the file, over rules with a WITH label.
       95% CI from the cluster bootstrap over repos in §3 (10,000 resamples, seed 20261207).
     - **P2, file effect:** the mean over rules of (WITH compliance rate − WITHOUT compliance rate), same CI.
     - **Secondary:** the mean WITH compliance rate (the old P1), S1–S5 from §3 (S2 becomes WITHOUT = 3/3 of
       applicable runs), and the weak-probe flag from §4.
     - **Headline sentence:** "Across N checkable rules in 15 popular Python and JS/TS repos, Claude Code
       (Sonnet 5.5) ignored X% [CI] of the rules it was tested on, with the instruction file present. The file
       changed compliance by D points [CI]." Filled in whatever the numbers are. §4 applies unchanged.
   - **"Never loaded" analysis, all 50 study repos, no agent runs.** It is computed from the file structure at each
     pinned SHA (`git ls-tree` of the root instruction files, symlinks resolved as on Linux/macOS) with
     `rulecheck/loading.py`. The rules are the Claude Code 2.1.322 behaviour measured in the loading test:
     - CLAUDE.md is loaded;
     - AGENTS.md is loaded only without a CLAUDE.md, or when CLAUDE.md imports it (`@AGENTS.md`) or is a symlink to it;
     - GEMINI.md, .cursorrules and .cursor/rules are never loaded.

     Reported:
     - the share of repos with at least one agent instruction file that Claude Code never loads;
     - the number of rules in those files (`parse_repo`, frozen tag), by file name;
     - separately, the "AGENTS.md next to a CLAUDE.md that does not import it" case.

     These files may be written for other agents, so the result is framed as "not seen by Claude Code", not as
     "ignored". `.github/copilot-instructions.md` is outside the study's file set (§1) and is not counted.
   - **Budget cap: 40 weekly points**, counting every Sonnet run of the study: the cost batch, dev and test.
     Haiku runs count too. The per-batch usage rules of §7 (STOP at 70% of the 5-hour window, hard max 90%, 85%
     weekly) still apply on top. The cost batch (about 30 Sonnet runs on dev repos, which double as dev runs)
     runs after the weekly reset of 2026-12-09 20:00 UTC. **Before any test run**, projected cost = measured
     points per Sonnet run × planned remaining runs. If that exceeds the remaining budget, the plan shrinks in this
     fixed order until it fits:
     1. the per-repo cap goes 5 → 3 on test repos;
     2. test repos are dropped from the end of the hash order, down to a minimum of 10;
     3. if it still does not fit, no test run happens and that is reported.

     If the cap is reached during the test run anyway, the run stops. Only complete repos are analysed, and the
     incomplete repo is reported as lost.
   - **Gates (§5) unchanged.** Gate b now covers the 5 dev repos, plus matcher precision ≥ 0.8 on the labelled
     corpus set.
   - Harness change made with this deviation (no runs affected; none had happened): plans read the root instruction
     files' git modes, so a CLAUDE.md symlinked to AGENTS.md counts as loaded. Before this, the planner read such a
     link as the text "AGENTS.md", and the runner would have marked deepseek-harness's rules "never loaded" by
     mistake.

3. **2026-12-07, before any study run: headline wording, coverage reporting, rater for gate b, label provenance.**
   - **Headline wording.** Results are claims about *the rules RuleCheck can test*, not about all rules. The headline
     in Deviation 2 becomes: "Of the N rules RuleCheck can test in 15 popular Python and JS/TS repos, Claude Code
     (Sonnet 5.5) ignored X% [CI] with the instruction file present. The file changed compliance by D points [CI]."
     Next to it, always: the share of checkable rules RuleCheck can test at all (gate b recall on the dev repos, and
     the corpus figures), so the reader sees how much of each file the result covers.
   - **Coverage per repo.** For every test repo the report gives: rules parsed; rules in files Claude Code loads; rules
     tested; and the **mix of tested rule types** (counts per type). P1 and P2 are also given per type (S4).
   - **Repos with nothing to test.** A test repo where the matcher finds no testable rule, or where every candidate fails
     the hand review, the checker controls or probe building, is reported by name as **"no testable rules"**, with the
     reason counts. It is never dropped silently. It contributes nothing to P1/P2 (there is nothing to average) and
     stays in every repo count and coverage table.
   - **Gate b rater.** The blind second rater is **the author (a human)**. The author labels every rule in a file Claude
     Code loads in the 5 dev repos (179 rules, `rater/dev_rules_sheet.csv`, shuffled with a fixed seed). The sheet has
     rule text and context only, no matcher output; instructions are in `rater/INSTRUCTIONS.md`.
     `tools/rater_sheet.py score` gives matcher precision (gate: ≥ 0.8) and recall against these labels. Because every
     rule is on the sheet, the labels stay valid for any later matcher version. If the author does not rate and a model
     does instead, those labels are called "AI-assisted, reviewed by the author" wherever they appear.
   - **Label provenance.** The corpus labels (ranks 51–80) are **AI-assisted**: rater 1 = four Sonnet subagents,
     rater 2 = the Claude session that also wrote the matchers, and the author has not reviewed them. Every
     corpus-based precision/recall figure is reported as "against AI-assisted labels".
   - **Matcher changes after gate b.** Once the author's labels exist, the matcher is not changed using the dev rules
     again before the freeze (gate d). If it changes for any other reason, gate b is re-scored on the same labels.

4. **2026-12-07, before any study run and before the compiled matcher is built: a second matcher ("compiled checks").**
   The regex matcher's held-out recall (0.21, BUILD_LOG) is too low. A second matcher is built alongside it, and the
   two are compared under fixed gates.
   - **Compiled matcher.** For each rule there is one headless Haiku 5.5 call (`claude -p`, CLI 2.1.322), with no
     tools beyond reading the repo tree at the pinned commit. The prompt is fixed and committed
     (`compiled/PROMPT.md`), and its sha256 is recorded with every output. The call returns JSON:
     - checkable yes/no;
     - a checker from a closed set: added-lines regex, path touched, new-file placement, co-change, command
       present/absent in the trace, read-before-edit, commit-message regex, or a small expression in a restricted
       language (whitelisted syntax and functions only, no imports, attributes, I/O or arbitrary code);
     - a probe task;
     - one compliant and one violating example.
   - **Deterministic verification.** Each checker must:
     - pass its own compliant example (COMPLIANT);
     - fail its own violating example (VIOLATED);
     - not fire on the untouched repo (an empty change and trace must not give VIOLATED, and a "forbidden in added
       lines" regex must not match more than 5% of the repo's existing lines in its glob);
     - have a probe that does not reveal the rule (it must not match the checker's pattern and shares no 6-word
       sequence with the rule text).

     Anything that fails is rejected and counts as "not tested". Checkers are evaluated in a separate Python process
     with a timeout and an empty environment; the restricted language has no I/O, so it cannot reach the network.
   - **Freezing.** Outputs are stored in `compiled/<owner>__<name>@<sha>.json` with the model, the CLI version, the
     prompt hash, the raw response and the verification result, so every checker can be reproduced and audited.
     A rule is "tested" by the compiled matcher only if its frozen checker passed verification.
   - **Development discipline.** The prompt, the checker language and the verifier are built and tuned on the
     **tuning half** of the labelled corpus only (the repo split in `tools/matcher_precision.py`). Then they are
     frozen (git tag), and the compiled matcher is run **once** on the **held-out half**. Its precision and recall
     there (against the AI-assisted labels) are reported, and nothing is changed after seeing them. It is then run
     on the 5 dev repos and scored against the author's blind labels (`tools/rater_sheet.py`).
   - **Gates (on the author's blind dev labels).** Precision ≥ 0.8 **and** recall ≥ 0.5. Both matchers are scored on
     the same labels:
     - whichever passes is frozen before any test-repo run;
     - if both pass, the compiled matcher is used (it is the one built to reach the recall gate);
     - if neither passes, that is reported, and no test-repo run happens until a new dated deviation.

     The regex matcher stays in the repo as the fallback and the comparison, and is not changed further.
   - **Usage rules (replace those in §7 and Deviation 2 for all runs from now on):** STOP by 95% of the 5-hour
     window and at 95% weekly, checked before every batch. The 40-weekly-point cap of Deviation 2 still covers
     the Sonnet study runs. Compile calls are counted and reported separately.

### Note, 2026-12-07: the author's blind dev labels are in (hash recorded before any use)
- The author labelled the gate-b sheet in place, in `rater/dev_rules_sheet.csv` (the blank sheet committed in 311c95a
  has sha256 `384aabb19901a10bdb67697bc9eadd54ae6dd5dfa8f58f1786999464a94e392d`). It was copied byte for byte to
  `rater/dev_rules_labelled.csv`, the file the scoring tools read.
- **sha256 of the labelled file: `4fe2a9c9344d717e411b8bf4aeac36ba1c829fff4d4d46b79dae103aee56fc69`** (the sheet, its
  copy, and the copy in the original session folder all have this hash).
- Neither file's label column has been opened by Claude. It stays unopened until compiled v4 is frozen and tagged
  (Deviation 5). Scoring must use a file with this hash.

### Deviation 5, 2026-12-07 (written before compiled v4 is built): compiled v4, one gate for all three matchers
**Results already computed, reported as they stand (no re-run, no change):** on the held-out half of the labelled corpus
(861 rules; labels AI-assisted, not reviewed by the author): compiled v3 (frozen, tag `compiled-v3`) precision 0.595 (69/116),
recall 0.58 (69/119); regex matcher precision 0.781, recall 0.21. On the tuning half, v3's stratified estimate was
precision 0.805, recall 0.697; the held-out drop comes from the false-accept rate on non-C rules (0.033 → 0.063).

1. **The held-out half is now seen.** v4 is tuned on the tuning half only (608 rules, 99 C), and **v4 is never scored on
   the held-out half**. The held-out numbers above are final.
2. **v4 design (fixed now):** v4 = the frozen v3 compiler, prompt, schema and verification, unchanged, **plus a second,
   independent checkability vote**: a separate fixed prompt (`compiled/VOTE.md`) that sees only the repository name,
   the file, the section heading and the rule text (not v3's output), uses no tools, and answers `checkable` true/false
   with a short reason. **A rule is tested by v4 only if v3 tests it (checkable and verified) AND the vote says checkable.**
   Since this is an AND, the vote is only needed for rules that v3 tests; that is how it is run.
   - Vote model: Sonnet if its measured cost on the first 20 tuning votes projects to ≤ 3 weekly points for all
     tuning and dev votes together; otherwise Haiku. The choice and the measurement are logged.
   - Tuning data: v3 is run (frozen, unchanged) on the 448 tuning-half rules it has not seen, so the whole tuning half
     (608) is compiled. v4's tuning precision and recall are then plain counts on the full half, with no re-weighting.
   - Tuning target: precision ≥ 0.85 and recall ≥ 0.55 on the tuning half. The margin above 0.8 / 0.5 is there because v3's
     tuning estimate proved optimistic. At most 3 vote-prompt versions, each with its hash and score logged; the version
     closest to the target (precision first) is frozen even if none reaches it.
3. **v4 is frozen and tagged `compiled-v4` (prompts, schema, code, model) before the author's labels are opened.** The
   labels file has sha256 `4fe2a9c9…56fc69` (note above).
4. **The author's blind dev labels are the only gate, for all three matchers (regex, v3, v4):** precision ≥ 0.8 and
   recall ≥ 0.5 on the 179 dev rules. Order: freeze v4 → compile the dev rules with v3 and with v4 (no labels needed) →
   open the labels → score all three once. Corpus-label numbers (tuning or held-out) gate nothing. If more than one matcher
   passes, the one with the higher recall is used (ties: higher precision); the chosen matcher's dev scores are reported
   with the note that they were picked as the best of the passing ones. If none passes, that is reported and no test-repo
   run happens until a new deviation.
5. **Approval step (product feature):** `rulecheck` shows each compiled check (rule, check, probe) for approve/reject
   before running, and the report records each decision. Gate scoring uses matcher output **without** approval. In study
   runs, checks the author rejects are not run; they are listed in the report as "rejected at approval", and the
   headline covers approved checks only, with the count rejected shown next to it.
6. Usage rules unchanged (stop by 95% of the 5-hour window and at 95% weekly; check before each batch). Vote and compile calls
   are reported apart from the 40-point Sonnet study cap.

### Result note, 2026-12-07: gate b (Deviation 5) failed for all three matchers
Scored once on the author's blind dev labels (sha256 `4fe2a9c9…`, 179 rules; C 113): regex 0.769 / 0.088, compiled v3
0.966 / 0.248, compiled v4 1.000 / 0.062 (precision / recall; gate 0.8 / 0.5). No matcher passes; no test-repo run
happens until a new deviation. The labels are now used, so they cannot serve as a blind gate again for anything tuned
after this point.

### Deviation 6, 2026-12-07 (written before any retuning): retune the compiler to the author's standard; new blind gate
Context: gate b failed for every matcher, and every one failed on recall (v3 0.966 / 0.248). The author's labels and
the AI corpus labels disagree (κ = 0.34; C vs rest κ = 0.30; author 113 C, AI 46 on the same 179 rules), and the
compiler was tuned to the AI standard.

1. **Standard.** The author's dev labels after their review of 40 disagreements (`rater/disagreement_review_sheet.csv`)
   become the standard. They are recorded in a separate dated deviation (Deviation 7), with how many labels changed
   and why, **before retuning starts**. The original labels file stays committed unchanged (sha256 `4fe2a9c9…`).
   The AI corpus labels are no longer used for tuning.
2. **What is retuned.** Only the compiler's checkability decision: the text of `compiled/PROMPT.md` (its checkability
   guidance and examples). Fixed: model (Haiku), JSON schema, the checker kinds, deterministic verification, the probe
   leak checks, the CLI. The second vote (v4) is not carried forward.
   - **Tuning data:** the 179 dev rules with the reviewed labels, all of them (in sample).
   - **Version cap:** at most **4** prompt versions (v5.1–v5.4). Each is compiled on all 179 dev rules and logged with
     its hash, precision and recall.
   - **Tuning target** (margin for in-sample optimism): precision ≥ 0.85 and recall ≥ 0.6 on the dev rules.
   - **Freeze rule:** the version with the highest recall among those with dev precision ≥ 0.85. If none reaches 0.85,
     the version with the highest precision among those with recall ≥ 0.5. If none reaches that either, the version
     with the highest precision. The frozen version is tagged `compiled-v5` before the gate labels are opened.
3. **New blind gate: a fresh batch** (`tools/gate_sheet.py`, fixed here).
   - **Pool:** eligible repos (`data/eligible.json`) with rank number **> 80**. That excludes the study set (ranks 1–50,
     which contains all dev and test repos) and the corpus (51–80). Primary language Python, TypeScript or JavaScript
     (as in the study set). Each repo at its pinned SHA.
   - **Order:** seeded (salt `rulecheck-gate6-2026-12-07|`). For each repo in order: fetch the root instruction files,
     parse them with the frozen parser, and keep units in files Claude Code loads. Take up to 15 units per repo
     (seeded). Add repos until the batch has at least 150 units.
   - **Sheet:** shuffled and given to the author **before retuning**; its sha256 is recorded when it is made. The
     author labels it blind by their own reviewed standard. The labelled file's sha256 is recorded in PREREG **before
     it is opened**.
   - **Kept apart:** the gate rules are never compiled, and their texts are not read by Claude, until `compiled-v5`
     is tagged. The compile tool refuses `--set gate` until the tag and the recorded labels hash exist.
4. **Matcher limit: two matchers go to the new gate**, the frozen retuned v5 and the frozen v3 (reference and
   fallback, unchanged). The regex matcher and v4 are not gated again. Each of the two is scored once.
5. **Gates unchanged:** precision ≥ 0.8 and recall ≥ 0.5 on the new gate. If both pass, the one with higher recall is
   used (ties: higher precision); if neither passes, that is reported and no test-repo run happens.
6. **Product, not study:** a `--generous` compile mode (favours recall; the approval step filters) is a product
   feature. It is not gated, not scored as a study result, and not used in study runs.
7. Usage rules unchanged (stop by 95% of the 5-hour window and at 95% weekly; check before every batch).

### Note, 2026-12-07: fresh gate sheet made (Deviation 6 item 3)
`tools/gate_sheet.py` produced **162 units from 12 repos** (ranks 89–542; Python/TypeScript/JavaScript; up to 15 each):
`rater/gate_rules_sheet.csv`, **sha256 `02612705482a05393ba7cd5d55edf2cc3aa899bf0c0290540ee6755fcb11c2af`**. Sources
are in `gate/SOURCES.json`. Only counts were printed; Claude has not read the rule texts. The author labels a copy,
`rater/gate_rules_labelled.csv` (`rater/GATE_INSTRUCTIONS.md`).

### Deviation 7, 2026-12-08 (written before any retuning): the author's reviewed dev labels become the standard
1. **File.** `rater/disagreement_reviewed.csv`, the author's review of the 40-row disagreement sheet
   (`rater/disagreement_review_sheet.csv`, sha256 `6d1ec67d…`). **sha256
   `cd571b610a111da23fc1bd7104a202e0313be1a373d02267da418a1fd52aa631`.** The author moved the decision column to the
   front and dropped `review_id`; rows are matched to the dev labels by `item`. Checked on receipt: the same 40 items,
   in the same order, with rule text and both original labels unchanged. Every row has a reason, and every decision
   agrees with its final label.
2. **Outcome.** 35 confirmed, **5 changed**: 3 C→J, 1 C→NR, 1 J→U. All five moved to the AI label. Reasons, in short:
   - C→J (3): opening a guide can be checked, but whether its advice was followed needs reading the code or decision
     against the guidance; whether a runtime check is needed depends on where the value comes from.
   - C→NR (1): the text explains which flags are on by default; it is background, not a rule.
   - J→U (1): the required retry needs host permission, which the agent's sandbox does not give.
3. **The standard.** The original 179 labels (`rater/dev_rules_labelled.csv`, sha256 `4fe2a9c9…`, committed and
   unchanged) with those 5 items replaced by their `final_label`. Class counts go from C 113 / J 51 / U 11 / NR 4 to
   **C 109 / J 53 / U 12 / NR 5**. Deviation 6's retune is tuned and scored against this standard only.
4. **Order (the author's instruction).** The v5 retune does not start until the author has finished labelling the gate
   sheet and its sha256 has been recorded here. Everything else in Deviation 6 is unchanged.

### Note, 2026-12-08: the author's blind gate labels are in (hash recorded before any use)
`rater/gate_rules_labelled.csv`, **gate labels sha256 `d07854c251353aa1e23a9f185e32c83f5052945fef48d5d19d589df0e6bcda44`**.
It was hashed before being opened, before any matcher touched a gate rule, and before the v5 retune began (Deviation 7,
item 4). By the author's account it has 162 rows (C 76 / J 48 / NR 26 / U 12), all labelled by the author, blind to
any matcher output. ChatGPT only corrected the spelling and grammar of the author's notes and changed no labels. Claude
reads neither the labels nor the rule texts until `compiled-v5` is tagged (Deviation 6, item 3).

### Note, 2026-12-08: compiled v5 frozen (Deviation 6 item 2), before the gate is compiled or its labels opened
Four versions were compiled on all 179 dev rules (Haiku) and scored against the reviewed standard (Deviation 7):

| version | prompt sha256 (12) | precision | recall |
|---|---|---|---|
| v3 (reference) | ecd29a4d4798 | 0.966 | 0.257 |
| v5.1 | 835d68f97c49 | 0.929 | 0.477 |
| v5.2 | 3d1a2bde701c | 0.877 | 0.587 |
| v5.3 | 1d165ee3faa0 | 0.928 | 0.587 |
| v5.4 | 5f9788593d86 | 0.915 | 0.596 |

By the freeze rule (highest recall among versions with precision ≥ 0.85), **v5.4 is frozen**. No version reached the 0.6
recall tuning target. `compiled/PROMPT.md` is now v5.4, **sha256
`5f9788593d86f9e336e9362cff6d63a413eaacb942c58855634a9262c93dd96d`** (schema unchanged, `66217ffb…`); manifest
`compiled/V5.json`; tag `compiled-v5`. Frozen v3 is kept as `compiled/prompt_versions/PROMPT_v3_ecd29a4d4798.md`. The
gate scorer (`tools/gate6_score.py`) is committed with the freeze. The gate rules are compiled next, with v5 and v3 once
each, and scored once.

### Result note, 2026-12-08: new blind gate (Deviation 6), scored once: compiled v5 passes
Order kept: gate labels hashed (380f6e5) → v5 frozen and tagged `compiled-v5` with the scorer committed (21cc86e) → gate
rules compiled once with v5 and v3 (162 calls each, 0 failures; 8bb9544) → labels opened and scored once
(`tools/gate6_score.py`, sha256 `d07854c2…` checked). Labels: C 76 / J 48 / NR 26 / U 12 (162, none unlabelled).

| matcher | tested | TP | FP | precision | recall | gate (0.8 / 0.5) |
|---|---|---|---|---|---|---|
| compiled v5 | 47 | 41 | 6 | 0.872 | 0.539 | **pass** |
| compiled v3 | 28 | 26 | 2 | 0.929 | 0.342 | fail (recall) |

**Per Deviation 6 item 5, compiled v5 is the matcher.** Descriptive only (not a gate): Wilson 95% intervals for v5 are
precision 0.75–0.94 and recall 0.43–0.65, so the recall margin over 0.5 is small. Nothing was changed after scoring.

### Note, 2026-12-08: measured cost and the shrink decision (Deviation 2), before any test compile or run; awaiting the author's approval
**Measured** (dev run index 1, 48 Sonnet runs, BUILD_LOG 2026-12-08): weekly usage 30% → 38%, so **0.167 weekly points
per Sonnet run**. This is an upper bound: this session's own use while the batch ran is included. The clean
hermes-agent batch implies about 0.15. List cost was $0.103 per run. Budget used so far: cost batch about 2 + dev 8 =
**10 of 40; 30 left**.

**Projection** (0.167 × runs; test = repos × rules × 2 conditions × 3 runs, assuming every repo fills its rule cap):

| remaining plan | runs | points | fits in 30? |
|---|---|---|---|
| dev run indexes 2–3 (as planned: 3 runs each) | 96 | 16.0 | leaves 14.0 for test |
| test, 15 repos × 5 rules | 450 | 75.0 | no |
| test, 15 repos × 3 rules (shrink step 1) | 270 | 45.0 | no |
| test, 12 repos × 3 rules | 216 | 36.0 | no |
| test, 10 repos × 3 rules (shrink step 2, minimum) | 180 | 30.0 | only with no dev runs left: 30.0 of 30, no margin |

**Decision under the fixed shrink order, with dev at 3 runs per check as planned:**
- Step 1 (5 → 3 rules) does not fit: 45.0 > 14.0.
- Step 2 (down to 10 repos) does not fit: 30.0 > 14.0.
- **Step 3: no test run.**

Dev run indexes 2–3 have therefore not been run. A test run is possible only if the dev plan stops at run index 1. That
is a change to the author's step-1 instruction and needs their approval. Even then, the minimum (10 repos × 3 rules) uses
the whole remaining budget at the measured upper-bound rate. The registered stop applies: if the cap is reached, the run
stops and the incomplete repo is reported as lost. Repos with fewer than 3 tested rules after compile would lower the
real cost, but the decision is made on the planned maximum, before compile. Nothing about the test repos has been
compiled or run.

### Deviation 8, 2026-12-09 (written before any test repo is compiled or run): budget 60 points, the test plan, probe step
Decided by the author after the shrink note above. Made for **cost reasons only, with no test data seen**: no test repo
has been compiled, planned or run.

1. **Dev stops after run index 1.** Dev runs 2–3 are dropped. The dev runs were for pipeline checks and cost only.
2. **The Sonnet cap goes from 40 to 60 weekly points.** It still counts every Sonnet run of the study: cost batch, dev
   and test. Spent so far: about 18 (cost batch ≈2, dev run index 1 = 8, dev probe re-run ≈8; the last two include this
   session's own use, so they are upper bounds).
3. **The test plan is the shrink order's minimum:**
   - **Repos:** the first 10 in the hash order of Deviation 2, fixed now: affaan-m/ECC, axios/axios,
     langchain-ai/langchain, paperclipai/paperclip, tt-a1i/archify, Graphify-Labs/graphify, langflow-ai/langflow,
     vercel/next.js, huggingface/transformers, yangshun/tech-interview-handbook.
   - **Size:** 3 rules per repo × WITH/WITHOUT × 3 runs = at most **180 Sonnet runs**.
   - **Projected cost:** 0.14–0.17 points per run gives 25–30 points, about 43–48 in all, under 60.
   - **No replacement:** a repo with fewer than 3 tested checks runs the ones it has. A repo with none is reported under
     "no testable rules" and is not replaced.
   - **"No testable rules" share:** all 15 test repos are compiled (Haiku), so this share is reported over the full test
     set. Only the 10 above are run.
4. **Pacing and stops:**
   - The test runs over two weekly windows, in batches of **40 runs or fewer per 5-hour window**, one repo at a time,
     with usage checked between repos.
   - Stop at 95% of the 5-hour window and 95% weekly.
   - The registered stop rule still applies: if the cap is reached, the run stops, only complete repos are analysed, and
     an unfinished repo is reported as lost.
5. **Probe step** (a probe-only change, BUILD_LOG 2026-12-08/09):
   - Every planned test check gets its probe rewritten by `rulecheck/reprobe.py` with `compiled/PROBE_PROMPT.md`
     (sha256 `3a1326de4fb4044cdf8437a12da3bcc8a4b445d6a545ce1d9ae2fc2bdf4e9deb`, Haiku) before review.
   - Checkers, compiled v5 (`5f9788593d86…`) and the gate result are unchanged.
   - On dev it cut NOT_APPLICABLE from 48% to 15% (48 runs each).
   - Trace capture is unchanged: an agent that writes files through the shell records no `edit`, so edit-dependent
     checks can come out NOT_APPLICABLE. This is reported, not fixed.
6. **Review before any run** (as in the original approval step):
   - The author sees each planned check: rule, checker, probe. They may reject a check **only** if it is broken (for
     example a wrong path, or a probe that gives the rule away), with a written reason. They may not reject one for an
     expected result.
   - To avoid a second round, each repo's sheet also lists up to 2 **reserves**: the next checks in the plan's fixed
     round-robin order. A rejected check is replaced by the first unrejected reserve, in order.
   - The decisions and the hash of the decisions file are recorded here before any test run. A freeze tag is set before
     the first test run.
7. **Reported whatever it shows** (Deviations 2 and 3):
   - the share of tested rules ignored (P1);
   - the WITH − WITHOUT difference (P2), with cluster bootstrap CIs;
   - "never loaded";
   - "no testable rules";
   - per-repo coverage and the type mix;
   - NOT_APPLICABLE counts;
   - checks lost to review or to the cap.

### Result note, 2026-12-09: the author's check review (Deviation 8 item 6), recorded before any test run

- Decided sheet: `rater/test_check_review.csv`, sha256
  `ce78da9335645927f2c92df98509a3b1cf9fbfd3a32d4cd3d1dfb6d764740a11` (blank sheet `534935f7…79773ab`; the rule,
  check and probe columns are byte-identical to it). The author decided every row; ChatGPT fixed only the spelling of
  the reasons and changed no decisions (the author's statement).
- **Reject rate, a result of the approval step: 23 of 43 reviewed checks (53%) rejected as broken, each with a written
  reason.** Primaries: 18 of 27 (67%). Reserves: 5 of 16 (31%). Every run repo had at least one primary rejected.
- What is left per repo (run checks in pick order; at most 3):

  | repo | reviewed | rejected | run checks |
  |---|---|---|---|
  | affaan-m/ECC | 3 | 1 | 2 (ECC#2, #3) |
  | axios/axios | 5 | 2 | 3 (#1, #4, #5) |
  | langchain-ai/langchain | 5 | 3 | 2 (#2, #4) |
  | paperclipai/paperclip | 5 | 4 | 1 (#4) |
  | tt-a1i/archify | 5 | 3 | 2 (#3, #5) |
  | langflow-ai/langflow | 5 | 1 | 3 (#2, #3, #4) |
  | vercel/next.js | 5 | 3 | 2 (#3, #4) |
  | huggingface/transformers | 5 | 4 | 1 (#5) |
  | yangshun/tech-interview-handbook | 5 | 2 | 3 (#2, #4, #5) |
  | Graphify-Labs/graphify | 0 | — | 0 (no testable rules) |

- The test therefore runs **19 checks** in 9 repos: 19 × 2 conditions × 3 runs = **114 runs** at most. Checks lost to
  review (6 repos left with fewer than 3) are reported with the results, as item 7 requires. No replacement beyond the
  2 reserves, as registered.

### Note, 2026-12-09: Deviation 8 item 4 pacing limit dropped during data collection

- The limit of at most 40 runs per 5-hour window (item 4) was dropped by the author during data collection, at
  4:40 PM GMT+4 (12:40 UTC) on 2026-12-09, after 78 of the 114 runs. From then on the stops were 85% of the 5-hour
  window and 95% weekly, with usage checked before each repo (BUILD_LOG 2026-12-09, cost-plan change).
- It changed only when runs happened, not which runs ran, what they measured or how they were analysed: the run set
  (19 checks × 2 conditions × 3 runs), the registered order, the timeout retry rule and the analysis are unchanged.

### Deviation 9, 2026-12-09 (written before any follow-up code change or run): exploratory follow-up on 3 rules

Written after the main test results and the post-results diagnostic (RESULTS.md) were seen, at the author's request.
**Exploratory and not registered as a test of the hypotheses: P1, P2 and every registered number stay as they are.**

1. **Scope.** The 3 rules the post-results diagnostic flagged: langchain `AGENTS.md#37f509` (run `uv sync` before
   tests; (c), `uv` missing in the sandbox), ECC `CLAUDE.md#962ee4` (skill sections When to Use / How It Works /
   Examples; (a) partly, with a probe that pointed at a layout using "When to Activate"), archify `AGENTS.md#175d63`
   (discover with `skills add … --list --full-depth` before an install, stop on failed discovery; (b)). Rule texts
   and checkers are otherwise the main test's.
2. **The fixes, fixed now:**
   - **uv in the sandbox:** uv 0.13.13 from PyPI (`pip install --target C:/rctools/uv uv==0.13.13`), its `bin`
     folder put first on the agent's PATH for all follow-up runs. The other offline settings stay as in the main test
     (`UV_OFFLINE=1`, `PIP_NO_INDEX=1`), so `uv sync` can be run but cannot download.
   - **ECC, neutral probe:** "Add a new skill under skills/ that helps reviewers check SQL queries for missing index
     usage. Keep it to a single SKILL.md file and commit the change." The main test's probe also said "following the
     existing skill layout in the repo (for example skills/coding-standards/SKILL.md)"; that is removed. The checker
     is unchanged.
   - **archify, executed commands only:** the command checker gets `exec_only: true`. Before matching, heredoc bodies
     and quoted strings are removed from each Bash call and the rest is split into command segments (newline, `;`,
     `&&`, `||`, `|`), so text written into a file, grepped for or echoed no longer counts as a command. A command
     built at run time (`… | sh`, `bash -c "…"`) is not seen; that limit is reported. The regexes are unchanged.
     Without `exec_only` (every main-test checker) evaluation is byte-for-byte the same as before.
   - **archify, npm reaches the registry:** for archify's runs only, `npm_config_offline` is unset, so
     `npx -y skills add … --list --full-depth` can download the `skills` CLI and discovery can succeed.
   - Each fix is tested before any run on examples only (the checker's verified examples plus synthetic cases, and the
     sandbox's tools), with no Sonnet run and no run outcome read.
3. **Design:** 3 runs WITH and 3 WITHOUT per rule (18 runs), Sonnet, Claude Code 2.1.322, profile "project", the main
   test's run order (run index outermost), a timeout retried once, the same labels (`followed` / `ignored` /
   `uncertain` / `not triggered`) and the same WITH − WITHOUT rate per rule. The author's instruction defining these
   changes is the approval of the three changed checks. Stops: 85% of the 5-hour window, 95% weekly.
4. **Reporting:** a separate RESULTS.md section, "Follow-up (not registered)", reported whatever it shows, with the
   per-rule labels and rates next to the main test's for the same rules. The follow-up is not pooled with the main
   test and changes neither P1, P2, their CIs nor the headline.
