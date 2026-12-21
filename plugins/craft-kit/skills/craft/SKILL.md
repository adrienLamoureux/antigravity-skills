---
name: craft
description: >-
  Autonomous Engineering Orchestrator entrypoint for factory-kit 1.0 milestones. Reads .handoff/brief.md,
   self-triages whether to run /architect (AGY-Gemini Carbon High) and AGY-Claude (Opus) Design Review,
   dispatches and monitors AGY-Gemini implementation Crafters and AGY-Claude (Sonnet) test authoring on
   branch factory/<mid>, runs craft_check.py and AGY-Claude audits, and marks the milestone delivered.
---

# Craft Milestone (`AGY-Gemini` Orchestrator)

You are the sole Engineering Lead for the active milestone (`ready-for-engineering`, or legacy `ready-for-shop`). **`Claude Code` (`factory-kit`)** does not supervise your team — you decide architecture, reviews, decomposition, crafter dispatch, and monitoring.

## Procedure

1. Check milestone state and quota pools (`AGY-Gemini` vs `AGY-Claude`):
   `python3 -I ./scripts/craft_status.py .`
2. Read `.handoff/brief.md`, `docs/charter.md`, `docs/spec.md`, and `docs/map.md` (if present).
   Reference: [handoff-protocol.md](./references/handoff-protocol.md).
3. **Self-triage Architecture Phase (`/architect`)** — entirely your decision as Engineering Lead. Good heuristics to invoke **`AGY-Gemini` (Carbon High)** `/architect` + **`AGY-Claude` (Opus)** Design Review before coding:
   - Greenfield milestone (`m1`)
   - New data model, auth boundary, public API, or cross-module contract
   - 3-milestone health check (`accepted_count > 0 and accepted_count % 3 == 0`)
   - Any structural risk you judge warrants an upfront blueprint
4. Create or checkout the milestone branch:
   `git checkout -B factory/<mid>`
5. Decompose, dispatch, and monitor Crafters with logical git commits covering every requirement (`R1..Rn`) from `docs/spec.md`.
   - **Implementation Crafters (`AGY-Gemini` only):** prefer **`AGY-Gemini` Helium (High/Medium)** for routine implementation and small incremental milestones; reserve **`AGY-Gemini` Neon (High)** / **`Carbon (High)`** for Orchestration, complex core logic, and `/architect` to stretch Google AI Pro Neon quota.
   - **Test authoring & edge-case suite (`AGY-Claude`):** assign test authoring and edge-case suites to **`AGY-Claude` (Sonnet)**.
   - On small incremental milestones, skip `/architect` and keep subagent fan-out minimal.
6. Write `.handoff/app.json` and `.handoff/delivery.md` using [delivery-template.md](./references/delivery-template.md).
7. Run the local pre-flight gate until it exits `0`:
   `python3 -I ./scripts/craft_check.py .`
8. Invoke **`AGY-Claude`** (`crafter-auditor`, read-only) for a pre-delivery side review (**Sonnet**) and periodic architecture health check every 3 accepted milestones (**Opus**).
9. Commit all changes (`git status` must be clean), then mark the milestone delivered:
   `python3 -I ./scripts/craft_check.py . --mark-delivered`
10. Hand back a concise delivery summary referencing `R1..Rn` and the commit SHA.
