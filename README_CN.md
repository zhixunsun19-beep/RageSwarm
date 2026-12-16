# RageSwarm

[English](README.md) · **简体中文** · Codex / Cursor · Python 3.10+ · 实验版

> 别再对着 AI 发火了。让另一个 AI 去。

RageSwarm 是一个管理 AI 协作的 Skill。你给出目标，主智能体写下验收条件、分派任务、检查结果，再把能复现的问题发回原执行者。最后，你可以查到**谁交了哪一版、谁验过、交付文件有没有再被改动**。

假设导出工具把订单号 `001` 写成了 `1`。一句“已修复”还缺哪一步？

```text
$rageswarm --swarm --language zh 修复 CSV 导出。订单号 001 和 1 必须保持不同，补回归测试并独立复验。
```

| 步骤 | 这个例子里会发生什么 |
| --- | --- |
| 约定标准 | 先写好 C1，导出后按文本读回，两行订单号必须分别为 `001` 和 `1`。 |
| 分工 | A 改导出器，B 准备边界数据，C 独立验收。 |
| 退回 v1 | C 读到了两个 `1`。反馈给 A 的消息附上输入、实际值和预期值。 |
| 复验 v2 | 用同一份数据重跑 C1。依赖旧版的验收结果也要复查。 |
| 交付 | 记录通过验收的版本。严格审计再核对磁盘上的文件。 |

**纠错消息示例**　“第一行的两个零去哪了？输入 `001`，读回 `1`。请检查导出前的数字转换，保留原字符串，再用这两行数据跑一次 C1。”

这是使用示例。把 `--rage` 调到 5 可以让措辞更激烈，验收条件和扣分规则保持不变。需求有歧义时先澄清，同一缺陷不会重复扣分。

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
2. **严格交付审计**还会核对声明中的任务版本和产物清单，读取实际文件并计算 SHA-256。即使测试曾经通过，交错版本或文件随后被改动也会导致失败。声明字段见[事件协议](rageswarm/references/protocol.md)。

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

升级和卸载会把旧目录保留在客户端根目录下的 `rageswarm-backup-*/previous`。恢复前请确认 `skills/rageswarm` 目标不存在。单独安装的 [`$xqc`](xqc/SKILL.md) 不受影响。

[协作指令](rageswarm/references/team.md) · [隐私说明](docs/privacy.md) · [更新记录](CHANGELOG.md) · [MIT 许可草案](LICENSE)

本项目为非官方作品，与 xQc 无关联，也未获其背书。公开发布仍需项目所有者确认。
