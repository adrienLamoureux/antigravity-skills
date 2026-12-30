"""Unit tests for craft_check.py and craft_status.py (stdlib only)."""
from __future__ import annotations

import contextlib
import hashlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import assign_orders
import craft_check  # noqa: E402
import craft_status  # noqa: E402


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _init_repo(repo: Path) -> str:
    repo.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "init", "-b", "main"], cwd=str(repo), check=True, capture_output=True)
    subprocess.run(["git", "config", "user.name", "t"], cwd=str(repo), check=True, capture_output=True)
    subprocess.run(["git", "config", "user.email", "t@local"], cwd=str(repo), check=True, capture_output=True)
    (repo / ".gitignore").write_text(".handoff/\n__pycache__/\n", encoding="utf-8")
    (repo / "docs").mkdir()
    (repo / "docs/charter.md").write_text("# Demo\n", encoding="utf-8")
    (repo / "docs/spec.md").write_text("# Spec\n- **R1**: Works.\n", encoding="utf-8")
    (repo / "tests").mkdir()
    (repo / "tests/test_base.py").write_text("import unittest\nclass T(unittest.TestCase):\n    def test_ok(self): self.assertTrue(True)\n", encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=str(repo), check=True, capture_output=True)
    subprocess.run(["git", "commit", "-q", "-m", "init"], cwd=str(repo), check=True, capture_output=True)
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=str(repo), capture_output=True, text=True, check=True).stdout.strip()
    handoff = repo / ".handoff"
    handoff.mkdir()
    state = {
        "version": 1,
        "slug": "demo",
        "milestones": [
            {
                "id": "m1",
                "outcome": "Build demo",
                "state": "ready-for-engineering",
                "round": 1,
                "max_rounds": 3,
                "requirements": ["R1"],
                "baseline": {
                    "head": head,
                    "files": {
                        "docs/charter.md": _sha(repo / "docs/charter.md"),
                        "docs/spec.md": _sha(repo / "docs/spec.md"),
                        "tests/test_base.py": _sha(repo / "tests/test_base.py"),
                    },
                    "protected": {},
                },
            }
        ],
    }
    (handoff / "milestone.json").write_text(json.dumps(state, indent=2), encoding="utf-8")
    return head


