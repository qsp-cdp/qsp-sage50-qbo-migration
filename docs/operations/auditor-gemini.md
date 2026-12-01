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
