# antigravity-skills

Companion **Antigravity harness** plugin repository (`craft-kit` 0.2.0) pairing with **`claude-skills/plugins/factory-kit/` 1.0.0** strictly via the black-box `.handoff/` contract.

| Actor | App / Quota Bucket | Ownership |
|---|---|---|
| **`Claude Code`** (`factory-kit` 1.0) | Anthropic `claude` CLI / Desktop (Claude Pro) | **Client — PM / BA / Independent QA / Final Judge**: owns `docs/charter.md`, `docs/spec.md`, hidden scenarios, verification, and verdicts. Never assumes internal Engineering structure. |
| **`AGY-Gemini`** (`craft-kit` 0.2) | Google Antigravity (Google AI Pro native Gemini bucket) | **Engineering Lead & Crafters**: **Orchestrator** self-triages architecture (Carbon High), reviews, decomposition, crafter dispatch, and monitoring on `factory/<mid>`. |
| **`AGY-Claude`** (`craft-kit` 0.2) | Google Antigravity (Google AI Pro separate Partner bucket) | **Engineering Staff Reviewer**: invoked at `AGY-Gemini` Orchestrator's discretion for Design Review, pre-delivery side review, and periodic architecture health checks (non-blocking if low quota). |

## Guardrails

- Keep **AI Credit overages OFF** in Antigravity settings so exhausting **`AGY-Claude`** never blocks **`AGY-Gemini`** or spends credits.
- Keep specific model slugs in runtime config (Antigravity Orchestrator Settings, `agy --settings`, or `dispatcher.py` flags) — never hardcode partner model slugs inside skills or rules.
- Never edit `docs/charter.md`, `docs/spec.md`, pre-existing tests, or protected dirs (`.factory/`, `.claude/`, `.gemini/`, `.agents/`, `.git/`).
