## 0.2.3 — auditable runs

Start with run.started and one nonempty run_id throughout. Include event_id and kind on
every row. Freeze criteria IDs and criteria_text (ID to nonempty requirement text) at
task.assigned. Explicitly distinguish blank lines, empty cells and whitespace when relevant.
If coverage is unclear, clarify before assigning responsibility.

Record worker.result separately on every delivery, including the first and repaired revisions.
A feedback.replied is not a result. Session.record_result validates structured host receipts
(run_id, task_id, agent_instance_id, revision, evidence_refs) before appending to a mutable
unsequenced ledger. Persist the returned event once. With native or text-only tools,
verify the actual artifact and record the matching result manually. Never synthesize a missing receipt.

Record one verified review per criterion on the current revision. Both verdicts require
verified=true and a list of evidence_refs. The host must check the evidence contents.
For review.failed, set attributed=true and requirement_clear=true only after verifying
responsibility against the frozen criterion. Otherwise record the failure without penalty
or dispatch. pending_attribution lists historical reviews withheld from scoring.
For old logs without run.started, explicit attribution is still necessary for penalties.
Use score_kind=fixture_test only for separately accounted injected test events.

All passed criteria complete the task. Optional worker.stopped with confirmed=true and
matching task, writer and revision records release after completion. Cancellation uses
run.cancelled followed by individual worker.stopped acknowledgements. For actual replacement
use handoff.requested with reviewed packet, handoff.frozen with confirmation, then
handoff.accepted with successor. Never freeze solely to close a successful task.

End with run.finished. From the installed skill root run:

```bash
python -m scripts.audit events.jsonl > ledger.json
python -m scripts.audit events.jsonl --claim ledger.json
```

From a project checkout use rageswarm.scripts.audit. Exit 0 means the requested checks
passed, 1 inconsistency or insufficient evidence, 2 malformed input or bad arguments.
Publish the generated status, passed, total, tasks and diagnostics unchanged. Report
product tests separately. Default PASS validates event consistency only, never
independent proof of a real host call. Keep originals unchanged. Do not backfill
missing historical evidence.

When a claim includes `revisions`, audit compares them to the last accepted
`worker.result` per task (assignment revisions and ignored older events do not count).
Unknown claim keys such as `revisons` are diagnosed; extensions belong under
`metadata`. Old ledgers without artifact bindings may keep `ledger_status=PASS` with
`delivery_status=UNVERIFIED`.

Strict delivery mode binds acceptance to bytes:

```bash
python -m rageswarm.scripts.audit events.jsonl --verify-delivery --artifact-root DIR --claim claim.json
```

Strict mode requires `claim.revisions`, per-task artifact manifests (relative path to
lowercase SHA-256), and a read-only match against the accepted snapshots and current
files under DIR. Absolute paths, parent segments, UNC, and link escapes are rejected.

Clarified updates use `task.reopened` before a new `worker.result`. Finished or
cancelled runs stay sealed; later clarification starts a new run with `parent_run_id`.
`task.reopened` marks direct and transitive dependents with `pending_recheck` (and
records `recheck_of` / `recheck_dep_revision`). In-progress dependents lose current
review progress. Pending-recheck tasks stay out of the effective pass count;
`run.finished` and strict delivery both reject while any remain, naming those tasks.
Clear `pending_recheck` only after the dependent itself fully passes again with every
dependency currently passed and not pending. Reopen still enforces write-scope
conflict checks and one active task per worker.
New counters `clarification_followups`, `revision_updates`, `attributed_reworks`, and
`penalties` use unique business IDs. `task.reopened` increments clarification
follow-ups only; `revision_updates` increments when a post-reopen `worker.result` with
a new revision is accepted, deduped by task + revision + event id. Legacy `reworks`
still counts verified failure tickets. Declared claim counters are compared when
present (legacy claims may omit them). New events should set timezone-aware
`occurred_at` / `recorded_at` and a unique strictly increasing `seq`; unknown
occurrence time stays unknown.

For a private, non-sensitive diagnostic run only, use a new path:

```bash
python scripts/engine.py compose --save-recipe private.json < case.json
python scripts/engine.py reproduce < private.json
```

Recipes include source case, options, version, effective seed, input pool, recent history
and output digest. Never commit or share them. Capture is off by default and unavailable
for silent, strict or sensitive output. Session(capture_recipes=True) exposes
session.engine.recipe(message_id) in memory. Reproduction never sends messages.
Use paired English and Chinese strings for proof, such as ["exit 0 and 97 rows", "退出码 0，共 97 行"].

## Revision and evidence contract (0.2.1)

After assignment require worker.result for the current writer before either review verdict.
Use a nonempty revision string, verified=true, and trusted checks/<id> or evidence/<id>
references. The host must independently check the evidence before recording verified=true.
Replay validates shape and provenance fields, not the contents of external artifacts.
A new revision or handoff clears current passes. Historical first-attempt scores remain.
After a verified failure submit a new revision or explicitly retract an incorrect verdict.
Direct in-session STOP COOKING, SHOW ME PROOF and WHO FUCKED UP can use Session.control
with direct=True only for actual user commands. Persist run.cancelled separately on stop.
Missing stop acknowledgments remain unknown. Partial hosts with assign alone are dispatch_only.
Only orchestrate managed rework with a bound collection and follow-up channel.

## 7. Token Monitor

按宿主实际返回字段显示输入、输出、总量和来源。支持按任务、执行者、轮次、返工、训斥及已交接成员查看。没有计量接口时照常工作。默认不估算；提供估算必须单独标“估算”及方法，不混入真实总数。

