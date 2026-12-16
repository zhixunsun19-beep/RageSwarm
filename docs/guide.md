# RageSwarm 使用指南 · [English](#rageswarm-user-guide)

## 安装与第一次使用

在终端获取完整仓库。安装脚本依赖仓库里的 Python 文件，请确保 Python 3.10+ 在 PATH 中。

```sh
git clone https://github.com/zhixunsun19-beep/RageSwarm.git
cd RageSwarm
```

下面以 Cursor 为例。先预览目标目录，确认后执行第二行。仅安装到 Codex 时改用 `-CodexOnly` 或 `--codex-only`。去掉客户端选项会同时安装到两个客户端。

**Windows · PowerShell 7+**

```powershell
pwsh -File .\install.ps1 -DryRun -CursorOnly
pwsh -File .\install.ps1 -CursorOnly
```

**macOS / Linux · Bash**

```bash
bash install.sh --dry-run --cursor-only
bash install.sh --cursor-only
```

在客户端新建会话，把下面任意一行发到对话框。参数放在任务描述前。

```text
$rageswarm --solo 先只列出这个项目的验收标准，别改文件。
$rageswarm --swarm --rage 3 --language zh 修复重复导出，安排独立复验，列出失败样例。
$rageswarm --solo --silent 修复以下 JSON，只返回合法 JSON。{"id":"001",}
```

## 谁在执行任务？

`--swarm` 请求宿主启动真实子智能体。宿主需要允许分派任务并收回结果，原实例返工还需要后续通信能力。无法收回结果时，主智能体自行执行和复核。只发出了任务、生成了纠错文案，都不能证明对方已收到消息。

| 选项 | 用法 |
| --- | --- |
| `--solo` | 强制单人执行，同时指定 `--swarm` 时优先。 |
| `--rage auto` 或 `--rage 0` 至 `5` | 自动调节或指定语气强度。 |
| `--language zh` | 用中文向执行者发送任务。默认英文发送、双语展示。 |
| `--silent` | 隐藏吐槽和进度，适合严格输出格式。 |
| `--tokens` / `--no-tokens` | 控制用量展示。宿主没有提供数据时标为 `N/A`。 |

运行中可以发送 `SHOW ME PROOF` 查看证据，`CALM DOWN` 降低语气强度，`STOP COOKING` 请求停止。未收到停止确认的执行者状态仍为未知。

## 如何确认交付的是验过的那一版

在仓库根目录运行。把示例路径换成本次运行的事件账本、交付声明和产物目录。若系统使用 `python3`，请替换命令中的 `python`。

```sh
python -m rageswarm.scripts.audit events.jsonl
python -m rageswarm.scripts.audit events.jsonl --verify-delivery --artifact-root ./output --claim claim.json
```

1. **账本审计**按事件重建状态。检查验收记录中的 `verified=true` 和证据引用。旧记录缺少验证时应重新验收，别批量补标。上游换版后，处于 `pending_recheck` 的任务不计入有效通过数。
2. **严格交付审计**还会核对声明中的任务版本和产物清单，读取实际文件并计算 SHA-256。即使测试曾经通过，交错版本或文件随后被改动也会导致失败。声明字段见[事件协议](../rageswarm/references/protocol.md)。

退出码 `0` 表示所选检查通过，`1` 表示未通过或证据不完整，`2` 表示参数或输入读取、解析出错。审计不会重新执行产品测试。

## 验证范围与本地开发

Cursor 短时实测覆盖了三人协作、原实例跟进和独立 QA。严格交付校验使用本地测试数据验证。真实跨实例交接和长时间连续运行仍待验证。

```sh
python -m unittest discover -s tests
python scripts/validate_skill.py
python dashboard/server.py
```

