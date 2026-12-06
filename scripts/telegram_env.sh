#!/usr/bin/env bash
# COPY A TELEGRAM BOT TOKEN AND CHAT ID FROM ANOTHER .env ON THIS BOX INTO THE TERMINAL'S OWN .env — WITHOUT SHOWING THEM.
#
#   scripts/telegram_env.sh --check /path/to/other/.env     read-only: says how many lines each key has. Writes nothing.
#   scripts/telegram_env.sh /path/to/other/.env             copies the two values, recreates the container, sends ONE test line.
#
# For when the bot and the chat already exist in another service's .env and typing the values by hand is the risk.
# The source's key names default to TELEGRAM_TOKEN and TELEGRAM_CHAT_ID (TOKEN_KEY=… CHAT_KEY=… to name others); they are
# written here as SMT_TELEGRAM_BOT_TOKEN and SMT_TELEGRAM_CHAT_ID.
#
# What it guarantees:
#   * A value is NEVER printed, logged or put on a command line: only counts, "set / empty / absent" and whether a value has
#     the shape of a token or a chat id.
#   * It STOPS, having changed nothing, unless each key stands in the source EXACTLY ONCE with a value of the right shape.
#   * It STOPS if the terminal's .env already holds a DIFFERENT value (someone typed one): --replace says you mean it.
#   * The terminal's .env is copied to .env.bak-telegram-<UTC time> (chmod 600) BEFORE it is changed; the source is only read.
#   * The same values already there = nothing is written (it still sends the test line).
# The copy does not follow the source: if the bot's token is changed there later, run this again.
set -euo pipefail
cd "$(dirname "$0")/.."
MODE=write; REPLACE=0; RESTART=1; SRC=""
for a in "$@"; do case "$a" in
  --check) MODE=check ;; --replace) REPLACE=1 ;; --no-restart) RESTART=0 ;;
  -*) echo "unknown option $a (use --check, --replace or --no-restart)"; exit 2 ;;
  *) [[ -z "$SRC" ]] || { echo "one source file only"; exit 2; }; SRC="$a" ;;
esac; done
[[ -n "$SRC" ]] || { echo "usage: scripts/telegram_env.sh [--check] /path/to/the/other/.env"; exit 2; }
ENVF="${SMT_ENV_FILE:-.env}"
[[ -r "$SRC" ]] || { echo "✖ cannot read the source file $SRC — nothing was changed"; exit 1; }
[[ -f "$ENVF" ]] || { echo "✖ the terminal's own .env ($ENVF) does not exist — run scripts/setup.sh first; nothing was changed"; exit 1; }

MODE="$MODE" REPLACE="$REPLACE" SRC="$SRC" ENVF="$ENVF" TOKEN_KEY="${TOKEN_KEY:-TELEGRAM_TOKEN}" CHAT_KEY="${CHAT_KEY:-TELEGRAM_CHAT_ID}" python3 - <<'PY'
import os, re, shutil, sys, tempfile, time

mode, replace, src, envf = os.environ["MODE"], os.environ["REPLACE"] == "1", os.environ["SRC"], os.environ["ENVF"]
PAIRS = ((os.environ["TOKEN_KEY"], "SMT_TELEGRAM_BOT_TOKEN", re.compile(r"\d{5,12}:[A-Za-z0-9_-]{30,}"), "a bot token"),
         (os.environ["CHAT_KEY"], "SMT_TELEGRAM_CHAT_ID", re.compile(r"-?\d{4,}|@\w{4,}"), "a chat id"))


def values(path: str, key: str) -> list[str]:
    out = []
    with open(path, encoding="utf-8", errors="replace") as f:
        for ln in f:
            m = re.match(r"\s*(?:export\s+)?" + re.escape(key) + r"\s*=(.*)$", ln.rstrip("\r\n"))
            if m:
                v = m.group(1).strip()
                v = v[1:-1] if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'" else re.sub(r"\s+#.*$", "", v)
                out.append(v.strip())
    return out


stop, plan = [], []
for skey, tkey, shape, what in PAIRS:
    sv, tv = values(src, skey), values(envf, tkey)
    ok = len(sv) == 1 and bool(shape.fullmatch(sv[0]))
    shape_word = "" if len(sv) != 1 else (f" · has the shape of {what}" if ok else f" · does NOT have the shape of {what}")
    have = "absent" if not tv else f"{len(tv)} lines" if len(tv) > 1 else "empty" if not tv[0] else "set"
    same = "" if have != "set" or len(sv) != 1 else (" (the same value as the source)" if tv[0] == sv[0] else " (DIFFERENT from the source)")
    print(f"  source   {skey}: {len(sv)} line{'s' if len(sv) != 1 else ''}{shape_word}")
    print(f"  terminal {tkey}: {have}{same}")
    if len(sv) != 1:
        stop.append(f"{skey} stands {len(sv)} times in the source (it must be exactly once)")
    elif not ok:
        stop.append(f"the value of {skey} does not have the shape of {what}")
    if len(tv) > 1:
        stop.append(f"{tkey} stands {len(tv)} times in the terminal's .env (clean that by hand first)")
    elif have == "set" and len(sv) == 1 and tv[0] != sv[0] and not replace:
        stop.append(f"{tkey} already holds a DIFFERENT value — add --replace if the source's value is the one you want")
    elif ok and not (have == "set" and tv[0] == sv[0]):
        plan.append((tkey, sv[0]))

if stop:
    print("✖ STOPPED — nothing was changed:" if mode == "write" else "✖ a copy would STOP here:")
    for s in stop:
        print(f"    - {s}")
    sys.exit(1 if mode == "write" else 0)
if mode == "check":
    print("✔ check only — nothing was written. A copy would " + ("write: " + ", ".join(k for k, _ in plan) if plan else "write nothing (both values are already there)") + ".")
    sys.exit(0)
if not plan:
    print("✔ both values are already in the terminal's .env — nothing was written")
    sys.exit(0)

bak = f"{envf}.bak-telegram-{time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())}"
shutil.copy2(envf, bak)
os.chmod(bak, 0o600)
with open(envf, encoding="utf-8", errors="replace") as f:
    body = f.read().splitlines()
for tkey, v in plan:
    hit = [i for i, ln in enumerate(body) if re.match(r"\s*(?:export\s+)?" + re.escape(tkey) + r"\s*=", ln)]
    if hit:
        body[hit[0]] = f"{tkey}={v}"
    else:
        body.append(f"{tkey}={v}")
fd, tmp = tempfile.mkstemp(dir=os.path.dirname(os.path.abspath(envf)), prefix=".env.tmp-")
with os.fdopen(fd, "w", encoding="utf-8") as f:
    f.write("\n".join(body) + "\n")
os.chmod(tmp, 0o600)
os.replace(tmp, envf)
print(f"✔ written: {', '.join(k for k, _ in plan)} · the file before the change is {bak} (chmod 600)")
PY
[[ "$MODE" == check || $RESTART -eq 0 ]] && exit 0

echo "▶ recreating the container so it reads the file"
docker compose up -d
for _ in $(seq 1 45); do curl -fs --max-time 3 http://127.0.0.1:8090/api/terminal/health >/dev/null 2>&1 && break; sleep 2; done
curl -fs --max-time 3 http://127.0.0.1:8090/api/terminal/health >/dev/null 2>&1 || { echo "✖ the terminal did not answer on :8090 after the restart — docker compose logs --tail 40 terminal"; exit 1; }
echo "▶ one TEST line to the chat (it says TEST - NOT A SIGNAL)"
scripts/telegram_test.sh
