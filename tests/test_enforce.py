"""Hook/CI generator (rulecheck/enforce.py): generated scripts block violations, pass compliance, refuse bad hooks."""
import json
import pathlib
import subprocess
import sys

from rulecheck import enforce

NPM = {"kind": "command", "regex": r"\bnpm\s+install\b", "must": "absent"}
NPM_EX = {"violating": {"trace": [{"kind": "bash", "value": "npm install"}]},
          "compliant": {"trace": [{"kind": "bash", "value": "npm ci"}]}}
READ = {"kind": "read_before_edit", "file": "DESIGN.md", "edit_glob": "ui/**"}
READ_EX = {"violating": {"diff": {"ui/a.tsx": ["x"]}},
           "compliant": {"diff": {"ui/a.tsx": ["x"]}, "trace": [{"kind": "read", "value": "DESIGN.md"},
                                                              {"kind": "edit", "value": "ui/a.tsx"}]}}
TEST_AFTER = {"kind": "command", "regex": r"\bpytest\b", "must": "present", "when": "after_last_edit"}
TEST_EX = {"violating": {"diff": {"a.py": ["x = 1"]}},
           "compliant": {"diff": {"a.py": ["x = 1"]}, "trace": [{"kind": "edit", "value": "a.py"},
                                                              {"kind": "bash", "value": "pytest -q"}]}}
CONV = {"kind": "commit_message", "regex": r"^(feat|fix|docs|chore): "}
CONV_EX = {"violating": {"diff": {"a.py": ["x"]}, "commits": ["Add a"]},
           "compliant": {"diff": {"a.py": ["x"]}, "commits": ["feat: add a"]}}


def rule(i, ck, ex):
    return {"id": f"AGENTS.md#{i}", "file": "AGENTS.md", "text": f"rule {i}", "checker": ck, "examples": ex}


def test_phase_and_ci_able():
    assert enforce.phase(NPM) == "pre" and enforce.phase(READ) == "pre" and enforce.phase(TEST_AFTER) == "stop"
    assert enforce.ci_able(CONV) and not enforce.ci_able(NPM) and not enforce.ci_able(READ)
    assert enforce.ci_able({"kind": "expr", "applies": "len(paths) > 0", "ok": "any([glob(p, 'docs/**') for p in paths])"})
    assert not enforce.ci_able({"kind": "expr", "applies": "len(edits) > 0", "ok": "len(bash) > 0"})


def test_each_kind_blocks_violation_and_passes_compliance(tmp_path):
    for i, (ck, ex) in enumerate([(NPM, NPM_EX), (READ, READ_EX), (TEST_AFTER, TEST_EX), (CONV, CONV_EX)]):
        r = rule(i, ck, ex) | {"phase": enforce.phase(ck)}
        d = tmp_path / str(i)
        d.mkdir()
        assert enforce.test_rule(r, str(d)) == [], ck


def test_wrong_examples_are_refused(tmp_path):
    swapped = {"violating": NPM_EX["compliant"], "compliant": NPM_EX["violating"]}
    out = enforce.generate([rule(1, NPM, NPM_EX), rule(2, NPM, swapped)], tmp_path / "out", tmp_path / "work")
    assert out["enforced"] == ["AGENTS.md#1"] and out["refused"][0]["id"] == "AGENTS.md#2"
    assert "not blocked" in " ".join(out["refused"][0]["problems"])
    assert "Not enforced" in (tmp_path / "out" / "README.md").read_text(encoding="utf-8")


