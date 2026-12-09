# Launch plan (draft, nothing posted)

Everything here is a draft for the author. Nothing is public until the author has gone through
[PUBLIC_CHECKLIST.md](PUBLIC_CHECKLIST.md) and decides to publish. Numbers are from [RESULTS.md](RESULTS.md); keep any
edited copy consistent with it.

## What we are launching

1. **RuleCheck, the tool:** measures whether Claude Code follows the rules in a repo's `CLAUDE.md` / `AGENTS.md`
   (with and without the file), and writes a tested hook and CI check for the rules it ignores.
2. **The study:** a preregistered test on popular open-source repos ([WRITEUP.md](WRITEUP.md)).

## Messages, in order of importance

1. On the rules we could test, Claude Code ignored about 1 in 5 with the file present (4 of 18, 22%, CI 7–39%). The
   same data support "it mostly follows checkable rules" (77% mean compliance, CI 62–91%). Say both, always together.
2. A third of popular repos have an instruction file Claude Code never loads, mostly an `AGENTS.md` next to a
   `CLAUDE.md` that does not import it. The fix is one line: `@AGENTS.md`.
3. Measuring this is harder than it looks: 53% of model-written checks were broken on human review, one "ignored" was a
   check error, and one sentence of task wording turned a rule from 0 of 3 to 3 of 3.

## What not to say

- Not "agents ignore 22% of rules": it is 22% of the 18 labelled rules RuleCheck could test, in 9 repos.
- Not "agents follow rules 77% of the time" without the ignored share next to it, or the reverse.
- Not "AGENTS.md is ignored": it is not *loaded* in 10 of 46 repos, which is a different thing.
- Not that Claude Code is worse or better than other agents: only Claude Code was tested.
- No per-rule label as a verdict: 3 runs per condition.
- Do not fold the follow-up (exploratory, after the results) into P1 or P2.

## Drafts

### One line (repo description)

> Does your coding agent follow your CLAUDE.md / AGENTS.md? RuleCheck measures it, with and without the file, and
> enforces the rules it ignores.

### Short post (for example Show HN)

> **Show HN: RuleCheck – does Claude Code follow your CLAUDE.md?**
>
> I built RuleCheck to measure whether a coding agent follows the rules in a repo's instruction files. It compiles
> each checkable rule into a deterministic checker and a task, runs Claude Code on the task with and without the
> file, and reports per rule. For rules the agent ignores it writes a Claude Code hook and a CI check, each tested on
> the checker's examples first.
>
> I also ran a small preregistered study on popular repos (Claude Code 2.1.322, Sonnet 5.5, 114 runs). On the 19
> rules it could test in 9 repos, Claude Code ignored 4 of 18 labelled rules with the file present (22%, CI 7–39%);
> mean compliance was 77% (CI 62–91%), so "it mostly follows checkable rules" is also supported. The file raised
> compliance by 19 points on average; on half the rules the agent did the same thing without it.
>
> Two things surprised me. A third of the 50 repos have an instruction file Claude Code never loads, usually an
> AGENTS.md next to a CLAUDE.md that doesn't import it. And measuring this is fragile: I rejected 53% of the
> model-written checks as broken, one "ignored" rule turned out to be a check error, and changing one sentence of a
> task turned a rule from 0/3 to 3/3.
>
> Write-up, registration with all deviations, and every run log are in the repo. Small sample, wide intervals;
> happy to hear what you'd test next.

### Thread (X / Bluesky / LinkedIn), 6 posts

1. Does Claude Code follow the rules in your CLAUDE.md? I measured it on popular repos, with and without the file.
   Preregistered, 114 runs, all logs public. 🧵
2. On the 19 rules RuleCheck could test: 4 of 18 labelled rules ignored with the file present (22%, CI 7–39%).
   Mean compliance 77% (CI 62–91%), so "mostly follows checkable rules" holds too. Both are true.
3. The file raised compliance by 19 points on average. Biggest effects: commit message formats, 0/3 → 3/3. On half
   the rules the agent did the same thing without the file.
4. 17 of 50 repos have an instruction file Claude Code never loads. Usually AGENTS.md next to a CLAUDE.md that
   doesn't import it. Fix: add `@AGENTS.md` to CLAUDE.md.
5. Measuring this is fragile. 53% of model-written checks were broken on review. One "ignored" was a check error. One
   sentence of task wording ("follow the existing layout") turned a rule from 0/3 to 3/3.
6. RuleCheck is open source: measure your own repo, then enforce the ignored rules with a tested hook and CI check.
   [link]

## Anticipated questions

- **"n is tiny."** Yes: 19 rules, 3 runs per condition. The intervals are reported, and the study is preregistered
  so the numbers are not cherry-picked. Running RuleCheck on your own repo is the point.
- **"Your checks could be wrong."** Some were: 53% were rejected on review, and a post-hoc trace reading found one
  check error among the 4 ignored rules (sensitivity: P1 18% without it). Both are in the write-up.
- **"Why only Claude Code / Sonnet?"** Budget, and the loading behaviour is measured per CLI version. The tool pins
  2.1.322.
- **"Isn't 77% good?"** It may be; that sentence was registered to be reported with equal weight.
- **"Why did you change the plan?"** Every change is dated in PREREG.md and, except the labelled follow-up, written
  before the data it affects.

## Sequence (suggested)

1. Finish [PUBLIC_CHECKLIST.md](PUBLIC_CHECKLIST.md).
2. Make the repo public; tag the release (for example `study-v1`) so the write-up points at fixed numbers.
3. Post the write-up (blog or the repo), then the short post, then the thread.
4. Watch for corrections; any change to a number goes into RESULTS.md and a dated note, not a silent edit.
