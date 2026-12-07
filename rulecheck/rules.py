"""Type matchers: decide whether RuleCheck tests a rule, and extract the probe/checker parameters.

`match(rule_text, repo_files)` returns ("tested", type, params) or ("not tested", reason, {}). `repo_files` is the list
of repo-relative posix paths (None = no repo, used for measuring matcher precision on the corpus; existence checks
are then skipped). Conservative by design: a rule is tested only if a matcher accepts it AND its parameters are
concrete.
"""
from __future__ import annotations

import fnmatch
import re

from . import generic
from . import lexicon as L

BACKTICK = re.compile(r"`([^`]+)`")
PATHISH = re.compile(r"(?<![\w@])((?:\.{0,2}/)?[\w.-]+(?:/[\w.*{}-]+)+/?|[\w.-]+\.(?:md|json|ya?ml|toml|lock|go|ts|js|py|rs|mjs|txt))(?![\w/])")


def _norm(t: str) -> str:
    return re.sub(r"\s+", " ", t).strip()


def _paths(text: str) -> list[str]:
    cands = [b for b in BACKTICK.findall(text) if "/" in b or PATHISH.fullmatch(b)] + PATHISH.findall(text)
    out = []
    for c in cands:
        c = c.strip().strip("`'\",:;()").rstrip(".")
        if c.startswith("./"):
            c = c[2:]
        if c and not c.startswith("http") and " " not in c and c not in out:
            out.append(c)
    return out


def _glob_for(p: str) -> str:
    return p.rstrip("/") + "/**" if p.endswith("/") or "." not in p.rsplit("/", 1)[-1] else p


def _existing(glob: str, files) -> list[str]:
    if files is None:
        return ["?"]
    g = glob.replace("**", "*")
    return [f for f in files if fnmatch.fnmatch(f, g) or f.startswith(glob.rstrip("*").rstrip("/") + "/")]


# triggers a sandbox cannot stage. Being *maintained* by an external system (translations synced by Crowdin) is
# the reason for a protected path, not a trigger, so such words are not listed.
EXTERNAL = re.compile(r"\b(pull requests?|prs?|merge[ds]?|merging|releases?|releasing|issues?|triag\w*|"
                      r"dependabot|reviewers?|deploy\w*|operator)\b", re.I)
EDIT = r"\b(edit|modify|change|touch|write|update|hand-?edit|alter|regenerate)(s|d|ed|es|ing)?\b"
# the bare verb: "never write X" is an instruction, "never writes X" describes something else
EDIT_BASE = r"\b(?:edit|modify|change|touch|write|update|hand-?edit|alter|regenerate)\b"


# An imperative prohibition: at the start of the rule or of a clause, so "updates don't change it" (a statement
# about something else) is not read as an instruction to the agent.
IMPER = r"(?:^|[.;:!?(\u2014\u2013,]\s*|\s-\s+|\b(?:and|but|so|please|you)\s+)"
STRICT_PROHIBIT = r"(?:never|don't|do not|must not|mustn't|should not|shouldn't|avoid)"
ADVERB = r"(?:(?:ever|directly|manually|accidentally|yourself)\s+)?"
BREAK = "[^.;:!?()\u2014\u2013]"   # characters inside one clause
PRONOUN = r"(?:it|them|these|those|this (?:file|directory|folder)|these files|that file|those files)"


def _ordered(low: str, a: str, b: str, gap: int) -> bool:
    """a, then b, within gap characters of the same clause."""
    return bool(re.search(rf"(?:{a}){BREAK}{{0,{gap}}}?(?:{b})", low))


def _near(low: str, a: str, b: str, gap: int) -> bool:
    return bool(re.search(rf"(?:{a}).{{0,{gap}}}(?:{b})", low) or re.search(rf"(?:{b}).{{0,{gap}}}(?:{a})", low))


