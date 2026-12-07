#!/usr/bin/env bash
# ACCEPTANCE RUN — nothing to type.   scripts/acceptance.sh [SYMBOL ...]
# Runs INSIDE the terminal container: engine = SignalMesh over the docker network (the same
# address the terminal itself uses), terminal = the adapter in the same container. Needs no
# public address, no certificate, no cookie, no token: the key is already in the container.
# Prints only FAIL/NOTE lines and the totals.
set -euo pipefail
cd "$(dirname "$0")/.."
SYMS=("$@")   # empty = every instrument the terminal discovered from SignalMesh
echo "▶ acceptance inside the terminal container · symbols ${SYMS[*]:-<all discovered>}"
# The whole output goes to a file first. Before 2.30.1 it went straight through the filter below, and a run that
# STOPPED EARLY (an exception, a timeout) failed with its reason filtered away: on the box, 2.29.1's update said
# "acceptance" failed and its log held not one FAIL line. A run is complete only when its totals line was printed.
OUT=$(mktemp); trap 'rm -f "$OUT"' EXIT
RC=0
docker compose exec -T terminal sh -c 'SM_URL="$SMT_SIGNALMESH_URL" SM_KEY="$SMT_SIGNALMESH_API_KEY" TERM_URL=http://127.0.0.1:8090 python /srv/terminal/scripts/verify_parity.py "$@"' sh "${SYMS[@]}" > "$OUT" 2>&1 || RC=$?
grep -E "FAIL|NOTE|checks|^==|GATE|NOT TESTED|MATRIX" "$OUT" || true
if ! grep -qE "^[0-9]+ checks, [0-9]+ FAIL$" "$OUT"; then
  echo "  FAIL acceptance STOPPED EARLY (exit $RC): no totals line was printed, so no check count can be trusted. Its last lines:"
  tail -n 15 "$OUT" | sed 's/^/    | /'
  exit 1
fi
exit "$RC"
