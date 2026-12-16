# Plan de acción: de Sage 50 a QuickBooks Online Advanced

**Versión 3 (borrador para consulta) — 2026-12-16**; versión 2 del 2026-12-14, con el dictamen de Fable 5.2, GPT-6.3 Astra y Gemini 4 Carbon
([consulta](consultas/2026-12-14-plan-de-accion.md)). Sustituye a la versión 1 del mismo día y al
plan del 23 nov. Lo que es propuesta y no decisión de Isaac va marcado **(propuesta)**. Nada de
este plan escribe en la empresa real sin el «envíalo» de Isaac.

## Cambios de la versión 3 (15 y 16 dic)

Donde las secciones de abajo dicen «HKA» para QuickBooks, ahora es **eFactura PTY**. HKA sigue
emitiendo desde Sage hasta el corte (módulo de Best Software, que Isaac confirma que sigue funcionando).

**Factura fiscal desde QBO: eFactura PTY (IDEATI, S.A.)**

- HKA respondió el 15 dic que no tiene conector para QBO. eFactura PTY es PAC autorizado (lista de la
  DGI, Res. 201-5712) y tiene una app lista para QBO: emite al guardar la factura o nota de crédito,
  devuelve CUFE, autorización y PDF a la factura y la envía por correo al cliente.
- **Probado en la empresa real el 15 dic**, en modo prueba de eFactura, con consulta previa a Fable y
  Astra («adelante con cambios») y «envíalo» de Isaac: factura 52854 de 1.00 + 7 % a un cliente de
  prueba con el RUC de QSS en el campo «Otro»; quedó autorizada en segundos con CUFE, QR y protocolo
  (punto de facturación 050); DV y tipo de contribuyente los completó eFactura a partir del RUC;
  ITBMS correcto. Luego se anuló en eFactura, se borró la factura y se inactivó el cliente (8313).
- Para esa prueba se configuró el impuesto en la real (agencia de Panamá, tasa «7% S»). La real tiene
  ahora 984 clientes, todos inactivos, y 0 transacciones.
- **La app de eFactura sigue conectada a la real** con acceso de lectura y escritura. Se desconecta
  hoy y no se vuelve a conectar hasta después de cargar los saldos iniciales (si no, las facturas de
  saldo inicial se emitirían ante la DGI). El cargador de saldos se niega a correr si la app está
  conectada.
- Para pasar a «En vivo»: afiliación al PAC, certificado (el que Isaac tramita o el que vende
  eFactura) y código de seguridad del QR (uno nuevo, que desactiva el de HKA, o el mismo compartido
  con los dos PAC). Cotización EST-009196: 9,000 folios al año, 240.75 con ITBMS; firma electrónica
  107 aparte; sin pagar.
- Datos fiscales según eFactura: RUC con guiones en «Otro» del cliente; dirección física 1; código
  postal = código de ubicación DGI (por defecto 8-8-7); CPBS en la descripción solo para gobierno;
  sucursal 0000 y punto 050 por defecto. La tabla del CDP sigue siendo la fuente de verdad y alimenta
  esos campos.

**Cierre de facturación en Sage el 23 dic** (decidido por Isaac el 14 dic, condicionado): ver el
apartado de abajo y `docs/decisions.md`.

**Criterio 1 del cierre del 23, ajustado**: un PAC con conector a QBO probado en la real con CUFE
(hecho en modo prueba el 15 dic) **y** fecha cierta para «En vivo» antes del 28 dic (afiliación,
certificado, código QR), más las pruebas de C2 en modo prueba: gravada, varias líneas, persona
natural con cédula, consumidor final, gobierno con CPBS, y nota de crédito.

**Abierto con eFactura**: DV y tipo para personas naturales, extranjeros y gobierno; si la app emite
facturas viejas o abiertas al reconectarse; numeración (QBO sigue en 52854 y Sage usa otro punto);
si el certificado que tramita Isaac sirve para los dos PAC; volumen y plazos de soporte del 24 dic al
8 ene; ambiente de pruebas con el sandbox de Intuit.

