# antigravity-skills

Companion **Antigravity harness** plugin repository (`craft-kit` 0.4.0) pairing with **`claude-skills/plugins/factory-kit/` 1.1.0** strictly via the black-box `.handoff/` contract.

| Actor | App / Quota Bucket | Ownership |
|---|---|---|
| **`Claude Code`** (`factory-kit` 1.1) | Anthropic `claude` CLI / Desktop (Claude Pro) | **Client — PM / BA / Independent QA / Final Judge**: owns `docs/charter.md`, optional research briefs, `docs/spec.md`, clarification answers, hidden scenarios, independent product/functional UX verification, and verdicts. Never assumes internal Engineering structure. |
| **`AGY-Gemini`** (`craft-kit` 0.4) | Google Antigravity (Google AI Pro native Gemini bucket) | **Engineering Lead, Research, Implementation, Tests & most Reviews**: **Orchestrator** executes optional `/research` spikes, self-triages architecture (`Carbon High`), decomposes work, dispatches implementation & Round 2+ remediation crafters (`Helium`/`Neon`), pushes back via `needs-clarification`, and monitors on `factory/<mid>`. |
| **`AGY-Claude`** (`craft-kit` 0.4) | Google Antigravity (Google AI Pro separate Partner bucket, very small) | **Two read-only reviews** (`crafter-auditor`, `Sonnet`): Design Review, at most once per milestone, and a Security/Privacy/License/Ops Audit when a milestone needs one. |

When `factory-kit` offers a contractor (`.handoff/contractor.md`), **`AGY-Gemini`** can also hand routine code, tests, local fixes and reviews to **Vibe** as work orders. `factory-kit` runs them, and **`AGY-Gemini`** reviews and assembles the result.

## How It Interacts with `factory-kit` 1.1

```mermaid
flowchart TB
    Human["Human (approves docs/charter.md, wakes on needs-user / done)"]
    Client["claude-skills / factory-kit 1.1 (Claude Code: research-brief, spec, answers, hidden QA, UX verify)"]
    Handoff[".handoff/ (research, questions/answers, brief, app, delivery, ux-evidence, verdict)"]

    subgraph Floor["antigravity-skills / craft-kit 0.4 (Google AI Pro)"]
        Orch["AGY-Gemini Orchestrator (sole Engineering Lead / CTO)"]
        Res["AGY-Gemini (/research: APIs, datasets, OSS patterns)"]
        Arch["AGY-Gemini Carbon High (/architect: docs/architecture.md + ADR)"]
        Rev["Reviews: AGY-Claude (design, security) / AGY-Gemini (research, UX, side, health)"]
        Craft["AGY-Gemini Implementation & R2+ Remediation Crafters (Helium / Neon, branch factory/mid)"]
    end

    Human -->|"approve charter / resolve needs-user"| Client
    Client -->|"opaque agy call + research-brief / brief / verdict"| Handoff
    Handoff --> Orch
    Orch --> Res
    Res -->|"risk review"| Rev
    Orch -->|"self-triages"| Arch
    Arch --> Rev
    Orch --> Craft
    Craft -->|"tests, UX & side reviews, security audit if needed"| Rev
    Craft -->|"craft_check.py --mark-delivered / --mark-research-done / --ask-clarification / --orders-ready"| Handoff
    Handoff -->|"verify + hidden scenarios + functional UX"| Client
```

## Guardrails

- Keep **AI Credit overages OFF** in Antigravity settings so exhausting **`AGY-Claude`** never blocks **`AGY-Gemini`** or spends credits.
- Keep specific model slugs in runtime config (Antigravity Orchestrator Settings, `agy --settings`, or `dispatcher.py` flags) — never hardcode partner model slugs inside skills or rules.
- Never edit `docs/charter.md`, `docs/spec.md`, pre-existing tests, or protected dirs (`.factory/`, `.claude/`, `.gemini/`, `.agents/`, `.git/`).
