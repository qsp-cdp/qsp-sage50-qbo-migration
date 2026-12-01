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

**Pendiente:** el PC Gerencia se desconectó a las ~22:27 y el hilo no aparece en
la web local del VPS, así que su dictamen no se ha podido leer. Se añade aquí
cuando esté disponible.

## Resultado de la prueba

- Circuito: funciona (hilo nuevo, carpeta de lectura, Supervised, uno a la vez).
- Solo lectura: comprobado para Astra (`SOLO_LECTURA`).
- Aprobaciones de Gemini: reducidas (corrió lecturas sin preguntar).
- El contenido auditado **no es apto** hasta corregir los hallazgos 2, 3 y 5 (el 1 lo resolvió Isaac el 2026-12-01).
