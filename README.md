<!-- README_SYNC: source=README.md; updated=2026-12-16 -->
<div align="center">

[简体中文](README_CN.md) · **English**

<h1><a href="docs/assets/cover.png"><img src="docs/assets/logo.png" width="48" align="absmiddle" alt=""></a> RageSwarm</h1>

**Give your AI agents an angry boss.**

A skill for AI assistants with subagents. Assign work, challenge “fixed” with a test, and send failures back for another round.

[![Stars](https://img.shields.io/github/stars/zhixunsun19-beep/RageSwarm?style=flat-square&color=f5b301)](https://github.com/zhixunsun19-beep/RageSwarm/stargazers)
[![Skill](https://img.shields.io/badge/Agent_Skill-Multi--Agent-7354df?style=flat-square)](rageswarm/SKILL.md)
[![Experimental](https://img.shields.io/badge/0.2.3-experimental-e45735?style=flat-square)](CHANGELOG.md)

<img src="docs/assets/demo-en.gif" width="100%" alt="Animated example of QA catching a duplicate order and verifying the fix">

<sub>Illustrated example · Scripted dialogue, not a live recording · <a href="docs/assets/demo-zh.gif">中文 GIF</a></sub>

</div>

<details>
<summary>Read the conversation</summary>

> 🧑‍💻 **Dev A**　Fixed! The button turns gray after one click.
>
> 🔍 **QA B**　I simulated a slow connection. The browser sent the same order twice, and the store accepted both.
>
> 🔥 **Lead**　Great, the button works. Now tell the store I only wanted ONE laptop! Fix it and rerun that test.
>
> 🧑‍💻 **Dev A**　The store now recognizes a retry and returns the original order number.
>
> ✅ **QA B**　Retried the same purchase twice. One order. Made a separate purchase. Two orders total.

</details>

## Try it in your project

After installation, open a chat in a project with a checkout flow. Try this prompt or swap in your own bug.

```text
$rageswarm --swarm --rage 5 Fix duplicate orders on double-click. Use mock payments only.
```

Type **`SHOW ME PROOF`** to see the test results.

## Call the shots

| You say | What the lead does |
| --- | --- |
| `GIGA COOK` | Checks edge cases and runs a final test. |
| `WHO FUCKED UP` | Traces the failure. Ambiguous requirements get clarification without a penalty. |
| `LOCK IN` | Drops side quests and tackles the blocker. |
| `CALM DOWN` | Dials down the rant and keeps the record. |
| `FIRE HIM` | Confirms who to replace and hands over failed checks and attempted fixes. |

**Rage changes the delivery, not the verdict.** Choose `--rage 0` for calm review or `--rage 5` for full volume. Wrong call? The lead apologizes and restores the points. No double penalty for the same defect. Use `--silent` for results only.

## Installation and compatibility

**Codex and Cursor** have bundled installers.

Requires Python 3.10+. Pick one command. Omit the client selector to install for both.

```sh
git clone https://github.com/zhixunsun19-beep/RageSwarm.git
cd RageSwarm
```

| Platform | Cursor only | Codex only |
| --- | --- | --- |
| PowerShell 7+ | `pwsh -File .\install.ps1 -CursorOnly` | `pwsh -File .\install.ps1 -CodexOnly` |
| macOS / Linux | `bash install.sh --cursor-only` | `bash install.sh --codex-only` |

Start a new chat after installation.

**Other AI assistants** can try loading the entire `rageswarm/` directory through their skill loader. A swarm needs permission to delegate tasks and collect results. Rework requires a way to message the same subagent again. Compatibility with other hosts remains unverified. Use `--solo` for self-review when delegation is unavailable.

[Full guide](docs/guide.md) · [All commands](rageswarm/references/team.md) · [Privacy](docs/privacy.md) · [Draft MIT license](LICENSE) · [Share feedback](https://github.com/zhixunsun19-beep/RageSwarm/issues)
