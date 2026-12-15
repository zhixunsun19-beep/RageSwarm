## 0.2.3

- Audit event streams against reported results. Distinguish normal completion, release, cancellation and handoff.
- Require explicit responsibility before penalties. New runs require frozen criterion text and clear requirements.
- Add checked collection receipts, optional private message reproduction and a sanitized incomplete-run regression.

## 0.2.2

- Default proof queries target the latest failed review. Unknown or obsolete attribution never falls back to another worker. Pass event_id to inspect an earlier review.
- Distinguish defects sharing a criterion and evidence reference while deduplicating repeated sends for the same defect.
- Ignore repeated results for the same task, writer and revision without clearing rework or blocked status. Submit a new revision for a repair.

## 0.2.1 — Local candidate

- Require submitted, verified revisions. Invalidate earlier checks on replacement or handoff.
- Distinguish host capabilities, explicit session commands and historical evidence.
- Stage upgrades, refuse conflicting inventory, retain backups outside skill discovery.
- Include dashboard sample migration and regression coverage.

# Changelog

All notable project statuses. Labels:

- **implemented** — code present in this repo
- **partial** — scaffolded or incomplete
- **fixture-only** — verified with synthetic inputs only
- **unverified** — not run against a real host yet
- **blocked** — waiting on capability or authorization

## [Unreleased] — local release candidate prep (2026-12-14)

### Documentation / packaging (v1.0 prep)

- **implemented**: bilingual README + README_CN, docs set, LICENSE (MIT draft, public release needs confirmation)
- **implemented**: `scripts/build_docs.py` → `dist/codex`, `dist/cursor`, `dist/claude`, `dist/SPELLBOOK.md` (duplicate-alias reject verified)
- **implemented**: `install.ps1` / `install.sh`, `uninstall.ps1` / `uninstall.sh`, `-DryRun` / `--dry-run`, xqc* refusal, conflict check (`install.ps1 -DryRun` exercised on this machine)
- **implemented**: `adapters/cursor_task.py`, `adapters/replay_host.py`, `adapters/capabilities.md`
- **unverified**: clean-room install on a machine without a pre-existing `~/.codex/skills/rageswarm`
- **unverified**: live `install.ps1` (non-DryRun) not executed in docs pass — avoids mutating personal skill dirs without explicit ask
- **blocked**: public GitHub/npm/PyPI publish (needs explicit user authorization)

### Core skill (v0.2)

- **partial**: `rageswarm/` package layout, `engine.py` parse/spec/compose, `state.py`, `tokens.py`, `host.py`, `session.py`, `memory.py`
- **partial**: references `protocol.md`, `ENGINE.md`, `STATE.md`, `team.md`, `rage.md`
- **unverified**: five-candidate + repetition filter automated tests
- **unverified**: unhinged / calm / silent behavior suite
- **fixture-only**: token monitor math paths intended for offline unit tests (suite not fully landed)

### Multi-agent (v0.3)

- **partial**: host adapter surface (`assign` / `follow_up` / `collect` / `stop`)
- **unverified**: supervisor relay with real delivery receipts
- **unverified**: departments + BOARD MEETING end-to-end
- **unverified**: real Cursor Task roast/rework demo (adapter notes only)

### Memory + tokens (v0.4)

- **partial**: `state.replay` / `tokens.monitor` style APIs in scripts
- **partial**: spells / BlindReview hooks in host helpers
- **unverified**: `events.py` / handoff helpers as standalone modules
- **unverified**: PROJECT_BIBLE session helpers beyond the bible file itself

### Benchmark (v0.5)

- **unverified**: offline 8-task fixtures, runner, evaluator, report
- **unverified**: Groups A–F scoring (T25/T26)

### Dashboard (v0.6)

- **unverified**: local server + JSONL replay UI

### Honesty notes

- No Budget Manager, dollar caps, or stop-on-token logic (by design).
- Unofficial project; not affiliated with or endorsed by xQc.
- `$xqc` skill paths are never overwritten or uninstalled by these scripts.
- Chapter 21 research index entries are **indexed, not verified** against original livestreams.
