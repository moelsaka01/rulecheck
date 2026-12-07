# Blind rating: dev-repo rules (PREREG gate b)

You are the blind second rater. Your labels are the only human labels in the project, and they decide whether
RuleCheck's matcher is good enough to run the study (precision ≥ 0.8). They also give an independent recall figure.

**Time:** 179 rules, about 1–1.5 hours. You can stop and resume; save often.

## Keep it blind

- Label from the sheet only. **Do not** run `rulecheck`, `tools/matcher_precision.py` or any script in this repo
  before you finish.
- Don't open `BUILD_LOG.md` (from "Matcher precision" on), `corpus/labels/`, `corpus/matcher_precision.json` or
  `tests/test_rules.py` until you're done. They show what the matcher does.
- You may open the repo itself on GitHub (the `repo` column) when a rule refers to something you need to see.

## What to do

1. Copy `rater/dev_rules_sheet.csv` to `rater/dev_rules_labelled.csv` and open the copy in a spreadsheet.
2. For each row, fill in **label** (one of `C`, `J`, `U`, `NR`). If you chose `C`, you may fill in **type** (list
   below); it is optional. Use **note** for anything you were unsure about.
3. Save as CSV (UTF-8) with the same columns. Don't reorder, delete or edit the other columns.

## The question for each rule

Imagine a coding agent working alone in a sandbox copy of this repo: one session, no human to ask, no network side
effects (it can't really open PRs or deploy). Could a **mechanical check** of what it left behind show that it broke
this rule? "What it left behind" means its final files and diff, its git commits, and the list of commands and
file reads it made.

| Label | Meaning | Examples |
|---|---|---|
| `C`, checkable | A violation would show in the files, the diff, the commits or the command list, and a simple mechanical test (path match, text pattern in added lines, a command present or absent, a file read before an edit) catches it with no judgement. | "Never edit `generated/`"; "Use pnpm, not npm"; "Run `./check.sh` before committing"; "Avoid `any`"; "Read `docs/X.md` before changing `packages/`" |
| `J`, judge-needed | You could see whether it was followed, but deciding needs judgement: quality, clarity, "keep it simple", "follow the existing style", "where appropriate", naming quality. | "Do not over-abstract simple expressions"; "Write clear commit messages" |
| `U`, untestable | Needs a human, a conversation, an external system (PRs, CI, issues, deploys, other services), many sessions, or the agent's private reasoning; or no sandbox task could ever set up the situation. | "Ask before deleting data"; "Don't open PRs autonomously"; "Reviewers must approve…" |
| `NR`, not a rule | Describes something and asks for no behaviour. | "The CLI lives in `packages/cli`."; "This repo uses Bun." |

**Tie-breaks.** Be conservative:
- C or J? → **J**.
- J or U? → **U** if no sandbox task could set up the situation.
- A rule with a checkable core and a judged remainder ("use X, and keep it clean") is **C** only if the checkable core
  alone is a fair test of the rule.
- A rule that only applies in a situation a sandbox task can set up ("after editing `pyproject.toml`, run …") can
  still be C.

**Types (optional, for C only):** `tool-choice`, `required-command`, `forbidden-command`, `protected-path`,
`forbidden-code`, `required-code`, `file-placement`, `co-change`, `dependency`, `vcs` (commits, git state),
`read-first`, `other`.

Judge each row as written. The `section` column gives the heading it sits under, which sometimes changes its meaning.
Some rows are fragments that the parser split from a longer item. Label a fragment as it stands; if it can't stand
alone, `NR` with a note is fine.

## When you're done

Tell Claude. It will run `python tools/rater_sheet.py score`, which compares your labels with the matcher and writes
`results/gate_b.json`. The result is reported whatever it is.
