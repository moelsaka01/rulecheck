r"""Rewrite the probes of the checks in plans (rulecheck/reprobe.py), then rebuild the plans from the result.

  python tools/reprobe.py --plans results/dev_v5 --compiled compiled/v5/5f9788593d86 --out-plans results/dev_v5p

For every <plans>/<name>/plan.json: the compiled file it was built from (`compiled_file`, looked up in --compiled) is
copied to compiled/probe/<probe prompt sha12>/ with new probes for the plan's tested checks, and a new plan with the same
checks is written to <out-plans>/<name>/plan.json. A plan whose tested set or checkers differ from the old one is refused.
"""
import argparse
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from rulecheck import reprobe, runner  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--plans", required=True)
    ap.add_argument("--compiled", required=True)
    ap.add_argument("--out-plans", required=True)
    ap.add_argument("--model", default="haiku")
    ap.add_argument("--only", default="", help="comma-separated plan folder names")
    ap.add_argument("--max-rules", type=int, default=5)
    a = ap.parse_args(argv)
    ph = reprobe._sha(reprobe.PROBE_PROMPT)[:12]
    out_dir = ROOT / "compiled" / "probe" / ph
    only = set(filter(None, a.only.split(",")))
    for plan_path in sorted(pathlib.Path(a.plans).glob("*/plan.json")):
        name = plan_path.parent.name
        if only and name not in only:
            continue
        old = json.loads(plan_path.read_text(encoding="utf-8"))
        src = pathlib.Path(a.compiled) / old["compiled_file"]
        dst = out_dir / old["compiled_file"]
        reprobe.reprobe(plan_path, src, dst, a.model)
        new_path = pathlib.Path(a.out_plans) / name / "plan.json"
        new = runner.plan(old["repo"], old["sha"], new_path, max_rules=a.max_rules, compiled_file=dst)
        sig = lambda d: [(r["id"], json.dumps(r["params"].get("checker"), sort_keys=True))
                         for r in d["rules"] if r["status"] == "tested"]
        if sig(old) != sig(new):
            new_path.unlink()
            sys.exit(f"REFUSED: {name}: the new plan's checks differ from the old plan's")
        changed = sum(o["probe"]["prompt"] != n["probe"]["prompt"] for o, n in
                      zip([r for r in old["rules"] if r["status"] == "tested"], [r for r in new["rules"] if r["status"] == "tested"]))
        print(f"{name}: plan written, same {len(sig(new))} checks, {changed} probes changed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
