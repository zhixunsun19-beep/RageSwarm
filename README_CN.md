# RageSwarm

## 0.2.1 本地候选版

请使用完整源码包，需 Python 3.10+。安装和卸载入口均依赖 scripts/manage_install.py。
更新前先预检所有目标。遇到未托管目录、清单损坏或本地改动时停止，请先备份并移出冲突目录。
更新与卸载将原目录保留到对应客户端根目录下的 rageswarm-backup-*/previous。
恢复前确认 skills/rageswarm 位置为空。两个客户端分别替换，第二个失败不会撤销第一个。
旧日志中缺少 verified=true 的通过事件需要重新核验，禁止批量补写。详见 ACCEPTANCE_REPORT.md。


**别再对着 AI 吼了。让另一个 AI 替你吼。**

RageSwarm 是可安装的 AI 管理 Skill：把目标变成可验收项，在宿主支持时真实派工，独立复验，并发送有证据的双语纠错（默认英文派发、中文展示）。

> **非官方。** 与 xQc 无隶属、无代言、不冒充。直播文化仅作灵感，见 [docs/research-index.md](docs/research-index.md)。

> **许可证。** [LICENSE](LICENSE) 为 MIT **草案**。**公开发布仍需项目所有者明确确认**——本仓库只是本地发布候选，不等于已授权上传。

## 快速开始

```text
$rageswarm --swarm 核查这份研究综述，逐条核对引文和结论
$rageswarm --rage 5 --bilingual 修复导出丢失前导零的问题并补回归测试
$rageswarm --solo --silent 仅返回纠正后的 JSON
```

安装（仅个人 Skill 目录；绝不触碰 `$xqc`）：

```powershell
# Windows（PowerShell 7+）
pwsh -File .\install.ps1 -DryRun
pwsh -File .\install.ps1
```

```bash
# macOS / Linux
./install.sh --dry-run
./install.sh
```

卸载：

```powershell
pwsh -File .\uninstall.ps1 -DryRun
pwsh -File .\uninstall.ps1
```

```bash
bash uninstall.sh --dry-run
bash uninstall.sh
```

默认安装目标：

| 宿主 | 路径 |
|---|---|
| Codex | `~/.codex/skills/rageswarm` |
| Cursor | `~/.cursor/skills/rageswarm` |

安装器会**拒绝**叶名匹配 `xqc*` 的目标，做冲突检查，支持 `-DryRun` / `--dry-run`，并且只从本项目树**复制**。

## 参数

| 选项 | 语义 |
|---|---|
| `--rage auto` 或 `0..5` | 表演强度，默认自动。`5` 不自动开除，不改事实 |
| `--unhinged` | 允许范围内的最高戏剧强度（须显式开启） |
| `--swarm` | 请求并行（宿主工具可用时才真实分工） |
| `--solo` | 强制单执行者，优先于 `--swarm` |
| `--language en\|zh` | 训斥派发语言，默认 `en` |
| `--bilingual` | 展示原文与译文（默认开启） |
| `--show-rage` / `--silent` | 完整展示 / 隐去表演与非必要进度；silent 优先 |
| `--tokens` / `--no-tokens` | Token Monitor；不可读时标 `N/A` |

活动任务中的直接口令（仅用户直发）：`COOK`、`SWARM`、`LOCK IN`、`WHO FUCKED UP`、`SHOW ME PROOF`、`FIRE HIM`、`CALM DOWN`、`STOP COOKING`，以及 Skill 参考中的大会/部门口令。

## 宿主能力矩阵（本机 / 项目现状）

| 能力 | 状态 |
|---|---|
| Python 3 标准库脚本 | 可用 |
| Cursor Task / 本地子代理 | 可真实 spawn；训斥端到端 **未验证** |
| 原生消息回执 | 视宿主而定；适配器只记录实际投递状态 |
| Token 计量 API | 优先宿主字段，否则 `N/A` |
| Codex Skill 安装 | 安装器复制支持 |
| Claude Code 包 | 仅 `build_docs.py` **生成文档** |
| 本机 `$xqc` Skill | 若存在则保留；安装器拒绝 `xqc*` 路径 |
| 预算 / 美元限额 | **已删除** — 仅 Token Monitor |

详情：[docs/compatibility.md](docs/compatibility.md)、[adapters/capabilities.md](adapters/capabilities.md)。

## 有什么 / 没有什么

- **Token Monitor**：有计量就显示。没有 Budget Manager、美元阈值、因 Token 停工。
- **不虚构员工**：没有委派工具时单人自查，反馈标为 `not_sent`。
- **隐私**：默认会话记忆；成果里不塞私密日志。见 [docs/privacy.md](docs/privacy.md)。

## 文档与构建

| 文档 | 主题 |
|---|---|
| [docs/architecture.md](docs/architecture.md) | 组件与数据流 |
| [docs/protocol-summary.md](docs/protocol-summary.md) | 事件与宿主接口 |
| [docs/privacy.md](docs/privacy.md) | 脱敏与持久化 |
| [docs/compatibility.md](docs/compatibility.md) | 宿主 / 平台矩阵 |
| [docs/research-index.md](docs/research-index.md) | 第 21 章：已索引未核实 |

```text
python scripts/build_docs.py
```

只写入 `dist/`（`codex/`、`cursor/`、`claude/`、`SPELLBOOK.md`）。**不覆盖**用户的 `AGENTS.md` 或已安装 Skill。模块别名重复会使构建失败。

```text
python scripts/validate_skill.py
```

## 卸载与更新

- 更新 = 再跑安装器（冲突检查通过后用项目内 `rageswarm/` 覆盖个人 Skill 目录）。
- 卸载只删除 `.../skills/rageswarm` 受管清单；从不删除 `xqc` 等兄弟 Skill。
- 请先 `-DryRun`。

## 贡献与实验

优先离线测试。未经授权不要自动购买 API 或公开发布。里程碑见 [TASKS.md](TASKS.md)、[CHANGELOG.md](CHANGELOG.md)。

## 截图

此处不声称已有真实多智能体截图。夹具或样例回放截图必须明确标注（见 T29）。
