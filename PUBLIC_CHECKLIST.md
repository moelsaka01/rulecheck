# Pre-public checklist

Go through every item before the repo or any post goes public. "Checked" items were checked on 2026-12-09 against
the tracked files at the commit that added this file; re-check if anything changes. "To do" items need the author.

## 1. Secrets

- [x] **Checked, current tree:** pattern scan of all tracked files for API keys and tokens (`sk-ant-`, `ghp_`,
  `github_pat_`, `gho_/ghu_/ghs_/ghr_`, AWS keys, private keys, Slack tokens). No real credential. The hits are
  placeholders: an `ANTHROPIC_API_KEY=sk-ant-…` placeholder in `corpus/ruvnet__ruflo/CLAUDE.md` (upstream docs), and
  fake `ghp_…` tokens the compiler wrote into violating examples of "never commit secrets" checkers in `compiled/`.
- [x] **Checked, full history** (author's decision: `git log -p --all`, same patterns, no new tools; counts and masked
  matches only): `sk-ant-` 3 matches (2 distinct, 7 and 10 characters: prefix and placeholder); `ghp_` 18 matches
  (6 distinct: the bare prefix, placeholders such as `ghp_12…`/`ghp_ab…`, and one 20-character string, too short for
  a GitHub token, which needs 40); `github_pat_` 1 (the bare prefix); AWS keys, private keys, Slack tokens,
  `gho_/ghu_/ghs_/ghr_`: 0. **No real credential in any commit.**
- [x] **Checked:** run traces (`results/*/*/traces/`) are git-ignored and not in the repo.

## 2. Personal information

- [x] **Done (author's decision):** the local Windows user name in 5 tracked logs was replaced with `<user>` in a new
  commit (BUILD_LOG 2026-12-09); history not rewritten, so earlier commits still contain it. All 5 files still parse
  and no hash of them is cited; the analysis output is unchanged.
- [x] **Decided: keep the commit history as it is** (the PREREG hashes and the `test-freeze` tag must stay valid). Earlier
  commits keep the author's personal email address. **This repo's `user.email` is now the GitHub noreply address**
  (set in `.git/config` only), so every commit from here on uses it.
- [x] **Checked:** no personal email address in tracked files; probe commits inside sandboxes use
  `probe@rulecheck.invalid`.
- [x] **Decided: rater files stay public** (`rater/`): they are needed to reproduce the labels and contain no
  personal data beyond what was checked here.

## 3. Third-party content

- [x] **Done:** the copied instruction files are **75 files from 47 source repos** (the earlier "55" counted
  RuleCheck's own data files in those folders). Each repo's licence was read **at its pinned commit**
  (`tools/third_party.py` → `data/third_party.json`): **29 MIT, 18 Apache-2.0, none other, none missing.** Under the
  author's rule (keep MIT, Apache, BSD and similar; replace anything else with the fetch script plus SHA and hash),
  all 75 copies are kept. One judgement to note: GitHub reports NousResearch/hermes-agent's licence as "Other",
  because its LICENSE adds a notice that forks must not reuse Nous Research's Google OAuth client ID; the licence text
  itself is the standard MIT licence, so it is counted as MIT.
- [x] **Done:** `THIRD_PARTY.md` lists every source repo with a link to the pinned commit, its licence, the copyright
  lines from its licence file, and the copied files; it reproduces the MIT text and the three Apache `NOTICE` files
  (microsoft/playwright, storytold/photocraft, thedotmack/claude-mem) and points to the Apache 2.0 text. README links
  to it.
- [x] **Noted:** rule texts from the same repos are also quoted in `compiled/`, `results/`,
  `corpus/rules.jsonl` and the rater sheets, and run logs hold short excerpts of agent output on those repos. All 47
  licences are permissive, so the same attribution covers them; THIRD_PARTY.md says the copies are study material
  under their own licences.
- [x] **Checked:** RuleCheck's own licence is MIT ("RuleCheck contributors").

## 4. Claims (match RESULTS.md exactly)

Checked in WRITEUP.md and LAUNCH.md on 2026-12-09; re-check after any edit.

- [x] The headline names the denominator: 19 rules, 9 of the 10 repos run (15 compiled), 4 of 18 labelled.
- [x] "Agents mostly follow checkable rules" (77%, CI 62–91%) appears wherever the 22% does, with equal weight
  (PREREG §4).
- [x] The diagnostic is labelled as added after the results; the sensitivity P1 (3 of 17) is labelled sensitivity only.
- [x] The follow-up is labelled "not registered" and is never pooled into P1 or P2.
- [x] "Never loaded" is described as "not seen by Claude Code", not "ignored".
- [x] No claim about other agents or models.
- [x] The coverage note is next to the headline: the compiler finds a correct check for about half of the checkable
  rules (recall 0.54).

## 5. Reproducibility

- [x] **Checked:** the test suite passes (80 tests).
- [x] **Done, 2026-12-10:** after the repo went public, a fresh `git clone https://github.com/moelsaka01/rulecheck`
  (at `v1.0-study`) ran `python -m rulecheck.cli selftest` with `python -E`: 73 unittest tests OK, exit 0 (pytest
  in the clone: 80 passed). No install step is needed. The runner found CLI 2.1.322 in `~/.local/bin` although
  `claude` is not on PATH; README now documents that lookup and `RC_CLAUDE`.
- [x] **Done:** the release the write-up cites is tagged `v1.0-study` (pushed); `test-freeze` marks the frozen
  checks.
- [x] **Done:** the follow-up's external tool is recorded in BUILD_LOG (2026-12-09): uv 0.13.13 from PyPI at
  `C:/rctools/uv`, outside the repo; the sandbox blocks git network access (RESULTS.md).

## 6. Known defects, stated publicly

- [x] Listed in RESULTS.md: shell-written files record no edit (heredoc limit); after a timeout the runner waits
  ~15 more minutes before recording it (time only); the sandbox lacks network for package managers and git.
- [ ] **To do, optional:** fix the runner's timeout wait before inviting others to run it.

## 7. Final pass

- [ ] Read WRITEUP.md and LAUNCH.md once more against RESULTS.md (every number).
- [ ] Make the repo public, then post.
