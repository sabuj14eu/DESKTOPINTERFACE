#!/usr/bin/env bash
# v18 PARITY ON THE BOX — the terminal's recorded v18 fires against the fires the real Pine sent to SignalMesh. Read-only (GET both sides).
# Pairs by the sender's id AND the symbol, on the brain door's TradingView rows only (scripts/v18_parity.py says how, and what it cannot see).
# It can only be run while TradingView still sends alerts: after the last one there is nothing left to compare with.
#   scripts/parity.sh [SYMBOL ...]
set -euo pipefail
cd "$(dirname "$0")/.."
docker compose exec -T terminal sh -c 'SM_URL="$SMT_SIGNALMESH_URL" SM_KEY="$SMT_SIGNALMESH_API_KEY" TERM_URL=http://127.0.0.1:8090 python /srv/terminal/scripts/v18_parity.py "$@"' sh "$@"
