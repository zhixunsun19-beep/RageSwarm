# Architecture

RageSwarm separates **generation** (model), **deterministic checks** (Python), and **real messaging** (host). Scripts never invent delivery receipts, token totals, or staff that were not spawned.

## Layout

```text
RageSwarm/
  rageswarm/           # installable skill package
    SKILL.md           # trigger, flow, degradation
    agents/            # host display metadata
    references/        # protocol, team, engine notes
    scripts/           # engine, state, tokens, host, session, memory
  adapters/            # Cursor Task binder + replay host notes
  docs/                # human docs (this tree)
  scripts/             # build_docs, validate_skill, install helpers
  dashboard/           # v0.6 (unverified)
  benchmark/           # v0.5 (unverified)
  dist/                # build output only (git-ignored preferred)
```

## Runtime flow

1. **Parse** — `$rageswarm` prefix via `engine.parse` (argv-safe; no shell eval of the body).
2. **YAP TO SPEC** — emotional brief → intent, prohibitions, symptoms, acceptance, gaps.
3. **Capability probe** — `Host.capabilities()` reports assign / follow_up / collect / stop / usage / status as real callables only.
4. **Dispatch** — exclusive write scopes; solo if assign unavailable.
5. **Independent review** — expected vs observed vs evidence; no roast without verified AI defect.
6. **Compose** — five candidates → validate/select → one English dispatch; bilingual display for the user.
7. **Ledger** — `state` reduce/replay; `tokens` monitor with N/A when meters missing.

## Adapters

| Module | Role |
|---|---|
| `adapters/cursor_task.py` | Bind Cursor Task-like spawn/follow-up into `Host.tools` |
| `adapters/replay_host.py` | Fixture/replay callbacks; must never be labeled as live dispatch |
| `rageswarm/scripts/host.py` | Session coordination; writer conflict checks |

See [capabilities.md](../adapters/capabilities.md).

## Build pipeline

`scripts/build_docs.py` reads a module manifest, rejects duplicate aliases, and emits platform packs under `dist/` without touching user `AGENTS.md` or live installs.

## Non-goals

- Budget Manager / cost kill-switches
- Overwriting `$xqc`
- Treating sample replay as multi-agent acceptance
