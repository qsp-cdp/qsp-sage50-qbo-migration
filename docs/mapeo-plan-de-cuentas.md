# Mapeo del plan de cuentas: Sage 50 → QuickBooks Online

Versión 2 — 2026-12-03, con los cambios de la consulta a Fable 5.2, Astra 6.2 y Gemini Carbon
([consulta](consultas/2026-12-03-plan-de-cuentas.md)). Propuesta para revisión de Isaac y del contador. Nada se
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
- Las cuentas que QBO ya trae se renombran y numeran, no se duplican.

Resultado de la regla: 90 de Sage en uso; 105 no se crean. Tras la consulta del 3 dic se
añaden dos cuentas que no existen en Sage (10200 Fondos por Depositar, de sistema, y 13100 ITBMS
en Compras) y la 50000 pasa a ser la cuenta de costo de QBO renombrada. **Total en QBO: 92
cuentas, 85 nuevas y 7 de sistema renombradas** (Fondos por Depositar, Cuentas por Cobrar,
Inventario, Cuentas por Pagar, Costo de Ventas, Opening Balance Equity y Utilidades Retenidas). Si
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

## Cambios tras la consulta del 3 dic (los tres consultores: «cargar con cambios»)

- **Una sola cuenta de costo**: 50000 es la «Cost of Goods Sold» de QBO renombrada a «Costo de
  Ventas» (no «Compras», que invita a llevar compras directo al costo). Es la cuenta de costo de
  todos los artículos. Hay que activar el inventario en QBO antes de cargar.
- **ITBMS en compras**: QBO de EE. UU. solo calcula impuesto en ventas. Nueva 13100 «ITBMS en
  Compras (crédito fiscal)»: se registra como línea aparte en cada factura de proveedor y se cruza
  al liquidar. La 23100 queda solo para el saldo de Sage al corte, que se paga en enero.
- **Cuentas puente al balance**: 50003 y 99999 pasan a otro activo corriente, para que un saldo
  pendiente no se cierre contra utilidades.
- **Fondos por Depositar** (10200): la cuenta de QBO para cobros aún no depositados, numerada.
- **Nombres**: 23110 «Impuestos Municipales por Pagar»; 23400 y 62500 llevan «(pasivo)» y
  «(gasto)». Los nombres de personas salen del código: la 11100 se llama «CxC Préstamo a
  Tercero 11100» y el nombre real se pone a mano en QBO si hace falta.
- **Cargador**: no escribe nada si hay bloqueos (cuenta de sistema ausente o ambigua, choque de
  número o nombre, también con cuentas inactivas); se detiene si no puede activar los números;
  guarda un respaldo antes de escribir; renombra con actualización completa; y al final compara
  cada cuenta por número, nombre, tipo, subtipo y estado.

## Reglas para los saldos iniciales (de la consulta; se ensayan en el sandbox)

1. Opening Balance Equity debe quedar en **0,00** al terminar: es la prueba de cuadre.
2. Facturas abiertas de clientes y proveedores: una línea por el saldo pendiente, sin ITBMS,
   con fecha y vencimiento originales, contra una contrapartida de migración que no toque
   ingresos, gastos, impuesto ni existencias. Su ITBMS ya está en el saldo de la 23100.
3. Inventario: cantidades y costo por artículo al 31 dic 2026; su suma debe cuadrar con la 12000
   (la empresa real usa costo promedio, MAC; el sandbox debe configurarse igual). El asiento de apertura excluye 11000, 12000 y 20000.
4. Asiento de apertura solo con cuentas de balance; Utilidades Retenidas = 39005 + resultado de
   2026, una sola vez. Año fiscal desde enero y cierre de libros al 31 dic 2026.
5. Conciliar la antigüedad de Sage contra todas las cuentas tipo CxC y CxP, no solo 11000 y 20000.
6. La selección de cuentas se recalcula con la extracción del corte (no con la copia de julio).
7. No activar la nómina de QBO (es de EE. UU.) ni la multimoneda (no se puede desactivar).

## La empresa real no está en blanco (lectura del 3 dic, solo mirando)

Se leyó la configuración de la empresa real (Id. terminado en 2705) sin cambiar nada:
QBO Advanced suscrito; dirección y ubicación del impuesto en Panamá; moneda base balboa
(PAB) con multidivisa desactivada; año fiscal desde enero, devengo; reglas de precios e
inventario activados, costo promedio (MAC); idioma español. **Ya tiene 157 cuentas y 983
clientes**, y ninguna factura, producto ni proveedor. Se creyó ver una segunda empresa con el
mismo nombre; era la pantalla del conector repitiendo la misma.

Consecuencias para el plan (no se toca la empresa real; se sigue ensayando en el sandbox):

