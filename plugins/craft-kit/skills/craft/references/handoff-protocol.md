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

State transitions owned by the Shop: `ready-for-shop -> delivered` and `rejected -> delivered`.
All other transitions belong to `client-kit`.

Role bindings (model slugs, efforts, and optional partner-model overflow) live strictly in runtime config (Antigravity Orchestrator Settings, `agy --settings`, or `shop_loop.py` CLI flags) — never inside skill or rule files.
