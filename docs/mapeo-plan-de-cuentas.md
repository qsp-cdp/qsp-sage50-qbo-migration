# Mapeo del plan de cuentas: Sage 50 → QuickBooks Online

Versión 1 — 2026-12-02. Propuesta para revisión de Isaac y del contador. Nada se
ha creado todavía en QuickBooks (ni sandbox ni empresa real).

El mapeo vive en `scripts/generar_mapeo_cuentas.py`: el diccionario `M` (tipo, subtipo,
nombre y nota de cada una de las 195 cuentas) y `EN_USO` (las 90 que pasan a QBO). La tabla
completa `mapeo/plan-de-cuentas.csv` se genera con ese script y el volcado de actividad de
Sage; no va al repo porque `.gitignore` excluye todo CSV.

## De dónde salen los datos

- Plan de cuentas: `sage_qbo.raw_chart` en el Supabase del CDP, copia completa de
  Sage del 2026-07-23 (195 cuentas, ninguna marcada inactiva en Sage).
- Actividad por cuenta: `sage_qbo.raw_jrnlrow` (filas que van al mayor; suman 0,00,
  el libro cuadra). «Movimientos 12 m» cuenta del 2025-07-24 al 2026-07-23.
- Todo leído en solo lectura. No se tocó Sage.

Ojo: es una copia de julio. Antes del corte se repite con la extracción fresca
(Sage cerrado) y la balanza de comprobación al 31 dic 2026 manda sobre esta tabla.

## Regla propuesta: qué cuentas se crean

Como solo se migran saldos (no historial), en QBO se crean únicamente las cuentas
que se usan:

- Cuentas de balance: se crean si tienen saldo o movimiento en los últimos 12 meses.
- Cuentas de resultados: se crean si tuvieron movimiento en los últimos 12 meses.
- Cinco cuentas ya existen en QBO y solo se renombran: Cuentas por Cobrar,
  Inventario, Cuentas por Pagar, Opening Balance Equity y Utilidades Retenidas.

Resultado: **85 cuentas nuevas + 5 de sistema = 90 en QBO; 105 no se crean.** Si
una cuenta «no crear» tiene saldo en la balanza del 31 dic, pasa a «crear».
Cualquier cuenta que falte se puede añadir después en QBO en un minuto.

Se conservan los números de Sage (QBO permite hasta 7 caracteres; hay que activar
«Usar números de cuenta» en la configuración de la empresa).

## Cambios de tipo que impone QuickBooks

1. **Una sola cuenta por cobrar real.** QBO asienta toda factura en la cuenta A/R
   principal; no deja elegir otra. Las 14 «cuentas por cobrar» de personas o socios
   de Sage (11010 a 11400) pasan a *Other Current Asset* (préstamos a terceros o a
   accionistas). PayPal (14701) pasa a *Bank*.
2. **Una sola cuenta por pagar real.** De las 21 cuentas tipo CxP de Sage, solo la
   20000 es A/P en QBO. Amex (20005) pasa a tarjeta de crédito; préstamos a pasivo
   corriente o largo plazo; Seguro Social, Seguro Educativo, ISR y Riesgo Profesional
   (23111 a 23114) a impuestos de planilla por pagar.
3. **AR y AP entran por documento, no por asiento.** El saldo de cuentas por cobrar
   se carga como facturas abiertas por cliente y el de cuentas por pagar como
   facturas de proveedor abiertas. El resto de saldos va en un asiento de apertura
   al 31 dic 2026.
4. **Nombres únicos y sin comillas ni dos puntos.** Se renombraron los repetidos
   (Flete costo/gasto, Salarios, Cuentas por Pagar), se completaron nombres que Sage
   cortó a 30 letras y se quitó la comilla de «Pantalla Draper Diplomat 80"».

## Puntos que necesitan decisión o confirmación

1. ~~Crear solo las cuentas en uso (90) o las 195.~~ Decidido por Isaac el 2026-12-02: solo las 90 en uso.
2. **Asientos con fecha futura en Sage.** Ya hay asientos fechados hasta el
   31 dic 2026 (planilla, alquiler, cuentas por pagar, sitio web). Antes del corte
   hay que confirmar que son reales, porque entran en la balanza del 31 dic.
3. **Inventario.** El saldo de la cuenta Inventario debe salir de las cantidades y
   costos de los artículos al corte; si se mete por asiento, QBO no cuadra con las
   existencias. Se decide junto con la carga de artículos.
4. **ITBMS.** Al configurar el ITBMS 7% QBO crea su propia cuenta de impuesto y no
   permite asientos manuales en ella. El saldo de Sage (23100) va a una cuenta aparte
   «ITBMS por Pagar (saldo de Sage)» y se liquida en enero. Se comprueba en sandbox.
5. **Para el contador**: 11500 Reserva para Cuentas Malas, 15202 Hyundai Getz,
   19000 Depósitos de Garantía, 23300 «Deprec. Acum. por pagar» y 39006 Impuesto
   Complementario tienen saldo sin movimiento desde 2019 (o lo parecen). Conviene
   decidir si se ajustan en Sage antes del corte o pasan tal cual.

## Lo que falta comprobar en el sandbox

- Que QBO acepta todos los `AccountSubType` del CSV y el número `50005.1`.
- Crear las 90 cuentas por API en el sandbox y comparar la lista resultante.
- Que la cuenta de impuesto del ITBMS rechaza asientos (punto 4).
