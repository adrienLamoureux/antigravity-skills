---
name: craft
description: >-
  Autonomous Engineering Orchestrator entrypoint for factory-kit 1.0 milestones. Reads .handoff/brief.md,
  self-triages whether to run /architect (AGY-Gemini Carbon High) and AGY-Claude (Sonnet) Design Review,
  dispatches and monitors AGY-Gemini Crafters for implementation and tests on
  branch factory/<mid>, runs optional Engineering UX review (UI milestones), craft_check.py, and
  AGY-Gemini side review plus an AGY-Claude security audit when needed, and marks the milestone delivered (or needs-clarification).
---

# Craft Milestone (`AGY-Gemini` Orchestrator)

You are the sole Engineering Lead for the active milestone (`ready-for-engineering`, or legacy `ready-for-shop`). **`Claude Code` (`factory-kit`)** does not supervise your team — you decide architecture, reviews, decomposition, crafter dispatch, and monitoring.

## Procedure

1. Check milestone state, quota pools (`AGY-Gemini` vs `AGY-Claude`) and the auditor `Model` names:
   `python3 -I ./scripts/craft_status.py .`
2. Read `.handoff/brief.md`, `docs/charter.md`, `docs/spec.md`, `docs/map.md` (if present), plus `.handoff/research.md` and `.handoff/answers.md` (if present).
   Reference: [handoff-protocol.md](./references/handoff-protocol.md).
3. **Clarification / Pushback rule**: if requirements are ambiguous, contradictory, or blocked by an external dependency, credential, or product trade-off, **do NOT guess**. Write factual blockers and 2–3 concrete options with trade-offs to `.handoff/questions.md` and run:
   `python3 -I ./scripts/craft_check.py . --ask-clarification`
4. **Self-triage Architecture Phase (`/architect`)** — entirely your decision as Engineering Lead. Good heuristics to invoke **`AGY-Gemini` (Carbon High)** `/architect` + **`AGY-Claude` (Sonnet)** Design Review (`crafter-auditor` with `Model` set) before coding:
   - Greenfield milestone (`m1`)
   - New data model, auth boundary, public API, or cross-module contract
   - 3-milestone health check (`accepted_count > 0 and accepted_count % 3 == 0`)
   - Any structural risk you judge warrants an upfront blueprint
5. Create or checkout the milestone branch:
   `git checkout -B factory/<mid>`
6. Decompose, dispatch, and monitor Crafters with logical git commits covering every requirement (`R1..Rn`) from `docs/spec.md`.
   - **Implementation Crafters (`AGY-Gemini` only):** prefer **`AGY-Gemini` Helium (High/Medium)** for routine implementation and small incremental milestones; reserve **`AGY-Gemini` Neon (High)** / **`Carbon (High)`** for Orchestration, complex core logic, and `/architect` to stretch Google AI Pro Neon quota.
   - **Test authoring & edge-case suite:** assign to **`AGY-Gemini` (Helium)**, in a different Crafter from the one that wrote the code. Never to `AGY-Claude`: its weekly quota is tiny.
   - On small incremental milestones, skip `/architect` and keep subagent fan-out minimal.
7. Write `.handoff/app.json` and `.handoff/delivery.md` using [delivery-template.md](./references/delivery-template.md).
8. **Optional Engineering UX Check** *(UI / `web` / `react` milestones only)*:
   - Use Antigravity's Browser subagent / Chrome DevTools to render the running localhost app, exercise key flows, capture desktop & mobile screenshots, console/network logs, and DOM/ARIA a11y snapshot into `.handoff/ux-evidence/`.
   - Invoke **`AGY-Gemini` (Neon)** (`crafter-auditor` with `Model` set) to write `.handoff/ux-review.md` (`READY` / `FIX-FIRST`). Fix any technical UI/a11y defects before delivering and reference the evidence in `.handoff/delivery.md`.
9. Run the local pre-flight gate until it exits `0`:
   `python3 -I ./scripts/craft_check.py .`
10. Invoke `crafter-auditor` (read-only), always with `Model` set to the matching name from step 1:
    - **Pre-Delivery Side Review + baseline security/ops hygiene** (**`AGY-Gemini` Neon**) on every delivery.
    - **Periodic Architecture Health Check** (**`AGY-Gemini` Neon**) every 3 accepted milestones.
    - **Security / Privacy / License / Ops Audit** (**`AGY-Claude` Sonnet**) only when the milestone introduces auth/authz, external APIs, PII/sensitive data, payments, or new external dependencies. Name the few files to read.
11. Commit all changes (`git status` must be clean), then mark the milestone delivered:
    `python3 -I ./scripts/craft_check.py . --mark-delivered`
12. Hand back a concise delivery summary referencing `R1..Rn` and the commit SHA.
