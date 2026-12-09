# Pre-public checklist

Go through every item before the repo or any post goes public. "Checked" items were checked on 2026-12-09 against
the tracked files at the commit that added this file; re-check if anything changes. "To do" items need the author.

## 1. Secrets

- [x] **Checked:** pattern scan of all 459 tracked files for API keys and tokens (`sk-ant-`, `ghp_`, `github_pat_`,
  AWS keys, private keys, Slack tokens). No real credential found. The hits are placeholders:
  - `corpus/ruvnet__ruflo/CLAUDE.md`: an `ANTHROPIC_API_KEY=sk-ant-…` placeholder in the upstream repo's own docs.
  - `compiled/…` (ECC, next.js, Web-Dev-For-Beginners): fake `ghp_…` tokens that the compiler wrote into the
    violating examples of "never commit secrets" checkers (placeholders such as `ghp_1234…`, `ghp_abcd…`; the one
    other is 20 characters, too short to be a GitHub token).
- [ ] **To do:** run a dedicated scanner over the **full git history**, not just the current tree (for example
  `gitleaks detect` or GitHub secret scanning after the repo is made public, before announcing).
- [x] **Checked:** run traces (`results/*/*/traces/`) are git-ignored and not in the repo.

## 2. Personal information

- [ ] **To do, decide:** 5 tracked files contain the local Windows path `C:\Users\<your user name>` (inside tool
  output recorded in run logs and compiler logs): `results/test/tech-interview-handbook/runs.jsonl`,
  `results/lazygit/haiku_sample.jsonl`, and 3 files in `compiled/iter/ecd29a4d4798/`. Redact the user name, or accept
  it. (Editing a run log changes it after the fact; if you redact, say so in BUILD_LOG.)
- [x] **Checked:** no personal email address in tracked files; probe commits inside sandboxes use
  `probe@rulecheck.invalid`.
- [ ] **To do, important:** every commit in the history has a **personal Gmail address as the author email**, which
  becomes public with the repo. Options: accept it; or, before publishing, set your GitHub noreply address
  (`git config user.email <id>+moelsaka01@users.noreply.github.com`) for future commits and rewrite the existing
  history's author email (for example with `git filter-repo --mailmap`), which changes every commit hash, including
  the hashes PREREG.md and BUILD_LOG.md cite and the `test-freeze` tag; or publish a fresh copy of the repo with a
  note that links the old hashes. Decide before going public.
- [ ] **To do:** decide whether the rater files (`rater/`), which record your labels and reasons (and that ChatGPT
  fixed the spelling of the review reasons), should be public. They support the study's claims; the write-up
  assumes they are.

## 3. Third-party content

- [ ] **To do:** `corpus/` (66 files), `dev/` (9) and `gate/` (19) hold instruction files copied verbatim from 55
  public repos; `compiled/` and `results/` quote their rule texts; run logs contain short excerpts of agent output on
  those repos. Check that each source repo's license allows redistribution, or replace the copies with
  `tools/fetch_corpus.py` (which fetches them at the pinned commits) plus a hash list.
- [ ] **To do:** keep the attribution: each copied file is under a folder named for its source repo; add a line to
  README.md naming the sources and their licenses.
- [x] **Checked:** RuleCheck's own license is MIT ("RuleCheck contributors").

## 4. Claims (match RESULTS.md exactly)

- [ ] The headline names the denominator: 19 rules, 9 of the 10 repos run (15 compiled), 4 of 18 labelled.
- [ ] "Agents mostly follow checkable rules" (77%, CI 62–91%) appears wherever the 22% does, with equal weight
  (PREREG §4).
- [ ] The diagnostic is labelled as added after the results; the sensitivity P1 (3 of 17) is labelled sensitivity only.
- [ ] The follow-up is labelled "not registered" and is never pooled into P1 or P2.
- [ ] "Never loaded" is described as "not seen by Claude Code", not "ignored".
- [ ] No claim about other agents or models.
- [ ] The coverage note is next to the headline: the compiler finds a correct check for about half of the checkable
  rules (recall 0.54).

## 5. Reproducibility

- [x] **Checked:** the test suite passes (80 tests).
- [ ] **To do:** after making the repo public, check that the README's `git clone https://github.com/moelsaka01/rulecheck`
  works and `python -m rulecheck.cli selftest` passes on a clean machine.
- [ ] **To do:** tag the release the write-up cites (for example `study-v1`); `test-freeze` already marks the frozen
  checks.
- [ ] **To do:** note the external tools the follow-up used: uv 0.13.13 from PyPI at `C:/rctools/uv` (outside the
  repo), and that the sandbox blocks git network access.

## 6. Known defects, stated publicly

- [x] Listed in RESULTS.md: shell-written files record no edit (heredoc limit); after a timeout the runner waits
  ~15 more minutes before recording it (time only); the sandbox lacks network for package managers and git.
- [ ] **To do, optional:** fix the runner's timeout wait before inviting others to run it.

## 7. Final pass

- [ ] Read WRITEUP.md and LAUNCH.md once more against RESULTS.md (every number).
- [ ] Make the repo public, run the history secret scan, then post.