1. **Cuál es la empresa destino.** Una sola, la terminada en 2705 (la «segunda» era la
   pantalla del conector repitiendo la misma).
2. **Las 92 cuentas no se cargan en blanco.** Hay que conciliarlas con las 157 existentes:
   cuáles ya están (por número, nombre y tipo), cuáles sobran y cuáles faltan.
   `qbo/crear_cuentas.py plan` ya se detiene ante choques de número o nombre; para la real
   hará falta un inventario de esas 157 cuentas y una tabla de equivalencias.
3. **Los 983 clientes.** Saber quién los cargó y de dónde antes de decidir si se conservan,
   se emparejan con los de Sage o se reemplazan; afecta a la fusión de clientes.
4. **Moneda.** Resuelto el 10 dic: Isaac cambió la moneda base de la real a USD, igual que el
   sandbox (ver `docs/decisions.md`). Texto anterior: la real estaba en PAB y el sandbox es US en USD. PAB y USD van a la par, pero
   los informes, plantillas y el ensayo deben contar con la diferencia; ver si el sandbox
   puede ponerse en PAB.
5. **ITBMS.** Con la ubicación del impuesto en Panamá, el impuesto de ventas puede
   configurarse distinto del sandbox US (el supuesto de que la cuenta de impuesto no admite
   asientos y el tratamiento de 13100 se revisan en la real).
6. **Inventario.** Costo promedio, igual que debe configurarse el sandbox.

**Aclaración de Isaac (3 dic):** esas cuentas y clientes son de un intento de migración
fallido; se puede empezar de cero. Limpiar la empresa real es irreversible: no se hace sin
consulta a los tres modelos y el «envíalo» de Isaac sobre un procedimiento escrito.
Caminos a evaluar:

- ~~Usar la segunda empresa~~: descartado; Isaac comprobó que solo hay una (3 dic).
- **Purgar esta empresa.** Según la ayuda de Intuit (US), la purga (`purgecompany`) solo
  está disponible si la suscripción tiene menos de 60 días; si no, la alternativa que da
  Intuit es una suscripción nueva. Por comprobar si aplica a esta empresa y a la edición
  Advanced: https://quickbooks.intuit.com/learn-support/en-us/help-article/intuit-subscriptions/delete-data-start-quickbooks-online/L0cpXkDlh_US_en_US
- **Limpiar a mano** lo que se pueda: clientes y cuentas sin movimientos se pueden
  inactivar o borrar, pero las cuentas inactivas siguen ocupando número y nombre (el
  cargador las trata como choque), y las de sistema no se borran.

Los puntos 2, 3 y 5 son decisivos: pasan por la consulta de los tres modelos antes de
cualquier carga en la real.

## Lo que falta comprobar en el sandbox

- Que QBO acepta todos los `AccountSubType` del CSV y el número `50005.1`.
- Crear las 92 cuentas por API en el sandbox (`qbo/crear_cuentas.py`).
- ITBMS: una venta de prueba de 100 al 7 % con tasa personalizada; ver los 7 en el mayor y en el
  centro de impuestos; probar si la cuenta del impuesto admite asientos.
- Un artículo con cantidad inicial, una venta y el cargo a 50000.

## Resultados en el sandbox (4 dic)

- Plan de cuentas cargado: 92 de 92, 0 errores (números de cuenta activados a mano; 17000,
  17100 y 17200 como subcuentas de 15000, 15100 y 15200; 71000 con subtipo
  `OfficeGeneralAdministrativeExpenses`).
- ITBMS en compras: factura de proveedor de 100 + 7 a la 13100, total 107. Funciona.
- Inventario: vender 1 unidad de costo 5 bajó Inventario en 5 y dejó 9 en existencia. Funciona.
- **La cuenta de impuesto de QBO sí admitió un asiento** (la de Arizona del sandbox; el asiento se
  borró). La decisión 4 suponía lo contrario. No cambia nada por ahora: llevar el saldo de Sage a
  la 23100 sigue siendo válido y lo separa de lo que QBO calcula. Lo que se abre es si conviene
  llevarlo directo a la cuenta de ITBMS de QBO para liquidarlo desde el centro de impuestos; se
  decide con el contador y la consulta, y se repite la prueba con la cuenta del ITBMS.
- ITBMS en ventas: pendiente de repetir (fallo del script al buscar la agencia, ya corregido).

## Para el contador (de la consulta)

23300 «Deprec. Acum. por pagar» se reclasifica en Sage antes del corte; plazo de 11100 y 11101;
depreciación y multas como *Other Expense* o gasto; ventas exentas o clientes que retienen
ITBMS; préstamos de socios a largo plazo como `ShareholderNotesPayable` si entran al corte.
