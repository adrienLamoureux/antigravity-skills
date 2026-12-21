# antigravity-skills

Companion **Antigravity harness** plugin repository for **Proposition B** — clearly separating three distinct actors and quota buckets to save tokens proactively every week:

| Actor | App / Quota Bucket | Role |
|---|---|---|
| **`Claude Code`** | Anthropic `claude` CLI / Desktop (Claude Pro) | **Client — PM / BA / Independent QA / Final Judge** (`claude-skills/plugins/client-kit/`): owns `docs/charter.md`, `docs/spec.md`, hidden black-box scenarios, and final acceptance/rejection. |
| **`AGY-Gemini`** | Google Antigravity (Google AI Pro native Gemini bucket) | **Engineering Lead & Crafters** (`antigravity-skills/plugins/craft-kit/`): **Carbon High** Principal Architect (deterministic triggers) and **Neon High + Helium Medium** Orchestrator Crafters. |
| **`AGY-Claude`** | Google Antigravity (Google AI Pro separate Partner bucket) | **Engineering Staff Reviewer**: Design Review right after `AGY-Gemini` Carbon, pre-delivery side review (`crafter-auditor`), and periodic architecture health check every 3 milestones. |

## Guardrails

- Keep **AI Credit overages OFF** in Antigravity settings so exhausting **`AGY-Claude`** falls back non-blockingly without blocking **`AGY-Gemini`** or spending credits.
- Keep specific model slugs in runtime config (Antigravity Orchestrator Settings, `agy --settings`, or `shop_loop.py` flags) — never hardcode partner model slugs inside skills or rules.
- Communicate with `claude-skills` strictly through the versioned `"version": 1` `.handoff/` protocol.
