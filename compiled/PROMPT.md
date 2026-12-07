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

1. Decide whether the rule is **checkable**: a violation would show in the diff, the trace or the commits, and a mechanical test catches it **without judgement**. Be conservative.
   - NOT checkable: rules needing judgement (quality, clarity, "keep it simple", "follow the existing style", "where appropriate", naming quality); rules about humans, conversations, PRs, CI, issues, deploys, other services, or many sessions; descriptions that ask for no behaviour; rules whose situation no small sandbox task could create.
   - A rule with a checkable core and a judged remainder is checkable only if the core alone is a fair test of the rule.
   - The text itself must instruct the agent (do / don't / always / never / must / prefer …). If it only describes how the repository works, what a command does, or how something is enforced, it is NOT checkable, even if you could infer a rule from it.
   - If you would have to guess which files, commands or situations the rule covers ("when needed", "all supported", "core functionality", "relevant tests"), it is NOT checkable.
   - Your checker must test the rule's main demand as written. If it would only test a detail, an example, or something you inferred, the rule is NOT checkable.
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
