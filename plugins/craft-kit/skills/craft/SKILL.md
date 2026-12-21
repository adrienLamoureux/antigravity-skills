---
name: craft
description: >-
  Build the active milestone from .handoff/brief.md, docs/spec.md, and docs/architecture.md using
  AGY-Gemini (Orchestrator: Neon High + Helium Medium) with an optional AGY-Claude pre-delivery side
  review. Use when .handoff/milestone.json is in state ready-for-shop.
---

# Craft Milestone (`AGY-Gemini` + `AGY-Claude` Side Review)

- **`AGY-Gemini` (Orchestrator: Neon High planner + Helium Medium executor):** owns implementation, unit/integration tests, and refactoring on a warm session cache.
- **`AGY-Claude` (Engineering Staff Reviewer, `crafter-auditor`):** runs a short, read-only pre-delivery side review before handing back to **`Claude Code`** (non-blocking if low quota).

## Procedure

1. Check current status and both quota pools (`AGY-Gemini` vs `AGY-Claude`):
   `python3 -I ./scripts/craft_status.py .`
2. Read `.handoff/brief.md`, `docs/charter.md`, `docs/spec.md`, `docs/architecture.md` (if present), `.handoff/design-review.md` (if present), and `docs/map.md` (if present).
   Reference: [handoff-protocol.md](./references/handoff-protocol.md).
3. Create or checkout the milestone branch:
   `git checkout -B shop/<mid>`
4. Implement & iterate with logical git commits covering every requirement (`R1..Rn`) from `docs/spec.md`.
5. Write `.handoff/app.json` and `.handoff/delivery.md` using [delivery-template.md](./references/delivery-template.md).
6. Run the local pre-flight gate until it exits `0`:
   `python3 -I ./scripts/craft_check.py .`
7. Optionally run **`AGY-Claude`** (`crafter-auditor`) for a quick pre-delivery side review and fix any `FIX-FIRST` findings.
8. Commit all changes (`git status` must be clean), then mark the milestone delivered:
   `python3 -I ./scripts/craft_check.py . --mark-delivered`
9. Hand back a concise delivery summary for **`Claude Code`** referencing `R1..Rn` and the commit SHA.
