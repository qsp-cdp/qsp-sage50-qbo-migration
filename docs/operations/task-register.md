# Registro de tareas de la migración

Cada fila: tarea, estado (pendiente / en curso / en revisión / integrado /
cargado en sandbox / cargado en real), PR y SHA, evidencia, siguiente paso, fecha.

| Tarea | Estado | PR / SHA | Evidencia | Siguiente paso | Fecha |
|---|---|---|---|---|---|
| Montar el modelo de T3 Code | integrado | PR #1 `65c592d`, PR #2, PR #3 `d34e7f5`, PR #5 `808a464` | proyecto T3 con copia de lectura y de escritura; lista de Gemini instalada por root e inmutable (2026-12-02, salida del script vista en captura de Isaac) | comprobar en la próxima auditoría que Gemini arranca con la lista bloqueada | 2026-12-02 |
| Auditoría de prueba en T3 Code | integrado | PR #4 `a1d0c32` | `docs/auditorias/2026-12-01-prueba-t3code.md` (Astra y Gemini: no apto; correcciones en PR #5) | quedan G5 (credenciales de GitHub de `codex` compartidas) y G8 (documentos, baja) | 2026-12-02 |
| Separar la instancia de T3 Code de la del CDP | pendiente | — | decisión de Isaac del 2026-11-30; resuelve también G5 | plan de separación | 2026-12-02 |
| Conectar sandbox de QBO | hecho | PR #7 `b85b13f`, PR #9 `6569342`, este PR | conectado desde el VPS (usuario codex) a «Advanced Sandbox Company US b028»; `empresa` respondió nombre y país US (2026-12-03); secreto rotado el mismo día | Isaac guarda el secreto con `guardar-secreto` y aplica la lista nueva de Gemini como root | 2026-12-03 |
| Reglas de fusión de clientes | pendiente de firma | — | `revision-duplicados-arranque.xlsx` (fuera del repo) | Firma de Isaac | 2026-11-23 |
| Mapeo del plan de cuentas | cargado en sandbox | PR #8 `1fe9a8c`, PR #11 | 92 de 92 cuentas correctas en «Advanced Sandbox Company US b028», 0 errores de la API (`qbo/crear_cuentas.py aplicar`, 2026-12-04; respaldo previo en `~/.qsp-qbo/respaldos/` de `codex`); números de cuenta activados a mano; depreciación acumulada como subcuentas de su activo | comprobar en el sandbox ITBMS (13100, 23100), puentes y asiento de apertura; decidir si se añaden 66060, 50016, 50025 y 40500 | 2026-12-04 |
| Claves de producción de Intuit para la empresa real | hecho | — | 9 dic: Intuit habilitó producción de «Test App»; redirect `https://quickservicepanama.com/pages/qbo-conectado`; client ID, secreto y tokens en `~/.qsp-qbo/produccion/` del VPS; `qbo/qbo_produccion.py` (solo lectura) conectado y `empresa` devolvió Quick Service Supplies, PA | Escribir en la empresa real: script aparte, consulta a los tres modelos, ensayo en sandbox y «envíalo» de Isaac | 2026-12-09 |
| Conciliar con la empresa real existente | en curso | — | lectura del 3 dic: 157 cuentas y 983 clientes de un intento fallido (Isaac: «podemos empezar de cero»), moneda PAB (cambiada a USD por Isaac el 10 dic), impuesto en Panamá, una sola empresa destino (ver `docs/mapeo-plan-de-cuentas.md`) | purga de Intuit descartada (más de 60 días); procedimiento en `docs/limpieza-empresa-real.md`, consulta en `docs/consultas/2026-12-04-limpieza-empresa-real.md`; ensayo en sandbox hecho (10-11 dic), plan real sin bloqueos (11 dic, conserva 347, 315 y 346); falta el «envíalo» de Isaac | 2026-12-11 |
| Saldos iniciales al 31 dic | pendiente | — | — | — | 2026-11-23 |
| Factura de prueba con HKA | pendiente | — | — | Antes del 18 dic | 2026-11-23 |
| Adoptar el esquema de trabajo del CDP | en revisión | PR #28 | 12 dic: todo desde T3 Code y todo revisado, Claude orquesta T3 directamente, Fable, Astra y Gemini consultores y auditores | Isaac confirma los puntos del PR y da «intégralo»; luego poner la copia de lectura del VPS en main | 2026-12-12 |
