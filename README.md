# RageSwarm

**English** · [简体中文](README_CN.md) · Codex / Cursor · Python 3.10+ · Experimental

> Stop yelling at your AI. Let another AI do it for you.

RageSwarm is a skill for coordinating AI workers. Give it a goal and the lead agent defines acceptance checks, assigns work, reviews results and sends reproducible failures back to the original worker. You can trace **who delivered which revision, what passed review and whether the files changed afterward**.

Suppose a CSV exporter turns order ID `001` into `1`. What would it take to trust the next “fixed” message?

```text
$rageswarm --swarm Fix CSV export. Keep IDs 001 and 1 distinct, add a regression test and verify independently.
```

| Step | Example |
| --- | --- |
| Define C1 | Read the export as text. The two IDs must be `001` and `1`, in order. |
| Assign | A edits the exporter, B prepares edge cases, C checks the output independently. |
| Return v1 | C finds two copies of `1`. A receives the input, actual result and expected result. |
| Review v2 | Run C1 on the same input. Recheck dependent work that relied on v1. |
| Deliver | Record the accepted revision. Strict audit checks the files on disk. |

**Example correction** — “Where did the two zeros go? Row one went in as `001` and came back as `1`. Check for numeric conversion before export, preserve the string and rerun C1 on both rows.”

This walkthrough is illustrative. Turning `--rage` up to 5 changes the tone. Acceptance criteria and scoring stay the same. Ambiguous requirements call for clarification, and the same defect is penalized only once.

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
2. **Strict delivery audit** also checks claimed task revisions and artifact manifests, then computes SHA-256 from the actual files. A wrong revision or a later edit can fail delivery even after tests passed. See the [event protocol](rageswarm/references/protocol.md) for claim fields.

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

Updates and uninstalls retain the previous tree under `rageswarm-backup-*/previous` in the client root. Restore only when the destination `skills/rageswarm` is absent. The separate [`$xqc` skill](xqc/SKILL.md) is untouched.

[Team commands](rageswarm/references/team.md) · [Privacy](docs/privacy.md) · [Changelog](CHANGELOG.md) · [Draft MIT license](LICENSE)

Unofficial project. No affiliation with or endorsement by xQc. Public release still requires owner confirmation.
