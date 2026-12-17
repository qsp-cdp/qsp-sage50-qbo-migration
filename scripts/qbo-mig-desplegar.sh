#!/bin/sh
# qbo-mig-desplegar · Despliega en /opt/qbo-mig/repo (root:root, solo lectura) un commit REVISADO del código,
# para que lo use el lanzador qbo-mig-run. Lo corre Isaac como root con el SHA completo que le pase Claude
# tras la revisión (Sol para lo rutinario; Astra y Gemini para lo delicado). Pedido de Fable y Astra (17 dic).
#
# Uso (root):  sh qbo-mig-desplegar.sh SHA_COMPLETO
# - Clona desde el checkout de codex sin enlaces duros, se queda en ese SHA exacto y borra .git (sin hooks,
#   sin configuración, sin git en tiempo de ejecución). No ejecuta nada del código desplegado.
# - Deja el anterior en /opt/qbo-mig/repo.anterior para volver atrás con dos mv.
set -eu
SHA="${1:-}"
case "$SHA" in *[!0-9a-f]*|"") echo "uso: qbo-mig-desplegar.sh SHA_COMPLETO (40 hex)" >&2; exit 2 ;; esac
[ "${#SHA}" -eq 40 ] || { echo "el SHA debe tener 40 caracteres" >&2; exit 2; }
[ "$(id -u)" -eq 0 ] || { echo "se corre como root" >&2; exit 2; }
ORIGEN=/srv/migracion-qbo/workspaces/codex/qsp-sage50-qbo-migration
umask 022
mkdir -p /opt/qbo-mig
NUEVO=/opt/qbo-mig/repo.nuevo
rm -rf "$NUEVO"
git -c safe.directory="$ORIGEN" -c safe.directory="$ORIGEN/.git" -c core.hooksPath=/dev/null \
    clone -q --no-hardlinks --no-checkout "$ORIGEN" "$NUEVO"
git -C "$NUEVO" -c core.hooksPath=/dev/null -c advice.detachedHead=false checkout -q --detach "$SHA"
[ "$(git -C "$NUEVO" rev-parse HEAD)" = "$SHA" ] || { echo "no quedó en ese SHA" >&2; rm -rf "$NUEVO"; exit 1; }
rm -rf "$NUEVO/.git"
chown -R root:root "$NUEVO"
chmod -R u=rwX,go=rX "$NUEVO"
rm -rf /opt/qbo-mig/repo.anterior
[ -d /opt/qbo-mig/repo ] && mv /opt/qbo-mig/repo /opt/qbo-mig/repo.anterior
mv "$NUEVO" /opt/qbo-mig/repo
printf '%s %s\n' "$SHA" "$(date -u +%Y-%m-%dT%H:%MZ)" > /opt/qbo-mig/VERSION
chmod 644 /opt/qbo-mig/VERSION
echo "Desplegado $SHA en /opt/qbo-mig/repo"
