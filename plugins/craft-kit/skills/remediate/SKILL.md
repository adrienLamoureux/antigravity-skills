---
name: remediate
description: >-
  Fix a rejected milestone using .handoff/verdict.md feedback without weakening contracts or tests.
  Use when .handoff/milestone.json is in state rejected, or orders-done in round 2 or later.
---

# Remediate Rejected Milestone (`AGY-Gemini` Orchestrator)

Address every observable failure listed in `.handoff/verdict.md` at its root cause. As Engineering Lead, decide whether to invoke **`AGY-Gemini` (Neon High, or Carbon High for critical work)** `/architect` first if structural causes are suspected (skip for localized fixes), then dispatch fixes on branch `factory/<mid>`:
- **Round 2 remediation** (localized root-cause fix): the contractor as in step 3, else **`AGY-Gemini` (Helium)** (Neon only as the "Building" row of the rules says).
- **Round 3+ escalation** (if Round 2 fails): escalate to **`AGY-Gemini` (Neon)** (invoking **`AGY-Gemini` (Neon High, or Carbon High for critical work)** `/architect` first if structural causes persist).

## Procedure

1. Run `python3 -I ../craft/scripts/craft_status.py .` to confirm the milestone is `rejected` (or `orders-done`, when work orders of this round came back) and check the round number. A final review by Claude Code also ends in `orders-done`: see step 6 of "Work Orders" in `../craft/SKILL.md`.
2. Read `.handoff/verdict.md`, `.handoff/brief.md`, `docs/spec.md`, and `.handoff/answers.md` (if present). If the rejection reveals an ambiguous or contradictory spec requirement, write concrete options to `.handoff/questions.md` and run `python3 -I ../craft/scripts/craft_check.py . --ask-clarification` instead of guessing.
3. For each failed `SCENARIO:`, tamper violation, suite failure, or ratchet violation:
   - Reproduce the issue locally first.
   - Add a focused regression test covering the real requirement (do NOT hard-code expected outputs).
   - If `.handoff/contractor.md` exists and this is round 2, hand the **localized** fixes to the contractor in one batch, each with your committed regression test as its `proof`: follow "Work Orders" in `../craft/SKILL.md`. Reproducing the failure, finding the root cause, and cross-module or sensitive fixes stay with you.
   - Fix the root cause cleanly while respecting `docs/charter.md`, `docs/spec.md`, protected folders (including `.factory/`), and all pre-existing tests.
4. On UI (`web` / `react`) milestones where UI changed, re-capture `.handoff/ux-evidence/` and re-run the **`AGY-Gemini` (Neon)** Engineering UX Review (`crafter-auditor` with `Model` set) into `.handoff/ux-review.md`.
5. Update `.handoff/delivery.md` with what changed in this round.
6. Run `python3 -I ../craft/scripts/craft_check.py .` until it exits `0`.
7. Invoke **`AGY-Gemini` (Neon)** (`crafter-auditor`) for a pre-delivery side review, unless the brief says **Reviews: Claude Code** (plus an **`AGY-Claude` (Sonnet)** security audit only if the fix touches auth, external APIs, PII, payments, or new dependencies) before handing back. Set `Model` on the launch (see "Auditor Launches" in the rules; names come from `craft_status.py`). Findings: "Fixes" in Work Orders.
8. Commit all changes (`git status` must be clean), then mark delivered:
   `python3 -I ../craft/scripts/craft_check.py . --mark-delivered`
