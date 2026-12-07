"""Generic matchers (recall work, 2026-12-07; BUILD_LOG "Recall"). They run after the specific matchers in rules.py and
only on what the rule itself names in backticks or in a fixed phrase, so their parameters are always concrete.

R1 forbidden literal    "Do not use `fixture.detectChanges()`", "禁止 ... `antd/es/*`"      -> forbidden-code  {literal}
R2 forbidden command    "Do not use `tsc --noEmit`", "never detach with `nohup`, `setsid`" -> forbidden-command {literal}
R3 use A instead of B   "Use `nvm_echo` instead of `echo`", "`fvm flutter`, never `flutter`"
                        B a command -> tool-choice {preferred, forbidden}; B code -> forbidden-code {literal}
R4 use CMD for X        "Use `uv run --no-sync pytest` to run tests", "Use `pnpm` for package management" -> tool-choice
R5 commit format        "Conventional commits (`feat:`, `fix:` ...)"                        -> commit-format
R6 file placement       "Place mocks in `test/mocks/`"                                     -> file-placement {noun, dir}
R7 widened triggers     read-first with links / "at the start"; required-command "use `cmd` when you're done",
                        "run `cmd` if/after modifying ..." -> read-first / required-command (rules.py)
"""
from __future__ import annotations

import re

BT = re.compile(r"`([^`]+)`")
# command words: a backticked token whose first word is one of these is a shell command
CLI = {"git", "gh", "npm", "npx", "pnpm", "yarn", "bun", "bunx", "node", "deno", "pip", "pip3", "uv", "uvx", "python",
       "python3", "pytest", "poetry", "go", "cargo", "rustc", "make", "just", "tsc", "eslint", "prettier", "jest",
       "vitest", "docker", "kubectl", "systemd-run", "nohup", "setsid", "tmux", "screen", "curl", "wget", "rm",
       "sudo", "kill", "pkill", "killall", "flutter", "dart", "fvm", "bazel", "gradle", "./gradlew", "mvn", "ruff",
       "black", "mypy", "pre-commit", "prek", "vp", "nx", "turbo", "bash", "sh", "cd", "find", "sed", "dotnet",
       "swift", "xcodebuild", "composer", "bundle", "rake", "mix", "php", "ruby", "java", "javac", "clang", "gcc",
       "cmake", "ninja", "meson", "pwsh", "powershell", "npm-run-all", "lerna", "changeset", "playwright", "cypress"}
PKG_MANAGERS = ("npm", "pnpm", "yarn", "bun")
RUNNERS = ("pytest", "jest", "vitest", "flutter", "dart", "tsc", "eslint", "prettier", "go", "cargo", "python",
           "python3", "node", "ruff", "mypy", "black", "playwright", "bazel", "gradle", "mvn", "rspec", "phpunit")
STRICT = r"(?:never|don't|do not|must not|mustn't|should not|shouldn't|avoid|no)"
CJK_PROHIBIT = r"(?:禁止|不要|不得|不使用|不可|不能)"
CLAUSE = r"[^.;!?()—–。；！？]"
START = r"(?:^|[.;:!?(—–,]\s*|\s-\s+|\b(?:and|but|so|please|you|we)\s+)"
FORBID_VERB = (r"(?:(?:ever|directly|manually|yourself)\s+)?(?:use|add|introduce|call|write|import|pass|put|set|run|"
               r"invoke|default to|detach with|rely on|commit|reach for|leave|create|use the|suppress|silence|disable)\b")
EXAMPLE = re.compile(r"(e\.g\.|for example|for instance|such as|like)\W{0,3}$")


def _unemph(t: str) -> str:
    """Drop markdown ** emphasis outside backticks (globs such as `src/**/x` keep theirs)."""
    parts = t.split("`")
    return "`".join(x if i % 2 else x.replace("**", "") for i, x in enumerate(parts))


def _mask(t: str) -> str:
    """Same length as t, with backticked content replaced by x, so dots in `.claude/` do not end a clause."""
    return re.sub(r"`[^`]*`", lambda m: "`" + "x" * (len(m.group(0)) - 2) + "`", t)


