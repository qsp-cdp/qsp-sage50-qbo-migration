# Plan de acción: de Sage 50 a QuickBooks Online Advanced

Versión 1 (borrador para consulta) — 2026-12-14. Sustituye al plan del 23 nov
(Claude Doc KqnbCeP3qZFkDfTS3BhCeh), que quedó desactualizado. Redactado por el proyecto
de Claude a partir del repo (main `e69dd50`), `docs/decisions.md` y el estado de la
empresa real verificado hoy. Lo que es propuesta y no decisión de Isaac va marcado
**(propuesta)**.

## 1. Meta y fechas fijas

| Hito | Fecha | Origen |
|---|---|---|
| Punto de control (go/no-go intermedio) | vie 18 dic 2026 | plan del 23 nov |
| Último día de operación en Sage | jue 31 dic 2026 | decisión de Isaac |
| Primer día de facturación en QBO | lun 4 ene 2027 | decisión de Isaac |
| Plan B: corte alterno | dom 31 ene 2027 (operación en QBO desde lun 1 feb) | plan del 23 nov |
| Vence el certificado digital de la empresa ante HKA | 17 ene 2027 | aviso de HKA, 14 dic |

Feriados en Panamá en el periodo: 20 dic (duelo nacional, cae domingo), 25 dic, 1 ene,
9 ene (cae sábado). Quedan **13 días hábiles** entre hoy y el 31 dic.

Alcance (decidido): solo saldos iniciales al 31 dic 2026, no historial. El historial queda
en Sage 2021 para consulta (instalado, solo lectura).

## 2. Estado al 14 dic

Hecho:

- Empresa real «Quick Service Supplies» (QBO Advanced, edición US, idioma español) limpia y
  verificada hoy: 983 clientes del intento fallido, todos inactivos; 158 cuentas, 9 activas
  (4 de sistema: 347 Inventario, 315 Ganancias acumuladas, 346 Costo de ventas y 422, segunda
  «Ganancias acumuladas» que QBO no deja tocar; 3 de banca en línea: 295 Activo no
  categorizado, 299 y 302; más 421 y 423); 0 transacciones. Siguen activos 2 artículos
  que usan la 421, 4 plazos de pago y 4 métodos de pago. Moneda base USD, multidivisa apagada
  (no se activa nunca). Costeo promedio (MAC) ya fijado. Reglas de precio activadas.
- Conexión a la empresa real por la app propia (claves de producción de Intuit, 9 dic);
  `qbo/qbo_produccion.py` lee; `qbo/limpiar_empresa.py` escribió con candados (huella de
  plan, manifiesto, diario, revertir, conciliar), auditado por Astra y Gemini.
- Sandbox Advanced con el plan de 92 cuentas cargado (4 dic) y prueba de ITBMS 7 %
  (impuesto manual; compra a 13100; venta con 7 de impuesto; el inventario descarga costo).
- Mapeo del plan de cuentas: 92 cuentas, con dictamen de los tres consultores (3 dic).
- Criterio de clientes aprobado (23 nov): lista corta de arranque (factura en 2026, saldo
  abierto o institucional), unos 5,100; la reserva 2025 (unos 2,700) queda para después.
- Consulta a HKA enviada hoy (ticket 82507). Hoy facturan con un módulo de Best Software
  integrado a Sage 50.

Pendiente (todo lo que falta para operar):

- Factura fiscal desde QBO (HKA): sin respuesta; **no está confirmado que exista un módulo
  QBO de HKA**. Un tercero (MC Technologies Panamá) ofrece integración QBO–PAC HKA a la medida.
- Copia fresca y completa de Sage (la del staging es del 23 jul; el feed horario no trae RUC,
  DV ni tipo de cliente).
- Firmas de Isaac: reglas de fusión de clientes (los 40 de mismo RUC en el arranque) y hoja de
  71 pares dudosos; lista de proveedores; lista de artículos.
- Cargadores para la empresa real: cuentas (adaptar `crear_cuentas.py`: usar 315, dejar fuera
  422, decidir 421/423 y los 2 artículos), clientes, proveedores, artículos con ITBMS,
  saldos iniciales.
- Contador: revisar saldos que no se mueven desde 2019, ITBMS por pagar, asientos con fecha
  futura que Sage ya tiene hasta el 31 dic, y firmar la conciliación de apertura. **No hay
  aún contador con fechas reservadas.**
