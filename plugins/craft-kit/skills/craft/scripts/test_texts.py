#!/usr/bin/env python3
"""Checks on craft-kit's texts: the examples a model copies, the frontmatter and the version.

Standard library only, Python 3.9+.
"""
from __future__ import annotations

import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))  # `python3 -I` leaves the script's folder out

import assign_orders
import craft_check

PLUGIN = SCRIPTS.parents[2]
VERSION = "0.11.0"
MAX_DESCRIPTION = 1024
DESIGN_READ = ["docs/architecture.md", "docs/spec.md", "docs/charter.md"]
MAX_ADDED_WORDS = 90
# The role texts about the code rules, and the words of the text each one replaced. List markers are no words.
RULE_TEXTS = {
    "rules/AGENTS.md": (
        "7. Keep changes clean: `craft_check.py` fails new or worsened code over the limits that "
        "`code_rules.py limits` prints, plus silencers, blocks copied in product code, import cycles and use of "
        "another module's private names. If a limit does not fit, ask in `.handoff/questions.md`; never cut code "
        "awkwardly to pass.", 32),
    "agents/architect.md": (
        "   - Layers: services import no HTTP or UI code; one middleware place checks requests; one config module "
        "reads the environment.\n"
        "   - Start with plain functions and modules; add a class or pattern only to remove a duplicate, a private "
        "access or a growing if-chain that exists now\n", 0),
    "agents/crafter-auditor.md": (
        "tampered files (including `.factory/`), hard-coded outputs, or deploy/`npx -y` commands. "
        "`craft_check.py` measures size, complexity and copies; you judge the rest: a pattern with no present use, "
        "logic in the wrong layer, one rule written twice, code cut awkwardly to fit.", 16),
}
MAX_ADDED_FOR_TESTS_FIRST = 110
# What 0.7.0 says anew, and the number of words of 0.6.0 that each piece replaced.
TESTS_FIRST_TEXTS = (
    ("rules/AGENTS.md", "tests before code, code, wiring, refactors, local fixes", 5),
    ("rules/AGENTS.md", "the final integration check", 1),
    ("skills/craft/SKILL.md",
     "Tests come first: a `test-first` order with the list of cases, then the `build` order with those tests as "
     "`proof`. Wiring, hooks and refactors are pieces too, with that code's existing tests as `proof`.", 0),
    ("skills/craft/SKILL.md", "Commit the stubs it lists.", 8),
    ("skills/craft/SKILL.md",
     "a `test-first` order for a test that fails today, then a `fix` order with it as `proof`", 12),
    ("agents/order-writer.md", "`test-first` before the code it tests", 4),
    ("agents/order-writer.md",
     "When a `build` or `fix` has no test to run, order that test first (`test-first`): one line per case in "
     "`goal`, with input, expected result and how any stand-in program is made. It gets the level of its code. "
     "Stubs raise `NotImplementedError` or throw `Error(\"Not implemented\")`. Without `test-first` in the offer, "
     "write the test yourself, outside the order's `allow`.", 31),
    ("agents/order-writer.md", "Name no size limits in an order; the factory adds the real ones.", 0),
)
# Returned pieces are decided before AGY sees them: the three bullets of step 6.
RETURNED_BULLETS = (
    "   - `returned` or `refused`: this piece is yours now; `decisions.md`, if present, says why. Do not order it "
    "again as it was: a Helium Crafter builds it (Neon only as the \"Building\" row says). When its design or "
    "interface was the problem, settle that first; it may then go out as a new order under a new number while "
    "`contractor.md` exists.",
    "   - `split`: the orders named in `decisions.md` replaced it. Check that together they do all that the "
    "original in `work-orders/done/` asks.",
    "   - Never order a review of a file the contractor wrote (`git log --grep 'Factory-Contractor: Vibe' -- "
    "<file>` prints a commit): it comes back undone. Your own auditor reads it.",
)
MAX_ADDED_FOR_RISK = 260
# What 0.9.0 says about which tests to write.
RISK_TEXTS = (
    ("rules/AGENTS.md",
     "## Tests by Risk\n\n"
     "- **Full list of cases** only for code that can lose or damage data, decides which files or folders are "
     "touched, starts or stops programs, or handles sign-in, personal data or money.\n"
     "- **Everything else:** the main path and the likeliest error. Every `R1..Rn` still has a test that fails "
     "without it.\n"
     "- One `test` order covers one piece, never a whole milestone. Add cases later only for a fault that was "
     "found, a missing case of risky work, or where `results.md` says `order more cases`.\n"
     "- Test exact wording only where `docs/spec.md` fixes the sentence; otherwise test the result, or the one "
     "fact the message must give.\n\n"
     "## Mandatory Guardrails"),
    ("agents/order-writer.md",
     "outside the order's `allow`. Choose the cases by \"Tests by Risk\" in the rules; no `test` order covers a "
     "whole milestone."),
    ("agents/architect.md",
     "   - Verification & test strategy covering every requirement (`R1..Rn`), and which parts need a full list "
     "of cases (\"Tests by Risk\" in the rules)\n"),
    ("agents/crafter-auditor.md",
     "   - Confirm every `R1..Rn` has a test that would fail without it and no tampered files"),
    ("agents/crafter-auditor.md",
     " Judge the number of cases by \"Tests by Risk\" in the rules: flag a requirement with no test or a missing "
     "case of risky work, and never ask for more.\n"),
    ("skills/craft/SKILL.md",
     "   - **Test authoring** (\"Tests by Risk\" in the rules): never by the Crafter that wrote the code"),
    ("skills/craft/SKILL.md",
     " List the cases that \"Tests by Risk\" in the rules asks for; no `test` order covers a whole milestone.\n"),
    ("skills/craft/SKILL.md", "that adds the cases missing by \"Tests by Risk\" in a new file"),
)

