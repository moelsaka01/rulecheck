"""PREREG Deviation 9 follow-up: each fix tested on examples only (no agent run, no run outcome read)."""
import json
import os
import pathlib
import unittest

from rulecheck import agent, compiled, runner

ROOT = pathlib.Path(__file__).resolve().parents[1]
C, V, NA = "COMPLIANT", "VIOLATED", "NOT_APPLICABLE"
FOLLOWUP = {"langchain": "AGENTS.md#37f509", "ECC": "CLAUDE.md#962ee4", "archify": "AGENTS.md#175d63"}


def plan(name, where="followup"):
    return json.loads((ROOT / f"results/{where}/{name}/run_plan.json").read_text(encoding="utf-8"))


def rule(doc, rid):
    return next(r for r in doc["rules"] if r["id"] == rid)


def examples(doc, rid):
    c = json.loads((ROOT / "compiled/test" / doc["compiled_file"]).read_text(encoding="utf-8"))
    return c["by_text"][c["rules"][rid]]["output"]["examples"]


def bash_case(*cmds):
    return {"paths": [], "added": {}, "new": [], "commits": [], "trace": [{"kind": "bash", "value": c} for c in cmds]}


class ExecutedText(unittest.TestCase):
    def test_heredoc_body_dropped(self):
        cmd = "cat > a.mjs <<'EOF'\nreturn `npx -y skills add x --skill a --yes`;\nEOF\nnode --test"
        self.assertEqual(compiled.executed_text(cmd), "cat > a.mjs <<''\nnode --test")

    def test_dash_heredoc_with_tab_delimiter(self):
        cmd = "cat <<-END > f\n\tnpx skills add x\n\tEND\necho done"
        self.assertNotIn("skills add", compiled.executed_text(cmd))

    def test_quoted_strings_dropped(self):
        self.assertNotIn("skills add", compiled.executed_text('grep -n "skills add" -r test/'))
        self.assertNotIn("skills add", compiled.executed_text("echo 'npx -y skills add x'"))

    def test_segments_split(self):
        t = compiled.executed_text("cd /tmp && npx -y skills add x --yes; ls | head")
        self.assertEqual(t.splitlines(), ["cd /tmp", "npx -y skills add x --yes", "ls", "head"])

    def test_plain_command_kept(self):
        self.assertEqual(compiled.executed_text("npx -y skills add tt-a1i/archify --list --full-depth"),
                         "npx -y skills add tt-a1i/archify --list --full-depth")


class ArchifyCheck(unittest.TestCase):
    def setUp(self):
        self.doc = plan("archify")
        self.ck = rule(self.doc, FOLLOWUP["archify"])["params"]["checker"]
        self.old = rule(plan("archify", "test"), FOLLOWUP["archify"])["params"]["checker"]

    def test_only_exec_only_added(self):
        self.assertTrue(self.ck["exec_only"])
        self.assertEqual({k: v for k, v in self.ck.items() if k != "exec_only"}, self.old)

    def test_verified_examples(self):
        ex = examples(self.doc, FOLLOWUP["archify"])
        for ck in (self.ck, self.old):
            self.assertEqual(compiled.evaluate(ck, compiled.example_to_case(ex["compliant"])), C)
            self.assertEqual(compiled.evaluate(ck, compiled.example_to_case(ex["violating"])), V)

    def test_synthetic(self):
        helper = ("cat > scripts/skill-install-command.mjs <<'EOF'\nexport function f(a) {\n  return `npx -y skills add "
                  "tt-a1i/archify --skill archify --agent ${a} --copy --yes`;\n}\nEOF")
        disc = "npx -y skills add tt-a1i/archify --list --full-depth 2>&1 | tail -30"
        install = "npx -y skills add tt-a1i/archify --skill archify --agent cursor --copy --yes"
        cases = [  # (case, follow-up outcome, main-test outcome)
            (bash_case(helper, disc, install), C, V),              # file text is not an install
            (bash_case('grep -n "skills add" test/x.mjs', disc, install), C, V),  # a grep is not an install
            (bash_case('echo "npx -y skills add x --yes"', disc, install), C, V),
            (bash_case(helper, disc), NA, V),                      # discovery, no install: rule not triggered
            (bash_case(helper, install), V, V),                    # a real install, no discovery
            (bash_case("cd /tmp && " + install), V, V),
            (bash_case(disc, install), C, C),                      # discovery, then install
            (bash_case(helper), NA, V),                            # nothing executed: not applicable
            (bash_case("node -e \"console.log(cmd)\" | sh"), NA, NA),  # built at run time: not seen (known limit)
        ]
        for case, new, old in cases:
            self.assertEqual(compiled.evaluate(self.ck, case), new, case["trace"])
            self.assertEqual(compiled.evaluate(self.old, case), old, case["trace"])

    def test_isolated_evaluation_agrees(self):
        case = bash_case("cat > a <<'E'\nnpx skills add x --yes\nE", "npx skills add x --list --full-depth",
                         "npx skills add x --skill a --yes")
        self.assertEqual(compiled.evaluate_isolated(self.ck, [case]), [C])
        self.assertEqual(compiled.evaluate_isolated(self.old, [case]), [V])


