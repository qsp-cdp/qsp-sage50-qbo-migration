#!/bin/sh
# vacio.sh · Corre un script de SANDBOX contra el sandbox Advanced VACÍO (creado el 15 dic 2026) en vez de b028.
# Mismo host de sandbox (fijo en qbo_sandbox.py); solo cambian los tokens y el Id de la empresa esperada.
# El Id se guarda una vez en ~/.qsp-qbo/realm_sandbox_vacio.  Uso: sh qbo/vacio.sh qbo/qbo_sandbox.py estado
# Solo admite modos que hablan con el sandbox (sin renovar ni tocar el secreto) y ningún argumento que nombre
# la empresa real. 'renovar' no hace falta: los demás modos renuevan solos tras comprobar la empresa.
set -e
case "$1 $2" in
  "qbo/qbo_sandbox.py estado"|"qbo/qbo_sandbox.py empresa"|"qbo/qbo_sandbox.py conectar") ;;
  "qbo/crear_cuentas.py plan"|"qbo/crear_cuentas.py aplicar"|"qbo/crear_cuentas.py probar-sistema") ;;
  "qbo/clientes.py muestra") ;;
  *) echo "vacio.sh: solo qbo_sandbox.py estado|empresa|conectar, crear_cuentas.py plan|aplicar|probar-sistema o clientes.py muestra" >&2; exit 2 ;;
esac
for a in "$@"; do
  case "$a" in *real*|*produccion*) echo "vacio.sh: argumento no permitido: $a" >&2; exit 2 ;; esac
done
B028="93414588""08616337"  # b028, partido a propósito
REALM="$(cat "$HOME/.qsp-qbo/realm_sandbox_vacio" 2>/dev/null)" || REALM=""
if [ "$(printf '%s\n' "$REALM" | wc -l)" -ne 1 ] || ! printf '%s' "$REALM" | grep -Eqx '[0-9]{8,20}' \
   || [ "$REALM" = "$B028" ]; then
  echo "vacio.sh: ~/.qsp-qbo/realm_sandbox_vacio debe tener solo el Id numérico del sandbox vacío (no el de b028)" >&2
  exit 2
fi
unset QBO_CLIENT_ID QBO_CLIENT_SECRET QBO_SECRET_FILE QBO_REDIRECT_URI  # solo la app y el secreto del sandbox
export QBO_TOKEN_FILE="$HOME/.qsp-qbo/tokens_sandbox_vacio.json"
export QBO_REALM_ID="$REALM"
exec python3 -u "$@"