## 0. Respuesta corta (versión 2, 14 dic)

- **¿Es viable la migración?** Sí. Los tres consultores dicen «viable con cambios».
- **¿Alcanza el tiempo para facturar en QBO el 4 ene?** Es posible pero no probable. Fable le da
  un 15 %, Astra y Gemini un 35 %. Sube a entre 50 y 75 % si el **18 dic** hay un conector
  QBO→HKA que ya existe, con ambiente DEMO en mano, y el contador está reservado.
- **¿Qué lo decide?** La factura fiscal (HKA) es lo único que no controlamos. Lo demás es
  trabajo nuestro y cabe si se ordena bien.
- **¿Y si no llega?** Plan B1, decidido de antemano: se corta el **31 ene** y se opera en QBO desde
  el **1 feb**. Lo hecho en diciembre sirve igual.

## 1. Fechas

| Hito | Fecha |
|---|---|
| Control 1 (externo): HKA y contador | mié 16 dic (avance) y **vie 18 dic (decide)** |
| Control 2 (técnico, en sandbox) | mar 22 dic |
| Control 3: ir o no a cargar clientes y artículos en la real | mié 23 dic |
| Control 4: autorizar el corte | lun 28 dic |
| Último día en Sage | jue 31 dic |
| Control 5: autorizar la operación en QBO | dom 3 ene |
| Primer día de facturación en QBO | lun 4 ene |
| Límite para volver a Sage si algo falla | vie 8 ene |
| Certificado digital renovado (vence el 17 ene) | antes del 31 dic o entre el 11 y el 14 ene, nunca la semana del 4 ene |
| Plan B1: corte y arranque | dom 31 ene y lun 1 feb |

Feriados: **lunes 21 dic** (el duelo nacional del 20 cae domingo y se traslada; comprobado en
Telemetro y La Estrella), 25 dic y 1 ene; 24 y 31 dic son medios días en la práctica. Quedan
**unos 10 días hábiles** para terceros (HKA, integradores, contador).

### Cambio del 14 dic: cierre de facturación el 23 dic (decidido por Isaac, condicionado)

Si el **mar 22 dic** se cumplen los cinco criterios de «avance sólido» (ver `docs/decisions.md`),
la última factura en Sage es el **mié 23 dic**. Del 24 al 31 no hay ventas ni recepción de
mercancía (Sage sigue para cobros, pagos y planilla); conteo físico el 24; del 28 al 30 ensayo
completo con los datos reales del 23 y pruebas en DEMO; del 1 al 3 ene solo se carga lo que se
movió del 24 al 31 (cobros, pagos, bancos, planilla). Pedidos web se facturan en QBO el 4 ene. El
Control 3 del 23 dic pasa al 22 dic. Si falta un criterio, se sigue facturando en Sage y B1. Este
cambio se consulta a los tres consultores el 15 dic.

## 2. Estado al 14 dic

Hecho: empresa real limpia y verificada (983 clientes viejos inactivos; 9 cuentas activas: 347
Inventario, 315 Ganancias acumuladas, 346 Costo de ventas, 422 segunda «Ganancias acumuladas»
que QBO no deja tocar, 295, 299 y 302 de banca en línea, 421 y 423; 0 transacciones; 2 artículos
viejos activos que usan la 421; 4 plazos y 4 métodos de pago). Moneda USD sin multidivisa.
Costeo promedio (MAC). Conexión de producción solo lectura y de limpieza con candados. Sandbox con
las 92 cuentas y prueba de ITBMS 7 % en compra y venta (PR 12 y 13). Mapeo de cuentas con
dictamen de los tres. Lista corta de clientes aprobada (unos 5,100). Consulta a HKA enviada
(ticket 82507).

