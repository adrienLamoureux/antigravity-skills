# Delivery Templates

## `.handoff/app.json`

CLI app:
```json
{
  "kind": "cli",
  "cli": "python3 -m app",
  "suite": "python3 -m unittest discover -s tests"
}
```

HTTP app:
```json
{
  "kind": "http",
  "build": "npm run build",
  "start": "npm run start",
  "url": "http://127.0.0.1:4173",
  "ready": "/",
  "ready_timeout_s": 60,
  "suite": "npm test"
}
```

## `.handoff/delivery.md`

```markdown
# Delivery — <milestone-id> (round <n>)

Critical: <entry or no>

## Summary
Concise summary of what was built.

## Requirement Coverage
- **R1**: implemented in `<module>`, verified by `<test>`
- **R2**: implemented in `<module>`, verified by `<test>`

## Commands Run
- `<suite command>` → pass

## Reviews
- <review>: <model it ran on> (and why, after a fallback)
- Claude Code's reviews, when the brief says **Reviews: Claude Code**: what became of each must-fix

## Architecture Decisions (ADRs)
- Brief note on any key trade-off or boundary introduced.

## UX Evidence (UI milestones only)
- Screenshots & logs: `.handoff/ux-evidence/`
- Technical UI/a11y review: `.handoff/ux-review.md` (`READY` / `FIX-FIRST`)

## Security & Ops Notes (when applicable)
- Env vars documented in `.env.example`, input validation, dependency licenses, and failure modes checked.
```
