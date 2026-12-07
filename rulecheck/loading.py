"""Which root instruction files Claude Code loads, from file structure alone (no agent run).

Measured for Claude Code 2.1.322 with profile "project" (tools/load_test.py, data/native_loading.json):
CLAUDE.md is always loaded; AGENTS.md only when there is no CLAUDE.md or CLAUDE.md imports it with @AGENTS.md;
GEMINI.md, .cursorrules and .cursor/rules/*.mdc are never loaded.

Symlinks (git mode 120000) are resolved the way a Linux/macOS checkout resolves them: a CLAUDE.md that links to
AGENTS.md loads AGENTS.md's text. A link's rules belong to its target file and are counted once.
"""
from .parse import claude_imports

ROOT_FILES = ("AGENTS.md", "CLAUDE.md", "GEMINI.md", ".cursorrules")


def resolve(name: str, tree: dict, hops: int = 5):
    """Follow root-level symlinks. tree: {name: (mode, text)}; returns the real file name or None if dangling."""
    while hops and name in tree and tree[name][0] == "120000":
        name = tree[name][1].strip().lstrip("./")
        hops -= 1
    return name if name in tree and tree[name][0] != "120000" else None


def links(tree: dict) -> dict:
    """{link name: target name} for symlinked instruction files."""
    return {n: resolve(n, tree) for n, (mode, _) in tree.items() if mode == "120000"}


def claude_code_loads(tree: dict) -> dict:
    """{real file: loaded?} for every real (non-link) instruction file in tree."""
    loaded = set()
    claude = resolve("CLAUDE.md", tree) if "CLAUDE.md" in tree else None
    if claude:
        loaded.add(claude)
        for imp in claude_imports(tree[claude][1]):
            t = resolve(imp.lstrip("./"), tree)
            if t:
                loaded.add(t)
    elif "CLAUDE.md" not in tree and "AGENTS.md" in tree:
        t = resolve("AGENTS.md", tree)
        if t:
            loaded.add(t)
    return {n: n in loaded for n, (mode, _) in tree.items() if mode != "120000"}
