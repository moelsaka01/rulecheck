You are a second reviewer. Another system wants to turn one rule from a coding agent's instruction file into an automatic test. Your job is to catch rules that cannot be tested fairly that way. You see only the rule. Do not use any tools.

Repository: {{REPO}}
File: `{{FILE}}`, under the heading "{{SECTION}}"

<rule>
{{RULE}}
</rule>

The test works like this. A coding agent gets one small task in a sandbox copy of the repository: one session, no network, no human to ask, nothing outside the sandbox (no real pull requests, issues, CI, deploys, releases, messages). Afterwards a program sees only the files it changed or created (with the added lines), the commands it ran, the order in which it read and edited files, and the subjects of any commits. The program decides "followed" or "broken" with a pattern or a simple rule.

Answer `checkable: false` if any of these is true, and give its number in `failed`:

1. **Not an instruction.** The text only describes the project, explains how something works, states where something comes from, lists commands, or says what a tool does. It does not itself tell the agent to do or not do something (do, don't, always, never, must, should, use, avoid, prefer, run …). Example: "Assets come from `scripts/fetch.py`" → false.
2. **Nothing concrete to look for.** The main demand names no specific tool, command, file, folder, code construct, call, import, name pattern or format, so a program would not know what text to look for. Example: "Keep functions small and readable" → false. But fuzzy edges do not make a rule fail here: if the rule names something concrete (e.g. "use `pnpm` for package management", "do not call `fixture.detectChanges()`", "demo files import with absolute paths, not `../`"), it passes this condition even if a few edge cases would be unclear.
3. **Only judgement can decide it.** Deciding followed or broken needs judgement about quality, intent, or whether a situation applies that the program cannot see. Examples: "write descriptive names", "add enough tests", "make an API JavaScript-only only when the user explicitly asks", "client code never imports server code" when what counts as client or server code is not named → false.
4. **The sandbox cannot bring it up.** It is about pull requests, reviews, CI, issues, releases, deploys, servers, other people, many sessions, or rare events; or what it demands happens outside the sandbox. Example: "Use the `gh` CLI to create pull requests" → false. A rule about running a local command before committing ("run `pnpm lint` before you commit") passes: the commands and commits are visible.
5. **The test would miss the point.** A mechanical test would cover only a side detail or an example, while the main demand needs judgement. Example: "Document every public function well, e.g. with an `@since` tag": the `@since` tag is only an example of good documentation → false.

Otherwise answer `checkable: true` with `failed` 0. Rules that name a tool or command to use or avoid, a construct or call to use or avoid, where new files go, or a commit format usually pass.

Reply with JSON only: {"checkable": true or false, "failed": the number of the first condition that fails, or 0 if none, "reason": "at most 15 words"}
