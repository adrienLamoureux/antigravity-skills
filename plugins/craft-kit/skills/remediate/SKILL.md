---
name: remediate
description: >-
  Fix a rejected milestone using .handoff/verdict.md feedback without weakening contracts or tests.
  Use when .handoff/milestone.json is in state rejected.
---

# Remediate Rejected Milestone (`AGY-Gemini` Orchestrator)

Address every observable failure listed in `.handoff/verdict.md` at its root cause. As Engineering Lead, decide whether to invoke **`AGY-Gemini` (Carbon High)** `/architect` first if structural causes are suspected, then dispatch fixes on branch `factory/<mid>`. For localized fixes, skip `/architect` and prefer **`AGY-Gemini` Helium (High/Medium)** for the fix and regression-test Crafter to conserve Neon quota.

## Procedure

1. Run `python3 -I ../craft/scripts/craft_status.py .` to confirm the milestone is `rejected` and check the round number.
2. Read `.handoff/verdict.md`, `.handoff/brief.md`, and `docs/spec.md`.
3. For each failed `SCENARIO:`, tamper violation, suite failure, or ratchet violation:
   - Reproduce the issue locally first.
   - Add a focused regression test covering the real requirement (do NOT hard-code expected outputs).
   - Fix the root cause cleanly while respecting `docs/charter.md`, `docs/spec.md`, protected folders (including `.factory/`), and all pre-existing tests.
4. Update `.handoff/delivery.md` with what changed in this round.
5. Run `python3 -I ../craft/scripts/craft_check.py .` until it exits `0`.
6. Optionally run **`AGY-Claude`** (`crafter-auditor`) for a quick side review before handing back.
7. Commit all changes (`git status` must be clean), then mark delivered:
   `python3 -I ../craft/scripts/craft_check.py . --mark-delivered`