class CraftTests(unittest.TestCase):
    def test_pass_and_mark_delivered(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "demo"
            _init_repo(repo)
            (repo / "app.py").write_text("def double(n):\n    return n * 2\n", encoding="utf-8")
            (repo / ".handoff/app.json").write_text(
                json.dumps({"kind": "cli", "cli": "python3 app.py", "suite": "python3 -m unittest discover -s tests"}),
                encoding="utf-8",
            )
            subprocess.run(["git", "add", "app.py"], cwd=str(repo), check=True, capture_output=True)
            subprocess.run(["git", "commit", "-q", "-m", "feat: add double"], cwd=str(repo), check=True, capture_output=True)

            rc = craft_check.main([str(repo), "--mark-delivered"])
            self.assertEqual(rc, 0)
            state = json.loads((repo / ".handoff/milestone.json").read_text(encoding="utf-8"))
            self.assertEqual(state["milestones"][0]["state"], "delivered")
            self.assertEqual(craft_status.main([str(repo), "--no-usage"]), 0)

    def test_blocks_tamper_and_deploy(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "demo"
            _init_repo(repo)
            (repo / "docs/spec.md").write_text("# Tampered\n", encoding="utf-8")
            (repo / ".handoff/app.json").write_text(json.dumps({"kind": "cli", "cli": "cdk deploy"}), encoding="utf-8")
            self.assertEqual(craft_check.main([str(repo), "--skip-suite"]), 1)

    def test_blocks_silencer_and_complexity(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "demo"
            _init_repo(repo)
            branches = "\n".join(f"    if x == {i}:\n        return {i}" for i in range(12))
            (repo / "bad.py").write_text(f"def messy(x):\n{branches}\n    return -1  # type: ignore\n", encoding="utf-8")
            (repo / ".handoff/app.json").write_text(json.dumps({"kind": "cli", "cli": "python3 bad.py"}), encoding="utf-8")
            self.assertEqual(craft_check.main([str(repo), "--skip-suite"]), 1)

    def test_summarize_usage_splits_gemini_and_partner_pools(self) -> None:
        raw = {
            "windows": [
                {"name": "gemini_five_hour", "remaining_fraction": 0.8},
                {"name": "five_hour", "remaining_fraction": 0.65},
                {"name": "claude_weekly", "provider": "anthropic", "remaining_fraction": 0.25},
                {"name": "third_party_partner", "remaining_fraction": 0.5},
            ]
        }
        pools = craft_status.summarize_usage(raw)
        self.assertEqual([w["name"] for w in pools["gemini"]], ["gemini_five_hour", "five_hour"])
        self.assertEqual([w["name"] for w in pools["partner"]], ["claude_weekly", "third_party_partner"])

    def test_auditor_models_split_claude_and_gemini(self) -> None:
        listing = "\n".join((
            "gemini-4-neon-medium\tGemini Neon (Medium)",
            "gemini-4-neon-high\tGemini Neon (High)",
            "gemini-4-neon-xhigh\tGemini Neon (XHigh)",
            "gemini-4-carbon-high\tGemini Carbon (High)",
            "gemini-4-carbon-medium\tGemini Carbon (Medium)",
            "claude-sonnet-5-5-medium\tClaude Sonnet 5.5 (Medium)",
            "claude-sonnet-5-10-medium\tClaude Sonnet 5.10 (Medium)",
            "claude-opus-5-5-high\tClaude Opus 5.5 (High)",
            "claude-opus-5-5-medium\tClaude Opus 5.5 (Medium)",
        ))
        models = craft_status.auditor_models(listing)
        self.assertEqual(models, {
            "Opus": "Claude Opus 5.5 (High)", "Carbon": "Gemini Carbon (High)",
            "Sonnet": "Claude Sonnet 5.10 (Medium)", "Neon": "Gemini Neon (High)"})
        self.assertEqual(craft_status.auditor_models("gemini-4-neon-medium\tGemini Neon (Medium)"), {})
        self.assertIn("pick the Neon (High) name", craft_status._format_auditor_models({}))
        self.assertEqual(
            craft_status._format_auditor_models(models),
            'architecture review -> "Claude Opus 5.5 (High)"; '
            'health check, or design check of critical work, if Opus is refused or out of quota -> "Gemini Carbon (High)"; '
            'security audit -> "Claude Sonnet 5.10 (Medium)"; '
            'every other review, or design check of other work if Opus is refused or out of quota -> "Gemini Neon (High)"',
        )

    def test_status_prints_the_models_for_other_launches(self) -> None:
        listing = "\n".join((
            "gemini-helium-medium\tGemini Helium (Medium)", "gemini-helium-high\tGemini Helium (High)",
            "gemini-4-neon-high\tGemini Neon (High)", "gemini-4-hydrogen-medium\tGemini 4 Hydrogen (Medium)",
            "gemini-4-carbon-high\tGemini Carbon (High)",
        ))
        models = craft_status.auditor_models(listing)
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "demo"
            _init_repo(repo)
            out = io.StringIO()
            with mock.patch.object(craft_status, "read_usage", return_value=None), \
                    mock.patch.object(craft_status, "read_auditor_models", return_value=models), \
                    contextlib.redirect_stdout(out):
                self.assertEqual(craft_status.main([str(repo)]), 0)
        self.assertIn(
            '\nModels for other launches: order writing, building, tests -> "Gemini Helium (Medium)"; '
            'architecture, critical orders and pieces, rewriting a returned order -> "Gemini Neon (High)"; '
            'architecture of critical work -> "Gemini Carbon (High)"; '
            'assigning what the script leaves open -> "Gemini 4 Hydrogen (Medium)"\n', out.getvalue())
        self.assertIn("not found; run `agy models` and pick the Hydrogen (Medium) name",
                      craft_status._format_other_models({}))

    def test_blocks_factory_dir_tamper(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "demo"
            _init_repo(repo)
            (repo / ".factory").mkdir()
            (repo / ".factory/state.json").write_text('{"status":"running"}\n', encoding="utf-8")
            (repo / ".handoff/app.json").write_text(json.dumps({"kind": "cli", "cli": "python3 app.py"}), encoding="utf-8")
            self.assertEqual(craft_check.main([str(repo), "--skip-suite"]), 1)

    def test_hostile_symlink_app_json_rejected(self) -> None:
        import os

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo = root / "demo"
            _init_repo(repo)
            victim = root / "victim.json"
            victim.write_text(json.dumps({"kind": "cli", "cli": "python3 x.py"}), encoding="utf-8")
            os.symlink(victim, repo / ".handoff/app.json")
            self.assertEqual(craft_check.main([str(repo), "--skip-suite"]), 1)

    def test_summarize_usage_nested_agy_groups(self) -> None:
        raw = {
            "status": "SUCCESS",
            "command": {
                "name": "usage",
                "data": {
                    "groups": [
                        {
                            "name": "Gemini Models",
                            "buckets": [
                                {"id": "gemini-weekly", "name": "Weekly Limit Remaining", "remaining_fraction": 0.6012},
                                {"id": "gemini-5h", "name": "Five Hour Limit Remaining", "remaining_fraction": 0.7732},
                            ],
                        },
                        {
                            "name": "Claude and GPT models",
                            "buckets": [
                                {"id": "3p-weekly", "name": "Weekly Limit Remaining", "remaining_fraction": 0.9199},
                                {"id": "3p-5h", "name": "Five Hour Limit Remaining", "remaining_fraction": 1},
                            ],
                        },
                    ]
                },
            },
        }
        pools = craft_status.summarize_usage(raw)
        self.assertEqual([w["id"] for w in pools["gemini"]], ["gemini-weekly", "gemini-5h"])
        self.assertEqual([w["id"] for w in pools["partner"]], ["3p-weekly", "3p-5h"])
        self.assertEqual(craft_status._format_pool(pools["gemini"]), "gemini-weekly=60%, gemini-5h=77%")
        self.assertEqual(craft_status._format_pool(pools["partner"]), "3p-weekly=92%, 3p-5h=100%")

    def test_mark_research_done_flow(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "demo"
            _init_repo(repo)
            mpath = repo / ".handoff/milestone.json"
            state = json.loads(mpath.read_text(encoding="utf-8"))
            state["milestones"][0]["state"] = "research"
            mpath.write_text(json.dumps(state, indent=2), encoding="utf-8")

            # Missing research.md fails
            self.assertEqual(craft_check.main([str(repo), "--mark-research-done"]), 1)
            # Tampered spec fails even if research.md exists
            (repo / ".handoff/research.md").write_text("# Research\nFindings.\n", encoding="utf-8")
            orig_spec = (repo / "docs/spec.md").read_text(encoding="utf-8")
            (repo / "docs/spec.md").write_text("# Tampered\n", encoding="utf-8")
            self.assertEqual(craft_check.main([str(repo), "--mark-research-done"]), 1)
            # Restored spec passes and transitions to research-done
            (repo / "docs/spec.md").write_text(orig_spec, encoding="utf-8")
            self.assertEqual(craft_check.main([str(repo), "--mark-research-done"]), 0)
            updated = json.loads(mpath.read_text(encoding="utf-8"))
            self.assertEqual(updated["milestones"][0]["state"], "research-done")

    def test_ask_clarification_flow(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "demo"
            _init_repo(repo)
            mpath = repo / ".handoff/milestone.json"

            # Missing questions.md fails
            self.assertEqual(craft_check.main([str(repo), "--ask-clarification"]), 1)
            # Tampered spec fails even if questions.md exists
            (repo / ".handoff/questions.md").write_text("# Questions\n- Q1: Auth mode?\n", encoding="utf-8")
            orig_spec = (repo / "docs/spec.md").read_text(encoding="utf-8")
            (repo / "docs/spec.md").write_text("# Tampered\n", encoding="utf-8")
            self.assertEqual(craft_check.main([str(repo), "--ask-clarification"]), 1)
            # Restored spec succeeds even without app.json
            (repo / "docs/spec.md").write_text(orig_spec, encoding="utf-8")
            self.assertEqual(craft_check.main([str(repo), "--ask-clarification"]), 0)
            updated = json.loads(mpath.read_text(encoding="utf-8"))
            self.assertEqual(updated["milestones"][0]["state"], "needs-clarification")


ORDER = {"version": 1, "kind": "build", "title": "Add double", "goal": "Write double(n).\nReturn n * 2.",
         "allow": ["app.py", "lib/**"], "read": ["docs/spec.md"], "proof": "python3 -m unittest tests.test_base"}
REVIEW = {**ORDER, "kind": "review", "allow": [], "proof": ""}
DESIGN = {**REVIEW, "kind": "design"}
TEST_FIRST = {**ORDER, "kind": "test-first", "allow": ["tests/test_double.py"]}
BAD_ORDERS = {
    "missing key": {k: v for k, v in ORDER.items() if k != "proof"},
    "extra key": {**ORDER, "note": "x"},
    "not an object": ["x"],
    "version": {**ORDER, "version": True},
    "kind": {**ORDER, "kind": "deploy"},
    "title on two lines": {**ORDER, "title": "a\nb"},
    "long title": {**ORDER, "title": "a" * 121},
    "empty goal": {**ORDER, "goal": " "},
    "long goal": {**ORDER, "goal": "a" * 8001},
    "no allow": {**ORDER, "allow": []},
    "allow not a list": {**ORDER, "allow": "app.py"},
    "too many allow": {**ORDER, "allow": [f"f{i}.py" for i in range(21)]},
    "allow outside": {**ORDER, "allow": ["../x.py"]},
    "allow absolute": {**ORDER, "allow": ["/tmp/x.py"]},
    "allow home": {**ORDER, "allow": ["~/x.py"]},
    "allow backslash": {**ORDER, "allow": ["a\\b.py"]},
    "allow everything": {**ORDER, "allow": ["**"]},
    "allow wildcard": {**ORDER, "allow": ["lib/*.py"]},
    "allow dot": {**ORDER, "allow": ["./app.py"]},
    "untracked read": {**ORDER, "read": ["secret.txt"]},
    "empty read": {**ORDER, "read": [""]},
    "no proof": {**ORDER, "proof": ""},
    "two commands": {**ORDER, "proof": "true && true"},
    "open quote": {**ORDER, "proof": "echo 'x"},
    "deploy": {**ORDER, "proof": "npx cdk deploy"},
    "auto yes": {**ORDER, "proof": "npx -y vitest"},
    "review with allow": {**REVIEW, "allow": ["app.py"]},
    "review with proof": {**REVIEW, "proof": "true"},
    "review of nothing": {**REVIEW, "read": []},
    "design with allow": {**DESIGN, "allow": ["app.py"]},
    "design with proof": {**DESIGN, "proof": "true"},
    "design of nothing": {**DESIGN, "read": []},
}


class OrdersTests(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name) / "demo"
        _init_repo(self.repo)
        self.orders = self.repo / ".handoff/work-orders"
        self.orders.mkdir()
        self.offer = self.repo / ".handoff/contractor.md"
        self.offer.write_text("# A contractor is offered\n", encoding="utf-8")

    def put(self, order: object, name: str = "01-add-double.json") -> None:
        (self.orders / name).write_text(json.dumps(order), encoding="utf-8")

    def state(self, new: str = "", rnd: int = 1) -> str:
        path = self.repo / ".handoff/milestone.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        if new:
            data["milestones"][0].update(state=new, round=rnd)
            path.write_text(json.dumps(data), encoding="utf-8")
        return data["milestones"][0]["state"]

    def run_check(self, *args: str) -> "tuple[int, str]":
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            rc = craft_check.main([str(self.repo), *(args or ("--orders-ready",))])
        return rc, out.getvalue()

    def test_valid_orders_pass_from_every_allowed_state(self) -> None:
        self.put(ORDER)
        self.put(REVIEW, "02-review-spec.json")
        for state in ("ready-for-engineering", "ready-for-shop", "rejected", "orders-done"):
            with self.subTest(state):
                self.state(state)
                rc, out = self.run_check()
                self.assertEqual((rc, self.state()), (0, "orders-ready"), out)

    def test_a_design_order_needs_the_offer_and_is_alone_of_its_kind(self) -> None:
        self.put(DESIGN, "01-check-design.json")
        rc, out = self.run_check()
        self.assertEqual((rc, self.state()), (1, "ready-for-engineering"))
        self.assertIn("the offer takes no `design` order: launch the reviewer yourself", out)
        self.offer.write_text("# A contractor is offered\n`review` or `design`\n", encoding="utf-8")
        self.put(DESIGN, "02-again.json")
        rc, out = self.run_check()
        self.assertEqual((rc, self.state()), (1, "ready-for-engineering"))
        self.assertIn("'02-again.json': only one `design` order per batch", out)
        self.put(REVIEW, "02-again.json")
        self.assertEqual((self.run_check()[0], self.state()), (0, "orders-ready"))

    def test_a_test_first_order_needs_the_offer(self) -> None:
        self.put(TEST_FIRST)
        rc, out = self.run_check()
        self.assertEqual((rc, self.state()), (1, "ready-for-engineering"))
        self.assertIn("the offer takes no `test-first` order: write those tests yourself", out)
        self.offer.write_text("# A contractor is offered\n- `test-first`: new tests\n", encoding="utf-8")
        rc, out = self.run_check()
        self.assertEqual((rc, self.state()), (0, "orders-ready"), out)

    def test_a_sensitive_test_first_order_never_reaches_vibe(self) -> None:
        self.put(TEST_FIRST)
        label = {"level": "sensitive", "needs": [], "why": "sign-in"}
        (self.repo / ".handoff/labels.json").write_text(json.dumps({"01-add-double": label}), encoding="utf-8")
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            rc = assign_orders.main([str(self.repo), "--vibe", "01-add-double"])
        self.assertEqual(rc, 1)
        self.assertIn("never for Vibe: 01-add-double", out.getvalue())

    def test_other_states_are_refused(self) -> None:
        self.put(ORDER)
        for state in ("research", "delivered", "needs-clarification", "orders-ready"):
            with self.subTest(state):
                self.state(state)
                self.assertEqual((self.run_check()[0], self.state()), (1, state))

    def test_no_offer(self) -> None:
        self.put(ORDER)
        self.offer.unlink()
        rc, out = self.run_check()
        self.assertEqual((rc, self.state()), (1, "ready-for-engineering"))
        self.assertIn("do the work yourself", out)

    def test_bad_orders_are_refused(self) -> None:
        for why, order in BAD_ORDERS.items():
            with self.subTest(why):
                self.put(order)
                rc, out = self.run_check()
                self.assertEqual((rc, self.state()), (1, "ready-for-engineering"))
                self.assertIn("01-add-double.json", out)

    def test_bad_order_files(self) -> None:
        self.assertIn("no work order", self.run_check()[1])
        self.put(ORDER, "1-Bad.json")
        self.assertIn("<nn>-<slug>", self.run_check()[1])
        (self.orders / "1-Bad.json").unlink()
        self.put(ORDER)
        self.put(ORDER, "01-again.json")
        self.assertIn("used twice", self.run_check()[1])
        (self.orders / "01-again.json").unlink()
        big = self.orders / "02-big.json"
        big.write_text("{", encoding="utf-8")
        self.assertIn("02-big.json", self.run_check()[1])
        big.write_text(" " * (64 * 1024 + 1), encoding="utf-8")
        self.assertIn("larger than 64 KB", self.run_check()[1])
        big.unlink()
        os.symlink(self.orders / "01-add-double.json", self.orders / "02-link.json")
        self.assertIn("regular file", self.run_check()[1])
        (self.orders / "02-link.json").unlink()
        for i in range(2, 10):
            self.put(ORDER, f"0{i}-more.json")
        self.assertIn("at most 8", self.run_check()[1])
        self.assertEqual(self.state(), "ready-for-engineering")

    def test_dirty_tree_and_tamper(self) -> None:
        self.put(ORDER)
        (self.repo / "new.py").write_text("x = 1\n", encoding="utf-8")
        self.assertIn("commit all changes", self.run_check()[1])
        (self.repo / "new.py").unlink()
        (self.repo / "docs/spec.md").write_text("# Tampered\n", encoding="utf-8")
        self.assertIn("tamper", self.run_check()[1])
        self.assertEqual(self.state(), "ready-for-engineering")

    def test_clarification_and_delivery_from_orders_done(self) -> None:
        self.state("orders-done")
        (self.repo / ".handoff/questions.md").write_text("- Q1?\n", encoding="utf-8")
        self.assertEqual(self.run_check("--ask-clarification")[0], 0)
        self.assertEqual(self.state(), "needs-clarification")
        self.state("orders-done")
        (self.repo / ".handoff/app.json").write_text(json.dumps({"kind": "cli", "cli": "true"}), encoding="utf-8")
        self.assertEqual(self.run_check("--mark-delivered")[0], 0)
        self.assertEqual(self.state(), "delivered")

    def test_the_critical_key_follows_the_offer(self) -> None:
        offered = 'One more key is allowed: `"critical": true` or `"critical": false`\n'
        cases = (
            (False, ORDER, 0), (False, {**ORDER, "critical": False}, 1),
            (True, {**ORDER, "critical": True}, 0), (True, {**ORDER, "critical": False}, 0),
            (True, ORDER, 1), (True, {**ORDER, "critical": "no"}, 1), (True, {**ORDER, "critical": None}, 1),
            (True, REVIEW, 0), (True, {**REVIEW, "critical": False}, 0),
        )
        for named, order, expected in cases:
            with self.subTest(named=named, order=order):
                self.offer.write_text(offered if named else "# A contractor is offered\n", encoding="utf-8")
                self.state("ready-for-engineering")
                self.put(order)
                rc, out = self.run_check()
                self.assertEqual(rc, expected, out)
                if expected:
                    self.assertIn('01-add-double.json\': "critical"', out)

    def test_status_names_the_review_file_when_it_exists(self) -> None:
        self.state("orders-done")
        for expected in (False, True):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                craft_status.main([str(self.repo), "--no-usage"])
            self.assertEqual(".handoff/claude-review.md" in out.getvalue(), expected)
            (self.repo / ".handoff/claude-review.md").write_text("# Review\n", encoding="utf-8")

    def test_status_says_who_is_next(self) -> None:
        cases = (("orders-ready", 1, "end your turn"), ("orders-done", 1, "/craft"), ("orders-done", 2, "/remediate"))
        for state, rnd, expected in cases:
            with self.subTest(state=state, round=rnd):
                self.state(state, rnd)
                out = io.StringIO()
                with contextlib.redirect_stdout(out):
                    craft_status.main([str(self.repo), "--no-usage"])
                self.assertIn(expected, out.getvalue())
                self.assertIn("contractor: offered", out.getvalue())
        self.offer.unlink()
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            craft_status.main([str(self.repo), "--no-usage"])
        self.assertNotIn("contractor", out.getvalue())


if __name__ == "__main__":
    unittest.main()
