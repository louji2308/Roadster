#!/usr/bin/env bash
set -euo pipefail

ROOT="$(git rev-parse --show-toplevel)"
REMOTE="${ROADSTER_REMOTE:-origin}"
COMMS_WT="${ROADSTER_COMMS_WORKTREE:-${ROOT}/../comms}"

fail() { printf 'ERROR: %s\n' "$*" >&2; exit 2; }

ist_stamp() {
  if [[ "$(TZ=Asia/Kolkata date +%z)" == +0530 ]]; then
    TZ=Asia/Kolkata date '+%Y-%m-%d %H:%M IST'
  else
    date -u -d "@$(( $(date +%s) + 19800 ))" '+%Y-%m-%d %H:%M IST'
  fi
}

current_phase() {
  local phase
  ensure_comms
  phase="$(git -C "$COMMS_WT" show comms:orchestration/progress.md 2>/dev/null \
    | sed -n 's/^- Phase: \(P[0-9][0-9]*\).*/\1/p' | head -1)"
  [[ "$phase" =~ ^P[0-9]+$ ]] || fail 'No active phase in orchestration/progress.md'
  printf '%s' "$phase"
}

current_lane() {
  local branch
  branch="$(git branch --show-current)"
  if [[ "$branch" =~ ^p([0-9]+)/([A-Z][0-9][A-Z])-.+ ]]; then
    printf '%s' "${BASH_REMATCH[2]}"
  elif [[ "$branch" =~ ^p([0-9]+)/([A-Z][0-9A-Z]+)-.+ ]]; then
    printf '%s' "${BASH_REMATCH[2]}"
  else
    printf 'O'
  fi
}

ensure_comms() {
  if [[ "$(git branch --show-current)" == comms ]]; then
    COMMS_WT="$ROOT"
    return
  fi
  if [[ -z "${ROADSTER_COMMS_WORKTREE:-}" ]]; then
    local existing
    existing="$(git worktree list --porcelain | awk '/^worktree /{p=substr($0,10)} /^branch refs\/heads\/comms$/{print p; exit}')"
    if [[ -n "$existing" ]]; then COMMS_WT="$existing"; return; fi
  fi
  if [[ -d "$COMMS_WT/.git" || -f "$COMMS_WT/.git" ]]; then return; fi
  if [[ -e "$COMMS_WT" ]]; then fail "Comms path exists but is not a Git worktree: $COMMS_WT"; fi
  mkdir -p "$(dirname "$COMMS_WT")"
  if git show-ref --verify --quiet "refs/heads/comms"; then
    git worktree add "$COMMS_WT" comms >/dev/null
  elif git ls-remote --exit-code --heads "$REMOTE" comms >/dev/null 2>&1; then
    git worktree add --track -b comms "$COMMS_WT" "$REMOTE/comms" >/dev/null
  else
    git worktree add -b comms "$COMMS_WT" main >/dev/null
  fi
}

sync_comms() {
  ensure_comms
  git -C "$COMMS_WT" fetch "$REMOTE" -q
  local stashed=0
  if ! git -C "$COMMS_WT" diff --quiet; then
    git -C "$COMMS_WT" stash push -q -m roadster-autostash && stashed=1
  fi
  if git -C "$COMMS_WT" show-ref --verify --quiet "refs/remotes/${REMOTE}/comms"; then
    git -C "$COMMS_WT" pull --rebase "$REMOTE" comms -q
  fi
  if (( stashed )); then git -C "$COMMS_WT" stash pop -q; fi
}

save_comms() {
  local message="$1"; shift
  git -C "$COMMS_WT" add -- "$@"
  if git -C "$COMMS_WT" diff --cached --quiet; then return; fi
  git -C "$COMMS_WT" commit -m "$message" >/dev/null
  git -C "$COMMS_WT" push "$REMOTE" comms >/dev/null
}

status_cmd() {
  git fetch --all -q
  ensure_comms
  printf '%s\n' '--- DASHBOARD ---'
  git -C "$COMMS_WT" show comms:orchestration/progress.md | sed -n '1,20p'
  printf '%s\n' '--- MY TODO ---'
  local lane todo
  lane="$(current_lane)"
  todo="orchestration/todo/${lane}.todo.md"
  if [[ "$lane" != O ]] && git -C "$COMMS_WT" cat-file -e "comms:$todo" 2>/dev/null; then
    git -C "$COMMS_WT" show "comms:$todo"
  else
    printf 'No lane todo for %s.\n' "$lane"
  fi
  printf '%s\n' '--- LAST LOG LINES ---'
  git -C "$COMMS_WT" show comms:orchestration/progress.md | tail -15
  printf '%s\n' '--- UNREAD CHANNEL ---'
  local phase channel
  phase="$(current_phase)"
  channel="orchestration/channel/${phase}.md"
  if git -C "$COMMS_WT" cat-file -e "comms:$channel" 2>/dev/null; then
    git -C "$COMMS_WT" show "comms:$channel" | tail -30
  else
    printf 'No channel messages.\n'
  fi
}

