#!/bin/sh
# qbo-mig-run · Lanzador de lista cerrada para que Claude (usuario Unix `claude`, sesión de Remote Control)
# corra la SIMULACIÓN como `qbo-mig` sin leer sus archivos. Isaac lo aprobó en principio el 17 dic 2026
# sujeto a consulta; versión 2 con los cambios de Fable y Astra (docs/consultas/2026-12-17-lanzador-qbo-mig.md).
#
# - Sin git ni paginadores: la versión sale de /opt/qbo-mig/VERSION (lo escribe root al desplegar).
# - El código corre desde /opt/qbo-mig/repo, propiedad de root y solo lectura; lo despliega Isaac como root
#   con scripts/qbo-mig-desplegar.sh y un SHA revisado. No hay acción para cambiar el código desde aquí.
# - Entorno limpio y fijo (env -i), rutas absolutas, aridad exacta, validación con case, una ejecución a la
#   vez (flock) y registro de cada invocación en syslog.
# - Solo sandbox 897a (qbo/vacio.sh) o la base en solo lectura. Nada toca la empresa real.
#
# Instalación (root, tras revisar):
#   No se instala a mano: lo instala qbo-mig-desplegar (versión 3) desde el mismo commit revisado, con la
#   regla de sudoers 'Defaults!/usr/local/sbin/qbo-mig-run env_reset,!setenv,use_pty' y
#   'claude ALL=(qbo-mig) NOPASSWD: /usr/local/sbin/qbo-mig-run'.
# Uso (como claude):  sudo -u qbo-mig /usr/local/sbin/qbo-mig-run ACCION [ARGUMENTOS] </dev/null

if [ "${QBO_MIG_LIMPIO:-}" != 1 ]; then  # primera pasada: rehacer el entorno desde cero
  exec /usr/bin/env -i QBO_MIG_LIMPIO=1 HOME=/home/qbo-mig PATH=/usr/bin:/bin LANG=C.UTF-8 \
       PYTHONDONTWRITEBYTECODE=1 PAGER=cat GIT_PAGER=cat /bin/sh /usr/local/sbin/qbo-mig-run "$@" </dev/null
fi
set -eu
[ "$(/usr/bin/id -un)" = "qbo-mig" ] || { echo "qbo-mig-run: debe correr como qbo-mig" >&2; exit 2; }
umask 077
REPO=/opt/qbo-mig/repo
PY="/usr/bin/python3 -B -E -s -u qbo/sin_traza.py"  # -B: con -E no vale PYTHONDONTWRITEBYTECODE
uso() { echo "acciones: version | estado | extraer Q | plan clientes FECHA TOLERA | plan proveedores FECHA |" \
             "plan saldos cxc|cxp FECHA CORTE | plan articulos|apertura FECHA CORTE | cargar Q muestra|todos |" \
             "cargar apertura asiento | plan clientes-fe|ordenes|diciembre FECHA | cargar ordenes|diciembre muestra|todos | cargar clientes-fe muestra|todos | marcas muestra|todos (último paso) | cuentas plan|aplicar (extraer: clientes, proveedores, cxc, cxp, articulos," \
             "apertura, ordenes o diciembre; cargar Q: clientes, proveedores, cxc, cxp o articulos)" >&2; exit 2; }
for a in "$@"; do  # sin caracteres de control ni nada fuera de letras, dígitos y guiones
  case "$a" in ""|*[!A-Za-z0-9-]*) uso ;; esac
