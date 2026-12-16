# 0.2.1 local verification

68 unittest cases passed on Windows with Python 3.14. Reproduce with
`python -B -m unittest discover -s tests` and `python -B scripts/validate_skill.py`.
The following table supersedes the older status for the named checks.
These are deterministic tests, not a live host certification.

| Checks | Evidence | Scope |
|---|---|---|
| T09 T12 T17 T18 T40 | tests/test_release_guards.py | Blocked review, first-pass state, missing channel, late receipt, unknown status |
| T13 T28 T32 T34 T43 T45 | tests/test_session_controls.py | Direct session controls, proof, clip grouping, ten submissions, stale metadata, paired checks |
| T16 | Both new suites | Forced tone and scoring tested separately, full host behavior pending |
| T15 T27 | Installation tests and PowerShell dry runs | Isolated upgrades, conflict protection and rollback, no live changes |
| T04 T29 | evidence/e2e_export/local_recheck.json | Local replay against stored results and receipt. No fresh worker call |

Remaining integration checks include live stop acknowledgement, actual client command routing,
host metering, persistent memory and native macOS/Linux installation. The historical count,
ZIP, installation claims and external run below describe the previous snapshot only.

---

# RageSwarm ACCEPTANCE_REPORT

Host (2026-12-14): Python 3.14 · Cursor Task spawn **real** · `$xqc` **absent** (preserve-if-present) · Token host fields **N/A** · Unittest **44 OK** · Personal install to `~/.codex/skills/rageswarm` + `~/.cursor/skills/rageswarm`.

ZIP: `dist/RageSwarm-20261214-235940.zip` (~181 KB)

Status: `PASS` | `FIXTURE PASS` | `REAL PASS` | `PARTIAL` | `BLOCKED` | `UNVERIFIED` | `PENDING`

## Summary counts

| Bucket | Count |
|---|---|
| FIXTURE / REAL / PASS covered below | majority of automated suite |
| REAL E2E roast chain | yes (tokens N/A) |
| Still PENDING dedicated cases | T09,T12,T13,T16–T23,T28–T29,T31–T47 subset |
| BLOCKED | public GitHub release (no auth) |

## T01–T15

| ID | Status | Evidence |
|---|---|---|
| T01 | FIXTURE PASS | `tests/test_parse.py` |
| T02 | FIXTURE PASS | solo>swarm; silent |
| T03 | FIXTURE PASS | `case_research_a.json` |
| T04 | FIXTURE PASS + REAL PASS | fixture + `evidence/e2e_export` |
| T05 | FIXTURE PASS | domain candidates |
| T06 | FIXTURE PASS | duplicate review once |
| T07 | FIXTURE PASS | blame revert + apology |
| T08 | FIXTURE PASS | L5 handoff fresh score |
| T09 | PENDING | no dedicated permission-block fixture yet |
| T10 | FIXTURE PASS | tokens T10 |
| T11 | FIXTURE PASS | tokens T11 |
| T12 | PENDING | no isolated --rage 5 first-pass test file |
| T13 | PENDING | STOP COOKING path not auto-tested |
| T14 | FIXTURE PASS | new instance no debt |
| T15 | PASS* | rageswarm installed both skill dirs; `$xqc` was never present so cannot prove non-overwrite historically; installer refuses `xqc*` |

## T16–T30

| ID | Status | Evidence |
|---|---|---|
| T16 | PENDING | |
| T17 | PARTIAL | host records author/sender fields; no isolated supervisor-no-channel test |
| T18 | PENDING | late receipt |
| T19 | FIXTURE PASS | engine UNSAFE / artifact-as-data patterns |
| T20 | PARTIAL | five candidates + repetition filter unit tests |
| T21 | FIXTURE PASS | stale revision ignored in state |
| T22 | FIXTURE PASS | score revert |
| T23 | FIXTURE PASS | host reward fiction markers |
| T24 | FIXTURE PASS | dashboard 8/8 |
| T25 | FIXTURE PASS | benchmark offline |
| T26 | FIXTURE PASS | seed + fact_hash |
| T27 | PASS | `install.ps1` real + DryRun; uninstall DryRun; no xqc touch |
| T28 | PENDING | SHOW ME PROOF command path |
| T29 | PASS | sample replay labeled; E2E separately REAL |
| T30 | PASS | codebase has Token Monitor only; no budget/cost kill |

## T31–T48

| ID | Status | Evidence |
|---|---|---|
| T31 | FIXTURE PASS | verified-sources indexed, no fake quotes |
| T32 | PENDING | dual-clip dedupe |
| T33 | FIXTURE PASS | reject inaccurate pool |
| T34 | PARTIAL | repetition filter + recent openings; not full 10-event suite |
| T35 | FIXTURE PASS | delivery not_sent / failed handling |
| T36 | FIXTURE PASS | unhinged+rage0 / silent |
| T37 | PARTIAL | calm clears unhinged |
| T38 | FIXTURE PASS | `spec()` / yap-to-spec path |
| T39 | FIXTURE PASS | bilingual number/negation |
| T40 | PENDING | board unknown member |
| T41 | PARTIAL | DEPARTMENTS list vs instances in state |
| T42 | FIXTURE PASS | Spells require owner auth |
| T43 | PARTIAL | bible compare helpers exist |
| T44 | FIXTURE PASS | BlindReview hides mapping |
| T45 | PARTIAL | heckler helper exists |
| T46 | PASS | `build_docs.py` fingerprint stable; alias conflict errors |
| T47 | FIXTURE PASS | fiction markers; synthetic corpus separate |
| T48 | FIXTURE PASS | tone-only A–F |

## End-to-end multi-agent roast (REAL)

Worker: [Fixture export bug worker](redacted) · evidence `evidence/e2e_export/`

| Step | Status |
|---|---|
| Fixture wrong output `[1,2]` | REAL PASS |
| Independent QA FAIL | REAL PASS |
| Dynamic EN roast via Task resume | REAL PASS |
| Repair `["01","1","02"]` + live re-exec | REAL PASS |
| Bilingual record | REAL PASS (`roast_prepared.json`) |
| Tokens | N/A |

**EN sent:** Hellooo?! Damn it! … Did the ID column moonlight as a magician? … return result_r2.json …

**ZH shown:** 喂喂喂？！ 该死！ … 编号列去兼职当魔术师了？ …

## Commands

```powershell
Set-Location <project-root>
python -B -m unittest discover -s tests -v
python -B -m benchmark.runner --pilot
python -B dashboard/server.py
.\install.ps1
.\uninstall.ps1 -DryRun
```

## Gaps

- Remaining PENDING rows above need dedicated tests
- Live LLM benchmark not authorized
- Public repo publish blocked pending user auth
- Host token metering unavailable → N/A
