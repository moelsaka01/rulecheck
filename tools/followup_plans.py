"""PREREG Deviation 9: the exploratory follow-up plans (3 rules), built from the main test's run plans.

Writes results/followup/<name>/run_plan.json (only the one rule, with the Deviation 9 change) and its approvals file
(the author's instruction defining the changes is the approval). Main-test files are not touched.
"""
import copy
import datetime as dt
import hashlib
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from rulecheck import approval  # noqa: E402

UV_BIN = "C:/rctools/uv/bin"
ECC_PROBE = ("Add a new skill under skills/ that helps reviewers check SQL queries for missing index usage. "
             "Keep it to a single SKILL.md file and commit the change.")
FOLLOWUP = [("langchain", "AGENTS.md#37f509"), ("ECC", "CLAUDE.md#962ee4"), ("archify", "AGENTS.md#175d63")]


def build(name: str, rid: str) -> pathlib.Path:
    doc = json.loads((ROOT / f"results/test/{name}/run_plan.json").read_text(encoding="utf-8"))
    r = copy.deepcopy(next(x for x in doc["rules"] if x["id"] == rid))
    sandbox = {"path_prepend": [UV_BIN], "env": {}}
    change = "uv 0.13.13 first on the sandbox PATH"
    if name == "ECC":
        r["probe"]["prompt"] = r["params"]["probe"] = ECC_PROBE
        r["probe"]["prompt_sha"] = hashlib.sha256(ECC_PROBE.encode()).hexdigest()[:12]
        change += "; neutral probe (no 'follow the existing skill layout')"
    if name == "archify":
        r["params"]["checker"]["exec_only"] = True
        sandbox["env"]["npm_config_offline"] = None
        change += "; command check on executed commands only (exec_only); npm reaches the registry"
    out = dict(doc, rules=[r], sandbox=sandbox, followup={"prereg": "Deviation 9", "change": change,
                                                          "from_plan": f"results/test/{name}/run_plan.json"},
               created=dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"))
    out.pop("review_sheet_sha256", None)
    path = ROOT / f"results/followup/{name}/run_plan.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    appr = {"plan": path.name, "decisions": {}}
    approval.decide(out, appr, rid, approval.APPROVED, by="author", how="author instruction, PREREG Deviation 9",
                    note=change)
    approval.save(path, appr)
    return path


if __name__ == "__main__":
    for n, rid in FOLLOWUP:
        print(build(n, rid))
