# RageSwarm

## 0.2.1 update

Use the complete source archive with Python 3.10+ on PATH (python on Windows, python3 or python on Unix).
Both shell and PowerShell wrappers require scripts/manage_install.py. Dry runs preflight both targets.
Unmanaged, altered or incomplete installations block updates. Back up and move conflicting directories
out of skills manually if necessary. Upgrade and uninstall retain previous trees under the client root
in rageswarm-backup-*/previous. Restore only to a vacant skills/rageswarm directory.
Replacement is per client. A failure on the second client does not undo the first.
Archived pass events missing verified=true require fresh review. Never mass-fill old logs.


**Stop yelling at your AI. Let another AI do it for you.**

RageSwarm is an installable AI management skill: turn a goal into acceptance checks, dispatch real workers when the host allows, independently verify results, and send evidence-based bilingual corrections (English dispatch, Chinese display by default).

> **Unofficial.** Not affiliated with, endorsed by, or impersonating xQc. Livestream culture is inspiration only. See [docs/research-index.md](docs/research-index.md).

> **License.** MIT draft in [LICENSE](LICENSE). **Public release still needs explicit owner confirmation** — this repo is a local packaging candidate, not an authorized publish.

## Quick start

```text
$rageswarm --swarm check this research summary against primary sources
$rageswarm --rage 5 --bilingual fix leading-zero loss on export and add regressions
$rageswarm --solo --silent return corrected JSON only
```

Install (personal skill dirs only; never touches `$xqc`):

```powershell
# Windows (PowerShell 7+)
pwsh -File .\install.ps1 -DryRun
pwsh -File .\install.ps1
```

```bash
# macOS / Linux
./install.sh --dry-run
./install.sh
```

Uninstall:

```powershell
pwsh -File .\uninstall.ps1 -DryRun
pwsh -File .\uninstall.ps1
```

```bash
bash uninstall.sh --dry-run
bash uninstall.sh
```

Default install targets:

| Host | Path |
|---|---|
| Codex | `~/.codex/skills/rageswarm` |
| Cursor | `~/.cursor/skills/rageswarm` |

Installers **refuse** any target whose leaf name matches `xqc*`, run conflict checks, support `-DryRun` / `--dry-run`, and only **copy** from this project tree.

## Flags

| Flag | Meaning |
|---|---|
| `--rage auto` or `0..5` | Performance intensity. Default auto. `5` does not auto-fire anyone or change facts. |
| `--unhinged` | Max drama within rules (explicit only). |
| `--swarm` | Request parallel work when host tools allow. |
| `--solo` | Force single executor; overrides `--swarm`. |
| `--language en\|zh` | Roast language for dispatch. Default `en`. |
| `--bilingual` | Show original + translation (default on). |
| `--show-rage` / `--silent` | Full display vs hide entertainment/progress. Silent wins. |
| `--tokens` / `--no-tokens` | Token Monitor display. Missing meters → `N/A`. |

Active-run voice commands (user-direct only): `COOK`, `SWARM`, `LOCK IN`, `WHO FUCKED UP`, `SHOW ME PROOF`, `FIRE HIM`, `CALM DOWN`, `STOP COOKING`, plus board/department spells in the skill references.

## Host matrix (this machine / project status)

| Capability | Status |
|---|---|
| Python 3 stdlib scripts | Available |
| Cursor Task / local subagents | Available for real spawn; roast E2E **unverified** |
| Native message receipts | Host-dependent; adapters record actual delivery |
| Token metering API | Prefer host fields; else `N/A` |
| Codex skill install | Supported via installer (copy) |
| Claude Code pack | **Generated docs only** via `build_docs.py` |
| Local `$xqc` skill | Preserve-if-present; installers refuse `xqc*` paths |
| Budget / dollar caps | **Removed** — Token Monitor only |

Honest detail: [docs/compatibility.md](docs/compatibility.md), [adapters/capabilities.md](adapters/capabilities.md).

## What you get / what you do not

- **Token Monitor** — show usage when the host provides it. No Budget Manager, no dollar thresholds, no stop-on-token.
- **No fabricated staff** — without delegation tools, run solo with self-check and mark feedback `not_sent`.
- **Privacy** — session-default memory; no shipping private logs in deliverables. See [docs/privacy.md](docs/privacy.md).

## Docs & build

| Doc | Topic |
|---|---|
| [docs/architecture.md](docs/architecture.md) | Components and data flow |
| [docs/protocol-summary.md](docs/protocol-summary.md) | Events and host interface |
| [docs/privacy.md](docs/privacy.md) | Redaction and persistence |
| [docs/compatibility.md](docs/compatibility.md) | Host / platform matrix |
| [docs/research-index.md](docs/research-index.md) | Ch.21 indexed-not-verified sources |

```text
python scripts/build_docs.py
```

Writes under `dist/` only (`codex/`, `cursor/`, `claude/`, `SPELLBOOK.md`). **Does not overwrite** user `AGENTS.md` or live skill installs. Duplicate module aliases fail the build.

Validate skill tree:

```text
python scripts/validate_skill.py
```

## Uninstall / update

- Update = re-run installer (copies project `rageswarm/` over the personal skill dir after conflict checks).
- Uninstall removes only `.../skills/rageswarm` managed inventories; never deletes sibling skills such as `xqc`.
- Always prefer `-DryRun` first.

## Contributing / experiments

Offline tests are preferred. Do not auto-purchase APIs or publish without authorization. Benchmark and dashboard milestones are tracked in [TASKS.md](TASKS.md) and [CHANGELOG.md](CHANGELOG.md).

## Screenshots

No live multi-agent screenshot is claimed here. Fixture or sample-replay UI shots must be labeled as such (see T29).

## 已有的 $xqc 技能

仓库同时保留 **`$xqc` Codex Skill**。它用简短的直播式吐槽汇报进度，指导任务分工、检查和返工。

## 使用

将 [xqc](xqc/) 目录放入宿主支持的技能目录，加载后调用。

```text
$xqc --solo 检查这段代码并给出能复现问题的用例
$xqc --rage 4 --swarm 修复导出重复行并补测试
```

- `--rage 1` 到 `--rage 5` 控制语气，默认 3。
- `--swarm` 请求并行处理，依赖宿主的实际能力与授权。条件不足时自行分步复核。
- `--solo` 强制单人执行，优先于并行请求。

同一问题连续两次修复无进展时，整理证据与已试方案，换方法或在允许时换执行者。最终复验原始要求。

[查看完整技能指令](xqc/SKILL.md) · [界面配置](xqc/agents/openai.yaml)
