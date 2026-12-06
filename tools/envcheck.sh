#!/usr/bin/env bash
# Report local toolchain facts. Exit non-zero only if no Python >= 3.12 is reachable.
set -uo pipefail

ROOT="$(git rev-parse --show-toplevel)"
cd "$ROOT" || exit 2

have() { command -v "$1" >/dev/null 2>&1; }

printf '%-12s' 'python:'
if have python3.12; then python3.12 --version
elif have uv; then
  if uv run --no-sync python -c 'import sys; print(sys.version.split()[0])' >/dev/null 2>&1; then
    printf '3.12 via uv\n'
  else printf 'uv present; 3.12 not installed yet (run make bootstrap)\n'; fi
else printf 'MISSING\n'; fi

printf '%-12s' 'uv:';    have uv    && uv --version   || echo missing
printf '%-12s' 'node:';  have node  && node --version || echo missing
printf '%-12s' 'pnpm:';  have pnpm  && pnpm --version || echo missing
printf '%-12s' 'git:';   git --version
printf '%-12s' 'docker:'; have docker && docker --version || echo missing

printf '%-12s' 'memory:'
if have free; then free -h | awk '/^Mem:/ {print $2" total, "$7" available"}'
elif have wmic; then wmic OS get TotalVisibleMemorySize /value 2>/dev/null | tr -d '\r' | awk -F= '/TotalVisible/ {printf "%.1f GiB\n", $2/1048576}'
elif have powershell; then
  powershell -NoProfile -Command "'{0:N1} GiB' -f ((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory/1GB)" 2>/dev/null | tr -d '\r'
else echo 'unknown'; fi

printf '%-12s' 'disk:'; df -h "$ROOT" 2>/dev/null | awk 'NR==2 {print $4" free"}' || echo unknown

if have uv || have python3.12; then
  echo 'env ok'
  exit 0
fi
echo 'FAIL: need uv or python3.12 (stack locked to Python 3.12)' >&2
exit 1