plan_cmd() {
  local lane
  lane=''
  if [[ $# -eq 2 && "$1" == --lane ]]; then lane="$2"; fi
  git fetch "$REMOTE" main -q
  local phase path
  phase="$(current_phase)"
  path="orchestration/plans/${phase}.plan.md"
  if [[ -n "$lane" ]]; then
    git show "${REMOTE}/main:${path}" | awk -v lane="$lane" '
      index($0, "| " lane " |") { print; found=1 }
      /^## Worker decides/ { section=1 }
      section { print }
      END { if (!found) exit 1 }
    ' || fail "Lane $lane is not in $path"
  else
    git show "${REMOTE}/main:${path}"
  fi
}

register_cmd() {
  [[ $# -eq 2 ]] || fail 'Usage: register <tier 1|2|3> <platform>'
  [[ "$1" =~ ^[123]$ ]] || fail 'Tier must be 1, 2, or 3'
  [[ "$2" != *$'\n'* ]] || fail 'Platform must be one line'
  sync_comms
  local identity stamp
  identity="${ROADSTER_WORKER_ID:-$(git config user.name || printf 'unknown')}"
  stamp="$(ist_stamp)"
  printf '| %s | W | T%s | %s | unclaimed | %s |\n' "$identity" "$1" "$2" "$stamp" \
    >> "$COMMS_WT/orchestration/roster.md"
  save_comms "$(current_phase)/O: chore(roster): register worker" orchestration/roster.md
}

claim_cmd() {
  local phase plan base lane tier claim_ref identity worker_tier
  phase="$(current_phase)"
  identity="${ROADSTER_WORKER_ID:-$(git config user.name || printf unknown)}"
  worker_tier="$(git -C "$COMMS_WT" show comms:orchestration/roster.md \
    | awk -F'|' -v who="$identity" '$2 == " " who " " && $3 ~ /W/ {gsub(/[[:space:]]/, "", $4); print substr($4,2)}' \
    | tail -1)"
  [[ "$worker_tier" =~ ^[123]$ ]] || fail 'Register a worker tier before claiming'
  git fetch "$REMOTE" main -q
  plan="$(git show "${REMOTE}/main:orchestration/plans/${phase}.plan.md")"
  base="$(git rev-parse "${REMOTE}/main")"
  while IFS='|' read -r _ lane _ tier _; do
    lane="$(xargs <<<"$lane")"; tier="$(xargs <<<"$tier")"
    [[ "$lane" =~ ^L[0-9][A-Z]$ && "$tier" =~ ^T[123]$ ]] || continue
    (( ${tier#T} >= worker_tier )) || continue
    claim_ref="claim/${phase}-${lane}"
    if git ls-remote --exit-code --heads "$REMOTE" "refs/heads/${claim_ref}" >/dev/null 2>&1; then continue; fi
    if git push --force-with-lease="refs/heads/${claim_ref}:0000000000000000000000000000000000000000" \
      "$REMOTE" "${base}:refs/heads/${claim_ref}" >/dev/null 2>&1; then
      printf 'LANE %s\n' "$lane"
      return
    fi
  done < <(grep -E '^\| L[0-9][A-Z] \|' <<<"$plan")
  printf '%s\n' 'NO WORK — STOP'
}

todo_init() {
  local lane phase file
  lane="$(current_lane)"; phase="$(current_phase)"
  [[ "$lane" != O ]] || fail 'Run todo init from a claimed lane branch'
  sync_comms
  file="orchestration/todo/${lane}.todo.md"
  [[ ! -e "$COMMS_WT/$file" ]] || fail "Todo already exists: $file"
  printf '# TODO — %s/%s   (worker: %s)\nLegend: [ ] NOT COMPLETED · [~] IN PROGRESS · [x] COMPLETED · [!] BLOCKED\n- [ ] %s.01 Walking skeleton — done when: lane acceptance command passes\n' \
    "$phase" "$lane" "$(git config user.name || printf unknown)" "$lane" > "$COMMS_WT/$file"
  save_comms "$phase/$lane: docs(todo): initialize lane checklist" "$file"
}

todo_set() {
  [[ $# -eq 2 ]] || fail 'Usage: todo set <item-id> <NOT_COMPLETED|IN_PROGRESS|COMPLETED|BLOCKED>'
  local lane file status phase
  phase="$(current_phase)"
  lane="$(current_lane)"; file="orchestration/todo/${lane}.todo.md"
  case "$2" in NOT_COMPLETED) status='[ ] NOT COMPLETED';; IN_PROGRESS) status='[~] IN PROGRESS';; COMPLETED) status='[x] COMPLETED';; BLOCKED) status='[!] BLOCKED';; *) fail 'Invalid status';; esac
  sync_comms
  grep -q -- "$1" "$COMMS_WT/$file" || fail "Unknown todo item: $1"
  sed -i -E "s/^[-*] \[[ ~x!]\] (NOT COMPLETED|IN PROGRESS|COMPLETED|BLOCKED)(.*$1.*)$/- ${status}\\2/" "$COMMS_WT/$file"
  save_comms "${phase}/${lane}: docs(todo): update ${1}" "$file"
}

log_cmd() {
  [[ $# -ge 1 ]] || fail 'Usage: log "message" [--state STATE]'
  local lane phase state message stamp line
  lane="$(current_lane)"; phase="$(current_phase)"; state='IN PROGRESS'; message="$1"; shift
  if [[ $# -eq 2 && "$1" == --state ]]; then state="$2"; fi
  [[ "$state" =~ ^(IN\ PROGRESS|COMPLETED|BLOCKED)$ ]] || fail 'Invalid log state'
  [[ "$message" != *$'\n'* ]] || fail 'Log message must be one line'
  stamp="$(ist_stamp)"
  line="${stamp} | ${phase}/${lane} | ${state} | ${message}"
  [[ ${#line} -le 140 ]] || fail 'Log line exceeds 140 characters'
  sync_comms
  printf '%s\n' "$line" >> "$COMMS_WT/orchestration/progress.md"
  save_comms "${phase}/${lane}: docs(progress): log update" orchestration/progress.md
}

decide_cmd() {
  [[ $# -eq 1 && ${#1} -le 140 ]] || fail 'Usage: decide "decision up to 140 chars"'
  [[ "$1" != *$'\n'* ]] || fail 'Decision must be one line'
  sync_comms
  printf '| %s | %s | %s |\n' "$(current_phase)" "$(ist_stamp)" "$1" \
    >> "$COMMS_WT/orchestration/decisions.md"
  save_comms "$(current_phase)/O: docs(decision): log decision" orchestration/decisions.md
}

chan_cmd() {
  [[ $# -ge 1 ]] || fail 'Usage: chan post <TO> <TYPE> "message" | chan read [--all]'
  local action phase lane file target kind message stamp
  action="$1"; phase="$(current_phase)"; lane="$(current_lane)"; file="orchestration/channel/${phase}.md"
  if [[ "$action" == read ]]; then
    sync_comms
    git -C "$COMMS_WT" show "comms:$file" 2>/dev/null || printf 'No channel messages.\n'
    return
  fi
  [[ "$action" == post && $# -eq 4 ]] || fail 'Usage: chan post <TO> <TYPE> "message"'
  target="$2"; kind="$3"; message="$4"
  case "$kind" in ASK|ANSWER|BLOCKED|CONTRACT-REQ|CONFLICT|FYI|READY|BOUNCE|VERIFIED|MAIN-ADVANCED|PHASE-START|CLAIMS-CLOSED|PHASE-CLOSED|HUMAN-ASK|LANE-DONE|DECISION|REPORT-DRAFT|REPORT-APPROVED) ;; *) fail 'Invalid channel type';; esac
  [[ "$message" != *$'\n'* ]] || fail 'Channel message must be one line'
  stamp="$(ist_stamp)"
  sync_comms
  printf '%s | %s | %s | %s | %s\n' "$stamp" "$lane" "$target" "$kind" "$message" >> "$COMMS_WT/$file"
  save_comms "${phase}/${lane}: docs(channel): ${kind}" "$file"
}

case "${1:-}" in
  status) status_cmd;;
  plan) shift; plan_cmd "$@";;
  register) shift; register_cmd "$@";;
  claim) claim_cmd;;
  todo)
    shift
    case "${1:-}" in init) todo_init;; set) shift; todo_set "$@";; *) fail 'Usage: todo init|set';; esac;;
  log) shift; log_cmd "$@";;
  decide) shift; decide_cmd "$@";;
  chan) shift; chan_cmd "$@";;
  *) fail 'Commands: status, plan, register, claim, todo, log, decide, chan';;
esac