# What 0.10.0 says about how many batches of work orders a round may take.
FEW_BATCHES_TEXTS = (
    ("rules/AGENTS.md",
     "- **Few batches.** Plan one batch per milestone round, two at most; a batch that holds only the `design` "
     "order does not count. Settle the interfaces first, then order at once everything the design allows, one file "
     "or one test file per order. A second batch is only for work that truly depends on the first or did not fit in "
     "it, together with all fixes. In a check, make small fixes yourself when that avoids another batch. A third "
     "batch needs its reason in `.handoff/check-report.md`. Never skip a check, a review or a needed fix to save a "
     "batch.\n"),
    ("skills/craft/SKILL.md",
     "Order a second batch (step 5) only as \"Few batches\" in the rules allows, and a third only with its reason "
     "in `.handoff/check-report.md`. Once `contractor.md` is gone, your Crafters build the rest."),
)


# What 0.11.0 says the brief can give to others, and where each text makes its old demand conditional.
WHO_DOES_WHAT = ("**Reviews: Claude Code**", "**Failed orders: Claude Code**", "**Screen tests: the contractor**",
                 "**New conversation after the design check**")
UNLESS_REVIEWED = "unless the brief says **Reviews: Claude Code**"
CONDITIONS = (
    ("rules/AGENTS.md", f"covers a batch's contractor commits, {UNLESS_REVIEWED}."),
    ("skills/craft/SKILL.md", f"`done` with a commit: {UNLESS_REVIEWED},"),
    ("skills/craft/SKILL.md", f"on every delivery, {UNLESS_REVIEWED}."),
    ("skills/craft/SKILL.md", "and the brief names no **New conversation after the design check**"),
    ("skills/craft/SKILL.md", "`# Review by Claude Code: <mid> round <n>, final`"),
    ("skills/remediate/SKILL.md", f"a pre-delivery side review, {UNLESS_REVIEWED}"),
    ("skills/architect/SKILL.md", "when the brief names **New conversation after the design check**"),
    ("agents/crafter-auditor.md", "are not launched when the brief says **Reviews: Claude Code**"),
    ("skills/craft/references/delivery-template.md", "when the brief says **Reviews: Claude Code**"),
)


