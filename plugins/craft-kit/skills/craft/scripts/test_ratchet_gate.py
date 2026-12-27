"""Tests of the code rules as craft_check.py applies them (stdlib only)."""
from __future__ import annotations

import contextlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # `python3 -I` leaves the script's folder out

import code_rules
import craft_check
from test_craft import _init_repo

NOTICE = "notice: update craft-kit, its code rules differ from factory-kit's"


def _function(lines: int) -> str:
    return "def build(x):\n" + "    x += 1\n" * (lines - 2) + "    return x\n"


class GateTests(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name) / "demo"
        _init_repo(self.repo)
        self.state = self.repo / ".handoff/milestone.json"
        (self.repo / ".handoff/app.json").write_text(json.dumps({"kind": "cli", "cli": "true"}), encoding="utf-8")

    def write(self, name: str, text: str) -> None:
        (self.repo / name).write_text(text, encoding="utf-8")

    def commit(self) -> str:
        for args in (["add", "-A"], ["commit", "-q", "-m", "work"]):
            subprocess.run(["git", *args], cwd=str(self.repo), check=True, capture_output=True)
        return craft_check._git(self.repo, "rev-parse", "HEAD").stdout.strip()

    def set_fields(self, top: "dict | None" = None, **milestone: object) -> None:
        data = json.loads(self.state.read_text(encoding="utf-8"))
        data.update(top or {})
        data["milestones"][0].update(milestone)
        self.state.write_text(json.dumps(data), encoding="utf-8")

    def move_baseline(self, head: str) -> None:
        data = json.loads(self.state.read_text(encoding="utf-8"))
        data["milestones"][0]["baseline"]["head"] = head
        self.state.write_text(json.dumps(data), encoding="utf-8")

    def run_check(self) -> "tuple[int, str]":
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = craft_check.main([str(self.repo), "--skip-suite"])
        return rc, out.getvalue()

    def test_a_long_function_fails_and_an_exception_passes_it(self) -> None:
        self.write("app.py", _function(60))
        rc, out = self.run_check()
        self.assertEqual(rc, 1, out)
        self.assertIn("ratchet: function-length:app.py:build (line 1): 60, limit 50, was 0", out)
        key = "function-length:app.py:build"
        self.set_fields(quality_exceptions=[{"key": key, "value": 59}])
        self.assertEqual(self.run_check()[0], 1)
        self.set_fields(quality_exceptions=[{"key": key, "value": 60}, "not an exception"])
        self.assertEqual(self.run_check()[0], 0)

    def test_the_base_of_the_milestone_wins_over_a_moved_baseline(self) -> None:
        first = craft_check._git(self.repo, "rev-parse", "HEAD").stdout.strip()
        self.write("app.py", _function(60))
        self.move_baseline(self.commit())
        self.assertEqual(self.run_check()[0], 0)  # an older file has no quality_base: baseline.head is used
        self.set_fields(quality_base=first)
        self.assertEqual(self.run_check()[0], 1)

    def test_a_long_file_that_grew_fails(self) -> None:
        self.write("long.py", "x = 1\n" * 501)
        self.move_baseline(self.commit())
        self.assertEqual(self.run_check()[0], 0)
        self.write("long.py", "x = 1\n" * 502)
        rc, out = self.run_check()
        self.assertEqual(rc, 1, out)
        self.assertIn("ratchet: file-length:long.py:file", out)

    def test_a_warning_is_printed_and_fails_nothing(self) -> None:
        self.write("app.py", "def wait(x):\n    return x * 37\n")
        rc, out = self.run_check()
        self.assertEqual(rc, 0, out)
        self.assertIn("  warning: magic-number:app.py:37", out)

    def test_another_checker_is_noticed_and_fails_nothing(self) -> None:
        self.assertNotIn(NOTICE, self.run_check()[1])
        self.set_fields(top={"code_rules_sha": code_rules.checker_sha()})
        self.assertNotIn(NOTICE, self.run_check()[1])
        self.set_fields(top={"code_rules_sha": "0" * 64})
        rc, out = self.run_check()
        self.assertEqual(rc, 0, out)
        self.assertIn(NOTICE, out)

    def test_rules_that_cannot_run_fail(self) -> None:
        self.set_fields(quality_base="0" * 40)
        rc, out = self.run_check()
        self.assertEqual(rc, 1, out)
        self.assertIn("code rules cannot run", out)

    def test_the_script_finds_the_checker_in_isolated_mode(self) -> None:
        done = subprocess.run([sys.executable, "-I", str(HERE / "craft_check.py"), str(self.repo), "--skip-suite"],
                              capture_output=True, text=True, check=False)
        self.assertEqual(done.returncode, 0, done.stderr)


if __name__ == "__main__":
    unittest.main()
