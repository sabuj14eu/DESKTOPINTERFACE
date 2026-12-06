#!/usr/bin/env bash
# HOW LONG DOES EACH READ TAKE? — read-only. Times the routes the screen polls, from inside the container (no proxy, no browser):
# what is slow HERE is the adapter or SignalMesh; what is fast here and slow on screen is the network or the browser.
#   scripts/speed.sh [SYMBOL]        default GOLD
set -euo pipefail
cd "$(dirname "$0")/.."
docker compose exec -T terminal sh -c 'SM_KEY="$SMT_SIGNALMESH_API_KEY" TERM_URL=http://127.0.0.1:8090 python /srv/terminal/scripts/speed_probe.py "$@"' sh "$@"