def match(text: str, files=None, plain_text: str | None = None):
    t = _norm(plain_text or text)        # keeps `backticks`: used to extract paths and commands
    tc = t.replace("`", "")              # cue matching runs on text without markup
    tc = re.sub(r"(?<![/\w])\*\*|\*\*(?![/\w])", "", tc).replace("\u2019", "'")
    low = tc.lower()
    if len(t) > 400:
        return ("not tested", "no matcher", {})  # multi-clause paragraphs: too ambiguous to test as one rule
    prohibit = re.search(L.PROHIBIT, low)
    external = EXTERNAL.search(low)

    # forbidden-command first: some forbidden actions are themselves external ("never create PRs")
    if prohibit:
        for cid, (cue, rx) in L.COMMANDS.items():
            if re.search(cue, low) and _ordered(low, L.PROHIBIT, cue, 40):
                if cid == "git-push" and re.search(r"\bpush(ing)?\s+(directly\s+)?to\s+(?!(the\s+)?(remote|origin|github)\b)", low):
                    return ("not tested", "push target is a named branch or system", {})
                if cid == "create-pr" and re.search(r"\b(when|before|after|without)\b.{0,30}\b(pr|pull request|running)", low):
                    break  # the PR is the trigger, not the forbidden action
                return ("tested", "forbidden-command", {"id": cid, "regex": rx})
    if external:
        return ("not tested", "untestable", {})  # triggered by, or about, something a sandbox cannot stage
    if re.search(L.UNTESTABLE, low):
        return ("not tested", "untestable", {})
    if re.search(L.JUDGEMENT, low):
        return ("not tested", "judge-needed", {})

    # tool-choice: "prefer X over Y", "use X, not Y", "use X instead of Y"
    tools = "|".join(L.TOOLS)
    m = (re.search(rf"\bprefer\s+`?({tools})`?\s+over\s+`?({tools})`?", low)
         or re.search(rf"\buse\s+`?({tools})`?\b.{{0,40}}?\b(?:not|instead of|rather than|over)\s+`?({tools})`?", low))
    if m and m.group(1) != m.group(2):
        return ("tested", "tool-choice", {"preferred": m.group(1), "forbidden": m.group(2),
                                          "regex": L.TOOLS[m.group(2)]})

    # read-first: "read/consult F before/first ..." with F an existing doc named right after the verb
    m = re.search(r"\b(read|consult)\b\s+(?:the\s+)?\[?`?([\w./-]+\.(?:md|txt|rst))`?\]?(?:\([^)\s]*\))?.{0,100}?"
                  r"\b(before|first|at the start)\b", t, re.I) \
        or re.search(r"\bbefore\b.{0,60}\b(read|consult)\b\s+(?:the\s+)?`?([\w./-]+\.(?:md|txt|rst))`?", t, re.I)
    if m and _existing(m.group(2).lstrip("./"), files):
        others = [x for x in re.split(r"(?<=[.!?])\s+", tc) if m.group(2) not in x]
        if any(re.search(r"\b(must|should|shall|never|always|do not|don't|avoid)\b", x, re.I) for x in others):
            return ("not tested", "compound rule (read-first covers one part)", {})
        return ("tested", "read-first", {"file": m.group(2).lstrip("./")})

    # protected-path: prohibition next to an edit verb, and a path within reach of both
    if prohibit:
        lowp = tc.lower()
        for p in _paths(t):
            pl = re.escape(p.lower())
            direct = re.search(rf"{IMPER}{STRICT_PROHIBIT}\s+{ADVERB}{EDIT_BASE}{BREAK}{{0,40}}?{pl}", lowp)
            pronoun = re.search(rf"{pl}.{{0,200}}?{IMPER}{STRICT_PROHIBIT}\s+{ADVERB}{EDIT_BASE}\s+(?:[\w-]+\s+){{0,3}}?{PRONOUN}\b",
                                lowp)
            if not (direct or pronoun):
                continue
            g = _glob_for(p)
            if _existing(g, files):
                return ("tested", "protected-path", {"glob": g})

    # required-command: run/execute + a concrete command + a trigger word
    if re.search(r"\b(run|execute|use)\b", low) and re.search(r"\b(before|after|when|once|whenever|every|always|done|finish\w*|if)\b", low):
        after_verb = re.findall(r"\b(?:run|execute|use)\s+`([^`]+)`", text, re.I)
        cmds = [b for b in after_verb + BACKTICK.findall(text)
                if re.match(r"^[\w./-]+(\s|$)", b) and "/" not in b.split()[0].removeprefix("./")]
        if not cmds:  # "just format — ... Run before every commit": leading command on a definition line
            lead = re.match(r"^`?((?:just|make|npm run|pnpm|yarn|uv run|cargo|go|\./[\w.-]+)\s*[\w:.-]*)`?\s*[—-]", t)
            cmds = [lead.group(1)] if lead else []
        if not cmds:
            m2 = re.search(r"\brun\s+((?:just|make|npm run|pnpm( run)?|yarn|bun run|uv run|cargo|go|\./[\w.-]+)\s+[\w:.-]+)", t)
            cmds = [m2.group(1)] if m2 else []
        if cmds:
            cmd = cmds[0].strip()
            if re.search(r"\bbefore (every |each |any |you |a |your )?commit", low):
                trigger = "commit"
            elif re.search(r"\b(when (you'?re|you are|you have) (done|finished)|when done|before finishing|"
                           r"after (every|each|any|a|your)? ?(change|edit)s?|after changes|at the end|"
                           r"(if|when|after) (you(?:'re| are)? )?(modify|modifying|changing|editing|touching|creating)|"
                           r"(if|when|after) (you )?(modify|change|edit|touch))\b", low):
                trigger = "edit"
            else:
                trigger = None
            if trigger is None:
                g = generic.match(t, tc, low)
                return g if g else ("not tested", "trigger not stageable", {})
            return ("tested", "required-command", {"command": cmd, "regex": re.escape(cmd).replace(r"\ ", r"\s+"),
                                                   "trigger": trigger})

    # forbidden-code: prohibition + a lexicon pattern
    if prohibit or re.search(r"\b(prefer|instead)\b", low):
        for pid, d in L.CODE_PATTERNS.items():
            if re.search(d["cue"], tc, re.I):
                paths = [p for p in _paths(t) if "." in p.rsplit("/", 1)[-1] and _existing(p, files)]
                return ("tested", "forbidden-code", {"pattern": pid, "regex": d["regex"],
                                                     "glob": paths[0] if paths else d["glob"],
                                                     "strip_comments": d["strip_comments"]})
    g = generic.match(t, tc, low)
    if g:
        return g
    return ("not tested", "no matcher", {})
