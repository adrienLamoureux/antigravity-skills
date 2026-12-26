"""Unit tests for assign_orders.py (stdlib only)."""
from __future__ import annotations

import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import assign_orders


def _label(level: str = "routine", needs: tuple = (), why: str = "because") -> dict:
    return {"level": level, "needs": list(needs), "why": why}


class AssignTests(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.repo = self.root / "demo"
        self.queue = self.repo / ".handoff/work-orders"
        self.held = self.queue / "held"
        self.queue.mkdir(parents=True)

    def put(self, labels: object, *ids: str) -> None:
        """Order files for `ids` (else one per label), with content nobody may read, and the labels file."""
        for oid in ids or labels:
            (self.queue / f"{oid}.json").write_text("not read", encoding="utf-8")
        text = labels if isinstance(labels, str) else json.dumps(labels)
        (self.repo / ".handoff/labels.json").write_text(text, encoding="utf-8")

    def run_script(self, *args: str) -> "tuple[int, list, str]":
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = assign_orders.main([str(self.repo), *args])
        return rc, out.getvalue().splitlines(), err.getvalue()

    def where(self) -> "tuple[list, list]":
        return tuple(sorted(p.stem for p in folder.glob("*.json")) for folder in (self.queue, self.held))

    def test_each_row_of_the_table(self) -> None:
        self.put({"01-old": _label(), "02-login": _label("sensitive", ("09-x",), "sign-in"), "03-mine": _label(),
                  "04-after": _label(needs=("09-x", "01-old", "02-login")), "05-easy": _label(),
                  "06-risky": _label("hard", why="races"), "07-also": _label("hard")})
        rc, lines, _ = self.run_script("--done", "01-old", "--gemini", "03-mine", "--vibe", "07-also")
        self.assertEqual(lines, [
            "01-old: done", "02-login: gemini (sensitive: sign-in)", "03-mine: gemini (decided)",
            "04-after: later (needs 09-x, 02-login)", "05-easy: vibe (routine)", "06-risky: ask (hard: races)",
            "07-also: vibe (decided)"])
        self.assertEqual((rc, len(self.where()[0]), self.held.exists()), (3, 7, False))
        rc, lines, _ = self.run_script("--done", "01-old", "--vibe", "07-also", "--gemini", "03-mine", "06-risky")
        self.assertEqual((rc, lines[5]), (0, "06-risky: gemini (decided)"))
        self.assertEqual(self.where()[0], ["05-easy", "07-also"])
        self.assertEqual(self.where()[1], ["01-old", "02-login", "03-mine", "04-after", "06-risky"])

    def test_chain_in_one_batch_and_held_picked_up_again(self) -> None:
        self.put({"01-a": _label(), "02-b": _label(needs=("01-a",)), "03-c": _label(needs=("02-b",)),
                  "04-ui": _label("sensitive"), "05-on-ui": _label(needs=("04-ui",))})
        self.assertEqual(self.run_script()[0], 0)
        self.assertEqual(self.where(), (["01-a", "02-b", "03-c"], ["04-ui", "05-on-ui"]))
        for oid in ("01-a", "02-b", "03-c"):
            (self.queue / f"{oid}.json").unlink()
        rc, lines, _ = self.run_script("--done", "04-ui", "01-a")
        self.assertEqual((rc, lines), (0, ["04-ui: done", "05-on-ui: vibe (routine)"]))
        self.assertEqual(self.where(), (["05-on-ui"], ["04-ui"]))

    def test_a_full_batch(self) -> None:
        labels = {f"{n:02d}-p": _label() for n in range(1, 10)}
        labels["10-q"] = _label("hard")
        self.put(labels)
        rc, lines, _ = self.run_script("--vibe", "10-q")
        self.assertEqual(rc, 0)
        self.assertEqual(lines[7:], ["08-p: vibe (routine)", "09-p: later (the batch is full)",
                                     "10-q: later (the batch is full)"])
        self.assertEqual((len(self.where()[0]), self.where()[1]), (8, ["09-p", "10-q"]))

    def test_missing_or_invalid_labels_are_asked(self) -> None:
        bad = {"01-a": {"level": "easy", "needs": [], "why": "x"}, "02-b": {"level": "routine", "why": "x"},
               "03-c": _label(why="two\nlines"), "04-d": {**_label(), "needs": [1]}, "05-e": "routine"}
        self.put(bad, *bad, "06-f")
        rc, lines, _ = self.run_script()
        self.assertEqual((rc, lines), (3, [f"{oid}: ask (no valid label)" for oid in (*bad, "06-f")]))
        for text in ("{", "[]", "[" * 100_000):
            with self.subTest(text[:2]):
                self.put(text, "01-a")
                self.assertEqual(self.run_script()[1][0], "01-a: ask (no valid label)")
        self.assertFalse(self.held.exists())

    def test_a_broken_sensitive_label_stays_sensitive(self) -> None:
        self.put({"01-pay": {"level": "sensitive"}})
        self.assertEqual(self.run_script()[1], ["01-pay: gemini (sensitive: no reason given)"])
        self.assertEqual(self.run_script("--vibe", "01-pay")[0], 1)

    def refused(self, why: str, *args: str) -> None:
        before = sorted(str(p) for p in self.root.rglob("*"))
        rc, lines, err = self.run_script(*args)
        self.assertEqual((rc, lines), (1, []), err)
        self.assertIn(why, err)
        self.assertEqual(sorted(str(p) for p in self.root.rglob("*")), before)

    def test_refusals_move_nothing(self) -> None:
        self.refused("no order file")
        self.put({"01-a": _label("hard"), "02-pay": _label("sensitive")})
        self.refused("no order file for '03-x'", "--vibe", "03-x")
        self.refused("no order file for '03-x'", "--gemini", "03-x")
        self.refused("never for Vibe: 02-pay", "--vibe", "01-a", "02-pay")
        (self.queue / "Bad.json").write_text("", encoding="utf-8")
        self.refused("'Bad.json': the file name")
        (self.queue / "Bad.json").unlink()
        self.held.write_text("", encoding="utf-8")
        self.refused("must be a folder")
        self.held.unlink()
        self.held.mkdir()
        (self.held / "01-a.json").write_text("", encoding="utf-8")
        self.refused("01-a.json is both")

    def test_links_are_refused(self) -> None:
        self.put({"01-a": _label()})
        for folder in (self.held, self.queue, self.repo / ".handoff"):
            with self.subTest(folder.name):
                real = self.root / f"real-{folder.name}"
                if folder.exists():
                    folder.rename(real)
                else:
                    real.mkdir()
                os.symlink(real, folder)
                self.refused(f"{folder.name} must not be a link")
                folder.unlink()
                real.rename(folder)

    def test_runs_isolated(self) -> None:
        self.put({"01-a": _label()})
        proc = subprocess.run([sys.executable, "-I", "-B", str(HERE / "assign_orders.py"), str(self.repo)],
                              capture_output=True, text=True, check=False)
        self.assertEqual((proc.returncode, proc.stdout), (0, "01-a: vibe (routine)\n"), proc.stderr)


if __name__ == "__main__":
    unittest.main()
