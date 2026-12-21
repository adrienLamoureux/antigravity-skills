# craft-kit — Antigravity Engineering Team (Proposition B)

Companion plugin to `claude-skills/plugins/client-kit/`.

## Three Distinct Actors

- **`Claude Code`** *(Anthropic CLI / Desktop — Claude Pro)*: **Client** — PM / BA (`docs/charter.md`, `docs/spec.md`), Independent Hidden QA (`<repo>.scenarios/`), and Final Acceptance Judge.
- **`AGY-Gemini`** *(Antigravity — Google AI Pro native Gemini bucket)*: **Engineering Lead & Crafters** — **Carbon High** Principal Architect (`/architect`, deterministic triggers) and **Neon High + Helium Medium** Orchestrator Crafters (`/craft`, `/remediate`).
- **`AGY-Claude`** *(Antigravity — Google AI Pro separate Partner bucket)*: **Engineering Staff Reviewer** — Design Review right after `AGY-Gemini` Carbon, pre-delivery side review (`crafter-auditor`), and periodic architecture health check every 3 accepted milestones. Never blocks `AGY-Gemini` if low quota or rotated.

Keep **AI Credit overages OFF** and bind model slugs only in runtime configuration.

## Installation

- Workspace-local: copy or symlink `plugins/craft-kit` into `<product-repo>/.agents/plugins/craft-kit`.
- CLI install: `agy plugin install ./plugins/craft-kit`.

## Usage

1. `/architect` — `AGY-Gemini` (Carbon High) writes `docs/architecture.md` + ADR; `AGY-Claude` runs Design Review.
2. `/craft` — `AGY-Gemini` (Neon High + Helium Medium) builds the milestone from `.handoff/brief.md`, with an `AGY-Claude` pre-delivery side review.
3. `/remediate` — fix root causes after a `REJECTED` verdict in `.handoff/verdict.md`.
4. `python3 -I plugins/craft-kit/skills/craft/scripts/craft_status.py <repo>` — check handoff state and separate `AGY-Gemini` / `AGY-Claude` quota pools.
