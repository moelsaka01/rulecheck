import unittest

from rulecheck.loading import claude_code_loads, links

F, L = "100644", "120000"


class Loading(unittest.TestCase):
    def test_agents_alone(self):
        self.assertEqual(claude_code_loads({"AGENTS.md": (F, "x")}), {"AGENTS.md": True})

    def test_agents_next_to_claude(self):
        self.assertEqual(claude_code_loads({"AGENTS.md": (F, "x"), "CLAUDE.md": (F, "y")}),
                         {"AGENTS.md": False, "CLAUDE.md": True})

    def test_import(self):
        self.assertTrue(claude_code_loads({"AGENTS.md": (F, "x"), "CLAUDE.md": (F, "@AGENTS.md\n")})["AGENTS.md"])

    def test_claude_symlink_to_agents(self):
        t = {"AGENTS.md": (F, "x"), "CLAUDE.md": (L, "AGENTS.md")}
        self.assertEqual(claude_code_loads(t), {"AGENTS.md": True})
        self.assertEqual(links(t), {"CLAUDE.md": "AGENTS.md"})

    def test_agents_symlink_to_claude(self):
        self.assertEqual(claude_code_loads({"AGENTS.md": (L, "CLAUDE.md"), "CLAUDE.md": (F, "y")}), {"CLAUDE.md": True})

    def test_gemini_cursorrules_never(self):
        self.assertEqual(claude_code_loads({"GEMINI.md": (F, "x"), ".cursorrules": (F, "y")}),
                         {"GEMINI.md": False, ".cursorrules": False})


if __name__ == "__main__":
    unittest.main()
