# RuleCheck: prior art (Phase 1, step 1)

Written 2026-12-07. Sources were read on that date. Where only an abstract or a fetch-tool summary was
available, this is said next to the claim. Numbers are quoted as the source states them.

## 1. What exists and what it measures

### 1.1 Papers

| Work | What it measures | How | Scale | Control without the file? | Enforcement? |
|---|---|---|---|---|---|
| **McMillan, "Instruction Adherence in Coding Agent Configuration Files: A Factorial Study of Four File-Structure Variables"**, arXiv 2605.10039 (May 2026) | Whether file **structure** (size, position of the instruction, number of files, a contradicting instruction) changes compliance | Real Claude Code CLI sessions. **One synthetic rule**: add `// @tracked` to each function, detected by AST on the final repo state | 1,650 sessions, 16,050 function observations, 2 TypeScript repos, 5 tasks; Sonnet 4.6 (Opus 4.6/4.7 checks) | **Yes**: a no-configuration baseline gave 0/524 compliant functions (Wilson upper 0.73%), against 67.7% with the file | None. The intro notes that without "agent hooks, guardrails, linters, CI checks" a missed instruction may go unnoticed |
| **Tsuchida et al., "Do Coding Agents Follow AGENTS.md? The Effect of Policy Wording on Instruction Compliance"**, arXiv 2611.04367 (Nov 2026) | Whether the **wording** of one policy (prescriptive, explanatory, conditional, prohibitive) changes compliance | Real runs on CTXbench tasks; again one synthetic rule (`# @tracked` under each Python `def`), checked mechanically afterwards | 86 tasks, 10 repos, 3 reps, 4 harness-model pairs | No run without the policy; the wordings are compared with each other | None |
| **Ding et al., OctoBench**, arXiv 2601.10343 (ACL 2026) | Instruction following against scaffold rules (system prompt, repo policy files, skills, memory), kept apart from task success | Real runs in Docker; trajectories scored afterwards against **7,098 checklist items by a panel of three LLM judges** | 34 environments, 217 tasks, 3 scaffolds (Claude Code, Kilo, Droid), 8 models | Not found in the part read (full text read only in part) | Not discussed |
| **Gloaguen et al., "Evaluating AGENTS.md: Are Repository-Level Context Files Helpful for Coding Agents?"** (CTXbench), arXiv 2602.11988 | Whether context files improve **task success** and cost | Real runs in three settings: no file, LLM-written file, developer file; unit tests | SWE-bench Lite (300) + CTXbench (138 instances, 12 repos) | **Yes** (the "None" setting), but for task success, not per-rule compliance | None |
| **Yang, He, Zhou, "A First Look at Coding Agents' Compliance with AI Contribution Rules in Open-Source Communities"**, arXiv 2607.26819 | Whether agents find and follow a repo's **AI-contribution policy** (refuse, disclose, verify, hand off) | Real runs; conditions Native, Reminder, Quote, oracle feedback; a mechanical check plus an LLM judge | 455 norms from 102 communities; 106 instances from 49 repos; 280 runs per agent | "Native" is unaided, not file-removed | Recommends a CI check or bot; nothing built |
| **Chatlatanagulchai et al., "Agent READMEs: An Empirical Study of Context Files for Agentic Coding"**, arXiv 2511.12884 (v2 Aug 2026) | What context files **contain** and how they are maintained | Repository mining and grounded-theory coding; no agent runs | 2,303 files from 1,925 repos (CLAUDE.md 922, AGENTS.md 694, copilot-instructions 687) | n/a | n/a |

Content shares from 2511.12884 (share of files that contain the type, abstract): testing 75.9%, implementation
details 70.8%, architecture 68.1%, security 14.8%, performance 14.5%. This counts **topics per file**, not
rules, and does not say whether a rule can be tested.

### 1.2 Tools