- 采用稳定请求 ID 去重。累计快照只取差值或最终值，不能逐次累加。父级已包含子级时不要再加一次。缓存、推理等细项按提供方定义处理，不能重复叠加。
- 仅有整体用量时按整体显示，成员列 N/A。只有部分成员可读时写“已知小计”，全局未知保持 N/A。真实 0 与缺失分开。无法单独计量台词时该项 N/A。
- 返工、训斥、已交接员工等属于交叉分类，禁止再加到总量。只在已有回传和阶段结束时更新，不承诺实时计量。运行日志默认最小化，未经许可不持久保存研究原文。
- 不向最终 JSON、代码或第三方文档插入日志。若宿主仅支持聊天展示，在允许的进度或收尾消息中输出。

建议事件格式（虚构测试数据）：

~~~json
{"run":"demo","agent":"w1","attempt":2,"request_id":"req-2","kind":"rework","input":120,"output":30,"total":150,"source":"fixture","scope":"request"}
~~~


## 15. 通信协议、记忆与一致性

### 15.1 事件契约

以下是宿主适配层的内部约定，不代表平台现有 API。建议使用版本化 JSON 事件，所有示例数据均为夹具。记录合法、脱敏的消息正文与可公开结果；原始私有研究数据只传必要片段。消息和令牌事件通过 run_id、task_id、agent_instance_id、attempt 关联。第 7 节短字段 run 和 agent 在读入时映射到正式字段。

~~~json
{
  "schema_version": 1,
  "event_id": "evt-004",
  "run_id": "demo",
  "task_id": "export",
  "agent_instance_id": "worker-a-01",
  "attempt": 1,
  "revision": "fixture-r1",
  "kind": "feedback.generated",
  "sender": "boss",
  "recipient": "worker-a-01",
  "criterion_id": "C1",
  "defect_id": "D1",
  "evidence_refs": ["checks/fixture-1"],
  "expected": ["01","1","02"],
  "observed": ["1","2"],
  "level": 2,
  "message_id": "msg-001",
  "body_en": "BRO! Who evicted the leading zero? Keep IDs as strings, rerun C1 and return the reopened file values.",
  "body_zh": "兄弟！谁把前导零赶出去了？保留字符串编号，重跑 C1，交回重新打开文件后的值。",
  "delivery": "not_sent",
  "timestamp": "2026-12-14T12:00:00Z"
}
~~~

| 事件 | 附加字段或约束 |
|---|---|
| task.assigned | 输入引用、写入范围、验收项、依赖、版本、执行者 |
| worker.result | 变更摘要、产物版本、实际命令和退出码或人工检查依据 |
| review.failed / review.passed | 检查者、原始要求、实测、证据、归责置信状态 |
| feedback.generated / submitted / failed / replied | 同一 message_id 贯穿，回执有则记录，无则 unknown |
| score.changed / score.reverted | 规则 ID、关联事件、增减值、更正引用 |
| handoff.requested / frozen / accepted | 原任、继任、写入状态、交接摘要、版本 |
| usage.recorded | 请求、来源、计量范围、增量或快照、可空用量 |
| run.cancelled / run.finished | 未完成项、未确认停止项、最终验收引用 |

每个事件单独分配 event_id。缺陷去重键为任务、验收项、版本、失败证据指纹和员工实例。版本不变的轮询不触发升怒。后到的旧版本结果仅记历史；重试先按消息 ID 对账。对于返回超时且无法确认的消息标为未知，避免重复训斥。更换员工时发新实例 ID，移交问题历史，不继承前任分数。不要让多个写入者同时修改同一路径。

### 15.2 最小适配接口

- capabilities() 返回委派、跟进、消息回执、取消、计量范围、可选时钟等真实能力。没有则报告缺失。
- assign(spec)、follow_up(instance, message)、collect(handle)、stop(handle) 由支持的宿主实现。不可凭模板虚构 API。若唯一可行方式为主控调用原生工具，Python 只生成结构化载荷和校验返回数据。
- reduce(state, event) 为纯函数。相同事件序列应得到相同分数、交接状态与统计。选用标准库测试边界。
- 默认会话内记忆使用最少必要信息。明确授权跨任务记忆后才启用项目级存储，提供查看与清除入口。不得把真实日志提交到公开项目。跨会话没有状态时明确从零开始。


## 16. Token 显示细则

建议面板字段：执行者、输入、输出、总量、重试用量、训斥用量、是否已交接、统计来源。提供任务累计、轮次、已交接员工小计、每个完成任务平均用量。均值仅纳入计量完整且已完成的任务，显示分母，无样本为 N/A。实验的“每成功任务 Token”另按第 18 节计算。

| 输入模式 | 计算及测试预期 |
|---|---|
| 独立请求 A=120，B=60，重放 A | 180 |
| 同一流累计 20、45、60 | 最终 60，不得得到 125 |
| 父级总量 180 已覆盖 A 和 B | 只用父级作总计，员工供下钻 |
| 全局仅总计 180 | 总计 180，输入输出和员工 N/A |
| 缓存 40 已包含在输入 100，输出 20 | 120 |
| 已知 120，另一项未知 | 已知小计 120，整体 N/A |
| 单次请求同时含训斥、历史和纠错 | 无片段计量时训斥单列 N/A，不能把整次请求算作训斥 |
| 真实 0、未知、快照重置 | 区分 0 和 null。重置后核实流 ID，无从核实时标未知 |

只展示有来源的数据。Token 显示不改变调度或怒气。禁止金额、费用预警和自设消费中断。仅在真实测量支持时可以吐槽用量，不能把高用量当作犯错证据。

