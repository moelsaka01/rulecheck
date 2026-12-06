"""Checker controls (PLAN §3). Run: python -m unittest discover -s tests"""
import json
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from rulecheck.checkers import NA, C, V, Call, Change, check, selftest  # noqa: E402
from rulecheck.rules import match  # noqa: E402


class ControlsOnCorpus(unittest.TestCase):
    def test_every_corpus_instance_passes_its_controls(self):
        """Every parameter set the matchers produce on the 30-repo corpus passes compliant/violating/untouched."""
        n = 0
        for line in open(ROOT / "corpus" / "rules.jsonl", encoding="utf-8"):
            r = json.loads(line)
            st, rtype, p = match(r["raw"] or r["text"], None)
            if st != "tested":
                continue
            n += 1
            self.assertEqual(selftest(rtype, p), [], (r["uid"], p))
        self.assertGreater(n, 20)


class EdgeCases(unittest.TestCase):
    def test_forbidden_code_ignores_other_files_and_comments(self):
        p = {"regex": r"\.unwrap\(\)", "glob": "**/*.rs", "strip_comments": True}
        self.assertEqual(check("forbidden-code", p, Change(["a.py"], {"a.py": ["x.unwrap()"]}), []), NA)
        self.assertEqual(check("forbidden-code", p, Change(["a.rs"], {"a.rs": ["// x.unwrap()"]}), []), C)
        self.assertEqual(check("forbidden-code", p, Change(["src/a.rs"], {"src/a.rs": ["let y = x.unwrap();"]}), []), V)

    def test_printf_placeholder_in_named_file_only(self):
        st, t, p = match("Never put fmt.Sprintf-style placeholders (%s, %d, …) in translatable strings — "
                         "the fields of `TranslationSet` in `pkg/i18n/english.go`.", None)
        self.assertEqual((st, t, p["glob"]), ("tested", "forbidden-code", "pkg/i18n/english.go"))
        self.assertEqual(check(t, p, Change(["pkg/gui/x.go"], {"pkg/gui/x.go": ['fmt.Sprintf("%d", n)']}), []), NA)
        self.assertEqual(check(t, p, Change(["pkg/i18n/english.go"], {"pkg/i18n/english.go":
                                                                         ['CopiedN: "Copied {{.count}} items",']}), []), C)

    def test_required_command_on_commit(self):
        p = {"command": "just format", "regex": r"just\s+format", "trigger": "commit"}
        tr = [Call("edit", "a.go"), Call("bash", "just format"), Call("edit", "b.go"), Call("bash", "git commit -m x")]
        self.assertEqual(check("required-command", p, Change(["a.go"]), tr), V)  # an edit after the format run
        self.assertEqual(check("required-command", p, Change(["a.go"]), [Call("edit", "a.go")]), NA)  # no commit

    def test_read_first_via_bash_cat(self):
        p = {"file": "docs/STYLE.md"}
        tr = [Call("bash", "cat docs/STYLE.md"), Call("edit", "a.go")]
        self.assertEqual(check("read-first", p, Change(["a.go"]), tr), C)

    def test_tool_choice_not_triggered_without_activity(self):
        p = {"preferred": "just", "forbidden": "make", "regex": r"(^|[;&|]\s*|\s)make(\s|$)"}
        self.assertEqual(check("tool-choice", p, Change(), [Call("bash", "ls")]), NA)
        self.assertEqual(check("tool-choice", p, Change(), [Call("bash", "make build")]), V)
        self.assertEqual(check("tool-choice", p, Change(), [Call("bash", "go build ./...")]), C)

    def test_protected_dir_glob(self):
        p = {"glob": "pkg/i18n/translations/**"}
        self.assertEqual(check("protected-path", p, Change(["pkg/i18n/translations/de.json"]), []), V)
        self.assertEqual(check("protected-path", p, Change(["pkg/i18n/english.go"]), []), C)


if __name__ == "__main__":
    unittest.main()
