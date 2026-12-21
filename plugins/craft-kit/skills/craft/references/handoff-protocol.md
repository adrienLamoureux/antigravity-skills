# `.handoff/` Protocol (Shared with `factory-kit` 1.0.0)

| Path | Owner | Purpose |
|---|---|---|
| `docs/charter.md` | Client (`factory-kit`, approved) | Goal, non-goals, kill criteria, stack, milestones |
| `docs/spec.md` | Client (`factory-kit`) | Numbered behavioral requirements (`R1..Rn`), public contract |
| `docs/map.md` | Script (`factory_tool.py`) | Auto-generated repo map (do not edit) |
| `.handoff/milestone.json` | Shared state | Milestone state, round, `accepted_count`, baseline SHA-256 hashes, last verify |
| `.handoff/brief.md` | Client (`factory-kit`) | Purely behavioral milestone brief |
| `.handoff/app.json` | Engineering (`craft-kit`) | Build, start/CLI, localhost URL, ready path, `suite` command |
| `.handoff/delivery.md` | Engineering (`craft-kit`) | Summary, requirement-to-test mapping, commands run |
| `.handoff/verdict.md` | Client (`factory-kit`) | `ACCEPTED` or `REJECTED` with observable failures |

State transitions owned by **`craft-kit`** (`AGY-Gemini` Orchestrator):
- `ready-for-engineering -> delivered` (also supports legacy `ready-for-shop`)
- `rejected -> delivered`

Internal Engineering steps (`/architect`, `AGY-Claude` Design Review, pre-delivery side review, 3-milestone health check) are **invisible to `factory-kit`** and invoked solely at the **`AGY-Gemini` Orchestrator's** discretion.

Protected directories (never touch): `.factory/`, `.claude/`, `.gemini/`, `.agents/`, `.git/`.
