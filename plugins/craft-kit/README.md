# craft-kit (0.2.0)

Autonomous Engineering Orchestrator plugin for **`factory-kit` 1.0.0** (`claude-skills`).

- **`AGY-Gemini` Orchestrator**: sole Engineering Lead — self-triages architecture (`/architect` on Carbon High), task decomposition, implementation crafter dispatch (`Neon High` / `Helium Medium`), and monitoring on branch `factory/<mid>`.
- **`AGY-Claude` Partner**: handles three explicit areas: **test authoring & edge-case suites** (`Sonnet`), **Round 2+ remediation** (`Sonnet` -> `Opus` escalation on Round 3+), and read-only **audits** (`crafter-auditor`: `Opus` for Design Review & 3-milestone health checks, `Sonnet` for pre-delivery side review).
- **`Claude Code` (`factory-kit`)**: never assumes or prescribes internal Engineering roles, models, or stages — communicates strictly via `.handoff/`.

```mermaid
flowchart TB
    Client["factory-kit 1.0 (Claude Code: spec, hidden QA, verify)"]
    Handoff[".handoff/ (brief.md, app.json, delivery.md, verdict.md)"]
    Orch["AGY-Gemini Orchestrator (sole Engineering Lead)"]
    Arch["AGY-Gemini Carbon High (/architect)"]
    Rev["AGY-Claude Partner (Opus: Design Review & 3m health; Sonnet: side review, tests, R2 fix -> Opus R3+)"]
    Craft["AGY-Gemini Crafters (Neon High / Helium Medium on branch factory/mid)"]

    Client -->|"brief.md / verdict.md"| Handoff
    Handoff --> Orch
    Orch --> Arch
    Orch --> Craft
    Arch --> Rev
    Craft --> Rev
    Craft -->|"craft_check.py --mark-delivered"| Handoff
    Handoff --> Client
```

## Tests

```bash
python3 -I plugins/craft-kit/skills/craft/scripts/test_craft.py
```
