# craft-kit (0.2.0)

Autonomous Engineering Orchestrator plugin for **`factory-kit` 1.0.0** (`claude-skills`).

- **`AGY-Gemini` Orchestrator**: sole Engineering Lead — self-triages architecture (`/architect` on Carbon High), optional pre-spec `/research` spikes, task decomposition, implementation crafter dispatch (`Neon High` / `Helium Medium`), `needs-clarification` pushback, and monitoring on branch `factory/<mid>`.
- **`AGY-Claude` Partner**: handles explicit areas: **test authoring & edge-case suites** (`Sonnet`), **Round 2+ remediation** (`Sonnet` -> `Opus` escalation on Round 3+), and read-only **audits** (`crafter-auditor`: `Sonnet` for Research Risk Review, Pre-Delivery Side Review with baseline security/ops hygiene, and Engineering UX Review on UI milestones; `Opus` for Design Review, major `m1`/multi-screen UX Review, Deep Security/Privacy/License/Ops Audit, and 3-milestone health checks).
- **`Claude Code` (`factory-kit`)**: never assumes or prescribes internal Engineering roles, models, or stages — communicates strictly via `.handoff/`.

```mermaid
flowchart TB
    Client["factory-kit 1.0 (Claude Code: research-brief, spec, hidden QA, functional UX verify)"]
    Handoff[".handoff/ (research, questions/answers, brief, app, delivery, ux-evidence, verdict)"]
    Orch["AGY-Gemini Orchestrator (sole Engineering Lead)"]
    Res["AGY-Gemini (/research: APIs, datasets, patterns)"]
    Arch["AGY-Gemini Carbon High (/architect)"]
    Rev["AGY-Claude Partner (tests, R2->R3+ fix, crafter-auditor: research/UX/side/security/design)"]
    Craft["AGY-Gemini Crafters (Neon High / Helium Medium on branch factory/mid)"]

    Client -->|"research-brief / brief / verdict"| Handoff
    Handoff --> Orch
    Orch --> Res
    Res --> Rev
    Orch --> Arch
    Orch --> Craft
    Arch --> Rev
    Craft --> Rev
    Craft -->|"craft_check.py --mark-delivered / --mark-research-done / --ask-clarification"| Handoff
    Handoff --> Client
```

## Tests

```bash
python3 -I plugins/craft-kit/skills/craft/scripts/test_craft.py
```
