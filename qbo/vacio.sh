#!/bin/sh
# vacio.sh · Corre un script de SANDBOX contra el sandbox Advanced VACÍO (creado el 15 dic 2026) en vez de b028.
# Mismo host de sandbox (fijo en qbo_sandbox.py); solo cambian los tokens y el Id de la empresa esperada.
# El Id se guarda una vez en ~/.qsp-qbo/realm_sandbox_vacio.  Uso: sh qbo/vacio.sh qbo/qbo_sandbox.py estado
# Solo admite modos que hablan con el sandbox (sin renovar ni tocar el secreto) y ningún argumento que nombre
# la empresa real. 'renovar' no hace falta: los demás modos renuevan solos tras comprobar la empresa.
# Ojo: la protección contra la empresa real es el host de sandbox fijo en qbo_sandbox.py, que usan los tres
# scripts admitidos; este lanzador solo evita b028 y los modos que no hacen falta.
set -e
[ "$#" -eq 2 ] || { echo "vacio.sh: uso: sh qbo/vacio.sh SCRIPT MODO" >&2; exit 2; }
RAIZ="$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd -P)"  # ruta absoluta de este checkout, sin CDPATH
cd "$RAIZ"
case "$1 $2" in
  "qbo/qbo_sandbox.py estado"|"qbo/qbo_sandbox.py empresa"|"qbo/qbo_sandbox.py conectar") ;;
  "qbo/crear_cuentas.py plan"|"qbo/crear_cuentas.py aplicar"|"qbo/crear_cuentas.py probar-sistema") ;;
  "qbo/clientes.py muestra"|"qbo/clientes.py todos"|"qbo/proveedores.py muestra"|"qbo/proveedores.py todos") ;;
  "qbo/apertura.py cargar"|"qbo/ordenes.py muestra"|"qbo/ordenes.py todos"|"qbo/diciembre.py muestra"|"qbo/diciembre.py todos"|"qbo/marcas.py muestra"|"qbo/marcas.py todos"|"qbo/clientes_fe.py muestra"|"qbo/clientes_fe.py todos"|"qbo/articulos.py muestra"|"qbo/articulos.py todos"|"qbo/saldos.py cxc-muestra"|"qbo/saldos.py cxc-todos"|"qbo/saldos.py cxp-muestra"|"qbo/saldos.py cxp-todos") ;;
  *) echo "vacio.sh: solo qbo_sandbox.py estado|empresa|conectar, crear_cuentas.py plan|aplicar|probar-sistema, clientes.py o proveedores.py muestra|todos, articulos.py muestra|todos, apertura.py cargar, ordenes.py o diciembre.py muestra|todos, clientes_fe.py muestra|todos, marcas.py muestra|todos, o saldos.py cxc|cxp-muestra|todos" >&2; exit 2 ;;
esac
for a in "$@"; do
  case "$a" in *real*|*produccion*) echo "vacio.sh: argumento no permitido: $a" >&2; exit 2 ;; esac
done
B028="93414588""08616337"  # b028, partido a propósito
ARCHIVO="$HOME/.qsp-qbo/realm_sandbox_vacio"
CONTENIDO="$(cat "$ARCHIVO" 2>/dev/null; echo x)" || CONTENIDO="x"  # una sola lectura; la x guarda los saltos finales
CONTENIDO="${CONTENIDO%x}"
LINEAS="$(printf '%s' "$CONTENIDO" | grep -c '' || true)"  # 0 si falta o está vacío
REALM="$(printf '%s' "$CONTENIDO" | tr -d '\n')"
# Una sola línea, solo dígitos, sin cero inicial (así b028 no entra disfrazado) y distinta de b028.
if [ "$LINEAS" -ne 1 ] || ! printf '%s' "$REALM" | grep -Eqx '[1-9][0-9]{7,19}' || [ "$REALM" = "$B028" ]; then
  echo "vacio.sh: ~/.qsp-qbo/realm_sandbox_vacio debe tener solo el Id numérico del sandbox vacío (no el de b028)" >&2
  exit 2
fi
S897A="93414589""17194979"  # 897a, el único sandbox de la simulación (auditoría del 19 dic); partido a propósito
if [ "$REALM" != "$S897A" ]; then
  echo "vacio.sh: ~/.qsp-qbo/realm_sandbox_vacio no es el sandbox 897a; no se corre nada" >&2
  exit 2
fi
unset QBO_CLIENT_ID QBO_CLIENT_SECRET QBO_SECRET_FILE QBO_REDIRECT_URI  # solo la app y el secreto del sandbox
export QBO_TOKEN_FILE="$HOME/.qsp-qbo/tokens_sandbox_vacio.json"
export QBO_REALM_ID="$REALM"
SCRIPT="$RAIZ/$1"
shift
exec /usr/bin/python3 -B -E -s -u "$RAIZ/qbo/sin_traza.py" "$SCRIPT" "$@"