- Plantilla de factura con teléfono o correo del cliente (requisito del CDP), usuarios,
  capacitación del equipo (guía del 3 dic), Shopify y feed del CDP desde QBO.

## 3. Principios que no cambian

1. Sage siempre solo lectura. Extracciones con Sage cerrado (si no, Btrieve 161).
2. Sandbox libre. **Cada escritura en la empresa real**: script con candados (huella, manifiesto,
   diario, revertir), ensayo en sandbox, revisión de Sol o auditoría de Astra y Gemini en T3,
   y «envíalo» de Isaac nombrando la huella del plan. Nada va a la real revisado solo por Fable.
3. Una sola auditoría o consulta de T3 a la vez.
4. Sin datos personales en el repo ni en las consultas.
5. Lo que sea contable (saldos, ITBMS, apertura) lo firma el contador antes que Isaac.

## 4. Camino crítico

Lo que decide si el 4 ene es posible, en orden de riesgo:

1. **Factura fiscal desde QBO.** Sin un camino probado (al menos una factura de prueba en el
   ambiente demo de HKA salida de QBO), no se puede facturar en QBO el 4 ene. Es lo único que no
   controla el proyecto.
2. **Contador disponible** del 28 dic al 3 ene para la balanza y la firma de apertura.
3. **Capacidad de auditoría**: cada cargador a la real necesita ensayo y auditoría. La limpieza
   tomó 5 días (9 al 14 dic) con varias rondas. Quedan cinco cargadores.
4. **Datos de clientes**: RUC, DV, tipo y dirección desglosada (provincia, distrito,
   corregimiento) que exige HKA; Sage no tiene la dirección desglosada (2,778 del arranque sin
   ciudad; 691 sin dirección).

## 5. Pasos, en orden

Cada paso: quién hace, quién firma, dependencias y cómo se verifica.

### Fase A — Decisiones y datos frescos (lun 14 a mié 16 dic)

| # | Paso | Hace | Firma | Depende de | Verificación |
|---|---|---|---|---|---|
| A1 | Dictamen de los tres consultores sobre este plan | Claude orquesta | Isaac decide | — | tres respuestas independientes |
| A2 | Seguir a HKA: respuesta al ticket 82507; si no hay respuesta el 16 dic al mediodía, Isaac llama. Pedir: ¿módulo QBO o API?, ambiente DEMO, plazo, costo, cómo vuelve el CUFE a QBO. En paralelo, pedir cotización a MC Technologies **(propuesta)** | Isaac; Claude prepara preguntas | Isaac | — | respuesta escrita con fecha de activación |
| A3 | Renovar el certificado digital (vence 17 ene) y avisar a HKA | Isaac | Isaac | — | certificado nuevo instalado |
| A4 | Reservar al contador: revisión de cuentas sin movimiento, ITBMS y asientos futuros (esta semana) y firma de apertura (2 y 3 ene) | Isaac | — | — | fechas confirmadas |
| A5 | Extracción completa de Sage, una noche con Sage cerrado (`extract.ps1` de `qsp-cdp-docs`, citado por SHA), y recálculo de la lista corta de clientes, artículos y proveedores | Claude en el SERVIDOR; Isaac cierra Sage | — | noche elegida por Isaac | conteos por tabla contra Sage; balanza de comprobación de Sage cuadra en 0 |
| A6 | Firmas de datos: fusión de los mismo RUC; hoja de 71 dudosos; proveedores que migran (de 226); artículos que migran (activos o con existencia, unos 1,300) | Claude prepara; Isaac | Isaac | A5 | hojas firmadas fuera del repo (PII) |
| A7 | Decidir dónde viven en QBO RUC, DV, tipo de cliente y contribuyente, y dirección desglosada (campos personalizados de Advanced, campos estándar o tabla del CDP que use el puente a HKA), probado en sandbox por API | Claude | Isaac, tras A2 | A2 | cliente de prueba en sandbox con los campos leídos por API |

### Fase B — Cargadores y ensayos en sandbox (mar 15 a vie 18 dic)

Un solo módulo común de escritura (los candados de `limpiar_empresa.py`: huella, manifiesto,
diario, reanudar, conciliar, revertir) y cargadores finos encima, para que la auditoría
profunda sea una sola y las siguientes sean del delta **(propuesta)**.

