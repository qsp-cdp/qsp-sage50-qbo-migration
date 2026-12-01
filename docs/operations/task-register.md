# Registro de tareas de la migración

Cada fila: tarea, estado (pendiente / en curso / en revisión / integrado /
cargado en sandbox / cargado en real), PR y SHA, evidencia, siguiente paso, fecha.

| Tarea | Estado | PR / SHA | Evidencia | Siguiente paso | Fecha |
|---|---|---|---|---|---|
| Montar el modelo de T3 Code | integrado | PR #1 `65c592d`, PR #2, PR #3 `d34e7f5` | proyecto T3 con copia de lectura y de escritura (2026-12-01) | corregir hallazgos de la auditoría de prueba | 2026-12-01 |
| Auditoría de prueba en T3 Code | en curso | este PR | `docs/auditorias/2026-12-01-prueba-t3code.md` (Astra: no apto; Gemini: pendiente de leer) | leer el dictamen de Gemini; corregir hallazgos 2, 3 y 5 (el 1 quedó resuelto) | 2026-12-01 |
| Separar la instancia de T3 Code de la del CDP | pendiente | — | decisión de Isaac del 2026-11-30 | — | 2026-12-01 |
| Conectar sandbox de QBO | preparado | — | código en archivos del proyecto (`qbo-sandbox/`) | Isaac ejecuta con su secreto | 2026-11-23 |
| Reglas de fusión de clientes | pendiente de firma | — | `revision-duplicados-arranque.xlsx` (fuera del repo) | Firma de Isaac | 2026-11-23 |
| Mapeo del plan de cuentas | pendiente | — | — | — | 2026-11-23 |
| Saldos iniciales al 31 dic | pendiente | — | — | — | 2026-11-23 |
| Factura de prueba con HKA | pendiente | — | — | Antes del 18 dic | 2026-11-23 |
