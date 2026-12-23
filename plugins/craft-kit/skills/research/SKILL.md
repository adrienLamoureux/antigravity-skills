---
name: research
description: >-
  Optional pre-spec technical research / spike skill invoked by the AGY-Gemini Orchestrator when
  .handoff/milestone.json is in state research. Researches 3rd-party APIs, datasets, and existing
  OSS patterns into .handoff/research.md, runs an AGY-Gemini (Neon) Research Risk Review, and
  marks research-done (or asks clarification via needs-clarification).
---

# Research / Spike (`/research`)

An optional **Engineering technical discovery** step invoked when `.handoff/milestone.json` is in state `research`. Do **not** edit product source code, `docs/charter.md`, `docs/spec.md`, pre-existing tests, or protected directories.

## Procedure

1. Run `python3 -I ../craft/scripts/craft_status.py .` to confirm state is `research` and inspect quota pools.
2. Read `.handoff/research-brief.md`, `docs/charter.md`, and `docs/map.md` (if present).
3. If the research brief is contradictory or requires a Client/Human decision before meaningful investigation can proceed, write concrete options and trade-offs to `.handoff/questions.md` and run:
   `python3 -I ../craft/scripts/craft_check.py . --ask-clarification`
4. **`AGY-Gemini`** executes factual research answering every question in `.handoff/research-brief.md`:
   - 3rd-party APIs & SDKs (auth flows, rate limits, pagination, real payload shapes, sandbox availability)
   - Public datasets (sources, schemas, licenses, freshness, sample fixtures)
   - Existing OSS libraries and proven architectural patterns
5. Write `.handoff/research.md` with these sections:
   - `## Summary & Recommendation`
   - `## Options Evaluated` (table: option, capabilities, limits/pricing, license/ToS, risks)
   - `## Verified Technical Constraints` (endpoints, auth, schemas, rate limits, sources)
   - `## Local Mock & Test Strategy` (how deterministic offline tests and hidden checks can run without live credentials)
   - `## Open Product / Human Decisions` (budget, paid tiers, keys/credentials, legal/ToS, scope trade-offs for **`Claude Code`** / Human)
6. Invoke **`AGY-Gemini` (Neon)** (`crafter-auditor`, read-only) for a brief **Research Risk Review** of `.handoff/research.md` to catch unverified assumptions, licensing/ToS traps, rate-limit issues, or fragile mock strategies. Address any `REVISE` findings before handing back. Set `Model` on the launch (see "Auditor Launches" in the rules; names come from `craft_status.py`).
7. Run:
   `python3 -I ../craft/scripts/craft_check.py . --mark-research-done`
8. Hand back a concise summary pointing **`Claude Code`** to `.handoff/research.md`.
