# craft-kit (0.11.0)

Autonomous Engineering Orchestrator plugin for **`factory-kit` 1.9.0** (`claude-skills`).

- **`AGY-Gemini` Orchestrator**: sole Engineering Lead — self-triages architecture (`/architect` on Neon High; Carbon High for critical work), optional pre-spec `/research` spikes, task decomposition, implementation crafter and Round 2+ remediation dispatch (`Helium` / `Neon`), `needs-clarification` pushback, and monitoring on branch `factory/<mid>`.
- **Reviews (`AGY-Gemini`)**: read-only `crafter-auditor` reviews on `Neon` (research risk, pre-delivery, UX, contractor commits). The last section of the brief can give reviews, failed orders and screen tests to others ("Who Does What" in the rules).
- **`AGY-Claude` Partner**: only the design check of critical work or without a contractor, the architecture health check (`Opus`, High; Carbon High if refused), and a security/privacy/license/ops audit (`Sonnet`) when a milestone needs one. Its weekly quota is tiny, so it never gets tests or code.
- **Contractor (Vibe, optional)**: while `.handoff/contractor.md` exists, Vibe checks the design and builds first. The `order-writer` agent writes the orders, `assign_orders.py` picks who builds each piece, `factory-kit` runs the batch, one `AGY-Gemini` audit covers each batch, and findings go back to Vibe as fix orders. Without that file your own crafters do all the work, so it also works with `factory-kit` 1.0. With `factory-kit` 1.0 or 1.1 the design check falls back to `AGY-Claude` Opus. Tests follow the risk: full lists of cases only for risky work ("Tests by Risk" in the rules).
- **`Claude Code` (`factory-kit`)**: never assumes or prescribes internal Engineering roles, models, or stages — communicates strictly via `.handoff/`.

Every launch names its model. `craft_status.py` prints the current names, so none is hardcoded here. Who does which step, on which model and effort, is set in [rules/AGENTS.md](rules/AGENTS.md).

```mermaid
flowchart TB
    Client["factory-kit 1.2 (Claude Code: research-brief, spec, hidden QA, functional UX verify)"]
    Handoff[".handoff/ (research, questions/answers, brief, work-orders, app, delivery, ux-evidence, verdict)"]
    Orch["AGY-Gemini Orchestrator (sole Engineering Lead)"]
    Res["AGY-Gemini (/research: APIs, datasets, patterns)"]
    Arch["AGY-Gemini Neon High, Carbon High if critical (/architect)"]
    Rev["Reviews: AGY-Claude (second design check, health, security) / AGY-Gemini (research, UX, side, contractor commits)"]
    Orders["order-writer (Helium / Neon) + assign_orders.py (Hydrogen for what it leaves open)"]
    Vibe["Contractor (Vibe): design check, builds first"]
    Craft["AGY-Gemini Crafters & R2+ Remediation (Helium / Neon on branch factory/mid)"]

    Client -->|"research-brief / brief / verdict"| Handoff
    Handoff --> Orch
    Orch --> Res
    Res --> Rev
    Orch --> Arch
    Orch --> Craft
    Orch --> Orders
    Orders -->|"work orders"| Handoff
    Handoff -->|"factory-kit runs the batch"| Vibe
    Vibe -->|"results, design check"| Handoff
    Arch --> Rev
    Craft --> Rev
    Craft -->|"craft_check.py --mark-delivered / --mark-research-done / --ask-clarification / --orders-ready"| Handoff
    Handoff --> Client
```

## Tests

```bash
python3 -I -m unittest discover -s plugins/craft-kit/skills/craft/scripts -p 'test_*.py'
```
