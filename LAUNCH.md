# Launch drafts (nothing posted)

Drafts for the author. Nothing goes out until [PUBLIC_CHECKLIST.md](PUBLIC_CHECKLIST.md) is done. Numbers are from
[RESULTS.md](RESULTS.md); if a number changes there, change it here. Rules for every draft: lead with "never loaded"
and with "the file helps most where the agent can't guess"; give the ignored share (22%) and the compliance rate (77%)
together; never write "agents ignore your rules"; no hype words.

## Show HN

**Title:** Show HN: RuleCheck – does Claude Code follow your CLAUDE.md and AGENTS.md? (HN limit: 80 characters)

**Text:**

> A third of the 50 popular repos I looked at have an agent instruction file that Claude Code never loads. Most are
> an AGENTS.md next to a CLAUDE.md that doesn't import it; adding `@AGENTS.md` to CLAUDE.md fixes that.
>
> For the files it does load, I built RuleCheck to measure what the rules change. It compiles each checkable rule into
> a deterministic checker and a small task, runs Claude Code on the task with and without the file, and reports
> compliance per rule. For rules the agent doesn't follow, it writes a Claude Code hook and a CI check, each tested on
> the checker's examples first.
>
> I ran a preregistered study with it: Claude Code 2.1.322, Sonnet 5.5, 114 runs, 19 rules in 9 repos. With the file
> present, 4 of 18 labelled rules were not followed (22%, 95% CI 7–39%), and mean compliance was 77% (CI 62–91%), so
> "it mostly follows checkable rules" is supported too. The file raised compliance by 19 points on average.
>
> The file helped most where the agent couldn't guess: commit-message conventions and a project-specific tool went
> from 0 of 3 to 3 of 3. Rules the agent follows anyway, such as using the lockfile, made no difference.
>
> Two cautions. I rejected 23 of 43 model-written checks as broken before any run. And reading the traces of the 4
> rules never followed showed only one clear case of the agent not following a rule; the others were a check error, a
> misleading task and a missing tool. In an unregistered follow-up, removing the misleading sentence ("follow the
> existing layout") turned that rule from 0 of 3 to 3 of 3.
>
> The sample is small and the intervals are wide. The write-up, the registration with every deviation, and all run
> logs are in the repo.

## LinkedIn

> A third of 50 popular open-source repos has an agent instruction file that Claude Code never loads, usually an
> AGENTS.md sitting next to a CLAUDE.md that doesn't import it. One line, `@AGENTS.md`, fixes it.
>
> For the rules it does load, I measured the effect with RuleCheck, a tool I built: each rule becomes a deterministic
> check and a task, and Claude Code runs the task with and without the file.
>
> In a preregistered study (114 runs, Sonnet 5.5), the file helped most where the agent couldn't guess: commit-message
> conventions and a project-specific tool went from 0 of 3 to 3 of 3. Overall, 22% of 18 labelled rules were not
> followed with the file present (CI 7–39%), and mean compliance was 77% (CI 62–91%).
>
> Measuring this takes care: I rejected 23 of 43 model-written checks as broken, and in a follow-up one sentence of
> task wording changed a result from 0 of 3 to 3 of 3.
>
> The tool, write-up and all run logs are open source: https://github.com/moelsaka01/rulecheck

## X thread (5 posts)

1. 17 of 50 popular repos have an agent instruction file Claude Code never loads. Usually an AGENTS.md next to a
   CLAUDE.md that doesn't import it. One line in CLAUDE.md fixes it: `@AGENTS.md`
2. For the files it does load, I measured each rule with and without the file (Claude Code 2.1.322, Sonnet 5.5, 114
   preregistered runs). The file helped most where the agent can't guess: commit conventions, project-specific tools.
   0/3 → 3/3.
3. Rules the agent follows anyway (use the lockfile, follow existing imports) made no difference: 10 of 19 were
   followed with or without the file.
4. Overall, with the file: 4 of 18 labelled rules not followed (22%, CI 7–39%); mean compliance 77% (CI 62–91%).
   Small sample, wide intervals.
5. Measuring this is fiddly: 23 of 43 model-written checks were broken, and in a follow-up one task sentence
   flipped a result from 0/3 to 3/3. Tool, write-up and run logs: https://github.com/moelsaka01/rulecheck

## If asked

- **Sample size:** 19 rules, 3 runs per condition; the intervals are in every post. The study is preregistered, and
  running RuleCheck on your own repo is the point.
- **Wrong checks:** 53% were rejected on review, and a post-hoc read of the traces found one check error among the 4
  rules never followed (without it, 18% instead of 22%; not registered).
- **Other agents:** only Claude Code 2.1.322 was tested; loading behaviour was measured for that version.
- **Changes to the plan:** each is dated in PREREG.md.
