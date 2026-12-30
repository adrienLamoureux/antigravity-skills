#!/usr/bin/env python3
"""What the contractor's offer decides about a work order: the `critical` key and the newer kinds.

factory-kit offers the key only while Claude Code may repair a failed order; without the offer it refuses
an order that holds it.

Standard library only, Python 3.9+.
"""
from __future__ import annotations

from typing import List, Set

KEY = "critical"
NEWER_KINDS = {"design": "launch the reviewer yourself", "test-first": "write those tests yourself"}


def problem(order: dict, offer: str) -> str:
    """"" or what is wrong with the order's `critical` key, given the text of contractor.md."""
    if f'"{KEY}"' not in offer:
        return f'"{KEY}" is not in the offer (contractor.md): leave it out' if KEY in order else ""
    if KEY not in order and not order.get("allow"):  # only an order that changes files needs it
        return ""
    return "" if isinstance(order.get(KEY), bool) else f'"{KEY}" must be true or false in an order that changes files'


def newer_kinds(kinds: Set[str], offer: str) -> List[str]:
    """One problem per kind of the batch that this offer does not take yet."""
    return [f"the offer takes no `{kind}` order: {instead}" for kind, instead in NEWER_KINDS.items()
            if kind in kinds and f"`{kind}`" not in offer]
