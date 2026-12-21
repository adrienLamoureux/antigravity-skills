---
name: architect
description: >-
  Run the two-step Architecture Phase for triggered milestones: (1) AGY-Gemini (Carbon High) writes
  docs/architecture.md (<= 100 lines) and ADRs without editing product code; (2) AGY-Claude runs a
  short Design Review into .handoff/design-review.md before coding starts.
---

# Architecture Phase (`/architect`)

Triggered deterministically on any of 4 rules (never by guesswork):
1. Milestone 1 (`m1`, greenfield)
2. `architect_needed: true` in `docs/spec.md`
3. Round 2+ rejection (`round >= 2`)
4. Every 3rd accepted milestone (`arch_health_due: true`)

## Step 1 — Architecture Design (**`AGY-Gemini`**, Carbon High)

1. Run `python3 -I ../craft/scripts/craft_status.py .` to confirm milestone state and quota pools.
2. Read `.handoff/brief.md`, `docs/charter.md`, `docs/spec.md`, and `docs/map.md` (if present). On Round 2+, also read `.handoff/verdict.md`.
3. **Do NOT write product code.** Write `docs/architecture.md` (**<= 100 lines**: module boundaries, data flow, internal contracts, test strategy) and a short ADR in `docs/decisions/NNN-<slug>.md` when boundaries change.
4. Commit `docs/architecture.md` and `docs/decisions/` (or run `client_tool.py arch-done .`) so state advances to `design-review`.

## Step 2 — Design Review (**`AGY-Claude`**, Antigravity Partner Claude)

1. Read ONLY `docs/charter.md`, `docs/spec.md`, and `docs/architecture.md` (do not edit product code).
2. Check for wrong abstractions, over-engineering, missing edge cases, or spec drift.
3. Write concise notes to `.handoff/design-review.md` starting with **`APPROVED`** or **`REVISE`**.
4. Note: because **`AGY-Claude`** uses a separate Partner bucket from **`AGY-Gemini`**, if **`AGY-Claude`** is low on quota or unavailable, log the skip in `.handoff/design-review.md` and let **`AGY-Gemini`** proceed to `/craft` without blocking.
