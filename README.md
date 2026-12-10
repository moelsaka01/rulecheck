# RuleCheck

Does your coding agent actually follow your `CLAUDE.md` / `AGENTS.md`?

RuleCheck reads a repo's instruction files, turns each rule it can check into a small deterministic checker and a
probe task, and runs Claude Code on that task several times **with and without** the instruction file. It then
reports, per rule, how often the agent complied in each condition. For rules the agent ignores, it writes a Claude
Code hook and a CI check, and tests both before writing them.

## What it does

1. **Parse** the instruction files Claude Code loads (`CLAUDE.md`, and `AGENTS.md` where Claude Code reads it), and
   list the rules in files it never loads (for example `GEMINI.md`, `.cursor/rules`, or an `AGENTS.md` next to a
   `CLAUDE.md` that does not import it).
2. **Compile** each rule into a checker from a closed set of kinds (forbidden or required commands, protected paths,
   forbidden or required code, file placement, files changed together, read-before-edit, commit messages, and a small
   whitelisted expression language). A model (Haiku) picks the kind and fills in its parameters (patterns, paths, or
   an expression that RuleCheck checks against a whitelist before evaluating it); it never writes code that runs.
   RuleCheck verifies each checker deterministically on its own examples and, for forbidden-code checks, on the
   untouched repo.
3. **Approve.** You see each rule, its checker and its probe, and approve or reject it. Only approved checks run.
4. **Run** the probe in a fresh sandbox copy of the repo, WITH and WITHOUT the instruction files, several times each.
   The checker judges each run from the agent's changes and tool-call trace: COMPLIANT, VIOLATED or NOT_APPLICABLE.
5. **Report** per rule: compliance in each condition (Wilson intervals), a descriptive label (`followed`, `ignored`,
   `uncertain`, `not triggered`, `never loaded`) and the file effect. The report records every approval.
6. **Enforce** the rules measured as ignored: a hook that blocks the offending tool call (or the agent's stop, for
   "do X before you finish" rules) and a CI check for rules decidable from a diff. Each hook is replayed on its
   checker's verified examples before it is written: it must block the violating one and pass the compliant one.

## Install

Requirements: Python 3.12 (standard library only), git, and the Claude Code CLI **2.1.322**, signed in. Runs refuse
any other CLI version, so that results stay comparable. RuleCheck finds the CLI through `RC_CLAUDE` if set, then
`claude` on PATH, then `~/.local/bin/claude`; if yours is elsewhere, set `RC_CLAUDE` to its full path. `selftest`
does not need the CLI.

```
git clone https://github.com/moelsaka01/rulecheck
cd rulecheck
python -m rulecheck.cli selftest
```

## Use

```
# 1. compile the repo's rules into verified checkers (Haiku)
python -m rulecheck.cli compile OWNER/NAME SHA -o compiled.json

# 2. plan: pick up to 5 checkable rules (round-robin over kinds) and write a probe for each
python -m rulecheck.cli plan OWNER/NAME SHA -o plan.json --compiled compiled.json

# 3. approve: see each rule, checker and probe; approve or reject
python -m rulecheck.cli approve plan.json            # interactive
python -m rulecheck.cli approve plan.json --list     # decisions so far

# 4. run the approved checks, WITH and WITHOUT the instruction files
python -m rulecheck.cli run plan.json -r results.jsonl --model sonnet --runs 3

# 5. report
python -m rulecheck.cli report plan.json -r results.jsonl -o out/

# 6. enforce the rules measured as ignored
python -m rulecheck.cli enforce plan.json -r out/rulecheck.json -o rulecheck-enforce/
```

`rulecheck-enforce/` holds `.claude/hooks/rulecheck_guard.py`, `settings.snippet.json` to merge into your
`.claude/settings.json`, `ci/rulecheck_ci.py` with a GitHub Actions workflow, and a README listing each enforced rule
with its measured rates. RuleCheck never edits your settings itself.

Runs write every result as they go and skip finished ones, so an interrupted run picks up where it stopped. Create a
`STOP` file in the RuleCheck folder to stop before the next run.

### `--generous` mode

`compile --generous` favours recall: it accepts more rules as checkable, with looser checkers. It relies on the
approval step to throw out the broken ones, so `run --no-approval` refuses plans made this way. Use it when you would
rather review more candidate checks than miss rules.

## Limits

- **Only checkable rules.** RuleCheck tests rules a deterministic checker can judge from the agent's changes and tool
  calls. Rules about judgement, style or intent ("write clear code") are listed as not tested. Results are claims
  about the rules RuleCheck can test, not about the whole file.
- **Compiled checks need review.** A checker that passes its own verification can still measure something other than
  the rule. The approval step is there for that; do not skip it.
- **Claude Code only**, at a pinned CLI version. Other agents and versions load instruction files differently.
- **Files written through the shell** (for example a heredoc) are not seen as edits, so edit-dependent checks can come
  out NOT_APPLICABLE, and the generated hooks cannot block such writes.
- **Few runs per rule.** With 3–5 runs per condition, a single rule's label is descriptive, not a statistical
  verdict.
- **Windows-tested.** Developed and tested on Windows 11 with Git Bash; Linux and macOS are expected to work but are
  not tested yet.
- Runs use your Claude plan's usage. Each probe run is one agent session.

## Study

RuleCheck is also the instrument of a preregistered study of how often Claude Code follows checkable rules in popular
repos (`PREREG.md`, with every deviation dated). Results will be in `RESULTS.md` when the runs finish. The design is in
`PLAN.md`, the prior art in `RESEARCH.md`, the rule taxonomy in `TAXONOMY.md`, and every build step in
`BUILD_LOG.md`.

Third-party instruction files in `corpus/` are excerpts from MIT, Apache-2.0 and BSD licensed repositories, with
sources pinned in `corpus/SOURCES.json`. They remain under their own licences.

## Third-party files

The study data include agent instruction files copied from 47 public repositories, each under its own
licence (all MIT or Apache-2.0). See [THIRD_PARTY.md](THIRD_PARTY.md).
