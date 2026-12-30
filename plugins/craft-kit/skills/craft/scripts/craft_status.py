#!/usr/bin/env python3
"""Show active .handoff/ milestone state and (if available) native vs partner agy quota pools.

Standard library only, Python 3.9+.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Optional

HANDOFF_DIR = ".handoff"
MILESTONE_FILE = "milestone.json"
CONTRACTOR_FILE = "contractor.md"
REVIEW_FILE = "claude-review.md"
EFFORTS = {"Opus": "High", "Carbon": "High", "Sonnet": "Medium", "Neon": "High",
           "Helium": "Medium", "Hydrogen": "Medium"}  # the rule is in rules/AGENTS.md
PARTNER_MARKERS = ("partner", "third", "3p", "claude", "anthropic", "gpt", "openai")


def _extract_group_buckets(groups: object) -> List[dict]:
    out: List[dict] = []
    if not isinstance(groups, list):
        return out
    for group in groups:
        if not isinstance(group, dict):
            continue
        group_name = group.get("name")
        buckets = group.get("buckets") or group.get("windows") or []
        if not isinstance(buckets, list):
            continue
        for bucket in buckets:
            if not isinstance(bucket, dict):
                continue
            win = dict(bucket)
            if "pool" not in win and isinstance(group_name, str):
                win["pool"] = group_name
            out.append(win)
    return out


def _extract_windows(usage_data: object) -> List[dict]:
    if isinstance(usage_data, list):
        raw = usage_data
    elif isinstance(usage_data, dict):
        cmd = usage_data.get("command")
        cmd_data = cmd.get("data") if isinstance(cmd, dict) else None
        top_data = usage_data.get("data")
        groups = (
            cmd_data.get("groups") if isinstance(cmd_data, dict) and isinstance(cmd_data.get("groups"), list)
            else top_data.get("groups") if isinstance(top_data, dict) and isinstance(top_data.get("groups"), list)
            else usage_data.get("groups") if isinstance(usage_data.get("groups"), list)
            else None
        )
        if groups is not None:
            return _extract_group_buckets(groups)
        if "remaining_fraction" in usage_data:
            raw = [usage_data]
        else:
            cand = usage_data.get("windows") or usage_data.get("buckets") or []
            raw = list(cand.values()) if isinstance(cand, dict) else cand
    else:
        return []
    return [w for w in raw if isinstance(w, dict)]


def _is_partner_window(win: dict) -> bool:
    fields = []
    for key in ("id", "name", "window", "pool", "provider", "model"):
        val = win.get(key)
        if isinstance(val, str):
            fields.append(val.lower())
    hay = " ".join(fields)
    return any(marker in hay for marker in PARTNER_MARKERS)


def summarize_usage(usage_data: object) -> Dict[str, List[dict]]:
    """Split `agy usage --json` buckets into `gemini` (native) and `partner` (third-party) pools."""
    gemini: List[dict] = []
    partner: List[dict] = []
    for win in _extract_windows(usage_data):
        if _is_partner_window(win):
            partner.append(win)
        else:
            gemini.append(win)
    return {"gemini": gemini, "partner": partner}


def _format_pool(windows: List[dict]) -> str:
    if not windows:
        return "none reported"
    parts = []
    for win in windows:
        name = str(win.get("id") or win.get("name") or win.get("window") or "window")
        rem = win.get("remaining_fraction")
        if isinstance(rem, (int, float)) and not isinstance(rem, bool):
            parts.append(f"{name}={rem * 100:.0f}%")
        else:
            parts.append(name)
    return ", ".join(parts)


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


def auditor_models(listing: str) -> Dict[str, str]:
    """Newest model of each family in EFFORTS, at its effort, in `agy models` output, by launch display name."""
    best: Dict[str, tuple] = {}
    for line in listing.splitlines():
        m = re.search(r"(?:Claude (Opus|Sonnet)|Gemini (?:[\d.]+ )?(Carbon|Neon|Helium|Hydrogen))(?: (\d+(?:\.\d+)*))? \((\w+)\)", line)
        family = m and (m.group(1) or m.group(2))
        if family and m.group(4) == EFFORTS[family]:
            version = tuple(int(x) for x in (m.group(3) or "0").split("."))
            if family not in best or version > best[family][0]:
                best[family] = (version, m.group(0))
    return {family: name for family, (_, name) in best.items()}


def read_auditor_models() -> Dict[str, str]:
    agy = shutil.which("agy")
    if not agy:
        return {}
    try:
        proc = subprocess.run([agy, "models"], capture_output=True, text=True, timeout=15, check=False)
    except (OSError, subprocess.SubprocessError):
        return {}
    return auditor_models(proc.stdout) if proc.returncode == 0 else {}


def _format_auditor_models(models: Dict[str, str]) -> str:
    return _format_jobs((("Opus", "architecture review"), ("Carbon", "health check, or design check of critical work, if Opus is refused or out of quota"),
                         ("Sonnet", "security audit"), ("Neon", "every other review, or design check of other work if Opus is refused or out of quota")), models)


def _format_other_models(models: Dict[str, str]) -> str:
    return _format_jobs((("Helium", "order writing, building, tests"),
                         ("Neon", "architecture, critical orders and pieces, rewriting a returned order"),
                         ("Carbon", "architecture of critical work"),
                         ("Hydrogen", "assigning what the script leaves open")), models)


def _format_jobs(jobs: tuple, models: Dict[str, str]) -> str:
    missing ="not found; run `agy models` and pick the {} ({}) name"
    return "; ".join(
        f'{job} -> "{models[family]}"' if family in models else f"{job} -> {missing.format(family, EFFORTS[family])}"
        for family, job in jobs
    )


def _orders_done_next(repo: Path, cur: dict) -> str:
    skill = "/remediate" if cur["round"] > 1 else "/craft"
    review = f"{HANDOFF_DIR}/{REVIEW_FILE}"
    also = f" and {review}" if (repo / review).is_file() else ""
    return f"read .handoff/work-orders/results.md{also} and go on with {skill}"


def main(argv: Optional[list] = None) -> int:
    p = argparse.ArgumentParser(prog="craft_status.py", description="Inspect .handoff/ status and agy quota pools")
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
    accepted_count = sum(1 for m in data.get("milestones", []) if m.get("state") == "accepted")
    cur = next((m for m in data.get("milestones", []) if m.get("state") != "accepted"), None)
    usage = None if a.no_usage else read_usage()
    pools = None if usage is None else summarize_usage(usage)

    if a.json:
        print(json.dumps({
            "slug": data.get("slug"),
            "accepted_count": accepted_count,
            "current": cur,
            "usage": usage,
            "pools": pools,
        }, indent=2))
        return 0
    if cur is None:
        print(f"{data.get('slug')}: all milestones accepted ({accepted_count})")
        return 0
    print(f"{data.get('slug')}: {cur['id']} ({cur['state']}, round {cur['round']}/{cur['max_rounds']}) — {cur['outcome']}")
    print(f"accepted: {accepted_count}/{len(data.get('milestones', []))}")
    if cur.get("requirements"):
        print(f"requirements: {', '.join(cur['requirements'])}")
    if cur["state"] == "research":
        print("next: AGY-Gemini Orchestrator -> read .handoff/research-brief.md and run /research")
    elif cur["state"] == "research-done":
        print("next: Claude Code (Client PM) -> read .handoff/research.md and write docs/spec.md")
    elif cur["state"] == "needs-clarification":
        print("next: Claude Code (Client PM) -> read .handoff/questions.md and resolve")
    elif cur["state"] in ("ready-for-engineering", "ready-for-shop"):
        if cur["id"] == "m1" or (accepted_count > 0 and accepted_count % 3 == 0):
            print("hint (engineering): consider AGY-Gemini /architect + a design check before coding")
        print("next: AGY-Gemini Orchestrator -> read .handoff/brief.md and run /craft")
    elif cur["state"] == "rejected":
        print("next: AGY-Gemini Orchestrator -> read .handoff/verdict.md and run /remediate")
    elif cur["state"] == "orders-ready":
        print("next: factory-kit -> runs the work orders; end your turn")
    elif cur["state"] == "orders-done":
        print(f"next: AGY-Gemini Orchestrator -> {_orders_done_next(repo, cur)}")
    if (repo / HANDOFF_DIR / CONTRACTOR_FILE).is_file():
        print("contractor: offered -> read .handoff/contractor.md")
    if pools is not None:
        print(f"AGY-Gemini pool: {_format_pool(pools['gemini'])}")
        print(f"AGY-Claude (partner) pool: {_format_pool(pools['partner'])}")
    if not a.no_usage:
        models = read_auditor_models()
        print(f"Models for crafter-auditor launches: {_format_auditor_models(models)}")
        print(f"Models for other launches: {_format_other_models(models)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
