# craft-kit (0.2.0)

Autonomous Engineering Orchestrator plugin for **`factory-kit` 1.0.0** (`claude-skills`).

- **`AGY-Gemini` Orchestrator**: sole Engineering Lead — self-triages architecture (`/architect` on Carbon High), design/side reviews (`AGY-Claude`), task decomposition, crafter dispatch (Neon High + Helium Medium), and monitoring on branch `factory/<mid>`.
- **`Claude Code` (`factory-kit`)**: never assumes or prescribes internal Engineering roles, models, or stages — communicates strictly via `.handoff/`.

```mermaid
flowchart TB
    Client["factory-kit 1.0 (Claude Code: spec, hidden QA, verify)"]
    Handoff[".handoff/ (brief.md, app.json, delivery.md, verdict.md)"]
    Orch["AGY-Gemini Orchestrator (sole Engineering Lead)"]
    Arch["AGY-Gemini Carbon High (/architect)"]
    Rev["AGY-Claude Partner (Design Review & side review)"]
    Craft["AGY-Gemini Crafters (branch factory/mid)"]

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
