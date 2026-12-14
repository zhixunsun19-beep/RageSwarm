"""Token Monitor. Input is one ordered run from a trusted host, never estimates."""
from collections import defaultdict


def _value(row, key):
    value = row.get(key)
    if value is not None and (type(value) is not int or value < 0):
        raise ValueError(f"Invalid {key}")
    return value


def _summary(rows):
    def complete(field):
        values = [r[field] for r in rows]
        return sum(values) if values and None not in values else None

    known = [r["total"] for r in rows if r["total"] is not None]
    return dict(input=complete("input"), output=complete("output"),
                total=complete("total"), known=sum(known) if known else None,
                source=", ".join(sorted({r["source"] for r in rows})) or None)


def _requests(events):
    requests = {}
    for e in events:
        if e.get("kind") != "usage.recorded" and "request_id" not in e:
            continue
        if not e.get("source") or not e.get("request_id"):
            raise ValueError("Usage needs source and stable request_id")
        scope = e.get("scope", "request")
        if scope not in ("request", "run", "parent", "snapshot", "task"):
            raise ValueError("Unknown usage scope")
        row = dict(e, agent=e.get("agent_instance_id", e.get("agent")),
                   task=e.get("task_id"), scope=scope,
                   category=e.get("category", e.get("kind")))
        for field in ("input", "output", "total"):
            row[field] = _value(row, field)
        if row["total"] is None and None not in (row["input"], row["output"]):
            row["total"] = row["input"] + row["output"]
        key = (row["source"], row.get("stream_id") or row["request_id"])
        old = requests.get(key)
        if old:
            if scope != "snapshot" and not row.get("cumulative"):
                continue
            if old.get("reset") or any(
                old[k] is not None and row[k] is not None and row[k] < old[k]
                for k in ("input", "output", "total")
            ):
                row.update(reset=True, input=None, output=None, total=None)
        requests[key] = row
    return list(requests.values())


def _group(rows, field):
    groups = defaultdict(list)
    for row in rows:
        if row.get(field) is not None:
            groups[str(row[field])].append(row)
    return groups


def monitor(events, agents=(), completed=(), handed_off=(), roster=None):
    """One run. Unknown participants must be named or have explicit null requests."""
    rows = _requests(events)
    parents = [r for r in rows if r["scope"] in ("run", "parent")]
    details = [r for r in rows if r["scope"] in ("request", "snapshot")]
    subtotals = [r for r in rows if r["scope"] == "task"]
    by_task = _group(subtotals, "task")
    if len(parents) > 1 or any(len(v) != 1 for v in by_task.values()):
        raise ValueError("Multiple inclusive totals for one scope")
    if subtotals and any(not r["task"] for r in details + subtotals):
        raise ValueError("Task rollups need task_id on all requests")
    counted = subtotals + [r for r in details if r["task"] not in by_task]
    summary = _summary(parents or counted)
    if parents and summary["known"] is None:
        summary["known"] = _summary(counted)["known"]
    members = _group(details, "agent")
    if not parents and not subtotals and set(agents).difference(members):
        summary.update(input=None, output=None, total=None)
    summary["agents"] = {}
    for name in sorted(set(agents).union(members)):
        own = members[name]
        stats = _summary(own)
        for cat in ("rework", "rage"):
            stats[cat] = _summary([r for r in own if r["category"] == cat])["total"]
        stats["handed_off"] = name in handed_off
        stats["rounds"] = {k: _summary(v) for k, v in _group(own, "attempt").items()}
        summary["agents"][name] = stats
    summary["tasks"] = {k: _summary(v) for k, v in _group(counted, "task").items()}
    # An inclusive parent can cover gaps in the run without certifying any task.
    measured = _group(details, "task")
    for task, team in (roster or {}).items():
        if task in by_task:
            continue
        charged = {r["agent"] for r in measured[task]}
        if set(team).difference(charged):
            stats = summary["tasks"].setdefault(task, _summary([]))
            stats.update(input=None, output=None, total=None)
            if not parents:
                summary.update(input=None, output=None, total=None)
    totals = [s["total"] for k, s in summary["tasks"].items()
              if k in completed and s["total"] is not None]
    summary["mean"] = sum(totals) / len(totals) if totals else None
    summary["samples"] = len(totals)
    summary["handed_off"] = _summary([r for r in details if r["agent"] in handed_off])
    if any(summary["agents"].get(name, {}).get("total") is None for name in handed_off):
        summary["handed_off"].update(input=None, output=None, total=None)
    return summary
