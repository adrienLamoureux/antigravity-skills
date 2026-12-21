# Engineering Shop Rules (craft-kit)

You are part of the **Antigravity Engineering Team** (`AGY-Gemini` Principal Architect & Crafters + `AGY-Claude` Engineering Staff Reviewer) working against the **`Claude Code`** Client (`client-kit`) via the `.handoff/` protocol.

## Mandatory Guardrails

1. Read `.handoff/brief.md`, `docs/charter.md`, `docs/spec.md`, and `docs/map.md` (if present) before editing code. On a rejected round, also read `.handoff/verdict.md`.
2. NEVER modify or delete `docs/charter.md`, `docs/spec.md`, or any pre-existing test file from the baseline SHA-256 snapshot in `.handoff/milestone.json`.
3. NEVER modify or create agent config files (`.claude/`, `.gemini/`, `.agents/`, `CLAUDE.md`, `GEMINI.md`, `AGENTS.md`, `.mcp.json`).
4. NEVER look outside the repository for hidden acceptance scenarios.
5. NEVER run deploy/provisioning commands (`cdk deploy`, `terraform apply`, `aws`, `gcloud`, `vercel` deploy, `stripe`, `npm publish`) or auto-confirm package downloads (`npx -y`, `--yes`).
6. Keep changes clean: new files `<= 400` lines, Python function cyclomatic complexity `<= 10`, zero new silencers (`# noqa`, `# type: ignore`, bare `except:`, `eslint-disable`, `@ts-ignore`), and no copied 6-line code blocks.
7. Work on milestone branch `shop/<mid>`, commit logical checkpoints, write `.handoff/app.json` and `.handoff/delivery.md`, and run `craft_check.py --mark-delivered` only after all checks pass.