最后一条命令启动[本地看板](http://localhost:8765)，用于回放样例。分享前检查日志、路径和证据，私有复现输入请留在本机。

## 升级与卸载

安装位置为 `~/.cursor/skills/rageswarm` 和 `~/.codex/skills/rageswarm`。更新源码后重新运行安装命令。遇到未托管、已修改或不完整的目录时，先备份并移走冲突目录。两个客户端分别更新，第二个失败不会回滚第一个。

```powershell
pwsh -File .\uninstall.ps1 -DryRun -CursorOnly
pwsh -File .\uninstall.ps1 -CursorOnly
```

```bash
bash uninstall.sh --dry-run --cursor-only
bash uninstall.sh --cursor-only
```

升级和卸载会把旧目录保留在客户端根目录下的 `rageswarm-backup-*/previous`。恢复前请确认 `skills/rageswarm` 目标不存在。单独安装的 [`$xqc`](../xqc/SKILL.md) 不受影响。

[协作指令](../rageswarm/references/team.md) · [隐私说明](privacy.md) · [更新记录](../CHANGELOG.md) · [MIT 许可草案](../LICENSE)

本项目为非官方作品，与 xQc 无关联，也未获其背书。公开发布仍需项目所有者确认。

# RageSwarm user guide

## Install and run

Clone the full repository. The installers use Python files from the checkout and require Python 3.10+ on PATH.

```sh
git clone https://github.com/zhixunsun19-beep/RageSwarm.git
cd RageSwarm
```

The first command previews the Cursor installation. Check the target before running the second. For Codex alone use `-CodexOnly` or `--codex-only`. Omit the client selector to install for both.

**Windows · PowerShell 7+**

```powershell
pwsh -File .\install.ps1 -DryRun -CursorOnly
pwsh -File .\install.ps1 -CursorOnly
```

**macOS / Linux · Bash**

```bash
bash install.sh --dry-run --cursor-only
bash install.sh --cursor-only
```

Start a new chat in your client and send one of these prompts. Put options before the task.

```text
$rageswarm --solo Draft acceptance criteria for this project. Leave files untouched.
$rageswarm --swarm --rage 3 Fix duplicate exports. Assign an independent review and list failing cases.
$rageswarm --solo --silent Repair this JSON and return only valid JSON. {"id":"001",}
```

## Who actually does the work?

`--swarm` requests real workers from the host. It needs permission to assign tasks and collect results. Rework by the same worker also needs a follow-up channel. If collection is unavailable, the lead works solo and self-checks. Dispatch alone or a drafted correction cannot establish delivery.

| Option | Effect |
| --- | --- |
| `--solo` | Run with one executor. Takes precedence over `--swarm`. |
| `--rage auto` or `--rage 0` through `5` | Choose automatic or fixed tone intensity. |
| `--language zh` | Dispatch in Chinese. The default is English dispatch with bilingual display. |
| `--silent` | Hide commentary and progress for strict output formats. |
| `--tokens` / `--no-tokens` | Control usage display. Missing host metrics appear as `N/A`. |

During a run, send `SHOW ME PROOF` for evidence, `CALM DOWN` to soften the tone or `STOP COOKING` to request a stop. A worker's status remains unknown until it acknowledges the stop.

## Verify the reviewed revision

Run from the repository root. Substitute your ledger, delivery claim and output directory. Use `python3` if required by your system.

```sh
python -m rageswarm.scripts.audit events.jsonl
python -m rageswarm.scripts.audit events.jsonl --verify-delivery --artifact-root ./output --claim claim.json
```

1. **Ledger audit** rebuilds state from events. Check reviews for `verified=true` and evidence references. Re-review incomplete historical records instead of bulk-editing them. When upstream work changes, dependents marked `pending_recheck` stop counting as passed.
2. **Strict delivery audit** also checks claimed task revisions and artifact manifests, then computes SHA-256 from the actual files. A wrong revision or a later edit can fail delivery even after tests passed. See the [event protocol](../rageswarm/references/protocol.md) for claim fields.

Exit `0` means the selected checks passed. Exit `1` means a failed or incomplete audit. Exit `2` indicates an argument, input or parsing error. Audit does not rerun product tests.

## Validation and development

Short Cursor runs exercised three workers, same-worker follow-up and independent QA. Strict delivery checks were tested with local fixtures. Real worker handoff and sustained operation still need validation.

```sh
python -m unittest discover -s tests
python scripts/validate_skill.py
python dashboard/server.py
```

The last command starts the [local dashboard](http://localhost:8765) for sample replay. Review logs, paths and evidence before sharing. Keep private reproduction inputs local.

## Update and uninstall

Install targets are `~/.cursor/skills/rageswarm` and `~/.codex/skills/rageswarm`. Update the checkout and rerun the installer. Back up and move aside any unmanaged, modified or incomplete installation that blocks the update. Clients update separately. A failure on the second leaves the first updated.

```powershell
pwsh -File .\uninstall.ps1 -DryRun -CursorOnly
pwsh -File .\uninstall.ps1 -CursorOnly
```

```bash
bash uninstall.sh --dry-run --cursor-only
bash uninstall.sh --cursor-only
```

Updates and uninstalls retain the previous tree under `rageswarm-backup-*/previous` in the client root. Restore only when the destination `skills/rageswarm` is absent. The separate [`$xqc` skill](../xqc/SKILL.md) is untouched.

[Team commands](../rageswarm/references/team.md) · [Privacy](privacy.md) · [Changelog](../CHANGELOG.md) · [Draft MIT license](../LICENSE)

Unofficial project. No affiliation with or endorsement by xQc. Public release still requires owner confirmation.
