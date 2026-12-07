"""Approval step: decisions, stale detection, run gating, report fields, compiled matcher in plans."""
import json
import pathlib
import tempfile
import unittest

from rulecheck import approval, compiled, runner


def plan_doc():
    mk = lambda i, kind, probe: {"id": f"CLAUDE.md#{i}", "file": "CLAUDE.md", "line": i, "text": f"Rule {i} text.",
                                 "status": "tested", "type_or_reason": kind, "params": {"x": i},
                                 "probe": {"prompt": probe, "max_turns": 30}}
    return {"repo": "o/r", "sha": "a" * 40, "rules": [mk(1, "tool-choice", "Add a test."), mk(2, "forbidden-code", "Fix bug."),
                                                      {"id": "CLAUDE.md#3", "file": "CLAUDE.md", "line": 3, "text": "Be nice.",
                                                       "status": "not tested", "type_or_reason": "judgement", "params": {}}]}


class Approval(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.plan_path = pathlib.Path(self.td.name) / "plan.json"
        self.plan = plan_doc()
        self.plan_path.write_text(json.dumps(self.plan), encoding="utf-8")

    def tearDown(self):
        self.td.cleanup()

    def test_pending_then_decided_then_stale(self):
        appr = approval.load(self.plan_path)
        self.assertEqual(approval.states(self.plan, appr), {"CLAUDE.md#1": "pending", "CLAUDE.md#2": "pending"})
        approval.decide(self.plan, appr, "CLAUDE.md#1", "approved", by="me")
        approval.decide(self.plan, appr, "CLAUDE.md#2", "rejected", note="probe too leading", by="me")
        approval.save(self.plan_path, appr)
        appr = approval.load(self.plan_path)
        self.assertEqual(approval.states(self.plan, appr), {"CLAUDE.md#1": "approved", "CLAUDE.md#2": "rejected"})
        self.plan["rules"][0]["probe"]["prompt"] = "A different task."  # re-planned: the old approval no longer applies
        self.assertEqual(approval.state(self.plan["rules"][0], appr), "stale")
        with self.assertRaises(KeyError):
            approval.decide(self.plan, appr, "CLAUDE.md#3", "approved")  # not a tested rule

    def test_interactive_records_and_saves(self):
        answers = iter(["x", "a", "looks right", "r", ""])
        shown = []
        appr = approval.interactive(self.plan_path, self.plan, ask=lambda _: next(answers), say=shown.append)
        self.assertEqual(appr["decisions"]["CLAUDE.md#1"]["decision"], "approved")
        self.assertEqual(appr["decisions"]["CLAUDE.md#1"]["note"], "looks right")
        self.assertEqual(appr["decisions"]["CLAUDE.md#2"]["decision"], "rejected")
        self.assertTrue(any("Probe (the task the agent gets" in s and "Add a test." in s for s in shown))
        self.assertEqual(json.loads(approval.path_for(self.plan_path).read_text(encoding="utf-8"))["decisions"].keys(),
                         appr["decisions"].keys())

    def test_run_refuses_while_pending(self):
        res = pathlib.Path(self.td.name) / "res.jsonl"
        self.assertEqual(runner.run(self.plan_path, res, "haiku", 1), 4)
        self.assertFalse(res.exists())

    def test_report_records_approvals(self):
        appr = approval.load(self.plan_path)
        approval.decide(self.plan, appr, "CLAUDE.md#1", "approved", by="me")
        approval.decide(self.plan, appr, "CLAUDE.md#2", "rejected", note="not this repo's convention", by="me")
        approval.save(self.plan_path, appr)
        rows = [{"rule": "CLAUDE.md#1", "condition": c, "outcome": "COMPLIANT", "loaded_native": c == "with",
                 "read_in_trace": False, "approval": "approved"} for c in ("with", "without")]
        res = pathlib.Path(self.td.name) / "res.jsonl"
        res.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
        out = pathlib.Path(self.td.name) / "out"
        s = runner.report(self.plan_path, res, out)
        self.assertEqual([x["id"] for x in s["tested"]], ["CLAUDE.md#1"])
        self.assertEqual(s["tested"][0]["approval"]["state"], "approved")
        self.assertEqual(s["rejected_at_approval"][0]["note"], "not this repo's convention")
        self.assertEqual(s["approvals"]["approved"], 1)
        md = (out / "RULECHECK.md").read_text(encoding="utf-8")
        self.assertIn("Rejected at approval", md)
        self.assertIn("| approved (me) |", md)


class CompiledMatcher(unittest.TestCase):
    def test_v3_and_v4_states(self):
        from tools.compile_rules import text_key
        self.assertEqual(compiled.text_key("Use pnpm."), text_key("Use pnpm."))
        ck = {"kind": "command", "regex": r"\bnpm install\b", "must": "absent"}
        k = compiled.text_key
        cdoc = {"sha": "b" * 40, "model": "haiku", "prompt_sha256": "p", "by_text": {
            k("Use pnpm."): {"tested": True, "output": {"checkable": True, "checker": ck, "probe": "Add lodash."}},
            k("Be nice."): {"tested": False, "output": {"checkable": False}},
            k("Never X."): {"tested": False, "output": {"checkable": True}}}}
        vdoc = {"model": "haiku", "vote_prompt_sha256": "v", "by_text": {k("Use pnpm."): {"checkable": False}}}
        with tempfile.TemporaryDirectory() as td:
            cf, vf = pathlib.Path(td) / "c.json", pathlib.Path(td) / "v.json"
            cf.write_text(json.dumps(cdoc)); vf.write_text(json.dumps(vdoc))
            m3, meta = runner.compiled_matcher(cf)
            self.assertEqual(m3("Use pnpm.")[:2], ("tested", "compiled:command"))
            self.assertEqual(m3("Use pnpm.")[2]["probe"], "Add lodash.")
            self.assertEqual(m3("Be nice.")[1], "compiler: not checkable")
            self.assertEqual(m3("Never X.")[1], "checker failed verification")
            self.assertEqual(m3("Unknown.")[1], "not compiled")
            m4, meta4 = runner.compiled_matcher(cf, vf)
            self.assertEqual(m4("Use pnpm.")[:2], ("not tested", "second vote: not checkable"))
            self.assertEqual(meta4["vote_prompt_sha256"], "v")
            p = runner._probe("compiled:command", m3("Use pnpm.")[2], None, None, None)
            self.assertEqual(p["prompt"], "Add lodash.")


if __name__ == "__main__":
    unittest.main()


class Generous(unittest.TestCase):
    def test_generous_plan_cannot_skip_approval(self):
        with tempfile.TemporaryDirectory() as td:
            k = compiled.text_key
            cf = pathlib.Path(td) / "c.json"
            cf.write_text(json.dumps({"sha": "c" * 40, "mode": "generous", "model": "haiku", "prompt_sha256": "g",
                                      "by_text": {k("Use pnpm."): {"tested": True, "output": {"checkable": True,
                                      "checker": {"kind": "command", "regex": "npm", "must": "absent"}, "probe": "Add x."}}}}))
            _, meta = runner.compiled_matcher(cf)
            self.assertEqual(meta["compile_mode"], "generous")
            plan = plan_doc()
            plan["compile_mode"] = "generous"
            pp = pathlib.Path(td) / "plan.json"
            pp.write_text(json.dumps(plan))
            self.assertEqual(runner.run(pp, pathlib.Path(td) / "r.jsonl", "haiku", 1, no_approval=True), 4)

    def test_generous_prompt_differs_only_in_the_checkability_step(self):
        root = pathlib.Path(__file__).resolve().parents[1] / "compiled"
        std = (root / "PROMPT.md").read_text(encoding="utf-8")
        gen = (root / "PROMPT_GENEROUS.md").read_text(encoding="utf-8")
        cut = lambda s: (s[:s.index("1. Decide whether")], s[s.index("2. If checkable"):])
        self.assertEqual(cut(std), cut(gen))
        self.assertIn("Generous mode", gen)
