"""Fixture / sample-replay host bindings.

WARNING: These callbacks are for offline demos and deterministic tests.
Never report a run that uses only this module as real multi-agent verification
(see acceptance T29).
"""
from __future__ import annotations

from copy import deepcopy
from typing import Any

from rageswarm.scripts.host import Host


class ReplayLedger:
    """In-memory scripted responses keyed by instance id."""

    def __init__(self, script: dict[str, Any] | None = None):
        self.script = deepcopy(script or {})
        self.events: list[dict] = []
        self._seq = 0

    def _next_id(self) -> str:
        self._seq += 1
        return f"replay-worker-{self._seq:02d}"

    def assign(self, spec: dict) -> str:
        instance = self._next_id()
        self.events.append({"kind": "task.assigned", "instance": instance, "spec": spec})
        self.script.setdefault(instance, {"status": "idle", "result": None, "inbox": []})
        return instance

    def follow_up(self, instance: str, body: str) -> str:
        row = self.script[instance]
        row.setdefault("inbox", []).append(body)
        self.events.append({"kind": "feedback.submitted", "instance": instance, "fixture": True})
        # Fixture default: accept outbound without claiming a human/AI read
        return "submitted"

    def collect(self, instance: str) -> Any:
        return self.script[instance].get("result")

    def stop(self, instance: str) -> str:
        self.script[instance]["status"] = "stopped"
        return "stopped"

    def status(self, instance: str) -> str:
        return self.script[instance].get("status", "unknown")

    def usage(self) -> dict:
        return {
            "input": None,
            "output": None,
            "total": None,
            "source": "fixture",
            "scope": "unavailable",
        }


def make_replay_host(script: dict[str, Any] | None = None) -> tuple[Host, ReplayLedger]:
    """Build a Host wired exclusively to fixture callbacks."""
    ledger = ReplayLedger(script)
    host = Host(
        tools={
            "assign": ledger.assign,
            "follow_up": ledger.follow_up,
            "collect": ledger.collect,
            "stop": ledger.stop,
            "status": ledger.status,
            "usage": ledger.usage,
        }
    )
    return host, ledger


def banner() -> str:
    return (
        "[sample replay / fixture] RageSwarm replay_host is active. "
        "Results are not live multi-agent evidence."
    )
