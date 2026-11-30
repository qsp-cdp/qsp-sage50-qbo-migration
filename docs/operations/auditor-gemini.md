# Segunda auditoría: Gemini Carbon

Decisión de Isaac del 2026-11-30: lo delicado lo auditan Astra y Gemini Carbon.

## Dónde corre (por comprobar)

T3 Code carga los roles de `.codex/agents/`, que son de modelos GPT; no está
comprobado que pueda lanzar Gemini Carbon. Mientras no se compruebe, la
propuesta es ejecutarlo con la herramienta de línea de comandos de Gemini en el
VPS, en una copia de trabajo propia fijada al commit auditado y en modo que no
permita escribir ni ejecutar comandos sin aprobación. Antes de la primera
auditoría hay que comprobar y anotar aquí: modelo efectivo, modo de permisos y
consumo de memoria.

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
