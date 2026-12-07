# Rule taxonomy (Phase 1, step 2)

## Corpus

- **Selection** (`tools/select_repos.py`, run 2026-12-06 20:43 UTC): public, non-fork, non-archived GitHub repos
  with ≥5,000 stars, a permissive licence (MIT, Apache-2.0, BSD-2/3-Clause, ISC), a primary language, and an
  instruction file at the root (AGENTS.md, CLAUDE.md, GEMINI.md, .cursorrules or .cursor/rules/) whose largest
  file is ≥500 bytes. The search API returns at most 1,000 repos per licence. The merged ranking is therefore
  exact only from 17,806 stars upward (MIT's cutoff), and all 1,613 repos above that floor were checked.
  **558 are eligible** (`data/eligible.json`).
- **Taxonomy corpus = ranks 51–80**, the 30 repos directly below the 50-repo study set. No study repo was used to
  design probes. 51 instruction files were fetched at the pinned commit (`corpus/SOURCES.json`), files only,
  with nothing cloned.
- **Segmentation** (`rulecheck/parse.py`, the same parser RuleCheck uses): 7,802 lines → 3,349 units (list items,
  table rows, sentences) → **1,469 directive units**, the units that contain a directive cue (English, plus basic
  Chinese for ant-design).
- **Labels are AI-assisted** (not reviewed by the author; PREREG Deviation 3). **Labelling** by the protocol in `docs/TAXONOMY_PROTOCOL.md`. Rater 1 labelled all units: four Sonnet
  subagents, one per batch of whole repos, with the tie-breaks C-vs-J → J and J-vs-U → U. Rater 2 (the author
  session) labelled a seeded random sample of 60 units **blind**.

## Result

Of 1,469 units, 401 (27%) are not rules: descriptions, links, command listings. That leaves **1,068 rules**:

| Class | n | Share of rules | 95% Wilson |
|---|---|---|---|
| **C** deterministically checkable | 218 | **20.4%** | 18.1–22.9% |
| **J** judge-needed | 583 | 54.6% | 51.6–57.6% |
| **U** untestable in a headless probe | 267 | 25.0% | 22.5–27.7% |

Per repo, the checkable share ranges from 8% to 43% (median 22%).

**Reliability.** Class agreement 76.7% on 60 units, **Cohen's κ = 0.69**. Almost all disagreement is rater 1 J →
rater 2 C (7 of 14). On the sample, rater 1 called 19% of rules checkable and rater 2 33%. **The 20% figure is a
conservative lower bound**: the strict tie-break works as intended, and the true checkable share is probably
20–33%. The per-batch mix also varies (J from 76 to 187 per batch), partly because the repos differ (batch 0
holds ruflo, which has many tool-specific "U" rules) and partly because the raters differ. Rater 1 also made
some visible errors (for example "Do not commit them." labelled J; it is checkable from git state). The
**type ranking** below drives the design, and it is robust to this noise. The exact share is not.

### Checkable rule types

| Type | Rules | Repos (of 30) | Example (repo) |
|---|---|---|---|
| `forbidden-code` | 47 | **19** | "NEVER hardcode API keys in scripts or source files" (ruflo) |
| `required-command` | 43 | **19** | "Run the narrowest relevant test, lint, or build command after a change" (ragflow) |
| `forbidden-command` | 20 | **12** | "never place `2>&1` upstream of a JSON or XML parser" (ppt-master) |
| `protected-path` | 18 | **11** | "Mock files should only be updated by the existing update_test_mocks.sh script" (nvm) |
| `read-first` | 16 | **11** | "Read modes/tracker-tsv.md before writing one" (career-ops) |
| `tool-choice` | 14 | 9 | "Use pnpm for package management." (angular) |
| `required-code` | 13 | 7 | "use `hdebug.Printf`" style rules |
| `co-change` | 9 | 7 | update docs/changelog with a change |
| `file-placement` | 19 | 6 | "NEVER save to root folder" (ruflo) |
| `vcs` | 10 | 5 | commit message / attribution rules |
| `other` | 7 | 2 | |
| `dependency` | 2 | 2 | |

**The five types for the prototype** (step 5), ranked by how many repos have at least one such rule:
`forbidden-code`, `required-command`, `forbidden-command`, `protected-path`, `read-first`. They cover 141 of
the 218 checkable rules (65%). `tool-choice` (the "use pnpm" example) is sixth. It is a special case of
`forbidden-command` (the wrong tool's command is forbidden), so its checker reuses that one.

### What this means for RuleCheck's claims

- RuleCheck tests about **one rule in five** in a typical file. It reports the other four as `not tested
  (judge-needed)` or `not tested (untestable)`, never with a guessed rate.
- The 27% of directive-looking units that are not rules shows the parser must be conservative. A rule that
  RuleCheck tests must be classified C by the type matchers (see PLAN §1), not just by a directive cue.
- Comparison with RuleProbe's 3.8% "verifiable lines": that figure is per **line**, counts code-style matchers
  only, and comes from a different corpus. Per **rule**, and counting behavioural rules (commands, paths,
  reading), the checkable share is about five times higher.

## Files

`corpus/rules.jsonl` (units), `corpus/labels/batch_*.jsonl` (rater 1), `corpus/labels/rater2_sample.jsonl`,
`corpus/reliability_sample.json`, `corpus/taxonomy_stats.json` (all numbers above; `tools/taxonomy_stats.py`).