**No existen aún en la real** las cuentas de sistema de Cuentas por cobrar, Cuentas por pagar,
Opening Balance Equity y Fondos no depositados: QBO las crea al primer uso y el cargador de
cuentas debe crearlas o provocarlas.

## 3. Reglas que no cambian

1. Sage siempre solo lectura para la migración (la operación normal sigue en Sage hasta el corte).
   Extracciones con Sage cerrado.
2. Sandbox libre. Cada escritura en la real: script con candados, ensayo en sandbox, **auditoría
   de Astra y Gemini en T3** (toda escritura en QuickBooks es delicada; Sol revisa solo lo que no
   escribe en QBO) y «envíalo» de Isaac con la huella del plan. Nada a la real revisado solo por
   Fable.
3. Una sola auditoría o consulta de T3 a la vez.
4. Sin datos personales en el repo ni en las consultas.
5. Lo contable lo firma el contador antes que Isaac.

## 4. Camino crítico

1. **Factura fiscal QBO→HKA** con un producto que ya exista (no desarrollo a la medida).
2. **Contador** para revisar esta semana y firmar la apertura el 2 y 3 ene.
3. **Pruebas de concepto** de lo que la API de QBO quizá no hace (sección 6).
4. **Cola de auditoría**: un auditor a la vez en todo el VPS. Por eso dos PR de escritura, no cinco.
5. **Datos fiscales** de los clientes (RUC, DV, tipo y código de ubicación DGI).

## 5. Pasos

### Fase A — Frentes externos y datos (lun 14 a vie 18 dic)

| # | Paso | Hace | Fecha | Verificación |
|---|---|---|---|---|
| A1 | Dictamen de los tres consultores | Claude | 14 dic | hecho |
| A2 | **Llamar a HKA a primera hora** y, el mismo día, pedir cotización y DEMO a MC Technologies y a un segundo integrador QBO–HKA; preguntar a Best Software hasta cuándo mantiene el módulo de Sage. Preguntas cerradas en la sección 7 | Isaac; Claude prepara el guion | mar 15 dic | respuestas escritas el jue 17 |
| A3 | **Iniciar hoy la renovación del certificado digital** y avisar a HKA | Isaac | 14-15 dic | fecha de entrega antes del 31 dic |
| A4 | Reservar al contador: revisión esta semana; apertura 2 y 3 ene; cierre de 2026 en Sage en enero | Isaac | jue 17 dic | fechas por escrito |
| A5 | Extracción completa de Sage con Sage cerrado; recalcular cuentas en uso (las que tuvieron movimiento desde julio pasan a «crear»), lista corta de clientes, artículos y proveedores; conciliar ya la antigüedad de CxC y CxP contra las cuentas 11000 y 20000 y la valuación de inventario contra la 12000 | Claude; Isaac cierra Sage | noche del mar 15 dic | conteos por tabla; balanza en 0; diferencias medidas |
| A6 | Firmas de datos en **una sola sesión**: fusiones de mismo RUC, 71 dudosos, proveedores, artículos | Isaac; Claude prepara | jue 17 dic | acta con huellas SHA-256 de las hojas (fuera del repo) |
| A7 | Datos fiscales: **tabla externa en el esquema `sage_qbo` del CDP como fuente de verdad** (clave Id de cliente de QBO y de Sage: RUC, DV, tipo de receptor, tipo de contribuyente, código de ubicación DGI, CPBS por artículo) y copia legible en QBO (dirección estándar y una línea fija en las notas del cliente). No depende de A2: si el integrador lee otra cosa, se alimenta desde la tabla | Claude | 15-17 dic | cliente de prueba en sandbox leído por API |
| A8 | Lista de contribuyentes con RUC a los que les falta ubicación DGI, para completar antes del 28 dic. **Nunca** pasar a consumidor final a quien tiene RUC | Claude prepara; equipo completa | 17-28 dic | faltantes = 0 en los clientes activos con RUC |

### Fase B — Pruebas de concepto y cargadores en sandbox (mar 15 a mar 22 dic)

