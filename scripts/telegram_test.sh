#!/usr/bin/env bash
# One TEST line to the Telegram chat the terminal is configured for (SMT_TELEGRAM_BOT_TOKEN + SMT_TELEGRAM_CHAT_ID in .env).
# It says "TEST - NOT A SIGNAL". Prints Telegram's own verdict (DELIVERED with a message id, or FAILED with the reason) and
# never the token or the chat id. Read-only for everything else: no file, no record, no SignalMesh request.
#   scripts/telegram_test.sh
set -euo pipefail
cd "$(dirname "$0")/.."
docker compose exec -T terminal python -m signalmesh_terminal.telegram
