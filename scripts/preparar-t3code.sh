#!/usr/bin/env bash
# Preparar T3 Code para la migración Sage 50 -> QBO. Ejecutar como root en el VPS.
# No borra ni sobrescribe nada: si algo ya existe, se detiene y lo avisa.
set -euo pipefail

ESCRITURA=/srv/migracion-qbo/workspaces/codex/qsp-sage50-qbo-migration
LECTURA=/srv/migracion-qbo/workspaces/claude/qsp-sage50-qbo-migration
AJUSTES=/home/codex/.gemini/antigravity-cli/settings.json

echo "== 1. Copia de escritura (dueño codex) =="
if [ -e "$ESCRITURA" ]; then
  echo "Ya existe $ESCRITURA; no la toco."
else
  mkdir -p "$(dirname "$ESCRITURA")"
  chown codex:codex "$(dirname "$ESCRITURA")"
  sudo -u codex -H git clone https://github.com/qsp-cdp/qsp-sage50-qbo-migration "$ESCRITURA" \
    || echo "AVISO: codex no pudo clonar (¿sin credenciales de GitHub?). Pásame este mensaje."
fi

echo "== 2. Que git de codex acepte la copia de lectura (solo lectura, no cambia archivos) =="
sudo -u codex -H git config --global --get-all safe.directory | grep -qx "$LECTURA" \
  || sudo -u codex -H git config --global --add safe.directory "$LECTURA"

echo "== 3. Lista de comandos de lectura para Gemini (Antigravity) =="
if [ -e "$AJUSTES" ]; then
  echo "Ya existe $AJUSTES; no lo toco. Pásame su contenido sin claves."
else
  sudo -u codex -H mkdir -p "$(dirname "$AJUSTES")"
  sudo -u codex -H tee "$AJUSTES" >/dev/null <<'JSON'
{
  "permissions": {
    "allow": [
      "command(git show)", "command(git diff)", "command(git log)",
      "command(git status)", "command(git rev-parse)", "command(git ls-files)",
      "command(git grep)", "command(git blame)",
      "command(cat)", "command(ls)", "command(head)", "command(tail)",
      "command(wc)", "command(grep)", "command(pwd)"
    ],
    "deny": [
      "command(git push)", "command(git commit)", "command(git reset)",
      "command(git checkout)", "command(git clean)", "command(rm)",
      "command(sudo)", "command(curl)", "command(wget)",
      "read_file(/home/codex/.codex)", "read_file(/home/codex/.gemini)",
      "read_file(/home/codex/.ssh)"
    ],
    "ask": ["command(*)"]
  }
}
JSON
fi

echo "== Comprobación =="
ls -ld "$ESCRITURA" "$LECTURA" 2>&1
sudo -u codex -H git -C "$ESCRITURA" log --oneline -1 2>&1 || true
sudo -u codex -H git -C "$LECTURA" log --oneline -1 2>&1 || true
ls -l "$AJUSTES" 2>&1
echo "Listo. Pásame todo lo que salió en pantalla."
