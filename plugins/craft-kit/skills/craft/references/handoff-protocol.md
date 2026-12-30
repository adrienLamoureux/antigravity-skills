# `.handoff/` Protocol (Shared with `factory-kit` 1.9.0)

| Path | Owner | Purpose |
|---|---|---|
| `docs/charter.md` | Client (`factory-kit`, approved) | Goal, non-goals, kill criteria, stack, milestones |
| `docs/spec.md` | Client (`factory-kit`) | Numbered behavioral requirements (`R1..Rn`), public contract |
| `docs/map.md` | Script (`factory_tool.py`) | Auto-generated repo map (do not edit) |
| `.quality.json` | Client (`factory-kit`, optional) | Code-rule limits, config modules, layers. Read from the base commit; a change fails the check |
| `.handoff/milestone.json` | Shared state | Milestone state, round, `accepted_count`, baseline SHA-256 hashes, last verify. Code rules: `code_rules_sha`; per milestone `quality_base` (first handoff's commit, else `baseline.head`) and `quality_exceptions` (a `key` is allowed up to its `value`). Older files lack them |
| `.handoff/research-brief.md` | Client (`factory-kit`, optional) | Pre-spec research questions and guardrails |
| `.handoff/research.md` | Engineering (`craft-kit`, optional) | Verified API/dataset/pattern findings, mock strategy, open product choices |
| `.handoff/questions.md` | Engineering (`craft-kit`, optional) | Structured pushback / blockers with 2–3 concrete options |
| `.handoff/answers.md` | Client (`factory-kit`, optional) | PM resolutions or `NEEDS-USER:` escalation |
| `.handoff/brief.md` | Client (`factory-kit`) | Purely behavioral milestone brief. Its last section, `## Who does what in this milestone`, when present, names what others do |
| `.handoff/contractor.md` | Script (`factory-kit`, optional) | Exists only while a contractor is offered. Order format, rules, batches left in this round |
| `.handoff/work-orders/<nn>-<slug>.json` | Engineering (`craft-kit`, optional) | One work order per piece, at most 8 per batch |
| `.handoff/work-orders/results.md` | Script (`factory-kit`) | Per order: status, who, commit, note, and the contractor's unchecked words |
| `.handoff/work-orders/decisions.md` | Script (`factory-kit`, optional) | What was decided about returned and split pieces, and why |
| `.handoff/work-orders/done/` | Script (`factory-kit`) | Order files of the batches that have run, and `<id>.md`, a review too long for `results.md` |
| `.handoff/work-orders/held/` | Script (`assign_orders.py`) | Orders not in this batch: yours to build, or waiting |
| `.handoff/claude-review.md` | Script (`factory-kit`, optional) | Claude Code's review of a batch or of the milestone: must-fix and smaller findings |
| `.handoff/labels.json` | Engineering (`order-writer`) | Level, needs, and reason per order, read by `assign_orders.py` |
| `.handoff/design-review.md` | Script (`factory-kit`) for a `design` order, else Engineering | The design check (step 2 of the `architect` skill says when to trust it) |
| `.handoff/app.json` | Engineering (`craft-kit`) | Build, start/CLI, localhost URL, ready path, `suite` command |
| `.handoff/delivery.md` | Engineering (`craft-kit`) | Summary, requirement-to-test mapping, commands run, optional UX/security notes |
| `.handoff/ux-evidence/` | Engineering (`craft-kit`, UI only) | Captured desktop/mobile screenshots, console/network logs, a11y snapshot |
| `.handoff/ux-review.md` | Engineering (`craft-kit`, UI only) | **`AGY-Gemini`** technical UI/a11y verdict (`READY` / `FIX-FIRST`) |
| `.handoff/check-report.md` | Engineering (`craft-kit`) | Written in a turn that started in `orders-done`, at most 40 lines: checked (which commits), changed, open, who reviewed what, why a third batch if one is ordered |
| `.handoff/verdict.md` | Client (`factory-kit`) | `ACCEPTED` or `REJECTED` with observable failures |

State transitions owned by **`craft-kit`** (`AGY-Gemini` Orchestrator):
- `research -> research-done | needs-clarification`
- `ready-for-engineering -> delivered | needs-clarification | orders-ready` (also supports legacy `ready-for-shop`)
- `rejected -> delivered | needs-clarification | orders-ready`
- `orders-done -> delivered | needs-clarification | orders-ready`

`orders-ready -> orders-done` is made by **`factory-kit`**'s script after it ran the orders. A final review by Claude Code also sets a `delivered` milestone back to `orders-done`. Set `orders-ready` only with `craft_check.py --orders-ready`: set by hand without a valid batch, the milestone counts as `delivered`.

Internal Engineering steps (`/architect`, a design check by your own reviewer, Research Risk Review, Pre-Delivery Side Review, Deep Security/Privacy/License/Ops Audit, 3-milestone health check) are **invisible to `factory-kit`** and invoked solely at the **`AGY-Gemini` Orchestrator's** discretion. A design check by the contractor is a `design` order, which `factory-kit` runs.

Protected directories (never touch): `.factory/`, `.claude/`, `.gemini/`, `.agents/`, `.git/`.