def _json_block(path: Path) -> str:
    blocks = re.findall(r"```json\n(.*?)\n\s*```", path.read_text(encoding="utf-8"), re.DOTALL)
    if len(blocks) != 1:
        raise AssertionError(f"{path} must hold one json block, not {len(blocks)}")
    return blocks[0]


def _frontmatter(path: Path) -> dict:
    """The `key: value` lines between the two `---`, a folded value joined into one line."""
    match = re.match(r"---\n(.*?)\n---\n", path.read_text(encoding="utf-8"), re.DOTALL)
    fields: dict = {}
    key = ""
    for line in match.group(1).splitlines() if match else []:
        head = re.match(r"([\w-]+):\s*(.*)", line)
        if head:
            key, value = head.groups()
            fields[key] = "" if value in (">", ">-", "|", "|-") else value
        elif key:
            fields[key] = f"{fields[key]} {line.strip()}".strip()
    return fields


class TextTests(unittest.TestCase):
    def test_the_design_order_of_the_architect_skill_is_accepted(self) -> None:
        text = _json_block(PLUGIN / "skills/architect/SKILL.md")
        order = json.loads(text)
        self.assertEqual(set(order), craft_check.ORDER_KEYS)
        self.assertEqual((order["kind"], order["allow"], order["read"], order["proof"]),
                         ("design", [], DESIGN_READ, ""))
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            (repo / "docs").mkdir()
            for name in DESIGN_READ:
                (repo / name).write_text("text\n", encoding="utf-8")
            craft_check._git(repo, "init", "-q")
            craft_check._git(repo, "add", "docs")
            path = repo / ".handoff/work-orders/01-check-design.json"
            path.parent.mkdir(parents=True)
            path.write_text(text, encoding="utf-8")
            self.assertEqual(craft_check._check_order(path, set(DESIGN_READ)), "design")
            (repo / ".handoff/contractor.md").write_text("- `design`: a design check\n", encoding="utf-8")
            self.assertEqual(craft_check.check_orders(repo), [])

    def test_the_labels_of_the_order_writer_are_accepted(self) -> None:
        labels = json.loads(_json_block(PLUGIN / "agents/order-writer.md"))
        for oid, entry in labels.items():
            self.assertRegex(f"{oid}.json", craft_check.ORDER_NAME)
            self.assertIsNotNone(assign_orders._label(entry), oid)

    def test_every_skill_and_agent_has_a_name_and_a_short_description(self) -> None:
        skills = {path: path.parent.name for path in PLUGIN.glob("skills/*/SKILL.md")}
        agents = {path: path.stem for path in PLUGIN.glob("agents/*.md")}
        self.assertTrue(skills and agents)
        for path, name in {**skills, **agents}.items():
            fields = _frontmatter(path)
            self.assertEqual(fields.get("name"), name, path)
            self.assertTrue(0 < len(fields.get("description", "")) <= MAX_DESCRIPTION, path)

    def test_one_audit_covers_a_batch_and_findings_go_back(self) -> None:
        for path in PLUGIN.rglob("*.md"):
            self.assertNotIn("every contractor commit", path.read_text(encoding="utf-8"), path)
        self.assertIn("**Fixes.**", (PLUGIN / "skills/craft/SKILL.md").read_text(encoding="utf-8"))
        self.assertIn("**Batch audit**", (PLUGIN / "agents/crafter-auditor.md").read_text(encoding="utf-8"))

    def test_only_critical_work_gets_the_costliest_architect(self) -> None:
        for path in PLUGIN.rglob("*.md"):
            text = path.read_text(encoding="utf-8")
            for old in ("core logic across modules", "Never move architecture work", "Never Neon"):
                self.assertNotIn(old, text, path)
        self.assertIn("data that cannot be restored", (PLUGIN / "rules/AGENTS.md").read_text(encoding="utf-8"))

    def test_repairs_come_first_and_reach_the_contractor_in_round_2_only(self) -> None:
        craft = (PLUGIN / "skills/craft/SKILL.md").read_text(encoding="utf-8")
        fixes = next(line for line in craft.splitlines() if "**Fixes.**" in line)
        self.assertIn('builds on a faulty piece gets a new number after the fix, and the fix in its "needs"', fixes)
        remediate = (PLUGIN / "skills/remediate/SKILL.md").read_text(encoding="utf-8")
        handed = [line for line in remediate.splitlines() if "contractor" in line]
        self.assertTrue(handed)
        for line in handed:
            self.assertIn("round 2", line.lower(), line)

    def test_the_texts_about_the_code_rules(self) -> None:
        added = 0
        for name, (words, replaced) in RULE_TEXTS.items():
            self.assertIn(words, (PLUGIN / name).read_text(encoding="utf-8"), name)
            added += sum(word not in ("-", "7.") for word in words.split()) - replaced
        self.assertLessEqual(added, MAX_ADDED_WORDS)

    def test_the_texts_about_tests_first(self) -> None:
        added = 0
        for name, words, replaced in TESTS_FIRST_TEXTS:
            self.assertIn(words, (PLUGIN / name).read_text(encoding="utf-8"), name)
            added += len(words.split()) - replaced
        self.assertLessEqual(added, MAX_ADDED_FOR_TESTS_FIRST)

    def test_the_texts_about_tests_by_risk(self) -> None:
        for name, words in RISK_TEXTS:
            self.assertIn(words, (PLUGIN / name).read_text(encoding="utf-8"), name)
        self.assertLessEqual(sum(len(words.split()) for _, words in RISK_TEXTS), MAX_ADDED_FOR_RISK)
        for path in PLUGIN.rglob("*.md"):
            text = path.read_text(encoding="utf-8")
            for old in ("non-trivial test coverage", "edge-case suite"):
                self.assertNotIn(old, text, path)

    def test_returned_pieces_are_already_decided(self) -> None:
        craft = (PLUGIN / "skills/craft/SKILL.md").read_text(encoding="utf-8").splitlines()
        for bullet in RETURNED_BULLETS:
            self.assertIn(bullet, craft)

    def test_the_texts_about_few_batches(self) -> None:
        for name, words in FEW_BATCHES_TEXTS:
            self.assertIn(words, (PLUGIN / name).read_text(encoding="utf-8"), name)
        for path in PLUGIN.rglob("*.md"):
            self.assertNotIn("in the next batch", path.read_text(encoding="utf-8"), path)

    def test_the_texts_about_who_does_what(self) -> None:
        rules = (PLUGIN / "rules/AGENTS.md").read_text(encoding="utf-8")
        section = rules.split("## Who Does What (Last Section of the Brief)\n")[1].split("\n## ")[0]
        self.assertIn("when that section is missing, stays as the other rules say", section)
        for name in WHO_DOES_WHAT:
            self.assertIn(f"- {name}: ", section)
        for name, words in CONDITIONS:
            self.assertIn(words, (PLUGIN / name).read_text(encoding="utf-8"), name)

    def test_the_version_agrees(self) -> None:
        manifest = json.loads((PLUGIN / "plugin.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["version"], VERSION)
        stated = {
            PLUGIN / "README.md": f"# craft-kit ({VERSION})",
            PLUGIN / "rules/AGENTS.md": f"`craft-kit` {VERSION}",
            PLUGIN.parents[1] / "README.md": f"`craft-kit` {VERSION}",
        }
        for path, words in stated.items():
            self.assertIn(words, path.read_text(encoding="utf-8"), path)


if __name__ == "__main__":
    unittest.main()
