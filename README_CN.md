<!-- README_SYNC: source=README.md; updated=2026-12-16 -->
<div align="center">

**简体中文** · [English](README.md)

<h1><a href="docs/assets/cover.png"><img src="docs/assets/logo.png" width="48" align="absmiddle" alt=""></a> RageSwarm</h1>

**给你的 AI 员工配一个暴躁老板。**

适用于支持子智能体的 AI 助手。主管派活，质检复测，谁说「修好了」谁就得拿出证据。

[![Stars](https://img.shields.io/github/stars/zhixunsun19-beep/RageSwarm?style=flat-square&color=f5b301)](https://github.com/zhixunsun19-beep/RageSwarm/stargazers)
[![Skill](https://img.shields.io/badge/Agent_Skill-Multi--Agent-7354df?style=flat-square)](rageswarm/SKILL.md)
[![Experimental](https://img.shields.io/badge/0.2.3-experimental-e45735?style=flat-square)](CHANGELOG.md)

<img src="docs/assets/demo-zh.gif" width="100%" alt="动画示例，质检发现重复下单，主管要求返工，复测通过">

<sub>玩法动画 · 示例对话，非实机录屏 · <a href="docs/assets/demo-en.gif">English GIF</a></sub>

</div>

<details>
<summary>展开查看文字版对话</summary>

> 🧑‍💻 **开发 A**　修好了！点一次结账，按钮就变灰，不能再点了。
>
> 🔍 **质检 B**　我模拟了网络卡顿。浏览器把同一笔订单发了两遍，商店两次都接了。
>
> 🔥 **主管**　按钮是听话了，可我只想买一台电脑啊！让商店也能认出重复订单，改完再测！
>
> 🧑‍💻 **开发 A**　改好了。现在同一笔订单再发过来，商店会返回原来的订单号。
>
> ✅ **质检 B**　同一笔购买重试两次，只有一单。再单独买一次，才有第二单。

</details>

## 在你的项目里试试

安装后，打开带结账功能的项目，在对话框里试试这条指令。也可以把任务换成你遇到的问题。

```text
$rageswarm --swarm --rage 5 --language zh 修复重复下单的问题，只用模拟支付测试。
```

想看测试结果？直接发 **`SHOW ME PROOF`**。

## 怎么带队

| 你说 | 主管怎么做 |
| --- | --- |
| `GIGA COOK` | 加测边界情况，最后再实跑一遍。 |
| `WHO FUCKED UP` | 翻记录找出错环节。需求没说清，先澄清，不扣分。 |
| `LOCK IN` | 别加戏，先解决当前卡点。 |
| `CALM DOWN` | 让主管消消气，错误记录照留。 |
| `FIRE HIM` | 确认换谁，把失败证据和试过的办法交给接手者。 |

**怒气值只管语气。** `--rage 0` 冷静复核，`--rage 5` 火力全开。判错了？主管得道歉、退分。同一缺陷不会反复扣分。只想看结果就用 `--silent`。

## 安装与兼容性

**Codex 和 Cursor** 有现成的安装脚本。

需要 Python 3.10+。选一条安装命令。去掉客户端选项可同时安装到两个个人技能目录。

```sh
git clone https://github.com/zhixunsun19-beep/RageSwarm.git
cd RageSwarm
```

| 系统 | 仅 Cursor | 仅 Codex |
| --- | --- | --- |
| PowerShell 7+ | `pwsh -File .\install.ps1 -CursorOnly` | `pwsh -File .\install.ps1 -CodexOnly` |
| macOS / Linux | `bash install.sh --cursor-only` | `bash install.sh --codex-only` |

安装后新开会话即可试用。

**其他 AI 助手** 可按各自的 Skill 加载方式导入完整的 `rageswarm/` 目录。组队需要宿主允许分派任务并收回结果。让原员工返工还需要能向同一个子智能体继续发消息。其他宿主的兼容性尚待验证，无法组队时可用 `--solo` 自检。

[完整指南](docs/guide.md) · [全部口令](rageswarm/references/team.md) · [隐私](docs/privacy.md) · [MIT 许可草案](LICENSE) · [反馈玩法](https://github.com/zhixunsun19-beep/RageSwarm/issues)
