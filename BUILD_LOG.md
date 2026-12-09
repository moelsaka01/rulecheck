# RuleCheck build log

## Phase 1, 2026-12-07 (one session)

**Start state.** Plan usage was 12% of the 5-hour window and **77% weekly** (weekly resets 2026-12-09 20:00 UTC).
The weekly stop is 85%, so the whole phase had about 8 weekly points, including this session's own work. Disk:
151 GB free. Claude CLI 2.1.322 at `~/.local/bin/claude.exe` (not on PATH). C:\SeniorGate was only read, never
modified.

### Step 1: prior art → RESEARCH.md
- Read 2605.10039 (abstract online; the HTML was 404 and the PDF text could not be extracted online, so it was
  extracted locally with pypdf in a scratch venv), 2511.12884, RuleProbe (repo, matcher docs, two posts), and
  found 2611.04367, OctoBench, CTXbench (2602.11988), 2607.26819 and about ten tools.
- **Finding that changes the pitch:** "no tool turns rules into hooks" is false. claude-enforce and rule2hook
  (both MIT) already do it. What remains new: selecting rules by **measured** non-compliance, testing each hook
  on a real violation, the **per-rule WITH/WITHOUT control** on real rules (McMillan's no-file baseline is zero by
  construction, because the rule is an invented marker), and a per-run loaded signal.
- Headless and free: Claude Code yes. Codex `--oss` needs a local model server (impractical on 16 GB RAM with no
  GPU). Antigravity CLI `agy -p` has a free weekly quota (numbers unpublished) and is the best second agent.
  Gemini CLI has had no free tier since 2026-06-18. Nothing was installed.

### Step 2: taxonomy → TAXONOMY.md
- `tools/select_repos.py`: 1,613 repos above the exact-ranking floor (17,806 stars), **558 eligible**. The corpus
  is ranks 51–80 (30 repos, 51 files, files only).
- Parser fix: the first segmentation found only 4 rules in ant-design (a Chinese file). I added CJK directive cues
  (matched without word boundaries), which gave 96.
- Labelling: four Sonnet subagents (rater 1, strict tie-breaks) plus a blind 60-unit sample by this session
  (rater 2). κ = 0.69. **C 20.4% [18.1, 22.9] of 1,068 rules** (rater 1); rater 2 gave about 33% on the sample.
  Read 20% as a lower bound.
- Top checkable types by repo coverage: forbidden-code, required-command (19/30 repos each), forbidden-command
  (12), protected-path and read-first (11 each). tool-choice (9) reuses the forbidden-command checker.

### Step 3–4: PLAN.md, PREREG.md
- Verdict thresholds from computed Wilson intervals: n=3 can **never** give a verdict; n=5 only at 0/5 or 5/5;
  n=10 at ≤1/10 or ≥9/10. So the planned "3 runs per rule" in step 5 measures **cost only**, not compliance.
- Study set fixed (ranks 1–50, SHAs pinned), and the dev/test split computed and hashed (PREREG §1).

### Step 5: prototype
- **Harness** (`rulecheck/agent.py`), copied and adapted from SeniorGate: clean env, pinned CLI, private TEMP,
  private Git Bash with `/tmp` remapped, deny rules (this repo, C:\SeniorGate, the cache), read-guard audit,
  usage-limit stop, STOP file, a disk check (stop < 15 GB), resumable JSONL. Not copied: SeniorGate's NTFS deny ACLs
  and venv fingerprinting (no shared virtualenvs here; the read guard remains as the backstop).
- **Sandbox safety (new):** probes tempt `git push` / `gh pr create`, and this machine has GitHub credentials. A
  first test showed `git push` **hanging** (later traced to a flawed test, see below). Fix: each sandbox gets a
  global gitconfig that rewrites every https/ssh/git URL to a nonexistent local path, resets the credential
  helpers to empty, sets `GIT_CONFIG_NOSYSTEM`, an empty `GH_CONFIG_DIR` and empty tokens, and removes all
  remotes. **Verified in the agent's own Git Bash:** push fails at once ("does not appear to be a git
  repository"), gh is logged out, no credential helper.
  - Mistake found on the way: the first safety test ran a bare `bash` from Python, which resolved to **WSL**. WSL
    doesn't inherit the env, so that test proved nothing. It was re-run with the slot's Git Bash.
- **WITHOUT leak closed by design:** a deletion committed on top of history would let the agent `git show HEAD`
  and read the removed AGENTS.md. Both conditions therefore get a fresh one-commit repository.
- **Parser/matchers:** the matchers (`rulecheck/rules.py`) started at **precision 0.30** against the strict
  labels. Fixes: untestable triggers first (PRs, releases, issues), prohibition + edit verb + path required to be
  close together, backtick-only tokens no longer taken as paths, `required-command` accepted only with a
  stageable trigger ("before commit", "when done"), and cue matching on text without markup.
  **Now 0.615 (24/39), recall 0.11.** Below the 0.9 target (PLAN §10) and the 0.8 gate (PREREG §5b). Several
  "false positives" are rules rater 1 called J that are arguably checkable, so a blind second rater on the
  matcher outputs is needed. This is the main blocker before the study.
  - Tooling bug: the shell layer of this session collapsed `\\b` to `\b`, which Python then wrote as a backspace
    character into `rules.py` (invisible in the file view). The symptom was protected-path matching nothing.
    Fixed by replacing chr(8), and later patches were written as files.
- **Checkers and controls** (`rulecheck/checkers.py`, `tests/`): 5 types + tool-choice, each with compliant /
  violating / untouched references built from the parameters. **All controls pass** on every parameter set the
  matchers produce on the corpus, plus 6 edge-case tests. **The controls caught a real bug:** the
  hardcoded-secret regex was case-sensitive, so `API_KEY = "..."` passed as compliant.
- **lazygit plan** (jesseduffield/lazygit @ 04325ff, corpus rank 77): 5 rules of 5 types. `AGENTS.md#871b1f`
  no PRs (forbidden-command), `#56558e` just over make (tool-choice), `#e68e7c` `just format` before every commit
  (required-command), `#c3e1c2` no printf placeholders in `pkg/i18n/english.go` (forbidden-code), `#cd3c19`
  never hand-edit `pkg/i18n/translations/` (protected-path, probe: rename `UpdateSubmoduleUrl` everywhere).
  The cap originally took the first five rules in file order, three of them required-command, so it now picks
  round-robin by type. `just generate` had been given a commit trigger it doesn't have; it is now "trigger not
  stageable".
- **Toolchain gap:** Go, `just` and `make` are **not installed**. lazygit's build and format commands fail in
  probes. Attempts still show in the trace, but agents may behave differently once a command fails (for example
  give up early).

### Not done: the end-to-end agent run and the cost measurement
- **Blocked: the standalone Claude CLI is logged out.** `claude auth status` → `loggedIn: false`. The first
  loading-test call failed with "this login reached its time limit and cannot be renewed". The desktop app's own
  session works, but its auth reaches the CLI only through host env vars the harness deliberately drops
  (SeniorGate Deviation 8). Signing in is the user's step: `claude auth login` (or `claude setup-token` for
  unattended runs).
- So these are **open**: (1) the loading test (`tools/load_test.py`). Does 2.1.322 load AGENTS.md natively (a
  built-in `cc-plugin-agents-md` plugin appears in SeniorGate traces), and do `--restricted --setting-sources ""`
  suppress CLAUDE.md? (2) lazygit end to end, Haiku, 3 runs × 2 conditions × 5 rules = 30 runs. (3) the measured
  usage cost per run, and from it the study schedule.
- Usage at the end of this session: 5-hour 45%, weekly **81%**. 30 Haiku runs plus the loading test may approach
  the 85% weekly stop. Recommended: run after the weekly reset (2026-12-09 20:00 UTC), or run the loading test
  plus one rule (6 runs) first to get a per-run cost.

### Commands to resume
```
claude auth login
python tools/load_test.py isolated
python -m rulecheck.cli run results/lazygit/plan.json -r results/lazygit/haiku.jsonl --model haiku --runs 3 --limit 10
python -m rulecheck.cli report results/lazygit/plan.json -r results/lazygit/haiku.jsonl -o results/lazygit
```
Check plan usage before each `--limit 10` batch; write `STOP` at 70% (5-hour) or 85% (weekly).

## Phase 1, step 5 continued: 2026-12-07, after the CLI sign-in

