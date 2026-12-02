#!/usr/bin/env bash
# Instala la lista de permisos de Gemini (Antigravity) del usuario codex y la
# protege para que codex (y por tanto Gemini) no pueda cambiarla.
# Ejecutar como root en el VPS, desde la copia de lectura ya actualizada a main:
#   sudo bash /srv/migracion-qbo/workspaces/claude/qsp-sage50-qbo-migration/scripts/aplicar-ajustes-gemini.sh
set -euo pipefail

ORIGEN="$(cd "$(dirname "$0")/.." && pwd)/config/antigravity-settings.json"
DESTINO=/home/codex/.gemini/antigravity-cli/settings.json

[ "$(id -u)" -eq 0 ] || { echo "ERROR: ejecútalo con sudo."; exit 1; }
[ -f "$ORIGEN" ] || { echo "ERROR: no encuentro $ORIGEN."; exit 1; }
python3 -m json.tool "$ORIGEN" >/dev/null || { echo "ERROR: $ORIGEN no es JSON válido."; exit 1; }

mkdir -p "$(dirname "$DESTINO")"
if [ -e "$DESTINO" ]; then
  chattr -i "$DESTINO" 2>/dev/null || true
  cp -p "$DESTINO" "$DESTINO.anterior.$(date +%Y%m%d%H%M%S)"
fi
install -o root -g root -m 644 "$ORIGEN" "$DESTINO"
chattr +i "$DESTINO"

echo "== Comprobación =="
ls -l "$DESTINO"
lsattr "$DESTINO"
if sudo -u codex test -w "$DESTINO"; then
  echo "ERROR: codex todavía puede escribir $DESTINO."; exit 1
fi
if sudo -u codex -H sh -c "mv '$DESTINO' '$DESTINO.prueba'" 2>/dev/null; then
  mv "$DESTINO.prueba" "$DESTINO"; echo "ERROR: codex puede mover $DESTINO."; exit 1
fi
echo "Listo: codex lee la lista pero no puede cambiarla, moverla ni borrarla."
