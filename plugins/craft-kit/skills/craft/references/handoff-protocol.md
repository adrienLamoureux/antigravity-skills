# `.handoff/` Protocol (Shared with `client-kit`)

| Path | Owner | Purpose |
|---|---|---|
| `docs/charter.md` | Client (approved) | Goal, non-goals, kill criteria, stack, milestones |
| `docs/spec.md` | Client PM/BA | Numbered behavioral requirements (`R1..Rn`), public contract |
| `docs/map.md` | Script | Auto-generated repo map (do not edit) |
| `.handoff/milestone.json` | Shared state | Milestone state, round, baseline SHA-256 hashes, last verify |
| `.handoff/brief.md` | Client | Current milestone brief |
| `.handoff/app.json` | Shop | Build, start/CLI, localhost URL, ready path, `suite` command |
| `.handoff/delivery.md` | Shop | Summary, requirement-to-test mapping, commands run, ADRs |
| `.handoff/verdict.md` | Client | `ACCEPTED` or `REJECTED` with observable failures |

State transitions owned by the Antigravity Engineering Team:
- `architect -> design-review` (`AGY-Gemini` Carbon High wrote `docs/architecture.md` + ADR)
- `design-review -> ready-for-shop` (`AGY-Claude` wrote `.handoff/design-review.md`, or skipped non-blockingly)
- `ready-for-shop -> delivered` and `rejected -> delivered` (`AGY-Gemini` Crafters passed `craft_check.py`)
All other transitions belong to **`Claude Code`** (`client-kit`).

Role bindings (model slugs and efforts) live strictly in runtime config — never hardcoded inside skill or rule files.
