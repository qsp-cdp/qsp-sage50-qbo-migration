# Segunda auditoría: Gemini Carbon

Decisión de Isaac del 2026-11-30: lo delicado lo auditan Astra y Gemini Carbon.

## Dónde corre (comprobado 2026-12-01, solo lectura)

- T3 Code lo lanza con el proveedor **Antigravity** v1.5.19 (ejecutable ACP, ruta
  automática, sesión `oauth-personal` de Google). No usa la CLI `gemini`, así que
  no hay `--sandbox` ni `--approval-mode` que configurar.
- Modelo: **Gemini 4 Carbon**, `gemini-4-carbon` (no confundir con
  `gemini-pro-orchestrator`).
- En T3 solo funciona en Supervised: pide aprobar cada comando. Isaac aprueba solo
  comandos de lectura (`git show`, `git diff`, `git log`, `cat`, `ls`, `grep`).
- Trabaja en la copia de lectura (dueño `claude`), donde `codex` no puede escribir.
- Lento: en la revisión del 2026-11-28 tardó unas 24 horas por las aprobaciones.
  Conviene darle encargos acotados.
- No comprobado: si lee `GEMINI.md` y las claves de `~/.gemini/settings.json` del
  usuario `codex`. Por eso las instrucciones del rol se pegan también al abrir el hilo.

## Menos aprobaciones (aprobada por Isaac el 2026-12-01, corregida tras la auditoría de prueba)

Antigravity tiene listas de permisos `allow`, `ask` y `deny` en
`~/.gemini/antigravity-cli/settings.json` (documentación oficial,
antigravity.google/docs/permissions; la prioridad es Deny > Ask > Allow y
`command(...)` compara por prefijo, palabra a palabra). En T3 Code corre como el
usuario `codex`, así que el archivo es `/home/codex/.gemini/antigravity-cli/settings.json`.

- La lista vigente está en [`config/antigravity-settings.json`](../../config/antigravity-settings.json);
  no se copia aquí para no tener dos versiones.
- La instala root con [`scripts/aplicar-ajustes-gemini.sh`](../../scripts/aplicar-ajustes-gemini.sh):
  queda de dueño root, modo 644 e inmutable (`chattr +i`), así que ni `codex` ni
  Gemini pueden cambiarla, moverla ni borrarla. Para cambiarla se edita el archivo
  del repo por PR y root vuelve a ejecutar el script.

Por qué la lista es más corta que la aprobada el 2026-12-01 (auditoría de prueba,
[`docs/auditorias/2026-12-01-prueba-t3code.md`](../auditorias/2026-12-01-prueba-t3code.md)):

- `git diff`, `git show` y `git log` aceptan `--output=<archivo>`, que escribe
  donde `codex` pueda escribir, y `--ext-diff`; `git grep -O` abre un programa.
  Como la comparación es por prefijo, no se pueden permitir sin permitir esas
  opciones. Pasan a preguntar.
- `cat`, `head`, `tail` y `grep` leen cualquier archivo de `codex`, incluidas sus
  credenciales; las reglas `read_file` no cubren la consola. Pasan a preguntar.
  Gemini puede leer el repo con su herramienta propia de lectura, que sí respeta
  esas reglas.
- Quedan permitidos sin preguntar solo `git status`, `git rev-parse`,
  `git ls-files`, `ls`, `wc` y `pwd`, que no escriben ni muestran contenido de
  archivos.

Riesgo restante: bajo. Lo demás pide aprobación, e Isaac aprueba solo lecturas
dentro del repo. **No comprobado**: que Antigravity no necesite escribir en ese
archivo; si falla al arrancar, root ejecuta `chattr -i` sobre él y se avisa.

## Consulta previa

El mismo rol opina antes de decidir lo delicado: ver
[consulta-previa.md](consulta-previa.md).

## Instrucciones del rol

Las mismas que `.codex/agents/qbo_auditor.toml`:

- Audita el SHA exacto indicado. Solo lee: sin ediciones, commits, push,
  aprobaciones, merge ni escrituras en QuickBooks o Sage.
- No delega ni lanza subtareas. Toda prueba con límite de tiempo.
- No ve el informe de Astra: audita el mismo encargo por su cuenta.
- Devuelve APTO o NO APTO, hallazgos por severidad con archivo y línea, escenario
  de cada fallo, evidencia y lo que no pudo comprobar.
- Sin secretos ni datos personales. Su dictamen no concede autoridad.

## Carga

Nunca a la vez que Astra ni que otra revisión del VPS.
