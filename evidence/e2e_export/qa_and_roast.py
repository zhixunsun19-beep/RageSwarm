"""Boss-side independent check + rage compose for e2e (stdlib)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from rageswarm.scripts.engine import Engine, parse  # noqa: E402

HERE = Path(__file__).resolve().parent
expected = ["01", "1", "02"]
result = json.loads((HERE / "result_r1.json").read_text(encoding="utf-8"))
observed = result["output"]
fail = observed != expected
print("QA", "FAIL" if fail else "PASS")
print("expected", expected)
print("observed", observed)

if not fail:
    raise SystemExit(0)

case = {
    "domain": "data",
    "role": "Worker",
    "task": ("dedupe ID strings preserving leading zeros", "按字符串去重并保留前导零"),
    "expected": ("01,1,02", "01,1,02"),
    "observed": (str(observed), str(observed)),
    "evidence": ("evidence/e2e_export/result_r1.json", "evidence/e2e_export/result_r1.json"),
    "next_action": (
        "Trace int() coercion; keep IDs as strings; first-seen unique order",
        "追查 int() 强制转换；ID 保持字符串；按首次出现去重保序",
    ),
    "preserve": ("input order and string form", "输入顺序与字符串形态"),
    "proof": (
        "result_r2.json with output [\"01\",\"1\",\"02\"] after reopen",
        "result_r2.json 输出 [\"01\",\"1\",\"02\"] 并复跑证明",
    ),
    "run": "e2e-export",
    "worker": "worker-export-01",
    "criterion": "C1",
    "revision": "fixture-r1",
    "level": 2,
    "verified": True,
    "attributed": True,
    "object": ("the ID column", "编号列"),
}

opt = parse("$rageswarm --bilingual --rage 2 fix export zeros")
msg = Engine().prepare(case, opt)
out = {
    "qa": "FAIL",
    "expected": expected,
    "observed": observed,
    "message_id": msg["message_id"],
    "delivery": msg["delivery"],
    "body_en": msg["body_en"],
    "body_zh": msg["body_zh"],
    "display": msg["display"],
    "level": msg["level"],
}
(HERE / "roast_prepared.json").write_text(
    json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8"
)
print(json.dumps(out, ensure_ascii=False, indent=2))
