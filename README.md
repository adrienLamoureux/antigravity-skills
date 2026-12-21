# antigravity-skills

Companion **Antigravity harness** plugin repository (`craft-kit` 0.2.0) pairing with **`claude-skills/plugins/factory-kit/` 1.0.0** strictly via the black-box `.handoff/` contract.

| Actor | App / Quota Bucket | Ownership |
|---|---|---|
| **`Claude Code`** (`factory-kit` 1.0) | Anthropic `claude` CLI / Desktop (Claude Pro) | **Client — PM / BA / Independent QA / Final Judge**: owns `docs/charter.md`, `docs/spec.md`, hidden scenarios, verification, and verdicts. Never assumes internal Engineering structure. |
| **`AGY-Gemini`** (`craft-kit` 0.2) | Google Antigravity (Google AI Pro native Gemini bucket) | **Engineering Lead & Implementation Crafters**: **Orchestrator** self-triages architecture (`Carbon High`), decomposition, implementation crafter dispatch (`Helium`/`Neon`), and monitoring on `factory/<mid>`. |
| **`AGY-Claude`** (`craft-kit` 0.2) | Google Antigravity (Google AI Pro separate Partner bucket) | **Tests, Remediation & Audits**: **test authoring & edge-case suites** (`Sonnet`), **Round 2+ remediation** (`Sonnet` -> `Opus` escalation on Round 3+), and read-only **`crafter-auditor`** reviews (`Opus` for Design Review & 3-milestone health checks, `Sonnet` for pre-delivery side review). |

## How It Interacts with `factory-kit` 1.0

```mermaid
flowchart TB
    Human["Human (approves docs/charter.md, wakes on needs-user / done)"]
    Client["claude-skills / factory-kit 1.0 (Claude Code: spec, hidden QA, verify, loop)"]
    Handoff[".handoff/ (milestone.json, brief.md, app.json, delivery.md, verdict.md)"]

    subgraph Floor["antigravity-skills / craft-kit 0.2 (Google AI Pro)"]
        Orch["AGY-Gemini Orchestrator (sole Engineering Lead / CTO)"]
        Arch["AGY-Gemini Carbon High (/architect: docs/architecture.md + ADR)"]
        Rev["AGY-Claude Partner (Opus: Design Review & 3m health; Sonnet: side review, tests, R2 fix -> Opus R3+)"]
        Craft["AGY-Gemini Neon High + Helium Medium Implementation Crafters (branch factory/mid)"]
    end

    Human -->|"approve charter"| Client
    Client -->|"opaque agy call + brief.md / verdict.md"| Handoff
    Handoff --> Orch
    Orch -->|"self-triages"| Arch
    Arch --> Rev
    Orch --> Craft
    Craft -->|"side review"| Rev
    Craft -->|"craft_check.py --mark-delivered"| Handoff
    Handoff -->|"verify + hidden scenarios"| Client
```

## Guardrails

- Keep **AI Credit overages OFF** in Antigravity settings so exhausting **`AGY-Claude`** never blocks **`AGY-Gemini`** or spends credits.
- Keep specific model slugs in runtime config (Antigravity Orchestrator Settings, `agy --settings`, or `dispatcher.py` flags) — never hardcode partner model slugs inside skills or rules.
- Never edit `docs/charter.md`, `docs/spec.md`, pre-existing tests, or protected dirs (`.factory/`, `.claude/`, `.gemini/`, `.agents/`, `.git/`).
