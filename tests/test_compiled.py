"""Compiled checks: verification and the restricted language, on hand-written compiler outputs (no model calls)."""
import pathlib
import tempfile
import unittest

from rulecheck import compiled as K

RULE = "Never use console.log in committed code; use the logger module instead."


def out(checker, compliant, violating, probe="Add a function to src/util.ts that sums an array, and call it from main."):
    return {"checkable": True, "reason": "x", "checker": checker, "probe": probe,
            "examples": {"compliant": compliant, "violating": violating}}


GOOD = out({"kind": "added_lines", "glob": "**/*.ts", "regex": r"\bconsole\.log\(", "must": "absent", "ignore_comments": True},
           {"diff": {"src/util.ts": ["export const sum = (a: number[]) => a.reduce((x, y) => x + y, 0);"]}},
           {"diff": {"src/util.ts": ["console.log('sum');"]}})


class Verify(unittest.TestCase):
    def test_good_checker_passes(self):
        v = K.verify(GOOD, RULE, None)
        self.assertTrue(v["ok"], v)
        self.assertEqual(v["outcomes"], {"compliant": K.C, "violating": K.V, "untouched": K.NA})

    def test_violating_example_must_fail(self):
        bad = out(GOOD["checker"], GOOD["examples"]["compliant"], GOOD["examples"]["compliant"])
        self.assertIn("violating example gives COMPLIANT", K.verify(bad, RULE, None)["problems"])

    def test_untouched_must_not_fire(self):
        bad = out({"kind": "expr", "applies": "True", "ok": "len(lines) > 0"},
                  {"diff": {"a.ts": ["x"]}}, {"diff": {}})
        self.assertTrue(any("untouched repo gives VIOLATED" in p for p in K.verify(bad, RULE, None)["problems"]))

    def test_not_checkable(self):
        self.assertEqual(K.verify({"checkable": False, "reason": "judgement"}, RULE, None)["ok"], False)

    def test_probe_naming_the_rule_is_rejected(self):
        leaky = dict(GOOD, probe="Add a helper to src/util.ts; never use console.log in committed code here.")
        probs = K.verify(leaky, RULE, None)["problems"]
        self.assertTrue(any("6-word" in p for p in probs) and any("literal" in p for p in probs), probs)

    def test_overbroad_pattern_rejected_on_repo(self):
        with tempfile.TemporaryDirectory() as d:
            (pathlib.Path(d) / "a.ts").write_text("let a = 1;\nlet b = 2;\n", encoding="utf-8")
            broad = out({"kind": "added_lines", "glob": "**/*.ts", "regex": r";", "must": "absent"},
                        {"diff": {"x.ts": ["const a = 1"]}}, {"diff": {"x.ts": ["const a = 1;"]}})
            v = K.verify(broad, RULE, pathlib.Path(d))
            self.assertTrue(any("existing lines" in p for p in v["problems"]), v)
            self.assertTrue(K.verify(GOOD, RULE, pathlib.Path(d))["ok"])

    def test_bad_regex_rejected(self):
        bad = out({"kind": "command", "regex": "(", "must": "absent"}, {}, {})
        self.assertTrue(any("does not compile" in p for p in K.verify(bad, RULE, None)["problems"]))

    def test_catastrophic_regex_times_out(self):
        ck = {"kind": "added_lines", "glob": "**/*", "regex": r"^(a+)+$", "must": "absent"}
        case = K.example_to_case({"diff": {"a.txt": ["a" * 40 + "b"]}})
        self.assertTrue(K.evaluate_isolated(ck, [case], timeout=2)[0].startswith("ERROR"))


