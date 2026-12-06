#!/usr/bin/env bash
set -euo pipefail

ROOT="$(git rev-parse --show-toplevel)"
REMOTE="${ROADSTER_REMOTE:-origin}"
WORKTREE_ROOT="${ROADSTER_WORKTREE_ROOT:-${ROOT}/../wt}"
COMMS_WT="${ROADSTER_COMMS_WORKTREE:-${ROOT}/../comms}"

fail() { printf 'ERROR: %s\n' "$*" >&2; exit 2; }

phase_id() {
  local phase
  phase="$(git -C "$COMMS_WT" show comms:orchestration/progress.md 2>/dev/null \
    | sed -n 's/^- Phase: \(P[0-9][0-9]*\).*/\1/p' | head -1)"
  [[ "$phase" =~ ^P[0-9]+$ ]] || fail 'No active phase in orchestration/progress.md'
  printf '%s' "$phase"
}

start_worktree() {
  [[ $# -eq 2 ]] || fail 'Usage: wt.sh start <lane> <slug>'
  local lane slug phase branch path
  lane="$1"; slug="$(tr '[:upper:]' '[:lower:]' <<<"$2" | sed -E 's/[^a-z0-9]+/-/g; s/^-|-$//g')"
  [[ "$lane" =~ ^L[0-9][A-Z]$ ]] || fail 'Lane ID must look like L1A'
  [[ -n "$slug" ]] || fail 'Slug must contain letters or numbers'
  phase="$(phase_id)"; branch="${phase,,}/${lane}-${slug}"; path="${WORKTREE_ROOT}/${lane}"
  git fetch "$REMOTE" main -q
  mkdir -p "$WORKTREE_ROOT"
  [[ ! -e "$path" ]] || fail "Worktree path already exists: $path"
  git worktree add --track -b "$branch" "$path" "${REMOTE}/main"
  if command -v uv >/dev/null 2>&1 && [[ -f "$path/pyproject.toml" ]]; then
    (cd "$path" && uv sync)
  fi
  if command -v pnpm >/dev/null 2>&1 && [[ -f "$path/package.json" ]]; then
    (cd "$path" && pnpm install --frozen-lockfile)
  fi
  printf 'WORKTREE %s\nBRANCH %s\n' "$path" "$branch"
}

sync_worktree() {
  local branch
  branch="$(git branch --show-current)"
  [[ "$branch" =~ ^p[0-9]+/L[0-9][A-Z]-.+ ]] || fail 'Run sync from a worker branch'
  git fetch "$REMOTE" main -q
  git rebase "${REMOTE}/main"
}

case "${1:-}" in
  start) shift; start_worktree "$@";;
  sync) sync_worktree;;
  *) fail 'Commands: start <lane> <slug>, sync';;
esac
