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


if __name__ == "__main__":
    unittest.main()
