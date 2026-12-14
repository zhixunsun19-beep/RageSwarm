import json
import runpy
from pathlib import Path

HERE = Path(__file__).resolve().parent
expected = ["01", "1", "02"]
first = json.loads((HERE / "result_r1.json").read_text(encoding="utf-8"))
result = json.loads((HERE / "result_r2.json").read_text(encoding="utf-8"))
observed = result["output"]
# Re-exec module
ns = runpy.run_path(str(HERE / "dedupe_ids.py"))
live = ns["dedupe_ids"](["01", "1", "01", "02"])
ack = json.loads((HERE / "ack.json").read_text(encoding="utf-8"))
prepared = json.loads((HERE / "roast_prepared.json").read_text(encoding="utf-8"))
if not ack.get("message_id") or ack["message_id"] != prepared["message_id"] or ack.get("delivery") != "replied":
    raise SystemExit("Archive receipt mismatch")
report = {
    "mode": "local_recheck_with_archived_ack",
    "qa_r1": "PASS" if first["output"] == expected else "FAIL",
    "observed_r1": first["output"],
    "qa_r2_file": "PASS" if observed == expected else "FAIL",
    "qa_r2_live": "PASS" if live == expected else "FAIL",
    "expected": expected,
    "observed_r2": observed,
    "live": live,
    "ack": ack,
    "ack_source": "archived, not independently verified",
    "tokens": {"source": "N/A", "note": "host did not return per-request token fields"},
}
(HERE / "local_recheck.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(report, ensure_ascii=False, indent=2))
if first["output"] == expected or observed != expected or live != expected:
    raise SystemExit("Expected a failing baseline and two passing rechecks")
