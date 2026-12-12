# CLAUDE.md

Contexto que conviene conservar entre sesiones. No concede permisos: la
autoridad está en [`docs/autonomy-policy.md`](docs/autonomy-policy.md).
Entrada: [`AGENTS.md`](AGENTS.md), [`handoff`](docs/operations/handoff.md),
[`registro`](docs/operations/task-register.md), [`flujo`](docs/operations/agent-workflow.md).

## Dónde se trabaja (esquema del CDP, propuesto el 2026-12-12)

- Se escribe desde los hilos del proyecto de Claude, por rama y PR en borrador.
  T3 Code (VPS `qsp-cdp-dev`, 0.1.13, usuario `codex`, puerto 3773 local,
  instancia compartida con el CDP) solo revisa, audita y aconseja, sobre la
  copia de lectura `/srv/migracion-qbo/workspaces/claude/qsp-sage50-qbo-migration`
  (dueño `claude`). La copia de escritura de `codex`
  (`/srv/migracion-qbo/workspaces/codex/qsp-sage50-qbo-migration`) ya no se usa
  para editar código: solo para correr, en `main`, los scripts de `qbo/` con las
  credenciales de `codex` (`qbo/LEEME.md`). Ahí corre Claude, en un hilo de T3,
  los ensayos en el sandbox (Isaac, 2026-12-12); la empresa real, desde la
  consola de Isaac y con «envíalo».
- Consultores y auditores: Fable 5.2 (ayudante de Claude de solo lectura),
  Astra 6.3 y Gemini Carbon (T3 Code). Ver `docs/operations/reparto-modelos.md`.
- Los hilos de revisión y auditoría se comprueban en solo lectura antes de usarse.

## Datos fijos del proyecto

- Origen: Sage 50 Premium 2021 US sobre Actian Zen, en el SERVIDOR local.
  Acceso ODBC de solo lectura, driver Pervasive de 32 bits; Sage debe estar
  cerrado al extraer (si no, Btrieve 161). La contraseña vive en una variable de
  entorno del PC Gerencia, nunca en el repo.
- Destino: QuickBooks Online Advanced, empresa «Quick Service Supplies».
  Empresa de pruebas: sandbox de Intuit Developer (app `sage-migration`; hoy
  edición Plus, puede crearse una Advanced).
- Fechas: punto de control 18 dic 2026; corte 31 dic 2026; facturar en QBO desde
  el 4 ene 2027; plan B 31 ene 2027. Se migran saldos iniciales, no historial.
- Factura fiscal: The Factory HKA Panamá. Cada factura exige RUC, DV, tipo de
  cliente y contribuyente, dirección con provincia, distrito y corregimiento,
  ITBMS por línea.
- Requisito del CDP: las facturas en QBO capturan teléfono o correo.

## Material que ya existe fuera de este repo

- Repo `qsp-cdp/qsp-cdp-docs`: `extract/extract.ps1` (ver sus notas de fallos
  silenciosos en el CLAUDE.md de ese repo), `docs/sage-qbo-migracion/`,
  `staging/`, esquema `sage_qbo` en el Supabase del CDP. Se cita por SHA; no se
  copia aquí para no tener dos versiones.
- Plan actualizado (Claude Doc): https://claude.ai/artifact/KqnbCeP3qZFkDfTS3BhCeh
- Carpeta `G:\Mi unidad\Claude\Inventario` (PC Gerencia): auditoría fase 0,
  guía de acceso ODBC, respaldos. Queda fuera del repo.

## Cómo escribir código (guías inspiradas en Karpathy)

Adaptadas el 2026-12-12, a pedido de Isaac, del `CLAUDE.md` de
[multica-ai/andrej-karpathy-skills](https://github.com/multica-ai/andrej-karpathy-skills)
(licencia MIT según su README), basado en las observaciones de Andrej Karpathy
sobre los errores comunes de los modelos al programar. Son un complemento: no
conceden permisos ni cambian las reglas del proyecto. Si chocan con
`docs/autonomy-policy.md`, `AGENTS.md` o una decisión de Isaac (firma con
«envíalo» para la empresa real, Sage solo lectura, consulta previa y auditorías),
mandan esas reglas. Inclinan hacia la cautela más que hacia la velocidad; en
tareas triviales, usar el criterio.

1. **Pensar antes de programar.** No suponer ni esconder dudas. Decir los
   supuestos; si hay varias lecturas posibles, presentarlas en vez de elegir en
   silencio; si hay una vía más simple, decirlo; si algo no está claro, parar y
   preguntar.
2. **Simplicidad primero.** El mínimo código que resuelve lo pedido: nada de
   funciones, abstracciones ni opciones que nadie pidió. Si salen 200 líneas y
   bastaban 50, reescribir.
3. **Cambios quirúrgicos.** Tocar solo lo necesario. No «mejorar» código,
   comentarios ni formato vecinos; seguir el estilo existente; el código muerto
   ajeno se menciona, no se borra. Sí se quita lo que el propio cambio dejó sin
   uso. Cada línea cambiada debe poder justificarse con el encargo.
4. **Metas verificables.** Convertir el encargo en una comprobación («escribir la
   prueba que reproduce el fallo y hacerla pasar») y repetir hasta que pase. En
   tareas de varios pasos, anotar un plan breve con la comprobación de cada paso.

**Excepción: scripts que escriben en QuickBooks.** La guía original pide no
manejar errores de «escenarios imposibles». Aquí no aplica a nada que escriba en
QuickBooks, y menos en la empresa real: los candados defensivos (respuestas
perdidas o ambiguas de la API, cambios ajenos entre la lectura y la escritura,
reanudación tras un corte, huella del plan, manifiesto y reversión) son
requisito, como exigió la auditoría de Astra al PR #23. Ante la duda entre un
candado de más y uno de menos, va el de más.