Primero se prueba lo que puede tumbar el plan; si una prueba falla, no se sigue con cargadores
secundarios. Antes de B5 se usa un sandbox con balance en 0 (el actual tiene 147,429.32 de datos
de ejemplo): nuevo o limpio.

| # | Prueba de concepto (15-16 dic, sandbox) | Si falla |
|---|---|---|
| P1 | Factura de saldo inicial con un artículo de servicio contra Opening Balance Equity, por API | cuenta puente de balance que el contador neutraliza con asiento |
| P2 | Cantidad y costo promedio iniciales de un artículo de inventario creado antes (ajuste de inventario por API, a qué costo valora, fecha de inicio) | crear los artículos de inventario recién en el corte, con su cantidad |
| P3 | Precios de nivel 2 por API (reglas de precio) | cargarlos en pantalla o como precio por tipo de cliente; medir cuántos son |
| P4 | Campos personalizados de cliente por API | A7 sin ellos (ya es el plan) |
| P5 | Nota de crédito y crédito de proveedor de saldo inicial; anticipo de cliente | ajustar B5 |
| P6 | Identificador de petición (`requestid`) y marca propia por registro para no duplicar al reintentar | bloquea el motor; no se carga nada |

Código: **dos PR de escritura, cada uno con doble auditoría (Astra y luego Gemini)**:

- **PR-M (motor común y maestros)**, en auditoría el jue 17 dic. Un motor único con los candados
  de `limpiar_empresa.py` (huella, manifiesto, diario, reanudar, conciliar, revertir) **más
  idempotencia al crear** (P6: identificador de petición determinista por paso, marca con huella y
  paso en cada registro, consultar por la marca antes de reintentar, verificación final por
  conteo y suma). Encima, planes por entidad que se generan fuera de línea: B0 configuración, B1
  cuentas, B2 clientes, B3 proveedores, B4 artículos. Tabla de correspondencia Sage→QBO con
  fusiones.
- **PR-S (saldos)**, en auditoría el dom 20 o lun 21 dic: CxC, CxP, notas de crédito, créditos de
  proveedor, inventario, asiento de apertura y comprobaciones.
- Comprobaciones automáticas escritas y auditadas de antemano (conteos, nombres únicos también
  contra inactivos, sumas contra Sage, OBE = 0). Del 1 al 3 ene cambian los datos, no el código.
- **Regla de emergencia** (propuesta, decide Isaac ahora): si del 1 al 3 ene hace falta cambiar
  código, auditoría rápida del cambio por Astra o Gemini y revisión de Sol; si no da tiempo, B1.

| # | Cargador o paso | Verificación en sandbox |
|---|---|---|
| B0 | Configuración: plazos de pago, métodos de pago, código ITBMS 7 % y exento, cuentas de sistema (CxC, CxP, OBE, Fondos no depositados), números de cuenta, seguimiento de inventario; apagar recordatorios, envío automático, pagos en línea y aplicación automática de créditos | lectura de la configuración |
| B1 | Cuentas: usar la 315 por Id (nunca por tipo, por la 422); sin 422; destino de 421, 423 y los 2 artículos viejos | plan sin bloqueos contra el inventario real |
| B2 | Clientes de la lista corta: nombres únicos, correo o teléfono, plazo, impuesto, copia fiscal | conteo; 0 nombres repetidos; muestra de 30 |
| B3 | Proveedores firmados | conteo y muestra |
| B4 | Artículos: tipo, SKU, unidad, cuentas, ITBMS, CPBS en la tabla; cantidades según P2 | venta gravada y exenta |
| B5 | Saldos (sección 8) | **ensayo general con la balanza al 30 nov**, volumen completo y tiempo medido |
| B6 | Plantilla de factura en español con teléfono y correo; usuarios; **bloquear la edición de facturas ya emitidas ante HKA** (se corrige con nota de crédito) | PDF de prueba |

