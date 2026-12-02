#!/usr/bin/env bash
# Preparar T3 Code para la migración Sage 50 -> QBO. Ejecutar como root en el VPS.
# No borra ni sobrescribe copias del repo: si ya existen, las deja como están.
# Cualquier fallo detiene el script y no imprime «Listo».
set -euo pipefail

ESCRITURA=/srv/migracion-qbo/workspaces/codex/qsp-sage50-qbo-migration
LECTURA=/srv/migracion-qbo/workspaces/claude/qsp-sage50-qbo-migration
AQUI="$(cd "$(dirname "$0")" && pwd)"

[ "$(id -u)" -eq 0 ] || { echo "ERROR: ejecútalo con sudo."; exit 1; }

echo "== 1. Copia de escritura (dueño codex) =="
if [ -e "$ESCRITURA" ]; then
  echo "Ya existe $ESCRITURA; no la toco."
else
  mkdir -p "$(dirname "$ESCRITURA")"
  chown codex:codex "$(dirname "$ESCRITURA")"
  sudo -u codex -H git clone https://github.com/qsp-cdp/qsp-sage50-qbo-migration "$ESCRITURA" \
    || { echo "ERROR: codex no pudo clonar (¿sin credenciales de GitHub?). Pásame este mensaje."; exit 1; }
fi

echo "== 2. Que git de codex acepte la copia de lectura (solo lectura, no cambia archivos) =="
sudo -u codex -H git config --global --get-all safe.directory | grep -qx "$LECTURA" \
  || sudo -u codex -H git config --global --add safe.directory "$LECTURA"

echo "== 3. Lista de permisos de Gemini (Antigravity), protegida =="
bash "$AQUI/aplicar-ajustes-gemini.sh"

echo "== Comprobación =="
ls -ld "$ESCRITURA" "$LECTURA"
sudo -u codex -H git -C "$ESCRITURA" log --oneline -1
sudo -u codex -H git -C "$LECTURA" log --oneline -1
if sudo -u codex test -w "$LECTURA"; then
  echo "ERROR: codex puede escribir en la copia de lectura $LECTURA."; exit 1
fi
echo "Listo. Pásame todo lo que salió en pantalla."
