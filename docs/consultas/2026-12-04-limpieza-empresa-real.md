# Consulta: limpiar la empresa real antes de la carga

Fecha: 2026-12-04. Consultores: Fable 5.2, Astra 6.2 y Gemini Carbon (regla de Isaac del
3 dic). Cada uno responde por separado, sin ver las otras respuestas
(`docs/operations/consulta-previa.md`).

## Qué se decide

Cómo dejar la empresa real de QuickBooks Online Advanced lista para cargar desde cero el
plan de cuentas (92 cuentas) y los clientes de Sage 50. La empresa tiene restos de un intento
de migración fallido: 157 cuentas y 983 clientes, sin facturas, productos ni proveedores.
Isaac decidió (3 dic) que no hay nada que conservar. La suscripción tiene más de 60 días,
así que la purga total de Intuit no está disponible.

Ya decidido (no se reabre): empezar de cero; Sage siempre solo lectura; nada se ejecuta en
la empresa real sin el «envíalo» de Isaac.

## Material

- `docs/limpieza-empresa-real.md`: caminos A, B y C y el procedimiento C paso a paso.
- `qbo/crear_cuentas.py`: el cargador de cuentas, cuyas protecciones (empresa autorizada,
  respaldo, `plan` antes de `aplicar`, verificación) copiaría el script de limpieza.
- `docs/mapeo-plan-de-cuentas.md`, sección «La empresa real no está en blanco».

## Recomendación del proyecto de Claude

Camino C (el A quedó descartado: hay una sola empresa), ensayado antes en un sandbox
con datos de ejemplo: renombrar a un nombre neutro y desactivar clientes y cuentas, conservar
las cuentas de sistema para que el cargador las renombre, y no borrar nada salvo
transacciones, que irían aparte con su propio «envíalo».

Nota del 9 dic: la consulta se lanza hoy (Isaac: «Sí, empieza»). Desde el 9 dic el VPS lee la
empresa real en solo lectura con `qbo/qbo_produccion.py`; el script de limpieza con escrituras
está por escribir.

## Preguntas

1. ¿B o C? ¿Hay un riesgo de dejar registros inactivos en la empresa que justifique pagar
   una suscripción nueva (B)?
2. ¿Renombrar a `zz-viejo-<Id>` antes de desactivar es necesario y suficiente para evitar
   choques de nombre con lo que se cargará? ¿Y quitar el número de cuenta?
3. ¿Qué cuentas o registros creados por QBO (impuesto de ventas, funciones activas) no se
   dejan desactivar, y cómo tratarlos para que no choquen con el mapeo?
4. ¿Falta algo en el inventario del paso 1 (otras entidades o configuraciones que un intento
   de migración pudo dejar: impuesto de Panamá, campos personalizados, reglas de precios,
   listas de precios, reglas bancarias)?
5. ¿El orden (inventario, transacciones, clientes, cuentas, verificación) es correcto? ¿Qué
   condición debe detener el proceso?
6. ¿Qué comprobar en el ensayo en el sandbox antes de pedir el «envíalo»?

Responder con un veredicto («adelante», «adelante con cambios» o «no») y los cambios
concretos.

## Respuestas

Recogidas el 9 y 10 dic, cada consultor sin ver las otras respuestas. Las tres dicen **«adelante con
cambios»**. Textos completos en los archivos del proyecto de Claude,
`migracion-qbo/consulta-limpieza/respuestas/`; aquí va el resumen fiel.

| Consultor | Modelo y modo | Fecha (UTC) | Veredicto |
|---|---|---|---|
| Fable 5.2 | Claude Fable 5.2, subagente de solo lectura del proyecto de Claude | 9 dic ~22:30 | adelante con cambios |
| Astra 6.2 | `gpt-6.2-astra` por el auditor de OpenAI de la PC Gerencia, sin herramientas | 9 dic ~22:40 | adelante con cambios |
| Gemini Carbon | Gemini 4 Carbon High, Antigravity en T3 Code, Supervised, copia de lectura | 10 dic ~21:05 | adelante con cambios |

**Coinciden los tres**: camino C, no B. Nada se escribe hasta tener inventario completo y plan sin
bloqueos. Cualquier transacción, saldo, cuenta de sistema ambigua o error detiene. Renombrar libera
el nombre visible, pero no está demostrado que vaciar el número funcione: lo debe probar el ensayo
releyendo. Los clientes inactivos conservan correo, teléfono y dirección si no se borran. Hay
configuración de Advanced que la API no ve (reglas de precios, campos personalizados, reglas
bancarias): revisión en pantalla. `crear_cuentas.py` necesita un `plan` de solo lectura para la
real. El sandbox US no prueba el impuesto de Panamá: hace falta `plan` limpio sobre la real.

**Dos de tres**: parar al primer error en vez de contar y seguir (Fable, Astra); diario y reversión
probada (Fable, Astra); `crear_cuentas.py` busca el literal inglés «Cost of Goods Sold», que
fallaría en la empresa en español (Astra, Gemini); reanudar sin duplicar y respetar el límite de
peticiones (Fable, Gemini).

**Solo uno**: Fable: revocar la app del intento fallido si sigue conectada, y que nadie trabaje en la
empresa durante la limpieza; tanda de prueba de 5 clientes y 3 cuentas. Astra: Isaac aprueba la
lista de Id concreta antes de escribir; proteger el respaldo y ensayar recuperar una muestra.
Gemini: vaciar el número con actualización completa sin el campo; proveedores y empleados comparten
nombre con clientes; jerarquías de hasta 5 niveles; reintentar ante HTTP 429.

**Desfasado**: Fable y Gemini hablan de la moneda PAB; desde el 10 dic es USD por decisión de Isaac.

## Qué se cambió por la consulta

En `qbo/limpiar_empresa.py` (PR #17): todo lo de «coinciden los tres» y «dos de tres» que toca al
script, más la tanda de prueba, el diario y la reversión, el número vaciado por actualización completa
sin el campo, los proveedores activos como bloqueo (empleados y productos como aviso), el orden por
profundidad sin límite de niveles y los reintentos ante 429. Pendiente aparte: quitar el literal
inglés de `crear_cuentas.py` y darle un `plan` de solo lectura para la real; Isaac decidió el 10 dic
no borrar correo, teléfono ni dirección de los clientes inactivos (se limpia sin `--borrar-datos`).
