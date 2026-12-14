# Protocol summary

Authoritative detail lives in `rageswarm/references/protocol.md` (skill package) and Master Spec §15. This page is the human-facing summary.

## Event contract

Versioned JSON events. Examples in the skill are fixtures unless a run ledger says otherwise. Correlate messages and usage with `run_id`, `task_id`, `agent_instance_id`, `attempt`.

| Kind | Notes |
|---|---|
| `task.assigned` | Scope, criteria, deps, revision, worker |
| `worker.result` | Change summary, artifact revision, commands/exits |
| `review.failed` / `review.passed` | Checker, expected/observed, attribution confidence |
| `feedback.generated` / `submitted` / `failed` / `replied` | Same `message_id`; receipt or `unknown` |
| `score.changed` / `score.reverted` | Rule id, delta, correction refs |
| `handoff.requested` / `frozen` / `accepted` | Writers, summary, revision |
| `usage.recorded` | Request id, source, scope, delta or snapshot |
| `run.cancelled` / `run.finished` | Gaps and final acceptance refs |

Defect dedupe key: task + criterion + revision + evidence fingerprint + worker instance. Stale revisions are history only. Timed-out messages stay `unknown` — do not double-roast.

## Minimal host interface

```text
capabilities() -> {assign, follow_up, collect, stop, usage, status: bool}
assign(spec) -> fresh instance id
follow_up(instance, body) -> status
collect(handle) -> result
stop(handle) -> status
```

Python may only structure payloads and validate returns when the session itself performs native tool calls. Do not invent APIs from templates.

## Delivery honesty

| Status | Meaning |
|---|---|
| `not_sent` | Generated locally; no host channel |
| `unknown` | Submitted or attempted; no confirmed receipt |
| `submitted` | Host accepted outbound |
| `replied` | Worker response observed |
| `failed` | Host error recorded |

Never upgrade `submitted` to “read” without evidence.

## Token Monitor

Dedupe by request id. Snapshots use final/delta values, not sum-of-partials. Parent totals that already include children must not be double-counted. Missing → `N/A` (not `0`). No dollar fields. Cross-cuts (rework, roast, handed-off workers) must not be re-added into the global total.
