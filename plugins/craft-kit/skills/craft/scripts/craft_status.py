#!/usr/bin/env python3
"""Show active .handoff/ milestone state and (if available) agy quota usage.

Standard library only, Python 3.9+.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Optional

HANDOFF_DIR = ".handoff"
MILESTONE_FILE = "milestone.json"


def read_usage() -> Optional[dict]:
    agy = shutil.which("agy")
    if not agy:
        return None
    try:
        proc = subprocess.run([agy, "usage", "--json"], capture_output=True, text=True, timeout=15, check=False)
        if proc.returncode != 0:
            return None
        return json.loads(proc.stdout)
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


def main(argv: Optional[list] = None) -> int:
    p = argparse.ArgumentParser(prog="craft_status.py", description="Inspect .handoff/ status and agy quota")
    p.add_argument("repo")
    p.add_argument("--json", action="store_true")
    p.add_argument("--no-usage", action="store_true")
    a = p.parse_args(argv)

    repo = Path(a.repo).resolve()
    mpath = repo / HANDOFF_DIR / MILESTONE_FILE
    if not mpath.is_file():
        print(f"craft_status: missing {mpath}", file=sys.stderr)
        return 2
    data = json.loads(mpath.read_text(encoding="utf-8"))
    cur = next((m for m in data.get("milestones", []) if m.get("state") != "accepted"), None)
    usage = None if a.no_usage else read_usage()

    if a.json:
        print(json.dumps({"slug": data.get("slug"), "current": cur, "usage": usage}, indent=2))
        return 0
    if cur is None:
        print(f"{data.get('slug')}: all milestones accepted")
        return 0
    print(f"{data.get('slug')}: {cur['id']} ({cur['state']}, round {cur['round']}/{cur['max_rounds']}) — {cur['outcome']}")
    if cur.get("requirements"):
        print(f"requirements: {', '.join(cur['requirements'])}")
    if cur["state"] == "rejected":
        print("next: read .handoff/verdict.md and run /remediate")
    elif cur["state"] == "ready-for-shop":
        print("next: read .handoff/brief.md and run /craft")
    if usage is not None:
        print("usage: " + json.dumps(usage))
    return 0


if __name__ == "__main__":
    sys.exit(main())
