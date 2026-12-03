# Consulta: mapeo del plan de cuentas y su carga en el sandbox

Fecha: 2026-12-03. Consultores: Fable 5.2, Astra 6.2 y Gemini Carbon (regla de Isaac del
3 dic: en pasos decisivos o complicados se consulta a los tres antes de avanzar). Cada uno
responde en su propio hilo de T3 Code, de solo lectura, uno después del otro y sin ver las
otras respuestas (`docs/operations/consulta-previa.md`).

## Qué se decide

Si el mapeo de `scripts/generar_mapeo_cuentas.py` es correcto para cargarlo en la empresa de pruebas
Advanced con `qbo/crear_cuentas.py`, y qué hay que cambiar antes de usarlo en la empresa real.
Ya decidido por Isaac (no se reabre): crear solo las cuentas en uso (90 de 195).

## Material (rama `claude/project-thread-1qt4b7`, PR #8)

- `docs/mapeo-plan-de-cuentas.md`: criterios, cambios de tipo y puntos abiertos.
- `scripts/generar_mapeo_cuentas.py`: el mapeo de las 195 cuentas (diccionario `M`: tipo y
  subtipo QBO, nombre y nota) y las 90 en uso (`EN_USO`). El CSV que genera no va al repo.
- `qbo/crear_cuentas.py`: cargador (modo `plan` solo lee; `aplicar` escribe en el sandbox).

Datos: copia de Sage del 2026-07-23 (Supabase del CDP, solo lectura). 85 cuentas nuevas y 5 de
sistema renombradas; 105 sin uso no se crean. Destino: QBO Advanced, edición de EE. UU., con
ITBMS 7 % de Panamá.

## Recomendación del proyecto de Claude

Cargar el mapeo tal cual en el sandbox y corregir con lo que devuelva QBO y con esta consulta,
antes del punto de control del 18 dic.

## Preguntas

1. Las 14 cuentas por cobrar de personas y socios pasan a *Other Current Asset* porque QBO solo
   asienta facturas en una A/R. ¿Correcto, o conviene otra solución (por ejemplo, clientes)?
2. De las 21 cuentas tipo CxP de Sage solo 20000 queda como A/P; Amex como *Credit Card*;
   préstamos y planilla como pasivos. ¿Algún tipo o subtipo mal elegido?
3. ITBMS: el saldo de Sage (23100) va a una cuenta aparte porque la cuenta de impuesto que crea
   QBO no admite asientos. ¿Es así en QBO de EE. UU. con un impuesto manual del 7 %? ¿Mejor forma?
4. Inventario y costo de ventas: el saldo de Inventario debe nacer de los artículos, no de un
   asiento. ¿Qué cuenta de COGS deben usar los artículos: 50000 «Compras» o la de QBO?
5. AR y AP entran como facturas abiertas y el resto en un asiento de apertura al 31 dic 2026.
   ¿Algún riesgo con Opening Balance Equity y Utilidades Retenidas?
6. `qbo/crear_cuentas.py`: ¿algún riesgo al renombrar las cuentas de sistema, activar números
   de cuenta o repetir la carga?
7. Cualquier otra cosa que deba corregirse antes de usar este mapeo en la empresa real.

## Forma de la respuesta

Por pregunta: de acuerdo / en desacuerdo, motivo y cambio concreto propuesto. Al final, un
veredicto: «cargar en sandbox tal cual», «cargar con cambios» o «no cargar». Sin secretos ni
datos personales.

## Respuestas

Recogidas el 2026-12-03 desde T3 Code, cada consultor sin ver las otras respuestas. Las tres
dicen **«cargar con cambios»**. Fable leyó los archivos en la copia de lectura (4cfc46a); a Astra
y Gemini se les pegó el mismo material en el mensaje, sin herramientas (decisión de Isaac del
3 dic, porque en modo Supervised pedían aprobar cada comando de lectura). Texto completo en el
VPS, `/tmp/consulta-plan-cuentas/`; aquí va el resumen fiel.

| Consultor | Modelo y modo | Hora (UTC) | Veredicto |
|---|---|---|---|
| Fable 5.2 | Claude Fable 5.2 High, «Claude Revisor RO» (solo Read/Glob/Grep), Supervised | 21:22–21:27 | cargar con cambios |
| Astra 6.2 | GPT-6.2-Astra High, Codex, Supervised, sin herramientas | 22:05–22:07 | cargar con cambios |
| Gemini Carbon | Gemini 4 Carbon High, Antigravity, Supervised, sin herramientas | 22:11–22:19 | cargar con cambios |

**Coinciden los tres**: CxC de personas fuera de la A/R (subtipo según quién debe y plazo);
CxP bien repartidas, 23300 a revisar con el contador; ITBMS: QBO de EE. UU. no tiene crédito
fiscal en compras, hace falta una cuenta para el ITBMS de compras y probar en sandbox la tasa
personalizada y si su cuenta admite asientos; una sola cuenta de costo, la de QBO renombrada a
50000, no «Compras»; documentos abiertos sin ITBMS contra contrapartida de migración y Opening
Balance Equity en 0,00; Utilidades Retenidas sin duplicar el resultado de 2026; el cargador
debe bloquear ante conflictos o cuentas de sistema ausentes o ambiguas, detenerse si no activa
los números y verificar cada cuenta al final; recalcular la selección con el corte; quitar del
código los nombres de personas.

**Solo uno**: Fable: respaldo antes de escribir, renombrar 23110, 23400 y 62500, no activar
multimoneda, depreciación y multas como *Other Expense* a confirmar. Astra: probar una venta de
100 al 7 % en el mayor y en el centro de impuestos; separar la porción corriente de préstamos.
Gemini: la actualización de *Account* sin `sparse` (enviar el objeto completo); cuentas puente
50003 y 99999 al balance; Fondos por Depositar como cuenta de sistema; activar inventario antes
de cargar; incluir cuentas anuales sin movimiento (66060, aduanas, 40500) si se usarán en 2027.

**Aplicado** (commit siguiente a 4cfc46a): todo lo coincidente que toca el sandbox, más el
respaldo, los renombres, la actualización completa, las cuentas puente y Fondos por Depositar.
**Pendiente para la empresa real**: diseño del ITBMS y de los saldos iniciales ensayado en
sandbox, puntos del contador y selección recalculada al corte (`docs/mapeo-plan-de-cuentas.md`).
**Para Isaac**: si se añaden ya 66060, 50016, 50025 y 40500 aunque no tengan movimiento.
