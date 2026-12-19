#!/bin/sh
# qbo-mig-desplegar · Despliega en /opt/qbo-mig/repo (root:root, solo lectura) un commit REVISADO del código
# y, desde ese mismo commit, instala el lanzador /usr/local/sbin/qbo-mig-run y su regla de sudoers.
# Versión 3 (17 dic 2026, bloqueante de Gemini): root NUNCA lee el checkout de codex ni usa safe.directory
# (un .git/config plantado por codex ejecutaría comandos como root al clonar). El código llega como un
# paquete git (bundle) a /tmp/qbo-mig.bundle; root lo trae a su propio repo bare /opt/qbo-mig/origen.git,
# comprueba que el SHA exista y extrae solo ese árbol con git archive. El bundle no ejecuta nada y el SHA
# fija el contenido, así que no importa quién lo dejó en /tmp.
#
# Instalación una sola vez (root), y comprobar la huella del archivo YA instalado:
#   install -o root -g root -m 700 ARCHIVO /usr/local/sbin/qbo-mig-desplegar
#   sha256sum /usr/local/sbin/qbo-mig-desplegar
# Uso (root):  qbo-mig-desplegar SHA_COMPLETO
set -eu
PATH=/usr/sbin:/usr/bin:/sbin:/bin
export PATH
umask 022
SHA="${1:-}"
case "$SHA" in *[!0-9a-f]*|"") echo "uso: qbo-mig-desplegar SHA_COMPLETO (40 hex)" >&2; exit 2 ;; esac
[ "${#SHA}" -eq 40 ] || { echo "el SHA debe tener 40 caracteres" >&2; exit 2; }
[ "$#" -eq 1 ] || { echo "uso: qbo-mig-desplegar SHA_COMPLETO" >&2; exit 2; }
[ "$(id -u)" -eq 0 ] || { echo "se corre como root" >&2; exit 2; }
BUNDLE=/tmp/qbo-mig.bundle
ORIGEN=/opt/qbo-mig/origen.git
G="git -c core.hooksPath=/dev/null"
[ -f "$BUNDLE" ] && [ ! -L "$BUNDLE" ] || { echo "falta $BUNDLE (lo deja Claude)" >&2; exit 1; }

# Los tokens del sandbox 897a solo deben estar en qbo-mig (Gemini): avisar y parar si hay copias.
COPIAS="$(find /home/codex /home/claude -name 'tokens_sandbox_vacio*' 2>/dev/null || true)"
[ -z "$COPIAS" ] || { echo "Hay copias de tokens_sandbox_vacio en codex o claude; borrarlas antes:" >&2; echo "$COPIAS" >&2; exit 1; }

mkdir -p /opt/qbo-mig
chmod 755 /opt/qbo-mig
[ -d "$ORIGEN" ] || $G init -q --bare "$ORIGEN"
COPIA=/opt/qbo-mig/entrada.bundle   # copia propia de root: el de /tmp ya no se vuelve a leer
cp "$BUNDLE" "$COPIA"
$G -C "$ORIGEN" bundle unbundle "$COPIA" >/dev/null   # solo mete objetos; no toca refs ni ejecuta nada
rm -f "$COPIA"
[ "$($G -C "$ORIGEN" rev-parse --verify -q "$SHA^{commit}")" = "$SHA" ] || { echo "ese SHA no está en el bundle" >&2; exit 1; }

NUEVO=/opt/qbo-mig/repo.nuevo
rm -rf "$NUEVO"
mkdir "$NUEVO"
$G -C "$ORIGEN" archive --format=tar "$SHA" | tar -x --no-same-owner --no-same-permissions -C "$NUEVO"
chown -R root:root "$NUEVO"
chmod -R u=rwX,go=rX "$NUEVO"

# Lanzador y sudoers salen del MISMO commit revisado.
install -o root -g root -m 755 "$NUEVO/scripts/qbo-mig-run.sh" /usr/local/sbin/qbo-mig-run.nuevo
REGLA=/etc/sudoers.d/.qbo-mig-run.nuevo
printf '%s\n' 'Defaults!/usr/local/sbin/qbo-mig-run env_reset,!setenv,use_pty' \
  'claude ALL=(qbo-mig) NOPASSWD: /usr/local/sbin/qbo-mig-run' > "$REGLA"
chmod 440 "$REGLA"
visudo -qcf "$REGLA" || { rm -f "$REGLA" /usr/local/sbin/qbo-mig-run.nuevo; echo "la regla de sudoers no pasa visudo" >&2; exit 1; }

rm -rf /opt/qbo-mig/repo.anterior
[ -d /opt/qbo-mig/repo ] && mv /opt/qbo-mig/repo /opt/qbo-mig/repo.anterior
mv "$NUEVO" /opt/qbo-mig/repo
mv /usr/local/sbin/qbo-mig-run.nuevo /usr/local/sbin/qbo-mig-run
mv "$REGLA" /etc/sudoers.d/qbo-mig-run
visudo -qc
printf '%s %s\n' "$SHA" "$(date -u +%Y-%m-%dT%H:%MZ)" > /opt/qbo-mig/VERSION
chmod 644 /opt/qbo-mig/VERSION
echo "Desplegado $SHA. Permisos sudo de claude (solo debe salir qbo-mig-run):"
sudo -l -U claude  # debe salir SOLO la línea de qbo-mig-run; si sale (ALL) ALL, avisar