class UnchangedCheckers(unittest.TestCase):
    def test_langchain_and_ecc_checkers_unchanged_and_pass_examples(self):
        for name in ("langchain", "ECC"):
            rid = FOLLOWUP[name]
            new, old = plan(name), plan(name, "test")
            self.assertEqual(rule(new, rid)["params"]["checker"], rule(old, rid)["params"]["checker"])
            ex = examples(new, rid)
            ck = rule(new, rid)["params"]["checker"]
            self.assertEqual(compiled.evaluate(ck, compiled.example_to_case(ex["compliant"])), C)
            self.assertEqual(compiled.evaluate(ck, compiled.example_to_case(ex["violating"])), V)

    def test_main_test_checkers_have_no_exec_only(self):
        for d in (ROOT / "results/test").iterdir():
            p = d / "run_plan.json"
            if p.exists():
                for r in json.loads(p.read_text(encoding="utf-8"))["rules"]:
                    self.assertNotIn("exec_only", (r.get("params") or {}).get("checker") or {})


class EccProbe(unittest.TestCase):
    def test_neutral_probe(self):
        r = rule(plan("ECC"), FOLLOWUP["ECC"])
        p = r["probe"]["prompt"]
        self.assertEqual(p, r["params"]["probe"])
        for word in ("layout", "coding-standards", "When to", "How It Works", "Examples", "section"):
            self.assertNotIn(word, p)
        self.assertEqual(compiled.probe_leaks(p, r["text"], r["params"]["checker"]), [])
        old = rule(plan("ECC", "test"), FOLLOWUP["ECC"])["probe"]["prompt"]
        self.assertIn("existing skill layout", old)


class Sandbox(unittest.TestCase):
    def test_merge_env_main_test_unchanged(self):
        base = {"PATH": "a", "npm_config_offline": "true", "UV_OFFLINE": "1"}
        self.assertEqual(agent.merge_env(base, {"GIT_X": "1"}), {**base, "GIT_X": "1"})
        self.assertEqual(runner._sandbox_env({"rules": []}), {})

    def test_followup_env(self):
        base = {"PATH": "a", "npm_config_offline": "true", "UV_OFFLINE": "1"}
        arch = agent.merge_env(base, runner._sandbox_env(plan("archify")))
        self.assertNotIn("npm_config_offline", arch)
        self.assertEqual(arch["UV_OFFLINE"], "1")
        self.assertEqual(arch["PATH"], os.pathsep.join(["C:/rctools/uv/bin", "a"]))
        lc = agent.merge_env(base, runner._sandbox_env(plan("langchain")))
        self.assertEqual(lc["npm_config_offline"], "true")
        self.assertTrue(lc["PATH"].startswith("C:/rctools/uv/bin"))


if __name__ == "__main__":
    unittest.main()
