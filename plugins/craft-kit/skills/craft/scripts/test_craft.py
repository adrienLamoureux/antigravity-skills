"""Unit tests for craft_check.py and craft_status.py (stdlib only)."""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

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
            "claude-sonnet-5-5-medium\tClaude Sonnet 5.5 (Medium)",
            "claude-sonnet-5-10-medium\tClaude Sonnet 5.10 (Medium)",
            "claude-opus-5-5-high\tClaude Opus 5.5 (High)",
            "claude-opus-5-5-medium\tClaude Opus 5.5 (Medium)",
        ))
        models = craft_status.auditor_models(listing)
        self.assertEqual(models, {"Sonnet": "Claude Sonnet 5.10 (Medium)", "Neon": "Gemini Neon (Medium)"})
        self.assertEqual(craft_status.auditor_models("gemini-helium-medium\tGemini Helium (Medium)"), {})
        self.assertIn("agy models", craft_status._format_auditor_models({}))
        self.assertEqual(
            craft_status._format_auditor_models(models),
            'design review and security audit -> "Claude Sonnet 5.10 (Medium)"; every other review -> "Gemini Neon (Medium)"',
        )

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


if __name__ == "__main__":
    unittest.main()
