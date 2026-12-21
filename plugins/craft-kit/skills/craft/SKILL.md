---
name: craft
description: >-
  Build the active milestone from .handoff/brief.md and docs/spec.md as the Antigravity
  Engineering Shop (CTO / Head Engineering & Crafters). Use when a repo has
  .handoff/milestone.json in state ready-for-shop or when the user asks to craft or deliver a
  milestone for client-kit.
---

# Craft Milestone (Engineering Shop)

Optimized for **Antigravity Orchestrator mode** with role-based model bindings configured at runtime (never hardcoded here):
- **Planner (CTO / Architect):** explores dependencies, designs architecture and verification strategy, and handles re-planning on friction. A partner model may be configured for short planning/support turns when available, falling back cleanly to a native reasoning model if exhausted or rotated.
- **Executor (Crafter):** carries out edits, unit/integration tests, and refactors on the warm session cache.

## Procedure

1. Check current status and (if available) native + partner quota pools:
   `python3 -I ./scripts/craft_status.py .`
2. Read `.handoff/brief.md`, `docs/charter.md`, `docs/spec.md`, and `docs/map.md` (if present).
   Reference: [handoff-protocol.md](./references/handoff-protocol.md).
3. Create or checkout the milestone branch:
   `git checkout -B shop/<mid>`
4. **Plan & decompose** cleanly inside the repo — you own architecture, modules, internal contracts, unit/integration tests, and refactors.
5. **Implement & iterate** with logical git commits. Cover every numbered requirement (`R1..Rn`) from `docs/spec.md` with meaningful automated tests.
6. Write `.handoff/app.json` and `.handoff/delivery.md` using [delivery-template.md](./references/delivery-template.md).
7. Run the local pre-flight gate until it exits `0`:
   `python3 -I ./scripts/craft_check.py .`
   Fix every tamper violation, `app.json` issue, quality ratchet violation, or failing test before proceeding.
8. Commit all changes (`git status` must be clean), then mark the milestone delivered:
   `python3 -I ./scripts/craft_check.py . --mark-delivered`
9. Hand back a concise delivery summary referencing `R1..Rn` and the commit SHA.
