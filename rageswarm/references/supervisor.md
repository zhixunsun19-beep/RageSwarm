# Supervisor relay

Boss hands the English correction and redacted evidence to a supervisor who can reach the original worker. If the supervisor cannot message the worker, return the English text for the boss to forward once. Record **author** and actual **sender**. The worker receives one repair instruction set.

## Prompt seed

```text
Supervisor, inspect {artifact} against {criterion} independently.
If the failure is real, call out the exact mistake in English using
one sharp domain joke. Give {worker} a concrete correction and a test.
If the evidence clears them, say so and stop the escalation.
Return your findings, who actually sent the correction, its status
and the verification result. Do not start a shouting match.
```

## Delivery states

| State | Meaning |
|---|---|
| not_sent | Generated only; no host transport |
| unknown | Submitted or timed out; reconcile before retry |
| submitted | Host accepted the message |
| replied | Worker responded |
| failed | Transport error recorded |

Never infer "read" from "submitted". Do not auto-resend without a receipt. Solo mode must not fabricate staff messages.
