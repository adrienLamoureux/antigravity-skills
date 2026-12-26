#!/usr/bin/env python3
"""Decide who builds each work order, from the order file names and .handoff/labels.json alone.

    assign_orders.py <repo> [--done ID ...] [--vibe ID ...] [--gemini ID ...]

It decides before a batch only, never during one. Orders for Vibe end up in .handoff/work-orders/, all others
in work-orders/held/. Exit 0: moved. Exit 3: something is left to `ask`, nothing moved. Exit 1: refused with
nothing moved, or a move failed and the earlier ones stay made: run it again. It runs no program and reads no
order's content.

Standard library only, Python 3.9+.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Set, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))  # `python3 -I` leaves the script's folder out

from craft_check import HANDOFF_DIR, MAX_ORDERS, ORDER_NAME, ORDERS_DIR, _has_control, _read_own, _require

HELD_DIR = "held"
LABELS_FILE = "labels.json"
MAX_LABELS_BYTES = 1 << 20
LEVELS = ("routine", "hard", "sensitive")

Label = Tuple[str, List[str], str]  # level, needs, why
Decision = Tuple[str, str]  # word, reason
NO_LABEL: Label = ("", [], "")


def _is_line(value: object) -> bool:
    return (isinstance(value, str) and bool(value.strip()) and not _has_control(value)
            and len(value.splitlines()) == 1)


def _label(entry: object) -> Optional[Label]:
    if not isinstance(entry, dict):
        return None
    level, needs, why = entry.get("level"), entry.get("needs"), entry.get("why")
    if level == "sensitive":  # a slip elsewhere in the label must not let it go to Vibe
        return level, [], why if _is_line(why) else "no reason given"
    ok = level in LEVELS and isinstance(needs, list) and all(map(_is_line, needs)) and _is_line(why)
    return (level, needs, why) if ok else None


def read_labels(handoff: Path) -> Dict[str, Label]:
    """The valid labels. A missing, linked or unreadable file labels nothing."""
    raw = _read_own(handoff / LABELS_FILE, limit=MAX_LABELS_BYTES)
    try:
        data = json.loads((raw or b"").decode("utf-8"))
    except (ValueError, RecursionError):
        return {}
    entries = data.items() if isinstance(data, dict) else ()
    return {oid: label for oid, label in ((key, _label(value)) for key, value in entries) if label}


def _decide_one(oid: str, label: Label, done: Set[str], vibe: Set[str], gemini: Set[str],
                given: Set[str]) -> Decision:
    level, needs, why = label
    if oid in done:
        return "done", ""
    if level == "sensitive":
        return "gemini", f"sensitive: {why}"
    if oid in gemini:
        return "gemini", "decided"
    unmet = [need for need in needs if need not in done | given]
    if unmet:
        return "later", "needs " + ", ".join(unmet)
    if level == "routine" or oid in vibe:
        return _for_vibe(level, given)
    return "ask", f"hard: {why}" if level else "no valid label"


def _for_vibe(level: str, given: Set[str]) -> Decision:
    if len(given) >= MAX_ORDERS:
        return "later", "the batch is full"
    return "vibe", "routine" if level == "routine" else "decided"


def decide(ids: Sequence[str], labels: Dict[str, Label], done: Set[str], vibe: Set[str],
           gemini: Set[str]) -> Dict[str, Decision]:
    """One decision per id, in the order of `ids`: a need is met by --done or an earlier order given to Vibe."""
    out: Dict[str, Decision] = {}
    given: Set[str] = set()
    for oid in ids:
        out[oid] = _decide_one(oid, labels.get(oid, NO_LABEL), done, vibe, gemini, given)
        if out[oid][0] == "vibe":
            given.add(oid)
    return out


def find_orders(repo: Path) -> Dict[str, Path]:
    """id -> order file of work-orders/ and held/, in name order."""
    handoff = repo / HANDOFF_DIR
    queue = handoff / ORDERS_DIR
    held = queue / HELD_DIR
    for folder in (handoff, queue, held):
        _require(not folder.is_symlink(), f"{folder.relative_to(repo)} must not be a link")
    _require(held.is_dir() or not held.exists(), f"{held.relative_to(repo)} must be a folder")
    found: Dict[str, Path] = {}
    for folder in (queue, held):
        for name in os.listdir(folder) if folder.is_dir() else []:
            if not name.endswith(".json"):
                continue
            _require(ORDER_NAME.fullmatch(name), f"{name!r}: the file name must be <nn>-<slug>.json")
            oid = name[: -len(".json")]
            _require(oid not in found, f"{name} is both in {ORDERS_DIR}/ and in {HELD_DIR}/")
            found[oid] = folder / name
    _require(found, f"no order file in {HANDOFF_DIR}/{ORDERS_DIR}/")
    return dict(sorted(found.items(), key=lambda item: item[1].name))


def _check_choices(orders: Dict[str, Path], labels: Dict[str, Label], vibe: Set[str], gemini: Set[str]) -> None:
    unknown = sorted((vibe | gemini) - set(orders))
    _require(not unknown, "no order file for " + ", ".join(map(repr, unknown)))
    sensitive = sorted(oid for oid in vibe if oid in labels and labels[oid][0] == "sensitive")
    _require(not sensitive, "sensitive, never for Vibe: " + ", ".join(sensitive))


def move_orders(repo: Path, orders: Dict[str, Path], decisions: Dict[str, Decision]) -> None:
    queue = repo / HANDOFF_DIR / ORDERS_DIR
    for oid, path in orders.items():
        target = (queue if decisions[oid][0] == "vibe" else queue / HELD_DIR) / path.name
        if target != path:
            target.parent.mkdir(exist_ok=True)
            os.replace(path, target)


def main(argv: Optional[List[str]] = None) -> int:
    p = argparse.ArgumentParser(prog="assign_orders.py", description="Decide who builds each work order")
    p.add_argument("repo")
    for flag in ("--done", "--vibe", "--gemini"):
        p.add_argument(flag, nargs="+", action="extend", default=[], metavar="ID")
    a = p.parse_args(argv)
    repo = Path(a.repo).resolve()
    vibe, gemini = set(a.vibe), set(a.gemini)
    try:
        orders = find_orders(repo)
        labels = read_labels(repo / HANDOFF_DIR)
        _check_choices(orders, labels, vibe, gemini)
        decisions = decide(list(orders), labels, set(a.done), vibe, gemini)
        ask = any(word == "ask" for word, _ in decisions.values())
        if not ask:
            move_orders(repo, orders, decisions)
    except (ValueError, OSError) as exc:
        print(f"assign_orders: {exc}", file=sys.stderr)
        return 1
    for oid, (word, why) in decisions.items():
        print(f"{oid}: {word} ({why})" if why else f"{oid}: {word}")
    return 3 if ask else 0


if __name__ == "__main__":
    sys.exit(main())
