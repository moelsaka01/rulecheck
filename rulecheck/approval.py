"""Approval step: before any agent run, the user approves or rejects each check RuleCheck plans to run.

For every tested rule in a plan the user sees the rule (file, line, full text), the check (type and parameters, or the
compiled checker) and the probe task the agent will get. Decisions go to `<plan>.approvals.json`, next to the plan:

  {"plan": "plan.json", "decisions": {"<rule id>": {"decision": "approved" | "rejected", "item": "<hash>",
                                                    "by": "<user>", "at": "<UTC time>", "note": "...", "how": "..."}}}

`item` is a hash of the rule text, check and probe. If re-planning changes any of them, the old decision no longer
applies and the rule is "stale": it has to be approved again. `rulecheck run` runs approved rules only and refuses to
start while any tested rule is pending or stale (unless `--no-approval`, which the report marks as "not reviewed").
The report records each decision.
"""
from __future__ import annotations

import datetime as dt
import getpass
import hashlib
import json
import pathlib
import textwrap

APPROVED, REJECTED, PENDING, STALE, NOT_REVIEWED = "approved", "rejected", "pending", "stale", "not reviewed"


def item_hash(r: dict) -> str:
    probe = (r.get("probe") or {}).get("prompt", "")
    blob = json.dumps({"text": r["text"], "type": r["type_or_reason"], "params": r.get("params"), "probe": probe},
                      sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()[:16]


def path_for(plan_path: pathlib.Path) -> pathlib.Path:
    return plan_path.with_name(plan_path.stem + ".approvals.json")


def load(plan_path: pathlib.Path) -> dict:
    p = path_for(plan_path)
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    return {"plan": plan_path.name, "decisions": {}}


def save(plan_path: pathlib.Path, appr: dict) -> None:
    path_for(plan_path).write_text(json.dumps(appr, indent=1, ensure_ascii=False), encoding="utf-8")


def checks(plan: dict) -> list:
    """The rules a run would test: status tested, with a probe."""
    return [r for r in plan["rules"] if r["status"] == "tested" and r.get("probe")]


def state(r: dict, appr: dict) -> str:
    d = appr["decisions"].get(r["id"])
    if d is None:
        return PENDING
    if d.get("item") != item_hash(r):
        return STALE
    return d["decision"]


def states(plan: dict, appr: dict) -> dict:
    return {r["id"]: state(r, appr) for r in checks(plan)}


def decide(plan: dict, appr: dict, rule_id: str, decision: str, note: str = "", how: str = "interactive",
           by: str | None = None) -> None:
    if decision not in (APPROVED, REJECTED):
        raise ValueError(decision)
    r = next((x for x in checks(plan) if x["id"] == rule_id), None)
    if r is None:
        raise KeyError(f"{rule_id} is not a tested rule in this plan")
    appr["decisions"][rule_id] = {"decision": decision, "item": item_hash(r), "by": by or _user(),
                                  "at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
                                  "note": note, "how": how}


def _user() -> str:
    try:
        return getpass.getuser()
    except Exception:  # noqa: BLE001 - no login name available
        return "unknown"


def describe(r: dict, width: int = 100) -> str:
    """What the user approves: the rule, the check and the probe, in full."""
    wrap = lambda s, ind="    ": textwrap.fill(" ".join(str(s).split()), width, initial_indent=ind, subsequent_indent=ind)
    p = r.get("params") or {}
    if r["type_or_reason"].startswith("compiled:"):
        check = json.dumps(p.get("checker"), indent=2, ensure_ascii=False)
    else:
        check = json.dumps(p, indent=2, ensure_ascii=False)
    lines = [f"Rule {r['id']}  ({r['file']}, line {r['line']})", wrap(r["text"]), "",
             f"Check: {r['type_or_reason']}", textwrap.indent(check, "    "), "",
             "Probe (the task the agent gets, with and without the instruction file):",
             wrap(r["probe"]["prompt"])]
    return "\n".join(lines)


def interactive(plan_path: pathlib.Path, plan: dict, redo: bool = False, ask=input, say=print) -> dict:
    """Walk through pending or stale checks (all of them with redo); a = approve, r = reject, s = skip, q = quit."""
    appr = load(plan_path)
    todo = [r for r in checks(plan) if redo or state(r, appr) in (PENDING, STALE)]
    say(f"{len(todo)} check(s) to review in {plan_path.name} ({len(checks(plan))} planned).")
    for i, r in enumerate(todo, 1):
        say("\n" + "-" * 72 + f"\n[{i}/{len(todo)}] " + ("(changed since last approval) " if state(r, appr) == STALE else ""))
        say(describe(r))
        try:
            while True:
                ans = ask("\nApprove this check? [a]pprove / [r]eject / [s]kip / [q]uit: ").strip().lower()
                if ans in ("a", "r", "s", "q"):
                    break
            if ans == "q":
                break
            if ans == "s":
                continue
            note = ask("Note (optional, Enter to skip): ").strip()
        except EOFError:  # input closed: stop here; decisions so far are already saved
            say("\nInput ended; stopping. Decisions made so far are saved.")
            break
        decide(plan, appr, r["id"], APPROVED if ans == "a" else REJECTED, note)
        save(plan_path, appr)  # saved after every decision, so quitting loses nothing
    return appr


def summary(plan: dict, appr: dict | None) -> dict:
    st = states(plan, appr) if appr is not None else {r["id"]: NOT_REVIEWED for r in checks(plan)}
    out = {k: 0 for k in (APPROVED, REJECTED, PENDING, STALE, NOT_REVIEWED)}
    for v in st.values():
        out[v] += 1
    return out
