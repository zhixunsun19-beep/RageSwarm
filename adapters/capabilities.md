# Host capabilities notes

Bound callables only. A `True` capability means a real function was attached to `Host.tools` for this session — not that a marketplace plugin exists.

## Capability keys

| Key | Meaning when callable |
|---|---|
| `assign` | Spawn / attach a worker with exclusive write scope |
| `follow_up` | Send a follow-up message or wake an idle worker |
| `collect` | Collect a result for an instance handle |
| `stop` | Request stop / freeze writes |
| `usage` | Return token / usage fields from the host |
| `status` | Poll worker status for board meetings |

## Observed matrix (2026-12-14)

| Environment | assign | follow_up | collect | stop | usage | status | Notes |
|---|---|---|---|---|---|---|---|
| Cursor Task (this machine) | available in principle | host-dependent | available in principle | host-dependent | often N/A | host-dependent | Adapter: `cursor_task.py` — **roast E2E unverified** |
| Codex session with skill | host-dependent | host-dependent | host-dependent | host-dependent | host-dependent | host-dependent | Skill install tested via copy tooling |
| Replay / fixtures | fake | fake | fake | fake | fixture | fake | `replay_host.py` — label as sample only |
| Claude Code | unsupported | unsupported | unsupported | unsupported | N/A | unsupported | Docs pack only |

## Honesty rules

1. Missing tool → capability `False` → solo / `not_sent` paths.
2. Never upgrade delivery to `replied` without an observed response.
3. Replay hosts must set `played`/`fixture` markers; do not cite them as live multi-agent acceptance (T29).
4. No Budget Manager fields.
