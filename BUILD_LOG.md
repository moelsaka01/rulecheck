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
