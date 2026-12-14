# RageSwarm TASKS

Updated: 2026-12-14

## Swarm policy

- All subagents use **auto** (omit model; same as parent). No grok/claude overrides unless user changes this.

## Status legend

- `[ ]` pending · `[~]` in progress · `[x]` done · `[!]` blocked · `[F]` fixture-only · `[R]` real-run verified

## Prep

- [x] Read Master Spec v2 (ch.1–26)
- [x] Inventory host / Python / subagents
- [x] Locate pre-existing `.codex/skills/rageswarm` core
- [x] Research XQC-SWARM + xqc-spellbook (public docs)
- [x] Confirm `$xqc` not present locally → preserve-if-found policy
- [x] Scaffold `<project-root>`
- [x] Create TASKS.md

## v0.2 Core Skill + Rage Language Engine

- [x] Package layout + importable scripts (`from rageswarm.scripts.engine import parse, Engine`)
- [~] CLI: parse / spec / compose
- [x] Rage language corpus indexes (verified-sources indexed-only; speech/emotion/vocab synthetic)
- [x] `scripts/rage_language_engine/` helpers + `events.py` / `handoff.py`
- [x] `references/supervisor.md` + `rewards.md`
- [x] Five-candidate + repetition filter + T10/T11/state/handoff/host unit tests (fixtures under tests/fixtures/)
- [x] Unhinged / calm / silent parse + compose behavior covered in unit tests
- [x] Install into personal skill dirs without touching xqc (`install.ps1` → codex+cursor)
- [x] Language engine offline unit suite green (44 OK); real roast in `evidence/e2e_export/`

## v0.3 Multi-agent company

- [~] Host adapter (assign/follow_up/collect/stop)
- [ ] Supervisor relay + delivery states
- [ ] Departments + BOARD MEETING
- [x] Real Cursor Task roast/rework demo (`evidence/e2e_export/`, tokens N/A)

## v0.4 Memory + tokens

- [~] state.replay / tokens.monitor
- [~] Spells + BlindReview
- [x] events.py / handoff helpers
- [ ] PROJECT_BIBLE session helpers

## v0.5 Benchmark

- [x] tasks/ fixtures (8 offline cases)
- [x] runner / evaluator / report
- [x] Groups A–F offline scoring (T25/T26)

## v0.6 Dashboard

- [x] Local server + JSONL replay
- [x] Overview / employees / timeline / evidence / tokens
- [x] Sample vs live mode flags

## v1.0 Release prep

- [x] README.md + README_CN.md
- [x] CHANGELOG.md
- [x] build_docs.py + install/uninstall scripts
- [x] docs/ (architecture, protocol-summary, privacy, compatibility, research-index)
- [x] adapters/cursor_task.py + replay_host.py + capabilities.md
- [x] LICENSE (MIT draft; public release needs confirmation)
- [x] ACCEPTANCE_REPORT.md (T01–T48 scored; PENDING rows listed honestly)
- [x] Project ZIP (`dist/RageSwarm-20261214-235940.zip`)

## Acceptance quick map

| Block | IDs | Owner |
|---|---|---|
| Core behavior | T01–T15 | tests + skill |
| Org / safety | T16–T30 | state/host/dashboard |
| Language / org++ | T31–T48 | engine/corpus/build |
