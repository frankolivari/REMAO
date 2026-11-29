#!/bin/bash
# Starts REMAO in the browser: http://127.0.0.1:8095/ (the game at /play, the CMS at /cms).
#
# Which world is served (REMAO_MUNDO):
#   auto    (default) the Myth Angels Online pack if its client (or resources/) and game/content/content.db are
#           present on this machine; otherwise REMAO's own world.
#   propio  REMAO's own world (game/mundo): needs nothing else.
#   mao     the Myth Angels Online pack. The client is looked for in MAO_CLIENTE, ~/Downloads/MAO or ../MAO.
set -e
cd "$(dirname "$0")"
MUNDO="${REMAO_MUNDO:-auto}"
if [ "$MUNDO" != "propio" ] && [ ! -f game/content/content.db ]; then
  CLIENTE="${MAO_CLIENTE:-$HOME/Downloads/MAO}"
  if [ -f "$CLIENTE/data1.pak" ] || [ -f ../MAO/data1.pak ] || [ -f resources/index.sqlite ] || [ "$MUNDO" = "mao" ]; then
    echo "Building game/content/content.db from the Myth Angels Online client (a couple of minutes, once)..."
    python3 game/content/import_mao.py
  fi
fi
exec python3 game/server/main.py "$@"
