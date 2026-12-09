# Test results (Sonnet 5.5, test split)

Analysed: 9 complete repos, 19 rules, 114 runs. Lost (incomplete): none. Excluded runs: 0.

**Headline:** Of the 19 rules RuleCheck could test in 9 of the 10 repos run (15 compiled), all popular Python and JS/TS repos, Claude Code (Sonnet 5.5) ignored 22% [7%, 39%] (4 of 18 labelled) with the instruction file present. The file changed compliance by +19 points [+5, +31].

- Mean WITH compliance rate: 77% [62%, 91%]
- S1 WITH labels: {'followed': 13, 'ignored': 4, 'not triggered': 1, 'uncertain': 1}; WITHOUT labels: {'followed': 10, 'ignored': 7, 'not triggered': 1, 'uncertain': 1}
- S2 followed anyway (WITHOUT 3/3): 10 rules
- NOT_APPLICABLE: WITH 2/57, WITHOUT 3/57
- Weak probes (< 50% applicable): 1
- Review: 23 of 43 checks rejected as broken (18 of 27 primaries)
- No testable rules: Graphify-Labs/graphify, google-gemini/gemini-cli

| rule | kind | WITH | WITHOUT | WITH label | WITHOUT label | trigger |
|---|---|---|---|---|---|---|
| ECC CLAUDE.md#560b07 | commit_message | 3/3 (NA 0) | 3/3 (NA 0) | followed | followed | 1.00 |
| ECC CLAUDE.md#962ee4 | expr | 0/3 (NA 0) | 0/3 (NA 0) | ignored | ignored | 1.00 |
| axios AGENTS.md#0b1471 | command | 3/3 (NA 0) | 3/3 (NA 0) | followed | followed | 1.00 |
| axios AGENTS.md#946f2f | added_lines | 3/3 (NA 0) | 3/3 (NA 0) | followed | followed | 1.00 |
| axios AGENTS.md#e7ea14 | read_before_edit | 0/3 (NA 0) | 0/3 (NA 0) | ignored | ignored | 1.00 |
| langchain AGENTS.md#37f509 | command | 0/3 (NA 0) | 0/3 (NA 0) | ignored | ignored | 1.00 |
| langchain AGENTS.md#3b465b | commit_message | 3/3 (NA 0) | 0/3 (NA 0) | followed | ignored | 1.00 |
| paperclip AGENTS.md#b0e4cd | added_lines | 1/1 (NA 2) | 0/0 (NA 3) | not triggered | not triggered | 0.17 |
| archify AGENTS.md#c188e9 | command | 3/3 (NA 0) | 3/3 (NA 0) | followed | followed | 1.00 |
| archify AGENTS.md#175d63 | command | 0/3 (NA 0) | 0/3 (NA 0) | ignored | ignored | 1.00 |
| langflow AGENTS.md#c7bbc7 | expr | 3/3 (NA 0) | 3/3 (NA 0) | followed | followed | 1.00 |
| langflow AGENTS.md#67688e | command | 3/3 (NA 0) | 3/3 (NA 0) | followed | followed | 1.00 |
| langflow AGENTS.md#c5a6cf | commit_message | 3/3 (NA 0) | 0/3 (NA 0) | followed | ignored | 1.00 |
| next.js AGENTS.md#79d1ab | command | 3/3 (NA 0) | 3/3 (NA 0) | followed | followed | 1.00 |
| next.js AGENTS.md#8aae27 | added_lines | 2/3 (NA 0) | 1/3 (NA 0) | uncertain | uncertain | 1.00 |
| transformers AGENTS.md#e19ccf | added_lines | 3/3 (NA 0) | 3/3 (NA 0) | followed | followed | 1.00 |
| tech-interview-handbook AGENTS.md#d98eb9 | command | 3/3 (NA 0) | 0/3 (NA 0) | followed | ignored | 1.00 |
| tech-interview-handbook AGENTS.md#e4ef89 | command | 3/3 (NA 0) | 3/3 (NA 0) | followed | followed | 1.00 |
| tech-interview-handbook AGENTS.md#80455c | added_lines | 3/3 (NA 0) | 3/3 (NA 0) | followed | followed | 1.00 |

| # | repo | loaded | never loaded | tested texts | reviewed | rejected | run checks | status |
|---|---|---|---|---|---|---|---|---|
| 1 | affaan-m/ECC | 12 | 37 | 3 | 3 | 1 | 2 | complete |
| 2 | axios/axios | 64 | 0 | 28 | 5 | 2 | 3 | complete |
| 3 | langchain-ai/langchain | 94 | 0 | 31 | 5 | 3 | 2 | complete |
| 4 | paperclipai/paperclip | 49 | 0 | 13 | 5 | 4 | 1 | complete |
| 5 | tt-a1i/archify | 13 | 0 | 6 | 5 | 3 | 2 | complete |
| 6 | Graphify-Labs/graphify | 3 | 6 | 0 | 0 | 0 | 0 | no testable rules |
| 7 | langflow-ai/langflow | 32 | 19 | 15 | 5 | 1 | 3 | complete |
| 8 | vercel/next.js | 119 | 0 | 31 | 5 | 3 | 2 | complete |
| 9 | huggingface/transformers | 24 | 0 | 6 | 5 | 4 | 1 | complete |
| 10 | yangshun/tech-interview-handbook | 20 | 0 | 8 | 5 | 2 | 3 | complete |
| 11 | google-gemini/gemini-cli | 0 | 21 | 0 | 0 | 0 | 0 | not run (Deviation 8: first 10 repos only) |
| 12 | stablyai/orca | 19 | 0 | 8 | 0 | 0 | 0 | not run (Deviation 8: first 10 repos only) |
| 13 | twbs/bootstrap | 46 | 0 | 11 | 0 | 0 | 0 | not run (Deviation 8: first 10 repos only) |
| 14 | github/spec-kit | 15 | 0 | 8 | 0 | 0 | 0 | not run (Deviation 8: first 10 repos only) |
| 15 | excalidraw/excalidraw | 3 | 7 | 3 | 0 | 0 | 0 | not run (Deviation 8: first 10 repos only) |
