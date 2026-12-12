# Consulta previa a Fable 5.2, Astra 6.3 y Gemini Carbon

Isaac, 2026-12-01: «La idea es que también actúen como Consultores. Cuando
necesitemos hacer cambios como fusionar clientes, etc. La opinión de ellos nos
puede ayudar a avanzar más rápido y más seguros.»

Isaac, 2026-12-03: «Cuando tengamos pasos decisivos o complicados, pedimos consultoría de
Fable 5.2, Astra 6.2 y Gemini Carbon. Para avanzar sin dudas.»

Desde el 2026-12-12 Astra es GPT-6.3 Astra (`gpt-6.3-astra`), que sustituye a la 6.2
([decisión](../decisions.md)). Las consultas y auditorías anteriores quedan como se hicieron.

Además de auditar después, Astra y Gemini Carbon opinan **antes** de decidir. Su
opinión es consejo: la decisión y la firma antes de tocar QuickBooks son de Isaac.

## Cuándo se consulta

Antes de decidir o programar algo de la lista de lo delicado
([reparto](reparto-modelos.md#qué-es-delicado-en-la-migración)), en particular:

- reglas de fusión o exclusión de clientes, proveedores y artículos;
- mapeo del plan de cuentas y tratamiento del ITBMS;
- cómo se calculan y cargan los saldos iniciales;
- el orden y la forma de cualquier carga en QuickBooks, real o de pruebas.

No se consulta lo rutinario ni lo ya decidido.

## Cómo

1. El proyecto de Claude redacta la consulta en
   `docs/consultas/<fecha>-<tema>.md`: la decisión pendiente, las opciones con
   su recomendación, los datos que la sostienen (solo totales y muestras sin
   nombres, nunca datos crudos de clientes) y las preguntas concretas.
2. Cada consultor responde por su cuenta, sin ver la respuesta de los otros:
   Astra 6.3 y Gemini Carbon en su propio hilo de T3 Code de solo lectura, uno
   después del otro (un solo auditor o consultor a la vez en el VPS); Fable 5.2
   como ayudante `qbo-fable` de solo lectura, en contexto nuevo (no usa el VPS).
3. Las respuestas se añaden al archivo solo después de recogerlas todas, para
   que ningún consultor lea la de otro. Con cada una: modelo, fecha y
   modo de permisos comprobado.
4. El proyecto de Claude resume coincidencias y diferencias y lleva a Isaac una
   recomendación. Lo que Isaac decida va a `docs/decisions.md` con enlace a la
   consulta.

## Límites

- Consultar no sustituye la auditoría posterior del código o la carga.
- Quien opinó en la consulta puede auditar después; la auditoría revisa lo
  hecho, no su propia opinión. Los tres tienen los dos papeles (Isaac,
  2026-12-12); cómo cuenta Fable como auditor está en
  [reparto-modelos.md](reparto-modelos.md#separación-de-familias).
- Sin secretos ni datos personales en la consulta ni en las respuestas.
