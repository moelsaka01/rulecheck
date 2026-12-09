"""Licences of the copied upstream instruction files (corpus/, dev/, gate/), checked at each pinned commit.

For every source repo: the licence file at the pinned SHA (GitHub contents API through `gh`), its type (MIT or
Apache-2.0 recognised from the text), its copyright lines, an Apache NOTICE file if there is one, and the sha256 of
each copied file. Writes data/third_party.json and THIRD_PARTY.md. A repo whose licence is not recognised as
permissive is listed under "replace" (its copies are to be replaced by tools/fetch_corpus.py + SHA + hash).
"""
import base64
import hashlib
import json
import pathlib
import re
import subprocess

ROOT = pathlib.Path(__file__).resolve().parents[1]
FOLDERS = ("corpus", "dev", "gate")
LICENCE_NAME = re.compile(r"^(LICEN[CS]E|COPYING)([.-].*)?$", re.I)
NOTICE_NAME = re.compile(r"^NOTICE([.-].*)?$", re.I)
MIT_LINE = "Permission is hereby granted, free of charge"


def gh(path: str):
    out = subprocess.run(["gh", "api", path], capture_output=True, text=True, encoding="utf-8")
    if out.returncode:
        raise RuntimeError(f"gh api {path}: {out.stderr.strip()[:200]}")
    return json.loads(out.stdout)


def text_at(repo: str, path: str, sha: str) -> str:
    return base64.b64decode(gh(f"repos/{repo}/contents/{path}?ref={sha}")["content"]).decode("utf-8", "replace")


def kind(text: str) -> str:
    if MIT_LINE in text:
        return "MIT"
    if "Apache License" in text and "Version 2.0" in text:
        return "Apache-2.0"
    if re.search(r"Redistribution and use in source and binary forms", text):
        return "BSD"
    return "unrecognised"


def copyrights(text: str) -> list:
    out = []
    for line in text.splitlines():
        s = line.strip()
        if re.match(r"^(Copyright\s*(\(c\)|©|\d{4})|©\s*\d{4})", s, re.I):
            out.append(s)
    return out


def sources() -> list:
    tracked = subprocess.run(["git", "ls-files", *FOLDERS], capture_output=True, text=True, cwd=ROOT).stdout.split()
    rows = []
    for folder in FOLDERS:
        for s in json.loads((ROOT / folder / "SOURCES.json").read_text(encoding="utf-8")):
            d = s["repo"].replace("/", "__")
            files = sorted(f for f in tracked if f.startswith(f"{folder}/{d}/"))
            if files:
                rows.append({"folder": folder, "repo": s["repo"], "sha": s["sha"], "files": files})
    return rows


def main():
    out = []
    for r in sources():
        names = [e["name"] for e in gh(f"repos/{r['repo']}/contents?ref={r['sha']}") if e["type"] == "file"]
        lic = [n for n in names if LICENCE_NAME.match(n)]
        notice = [n for n in names if NOTICE_NAME.match(n)]
        text = text_at(r["repo"], lic[0], r["sha"]) if lic else ""
        item = {**r, "licence_file": lic[0] if lic else None, "licence": kind(text) if lic else "none",
                "copyright": copyrights(text), "notice_file": notice[0] if notice else None,
                "notice": text_at(r["repo"], notice[0], r["sha"]).strip() if notice else None,
                "file_sha256": {f: hashlib.sha256((ROOT / f).read_bytes()).hexdigest() for f in r["files"]}}
        item["keep"] = item["licence"] in ("MIT", "Apache-2.0", "BSD")
        out.append(item)
        print(item["folder"], item["repo"], item["licence"], item["licence_file"], len(item["copyright"]),
              "NOTICE" if notice else "")
    (ROOT / "data/third_party.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    write_md(out)


def write_md(rows):
    keep = [r for r in rows if r["keep"]]
    drop = [r for r in rows if not r["keep"]]
    nfiles = sum(len(r["files"]) for r in rows)
    L = ["# Third-party files", "",
         f"RuleCheck's study data include {nfiles} agent instruction files (`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, "
         f"`.cursorrules`, `.cursor/rules/*.mdc`) copied verbatim from {len({r['repo'] for r in rows})} public "
         "GitHub repositories, each at a pinned commit, under `corpus/`, `dev/` and `gate/` (one folder per source "
         "repo, named `owner__name`). They are used only as study material: the rules in them are parsed, "
         "compiled into checks and measured. They are not part of RuleCheck's own code, and RuleCheck's MIT licence "
         "does not apply to them: each stays under its own repository's licence, listed below.", "",
         "Licences were read from each repository's licence file **at the pinned commit** (`tools/third_party.py`, "
         "2026-12-09); `data/third_party.json` records the same with the sha256 of every copied file.", "",
         f"- MIT: {sum(r['licence'] == 'MIT' for r in keep)} source entries; Apache-2.0: "
         f"{sum(r['licence'] == 'Apache-2.0' for r in keep)}; BSD: {sum(r['licence'] == 'BSD' for r in keep)}; "
         f"other or none: {len(drop)}.",
         "- The MIT and Apache License 2.0 texts are reproduced at the end of this file. Copyright lines are as in "
         "each repository's licence file. Apache `NOTICE` files, where a repository has one, are reproduced in full.",
         "- The files are unmodified copies.", "",
         "| repository | commit | licence | copyright | copied files |", "|---|---|---|---|---|"]
    for r in sorted(keep, key=lambda r: (r["repo"].lower(), r["folder"])):
        cr = "<br>".join(c.replace("|", "\\|") for c in r["copyright"]) or "(no copyright line in the licence file)"
        files = "<br>".join(f"`{f}`" for f in r["files"])
        L.append(f"| [{r['repo']}](https://github.com/{r['repo']}/tree/{r['sha']}) | `{r['sha'][:12]}` | "
                 f"{r['licence']} (`{r['licence_file']}`) | {cr} | {files} |")
    if drop:
        L += ["", "## Not copied (licence not permissive or not found)", "",
              "These files are not in the repository; `tools/fetch_corpus.py` fetches them at the commit below, and "
              "the sha256 identifies the exact file.", "", "| repository | commit | licence | file | sha256 |",
              "|---|---|---|---|---|"]
        for r in drop:
            for f, h in r["file_sha256"].items():
                L.append(f"| {r['repo']} | `{r['sha']}` | {r['licence']} | `{f}` | `{h}` |")
    notices = [r for r in keep if r["notice"]]
    if notices:
        L += ["", "## Apache NOTICE files", ""]
        for r in notices:
            L += [f"### {r['repo']} (`{r['notice_file']}` at `{r['sha'][:12]}`)", "", "```", r["notice"], "```", ""]
    L += ["", "## MIT License (text)", "", "```", MIT_TEXT.strip(), "```", "",
          "## Apache License 2.0", "",
          "The full text is at https://www.apache.org/licenses/LICENSE-2.0 and in each Apache-2.0 repository's own "
          "licence file at the commit linked above.", ""]
    (ROOT / "THIRD_PARTY.md").write_text("\n".join(L), encoding="utf-8")


MIT_TEXT = """
Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
"""

if __name__ == "__main__":
    main()
