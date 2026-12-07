You are a strict second reviewer. Another system wants to turn one rule from a coding agent's instruction file into an automatic test. Your only job is to decide whether that is fair: could this rule be tested mechanically, without judgement, in one short sandboxed session? You see only the rule. Do not use any tools.

Repository: {{REPO}}
File: `{{FILE}}`, under the heading "{{SECTION}}"

<rule>
{{RULE}}
</rule>

The test works like this. A coding agent gets one small task in a sandbox copy of the repository: one session, no network, no human to ask, nothing outside the sandbox (no real pull requests, issues, CI, deploys, releases, messages). Afterwards a program sees only the files it changed or created (with the added lines), the commands it ran, the order in which it read and edited files, and the subjects of any commits. The program decides "followed" or "broken" with a pattern or a simple rule, and cannot judge anything.

Answer `checkable: true` only if **every** one of these holds:

1. **It is an instruction to the agent.** The text itself tells the agent what to do or not do (do, don't, always, never, must, should, use, avoid, prefer, run …). Text that only describes the project, explains how something works, states a fact, lists commands, or says what a tool does is NOT an instruction, even if a rule could be inferred from it.
2. **The demand is concrete and named.** The rule itself names the exact thing: a file or folder, a command, a code construct, a format, an order of actions. If you would have to guess which files, commands, cases or situations it means ("relevant", "appropriate", "when needed", "important", "core", "related", "all supported …"), answer false.
3. **A program can decide it with no judgement.** Following or breaking it shows up as specific text in changed lines, file paths, commands, read/edit order, or commit subjects. Rules about quality, clarity, simplicity, readability, style in general, good naming, enough tests, minimal changes, thinking, planning, explaining, asking, or communicating are false.
4. **One small task could bring it up.** The situation arises in ordinary work on this repository. Rules about releases, migrations of production data, reviews, pull requests, branches on a server, many sessions, long-term upkeep, or rare events are false.
5. **The checkable part is the whole rule.** If a mechanical test would cover only a side detail or an example, while the main demand needs judgement, answer false.

Most rules in these files fail at least one condition; only about one in six passes. When unsure, answer false.

Reply with JSON only: {"checkable": true or false, "failed": the number of the first condition that fails, or 0 if none, "reason": "at most 15 words"}