### Fase C — Maestros en la real (mié 23 a sáb 26 dic)

| # | Paso | Firma | Verificación |
|---|---|---|---|
| C0 | En la real, en pantalla y por API: revisar apps del intento fallido conectadas (revocar), banca en línea de 295, 299 y 302 (sin descargas que dupliquen saldos), reglas bancarias. Configuración B0 | «envíalo» | captura y lectura |
| C1a | Cuentas y proveedores en la real (sirven también si se pasa a B1) | «envíalo» por carga | `verificar --huella`; conteos |
| C1b | **Solo si pasa el Control 3 (23 dic):** clientes y artículos, con tanda piloto de 5 dentro de la misma huella y luego el resto | «envíalo» por carga | conteos; muestra |
| C2 | Integración HKA en DEMO: gravada, exenta, mixta, gobierno con CPBS, varias líneas (redondeo), **nota de crédito contra una factura emitida en Sage en 2026** (con su CUFE), y vuelta del CUFE a QBO | Isaac | CUFE y PDF; ITBMS cuadra por línea |
| C3 | Prueba del ITBMS en la **empresa real** (ubicación Panamá, distinta del sandbox): una factura de prueba que luego se anula | «envíalo» | impuesto aplicado y redondeo |
| C4 | Capacitación con el sandbox (si se pasa a B1, se repite en enero) | Isaac | cada usuario factura, cobra y hace nota de crédito |
| C5 | Shopify y feed del CDP. **Nunca por asiento**: si no hay conector el 4 ene, una factura o recibo de venta por pedido con sus artículos. Pedidos web del 1 al 3 ene se facturan en QBO el 4 ene | Isaac | decisión escrita |

### Fase D — Puente y cierre de Sage (jue 24 a jue 31 dic)

| # | Paso | Verificación |
|---|---|---|
| D1 | Tandas de cambios de Sage a QBO el 24, 28 y 30 dic: **altas y también cambios** (precios, direcciones, RUC, plazos, inactivos, impuesto) | delta contra la real = 0 |
| D2 | Contador confirma o anula los asientos con fecha futura que Sage ya tiene hasta el 31 dic | lista firmada |
| D3 | Sin ventas con existencia negativa desde el 28 dic; reporte diario con responsable con nombre | negativas = 0 el 31 |
| D4 | Tokens de producción de Intuit revisados y renovados | mié 30 dic |
| D5 | 31 dic: ventas en Sage hasta el mediodía **(propuesta)**; conteo físico la tarde del 31 o el sáb 2 ene, con sus ajustes registrados en Sage antes de la extracción final; reportes finales de Sage (balanza, antigüedad de CxC y CxP, valuación de inventario, ITBMS, conciliaciones bancarias, partidas en tránsito de bancos y pasarelas) y **documentos abiertos no contables** (cotizaciones, órdenes de venta y de compra); respaldo de Sage con suma de verificación y prueba de que abre para consulta | archivos guardados fuera del repo |

### Fase E — Apertura (vie 1 a dom 3 ene)

| # | Paso | Firma | Verificación |
|---|---|---|---|
| E1 | Extracción final con Sage cerrado; última tanda de maestros; recalcular cuentas en uso y crear las que falten | «envíalo» | balanza extraída = reporte de Sage |
| E2 | Plan de saldos y ensayo en sandbox | — | mismas comprobaciones que B5 |
| E3 | Saldos en la real, con tanda piloto | contador y luego «envíalo» | QBO = Sage cuenta por cuenta; **OBE = 0,00 sin asiento de ajuste**; cuenta 422 en 0,00 |
| E4 | Firma de apertura (preliminar); desactivar el artículo «Saldo inicial»; fecha de cierre de libros al 31 dic con contraseña | contador e Isaac | acta |

### Fase F — Arranque (desde lun 4 ene)

- Se factura en QBO. Revisión diaria la primera semana: facturas contra HKA, cobros, inventario,
  ITBMS.
