# Segunda auditoría: Gemini Carbon

Decisión de Isaac del 2026-11-30: lo delicado lo auditan Astra y Gemini Carbon.

## Dónde corre

En el T3 Code de la migración: Isaac confirmó el 2026-11-30 que Gemini Carbon
está instalado en T3 Code. Los roles de `.codex/agents/` son de Codex (GPT), así
que para Gemini el rol va en [`GEMINI.md`](../../GEMINI.md) de la raíz y se pega
además al abrir el hilo. Antes de la primera auditoría, comprobar y anotar aquí:
nombre exacto del modelo en el selector, modo de permisos del hilo (debe ser solo
lectura) y si el hilo cargó `GEMINI.md`.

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
