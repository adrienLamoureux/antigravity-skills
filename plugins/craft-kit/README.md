# craft-kit (0.4.0)

Autonomous Engineering Orchestrator plugin for **`factory-kit` 1.1.0** (`claude-skills`).

- **`AGY-Gemini` Orchestrator**: sole Engineering Lead — self-triages architecture (`/architect` on Carbon High), optional pre-spec `/research` spikes, task decomposition, implementation crafter and Round 2+ remediation dispatch (`Helium` / `Neon`), `needs-clarification` pushback, and monitoring on branch `factory/<mid>`.
- **Tests and most reviews (`AGY-Gemini`)**: tests on `Helium`; read-only `crafter-auditor` reviews on `Neon` (research risk, pre-delivery, UX, 3-milestone health check).
- **`AGY-Claude` Partner (`Sonnet`)**: only the design review (at most one per milestone) and a security/privacy/license/ops audit when a milestone needs one. Its weekly quota is tiny, so it never gets tests or code.
- **Contractor (Vibe, optional)**: while `.handoff/contractor.md` exists, the Orchestrator writes work orders for routine code, tests, local fixes, and reviews. `factory-kit` runs them; a fresh `AGY-Gemini` auditor reviews what comes back. Without that file nothing changes, so it also works with `factory-kit` 1.0.
- **`Claude Code` (`factory-kit`)**: never assumes or prescribes internal Engineering roles, models, or stages — communicates strictly via `.handoff/`.

Every `crafter-auditor` launch names its model. `craft_status.py` prints the current names, so none is hardcoded here.

```mermaid
flowchart TB
    Client["factory-kit 1.1 (Claude Code: research-brief, spec, hidden QA, functional UX verify)"]
    Handoff[".handoff/ (research, questions/answers, brief, work-orders, app, delivery, ux-evidence, verdict)"]
    Orch["AGY-Gemini Orchestrator (sole Engineering Lead)"]
    Res["AGY-Gemini (/research: APIs, datasets, patterns)"]
    Arch["AGY-Gemini Carbon High (/architect)"]
    Rev["Reviews: AGY-Claude (design, security) / AGY-Gemini (research, UX, side, health)"]
    Craft["AGY-Gemini Crafters & R2+ Remediation (Helium / Neon on branch factory/mid)"]

    Client -->|"research-brief / brief / verdict"| Handoff
    Handoff --> Orch
    Orch --> Res
    Res --> Rev
    Orch --> Arch
    Orch --> Craft
    Arch --> Rev
    Craft --> Rev
    Craft -->|"craft_check.py --mark-delivered / --mark-research-done / --ask-clarification / --orders-ready"| Handoff
    Handoff --> Client
```

## Tests

```bash
python3 -I plugins/craft-kit/skills/craft/scripts/test_craft.py
```
