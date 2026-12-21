# antigravity-skills

Companion **Antigravity harness** plugin repository (`craft-kit` 0.2.0) pairing with **`claude-skills/plugins/factory-kit/` 1.0.0** strictly via the black-box `.handoff/` contract.

| Actor | App / Quota Bucket | Ownership |
|---|---|---|
| **`Claude Code`** (`factory-kit` 1.0) | Anthropic `claude` CLI / Desktop (Claude Pro) | **Client — PM / BA / Independent QA / Final Judge**: owns `docs/charter.md`, optional research briefs, `docs/spec.md`, clarification answers, hidden scenarios, independent product/functional UX verification, and verdicts. Never assumes internal Engineering structure. |
| **`AGY-Gemini`** (`craft-kit` 0.2) | Google Antigravity (Google AI Pro native Gemini bucket) | **Engineering Lead, Research & Implementation Crafters**: **Orchestrator** executes optional `/research` spikes, self-triages architecture (`Carbon High`), decomposes work, dispatches implementation crafters (`Helium`/`Neon`), pushes back via `needs-clarification`, and monitors on `factory/<mid>`. |
| **`AGY-Claude`** (`craft-kit` 0.2) | Google Antigravity (Google AI Pro separate Partner bucket) | **Tests, Remediation & Audits**: **test authoring & edge-case suites** (`Sonnet`), **Round 2+ remediation** (`Sonnet` -> `Opus` escalation on Round 3+), and read-only **`crafter-auditor`** reviews (`Sonnet`: Research Risk Review, Pre-Delivery Side Review + baseline security/ops hygiene, Engineering UX Review on UI milestones; `Opus`: Design Review, major `m1`/multi-screen UX Review, Deep Security/Privacy/License/Ops Audit, and 3-milestone health checks). |

## How It Interacts with `factory-kit` 1.0

```mermaid
flowchart TB
    Human["Human (approves docs/charter.md, wakes on needs-user / done)"]
    Client["claude-skills / factory-kit 1.0 (Claude Code: research-brief, spec, answers, hidden QA, UX verify)"]
    Handoff[".handoff/ (research, questions/answers, brief, app, delivery, ux-evidence, verdict)"]

    subgraph Floor["antigravity-skills / craft-kit 0.2 (Google AI Pro)"]
        Orch["AGY-Gemini Orchestrator (sole Engineering Lead / CTO)"]
        Res["AGY-Gemini (/research: APIs, datasets, OSS patterns)"]
        Arch["AGY-Gemini Carbon High (/architect: docs/architecture.md + ADR)"]
        Rev["AGY-Claude Partner (tests, R2->R3+ fix, crafter-auditor: research/UX/side/security/design)"]
        Craft["AGY-Gemini Neon High + Helium Medium Implementation Crafters (branch factory/mid)"]
    end

    Human -->|"approve charter / resolve needs-user"| Client
    Client -->|"opaque agy call + research-brief / brief / verdict"| Handoff
    Handoff --> Orch
    Orch --> Res
    Res -->|"risk review"| Rev
    Orch -->|"self-triages"| Arch
    Arch --> Rev
    Orch --> Craft
    Craft -->|"UX, side & security audits"| Rev
    Craft -->|"craft_check.py --mark-delivered / --mark-research-done / --ask-clarification"| Handoff
    Handoff -->|"verify + hidden scenarios + functional UX"| Client
```

## Guardrails

- Keep **AI Credit overages OFF** in Antigravity settings so exhausting **`AGY-Claude`** never blocks **`AGY-Gemini`** or spends credits.
- Keep specific model slugs in runtime config (Antigravity Orchestrator Settings, `agy --settings`, or `dispatcher.py` flags) — never hardcode partner model slugs inside skills or rules.
- Never edit `docs/charter.md`, `docs/spec.md`, pre-existing tests, or protected dirs (`.factory/`, `.claude/`, `.gemini/`, `.agents/`, `.git/`).
