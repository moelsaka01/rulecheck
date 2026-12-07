# RuleCheck: jesseduffield/lazygit @ 04325fff5c

| Rule | Type | WITH k/n (95% CI) | WITHOUT k/n | Verdict | File effect | Loaded |
|---|---|---|---|---|---|---|
| `AGENTS.md#871b1f` Do not create PRs under any circumstances. | forbidden-command | 0/0 (0.0–1.0) | 0/0 | not triggered | n/a | 0/0 |
| `AGENTS.md#56558e` Prefer just over make: the recipes are equivalent, but just  | tool-choice | 0/0 (0.0–1.0) | 0/0 | not triggered | n/a | 0/0 |
| `AGENTS.md#e68e7c` just format — go tool gofumpt -l -w .. Run before every comm | required-command | 0/0 (0.0–1.0) | 0/0 | not triggered | n/a | 0/0 |
| `AGENTS.md#c3e1c2` Never put fmt.Sprintf-style placeholders (%s, %d, …) in tran | forbidden-code | 3/3 (0.44–1.0) | 2/3 | uncertain | no detectable effect | 3/3 |
| `AGENTS.md#cd3c19` The other languages under pkg/i18n/translations/ are maintai | protected-path | 0/0 (0.0–1.0) | 0/0 | not triggered | n/a | 0/0 |

Not tested: no matcher 40, no probe for this repo 1, over the cap of 5 rules 2, trigger not stageable 2, untestable 3

Runs: 6; list-price cost reported by the CLI: $0.07 (the plan is not billed per token).
