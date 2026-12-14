#!/usr/bin/env bash
# Install RageSwarm skill into ~/.codex/skills/rageswarm and ~/.cursor/skills/rageswarm
# COPY only. Refuses xqc* targets. Supports --dry-run.
set -euo pipefail

DRY_RUN=0
CODEX_ONLY=0
CURSOR_ONLY=0

usage() {
  echo "Usage: $0 [--dry-run] [--codex-only] [--cursor-only]"
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --dry-run|-n) DRY_RUN=1 ;;
    --codex-only) CODEX_ONLY=1 ;;
    --cursor-only) CURSOR_ONLY=1 ;;
    -h|--help) usage; exit 0 ;;
    *) echo "Unknown arg: $1"; usage; exit 2 ;;
  esac
  shift
done

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
[[ -n "${HOME:-}" ]] || { echo "HOME not set" >&2; exit 1; }
opts=()
if ((DRY_RUN)); then opts+=(--dry-run); fi
if ((CODEX_ONLY)); then opts+=(--codex-only); fi
if ((CURSOR_ONLY)); then opts+=(--cursor-only); fi
py=python3
command -v python3 >/dev/null || py=python
exec "$py" -I -B "$ROOT/scripts/manage_install.py" install "${opts[@]}"