- **Vuelta atrás**: el módulo de Best Software y Sage quedan en condiciones de facturar hasta fin de
  febrero. Criterio para volver (propuesto): si al vie 8 ene QBO no emite con HKA de forma estable.
- **Delta de cierre**: el contador cierra 2026 completo en Sage en enero; la diferencia con la
  apertura preliminar entra en QBO como asiento con fecha 31 dic, generado con la misma comparación,
  auditado y firmado.

## 6. Lo que quizá la API de QBO no hace

Los tres consultores lo marcan; no está comprobado y se prueba el 15 y 16 dic (P1 a P6): artículo
de servicio contra Opening Balance Equity; cantidad y costo iniciales después de crear el artículo;
reglas de precio; campos personalizados de cliente; identificador fiscal del cliente (se lee
enmascarado). Hasta probarlo, el plan no depende de ninguno.

## 7. Factura fiscal: preguntas cerradas para el 15 dic

A HKA, MC Technologies y un segundo integrador: ¿producto existente o desarrollo? ¿clientes en QBO
hoy (referencia)? ¿QBO edición de EE. UU. y USD? ¿días de activación y homologación? ¿DEMO cuándo?
¿de dónde lee RUC, DV, tipo y ubicación? ¿cómo vuelve el CUFE, el PDF y el XML a QBO? ¿notas de
crédito contra un CUFE emitido desde Sage? ¿rechazos, reintentos y duplicados? ¿contingencia?
¿punto de facturación nuevo para no chocar con la numeración de Sage? ¿soporte del 24 dic al 8 ene?
¿costo? A Best Software: ¿hasta cuándo mantiene el módulo de Sage y con el certificado renovado?

No se construye un puente propio para el 4 ene: escribe documentos fiscales irreversibles y no
cabe en el esquema de auditoría.

## 8. Saldos iniciales (propuesta, pendiente del contador)

Fecha de apertura 31 dic 2026. Ningún documento de saldo inicial lleva ITBMS: ese impuesto ya está
en el saldo de la 23100, que se queda separada de la cuenta que crea QBO.

1. **CxC**: una factura abierta por documento con saldo (número, fecha y vencimiento originales;
   número fiscal o CUFE de Sage guardado), artículo «Saldo inicial CxC» sin impuesto. Saldos a
   favor y anticipos como nota de crédito. Parciales por su saldo.
2. **CxP**: una factura de proveedor abierta por documento; saldos a favor como crédito de proveedor.
3. **Inventario**: cantidad y costo por artículo según P2. La diferencia entre la valuación y la
   cuenta 12000 se mide ya con la extracción A5 y la resuelve el contador en Sage antes del corte.
   Nunca se ajusta la cuenta de inventario por asiento.
4. **Resto del balance** en un asiento de apertura, incluido capital y **Ganancias acumuladas
   calculadas aparte desde Sage**. Bancos: saldo según banco y partidas en tránsito una por una,
   para poder conciliar en enero (incluye Yappy, Paguelo Fácil, Tilopay y PayPal).
5. **Opening Balance Equity debe dar 0,00 por sí sola.** Un residuo no se lleva a la fuerza a
   ganancias acumuladas: es una diferencia que el contador explica y firma, con su asiento aparte.
6. **Candados de los saldos iniciales** (bloqueante): marca fija en cada documento, «no enviar por
   correo», automatismos apagados (B0), y el puente a HKA y el feed del CDP excluyen todo lo fechado
   antes del 1 ene 2027 y lo marcado como saldo inicial, con una prueba escrita de ese filtro.
7. **Cuenta 422**: el código usa la 315 por Id; `verificar` exige 422 en 0,00. Probar en sandbox o
   preguntar a Intuit a qué cuenta lleva QBO el resultado al cambiar de año; pedir a soporte que la
   elimine.
8. Para el contador: cuenta de ITBMS retenido por clientes (gobierno y agentes de retención) para
   cobros de enero; tasas de 10 % o 15 % si algún artículo las lleva.