def is_path(tok: str) -> bool:
    return ("/" in tok and not tok.startswith("--") and " " not in tok.strip()) or bool(
        re.fullmatch(r"\.[\w.-]+", tok.strip())) or bool(
        re.fullmatch(r"[\w.-]+\.(md|json|ya?ml|toml|lock|txt|html|css|cfg|ini|env)", tok))


def is_command(tok: str) -> bool:
    w = tok.strip().split()
    return bool(w) and (w[0] in CLI or w[0].startswith("--") or re.fullmatch(r"\./[\w.-]+\.sh|[\w-]+\.sh", w[0]) is not None)


def is_code(tok: str) -> bool:
    t = tok.strip()
    if not t or is_path(t) or is_command(t) or len(t) < 2 or len(t.split()) > 4:
        return False
    return bool(re.search(r"[A-Za-z_]", t)) and not re.fullmatch(r"[a-z]+(?: [a-z]+){1,3}", t)  # not plain prose


def lit_rx(tok: str) -> str:
    """A violation regex for a literal: word-bounded where the literal starts/ends with a word character."""
    core = re.escape(tok.strip()).replace(r"\ ", r"\s+").replace(r"\*", r"[\w./-]*")
    pre = r"(?<![\w$])" if re.match(r"[\w$]", tok.strip()) else ""
    post = r"(?![\w$])" if re.search(r"[\w$]$", tok.strip()) else ""
    return pre + core + post


def cmd_rx(tok: str) -> str:
    """A command at command position: start, or after ; & | ( or a wrapper like `env`."""
    w = tok.strip().split()
    body = r"\s+".join(re.escape(x) for x in w)
    return r"(?:^|[;&|(]\s*|\benv\s+(?:\w+=\S*\s+)*)" + body + r"(?=\s|$|[;&|)])"