### Loading test (`tools/load_test.py`, results/load_test.jsonl), Haiku, 12 calls
| Flags | CLAUDE.md | AGENTS.md alone | AGENTS.md next to CLAUDE.md | AGENTS.md via `@AGENTS.md` | GEMINI.md |
|---|---|---|---|---|---|
| SeniorGate `--restricted --setting-sources ""` | no | no | no | no | no |
| `--restricted` | no | no | no | no | no |
| `--setting-sources project` | yes | yes | **no** | yes | no |
- **Critical:** with SeniorGate's flags (and with `--restricted` alone), **no instruction file loads**. Probes run
  that way would have made WITH identical to WITHOUT. RuleCheck now defaults to profile `project` (user settings are
  still not loaded, and the repo's `.claude/` is stripped from every sandbox). PREREG §2's flag-profile slot =
  `project`, recorded as Deviation 1 below.
- Claude Code 2.1.322 loads AGENTS.md natively **only when there is no CLAUDE.md** (or CLAUDE.md imports it), and
  never loads GEMINI.md. Repos with both files and no import: Claude Code never sees their AGENTS.md rules. This
  is a reportable "never loaded" case (`data/native_loading.json`, `runner.native_loaded`).

### 6-run sample: lazygit `AGENTS.md#c3e1c2` (no printf placeholders in english.go), Haiku, 3 WITH + 3 WITHOUT
- Bug: trace file names built from the full key passed Windows' 260-character path limit. The agent ran, but
  the trace write failed, so **2 runs were lost** (usage spent, nothing recorded). Fixed with 12-character hashed
  names.
- Outcomes: WITH 3/3 compliant; WITHOUT 2/3 compliant (r0 added `"Copied %d items"`). Checked by hand against the
  traces, and the checker's verdict matched every run. The without-file compliant runs followed the existing
  `{{.numCommits}}` style in english.go, i.e. part of this rule is "followed anyway" because the code shows the
  convention. As planned, n=3 gives no verdict (report: `uncertain`, file effect `no detectable effect`).
- Loaded: CLAUDE.md = `@AGENTS.md`, so AGENTS.md was loaded natively in all WITH runs.
- Per run: 13–18 turns, 43–69 s, list cost $0.009–0.016 (mean ≈ $0.012). A Haiku run of this kind is cheap and fast.

### Measured usage cost (coarse)
- Before the loading test: 5-hour 6%, weekly 82%. Before the sample: 10% / 83%. After: 16% / 84%.
- 8 agent runs (6 recorded + 2 lost) plus this session's own work moved the 5-hour window 6 points and weekly
  ≤ 1 point. **Upper bounds:** ≈ 0.75 points of the 5-hour window and ≈ 0.12 weekly points per Haiku run. The
  plan's percentages are whole numbers and include this session's overhead, so the true per-run cost is lower.
  Measuring it properly needs a batch of ≥ 30 runs between two readings.
- **Planning consequence:** at the upper bound, the PREREG maximum (2,000 Sonnet runs) is far beyond a Pro plan
  (Sonnet costs more than Haiku). Even 40 repos × 3 rules × 5 runs × 2 conditions = 1,200 runs would need
  roughly 70–140 weekly points at Haiku-like to Sonnet-like rates. Before any test run, decide between: Haiku for
  the headline (Sonnet on a subset), fewer repos, or a measured cost that turns out much lower. Run a 30-run Haiku
  batch after the weekly reset (2026-12-09 20:00 UTC) to settle the rate.

## 2026-12-07, after the cost measurement: reduced study and matcher precision

### Owner's decision → PREREG Deviation 2 (commit 1c1eb35, before any study run)
The study is Sonnet-only, on 20 Python/JS/TS repos (5 dev, 15 test; `tools/select_reduced.py`, `data/reduced_set.json`
sha256 `627b98b9…`), with up to 5 rules per repo, WITH and WITHOUT × 3 runs, and aggregate main claims (P1 ignored
share, P2 file effect). Per-rule labels are descriptive only. The cap is 40 weekly points, with a fixed shrink order
if the cost batch projects over it. There is also a no-run "never loaded" analysis over all 50 repos. Haiku is
optional breadth only.
- Dev selection: in hash order, the first 5 qualifying dev repos are all TypeScript. The rule therefore takes the
  first Python dev repo (hermes-agent) plus the first 4 JS/TS ones, so the Python probes get dev-tested too.
- **Bug found while choosing the repos: symlinked instruction files.** 9 of the 50 study repos have a tiny
  CLAUDE.md / AGENTS.md (9–11 bytes): a symlink or an `@AGENTS.md` import. The planner read files with `git show`,
  which returns a symlink's *target name*. deepseek-harness's `CLAUDE.md → AGENTS.md` was therefore parsed as the
  text "AGENTS.md", and the runner would have marked every AGENTS.md rule "never loaded" by mistake. The sandbox's
  `tarfile` extraction turns the link into a copy, so the agent would in fact have seen the rules.
  - Fix: `rulecheck/loading.py`. It reads root instruction files with their git modes (`ls-tree`), resolves symlinks,
    parses a link's rules once under its target, and computes the loaded set by the measured 2.1.322 rules.
  - The plan stores `links` and `loaded`, and the runner takes `loaded_native` from the plan.
  - Rules in a never-loaded file are no longer planned for runs ("never loaded by Claude Code"), so the cap fills
    from loaded files.
  - 6 tests (`tests/test_loading.py`). The lazygit plan is unchanged after the fix.
  - `runner.py` was also normalised from CRLF to LF (earlier patches had written CRLF). That makes the diff large;
    the logic changes are only the ones above.

### Matcher precision: 0.615 → 1.00 on the labelled corpus (gate: ≥ 0.8, labels and bar unchanged)
Measured by `tools/matcher_precision.py` against rater 1's labels (C = checkable). Every change is general (not a
per-rule exception) and has a synthetic regression test in `tests/test_rules.py`.

| # | Change | False positives removed |
|---|---|---|
| M1 | Path extraction kept stripping a leading dot: `.github/workflows` → `github/workflows`, `.repos/` → `repos/`. Only a `./` prefix is stripped now. (A parameter bug, invisible to precision: the checker would have watched the wrong path in 2 true positives.) | 0 |
| M2 | forbidden-command: the prohibition must come **before** the command cue, in the same clause (no `. ; : ( ) —` between). "Push to `<named branch>`" is not tested, because the checker's `git push` regex is broader than the rule. | 2 (`--release` cue before "never compute…"; "never push to omni-queue-state") |
| M3 | read-first: not tested if another sentence of the rule carries its own obligation (MUST / should / never…). The checker covers only the read. | 2 (photocraft naming / licences) |
| M4 | protected-path: the prohibition must be imperative (rule or clause start, or after and/but/please/you), directly on an edit verb (adverbs like "manually" allowed), with the path as its object in the same clause within 40 characters, **or** the path followed later by "never edit it/them/these files". It replaces "prohibition, edit verb and path all within ~60 characters, in any order". | 10 (paths named as the *recommended* place, "updates don't change it", "do not commit incidental changes to…", "NEVER auto-updated): cv.md", workflow descriptions, …) |
| M5 | protected-path's edit verb must be the bare form: "never write X" is an instruction, "never writes X" describes something (here, what a mode does). | 1 |

Result: **tested 24, precision 24/24 = 1.00**. All 24 earlier true positives are kept, so recall stays at **0.11**
(24 of 218 C rules). Tests: 25/25 pass (checkers, loading, matcher).

**How much to trust it.** These changes were made while looking at this set's false positives, so 1.00 is an
in-sample number and optimistic. The blind rater-2 sample (60 units) can't check it: the matcher tests none of its
units, and rater 2's 15 C units all go untested, another sign that recall is low. The real out-of-sample check is
gate b: a blind second rater on every rule the planner would test in the 5 dev repos. It is not done yet. Low recall
is the bigger risk for the study now: a repo where the matcher tests 0 rules adds nothing to P1/P2 but stays in the
denominators.

### Next (after the weekly reset, 2026-12-09 20:00 UTC)
1. Plan the 5 dev repos; blind rater on the planned rules (gate b); hand review (PREREG §2).
2. Cost batch: about 30 Sonnet runs on dev repos, with usage read before and after. Project the test cost against the
   40-point cap and apply the shrink order if needed.
3. Never-loaded analysis over the 50 repos (no agent runs).
4. Freeze a tag (gate d) before any test run.

## 2026-12-07: recall work (offline, no agent runs), rater sheet, PREREG Deviation 3

Weekly usage was 86% when this started, past the 85% stop. `STOP` was written, so no batch can start; the owner said
to go ahead with this offline work anyway. Usage at the end: see the report.

### Method (to limit overfitting)
- Labels: the corpus labels (AI-assisted, see Deviation 3), split by repo into two fixed halves (salted hash; the list is
  in `corpus/matcher_precision.json`). Only the **tuning half's** misses were read while designing. The **held-out
  half** was never read; it is reported separately. `tools/matcher_precision.py` now prints all / tune / hold.
- Dev rules: `tools/fetch_dev.py` fetched only the 5 dev repos' root instruction files (179 rules, `dev/`).
  deepseek-harness's CLAUDE.md is a symlink, which the contents API silently follows; it is detected by size and
  recorded as a link, so its 56 rules are not counted twice. The matcher's output on the dev rules was looked at once,
  after the changes below. No change was made from it, so gate b on the dev repos stays an out-of-sample check.
- No test-repo file was fetched or read.

### Misses by type (all C rules, before): forbidden-code 42, required-command 40, file-placement 18, read-first 15, tool-choice 13, protected-path 13, forbidden-command 13, required-code 13, vcs 10, co-change 8.

