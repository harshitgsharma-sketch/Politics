#!/bin/sh
# Inventory comparison channels with the shared query list (idea 2), one after another.
cd "$(dirname "$0")/.." || exit 1
for h in "$@"; do
  mkdir -p "data/youtube/$h"
  cp data/youtube/_shared/queries.txt "data/youtube/$h/queries.txt"
  echo "== $h"; python3 -I .claude/skills/youtube-channel-insights/scripts/inventory.py "$h" "data/youtube/$h/queries.txt" "data/youtube/$h/videos_inventory.csv" 2>&1 | tail -3
done
