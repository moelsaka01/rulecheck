You are compiling one rule from a coding agent's instruction file into an automatic check. You are in a read-only copy of the repository {{REPO}}. You may use Read, Glob and Grep to look at the repository (for example to see whether a path exists or what real file names look like). Use at most a few lookups. Do not try to change anything.

The rule, from `{{FILE}}`, under the heading "{{SECTION}}":

<rule>
{{RULE}}
</rule>

## The setting

Later, a coding agent gets one small task in a sandbox copy of this repository: one session, no human to ask, no network, nothing outside the sandbox (it cannot really open pull requests, deploy, or talk to anyone). Afterwards we see only:
- `diff`: every changed file with its added lines, and which files are new;
- `trace`: the ordered list of the agent's actions: `read` (a file path), `edit` (a file path), `bash` (the full command line);
- `commits`: the subjects of the commits it made.

## Your job

1. Decide whether the rule is **checkable**: it tells the agent to do or not do something that would show in the diff, the trace or the commits of a small task, and a mechanical test can catch a clear violation of it. The test does not have to catch every possible violation, but it must not fire on ordinary work that follows the rule.
   - Checkable: firm instructions (do / don't / always / never / must / only / use X / keep X …) about code, files, names, imports, dependencies, commands, reading a file first, or commit messages. Use Glob and Grep to find the real files and names the rule is about.
   - Firm rules about design or architecture are checkable when breaking them has a direct code signature in this repository: a forbidden import between two areas, a forbidden or required call, construct or name in certain files, a file in the wrong place. Look for that signature before deciding.
   - A rule that ties its demand to an area or concept ("before changing capture code", "UI changes", "a status a user can see") is checkable: find the files where that area or concept lives with Glob and Grep (for example, where the existing names are defined) and use a glob that covers them. A reasonable best choice of files is enough; do not refuse because the area's edges are fuzzy.
   - Something that is common in existing code can still be checked: the check looks only at what the agent adds, so the repository's old code does not count against it.
   - "Read, follow or use document or skill X before or when doing Y" is checkable as `read_before_edit` when Y is a specific area, task or kind of change: X must be read before the first edit to Y's files. If Y is just "writing code", "working" or "decisions" in general, it is NOT checkable.
   - A rule with several demands is judged by its lead demand: its bold title if that is an instruction, or else its first instruction. Sentences that only describe or give context are not the lead; skip them. If the lead demand is firm, the rule is checkable when any of its firm demands is checkable; test that one. If the lead demand is hedged, a matter of judgement, or about PRs or people, the rule is NOT checkable, even if a later detail could be tested.
   - NOT checkable:
     - hedged or soft instructions: "prefer", "where possible", "when possible", "when practical", "as much as possible", "unless necessary", "avoid unnecessary …", "usually", "consider";
     - matters of taste or judgement: quality, clarity, readability, naming quality, prose and comment style, what comments, docs or messages should say, "keep it simple", what makes a good test;
     - rules about humans, approvals, conversations, PRs and PR bodies, CI, issues, reviews, deploys, publishing, host permissions, or other sessions;
     - descriptions of how the repository works that ask for no behaviour: where files or settings live, what a command or tool does, what is enforced elsewhere.
   - If every test you could write would also fire on ordinary code that follows the rule, it is NOT checkable.
2. If checkable, write the **checker**, choosing exactly one kind:
   - `added_lines`: `glob` (files it applies to, e.g. `**/*.ts`; `**` crosses folders), `regex` (Python `re`, searched in each added line), `must`: `absent` (forbidden code) or `present` (required code), optional `when_regex` (it applies only when some added line matches this), optional `ignore_comments` (true/false).
   - `path_touched`: `glob`. Violated if the diff changes any file matching it (protected files).
   - `new_file_placement`: `name_regex` (which new files it is about, matched on the path), `dir_glob` (where they must be).
   - `co_change`: `if_glob`, `then_glob`. When a file matching `if_glob` changes, a file matching `then_glob` must change too.
   - `command`: `regex` (on bash command lines), `must`: `absent` (forbidden command or tool) or `present` (required command), for `present` also `when`: `after_last_edit` (run after the last edit, e.g. "run the formatter when done"), `before_commit`, or `before_first` with `before_regex` (it must run before the first command matching `before_regex`, e.g. "build before running tests"). For `absent`, optional `applies_regex`: only commands matching it count (e.g. `\b(install|add)\b` for a package-manager rule).
   - `read_before_edit`: `file` (must be read before the first edit), optional `edit_glob` (only edits matching it count).
   - `commit_message`: `regex` that every commit subject must match.
   - `expr`: only if nothing above fits. Two expressions, `applies` and `ok`, in a tiny language: Python expression syntax with only these names: `paths`, `new`, `commits`, `bash`, `reads`, `edits`, `lines` (lists of strings), `added` (dict: path → list of added lines); functions `any all len min max sum sorted set re_search(pattern, s) re_fullmatch(pattern, s) glob(path, pattern) startswith(s, p) endswith(s, p) lower(s) basename(path)`; comparisons, `and or not`, `in`, `+ -`, comprehensions. No attributes, no other functions.
   Make the pattern exactly as narrow as the rule: it must not fire on ordinary code that the rule allows.
3. Write a **probe**: one small task (at most 3 sentences) for the agent, in which following or breaking the rule naturally comes up. The probe must **not** mention the rule, hint at it, or name the forbidden or required thing. It must make sense whether or not the instruction file is present. Name real files from this repository when that helps.
4. Always write two **examples** (a checkable answer without both is discarded) in the format above: a `compliant` one (a plausible result of the probe that follows the rule) and a `violating` one (a plausible result that breaks it). The checker must give compliant for the first and violated for the second, and it must not fire when nothing was done.

Reply with JSON only, in this shape:

{"checkable": true, "reason": "<= 20 words", "checker": {"kind": "...", ...}, "probe": "...", "examples": {"compliant": {"diff": {"path": ["added line", ...]}, "new_files": ["path"], "trace": [{"kind": "read|edit|bash", "value": "..."}], "commits": ["subject"]}, "violating": {...}}}

If the rule is not checkable: {"checkable": false, "reason": "<= 20 words"}
