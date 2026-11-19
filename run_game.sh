#!/bin/bash
# Arranca MAO en el navegador: http://127.0.0.1:8095/
# El cliente de MAO se busca en MAO_CLIENTE, ~/Downloads/MAO o ../MAO.
set -e
cd "$(dirname "$0")"
if [ ! -f game/content/content.db ]; then
  echo "Armando game/content/content.db desde el cliente (un par de minutos, una sola vez)..."
  python3 game/content/import_mao.py
fi
exec python3 game/server/main.py "$@"
