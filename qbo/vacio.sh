#!/bin/sh
# vacio.sh · Corre un script de qbo/ contra el sandbox Advanced VACÍO (creado el 15 dic 2026) en vez de b028.
# Mismo host de sandbox (fijo en qbo_sandbox.py); solo cambian los tokens y el Id de la empresa esperada.
# El Id se guarda una vez en ~/.qsp-qbo/realm_sandbox_vacio.  Uso: sh qbo/vacio.sh qbo/qbo_sandbox.py estado
set -e
export QBO_TOKEN_FILE="$HOME/.qsp-qbo/tokens_sandbox_vacio.json"
QBO_REALM_ID="$(tr -dc '0-9' < "$HOME/.qsp-qbo/realm_sandbox_vacio")"
export QBO_REALM_ID
exec python3 -u "$@"
