---
name: architect
description: >-
  Internal Engineering Architecture Phase invoked at the AGY-Gemini Orchestrator's discretion:
  (1) AGY-Gemini (Neon High; Carbon High for critical work) writes docs/architecture.md (<= 100 lines) and ADRs without editing
  product code; (2) a design check into .handoff/design-review.md: by the contractor when it takes a
  `design` order, with AGY-Claude (Opus High) as second check for critical work, or instead of it.
---

# Architecture Phase (`/architect`)

An **internal Engineering step** invoked solely at the **`AGY-Gemini` Orchestrator's** discretion (e.g., `m1` greenfield, new data model/auth/API/cross-module contract, Round 2+ structural rejection, or every 3rd accepted milestone). `.handoff/milestone.json` stays in `ready-for-engineering` (or `rejected`) throughout — **`Claude Code` (`factory-kit`)** does not track or gate this step.

## Step 1 — Architecture Design (**`AGY-Gemini`**, Neon High; Carbon High for critical work)

1. Run `python3 -I ../craft/scripts/craft_status.py .` to inspect milestone context and quota pools.
2. Read `.handoff/brief.md`, `docs/charter.md`, `docs/spec.md`, and `docs/map.md` (if present). On Round 2+, also read `.handoff/verdict.md`. Decide first whether the work is critical, and tell the architect.
3. **Do NOT write product code.** Write `docs/architecture.md` (**<= 100 lines**, no line budgets per module, no repeated spec text: module boundaries, data flow, internal contracts, test strategy) and an ADR of at most 40 short lines in `docs/decisions/NNN-<slug>.md` when boundaries change. Line 2 of `docs/architecture.md` is `Critical: <entry>` or `Critical: no` ("Model and Effort by Criticality" in the rules).

## Step 2 — Design Check (once per milestone)

The "Design check" row of the rules says who checks.

### By the contractor, when `.handoff/contractor.md` holds `` `design` ``

1. Commit the design.
2. Write exactly this order to `.handoff/work-orders/<nn>-check-design.json`, `<nn>` a number not used yet in this milestone. It is alone in its batch:

```json
{"version": 1, "kind": "design", "title": "Check the design against the spec",
 "goal": "Review docs/architecture.md against docs/spec.md and docs/charter.md, before anybody writes code. Report each place where code that follows the design would break the spec, or where the design contradicts itself or leaves out something the spec needs. For each finding: the section or line of the design, what the spec says, what would go wrong, and the fix in one line. Only real faults, no style remarks. Most serious first, at most 30 lines. End with APPROVED or REVISE.",
 "allow": [], "read": ["docs/architecture.md", "docs/spec.md", "docs/charter.md"], "proof": ""}
```

3. Run `python3 -I ../craft/scripts/craft_check.py . --orders-ready`, then end your turn.
4. Back in `orders-done` (a new conversation when the brief names **New conversation after the design check**: read the files), `.handoff/design-review.md` is the contractor's answer only when `.handoff/work-orders/results.md` of this batch has the line `- answer: .handoff/design-review.md`; without it, any such file is old. Without that line, or when the answer's last line is neither `APPROVED` nor `REVISE`, the order came back undone: do not rewrite it, have the reviewer below check instead.
5. When the contractor's answer counts and the work is critical, before the design changes, also launch the reviewer on the same commit, without showing it the contractor's findings. Append its reply to the file under `## Second check: <model name>`.

### By the reviewer (`crafter-auditor`)

Without a `design` order, after one that came back undone, or as second check. Set `Model` on the launch (see "Auditor Launches" in the rules). Name only `docs/charter.md`, `docs/spec.md`, and `docs/architecture.md`. Except as second check, write its reply to `.handoff/design-review.md`, **`APPROVED`** or **`REVISE`** first.

### Then

Check each finding yourself, have the architect (same model as the design) fix the design for the real ones, and commit. If the check shows the work is critical after all, correct line 2, use Carbon for the fix, and get the second check.