done
fecha() {
  case "$1" in 20[0-9][0-9]-[01][0-9]-[0-3][0-9]) ;; *) uso ;; esac
  [ "$(/usr/bin/date -d "$1" +%F 2>/dev/null)" = "$1" ] || uso  # fecha real
}
/usr/bin/logger -t qbo-mig-run -- "$*" || true
exec 9>"$HOME/.qsp-qbo/.qbo-mig-run.lock"
/usr/bin/flock -n 9 || { echo "qbo-mig-run: ya hay otra ejecución en curso" >&2; exit 2; }
cd "$REPO"
case "${1:-} $#" in
  "version 1")
    exec /bin/cat /opt/qbo-mig/VERSION ;;
  "estado 1")
    exec /bin/sh qbo/vacio.sh qbo/qbo_sandbox.py estado ;;
  "extraer 2")
    case "$2" in clientes|proveedores|cxc|cxp|articulos|apertura|ordenes|diciembre) ;; *) uso ;; esac
    exec $PY qbo/extraer.py --que "$2" ;;
  "plan 5")
    [ "$2" = saldos ] || uso
    case "$3" in cxc|cxp) ;; *) uso ;; esac
    fecha "$4"; fecha "$5"
    exec $PY qbo/saldos.py plan --que "$3" --entrada "$HOME/.qsp-qbo/$3/arranque.csv" \
         --copia-esperada "$4" --corte "$5" ;;
  "plan 4")
    if [ "$2" = articulos ]; then
      fecha "$3"; fecha "$4"
      exec $PY qbo/articulos.py plan --entrada "$HOME/.qsp-qbo/articulos/arranque.csv" \
           --copia-esperada "$3" --corte "$4"
    fi
    if [ "$2" = apertura ]; then
      fecha "$3"; fecha "$4"
      exec $PY qbo/apertura.py plan --entrada "$HOME/.qsp-qbo/apertura/arranque.csv" \
           --copia-esperada "$3" --corte "$4"
    fi
    [ "$2" = clientes ] || uso
    fecha "$3"
    case "$4" in [0-9]|[0-9][0-9]|[0-9][0-9][0-9]|1[0-9][0-9][0-9]|2000) ;; *) uso ;; esac  # 0 a 2000
    exec $PY qbo/clientes.py plan --entrada "$HOME/.qsp-qbo/clientes/arranque.csv" \
         --copia-esperada "$3" --max-sin-copia "$4" ;;
  "plan 3")
    if [ "$2" = clientes-fe ]; then
      fecha "$3"
      exec $PY qbo/clientes_fe.py plan --entrada "$HOME/.qsp-qbo/clientes/arranque.csv" --copia-esperada "$3"
    fi
    if [ "$2" = diciembre ]; then
      fecha "$3"
      exec $PY qbo/diciembre.py plan --entrada "$HOME/.qsp-qbo/diciembre/arranque.csv" --copia-esperada "$3"
    fi
    if [ "$2" = ordenes ]; then
      fecha "$3"
      exec $PY qbo/ordenes.py plan --entrada "$HOME/.qsp-qbo/ordenes/arranque.csv" --copia-esperada "$3"
    fi
    [ "$2" = proveedores ] || uso
    fecha "$3"
    exec $PY qbo/proveedores.py plan --entrada "$HOME/.qsp-qbo/proveedores/arranque.csv" --copia-esperada "$3" ;;
  "cargar 3")
    case "$2 $3" in
      "clientes muestra"|"clientes todos"|"proveedores muestra"|"proveedores todos"|"articulos muestra"|"articulos todos")
        exec /bin/sh qbo/vacio.sh "qbo/$2.py" "$3" ;;
      "cxc muestra"|"cxc todos"|"cxp muestra"|"cxp todos")
        exec /bin/sh qbo/vacio.sh qbo/saldos.py "$2-$3" ;;
      "ordenes muestra"|"ordenes todos")
        exec /bin/sh qbo/vacio.sh qbo/ordenes.py "$3" ;;
      "diciembre muestra"|"diciembre todos")
        exec /bin/sh qbo/vacio.sh qbo/diciembre.py "$3" ;;
      "clientes-fe muestra"|"clientes-fe todos")
        exec /bin/sh qbo/vacio.sh qbo/clientes_fe.py "$3" ;;
      "apertura asiento")
        exec /bin/sh qbo/vacio.sh qbo/apertura.py cargar ;;
      *) uso ;;
    esac ;;
  "marcas 2")
    case "$2" in muestra|todos) ;; *) uso ;; esac
    exec /bin/sh qbo/vacio.sh qbo/marcas.py "$2" ;;
  "cuentas 2")
    case "$2" in plan|aplicar) ;; *) uso ;; esac
    exec /bin/sh qbo/vacio.sh qbo/crear_cuentas.py "$2" ;;
  *) uso ;;
esac
