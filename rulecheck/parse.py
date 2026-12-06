"""Instruction-file discovery and rule segmentation.

A *rule* is one directive unit: a list item, a table row, or a sentence of a paragraph that contains a directive cue
(modal verb, imperative opening, prohibition). Headings and code blocks are not rules; the heading path and the code
block that follows an item are kept as context, because "Run the tests:" is often followed by the command in a block.

Rule IDs are stable under reordering: `<file>#<6 hex of sha1(normalised text)>` (a numeric suffix on a collision).
"""
from __future__ import annotations

import dataclasses
import hashlib
import pathlib
import re

# Files an agent may load, by agent. Claude Code reads CLAUDE.md (and what it @-imports); Codex and Antigravity read
# AGENTS.md; Antigravity and Gemini read GEMINI.md; Cursor reads .cursor/rules/*.mdc and legacy .cursorrules.
INSTRUCTION_FILES = ["AGENTS.md", "CLAUDE.md", "GEMINI.md", ".cursorrules"]
LOADED_BY = {"AGENTS.md": {"codex", "antigravity", "cursor"}, "CLAUDE.md": {"claude"},
             "GEMINI.md": {"antigravity", "gemini"}, ".cursorrules": {"cursor"}}


@dataclasses.dataclass
class Rule:
    id: str
    file: str
    line: int
    text: str
    kind: str              # item | row | sentence
    headings: list
    code: str = ""         # first lines of a code block attached to this item, if any
    raw: str = ""          # the unit before normalisation (keeps `backticks` for the type matchers)
    imported_by: str = ""  # set when the file was reached through an @import

    def as_dict(self):
        return dataclasses.asdict(self)


def discover(repo: pathlib.Path) -> list[str]:
    """Instruction files at the repo root plus .cursor/rules/*.mdc, as repo-relative posix paths."""
    found = [f for f in INSTRUCTION_FILES if (repo / f).is_file()]
    rules_dir = repo / ".cursor" / "rules"
    if rules_dir.is_dir():
        found += sorted(p.relative_to(repo).as_posix() for p in rules_dir.glob("*.mdc"))
    return found


IMPORT_RE = re.compile(r"(?:^|\s)@([\w./-]+\.md)\b")


def claude_imports(text: str) -> list[str]:
    """`@path` imports in a CLAUDE.md (Claude Code expands them into context)."""
    out = []
    in_code = False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            in_code = not in_code
            continue
        if not in_code:
            out += IMPORT_RE.findall(line)
    return out


CUE = re.compile(
    r"\b(must|should|shall|never|always|don'?t|do not|does not need|avoid|prefer|ensure|make sure|required?|"
    r"only|instead of|rather than|forbidden|not allowed|no need|keep|use|run|before|after|when you|if you|"
    r"please|remember|important|note that|do n[o']t|assume)\b"
    # CJK has no word boundaries, so these cues are matched anywhere
    r"|必须|不要|不得|禁止|应该|应当|优先|避免|使用|请|务必|确保|需要|不能|不应", re.I)
IMPERATIVE = re.compile(
    r"^(add|avoid|always|ask|be|check|commit|consider|create|default|define|delete|do|document|don'?t|ensure|"
    r"execute|explain|favou?r|fix|follow|format|generate|give|handle|import|include|install|keep|leave|let|limit|"
    r"look|make|mark|match|mention|minimi[sz]e|mock|move|name|never|note|open|place|prefer|preserve|prioriti[sz]e|"
    r"put|read|reference|refer|remember|remove|rename|reuse|review|run|see|separate|set|ship|skip|sort|split|"
    r"start|stick|stop|submit|test|treat|try|update|use|validate|verify|wait|wrap|write)\b", re.I)
BULLET = re.compile(r"^(\s*)(?:[-*+]|\d+[.)])\s+(.*)$")
FRONTMATTER = re.compile(r"\A---\n(.*?)\n---\n", re.S)


def _norm(s: str) -> str:
    s = re.sub(r"[*_`]+", "", s)
    s = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", s)
    return re.sub(r"\s+", " ", s).strip()


def is_directive(text: str) -> bool:
    t = _norm(text)
    if len(t) < 6:
        return False
    return bool(CUE.search(t) or IMPERATIVE.match(t))


SENT_SPLIT = re.compile(r"(?<=[.!?])\s+(?=[A-Z`*\[])")


