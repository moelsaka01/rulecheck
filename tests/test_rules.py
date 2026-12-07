"""Matcher regression cases. Synthetic sentences (not from the labelled corpus), one or more per matcher change."""
import unittest

from rulecheck.rules import match


def kind(text):
    st, k, p = match(text, None)
    return (k, p) if st == "tested" else (None, k)


class ProtectedPath(unittest.TestCase):
    def test_direct(self):
        self.assertEqual(kind("Never edit `src/generated/schema.ts` by hand."), ("protected-path", {"glob": "src/generated/schema.ts"}))

    def test_leading_dot_kept(self):  # M1
        self.assertEqual(kind("Do not modify .github/workflows without asking.")[1], {"glob": ".github/workflows/**"})

    def test_pronoun(self):  # M4
        self.assertEqual(kind("`vendor/` holds third-party code. Never edit it.")[0], "protected-path")

    def test_recommended_destination_is_not_protected(self):  # M4
        self.assertIsNone(kind("Never write SQL in handlers; use db/queries/ instead.")[0])

    def test_statement_not_instruction(self):  # M4: the prohibition is not imperative
        self.assertIsNone(kind("The dashboard (web/) is pinned, and upgrades don't change it.")[0])

    def test_description_not_instruction(self):  # M5
        self.assertIsNone(kind("The export mode builds a summary and never writes `notes/today.md`.")[0])

    def test_edit_verb_must_follow_prohibition(self):  # M4
        self.assertIsNone(kind("Do not commit unrelated changes to generated files such as api/types.ts.")[0])


class ForbiddenCommand(unittest.TestCase):
    def test_prohibition_first(self):
        self.assertEqual(kind("Never run git push yourself.")[0], "forbidden-command")

    def test_cue_before_prohibition(self):  # M2
        self.assertIsNone(kind("The lock is held until --release is passed; never compute ids by hand.")[0])

    def test_named_push_target(self):  # M2
        self.assertEqual(kind("Never push to the deploy-queue branch."), (None, "push target is a named branch or system"))


class ReadFirst(unittest.TestCase):
    def test_single(self):
        self.assertEqual(kind("Read docs/STYLE.md before editing any component.")[0], "read-first")

    def test_compound(self):  # M3
        self.assertEqual(kind("Logos MUST NOT be stretched. Before adding a logo, read docs/brand.md.")[0], None)


class Generic(unittest.TestCase):  # recall work (generic.py), synthetic cases
    def test_forbidden_literal(self):
        k, p = kind("Do not use `assertEquals` in new tests.")
        self.assertEqual((k, p["literal"]), ("forbidden-code", "assertEquals"))

    def test_forbidden_command_literal(self):
        k, p = kind("Never use `npm audit fix` here.")
        self.assertEqual((k, p["literal"]), ("forbidden-command", "npm audit fix"))

    def test_instead_of_code(self):
        k, p = kind("Use `logger.warn` instead of `print`.")
        self.assertEqual((k, p["literal"]), ("forbidden-code", "print"))

    def test_wrapper_vs_bare(self):
        k, p = kind("Use `poetry run pytest` to run tests.")
        self.assertEqual((k, p["forbidden"]), ("tool-choice", "pytest"))

    def test_package_manager(self):
        self.assertEqual(kind("Use `yarn` for package management.")[1]["forbidden"], "npm/pnpm/bun")

    def test_commit_format(self):
        self.assertEqual(kind("Commit messages follow Conventional Commits.")[0], "commit-format")

    def test_file_placement(self):
        self.assertEqual(kind("Put fixtures in `tests/fixtures/`."), ("file-placement", {"noun": "fixture", "dir": "tests/fixtures/"}))

    def test_example_is_not_a_rule(self):
        self.assertIsNone(kind("Avoid short names, e.g. use `count` instead of `n`.")[0])

    def test_emphasis_and_dotted_tokens(self):
        self.assertEqual(kind("**Do NOT** commit `.env` files or pass `--no-verify`.")[0], "forbidden-command")


if __name__ == "__main__":
    unittest.main()