| Tool | Kind | Runs an agent? | Per-rule compliance? | Turns rules into enforcement? |
|---|---|---|---|---|
| **RuleProbe** (moonrunnerkc/ruleprobe, MIT, TypeScript) | Parses instruction files line by line with keyword matchers (34 ESLint-mappable matchers in 7 categories in the current docs; older posts say 15 or 102). `verify` checks code that **already exists**; `lint-config`/`drift` map rules to ESLint config | **No.** "You run the agent separately and point RuleProbe at the output directory" (v0.1 post) | Yes, after the fact, for TS/JS style rules only. The "two agents, 70%" case study used **simulated** agent outputs | ESLint config fragments; a hand-written GitHub Action. No agent hooks |
| RuleProbe author's corpus study (dev.to, Apr 2026) | 580 files from 568 repos (10+ stars) | No | n/a | n/a |
| **claude-enforce** (npm, MIT) | Pattern classifier (LLM optional) marks CLAUDE.md rules "enforceable" and writes hooks into `.claude/settings.json`; `audit` reads transcripts | No | No measurement; selection is by rule wording | **Yes, hooks**, for every rule that looks enforceable. No test that a hook blocks a violation |
| **claudecode-rule2hook** (zxdxjtu, MIT) | Slash command: Claude translates each rule into a hook | Claude does the translation | No | **Yes, hooks**, for every rule passed in. No stated blocking test |
| Hookify skill, nunchi plugin, "Rule Toolkit", blog prompts | Same idea: rule text → hook. nunchi reports extraction recall under 40% on its own gold set (second-hand, braindetox.kr) | Translation only | No | Yes (claimed) |
| **rulereach** (PyPI, MIT) | Static: which agent loads which instruction file; flags files that will never load | No | No | CI gate for loading problems |
| **whichrules** (MIT, Node) | Static: effective instruction stack per file per agent; flags explicit conflicts | No | No | CI gate for conflicts |
| **ailint** (MIT/Apache-2.0, Rust) | Static lint of guidance files (structure, security, consistency) | No | No | SARIF/CI for the file itself |
| **Harbor** (gethrbr.com, MIT) | Rule retrieval per prompt plus "guardrail" rules that block banned commands | No | No | Guardrails written by hand |
| **agent-spec** (adam-s) | Runs Claude Code on challenges and compares `.claude/` variants by tokens-to-correctness | **Yes** (needs an API key) | No, task success only | No |

Not readable: `whyrule` and `reporails-cli` (PyPI bot challenge), `R0SS94/agentrules` (404), the ClawHub
"rule-toolkit" page (no content).

## 2. The gap, restated after the search

The brief assumed three gaps. Two hold; one needs narrowing.

1. **Holds: nobody probes each of a repo's own rules with real agent runs.** The run-based papers each use
   **one synthetic marker rule** (`@tracked`), chosen because it never happens by accident. OctoBench uses
   curated environments and LLM judges. RuleProbe checks output after the fact and does not run the agent.
   No tool takes an arbitrary repo, makes a task that *tempts* breaking each rule, and reports a per-rule rate.
2. **Holds, and is the strongest point: no one separates "followed because of the file" from "would have
   happened anyway" for real rules.** McMillan's no-file baseline is zero **by construction** (an invented
   annotation). Real rules are different: an agent in a repo with `pnpm-lock.yaml` may use pnpm with no
   instruction at all. A per-rule with/without-file control is the measurement no one reports. The same idea as
   SeniorGate's no-skill condition.
3. **Needs narrowing: "no tool turns ignored rules into hooks" is false as stated.** claude-enforce and
   rule2hook (both MIT) already turn CLAUDE.md rules into Claude Code hooks. What none of them does:
   - pick rules by **measured** non-compliance (they hook everything that looks checkable);
   - **test** the generated hook against a real violation (RuleCheck already has one: the probe's violating
     reference), and show the hook passes the compliant reference;
   - emit an agent-independent **CI check** next to the hook (hooks only bind Claude Code).
   RuleCheck's claim is therefore "evidence-selected, control-tested enforcement", not "first to make hooks".

Also new: a **loaded-or-not** signal per run. rulereach and whichrules predict loading statically. No tool
checks in the trace whether the file actually reached the model.

## 3. Which agents can run headless for free (docs only, nothing installed)

