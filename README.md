# antigravity-skills

Companion **Antigravity harness** plugin repository for the **Client ↔ Engineering Shop** software factory workflow (split by *harness*, not by *model family*).

## Three-Pool Architecture

| Pool | Harness / Plugin | Role |
|---|---|---|
| **Pool 1 — Claude Code** | `claude-skills` (`plugins/client-kit/`) | **PM / BA / Independent QA / Final Judge**: owns `docs/charter.md`, `docs/spec.md`, hidden black-box scenarios, and milestone acceptance/rejection. |
| **Pool 2 — AGY Native Gemini** | `antigravity-skills` (`plugins/craft-kit/`) | **Orchestrator / CTO / Head Engineering**: owns architecture, decomposition, coding, tests, refactoring, and pre-delivery checks. |
| **Pool 3 — AGY Partner Pool** | `agy` (Claude Opus/Sonnet, or future rotated partners) | **Support & overflow**: high-leverage planning turns or overflow when Pool 1 hits a usage cap; never drains Pool 2. |

## Guardrails

- Keep **AI Credit overages OFF** in Antigravity settings so exhausting a partner bucket falls back cleanly rather than spending credits.
- Never hardcode model slugs inside `SKILL.md` or `rules/AGENTS.md`; keep model bindings in runtime config (Antigravity Orchestrator Settings, `agy --settings`, or `shop_loop.py` CLI flags) so partner model rotations never break skills.
- Both repositories communicate exclusively through the versioned `"version": 1` `.handoff/` protocol inside each product repo.