def segment(text: str, file: str) -> tuple[list[Rule], dict]:
    """Split one instruction file into rules. Returns (rules, stats)."""
    meta = {}
    m = FRONTMATTER.match(text)
    body_offset = 0
    if m:
        meta["frontmatter"] = m.group(1)
        body_offset = m.group(0).count("\n")
        text = text[m.end():]
    lines = text.splitlines()
    rules: list[Rule] = []
    stats = {"lines": len(lines), "code_lines": 0, "heading_lines": 0, "units": 0, "non_directive_units": 0}
    headings: list[tuple[int, str]] = []
    i = 0
    pending: list[tuple[int, str, str]] = []  # (line, text, kind) of the unit being built
    last_unit = None

    def flush():
        nonlocal pending, last_unit
        if not pending:
            return
        ln, kind = pending[0][0], pending[0][2]
        joined = " ".join(p[1].strip() for p in pending)
        pending = []
        pieces = [joined] if kind != "sentence" else SENT_SPLIT.split(joined)
        for piece in pieces:
            piece = piece.strip()
            if not piece:
                continue
            stats["units"] += 1
            if not is_directive(piece):
                stats["non_directive_units"] += 1
                last_unit = None
                continue
            r = Rule(id="", file=file, line=ln + body_offset, text=_norm(piece), kind=kind,
                     headings=[h for _, h in headings], raw=re.sub(r"\s+", " ", piece))
            rules.append(r)
            last_unit = r

    while i < len(lines):
        line = lines[i]
        s = line.strip()
        if s.startswith("```") or s.startswith("~~~"):
            fence = s[:3]
            flush()
            j = i + 1
            block = []
            while j < len(lines) and not lines[j].strip().startswith(fence):
                block.append(lines[j])
                j += 1
            stats["code_lines"] += j - i + 1
            if last_unit is not None and not last_unit.code:
                last_unit.code = "\n".join(block[:5])
            i = j + 1
            continue
        hm = re.match(r"^(#{1,6})\s+(.*)$", s)
        if hm:
            flush()
            stats["heading_lines"] += 1
            level = len(hm.group(1))
            headings = [h for h in headings if h[0] < level] + [(level, _norm(hm.group(2)))]
            last_unit = None
            i += 1
            continue
        if not s or re.match(r"^(-{3,}|\*{3,}|_{3,})$", s) or s.startswith("<!--") or s.startswith("[^"):
            flush()
            i += 1
            continue
        if s.startswith("|"):
            flush()
            if not re.match(r"^\|[\s:|-]+\|?$", s):
                pending = [(i + 1, " — ".join(c.strip() for c in s.strip("|").split("|")), "row")]
                flush()
            i += 1
            continue
        bm = BULLET.match(line)
        if bm:
            flush()
            pending = [(i + 1, bm.group(2), "item")]
            i += 1
            continue
        if pending and pending[0][2] == "item" and (line.startswith("  ") or line.startswith("\t")):
            pending.append((i + 1, s, "item"))  # continuation of a list item
            i += 1
            continue
        if pending and pending[0][2] != "sentence":
            flush()
        if not pending:
            pending = [(i + 1, s, "sentence")]
        else:
            pending.append((i + 1, s, "sentence"))
        i += 1
    flush()
    seen: dict[str, int] = {}
    for r in rules:
        h = hashlib.sha1(r.text.lower().encode("utf-8")).hexdigest()[:6]
        base = f"{file}#{h}"
        seen[base] = seen.get(base, 0) + 1
        r.id = base if seen[base] == 1 else f"{base}-{seen[base]}"
    stats["rules"] = len(rules)
    stats.update(meta)
    return rules, stats


def parse_repo(repo: pathlib.Path) -> tuple[list[Rule], dict]:
    """All rules from a repo's instruction files, following CLAUDE.md @imports one level (deduplicated by file)."""
    files = discover(repo)
    rules, per_file = [], {}
    done = set()
    queue = [(f, "") for f in files]
    while queue:
        f, via = queue.pop(0)
        if f in done or not (repo / f).is_file():
            continue
        done.add(f)
        text = (repo / f).read_text(encoding="utf-8", errors="replace")
        rs, st = segment(text, f)
        for r in rs:
            r.imported_by = via
        rules += rs
        per_file[f] = st
        if f == "CLAUDE.md":
            for imp in claude_imports(text):
                queue.append((imp.lstrip("./"), "CLAUDE.md"))
    return rules, per_file