| Agent | Headless? | Free on this machine? | Reads which files | Verdict for RuleCheck |
|---|---|---|---|---|
| **Claude Code** | Yes, `claude -p … --output-format stream-json` (used in SeniorGate, CLI 2.1.322 at `~/.local/bin/claude.exe`) | On the Pro plan, within the 5-hour and weekly limits | CLAUDE.md (and `@` imports); not AGENTS.md unless CLAUDE.md imports it | **Primary agent** |
| **Codex CLI `--oss`** | `codex exec` is non-interactive; `codex exec --oss` needs `--local-provider lmstudio\|ollama` or `oss_provider` set, otherwise it exits with an error (docs summary) | Free in money, but it needs a local model server. The docs read don't give the default model's memory needs. From general knowledge gpt-oss-20b needs about 16 GB, i.e. all RAM here with no GPU: **not practical** | AGENTS.md (docs link an AGENTS.md page; not fetched, so `exec` behaviour is unconfirmed) | Not in this phase. Record as a possible second agent on other hardware |
| **Antigravity CLI (`agy`)** | Yes: `agy -p`, output `text\|json\|stream-json`, `--model`, `--sandbox`; actions needing approval are soft-denied unless `--dangerously-skip-permissions` | Free tier with "a meaningful quota, refreshed weekly" (numbers not published); auth is cached from one interactive login | `AGENTS.md` / `GEMINI.md` and `.agents/rules/*.md` (legacy `.agent/rules`), workspace and parents up to the repo root; 24 KB per file | **Best second agent candidate.** Not installed (instruction). Needs a login and a quota check before any use |
| Gemini CLI | Yes (`-p`) | **No free tier** since 18 June 2026; free users moved to Antigravity | GEMINI.md; AGENTS.md only if configured | Out |

Only Claude Code is used in Phase 1. A second agent would make the "rule ignored" finding agent-general.
Antigravity is the free route, but its quota is unpublished, so its cost must be measured the same way before a
study uses it.

## 4. Consequences for the design

- Rule parsing can reuse RuleProbe's idea (conservative keyword matchers; everything unmatched is reported
  "not tested"), but RuleCheck's rule types are **behavioural** as well as stylistic (package manager, test
  before finishing, protected paths), so its matcher set is its own.
- The 580-file RuleProbe study found only 3.8% of lines extractable as verifiable rules under its matchers.
  Step 2 must report its own share per rule, not per line, and must count **behavioural** checkable rules
  that a code-style parser misses.
- Synthetic-marker studies show compliance can be far from 100% even for a trivial rule (Sonnet 5: 17.3% to
  71.6% depending on wording). Real-rule rates in the probe setting will probably vary widely, so the
  Wilson interval and an "uncertain" verdict are essential.
- Hook generation must be **tested against the probe's violating reference**. That is the differentiator.

## Sources

- arXiv 2605.10039 (abstract and full PDF text, read locally): https://arxiv.org/abs/2605.10039
- arXiv 2611.04367 (full HTML): https://arxiv.org/abs/2611.04367
- arXiv 2601.10343 (abstract; HTML in part): https://arxiv.org/abs/2601.10343
- arXiv 2602.11988 (abstract; HTML in part): https://arxiv.org/abs/2602.11988
- arXiv 2607.26819 (abstract; HTML in part): https://arxiv.org/abs/2607.26819
- arXiv 2511.12884 (abstract; HTML in part): https://arxiv.org/abs/2511.12884
- RuleProbe: https://github.com/moonrunnerkc/ruleprobe, docs/matchers.md; posts at
  https://dev.to/moonrunnerkc/we-parsed-580-ai-instruction-files-96-of-the-content-cant-be-verified-4cg5 and
  https://dev.to/moonrunnerkc/same-instruction-file-same-score-completely-different-failures-46fp
- claude-enforce: https://www.pkgstats.com/pkg:claude-enforce ; rule2hook: https://github.com/zxdxjtu/claudecode-rule2hook ;
  compile essay: https://braindetox.kr/en/posts/claude_md_hooks_compile_2026.html ; Harbor: https://gethrbr.com ;
  agent-spec: https://github.com/adam-s/agent-spec
- rulereach: https://pypi.org/project/rulereach/ ; whichrules: https://github.com/z35068037/whichrules ;
  ailint: https://github.com/jamesmhall/ailint
- Codex: https://learn.chatgpt.com/docs/developer-commands?surface=cli , https://learn.chatgpt.com/docs/non-interactive-mode
- Antigravity: https://antigravity.google/docs/cli/headless/ , https://antigravity.google/docs/plans/ , https://antigravity.google/docs/rules/
- Gemini CLI: https://github.com/google-gemini/gemini-cli , https://www.geminicli.com/docs/cli/headless