| # | Paso | Verificación en sandbox |
|---|---|---|
| B1 | Cuentas para la real: `crear_cuentas.py` con 315 como Ganancias acumuladas, sin 422, con 347 y 346 renombradas; destino de 421, 423 y los 2 artículos activos | plan sin bloqueos contra el inventario real (solo lectura); 92 de 92 en sandbox |
| B2 | Clientes: lista corta firmada, nombres únicos (sufijo «(Cliente)» si chocan con proveedor), correo o teléfono, plazo, nivel de precio, impuesto, campos fiscales (A7) | conteo, 0 DisplayName repetidos, muestra de 30 revisada contra Sage |
| B3 | Proveedores firmados | conteo y muestra |
| B4 | Artículos: tipo inventario o servicio, SKU, precios (nivel 2 como regla de precio), cuenta de ingreso, costo e inventario, ITBMS gravado o exento; **sin cantidades** | conteo; venta de prueba con ITBMS 7 % y otra exenta |
| B5 | Saldos iniciales (ver sección 6) | **ensayo general con la balanza al 30 nov**: balance de QBO = balanza de Sage al 30 nov, cuenta por cuenta; antigüedad de CxC y CxP iguales; valor de inventario igual |
| B6 | Plantilla de factura en español con teléfono y correo; usuarios y permisos | factura de prueba en PDF |

Cada cargador: revisión de Sol (rutina) y auditoría de Astra y Gemini en T3 (delicado:
B2, B4 y B5), en serie.

**Punto de control vie 18 dic.** Se sigue con el 31 dic solo si:

1. HKA (o un tercero) confirmó por escrito un camino QBO→HKA con fecha de activación antes del
   28 dic, y hay ambiente DEMO para probar.
2. Cargadores B1 a B4 auditados y ensayados en sandbox.
3. Ensayo de saldos al 30 nov cuadrado (o con diferencias explicadas por el contador).
4. Contador reservado para el 2 y 3 ene.
5. Firmas A6 hechas.

Si falla (1) se activa el plan B (sección 8); si fallan (2) a (5) pero (1) está, se puede
dar un plazo hasta el mar 22 dic **(propuesta)**.

### Fase C — Maestros en la real y preparación (sáb 19 a mié 23 dic)

| # | Paso | Firma | Verificación |
|---|---|---|---|
| C1 | Cargar en la real, en este orden: cuentas → proveedores → clientes → artículos (sin cantidades). Cada uno con su plan y «envíalo» | Isaac por carga | `verificar real --huella`; conteos; muestra |
| C2 | Integración HKA en el ambiente DEMO: 10 facturas de prueba (gravada, exenta, mixta, gobierno con CPBS, nota de crédito) | Isaac | CUFE y PDF devueltos; datos fiscales correctos |
| C3 | Capacitación con el sandbox: facturar, cobrar, comprar, nota de crédito, ajuste de inventario (guía del 3 dic) | Isaac | cada usuario emite una factura de práctica |
| C4 | Decidir Shopify→QBO (conector o eBridge) y el feed QBO→CDP; si no llegan, plan manual de enero (ventas de Shopify por asiento diario; conversiones a Meta y Google desde Shopify) | Isaac | decisión escrita |

### Fase D — Puente y congelamiento (jue 24 a jue 31 dic)

| # | Paso | Verificación |
|---|---|---|
| D1 | Todo cliente, artículo o proveedor nuevo en Sage se anota y se carga en QBO en tandas (24, 28 y 30 dic) | delta de la extracción contra la real = 0 |
| D2 | Contador confirma o anula los asientos con fecha futura que Sage ya tiene hasta el 31 dic | lista firmada |
| D3 | Sin ventas con existencia negativa desde el 28 dic; medir a diario | existencias negativas = 0 el 31 |
| D4 | Decisión final de ir (lun 28 dic): punto de control con los mismos criterios más la factura de prueba de C2 | sí/no de Isaac |
| D5 | 31 dic: última factura en Sage; conteo físico; reportes finales de Sage (balanza, antigüedad de CxC y CxP, valor de inventario por artículo, ITBMS) en PDF y CSV | reportes guardados fuera del repo |

### Fase E — Corte y apertura (vie 1 a dom 3 ene)

| # | Paso | Firma | Verificación |
|---|---|---|---|
| E1 | Extracción final de Sage con Sage cerrado | — | balanza extraída = reporte de Sage |
| E2 | Generar el plan de saldos y ensayarlo en sandbox | — | mismas comprobaciones que B5 |
| E3 | Cargar saldos en la real (sección 6) | contador y luego «envíalo» de Isaac | QBO = Sage al 31 dic, cuenta por cuenta; Opening Balance Equity = 0 |
| E4 | Firma de apertura del contador e Isaac | contador, Isaac | acta |

