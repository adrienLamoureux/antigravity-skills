---
name: remediate
description: >-
  Fix a rejected milestone using .handoff/verdict.md feedback without weakening contracts or tests.
  Use when .handoff/milestone.json is in state rejected or when the user asks to remediate a client
  rejection.
---

# Remediate Rejected Milestone

Address every observable failure listed in `.handoff/verdict.md` at its root cause. For Round 2+ rejections, run **`AGY-Gemini` (Carbon High)** `/architect` first if structural causes are suspected, then implement with **`AGY-Gemini` (Neon High + Helium Medium)**.

## Procedure

1. Run `python3 -I ../craft/scripts/craft_status.py .` to confirm the milestone is `rejected` and check the round number.
2. Read `.handoff/verdict.md`, `.handoff/brief.md`, and `docs/spec.md`.
3. For each failed `SCENARIO:`, tamper violation, suite failure, or ratchet violation:
   - Reproduce the issue locally first.
   - Add a focused regression test covering the real requirement (do NOT hard-code expected outputs).
   - Fix the root cause cleanly while respecting `docs/charter.md`, `docs/spec.md`, and all pre-existing tests.
4. Update `.handoff/delivery.md` with what changed in this round.
5. Run `python3 -I ../craft/scripts/craft_check.py .` until it exits `0`.
6. Commit all changes (`git status` must be clean), then mark delivered:
   `python3 -I ../craft/scripts/craft_check.py . --mark-delivered`
