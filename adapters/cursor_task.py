"""Bind Cursor Task / subagent-style callables into RageSwarm Host.tools.

This module does **not** call Cursor APIs by itself. The session operator
(or parent agent) must pass real callables that wrap the tools available
in the current Cursor chat (e.g. Task spawn, send_message, Await).

Capabilities describe bindings only. Historical session evidence does not verify this host.
"""
from __future__ import annotations

from typing import Any, Callable

from rageswarm.scripts.host import Host


def bind_cursor_task(
    *,
    assign: Callable[[dict], str] | None = None,
    follow_up: Callable[[str, str], str] | None = None,
    collect: Callable[[str], Any] | None = None,
    stop: Callable[[str], str] | None = None,
    usage: Callable[[], dict] | None = None,
    status: Callable[[str], str] | None = None,
) -> Host:
    """Return a Host with only the provided real callables attached."""
    tools: dict[str, Callable] = {}
    if assign is not None:
        tools["assign"] = assign
    if follow_up is not None:
        tools["follow_up"] = follow_up
    if collect is not None:
        tools["collect"] = collect
    if stop is not None:
        tools["stop"] = stop
    if usage is not None:
        tools["usage"] = usage
    if status is not None:
        tools["status"] = status
    return Host(tools=tools)


def describe_binding(host: Host) -> dict:
    """Export an honest capability snapshot for progress reports."""
    caps = host.capabilities()
    return {
        "adapter": "cursor_task",
        "capabilities": caps,
        "mode": host.mode(),
        "verification": "unverified_e2e",
        "notes": (
            "Attach session-native Task/send_message wrappers before claiming "
            "live dispatch. Without assign, Host.assign returns not_sent solo."
        ),
    }


# Operator checklist (documentation embedded for packagers):
OPERATOR_NOTES = """
Cursor Task adapter notes
-------------------------
1. Prefer exclusive write scopes per Task description (mirrors Host.assign).
2. Record the instance id the host actually returns; never invent worker ids.
3. follow_up: use send_message / followup_task when the worker is idle; record
   delivery as unknown until a receipt or reply arrives.
4. On STOP COOKING, call stop for each active handle and report unconfirmed.
5. usage: if Cursor does not expose meters, leave usage unbound → N/A.
6. Do not point this adapter at replay fixtures during a claimed live run.
"""
