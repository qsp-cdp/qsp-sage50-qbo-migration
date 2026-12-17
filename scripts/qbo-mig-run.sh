#!/bin/sh
# qbo-mig-run · Lanzador de lista cerrada para que Claude (usuario Unix `claude`, sesión de Remote Control)
# corra la SIMULACIÓN como `qbo-mig` sin leer sus archivos. Aprobado en principio por Isaac el 17 dic 2026,
# sujeto a consulta con Fable, Astra y Gemini (docs/consultas/2026-12-17-lanzador-qbo-mig.md).
#
# Instalación (root, una vez, tras revisar este archivo):
#   install -o root -g root -m 755 scripts/qbo-mig-run.sh /usr/local/sbin/qbo-mig-run
#   echo 'claude ALL=(qbo-mig) NOPASSWD: /usr/local/sbin/qbo-mig-run' > /etc/sudoers.d/qbo-mig-run
#   chmod 440 /etc/sudoers.d/qbo-mig-run && visudo -c
# Uso (como claude):  sudo -u qbo-mig /usr/local/sbin/qbo-mig-run ACCION [ARGUMENTOS]
#
# Solo sandbox: no hay ninguna acción que hable con la empresa real ni que muestre archivos de qbo-mig.
# Todas las salidas de los scripts son conteos; los errores de la API salen sin valores (sin_datos).
set -eu
[ "$(id -un)" = "qbo-mig" ] || { echo "qbo-mig-run: debe correr como qbo-mig (sudo -u qbo-mig)" >&2; exit 2; }
umask 077
cd /home/qbo-mig/repo
FECHA='^20[0-9]{2}-[01][0-9]-[0-3][0-9]$'
A="${1:-}"
case "$A" in
  version)
    exec git log --oneline -1 ;;
  estado)
    exec sh qbo/vacio.sh qbo/qbo_sandbox.py estado ;;
  extraer)
    case "${2:-}" in clientes|proveedores) ;; *) echo "extraer clientes|proveedores" >&2; exit 2 ;; esac
    exec python3 -u qbo/extraer.py --que "$2" ;;
  plan)
    case "${2:-}" in clientes|proveedores) ;; *) echo "plan clientes|proveedores FECHA_COPIA [TOLERA]" >&2; exit 2 ;; esac
    printf '%s' "${3:-}" | grep -Eq "$FECHA" || { echo "fecha de copia AAAA-MM-DD" >&2; exit 2; }
    TOL="${4:-0}"
    printf '%s' "$TOL" | grep -Eqx '[0-9]{1,4}' || { echo "tolera: número de 0 a 9999" >&2; exit 2; }
    if [ "$2" = clientes ]; then
      exec python3 -u qbo/clientes.py plan --entrada "$HOME/.qsp-qbo/clientes/arranque.csv" \
           --copia-esperada "$3" --max-sin-copia "$TOL"
    fi
    exec python3 -u qbo/proveedores.py plan --entrada "$HOME/.qsp-qbo/proveedores/arranque.csv" --copia-esperada "$3" ;;
  cargar)
    case "${2:-} ${3:-}" in
      "clientes muestra"|"clientes todos"|"proveedores muestra"|"proveedores todos") ;;
      *) echo "cargar clientes|proveedores muestra|todos" >&2; exit 2 ;;
    esac
    exec sh qbo/vacio.sh "qbo/$2.py" "$3" ;;
  cuentas)
    case "${2:-}" in plan|aplicar) ;; *) echo "cuentas plan|aplicar" >&2; exit 2 ;; esac
    exec sh qbo/vacio.sh qbo/crear_cuentas.py "$2" ;;
  actualizar)
    # Trae del checkout de codex un commit concreto (SHA completo de 40), ya publicado en la rama del PR.
    printf '%s' "${2:-}" | grep -Eqx '[0-9a-f]{40}' || { echo "actualizar SHA_COMPLETO" >&2; exit 2; }
    git -c safe.directory=/srv/migracion-qbo/workspaces/codex/qsp-sage50-qbo-migration \
        fetch -q /srv/migracion-qbo/workspaces/codex/qsp-sage50-qbo-migration claude/project-thread-f59qoc
    git merge-base --is-ancestor "$2" FETCH_HEAD || { echo "ese commit no está en la rama del PR" >&2; exit 2; }
    git checkout -q --detach "$2"
    exec git log --oneline -1 ;;
  *)
    echo "acciones: version | estado | extraer Q | plan Q FECHA [TOLERA] | cargar Q muestra|todos | cuentas plan|aplicar | actualizar SHA" >&2
    exit 2 ;;
esac