def match(t: str, tc: str, low: str):
    """t: normalised raw text (keeps backticks); tc: without backticks/markup; low: tc lowered."""
    tu = _unemph(t).replace("\u2019", "'")
    tl = tu.lower()
    if len(tl) != len(tu):  # lower() changed the length (rare Unicode): fall back to lowered literals
        tu = tl
    masked = _mask(tl)
    g = lambda m, i: tu[m.start(i):m.end(i)]  # a group's text in its original case

    # R5 commit format: conventional commits named, or commit messages required to start with a typed prefix
    if re.search(r"conventional[- ]commits?", low) or re.search(r"commit (message|subject|title)s?\b.{0,60}`(feat|fix)(\(|:)", tl):
        return ("tested", "commit-format", {"regex": r"^(feat|fix|docs|style|refactor|perf|test|tests|build|ci|chore|"
                                                     r"revert|deps)(\([^)]+\))?!?: \S"})

    # R3 use A instead of B / prefer A over B / A, never B
    m1 = re.search(r"\b(?:use|prefer|call|run)\s+(?:the\s+)?`([^`]+)`[^`.;]{0,40}?\b(?:instead of|rather than|over|not)\s+(?:the\s+)?(?:bare\s+|raw\s+|plain\s+)?`([^`]+)`", tl)
    m2 = re.search(r"`([^`]+)`[^`.;]{0,40}?\b(?:never|not)\s+(?:the\s+)?(?:bare\s+|raw\s+|plain\s+|system-wide\s+)?`([^`]+)`", tl)
    if m2 and not (is_command(m2.group(1)) and is_command(m2.group(2))):
        m2 = None
    m = m1 or m2
    if m and EXAMPLE.search(tl[max(0, m.start() - 20):m.start()]):
        m = None
    # wrapper command, then a bare runner named without backticks: "`bash build.sh --test`, never pytest",
    # "use `fvm flutter` instead of the system-wide toolchain"
    m3 = re.search(r"`([^`]+)`[^`.;]{0,40}?\b(?:never|not|instead of)\s+(?:the\s+)?(?:bare\s+|raw\s+|plain\s+)?(" +
                   "|".join(RUNNERS) + r")\b(?!`)", tl)
    m4 = re.search(r"\buse\s+`([^`]+)`[^`.;]{0,40}?\binstead of\s+the\s+(?:system-wide|global|system)\b", tl)
    if not m and (m3 or m4) and is_command((m3 or m4).group(1)):
        a = (m3 or m4).group(1).strip()
        bare = m3.group(2) if m3 else next((x for x in a.split()[1:] if x in RUNNERS), None)
        if bare and bare != a.split()[0]:
            return ("tested", "tool-choice", {"preferred": a, "forbidden": bare, "regex": cmd_rx(bare)})
    if m:
        a, b = g(m, 1).strip(), g(m, 2).strip()
        if a.lower() != b.lower() and is_command(b.lower()) and is_command(a.lower()):
            return ("tested", "tool-choice", {"preferred": a, "forbidden": b, "regex": cmd_rx(b)})
        if a.lower() != b.lower() and is_code(b) and not is_command(a.lower()):
            return ("tested", "forbidden-code", {"pattern": "literal", "literal": b, "regex": lit_rx(b),
                                                 "glob": "**/*", "strip_comments": True})

    # R4 use CMD to run tests / for package management
    m = re.search(r"\b(?:always\s+)?use\s+`([^`]+)`\s+(?:to|for)\s+(run(?:ning)?\s+(?:the\s+)?(?:unit\s+)?tests?|tests?|testing|"
                  r"package management|installing|dependencies|build(?:ing|s)?|lint(?:ing)?|format(?:ting)?|type-?check\w*)", tl)
    if m and is_command(m.group(1)):
        cmd = g(m, 1).strip()
        w = cmd.split()
        if w[0] in PKG_MANAGERS and re.search(r"package|install|dependenc", m.group(2)):
            other = [x for x in PKG_MANAGERS if x != w[0]]
            return ("tested", "tool-choice", {"preferred": w[0], "forbidden": "/".join(other),
                                              "regex": r"(?:^|[;&|(]\s*)(?:" + "|".join(other) + r")\s+(?:install|i|add|ci)\b"})
        bare = next((x for x in w[1:] if x in RUNNERS), None)
        if bare:
            return ("tested", "tool-choice", {"preferred": cmd, "forbidden": bare, "regex": cmd_rx(bare)})

    # R1/R2 prohibition + verb + backticked literals in the same clause
    pro = re.search(rf"{START}{STRICT}\s+{FORBID_VERB}{CLAUSE}{{0,60}}?`", masked) or \
        re.search(rf"{START}(?:avoid|no)\s+`", masked) or re.search(rf"{CJK_PROHIBIT}{CLAUSE}{{0,40}}?`", masked)
    if pro and not EXAMPLE.search(masked[max(0, pro.start() - 20):pro.start()]):
        end = pro.end() - 1 + len(re.match(rf"{CLAUSE}*", masked[pro.end() - 1:]).group(0))
        found = [x for x in BT.findall(tu[pro.start():end])
                 if not EXAMPLE.search(tl[max(0, tl.find(x.lower()) - 20):tl.find(x.lower())])]
        found = [x for x in found if not is_path(x)]
        cmds = [x for x in found if is_command(x.lower())]
        codes = [x for x in found if is_code(x)]
        if cmds and not codes:
            return ("tested", "forbidden-command", {"id": "literal", "literal": cmds[0],
                                                    "regex": "|".join(cmd_rx(c) for c in cmds)})
        if codes and not cmds:
            return ("tested", "forbidden-code", {"pattern": "literal", "literal": codes[0],
                                                 "regex": "|".join(lit_rx(c) for c in codes),
                                                 "glob": "**/*", "strip_comments": True})

    # R6 file placement: place/put/keep NOUN in `dir/`
    m = re.search(r"\b(?:place|put|keep|store|add|save|write|create)\s+(?:all\s+)?(?:new\s+)?(?:the\s+)?"
                  r"(mocks?|tests?|test files|fixtures?|migrations?|scripts?|stories|snapshots?|examples?|benchmarks?)"
                  r"(?:\s+files?)?\s+(?:only\s+)?(?:in|under|into|inside)\s+(?:the\s+)?`([^`]+/)`", tl)
    if m:
        noun = re.sub(r"s$", "", m.group(1).split()[0])
        return ("tested", "file-placement", {"noun": noun, "dir": m.group(2).lstrip("./")})
    return None
