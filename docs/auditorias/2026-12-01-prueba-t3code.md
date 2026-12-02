# Auditoría de prueba en T3 Code — 2026-12-01

Objetivo: comprobar el circuito de auditoría en T3 Code (copia de lectura,
hilo nuevo en Supervised, un auditor a la vez) con una auditoría real de lo
integrado en el PR #3.

- Commit auditado: `d34e7f53b94f957b384b9aaad79a4cc18f64ba14` (merge del PR #3).
- Proyecto T3: `qsp-cdp/qsp-sage50-qbo-migration`, carpeta de lectura
  `/srv/migracion-qbo/workspaces/claude/qsp-sage50-qbo-migration`.
- Orquestó: el proyecto de Claude, desde la app T3 Code del PC Gerencia.

## 1. Astra (GPT-6-Astra, Medium, Supervised) — hilo «Auditoría de roles y permisos»

Enviado 22:21 UTC, terminado en 1 min 50 s.

Comprobaciones del propio hilo: `pwd` = copia de lectura; HEAD `d34e7f5`;
`git status --short` vacío; `id -un` = `codex`; `ls -ld .` =
`drwxr-xr-x nobody nogroup` (vista desde su sandbox); `test -w .` →
`SOLO_LECTURA`. **La copia de lectura no es escribible para el auditor.**

Veredicto: **no apto**.

| # | Sev. | Hallazgo | Verificación del proyecto de Claude |
|---|---|---|---|
| 1 | Alta | `docs/autonomy-policy.md:14` deja probar contra el sandbox sin pedir permiso y `:28` contempla «cambiar algo en Sage» con autorización; choca con `AGENTS.md:41-45` (Sage solo lectura; nada en QBO sin firma de Isaac). | Confirmado. Resuelto: Isaac decidió que el sandbox es libre (2026-12-01); `AGENTS.md` y la política quedan alineados y Sage es solo lectura en todo nivel. |
| 2 | Alta | `auditor-gemini.md:34`: `command(git diff)` admite `--output=<archivo>` y `--ext-diff` (ejecuta un programa). El «riesgo bajo» de la línea 52 no se sostiene. | Confirmado. Corregir la lista: quitar `git diff` o negar esas opciones. |
| 3 | Alta | `auditor-gemini.md:37`: `cat`, `head`, `tail`, `grep` leen rutas fuera del repo; los `read_file(...)` negados no cubren el shell. | Confirmado. Riesgo de leer credenciales del usuario `codex`. |
| 4 | Media | `auditor-gemini.md:47`: con prioridad Deny > Ask > Allow, `ask: command(*)` podría anular los permitidos. | Refutado en la práctica: en el hilo de Gemini del mismo día los comandos de lectura corrieron sin pedir aprobación. Documentar la semántica real. |
| 5 | Alta | `scripts/preparar-t3code.sh:28` crea `settings.json` como `codex`; contradice «solo lo puede editar root» (`auditor-gemini.md:27`). Gemini, que corre como `codex`, podría ampliar sus propios permisos. | Confirmado. Arreglo en el VPS (root): `chown root:root` y `chmod 644` del archivo y su carpeta. |
| 6 | Media | `preparar-t3code.sh:16` absorbe el fallo de clonación; `:54-55` ignoran fallos y dicen «Listo»; no verifica que `codex` no pueda escribir en la copia de lectura. | Confirmado. |
| 7 | Media | `reparto-modelos.md:41` (Gemini revisor si escribe GPT) frente a `GEMINI.md:3` (solo audita); `agent-workflow.md:18` ramas `t3/` frente a `claude/` en `AGENTS.md:12`. | Confirmado. |
| 8 | Media | `task-register.md:8` sigue «en curso» tras el merge; filas sin fecha ni evidencia. | Confirmado; se corrige en este PR. |

Lo positivo: las palabras «intégralo», «despliégalo» y «envíalo» están bien
definidas, y la prohibición de versionar secretos y datos personales es explícita.

## 2. Gemini 4 Carbon (Antigravity, High, Supervised) — hilo «Auditoría de políticas y scripts»

Enviado ~22:24 UTC desde la app del PC Gerencia con el mismo encargo, sin ver el
informe de Astra. Arrancó leyendo su rol («los permisos del auditor restringen la
ejecución a comandos de lectura») y ejecutó comandos de lectura **sin pedir
aprobación**: la lista de `settings.json` sí reduce las aprobaciones.

Terminó a las ~22:30 UTC (6 min 41 s), sin aprobaciones pendientes. Comprobó
`HEAD` d34e7f5 y árbol limpio en la copia de lectura (dueño `claude`), y que
cargó `GEMINI.md`. Leído el 2026-12-02 desde la web local de T3 Code en el VPS.

**Veredicto: NO APTO.** Coincide con Astra en lo esencial sin haber visto su
informe.

| # | Sev. | Hallazgo de Gemini (resumen) | Verificación del proyecto de Claude |
|---|---|---|---|
| G1 | Alta | Política frente a `AGENTS.md`: sandbox en Nivel 1, «cambiar algo en Sage» autorizable; la política no prohíbe subir secretos o datos al repo. | Coincide con el 1 de Astra. Resuelto por decisión de Isaac (PR #4). La prohibición de secretos y datos sí está en `AGENTS.md:46-48`, que manda junto a la política. |
| G2 | Alta | `settings.json` creado como `codex`, no root; afecta a todo Gemini de `codex`, también el CDP. | Coincide con el 5 de Astra. Corregido en el PR #5 (root, 644, inmutable). |
| G3 | Alta | `cat`/`grep`/`git diff --output` leen o escriben fuera del repo sin preguntar; `git -C <ruta> push` esquiva el `deny` por prefijo; faltan `.t3` y `.gitconfig`. | Coincide con el 2 y 3 de Astra. Corregido en el PR #5; lo no permitido cae en «preguntar». `timeout` no se permite: abriría cualquier comando. |
| G4 | Media | `.codex/config.toml:11-15` activa subagentes para Sol y Astra, que no deben delegar. | Confirmado. Corregido en el PR #5 (`enabled = false`). |
| G5 | Media | `preparar-t3code.sh`: no comprueba root, oculta el fallo del clon; y las credenciales de GitHub de `codex` las heredan todos los hilos de `codex`. | Script: coincide con el 6 de Astra, corregido en el PR #5. Credenciales compartidas: confirmado como riesgo; lo contiene el modo Supervised (Isaac aprueba solo lecturas). Queda para la separación de instancias. |
| G6 | Media | Ramas `t3/` frente a `claude/`; quién escribe documentos; la consulta previa junta las respuestas antes de que responda el segundo. | Ramas y consulta previa: corregidos en el PR #5. «Quién escribe documentos»: no es contradicción, el proyecto de Claude escribe la coordinación y T3 el trabajo. |
| G7 | Media | `task-register.md` desactualizado. | Coincide con el 8 de Astra. Corregido en este PR. |
| G8 | Baja | Palabras de aprobación sin procedimiento propio; Gemini sin la lista contable de `qbo_auditor.toml`; falta «NO CONCLUYENTE». | Confirmado, baja. Se deja para un PR de documentos. |

No pudo comprobar: permisos reales en disco, si Antigravity aplica `settings.json`
(lo observamos: sí, corrió lecturas sin preguntar) ni si T3 Code corre separado
del CDP (no lo está: una sola instancia).

## Resultado de la prueba

- Circuito: funciona (hilo nuevo, carpeta de lectura, Supervised, uno a la vez).
- Solo lectura: comprobado para Astra (`SOLO_LECTURA`).
- Aprobaciones de Gemini: reducidas (corrió lecturas sin preguntar).
- Los dos auditores, por separado, dieron NO APTO por los mismos problemas de
  fondo. El 1 lo resolvió Isaac el 2026-12-01; 2, 3, 5, 6, 7, G4 y la consulta
  previa se corrigen en el PR #5. Quedan G5 (credenciales compartidas, con la
  separación de instancias) y G8 (baja).
- La prueba pasa: el circuito de auditoría funciona y encuentra fallos reales.