### Fase F — Arranque (desde lun 4 ene)

- Se factura en QBO. Sage queda instalado solo para consulta.
- Primera semana: revisión diaria de facturas emitidas contra HKA, cobros, inventario negativo
  y ITBMS.
- Ajustes del cierre de diciembre que haga después el contador: asiento en QBO con fecha 31 dic.
- Enero: Shopify y feed del CDP si quedaron pendientes; renovación del certificado ya hecha.

## 6. Saldos iniciales: método propuesto

**(propuesta, pendiente del contador)**. Fecha de apertura: 31 dic 2026.

1. **Cuentas por cobrar**: una factura abierta por cada documento con saldo en la antigüedad de
   Sage, con su número, fecha y vencimiento originales, a un artículo de servicio «Saldo inicial
   CxC» sin impuesto, contra Opening Balance Equity. No se emiten ante HKA (ya se emitieron en
   Sage).
2. **Cuentas por pagar**: una factura de proveedor abierta por documento, contra Opening Balance
   Equity.
3. **Inventario**: cantidad y costo promedio por artículo al 31 dic, como cantidad inicial del
   artículo con fecha 31 dic (o un ajuste de inventario), para que el valor nazca de los artículos.
4. **Resto del balance** (bancos, activos fijos y depreciación, préstamos, ITBMS por pagar,
   planilla por pagar, capital): un asiento de apertura al 31 dic contra Opening Balance Equity.
   Las cuentas de CxC, CxP e inventario no se tocan en el asiento.
5. **Cierre**: Opening Balance Equity se lleva a 0 contra Ganancias acumuladas (315). El
   resultado de 2026 queda dentro de Ganancias acumuladas.
6. Bancos: el saldo de libros al 31 dic; los cheques en tránsito se listan para conciliar en enero.

## 7. Riesgos

| Riesgo | Prob. | Impacto | Respuesta |
|---|---|---|---|
| HKA no tiene camino QBO a tiempo | alta | no se factura el 4 ene | A2 con dos proveedores; decidir el 18 y el 28 dic; plan B |
| Contador no disponible en fin de año | media | apertura sin firma | A4 esta semana |
| Auditorías lentas | media | cargadores sin aprobar | módulo común; Sol para rutina; Astra y Gemini solo en B2, B4 y B5 |
| Datos fiscales incompletos (sin RUC, DV o dirección desglosada) | alta | HKA rechaza facturas | consumidor final para los que no tienen RUC; completar al facturar; lista de faltantes para el equipo |
| Clientes y artículos creados en Sage durante diciembre | segura | QBO incompleto | tandas D1 |
| Existencias negativas al 31 dic | media | costo de inventario mal | D3 |
| Asientos con fecha futura en Sage | segura | balanza alterada | D2 |
| QBO de EE. UU.: una tasa de impuesto por transacción | baja | facturas con ITBMS mixto | gravado y exento por línea con la misma tasa; probar en B4 |
| T3 Code mata procesos largos | media | carga interrumpida | tandas cortas en primer plano; diario y reanudar |
| Feed del CDP deja de ver ventas | alta | Meta y Google sin conversiones | C4 |

## 8. Plan B

- **B1 (recomendado si falla la factura fiscal)**: se corta el 31 ene. Enero se factura en Sage
  como hoy. Los maestros ya cargados en QBO se mantienen y se actualizan con tandas; el ensayo de
  saldos se repite con la balanza al 31 dic. Costo: un mes más de doble mantenimiento de
  maestros.
- **B2 (no recomendado)**: QBO desde el 4 ene para todo menos la factura fiscal, emitida en el
  portal de HKA y registrada después en QBO. Unas 45 facturas al día a mano: riesgo alto de
  errores y diferencias.
- Si el 31 ene tampoco es posible, la siguiente fecha natural es el cierre de un trimestre (31 mar).

## 9. Decisiones que necesita Isaac

1. ¿Aprueba este plan y el punto de control doble (18 y 28 dic)?
2. Contador: quién y qué días.
3. Noche para la extracción completa de Sage (esta semana).
4. Pedir cotización a MC Technologies en paralelo a HKA.
5. Firmas de datos de A6.
6. Plan B elegido de antemano: B1.
