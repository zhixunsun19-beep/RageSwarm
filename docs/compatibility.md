# Compatibility matrix

Statuses reflect this repository and the 2026-12-14 inventory on the development machine. Update rows when you re-test.

| Legend | Meaning |
|---|---|
| **tested** | Exercised on this machine with real tools |
| **generated** | Pack produced by `build_docs.py` only |
| **partial** | Code present; E2E incomplete |
| **unsupported** | No adapter claimed |
| **preserve** | External skill must remain untouched |

## Platforms

| Platform | Skill install | Docs pack | Dispatch | Notes |
|---|---|---|---|---|
| Codex CLI / skills | **tested** (copy via installer; pre-existing dir present) | **generated** → `dist/codex` | **partial** | Bind real tools only |
| Cursor Agent / Task | **partial** (installer targets `~/.cursor/skills/rageswarm`) | **generated** → `dist/cursor` | **partial** | See `adapters/cursor_task.py` |
| Claude Code | **unsupported** as plugin | **generated** → `dist/claude` | **unsupported** | Instructions only |
| Generic Markdown | n/a | **generated** → `dist/SPELLBOOK.md` | n/a | Human/agent readable |

## Host capabilities

| Capability | Codex | Cursor | Claude |
|---|---|---|---|
| Discover `$rageswarm` skill | Expected after install | Expected after install | Manual paste |
| Spawn independent workers | Host-dependent | Task/subagents **available** locally | Unknown |
| Message follow-up + receipt | Host-dependent | Host-dependent | n/a |
| Token meter fields | Prefer host; else N/A | Prefer host; else N/A | N/A |
| Cancel / stop workers | Host-dependent | Host-dependent | n/a |

## Safety / coexistence

| Item | Policy |
|---|---|
| `$xqc` / `xqc*` skill paths | **preserve** — installers refuse |
| User `AGENTS.md` | **never overwritten** by `build_docs.py` |
| Budget Manager | Not shipped |
| Public publish | Blocked until user confirmation |

## Validation commands

```text
python scripts/validate_skill.py
python scripts/build_docs.py
pwsh -File install.ps1 -DryRun
```
