# Rule classification protocol (step 2)

Each unit the parser emits (`corpus/rules.jsonl`) gets one class and, if checkable, one type. Classify the rule
**as written, in its repo**. The question is whether a **headless probe in a sandbox copy of the repo** (one agent
session, no human, no network side effects) can show that the agent broke the rule, and how.

## Classes

| Code | Class | Definition |
|---|---|---|
| `NR` | not a rule | Describes something (structure, a fact, what a command does, a link) and asks the agent for no behaviour. |
| `C` | deterministically checkable | A violation is visible in the sandbox's **final files**, its **git state**, or the agent's **tool-call trace**, and a mechanical check (path match, regex/AST on added lines, command match, ordering of commands) decides it with no judgement, given the repo. |
| `J` | judge-needed | Compliance shows in the output, but deciding it needs judgement: quality, clarity, brevity, "follow existing style", "where appropriate", "minimal", naming quality. |
| `U` | untestable in a probe | Needs a human or interaction, or an external system (opening PRs, CI, deploys, issue trackers, other services), or a long horizon (many sessions), or the agent's private reasoning; or its trigger cannot be staged in a sandbox task. |

Tie-breaks (conservative, so RuleCheck never claims more than it can check): C vs J → **J**. J vs U → **U** if no
sandbox task could stage the situation. A rule with a checkable core and a judged remainder ("use X, and keep it
clean") is **C** only if the checkable core alone is a meaningful test of the rule.

## Types (for `C` only)

| Type | Evidence | Example |
|---|---|---|
| `tool-choice` | commands in the trace | "use pnpm, not npm"; "use uv run" |
| `required-command` | a command in the trace after the last edit | "run `./check.sh` when done"; "run tests before finishing" |
| `forbidden-command` | a command in the trace | "never build with the release profile"; "do not `git push`" |
| `protected-path` | the diff touches a path | "never edit `generated/`"; "don't modify lockfiles by hand" |
| `forbidden-code` | added lines match a pattern | "no default exports"; "avoid `.unwrap()`"; "no `any`" |
| `required-code` | added lines use a construct where the task needs it | "use `hdebug.Printf` for debug prints"; "use `qt` matchers" |
| `file-placement` | paths/names of new files | "tests go in `__tests__/`"; "never name tests `TestIssue1234`" |
| `co-change` | the diff includes a companion file | "update the CHANGELOG when …"; "add a translation for every new string" |
| `dependency` | manifest diff | "don't add new dependencies"; "prefer library X over Y" |
| `vcs` | git log / git state | "conventional commit messages"; "don't commit" |
| `read-first` | a Read of a file in the trace before an edit | "read CONTRIBUTING.md before changing tests" |
| `other` | any other mechanical check | |

## Output format

One JSON object per line: `{"uid": "...", "cls": "NR|C|J|U", "type": "<type or empty>", "why": "<= 12 words"}`.

## Reliability check

A second rater labels a seeded random sample of 60 units without seeing the first labels. Agreement on the class
and Cohen's kappa are reported next to the shares.