## 9. Riesgos

| Riesgo | Prob. | Respuesta |
|---|---|---|
| No hay producto QBO→HKA a tiempo | alta | A2 con tres frentes; B1 el 18 dic si no hay producto y DEMO |
| Certificado vence el 17 ene y no se factura en ningún sistema | media | A3 hoy |
| Contador no disponible | alta | A4 antes del jue 17 |
| Cola de auditoría | alta | dos PR; comprobaciones automáticas; emergencia decidida antes |
| La API no hace algo que el plan supone | alta | P1 a P6 el 15 y 16 dic |
| Duplicados al reintentar una creación | media | idempotencia en el motor (P6) |
| Saldos iniciales emitidos ante HKA, enviados o contados como ventas | media | candados de la sección 8.6 |
| Contribuyentes sin ubicación DGI | alta | A8; nunca consumidor final con RUC |
| Valuación de inventario distinta de la 12000 | alta | medir con A5 |
| Balanza del 31 dic preliminar | segura | delta de cierre en enero |
| ITBMS distinto en la real que en el sandbox | media | C3 |
| Procesos largos cortados en T3 | alta | tandas cortas y reanudar; proponer correr las cargas largas en una sesión persistente del VPS (tmux) |
| Feriado del 21 dic y medios días | segura | calendario de la sección 1 |
| Notas de crédito y retenciones de enero sobre facturas de 2026 | segura | caso en C2; cuenta de retención |
| Ventas web del 1 al 3 ene y documentos abiertos no contables | segura | C5 y D5 |
| Banca en línea de la real descarga movimientos | media | C0 |
| Dependencia de Isaac en diciembre | media | firmas en una sesión; fechas fijas |
| Token de Intuit vence en el corte | baja | D4 |
| Maestros en la real no se borran, solo se desactivan | segura | tanda piloto de 5 |

## 10. Plan B1 (decidido de antemano)

Se activa el **18 dic** si no hay producto QBO→HKA con DEMO o no hay contador; o el **22 o 23 dic**
si falla el control técnico. Así no se cargan miles de maestros que luego habría que mantener.

- Enero se factura en Sage como hoy. El certificado se renueva igual (vence el 17 ene).
- En diciembre se cargan solo cuentas y proveedores en la real; clientes y artículos en la segunda
  quincena de enero.
- El contador cierra 2026 en Sage con calma; el ensayo general se repite con la balanza real del
  31 dic entre el 12 y el 16 ene.
- La apertura al 31 ene incluye los **ingresos, costos y gastos acumulados de enero** por cuenta,
  para que 2027 esté completo en QBO.
- Hitos propios: integrador contratado el 8 ene, DEMO aprobado el 22 ene, decisión el 25 ene.
- Si el 31 ene tampoco se puede, el siguiente fin de mes (28 feb).
- Descartado B2 (facturar a mano en el portal de HKA y copiar en QBO): unas 45 facturas al día.

## 11. Decisiones que necesita Isaac

1. Aprobar la versión 2 y los cinco controles, con B1 automático el 18 dic si no hay producto
   QBO→HKA con DEMO o no hay contador.
2. Mañana mar 15: llamar a HKA a primera hora, pedir cotización y DEMO a MC Technologies y a un
   segundo integrador, y preguntar a Best Software.
3. Iniciar ya la renovación del certificado digital.
4. Nombre y fechas del contador antes del jue 17.
5. Noche para la extracción de Sage: propuesta, mar 15.
6. Confirmar que **toda** escritura en QBO lleva doble auditoría (Astra y Gemini) en dos PR, y la
   regla de emergencia del 1 al 3 ene.
7. Dónde correr las cargas largas en la real: tu consola, como hasta ahora, o una sesión
   persistente en el VPS.
8. Ventas en Sage hasta el mediodía del 31 dic y conteo físico esa tarde o el sáb 2 ene.
