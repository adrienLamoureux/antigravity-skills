# craft-kit — Antigravity Engineering Shop

Companion plugin to `claude-skills/plugins/client-kit/`.

## Three-Pool Setup

- **Pool 1 — Claude Code (`client-kit`):** **PM / BA / Independent QA / Final Judge** — writes `docs/charter.md`, `docs/spec.md`, hidden acceptance scenarios outside the repo, and final `ACCEPTED` / `REJECTED` verdicts.
- **Pool 2 — AGY Native Gemini (`craft-kit`):** **Orchestrator / CTO / Head Engineering** — plans architecture, decomposes work, implements, tests, refactors, and gates every delivery with `craft_check.py`.
- **Pool 3 — AGY Partner Pool (Claude or future rotated partners):** **Support & overflow** — optionally handles short high-leverage planning turns inside Orchestrator or Client overflow when Pool 1 hits a rate limit. Because partner models use a separate quota pool, exhausting Pool 3 never blocks Pool 2; if a partner model is exhausted or rotated out, switch the Planner binding back to a native Gemini reasoning model in runtime settings.

Keep **AI Credit overages OFF** and bind specific model slugs only in runtime configuration (Antigravity Orchestrator Settings, `agy --settings`, or `shop_loop.py` flags).

## Installation

- Workspace-local: copy or symlink `plugins/craft-kit` into `<product-repo>/.agents/plugins/craft-kit`.
- CLI install: `agy plugin install ./plugins/craft-kit`.

## Usage

1. `/craft` — build the active milestone described in `.handoff/brief.md` and `docs/spec.md`.
2. `/remediate` — fix root causes after a `REJECTED` verdict in `.handoff/verdict.md`.
3. `python3 -I plugins/craft-kit/skills/craft/scripts/craft_status.py <repo>` — check handoff status and both native/partner `agy usage --json` pools.
