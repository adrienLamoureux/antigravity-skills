---
name: architect
description: >-
  Internal Engineering Architecture Phase invoked at the AGY-Gemini Orchestrator's discretion:
  (1) AGY-Gemini (Carbon High) writes docs/architecture.md (<= 100 lines) and ADRs without editing
  product code; (2) AGY-Claude runs a short Design Review into .handoff/design-review.md.
---

# Architecture Phase (`/architect`)

An **internal Engineering step** invoked solely at the **`AGY-Gemini` Orchestrator's** discretion (e.g., `m1` greenfield, new data model/auth/API/cross-module contract, Round 2+ structural rejection, or every 3rd accepted milestone). `.handoff/milestone.json` stays in `ready-for-engineering` (or `rejected`) throughout — **`Claude Code` (`factory-kit`)** does not track or gate this step.

## Step 1 — Architecture Design (**`AGY-Gemini`**, Carbon High)

1. Run `python3 -I ../craft/scripts/craft_status.py .` to inspect milestone context and quota pools.
2. Read `.handoff/brief.md`, `docs/charter.md`, `docs/spec.md`, and `docs/map.md` (if present). On Round 2+, also read `.handoff/verdict.md`.
3. **Do NOT write product code.** Write `docs/architecture.md` (**<= 100 lines**: module boundaries, data flow, internal contracts, test strategy) and a short ADR in `docs/decisions/NNN-<slug>.md` when boundaries change.

## Step 2 — Design Review (**`AGY-Claude`**, Antigravity Partner Claude)

1. Read ONLY `docs/charter.md`, `docs/spec.md`, and `docs/architecture.md` (do not edit product code).
2. Check for wrong abstractions, over-engineering, missing edge cases, or spec drift.
3. Write concise notes to `.handoff/design-review.md` starting with **`APPROVED`** or **`REVISE`**.
4. Because **`AGY-Claude`** uses a separate Partner bucket from **`AGY-Gemini`**, if **`AGY-Claude`** is low on quota or unavailable, log the skip in `.handoff/design-review.md` and proceed directly to implementation without blocking.
