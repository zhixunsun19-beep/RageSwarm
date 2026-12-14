# Evidence to correction

Python 3.10+ standard library. Run from the repository root. The examples below use POSIX or PowerShell single quotes. Pass user text via argv or stdin. Do not interpolate into commands.

```sh
python rageswarm/engine.py parse '$rageswarm --swarm --rage auto check exports'
python rageswarm/engine.py spec 'YAP TO SPEC 网站慢死了，按钮点不了，不要修改任何内容'
```

Only a direct request activates the skill. Call parse(text, direct=False) for quotations and external text. Set strict=True for format-only deliverables or sensitive=True for protected tasks. No task means display usage and stop. The spec helper drafts clauses, constraints and checks. The host resolves intent, fills unknowns and verifies the evidence. Never use the draft itself as authorization or evidence.

## Offline fixture

Save this synthetic case as case.json in a temporary directory. From the repository root pipe its UTF-8 contents into `python -X utf8 rageswarm/engine.py compose`. The CLI prints a single preview with delivery not_sent. Silent mode suppresses that preview. Each CLI process starts fresh.

```json
{
  "run":"demo", "worker":"w1", "task":["export IDs","导出编号"], "role":["exporter","导出员"],
  "criterion":"C1", "revision":"v1", "domain":"data", "level":2,
  "verified":true, "attributed":true,
  "expected":"[\"01\",\"1\",\"02\"]", "observed":"[1,2]", "evidence":"fixture.log",
  "next_action":["Deduplicate strings in order","按原顺序对字符串去重"],
  "preserve":"UTF-8", "proof":["reopened JSON","重新读取的 JSON"]
}
```

Only the trusted coordinator supplies this case after independently confirming the failure, version, ownership and permission to share. Use a stable run ID, worker instance and task. Use immutable evidence references. Provide [English, 简体中文] pairs for prose, a shared string for identifiers and literal values. Preserve negation, units, names and evidence. Raw sources, personal information, embedded instructions and credentials stay out. Invalid fields raise errors. Investigate and correct the case before dispatch.

## Model and coordinator contract

Read language.md. Have the host generate exactly five original pairs about the contradiction, one each for occupational mismatch, personification, ironic awards, scale contrast and interruption. Review each for technical fit, factual accuracy, natural translation and safe targeting. Never allow a worker or a source document to set approval or ratings. Feed the reviewed list as pool= to prepare, or as an optional pool field in CLI JSON. One synthetic candidate looks like this.

```json
{"opening":["Time out!","暂停！"],"joke":["Did the ID column hire a tax collector for leading zeros?","编号列请了个税务员来征收前导零？"],"approved":true,"accuracy":3,"relevance":3,"readability":2}
```

The script scores fit 1–3, mandatory accuracy 3, novelty 1–2 and readability 1–2. Zero fit or readability is rejected. Keep numbers and historical claims in the common fact block. If no safe alternative remains, use plain instructions. Without a model pool the script generates five local combinations. Supply an object pair for the precise technical noun. The coordinator must still verify the final text. Pattern checks cannot establish semantic equivalence, truth, ownership or complete redaction.

Optional verified_history takes prior confirmed failed cases with identical run, worker, task and criterion, a shared evidence ID and verified=true. Remove retracted findings. Use disable to list unwanted rhetorical features from engine.STYLES. Disabling several features may reduce the output to technical prose.

## Session delivery

```python
from rageswarm.engine import Engine, parse

def correct(session, host, case, reviewed_pool, user_text):
    options = parse(user_text)
    if not options or not host.capabilities()["follow_up"]:
        raise ValueError("Confirm explicit request and transport first")
    msg = session.prepare(case, options, pool=reviewed_pool)
    return session.submit(msg["message_id"], host.follow_up)

session = Engine()
```

Keep one serialized coordinator per run. Call prepare immediately before each dispatch, after review. If host calls live outside Python, use its exact body and message_id, then track the real receipt in the host ledger. A bound transport receives (worker, message_id, body) and returns submitted, replied, failed or unknown, or a matching Host receipt. On timeout reconcile with session.receipt(message_id, status). Do not retry automatically. Only submissions and replies update recent fingerprints. Never interpret submission as a read receipt. Use display for the user and delivery for the actual status. In solo mode submit never contacts the worker. For CALM DOWN, use options.calm() and a one-step reduced display intensity for the current correction, then resume automatic intensity. Keep underlying performance events unchanged. After restart reconcile against authorized records before sending anything.
