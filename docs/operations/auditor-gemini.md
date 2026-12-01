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

## Menos aprobaciones (aprobada por Isaac el 2026-12-01, por aplicar)

Antigravity tiene listas de permisos `allow`, `ask` y `deny` en
`~/.gemini/antigravity-cli/settings.json` (documentación oficial,
antigravity.google/docs/permissions; la prioridad es Deny > Ask > Allow y
`command(...)` compara por prefijo, palabra a palabra). En T3 Code corre como el
usuario `codex`, así que el archivo sería `/home/codex/.gemini/antigravity-cli/settings.json`
y solo lo puede editar root. Propuesta: permitir sin preguntar solo comandos de
lectura y negar los de escritura; lo demás sigue preguntando.

```json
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
```

Riesgo: bajo. Gemini trabaja en la copia de dueño `claude`, donde no puede escribir,
y los comandos permitidos solo leen. Quedan fuera `sed`, `find` y `awk` porque
pueden modificar archivos. El archivo vale para todo uso de Gemini del usuario
`codex` en T3 (también el del CDP). **No comprobado**: que Antigravity lanzado por
T3 Code como ACP lea este archivo; se verifica con una auditoría de prueba.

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
