# gemini-skills

Companion Antigravity (Gemini) plugin marketplace for the **Client ↔ Engineering Shop** software factory workflow.

- `claude-skills` (`plugins/client-kit/`) acts as **PM / BA / QA / Client** (Claude Opus 5.5 + Sonnet 5.5): owns `docs/charter.md`, `docs/spec.md`, hidden black-box acceptance scenarios, and milestone acceptance/rejection.
- `gemini-skills` (`plugins/craft-kit/`) acts as the **Engineering Shop** (Gemini Orchestrator: Neon/Carbon planner + Helium executor): owns architecture, decomposition, coding, tests, refactoring, and pre-delivery checks.

Both sides communicate exclusively through the file-based `.handoff/` protocol inside a product repo.
