# Registro de tareas de la migración

Cada fila: tarea, estado (pendiente / en curso / en revisión / integrado /
cargado en sandbox / cargado en real), PR y SHA, evidencia, siguiente paso, fecha.

| Tarea | Estado | PR / SHA | Evidencia | Siguiente paso | Fecha |
|---|---|---|---|---|---|
| Montar el modelo de T3 Code | integrado | PR #1 `65c592d`, PR #2, PR #3 `d34e7f5` | proyecto T3 con copia de lectura y de escritura (2026-12-01) | corregir hallazgos de la auditoría de prueba | 2026-12-01 |
| Auditoría de prueba en T3 Code | hecho | este PR | `docs/auditorias/2026-12-01-prueba-t3code.md` (Astra y Gemini: no apto) | integrar PR #5 con las correcciones y aplicar la lista de Gemini como root | 2026-12-01 |
| Separar la instancia de T3 Code de la del CDP | pendiente | — | decisión de Isaac del 2026-11-30 | — | 2026-12-01 |
| Conectar sandbox de QBO | preparado | — | código en archivos del proyecto (`qbo-sandbox/`) | Isaac ejecuta con su secreto | 2026-11-23 |
| Reglas de fusión de clientes | pendiente de firma | — | `revision-duplicados-arranque.xlsx` (fuera del repo) | Firma de Isaac | 2026-11-23 |
| Mapeo del plan de cuentas | en revisión | PR en borrador | `docs/mapeo-plan-de-cuentas.md`, `mapeo/plan-de-cuentas.csv` (195 cuentas, 90 a QBO; copia de Sage del 2026-07-23) | crear las 90 cuentas en sandbox (Isaac decidió solo las en uso) | 2026-12-02 |
| Saldos iniciales al 31 dic | pendiente | — | — | — | 2026-11-23 |
| Factura de prueba con HKA | pendiente | — | — | Antes del 18 dic | 2026-11-23 |