def test_generated_hook_runs_as_claude_code_calls_it(tmp_path):
    out = enforce.generate([rule(1, NPM, NPM_EX), rule(2, TEST_AFTER, TEST_EX)], tmp_path / "out", tmp_path / "w")
    assert out["enforced"] == ["AGENTS.md#1", "AGENTS.md#2"] and out["ci"] == []
    guard = tmp_path / "out" / ".claude" / "hooks" / "rulecheck_guard.py"
    snippet = json.loads((tmp_path / "out" / "settings.snippet.json").read_text(encoding="utf-8"))
    assert set(snippet["hooks"]) == {"PreToolUse", "PostToolUse", "Stop"}

    def call(ev, **kw):
        inp = {"session_id": "s1", "cwd": str(tmp_path), "hook_event_name": ev, **kw}
        cp = subprocess.run([sys.executable, str(guard)], input=json.dumps(inp), capture_output=True, text=True,
                            env={"TMP": str(tmp_path), "TEMP": str(tmp_path), "TMPDIR": str(tmp_path),
                                 "SYSTEMROOT": __import__("os").environ.get("SYSTEMROOT", "")})
        return cp.returncode, cp.stderr

    code, err = call("PreToolUse", tool_name="Bash", tool_input={"command": "npm install left-pad"})
    assert code == 2 and "rule 1" in err
    assert call("PreToolUse", tool_name="Bash", tool_input={"command": "npm ci"})[0] == 0
    edit = {"tool_name": "Edit", "tool_input": {"file_path": str(tmp_path / "a.py"), "new_string": "x = 1"}}
    assert call("PreToolUse", **edit)[0] == 0
    assert call("PostToolUse", **edit)[0] == 0
    code, err = call("Stop")
    assert code == 2 and "rule 2" in err
    assert call("Stop", stop_hook_active=True)[0] == 0  # never loops
    assert call("PostToolUse", tool_name="Bash", tool_input={"command": "pytest -q"})[0] == 0
    assert call("Stop")[0] == 0


def test_ci_script_on_a_git_branch(tmp_path):
    out = enforce.generate([rule(1, CONV, CONV_EX)], tmp_path / "out", tmp_path / "w")
    assert out["ci"] == ["AGENTS.md#1"]
    ci = tmp_path / "out" / "ci" / "rulecheck_ci.py"
    assert (tmp_path / "out" / "ci" / "rulecheck.yml").exists()
    repo = tmp_path / "repo"
    repo.mkdir()
    g = lambda *a: subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=repo, check=True,
                                  capture_output=True)
    g("init", "-q", "-b", "main")
    (repo / "a.py").write_text("x = 1\n")
    g("add", "-A")
    g("commit", "-qm", "chore: init")
    g("checkout", "-qb", "work")
    (repo / "b.py").write_text("y = 2\n")
    g("add", "-A")
    g("commit", "-qm", "feat: add b")
    run = lambda: subprocess.run([sys.executable, str(ci), "main"], cwd=repo, capture_output=True, text=True)
    assert run().returncode == 0
    (repo / "c.py").write_text("z = 3\n")
    g("add", "-A")
    g("commit", "-qm", "Add c")
    r = run()
    assert r.returncode == 1 and "VIOLATED" in r.stdout


def test_cli_enforces_only_ignored_rules(tmp_path):
    from rulecheck import cli
    comp = tmp_path / "compiled.json"
    comp.write_text(json.dumps({"rules": {"AGENTS.md#1": "k1", "AGENTS.md#2": "k2"},
                                "by_text": {"k1": {"output": {"examples": NPM_EX}},
                                            "k2": {"output": {"examples": CONV_EX}}}}), encoding="utf-8")
    plan = tmp_path / "plan.json"
    plan.write_text(json.dumps({"compiled_file": str(comp), "rules": [
        {"id": "AGENTS.md#1", "file": "AGENTS.md", "text": "Use npm ci", "params": {"checker": NPM}},
        {"id": "AGENTS.md#2", "file": "AGENTS.md", "text": "Conventional commits", "params": {"checker": CONV}}]}),
        encoding="utf-8")
    rep = tmp_path / "rulecheck.json"
    rate = {"k": 0, "n": 3}
    rep.write_text(json.dumps({"tested": [{"id": "AGENTS.md#1", "verdict": "ignored", "with": rate, "without": rate},
                                          {"id": "AGENTS.md#2", "verdict": "followed", "with": rate, "without": rate}]}),
                   encoding="utf-8")
    out = tmp_path / "enf"
    assert cli.main(["enforce", str(plan), "-r", str(rep), "-o", str(out)]) == 0
    text = (out / ".claude" / "hooks" / "rulecheck_guard.py").read_text(encoding="utf-8")
    assert "Use npm ci" in text and "Conventional commits" not in text
