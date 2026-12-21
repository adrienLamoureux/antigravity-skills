# craft-kit — Engineering Shop (Antigravity / Gemini)

Companion plugin to `claude-skills/plugins/client-kit/`.

- **Claude Code (`client-kit`)** plays **PM / BA / QA / Client**: writes `docs/charter.md`, `docs/spec.md`, hidden acceptance scenarios outside the repo, and final `ACCEPTED` / `REJECTED` verdicts.
- **Gemini Orchestrator (`craft-kit`)** plays the **Engineering Shop**: Neon/Carbon plans architecture & decomposition, Helium implements, tests & refactors, and `craft_check.py` gates every delivery before handing back.

## Installation

- Workspace-local: copy or symlink `plugins/craft-kit` into `<product-repo>/.agents/plugins/craft-kit`.
- CLI install: `agy plugin install ./plugins/craft-kit`.

## Usage

1. `/craft` — build the active milestone described in `.handoff/brief.md` and `docs/spec.md`.
2. `/remediate` — fix root causes after a `REJECTED` verdict in `.handoff/verdict.md`.
3. `python3 -I plugins/craft-kit/skills/craft/scripts/craft_status.py <repo>` — check handoff status and `agy usage --json`.
