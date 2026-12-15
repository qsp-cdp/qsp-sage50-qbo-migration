#!/bin/sh
# vacio.sh · Corre un script de SANDBOX contra el sandbox Advanced VACÍO (creado el 15 dic 2026) en vez de b028.
# Mismo host de sandbox (fijo en qbo_sandbox.py); solo cambian los tokens y el Id de la empresa esperada.
# El Id se guarda una vez en ~/.qsp-qbo/realm_sandbox_vacio.  Uso: sh qbo/vacio.sh qbo/qbo_sandbox.py estado
# Solo admite scripts que hablan con el sandbox y ningún argumento que nombre la empresa real.
set -e
case "$1" in
  qbo/qbo_sandbox.py|qbo/crear_cuentas.py|qbo/clientes.py|qbo/prueba_sandbox.py) ;;
  *) echo "vacio.sh: solo qbo_sandbox.py, crear_cuentas.py, clientes.py o prueba_sandbox.py" >&2; exit 2 ;;
esac
for a in "$@"; do
  case "$a" in *real*|*produccion*) echo "vacio.sh: argumento no permitido: $a" >&2; exit 2 ;; esac
done
B028="93414588""08616337"  # b028, partido a propósito
REALM="$(cat "$HOME/.qsp-qbo/realm_sandbox_vacio")"
if ! printf '%s' "$REALM" | grep -Eqx '[0-9]{8,20}' || [ "$REALM" = "$B028" ]; then
  echo "vacio.sh: ~/.qsp-qbo/realm_sandbox_vacio debe tener solo el Id numérico del sandbox vacío (no el de b028)" >&2
  exit 2
fi
export QBO_TOKEN_FILE="$HOME/.qsp-qbo/tokens_sandbox_vacio.json"
export QBO_REALM_ID="$REALM"
exec python3 -u "$@"
