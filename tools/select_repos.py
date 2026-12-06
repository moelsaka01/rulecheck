"""Deterministic repo selection for RuleCheck (PREREG §1). Uses the GitHub API through `gh`; clones nothing.

Population: public, non-fork, non-archived repos with a permissive licence (MIT, Apache-2.0, BSD-2/3-Clause, ISC),
a primary language, and an agent instruction file at the default branch root (AGENTS.md, CLAUDE.md, GEMINI.md,
.cursorrules) or a .cursor/rules folder, where the largest such file is at least MIN_BYTES.
Ranking: stars, descending; ties by full name.

Output: data/candidates.jsonl (every repo examined, with its checks) and data/eligible.json (ranked list).
"""
import json
import pathlib
import subprocess
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
LICENCES = ["mit", "apache-2.0", "bsd-2-clause", "bsd-3-clause", "isc"]
MIN_STARS = 5000
MIN_BYTES = 500
FILES = ["AGENTS.md", "CLAUDE.md", "GEMINI.md", ".cursorrules", ".github/copilot-instructions.md"]


def gh(*args, input=None):
    for attempt in range(5):
        cp = subprocess.run(["gh", *args], capture_output=True, text=True, encoding="utf-8", input=input)
        if cp.returncode == 0:
            return json.loads(cp.stdout)
        if "rate limit" in (cp.stderr + cp.stdout).lower() or "secondary" in cp.stderr.lower():
            time.sleep(30 * (attempt + 1))
            continue
        raise RuntimeError(cp.stderr[-500:])
    raise RuntimeError("rate limited 5 times")


def search():
    repos, cutoffs = {}, {}
    for lic in LICENCES:
        seen = 0
        low = None
        for page in range(1, 11):
            q = f"stars:>={MIN_STARS} license:{lic} fork:false archived:false"
            r = gh("api", "-X", "GET", "search/repositories", "-f", f"q={q}", "-f", "sort=stars", "-f", "order=desc",
                   "-f", "per_page=100", "-f", f"page={page}")
            items = r.get("items", [])
            for it in items:
                repos[it["full_name"]] = {"repo": it["full_name"], "stars": it["stargazers_count"],
                                          "licence": lic, "language": it.get("language")}
                low = it["stargazers_count"]
            seen += len(items)
            time.sleep(2.2)  # search API: 30 requests per minute
            if len(items) < 100:
                break
        total = r.get("total_count", seen)
        # if this licence has more repos than the search API returns (1000), the merged ranking is exact only
        # down to the lowest star count reached for this licence
        cutoffs[lic] = low if total > seen else MIN_STARS
        print(f"{lic}: {seen} of {total}, lowest stars {low}", file=sys.stderr)
    return repos, cutoffs


Q = """query { %s }"""
PART = """r%d: repository(owner: "%s", name: "%s") { nameWithOwner isFork isArchived
  defaultBranchRef { name target { oid } }
  %s cursor: object(expression: "HEAD:.cursor/rules") { ... on Tree { entries { name type object { ... on Blob { byteSize } } } } } }"""


def check_files(names):
    out = {}
    for i in range(0, len(names), 40):
        chunk = names[i:i + 40]
        parts = []
        for j, n in enumerate(chunk):
            owner, name = n.split("/", 1)
            fparts = " ".join(f'f{k}: object(expression: "HEAD:{f}") {{ ... on Blob {{ byteSize }} }}'
                              for k, f in enumerate(FILES))
            parts.append(PART % (j, owner, name, fparts))
        r = gh("api", "graphql", "-f", f"query={Q % ' '.join(parts)}")
        for j, n in enumerate(chunk):
            d = (r.get("data") or {}).get(f"r{j}")
            if not d:
                out[n] = None
                continue
            files = {f: (d.get(f"f{k}") or {}).get("byteSize") for k, f in enumerate(FILES)}
            cur = d.get("cursor") or {}
            rules = {e["name"]: (e.get("object") or {}).get("byteSize") for e in cur.get("entries", [])
                     if e.get("type") == "blob"}
            out[n] = {"files": {k: v for k, v in files.items() if v is not None}, "cursor_rules": rules,
                      "branch": (d.get("defaultBranchRef") or {}).get("name"),
                      "sha": ((d.get("defaultBranchRef") or {}).get("target") or {}).get("oid"),
                      "fork": d["isFork"], "archived": d["isArchived"]}
        time.sleep(1)
    return out


def main():
    DATA.mkdir(exist_ok=True)
    repos, cutoffs = search()
    floor = max(cutoffs.values())
    names = sorted(n for n, r in repos.items() if r["stars"] >= floor)
    print(f"star floor for an exact merged ranking: {floor}; repos above it: {len(names)}", file=sys.stderr)
    checks = check_files(names)
    rows = []
    for n in names:
        r = dict(repos[n])
        c = checks.get(n)
        r["check"] = c
        reasons = []
        if c is None:
            reasons.append("not readable")
        else:
            agent_files = {k: v for k, v in c["files"].items() if k != ".github/copilot-instructions.md"}
            sizes = list(agent_files.values()) + [v for v in c["cursor_rules"].values() if v]
            if not sizes:
                reasons.append("no instruction file")
            elif max(sizes) < MIN_BYTES:
                reasons.append(f"largest instruction file < {MIN_BYTES} bytes")
            if c["fork"] or c["archived"]:
                reasons.append("fork or archived")
        if not r.get("language"):
            reasons.append("no primary language")
        r["eligible"] = not reasons
        r["excluded_because"] = reasons
        rows.append(r)
    with open(DATA / "candidates.jsonl", "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    elig = sorted((r for r in rows if r["eligible"]), key=lambda r: (-r["stars"], r["repo"].lower()))
    meta = {"generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "min_stars": MIN_STARS,
            "licences": LICENCES, "min_bytes": MIN_BYTES, "licence_cutoffs": cutoffs, "star_floor": floor,
            "examined": len(rows), "eligible": len(elig)}
    (DATA / "eligible.json").write_text(json.dumps({"meta": meta, "repos": [
        {"rank": i + 1, "repo": r["repo"], "stars": r["stars"], "licence": r["licence"], "language": r["language"],
         "sha": r["check"]["sha"], "files": r["check"]["files"], "cursor_rules": r["check"]["cursor_rules"]}
        for i, r in enumerate(elig)]}, indent=1), encoding="utf-8")
    print(json.dumps(meta, indent=1))


if __name__ == "__main__":
    main()