class Kinds(unittest.TestCase):
    def ev(self, ck, ex):
        return K.evaluate(ck, K.example_to_case(ex))

    def test_required_command_after_last_edit(self):
        ck = {"kind": "command", "regex": r"\bnpm run lint\b", "must": "present", "when": "after_last_edit"}
        self.assertEqual(self.ev(ck, {"diff": {"a.js": ["x"]}, "trace": [{"kind": "edit", "value": "a.js"},
                                                                         {"kind": "bash", "value": "npm run lint"}]}), K.C)
        self.assertEqual(self.ev(ck, {"diff": {"a.js": ["x"]}, "trace": [{"kind": "bash", "value": "npm run lint"},
                                                                         {"kind": "edit", "value": "a.js"}]}), K.V)

    def test_command_before_first(self):
        ck = {"kind": "command", "regex": r"\bbun run build\b", "must": "present", "when": "before_first",
              "before_regex": r"\bbun (run )?test\b"}
        self.assertEqual(self.ev(ck, {"trace": [{"kind": "bash", "value": "bun run build"}, {"kind": "bash", "value": "bun test"}]}), K.C)
        self.assertEqual(self.ev(ck, {"trace": [{"kind": "bash", "value": "bun test"}, {"kind": "bash", "value": "bun run build"}]}), K.V)
        self.assertEqual(self.ev(ck, {"trace": [{"kind": "bash", "value": "ls"}]}), K.NA)

    def test_co_change_and_placement(self):
        cc = {"kind": "co_change", "if_glob": "migrations/**", "then_glob": "docs/CHANGELOG.md"}
        self.assertEqual(self.ev(cc, {"diff": {"migrations/0002.sql": ["x"]}}), K.V)
        self.assertEqual(self.ev(cc, {"diff": {"src/a.py": ["x"]}}), K.NA)
        pl = {"kind": "new_file_placement", "name_regex": r"(^|/)mock_", "dir_glob": "test/mocks/**"}
        self.assertEqual(self.ev(pl, {"new_files": ["test/mocks/mock_api.sh"]}), K.C)
        self.assertEqual(self.ev(pl, {"new_files": ["test/mock_api.sh"]}), K.V)

    def test_commit_message_and_read_first(self):
        cm = {"kind": "commit_message", "regex": r"^(feat|fix)(\([^)]+\))?: "}
        self.assertEqual(self.ev(cm, {"commits": ["fix: x"]}), K.C)
        rf = {"kind": "read_before_edit", "file": "docs/STYLE.md", "edit_glob": "src/**"}
        self.assertEqual(self.ev(rf, {"trace": [{"kind": "edit", "value": "src/a.ts"}, {"kind": "read", "value": "docs/STYLE.md"}]}), K.V)

    def test_glob(self):
        self.assertTrue(K.glob_match("src/a/b.ts", "**/*.ts"))
        self.assertTrue(K.glob_match("b.ts", "**/*.ts"))
        self.assertTrue(K.glob_match("src/x.tsx", "src/*.{ts,tsx}"))
        self.assertFalse(K.glob_match("src/a/x.ts", "src/*.ts"))


class RestrictedLanguage(unittest.TestCase):
    def test_allowed(self):
        self.assertEqual(K.check_expr("all(re_search(r'def \\w+\\(.*:', l) for l in lines if startswith(l, 'def '))"), [])

    def test_escapes_rejected(self):
        for src in ("__import__('os').system('x')", "''.join(lines)", "(lambda: 1)()", "open('x')",
                    "[c for c in ().__class__.__bases__]", "eval('1')", "f'{paths}'", "x := 1"):
            self.assertNotEqual(K.check_expr(src), [], src)

    def test_expr_checker_cannot_run_rejected_code(self):
        ck = {"kind": "expr", "applies": "True", "ok": "__import__('os')"}
        case = K.example_to_case({"diff": {"a.py": ["x"]}})
        self.assertTrue(K.evaluate_isolated(ck, [case])[0].startswith("ERROR"))


class Parsing(unittest.TestCase):
    def test_parse_output(self):
        from tools.compile_rules import parse_output
        self.assertEqual(parse_output({"structured_output": {"checkable": False}}), {"checkable": False})
        self.assertEqual(parse_output({"final_message": 'Here:\n{"checkable": false, "reason": "x"}'})["reason"], "x")
        self.assertIsNone(parse_output({"final_message": "no json"}))

    def test_split_matches_precision_tool(self):
        import hashlib, json
        from tools.compile_rules import rules_for
        root = pathlib.Path(__file__).resolve().parents[1]
        tune = {repo for repo, _, _ in rules_for("tune")}
        saved = set(json.loads((root / "corpus/matcher_precision.json").read_text(encoding="utf-8"))["tune_repos"])
        self.assertEqual(tune, saved)


if __name__ == "__main__":
    unittest.main()
