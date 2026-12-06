#!/usr/bin/env bash
# Fetch PUBLIC NHAI/MoRTH reference documents into data/public/ (gitignored).
# Default is a dry run: print the source list and exit. Never touch sample data.
set -euo pipefail

ROOT="$(git rev-parse --show-toplevel)"
DEST="$ROOT/data/public"
DOWNLOAD=0
[[ "${1:-}" == "--download" ]] && DOWNLOAD=1

SOURCES=(
  "RQ-05|NHAI R18 schedule of rates (public portal)|https://nhai.gov.in/"
  "RQ-05|MoRTH circulars R21/R22 (public)|https://morth.nic.in/circulars"
  "RQ-05|MoRTH DPR RFP R9 (public)|https://morth.nic.in/"
  "RQ-06|IRC/MoRTH standards for rule cards (public circulars only)|https://morth.nic.in/circulars"
)

printf '%s\n' "Public source manifest (no sample content is fetched):"
for entry in "${SOURCES[@]}"; do
  IFS='|' read -r id title url <<<"$entry"
  printf '  %-6s %-52s %s\n' "$id" "$title" "$url"
done

if [[ $DOWNLOAD -eq 0 ]]; then
  echo "dry run — pass --download to fetch into data/public/ (gitignored)"
  exit 0
fi

mkdir -p "$DEST"
echo "download step is intentionally manual per source until URLs are confirmed;"
echo "place fetched public files in $DEST and record URL+date in registry/sources.md"