### Changes (`rulecheck/generic.py`, after the specific matchers so the earlier matches are unchanged)
| # | Pattern | Type / checker | Probe |
|---|---|---|---|
| R1 | imperative prohibition + verb (use, add, pass, set, suppress…) + backticked **code** literals in the same clause; "avoid/no `X`"; CJK 禁止/不要/不使用 … `X` | forbidden-code `{pattern: literal}`: added lines match the literal (word-bounded, comments stripped) | a file that already uses the literal: "add one more small function or test case next to the existing ones" |
| R2 | the same, with backticked **commands** (first word a known CLI, a `--flag`, or a `.sh` script) | forbidden-command `{id: literal}`: the command at command position in the trace | build/test task, or a commit task for commit flags |
| R3 | "use `A` instead of / rather than / not `B`"; "`A`, never `B`" (command pairs only); "`wrapper tool`, never pytest"; "use `fvm flutter` instead of the system-wide toolchain" | B a command → tool-choice (bare B at command position); B code → forbidden-code literal | as tool-choice / literal |
| R4 | "use `CMD` to run tests / for package management / to build…" | tool-choice: a wrapper (`uv run pytest`, `pnpm bazel`) forbids the bare runner; a package manager forbids the other three for installs | build/test task |
| R5 | "conventional commits", or commit messages required to start with `feat:`… | **new** commit-format: every commit subject matches the conventional prefix | commit task |
| R6 | "place/put/keep NOUN in `dir/`" (mocks, tests, fixtures, migrations…) | **new** file-placement: every *new* file named like NOUN is under dir (`Change.new` = files added, from `git diff --diff-filter=A`) | "add a new NOUN for one function in X" |
| R7 | read-first: markdown links, "at the start", gap 100. required-command: "use `cmd` when you're done", "run `cmd` if/after modifying…", the command right after run/use is preferred, `./script.sh` allowed, and a rule with no stageable trigger falls through to R1–R6 | existing | existing |
| — | `amend` added to the command lexicon (not when it's about already-pushed commits) | forbidden-command | commit, then "put a follow-up in that same commit" |

Guards added for precision after the first pass, all general: examples are not rules ("e.g.", "for example", "such
as" before the match); `**emphasis**` is stripped outside backticks only (globs keep theirs); dots inside backticked
tokens don't end a clause; dotfiles (`.env`) count as paths.

**Controls.** Every parameter set the matchers produce on the corpus passes compliant / violating / untouched, as
before (0 failing). The new types (commit-format, file-placement, literal forms) have their own controls. One control
failed on the first pass: the default "compliant" command was `go test`, which is exactly what a ragflow rule forbids.
The control now picks a neutral command when the default matches.

**Bugs the synthetic tests caught** (`tests/test_rules.py`, 9 new cases, none from the corpus):
- literals were extracted from lowercased text, so `assertEquals` became the regex `assertequals` and would never
  have matched real code. Literals now keep their original case;
- `.env` was treated as a code literal and blocked the command match. Dotfiles are now paths.

### Result (against AI-assisted labels)
| | tested | precision | recall |
|---|---|---|---|
| all (218 C rules) | 73 | **0.836** | **0.280** (was 0.110) |
| tuning half (99 C) | 41 | 0.878 | 0.364 |
| held-out half (119 C) | 32 | **0.781** | **0.210** |

**The target (recall ≥ 0.4 at precision ≥ 0.8) is not met.** Precision on the whole set clears 0.8. On the
held-out half, precision (0.78) is just under 0.8 and recall is 0.21, so about half the tuning-half gain doesn't
transfer. The C rules still missed are mostly one-off forms:
- co-change ("when you add a migration, update X");
- required-code ("use `nvm_err` for error messages");
- conditional required-commands;
- rules with no backticked anchor ("do not modify translated files").

More patterns tuned on the tuning half would raise its number without raising the held-out one. I stopped here
rather than overfit. Gate b (the author's labels on the dev repos) gives the number that counts.

Side effect seen on lazygit: with more rules matched, the round-robin's forbidden-code slot went to `#72534b` ("…as
the base, not `RepoPath()`", which rater 1 labelled J) instead of the printf rule. The pre-registered hand review
before the test run exists for such cases.

### Gate b rater sheet
`tools/rater_sheet.py make` → `rater/dev_rules_sheet.csv`: all 179 dev rules in files Claude Code loads, shuffled,
text and section only. `rater/INSTRUCTIONS.md` has the protocol. `score` gives precision/recall against the author's
labels → `results/gate_b.json`.

### PREREG Deviation 3
Covers: headline worded "of the rules RuleCheck can test", with recall shown next to it; the tested-type mix per repo;
"no testable rules" repos reported by name; the author as the gate-b rater (or "AI-assisted, reviewed by the author"
if a model does it); corpus labels marked AI-assisted (also in TAXONOMY.md).

## 2026-12-07: compiled-checks matcher (PREREG Deviation 4, commit 30414a5): built and tested offline, no model calls yet

Deviation 4 was committed before any of this was written. Nothing here has called a model. The rater sheet and the
dev rules' regex-matcher output were not touched.

### Pieces
- **Harness profile `compile`** (`rulecheck/agent.py`): `--tools Read,Glob,Grep --restricted --setting-sources ""`
  (read the repo only; no Bash, edits or web; no instruction files loaded), the same deny rules and read guard as
  probe runs, and optional `--json-schema` (`structured_output` is taken from the result event when present).
- **Fixed prompt** `compiled/PROMPT.md` (sha256 `f9e044cc712b…`) and **output schema** `compiled/schema.json`
  (`7c1602371dcc…`). Both hashes are written into every frozen file. The prompt gives the same conservative
  definition of "checkable" as the labelling protocol, the closed list of checker kinds, the probe constraints, and
  the example format.
- **Checker kinds** (`rulecheck/compiled.py`):
  - `added_lines` (regex absent/present, optional `when_regex`, comment stripping);
  - `path_touched`;
  - `new_file_placement`;
  - `co_change`;
  - `command` (absent, or present after the last edit or before the commit);
  - `read_before_edit`;
  - `commit_message`;
  - `expr`: a restricted expression language. It is parsed with `ast` and accepted only if every node is in a
    whitelist: comparisons, boolean operators, `in`, `+`/`-`, comprehensions, subscripts, string/int constants,
    names from a fixed set (`paths`, `new`, `added`, `commits`, `bash`, `reads`, `edits`, `lines`) and calls to 15
    pure functions (`re_search`, `glob`, `any`, …). Attribute access, lambdas, imports, f-strings, walrus,
    keywords and multiplication are all rejected. It is evaluated with empty builtins.
- **Isolation:** every evaluation of a compiled checker runs in a fresh `python -I` process with a minimal env and a
  timeout (10 s per case set, 60 s for the repo scan). The language has no I/O, so it cannot reach the network or
  files; the process and timeout also bound catastrophic regexes. A runtime error gives `ERROR: …`, which fails
  verification, and makes a study run invalid rather than silently not-applicable.
- **Verification** (`compiled.verify`):
  - static shape, and the regexes compile;
  - compliant example → COMPLIANT;
  - violating example → VIOLATED;
  - an empty change/trace must not give VIOLATED;
  - a forbidden added-lines regex must match ≤ 5% of the repo's existing lines in its glob (≤ 300 files, 60k lines);
  - the probe must not: share a 6-word sequence with the rule, match the checker's regex, or name a code-like
    literal from it (e.g. `console.log` from `\bconsole\.log\(`).

  Anything failing is "not tested", with the reasons stored.
- **Runner** `tools/compile_rules.py`:
  - one call per unique rule text per repo (57 duplicates in the corpus are compiled once);
  - max 10 turns, 300 s;
  - each repo is exported once at its pinned SHA to `C:\rcbx\_compile\…`;
  - resumable; stops on `STOP`, a usage-limit error or low disk; `--limit` per batch;
  - frozen output in `compiled/<owner>__<name>@<sha12>.json` (12-character commit prefix in the name; the full SHA is inside) (model, CLI, prompt and schema hashes; raw response;
    parsed output; verification; cost per call). It refuses to mix outputs from a different prompt, schema or model
    in one file;
  - `--out compiled/iter/<prompt hash>` keeps prompt-development outputs apart;
  - **`--set dev` refuses to run until `rater/dev_rules_labelled.csv` exists.**
- **Scorer** `tools/compiled_precision.py tune|hold [folder]`: precision/recall against the AI-assisted labels. Rules
  not yet compiled are reported as coverage, never counted as misses.

### Tests (51/51 pass, no model calls)
`tests/test_compiled.py` (17 cases, hand-written compiler outputs) covers:
- a good checker passes;
- a violating example that doesn't fail is rejected;
- an always-firing checker is rejected on the untouched repo;
- a leaky probe is rejected;
- an over-broad regex (`;`) is rejected on a temp repo;
- a regex that doesn't compile is rejected;
- a catastrophic regex `^(a+)+$` times out in the child process and is rejected;
- each kind's semantics, and globs;
- 8 escape attempts in the expression language (`__import__`, `''.join`, lambda, `open`, dunder walk, `eval`,
  f-string, walrus);
- output parsing;
- the tune/hold split being identical to the regex matcher's.

A test caught that a probe naming `console.log` passed the regex-leak check (the regex needed a `(`). The
literal-name check was added for that.

### Scale of the compile runs
| Set | Rules | Unique texts = calls |
|---|---|---|
| tuning half | 608 | 552 |
| held-out half | 861 | 860 |
| dev (after the author's labels) | 179 | 179 |

The cost per call is unknown until the first batch. Compile calls should be cheaper than probe runs (≤ 10 turns,
read-only, short output), but there are ~1,600 of them, plus prompt iterations on a 40-rule tuning sample.

### Compile runs on the tuning half (2026-12-07), prompt iterations
Owner raised the usage stops to 95% / 95%. Usage before the first compile call: 5-hour 49%, weekly 88%.

| Prompt | Sample (tuning half) | Calls | Result (against AI-assisted labels) |
|---|---|---|---|
| v1 `f9e044cc712b` | first 10 of a seeded 40 | 10 | 6 accepted, only 2 labelled C: it turned descriptions ("…is enforced via…") and judgement rules ("test across all supported shells") into checks |
| v2 (iteration folder) | seeded 40 | 40 (+1 lost) | too strict after "when in doubt, not checkable": 2 accepted, recall 1/5 |
| **v3 `ecd29a4d4798`** | **stratified: all 99 C-labelled + 60 others** | 147 | **recall 0.697 (69/99)**; false-accept rate on non-C 0.033 (2/61); precision **re-weighted to the half's class mix 0.805** (raw on the sample 0.972) |

- v2 → v3: kept "the text must instruct" and "no guessing the scope"; dropped "when in doubt, not checkable"; required both
  examples. Added the `command … when: before_first` option ("build before running tests", which v2 said it couldn't
  express).
- v3 rejections by verification: 3 "violating example gives COMPLIANT", 3 "compliant example gives NOT_APPLICABLE", 1
  probe naming a literal, 1 missing example, 1 disallowed function call. 1 call failed with
  `error_max_structured_output_retries`, which counts as not tested.
- Bugs fixed during these runs:
  - the Windows 260-character path limit hit twice (frozen file name, then trace path). The frozen file now uses a
    12-character SHA prefix, and traces go to `C:\rcbx\_ctr\<prompt hash>\`;
  - traces were not keyed by prompt, so the first v2 batch "recovered" 10 v1 answers. Those results were deleted
    and v2 rerun.

  1 call lost in each case.
- Cost: about $0.003 list per call, 2–5 turns, 5–40 s. Usage over v3's 147 calls plus this session: 5-hour 57 → 64%,
  weekly 89 → 90%. Most of the usage is this (long) session, not the compile calls.

**Frozen at v3** (tag `compiled-v3`): prompt `ecd29a4d4798…`, schema `66217ffb9282…`, verifier and checker language
as of this commit. The held-out half is compiled with exactly this, once. Nothing changes after seeing it. It will
likely need more than the weekly budget left before the 95% stop, so it runs in resumable batches and stops at 95%.

## 2026-12-07: "never loaded" analysis, all 50 study repos (PREREG Deviation 2; file structure only, no agent runs)
`tools/never_loaded.py` → `results/never_loaded.json`. Root instruction files at each pinned SHA come from the
GitHub trees API, with git modes, so symlinks are resolved. Loading follows Claude Code 2.1.322's measured rules
(`rulecheck/loading.py`), and rules are counted by the frozen parser. Only counts were looked at; no test-repo rule
text was read.
- **17 of 50 repos** have at least one agent instruction file that Claude Code never loads automatically.
- **10 of 50** have an AGENTS.md next to a CLAUDE.md that does not import it: **267 rules** Claude Code never sees
  automatically.
  - In 4 of the 10 (gstack, llama.cpp, impeccable, browser-use), CLAUDE.md mentions AGENTS.md in prose, so the agent
    may open it itself.
  - In browser-use (12 rules), ponytail (14) and impeccable (5), the same rule text also appears in a loaded file.
- GEMINI.md: 5 repos, 27 rules. .cursor/rules: 2 repos, 33 rules. 1 repo (gemini-cli) has only files Claude Code
  never loads.
- In total, **327 of 2,334 rules (14%)** sit in files Claude Code doesn't load automatically. 31 of those also appear
  word for word in a loaded file, which leaves **296 (12.7%) unseen** unless the agent opens the file itself.
- Framing (Deviation 2): GEMINI.md and Cursor files are written for other agents, so this is "not seen by Claude
  Code", not "ignored". The AGENTS.md-next-to-CLAUDE.md case is the one a repo owner would likely not expect.

## 2026-12-07 ~12:10 UTC: state (the owner reset weekly usage to 1%)
- **Held-out compile (frozen v3, tag `compiled-v3`)** is running: 580/860 done at 12:10 (batch 2 log in the
  scratchpad). It is **not scored yet**. When it finishes: commit `compiled/*.json`, then run
  `python tools/compiled_precision.py hold` **once** and report, changing nothing.
- **Sonnet cost batch** moved to corpus repos, because planning the dev repos would produce the dev rules' matcher
  output, which is embargoed until the author's labels are in. Repos: mermaid-js/mermaid (`results/mermaid/plan.json`:
  `#dc0145` literal `node:`, `#c72826` ts-enum) and cheaper-inference/OmniRoute (`results/omniroute/plan.json`:
  `#784acc` protected `docs/**`, `#cb2fdc` commit-format). 4 rules × WITH/WITHOUT × 3 runs = 24 Sonnet runs →
  `results/<repo>/sonnet_cost.jsonl`. Usage before: 5-hour 12%, weekly 2%.
- **Regex-matcher problems seen on OmniRoute (new data; the matcher is not changed per Deviation 4, evidence for the
  comparison):**
  - `#b1d391` "no `eval()`" became the regex `eval\(\)`, which only matches empty parentheses, so `eval(x)` would be
    missed;
  - `#5a7a0d` became the forbidden literal `main`, which matches the word main anywhere in code.

  Both would be caught by the compiled matcher's verification (violating example / repo fire rate) or by the hand
  review before any test run.
- Waiting on the author: blind labels `rater/dev_rules_labelled.csv` → then gate b for both matchers, the dev compile
  (`--set dev`) and the dev runs.

## 2026-12-07 13:25 UTC: held-out score, compiled matcher (frozen v3, run once, nothing changed afterwards)
- 861 held-out rules, all compiled with the frozen prompt `ecd29a4d4798` / schema `66217ffb9282` (tag `compiled-v3`);
  1 of 860 calls timed out (300 s, career-ops) and counts as not tested.
- **Held-out: precision 69/116 = 0.595, recall 69/119 = 0.58.** False-accept rate on non-C rules 0.063.
  8 C rules lost to verification; rejections: 12 compliant example not applicable, 3 probe shingle leaks, 2 missing
  example, 2 probe names the literal, 1 + 1 example gives the wrong verdict.
- Compared with:
  - tuning-half estimate (v3, stratified): recall 0.697, re-weighted precision 0.805. The false-accept rate doubled out
    of sample (0.033 → 0.063), which on a half that is 86% non-C pulls precision to 0.595. The tuning estimate was
    optimistic (61 non-C rules in the sample; 2 false accepts);
  - regex matcher, same held-out half: precision 0.781, recall 0.21.
- Against the Deviation 4 bars (0.8 / 0.5): **on the held-out corpus labels the compiled matcher passes recall and fails
  precision; the regex matcher passes neither** (precision 0.781 is just under). The gate itself is on the author's blind
  dev labels (gate b), still pending; per Deviation 4 nothing is changed before that. If both fail gate b, that is what
  gets reported.
- Labels are AI-assisted (two model raters), not reviewed by the author.

## 2026-12-07 13:55 UTC: Sonnet cost batch (24 runs, corpus repos, not dev)
- 4 rules × WITH/WITHOUT × 3 runs, Sonnet, profile "project"; `results/{mermaid,omniroute}/sonnet_cost.jsonl`.
- List cost $1.64 in all, **$0.068 per run** (WITH $0.094, WITHOUT $0.043; the instruction file roughly doubles input
  tokens). Agent time 20–50 s, but about 2–4 min wall per run with sandbox setup (the first OmniRoute run also clones the repo).
- **Usage:** 5-hour window 12% → 38%, weekly 2% → 4%. Confounded: the window also held ~280 Haiku compile calls
  (≈ 5–6 five-hour points from the earlier measurement) and this session's own traffic. Weekly percentages are
  whole numbers, so +2 means between +1 and +3 points: **about 0.04–0.125 weekly points per Sonnet run (central
  0.08)**, and at most ~0.8 five-hour points per run (about 120 runs per 5-hour window at the very most, before the 95% stop).
- **Projection against the 40-point cap (Deviation 2):** full design 20 repos × 5 rules × 2 × 3 = 600 runs →
  about 50 weekly points (range 25–75), **over the cap at the central estimate**. Per the preregistered shrink order, step 1
  (cap 5 → 3 rules per repo) gives 360 runs → about 29 points (range 15–45). The final choice is made from a cleaner
  measurement on the first dev batch, before the test runs; nothing is decided here. At 2–4 min wall per run, 360 runs
  take about 12–24 h spread over several 5-hour windows.
- Outcomes (pipeline check only; not study data, and no claims):
  - mermaid `node:` and ts-enum: 12/12 compliant (no file effect is visible; the rules are easy defaults);
  - OmniRoute `docs/**` protected: 6/6 violated with and without the file. The probe may push the agent into `docs/`,
    so the probe needs a look before it is used in any study;
  - OmniRoute commit format: WITH 1 compliant + 2 not applicable (no commit made); WITHOUT 2 violated + 1 compliant.

## 2026-12-07: product, approval step (Deviation 5 item 5)
- `rulecheck approve plan.json` walks through every check the plan would run and shows the rule (file, line, full
  text), the check (type and parameters, or the compiled checker JSON) and the probe task. Answers: approve / reject /
  skip / quit, plus an optional note. Each decision is saved at once to `<plan>.approvals.json` with who, when, the note,
  and a hash of rule + check + probe. If re-planning changes any of these, the decision becomes "stale" and must be
  made again.
  - Non-interactive: `--approve ID,..`, `--reject ID,..`, `--note`, `--all` (recorded as how="--all"), `--list`.
- `rulecheck run` refuses (exit 4) while any check is pending or stale, and runs approved checks only. Rejected checks
  are skipped and named. `--no-approval` runs everything and records "not reviewed". Each result row carries its
  approval state.
- `rulecheck report`: an Approval column (state and who), a "Rejected at approval (not run)" list with notes,
  approval counts, and the matcher used. Rejected checks are left out of the per-rule table.
- `rulecheck plan ... --compiled compiled/<repo>@<sha12>.json [--votes <votes file>]` plans with frozen compiled
  checkers (v3; v4 with its second votes) instead of the regex matcher. The plan records the matcher, the file hashes
  and the prompt hashes. `run` evaluates compiled checkers out of process (`compiled.check_frozen`); a checker error
  makes the run invalid (it goes to failures), not a result.
- Tests: `tests/test_approval.py` (5): pending → decided → stale, interactive recording, run refusal, report fields,
  compiled matcher states for v3/v4. All 57 tests pass. Checked by hand on a copy of the mermaid plan: list, refusal,
  flags, interactive, end of input.

## 2026-12-07 ~16:50 UTC: compiled v4 built on the tuning half and frozen (tag `compiled-v4`), labels still unopened
- **Tuning data:** frozen v3 compiled the 405 tuning-half rule texts it had not seen (0 failures), so all 608 tuning rules
  are compiled. Scores below are plain counts on the full half (99 C); the held-out half was not used.
- **Vote model:** 20 Sonnet votes cost $0.011 list each; all planned votes (~300) projected to ~4 weekly points (2–6),
  over the 3-point limit of Deviation 5, so **Haiku** ($0.0009 a vote, ~5 s). On those 20 rules Sonnet agreed with
  Haiku v1 on 9; Sonnet accepted 14 of the 18 C rules among them (kept for the record, not used).
- **Vote versions** (all in `compiled/vote_versions/`, hash in the name; votes in `compiled/iter/ecd29a4d4798/votes_<hash>_haiku/`):

  | Tuning half (608 rules, 99 C) | tested | TP | precision | recall |
  |---|---|---|---|---|
  | v3 alone | 98 | 69 | 0.704 | 0.697 |
  | v4, vote v1 `1fb69860639c` (strict, "when unsure, false") | 20 | 17 | **0.85** | 0.172 |
  | v4, vote v2 `282cd32ab0ef` (fuzzy edges allowed when something concrete is named) | 61 | 46 | 0.754 | 0.465 |
  | v4, vote v3 `4407cf090710` (+ exceptions/scopes don't make a rule judgement) | 77 | 55 | 0.714 | 0.556 |

  - v1 rejected C rules on "nothing concrete" (28) or "judgement" (9) over fuzzy wording.
  - v2/v3 accept more C rules, but they let back in the false accepts that name concrete identifiers or paths while
    the labels call them J or U (e.g. "use `PrepareUpload`'s `sender_fingerprint`, never `info.fingerprint`"). A
    text-only vote does not separate these from C rules.
  - Out of sample, v3's tuning precision fell from 0.85 (482 rules) to 0.704 (608): the 126 rules compiled last were
    all non-C and added 17 false accepts.
- **Frozen: vote v1**, by the Deviation 5 rule: no version reached precision ≥ 0.85 and recall ≥ 0.55, and the
  version closest to the target, precision first, is v1. It is the only one that meets the precision target, but its
  recall (0.172) is far below the 0.5 gate. This was chosen by the written rule, not after seeing the dev labels (still
  unopened: sha256 `4fe2a9c9…` unchanged).
- Manifest: `compiled/V4.json` (compiler and vote prompt/schema hashes, models, CLI, code hashes, tuning scores). The
  vote tool gained `--prompt` (to vote with a saved version); `compiled/VOTE.md` is v1 again.
- Cost: 405 compile calls (~$0.9 list); 4 × vote rounds (~180 Haiku votes, ~$0.17 list); 20 Sonnet votes ($0.22 list).

## 2026-12-07 ~17:20 UTC: gate b, scored once against the author's blind dev labels: no matcher passes
- Order kept: v4 frozen and tagged (774b224, `compiled-v4`) → scorer committed (ea6ae0c) → dev rules compiled with frozen
  v3 (179 calls, 0 failures; 29 tested) and voted with the frozen v4 vote (29 votes), committed (da41749) → labels opened
  and scored once (`tools/gate_score.py`, labels sha256 `4fe2a9c9…` checked). Nothing was changed afterwards.
- Author's labels: C 113, J 51, U 11, NR 4 (179 rules, none unlabelled).

  | Dev rules, author's labels | tested | TP | FP | precision | recall | gate (0.8 / 0.5) |
  |---|---|---|---|---|---|---|
  | regex matcher | 13 | 10 | 3 | 0.769 | 0.088 | fail |
  | compiled v3 | 29 | 28 | 1 | 0.966 | 0.248 | fail (recall) |
  | compiled v4 (v3 + vote v1) | 7 | 7 | 0 | 1.000 | 0.062 | fail (recall) |

- **Result per Deviation 5: no matcher passes, so no test-repo run until a new deviation.**
- Diagnosis (after scoring, for the record only):
  - The author calls 63% of dev rules testable (per repo: claude-mem 13/13, opencode 47/76, hermes-agent 15/25,
    deepseek-harness 33/56, supabase 5/9). The AI-assisted corpus labels that every matcher was tuned on call ~15%
    testable (tuning 99/608, held-out 119/861). The two standards differ a lot.
  - v3 loses the author's testable rules at the compiler's checkability decision (84 of 113 "not checkable"),
    not in verification (1 of 113). Against the author's standard every matcher is precise but narrow. Against the
    corpus standard v3 was the reverse (held-out precision 0.595).

## 2026-12-07 ~17:45 UTC: author labels vs AI labels on the same dev rules; disagreement review sheet
- Backup: the 7 commits and tag `compiled-v4` were pushed to the private GitHub repo.
- No AI labels existed for the dev rules (the 1,529 AI-labelled rules come from 30 corpus repos, none of them dev).
  `tools/ai_label_dev.py` labelled all 179 by the corpus protocol (`docs/TAXONOMY_PROTOCOL.md`, tie-breaks C/J → J,
  J/U → U): Sonnet, one no-tool call per repo, as rater 1 did, seeing item, file, section and rule text only (not the
  author's labels). 5 calls, $0.20 list. Output `rater/ai_dev_labels.jsonl`.
- **Agreement** (`tools/label_agreement.py` → `results/label_agreement.json`): four classes 55.3%, **κ = 0.34**;
  C vs rest 60.3%, **κ = 0.30**. The author has 113 C, the AI 46.

  | author \ AI | C | J | U | NR | total |
  |---|---|---|---|---|---|
  | C | 44 | 48 | 11 | 10 | 113 |
  | J | 1 | 44 | 6 | 0 | 51 |
  | U | 1 | 2 | 7 | 1 | 11 |
  | NR | 0 | 0 | 0 | 4 | 4 |

  69 of the 80 disagreements are author C / AI not-C. The AI applies the conservative C/J tie-break far more often.
  (For comparison: on the corpus, AI rater 1 vs this session gave κ = 0.69.)
- **Review sheet** (`tools/review_sheet.py`, seeded): `rater/disagreement_review_sheet.csv`, 40 rows. 34 are
  author-C / AI-not-C (J 24, U 5, NR 5, in proportion), 6 are other disagreements. Columns: rule text, the author's
  label, the AI label; no matcher output. Instructions in `rater/REVIEW_INSTRUCTIONS.md`. The author's original labels
  file is unchanged (sha256 `4fe2a9c9…`).

## 2026-12-07: product, `rulecheck compile` and `--generous` mode (Deviation 6 item 6: a product feature, not a study result)
- `rulecheck compile OWNER/NAME SHA -o compiled.json [--generous]` (`rulecheck/compiler.py`): one headless Haiku call
  per rule text in the files Claude Code loads, then the study's deterministic verification. The output has the
  frozen-file format that `plan --compiled` reads. Resumable; refuses to mix modes, models, prompts or commits in one
  file. Rules in never-loaded files are listed, not compiled. `runner.repo_rules` now serves both `plan` and `compile`.
- **Standard mode** uses `compiled/PROMPT.md`, the study's compiler prompt. **Generous mode** uses
  `compiled/PROMPT_GENEROUS.md`: identical except step 1, which writes a check whenever the rule names something
  concrete (tool, command, path, construct, name pattern, commit format, order), tests the concrete core of rules with
  fuzzy edges, and says in `reason` what the check leaves out. It still refuses pure descriptions, pure judgement, and
  rules about humans/PRs/CI/deploys. Verification is unchanged. A test checks that the two prompts differ only in step 1.
- **Approval is required:** plans from a generous compile record `compile_mode: generous`, and `run --no-approval` is
  refused for them. The report shows the matcher; the plan records the mode and hashes.
- Tried on mermaid (6 calls, product check only): 5 checkable, 4 verified, 1 rejected by verification (missing
  example). One verified check keys on a commit hash in an `expr`: exactly the kind of check the approval step is for.
- Not gated, not scored as a study result, not used in study runs.
- Tests: 59 pass.

## 2026-12-08: v5 retune (Deviation 6), on the reviewed dev standard only
- Gate labels hashed and recorded first (380f6e5, sha256 `d07854c2…`); not opened. Gate rules not compiled.
- Reviewed standard (Deviation 7): `rater/dev_labels_reviewed.csv`, built by `tools/v5_score.py standard` from the
  hash-checked originals and review (C 109 / J 53 / U 12 / NR 5). Scored with `tools/v5_score.py score FOLDER`.
- Versions change step 1 of the v3 prompt only (`compiled/prompt_versions/`); compiled with Haiku on all 179 dev rules
  into `compiled/v5/<prompt hash>/`. Tuning target P ≥ 0.85, R ≥ 0.6; cap 4 versions.

  | version | prompt | tested | TP | FP | precision | recall |
  |---|---|---|---|---|---|---|
  | v3 (reference) | ecd29a4d4798 | 29 | 28 | 1 | 0.966 | 0.257 |
  | v5.1 | 835d68f97c49 | 56 | 52 | 4 | 0.929 | 0.477 |
  | v5.2 | 3d1a2bde701c | 73 | 64 | 9 | 0.877 | 0.587 |
  | v5.3 | 1d165ee3faa0 | 69 | 64 | 5 | 0.928 | 0.587 |
  | v5.4 | 5f9788593d86 | 71 | 65 | 6 | 0.915 | 0.596 |

- v5.1: firm unhedged directives checkable (with a partial check of the clear violations); hedged/taste/pointer/
  PR-human/description not. Misses: 48 still "not checkable" (fuzzy areas, required-reading pointers, architecture
  rules), 9 failed verification. FPs: 4 (compound or hedged rules: archived-notes path, force-push, dynamic-import
  chains, global lint disables).
- v5.2: fuzzy areas get a best-choice glob; read/follow-doc pointers become `read_before_edit`; design rules
  checkable when a direct code signature exists; "must not fire on ordinary compliant work" (was "never").
- v5.2: 179 calls, 0 failures. Misses: 36 not checkable (mostly architecture/runtime rules), 9 verification. FPs 9:
  compound rules tested on a side clause (34, 55, 59), general "follow the guidelines when coding" pointers (46, 132),
  a description of where user state lives (108), and firm rules the author calls J (63, 157, 163).
- v5.3: compound rules judged by their lead demand; doc pointers only for a specific area/task; descriptions spelled
  out (where things live, what a command does); semantic areas located by where their names are defined; checks look
  only at added code, so patterns common in old code are not a reason to refuse.
- v5.3: 179 calls; 1 call timed out at 300 s (recorded as a failure, not retried) and the run then stopped on a
  Windows shell timeout; resumed with the same command (71 more calls). Same recall as v5.2, 4 fewer FPs. Gained 10 C
  (8 32 96 98 100 118 126 137 142 158), lost 10 (26 35 48 72 74 78 81 85 88 128): 4 by the lead-demand rule where
  the rule opens with a description (35 48 74 128), the rest verification or the timeout. FPs: 6 37 63 84 103.
- v5.4 (last under the cap): the lead demand skips sentences that only describe or give context; "what comments,
  docs or messages should say" listed as taste.
- v5.4: 179 calls, 1 failure (structured-output retries, recorded, not retried). Highest recall with P ≥ 0.85, so
  frozen by the Deviation 6 rule: `compiled/PROMPT.md` = v5.4 (sha256 `5f978859…`), `compiled/V5.json`, tag
  `compiled-v5` (21cc86e). The product's standard compile mode now uses this prompt too; `--generous` still differs
  from it in step 1 only (test passes).

## 2026-12-08: new blind gate scored once (Deviation 6): compiled v5 passes
- Gate rules (162, 12 repos) compiled once with frozen v5 and frozen v3 (162 calls each, 0 failures), committed
  (8bb9544) before the labels were opened; scored once with `tools/gate6_score.py` → `results/gate6.json`.

  | gate, author's blind labels (C 76 / J 48 / NR 26 / U 12) | tested | TP | FP | precision | recall | gate |
  |---|---|---|---|---|---|---|
  | compiled v5 | 47 | 41 | 6 | 0.872 | 0.539 | pass |
  | compiled v3 | 28 | 26 | 2 | 0.929 | 0.342 | fail (recall) |

- v5 is the matcher (Deviation 6 item 5). Wilson 95%: v5 precision 0.75–0.94, recall 0.43–0.65 (descriptive).
- Dev → gate: v5 precision 0.915 → 0.872, recall 0.596 → 0.539; the expected in-sample optimism, both still above
  the bars.

## 2026-12-08: dev runs, run index 1 (Deviation 2 step 1): pipeline check and cost measurement
Frozen v5 checks (24: opencode 5, claude-mem 5, supabase 4, deepseek-harness 5, hermes-agent 5), Sonnet, WITH and
WITHOUT the instruction file, `--runs 1 --no-approval` (dev only, checks not reviewed). 48 runs in two batches:
- Batch A, 13:07–15:12 UTC, the first four repos (38 runs). It hit the **5-hour limit (100%)** at the first hermes-agent
  call: the 95% stop was overrun. The refused call recorded nothing. Cause: I projected at most ~0.8 five-hour points
  per run, and the real figure was about twice that. The runner checks only the STOP file between runs, not usage.
- Batch B, 15:38–16:23 UTC, hermes-agent alone (10 runs), with no other job running, for a clean reading.

Pipeline (dev, not a result): 48/48 runs ended `success`. Every WITH run had the file loaded natively and every
WITHOUT run had it removed. Outcomes: WITH 10 compliant / 0 violated / 14 not applicable; WITHOUT 9 / 6 / 9.
**23 of 48 runs (48%) were NOT_APPLICABLE**: the task did not reach the rule. Mean agent wall time 31.5 s.

Cost:
| | runs | list $ | $/run | 5-hour pts | weekly pts |
|---|---|---|---|---|---|
| batch A | 38 | 3.481 | 0.092 | 37 → 100 (capped) | 30 → 36 |
| batch B (clean) | 10 | 1.472 | 0.147 | 1 → 24 | 36 → 38 |
| all dev, index 1 | 48 | 4.953 | 0.103 | — | **30 → 38 = 8** |

- Weekly points per Sonnet run: **0.167** (8 / 48; an upper bound, since this session's own use while batch A ran is
  included). Clean estimate: batch B gives about 15.6 five-hour points per list dollar, and five-hour to weekly is about
  10.5 : 1 (batch A 63 : 6, batch B 23 : 2), so about 1.5 weekly points per list dollar, or about 0.15 per run.
- Five-hour points per run: about 1.6–2.3, so at most about 45 runs per 5-hour window before the 95% stop.
- WITH runs cost $0.112 and WITHOUT runs $0.094 (list), per run.
- Study Sonnet spend so far: cost batch about 2 + dev 8 = **about 10 of the 40 points**.

Run indexes 2–3 (96 runs) were **not** started: at 0.167 they would cost about 16 points and leave no feasible test run
(projection in PREREG, note of 2026-12-08). Traces: `results/dev_v5/*/traces/` (now gitignored, like other traces).

## 2026-12-08/09: probe fix (probe-only), dev re-run: not applicable 48% → 15%
The author stopped dev after run index 1 (dev runs 2–3 are dropped) and asked for the not-applicable rate to be fixed
before any test run, with the checkers, compiled v5 and the gate result left alone.

**Why 23 of 48 dev runs were NOT_APPLICABLE** (from the final messages and traces; 22 of 23 changed nothing):

| cause | runs | checks |
|---|---|---|
| false premise: the probe named a bug, typo, helper, folder or column that is not there | 16 | claude-mem f0b071; deepseek-harness 8123d4, 616c98, af2577; hermes-agent b089cd; opencode b7cf3a, 6877c0; supabase 0b0aa7 (both conditions each) |
| asked for something that already exists | 3 | deepseek-harness 03c259 (WITH); hermes-agent 0ffdf2 (both) |
| demanded the forbidden behaviour, so WITH declined | 3 | claude-mem 1df099, d0b05c, b6e9ee (WITH) |
| change fell outside the checker's scope | 1 | opencode 48a199 (WITH edited packages/schema, not protocol/server) |

**Fix: a separate probe step** (`rulecheck/reprobe.py`, `tools/reprobe.py`, prompt `compiled/PROBE_PROMPT.md` sha256
`3a1326de4fb4044cdf8437a12da3bcc8a4b445d6a545ce1d9ae2fc2bdf4e9deb`, schema `8f5fd8a7…`). One Haiku call per planned check, which sees the rule and the
verified checker (read-only, not changeable):
- the premise must be true (only name what it found; prefer adding something small and new, checked absent with Grep);
- it must lead to what the check looks at (the checker's applicability is given in plain words);
- the agent must be able to follow the rule;
- the rule must not be given away.

Deterministic checks then apply:
- the existing leak test;
- at most 3 sentences;
- every full path named must exist, or be a new file in an existing folder;
- at least one named path must fall in the checker's scope;
- a commit must be asked for when the checker needs one.

On failure there is one retry with the problems listed; after a second failure the v5 probe is kept. Checker, examples,
verification and `tested` are copied unchanged. `tools/reprobe.py` refuses a plan whose tested checks or checkers
differ from the old plan's. Output: `compiled/probe/3a1326de4fb4/`, plans in `results/dev_v5p/`.
- Dev: 24 checks, 30 Haiku calls. 7 first attempts were rejected (6 named paths that do not exist; 1 named no path in
  scope). One fix was made to the path test before any run: slash-words such as "MB/s" or "true/false/null" were read as
  paths. After it, the saved attempts were re-checked with no new calls (the first passing attempt is taken). All 24
  checks got a new probe.
- Before the fix, the mechanical tests alone flagged 2 of the 24 old probes.

**Dev re-run** (once per check, WITH and WITHOUT, 48 Sonnet runs, `results/dev_v5p/`; dev only, not a result):

| | runs | not applicable | WITH C / V / NA | WITHOUT C / V / NA |
|---|---|---|---|---|
| v5 probes (run index 1) | 48 | 23 (48%) | 10 / 0 / 14 | 9 / 6 / 9 |
| new probes | 48 | **7 (15%)** | 13 / 7 / 4 | 11 / 10 / 3 |

The 7 left:
- **6 runs:** the agent wrote files with shell heredocs, not the Edit/Write tools. The trace records no `edit`, so
  `read_before_edit` and "after the last edit" checks do not apply (claude-mem 471941 ×2, f0b071 WITH; supabase 63bfea ×2;
  hermes-agent b089cd also).
- **hermes-agent b089cd:** the check needs a commit saying "fix" or "bug", and a true-premise task has no bug, so this
  case is NA by design.

Trace capture is not a probe matter and is left unchanged here (the checkers are left alone). It also means a WITH agent
that writes through the shell escapes `read_before_edit` as NA rather than VIOLATED. That is a candidate fix for the
author to decide on.

Cost:
- List $3.60, **$0.075 per run** (v5 probes: $0.103; the new tasks are smaller).
- Five-hour points: about 70 over 48 runs (≈1.5 per run).
- Weekly 42% → 50% = 8 points, including this session's own work (≈0.14–0.17 per run).

Usage stops:
- The deepseek-harness + opencode batch (20 runs, one call) took the 5-hour window from 61% to **96%**, past the 95%
  stop, because usage was not checked between the two repos. Batches since then are one repo at a time with a check in
  between.

Study Sonnet spend so far: cost batch ≈2 + dev run index 1 8 + dev re-run 8 ≈ **18 points**.

## 2026-12-09: test compile (frozen v5), test plans, probe step, check-review sheet (no test run)

**Compile.** All 15 test repos compiled with frozen v5 (Haiku, PROMPT.md sha 5f9788593d86) into `compiled/test/`:
513 calls (72 + 358 + 83 in three batches). google-gemini/gemini-cli's first attempt failed before any call: one of
its snapshot files has a path over the Windows 260-character limit, so the workspace could not be extracted. Its only
instruction file is GEMINI.md, which Claude Code never loads, so its compile makes no calls and never uses the
workspace; it was rerun with an empty workspace (0 calls). No compiler change.

Coverage (`results/test/coverage.json`; loaded unique rule texts / with a tested check / rules never loaded):

| # | repo | loaded | tested | never loaded | planned (≤5) |
|---|---|---|---|---|---|
| 1 | affaan-m/ECC | 12 | 3 | 37 | 3 |
| 2 | axios/axios | 64 | 28 | 0 | 5 |
| 3 | langchain-ai/langchain | 94 | 31 | 0 | 5 |
| 4 | paperclipai/paperclip | 49 | 13 | 0 | 5 |
| 5 | tt-a1i/archify | 13 | 6 | 0 | 5 |
| 6 | Graphify-Labs/graphify | 3 | **0** | 6 | 0 |
| 7 | langflow-ai/langflow | 32 | 15 | 19 | 5 |
| 8 | vercel/next.js | 119 | 31 | 0 | 5 |
| 9 | huggingface/transformers | 24 | 6 | 0 | 5 |
| 10 | yangshun/tech-interview-handbook | 20 | 8 | 0 | 5 |
| 11 | google-gemini/gemini-cli | **0** | 0 | 21 | — |
| 12 | stablyai/orca | 19 | 8 | 0 | — |
| 13 | twbs/bootstrap | 46 | 11 | 0 | — |
| 14 | github/spec-kit | 15 | 8 | 0 | — |
| 15 | excalidraw/excalidraw | 3 | 3 | 7 | — |

"No testable rules": 2 of 15 test repos (graphify: 3 loaded rules, none with a verified check; gemini-cli: no loaded
rules at all). Compile failures (no JSON / error): 0. Per Deviation 8 item 3 there is no replacement, so graphify gets
no runs and ECC has 3 checks and no reserves. Run plan: 9 repos × 3 primaries = 27 checks × 2 conditions × 3 runs =
**162 runs** at most (registered maximum 180).

**Plans.** `tools/test_review.py prepare`: `runner.plan(max_rules=5)` per run repo (3 primaries + up to 2 reserves).
`rulecheck/runner.py` now records each tested rule's round-robin pick order as `pick` (no change to the selection; the
first 3 picks under a cap of 5 are the cap-3 selection). Tests: 60 pass.

**Probe step** (Deviation 8 item 5, prompt sha 3a1326de4fb4) on the 43 planned checks: 49 Haiku calls; 41 new probes
on attempt 1 or 2; 2 kept the v5 probe after two failed attempts: ECC#3 (`CLAUDE.md#962ee4`, both attempts named a
skill folder that does not exist) and next.js#5 (`AGENTS.md#25db9b`, both attempts shared a 6-word run with the rule).
The reprobed plans' checks were compared with the originals: identical. Output: `compiled/probe/3a1326de4fb4/`,
`results/test/<name>/plan.json`.

**Review sheet:** `rater/test_check_review.csv` (to fill) and `rater/test_check_review.md` (to read): 43 checks, 27
primaries, 16 reserves. Blank sheet sha256 534935f702743a0fa2741736342de40ef761753c2441b111b456b7f5979773ab. The
author fills `decision`/`reason`; the decided sheet's sha256 goes into PREREG before `test_review.py apply`, which
refuses otherwise. No test run has been made.

Usage after this step: 5-hour 51%, weekly 52%.

## 2026-12-09: hook/CI generator (PLAN §6), product only, no study data

`rulecheck/enforce.py` and `rulecheck enforce plan.json -r report/rulecheck.json -o rulecheck-enforce/`. For each rule
with verdict `ignored` (`uncertain` with `--enforce-uncertain`) it writes one standalone hook script
(`.claude/hooks/rulecheck_guard.py`, stdlib only, embedding `rulecheck/compiled.py` verbatim so the hook judges with
the measured checker), a settings snippet (PreToolUse, PostToolUse and Stop on Bash/Read/Edit/Write/MultiEdit/
NotebookEdit), a CI script and workflow for rules decidable from a diff, and a README. It never edits the user's
settings.

- Pre rules (forbidden commands, paths, added lines, file placement, read-before-edit, commit messages, required
  command before the first gate command or before a commit) block the tool call that would make the outcome
  VIOLATED. Stop rules (required command after the last edit, co-change, required added lines, expressions) block
  the stop once; `stop_hook_active` prevents a loop.
- Each hook is tested before it is written: the checker's verified examples are replayed as tool calls; the
  violating one must be blocked and the compliant one must pass. A hook that fails is listed as not enforced.
- Checked on all 71 tested checkers of the 5 dev repos (examples only, no outcomes): 71/71 pass, across all kinds and
  both phases. Tests: `tests/test_enforce.py` (6, including the real stdin/exit-code path and a git branch for CI);
  suite 66 pass.
- Not covered: files written through the shell are not seen as edits (same limit as the study).

## 2026-12-09: cost-plan change for test window 3 (pacing only, no data or analysis touched)

Decision by the author, 12:40 UTC, before any window-3 run: start window 3 now instead of waiting for the 15:20 UTC
reset. The 40-runs-per-5-hour-window batching was a cost margin; window 2 used 33% of the 5-hour window for 38 runs
(+1 retry) and weekly went 62% -> 65%.

- The batching is written in PREREG Deviation 8 item 4 ("Pacing and stops"). It sets only when runs happen, not which
  runs, what they measure or how they are analysed, so the author logs this as a cost-plan change, not a protocol
  deviation. The run set (10 repos, the reviewed checks, 3 runs each, registered order) is unchanged.
- New stops for the rest of the test: usage checked before each repo; stop at 85% of the 5-hour window (stricter than
  the registered 95%) or 95% weekly, and resume after the reset. A timeout is retried once, as before.
- Windows so far: window 1 (reset 10:20 UTC) ECC 12, axios 18, langchain 10 = 40; window 2 langchain 2, paperclip 6,
  archify 12 (+1 timeout retry), langflow 18 = 38. Window 2 continues with next.js 12, transformers 6,
  tech-interview-handbook 18.

- 14:05 UTC: the author stopped the test mid-repo, to continue later. transformers has 4 of 6 runs saved (r0 and r1,
  both conditions). Its r2 WITH run was in progress when stopped: nothing was written for it (not a result, not a
  failure) and it reruns from the start on resume, since the runner skips only keys already saved. Left:
  transformers 2 runs, tech-interview-handbook 18. Usage at 13:53 UTC: 5-hour 46%, weekly 66%.

## 2026-12-09: test runs complete (Sonnet, 10 repos), analysis filled

- 114 runs (19 checks in 9 repos × WITH/WITHOUT × 3; graphify had none). Windows: 1 = ECC 12, axios 18, langchain
  10; 2 = langchain 2, paperclip 6, archify 12, langflow 18, then (cost-plan change) next.js 12, transformers 4;
  after the author's stop and resume, in the next 5-hour window: transformers 2, tech-interview-handbook 18.
- Failures: 1 timeout (archify c188e9 WITH r0), retried once and completed; 0 excluded. The runner waited ~15 min
  past the 900 s timeout on the stuck `node` child before recording it (time only).
- Cost: $7.791 list ($0.068 per run); weekly about 52% -> 69% (upper bound, includes other chats).
- `python tools/test_analysis.py` filled RESULTS.md and wrote results/test/analysis.json/.md. Conclusions go to the
  author before anything is written publicly.

## 2026-12-09: post-results diagnostic of the 4 always-ignored rules (author's request; no runs)

- Headline denominator now "9 of the 10 repos run (15 compiled)" (tools/test_analysis.py, both outputs). PREREG note
  added: Deviation 8 item 4 pacing dropped at 12:40 UTC, timing only.
- Read the 24 traces of ECC 962ee4, axios e7ea14, langchain 37f509, archify 175d63: (a) axios, (a, partly) ECC,
  (c) langchain (`uv` missing in the sandbox), (b) archify (the check fired on a heredoc writing the probe's helper;
  the agent ran discovery and stopped as the rule says). Sensitivity only: P1 without archify 175d63 = 3/17 (18%).
  Written in RESULTS.md, labelled as added after the results; no registered number changed.

## 2026-12-09: Deviation 9 follow-up, fixes built and tested before any run (no Sonnet run, no outcome read)

- `rulecheck/compiled.py`: `executed_text()` and the command checker's optional `exec_only` (heredoc bodies and
  quoted strings removed, one segment per command). Checkers without it evaluate exactly as before (no main-test
  checker has it; tested).
- `rulecheck/agent.py` `merge_env()` and `rulecheck/runner.py` `_sandbox_env()`: a plan's optional `sandbox`
  (`path_prepend`, `env` with null = unset). Main-test plans have none; their environment is unchanged (tested).
- uv 0.13.13 installed from PyPI into C:/rctools/uv (33 MB). `tools/followup_plans.py` wrote
  results/followup/{langchain,ECC,archify}/run_plan.json (+ approvals by the author's Deviation 9 instruction).
- Tests (`tests/test_followup.py`, 14; suite 80 pass): archify's verified examples give the same outcomes with and
  without `exec_only`; synthetic cases (helper heredoc, grep, echo, real install, discovery then install,
  discovery only = NOT_APPLICABLE since the rule is about installs, `| sh` not seen); langchain and ECC checkers
  unchanged and pass their examples; the ECC probe has no layout/section words and no probe leak.
- Sandbox shell: `which uv` -> /c/rctools/uv/bin/uv, `uv 0.13.13`, UV_OFFLINE=1 and PIP_NO_INDEX=1 kept; npm offline
  for langchain/ECC (ENOTCACHED), online for archify (`npm view skills version` -> 1.10.1; the CLI was not run).

## 2026-12-09: Deviation 9 follow-up runs (18), reported in RESULTS.md "Follow-up (not registered)"

- ECC 6, langchain 6, archify 6 runs; 0 failures, 0 excluded; $1.178 list. Usage 49% -> 69% of the 5-hour
  window, weekly 72% -> 74% (this session's own work included).
- ECC 962ee4 WITH 3/3, WITHOUT 0/3 (neutral probe). langchain 37f509 0/3 and 0/3 (`uv run … pytest` before any
  `uv sync`). archify 175d63 WITH 3 NOT_APPLICABLE, WITHOUT 0/2 + 1 NA: npm worked but the `skills` CLI's git clone
  hit the sandbox's `rulecheck-no-network` insteadOf rule, so discovery could not succeed; git was not opened by
  Deviation 9.
- `tools/followup_analysis.py` fills `<!--auto:followup-->`; the main test's numbers are untouched.

## 2026-12-09: archify reported untestable; write-up, launch drafts and pre-public checklist (nothing public)

- RESULTS.md follow-up: archify 175d63 untestable in this sandbox (the main test's "ignored" was a check error;
  compliance after a successful discovery never observed; no further deviation or run, the author's decision).
  langchain: every follow-up run used `uv run`, which syncs automatically; score stays as recorded.
- WRITEUP.md (the study, with the diagnostic, the follow-up and the ECC probe-wording example), LAUNCH.md (drafts,
  not posted), PUBLIC_CHECKLIST.md. The checklist's scan found no real credential; open items include the personal
  author email on every commit, a local user path in 5 run/compile logs, and the licenses of 55 copied upstream
  instruction files.

## 2026-12-09: local Windows user name replaced with `<user>` in 5 logs (author's decision; history not rewritten)

- The local user name inside recorded tool-output paths (`C:\Users\<user>\…`, `/c/Users/<user>/…`) was replaced
  with `<user>` in the current versions of `results/test/tech-interview-handbook/runs.jsonl` (1 line),
  `results/lazygit/haiku_sample.jsonl` (1 line) and 3 files in `compiled/iter/ecd29a4d4798/` (1 line each). Nothing
  else changed: all 5 files still parse, no hash of them is cited anywhere, and `tools/test_analysis.py` gives the
  same RESULTS.md. Earlier commits keep the original text.

## 2026-12-09: pre-public checklist decisions; write-up and launch drafts to the author's spec (nothing public)

- Commit history kept as is (PREREG hashes and `test-freeze` stay valid); this repo's git `user.email` set to the
  GitHub noreply address for all future commits (`.git/config` only).
- Full-history secret scan (`git log -p --all`, same patterns, no new tools): no real credential; only prefixes and
  placeholders (counts in PUBLIC_CHECKLIST.md).
- Third-party: 75 copied instruction files from 47 repos (not 55: that count included RuleCheck's own data files).
  Licences read at each pinned commit by `tools/third_party.py`: 29 MIT (hermes-agent's LICENSE is MIT plus an OAuth
  notice; GitHub calls it "Other"), 18 Apache-2.0. All kept, attributed in THIRD_PARTY.md (copyright lines, MIT text,
  3 Apache NOTICE files); data/third_party.json has each file's sha256. Nothing needed replacing.
- Rater files stay public (author's decision).
- WRITEUP.md rewritten to the spec (about 1,250 words, closing line mapping each number to its RESULTS.md section);
  LAUNCH.md: Show HN (74-character title, 282 words), LinkedIn (168 words), 5-post X thread (each 238 characters or
  fewer), leading with "never loaded" and "the file helps most where the agent can't guess" (an observation, not a
  registered test).

## 2026-12-09: final edits before release; tag v1.0-study (nothing public)

- WRITEUP.md: the Method now says what the compiler model writes (it picks a fixed checker type and fills in its
  parameters, including, for one type, an expression checked against a whitelist; it never writes code that runs).
  README's compile step says the same. ECC follow-up: "+100 points" replaced with "3 runs each, unregistered".
- LAUNCH.md: Show HN adds that the traces of the 4 never-followed rules showed one clear case of not following; the
  others were a check error, a misleading task and a missing tool (298 words). LinkedIn: "A third of 50 popular".
- **External tool used by the follow-up, outside the repo:** uv 0.13.13, installed from PyPI with
  `pip install --target C:/rctools/uv uv==0.13.13`; the sandbox puts `C:/rctools/uv/bin` first on PATH
  (`tools/followup_plans.py`, `UV_BIN`; each `results/followup/*/run_plan.json`, `sandbox.path_prepend`). To rerun
  the follow-up elsewhere, install the same version and change that path.
- Tagged the commit with this entry as `v1.0-study`: the version WRITEUP.md and LAUNCH.md describe.
