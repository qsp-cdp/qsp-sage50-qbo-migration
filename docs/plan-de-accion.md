# Plan de acción: de Sage 50 a QuickBooks Online Advanced

**Versión 3 — 2026-12-16, aprobada por Isaac el mismo día**, con el dictamen de Fable 5.2, GPT-6.3 Astra y Gemini 4 Carbon sobre
eFactura PTY y el cierre del 23 dic ([consulta](consultas/2026-12-16-efactura-y-cierre-23.md)).
Sustituye a la versión 2 del 14 dic ([consulta](consultas/2026-12-14-plan-de-accion.md)), cuyo
diseño sigue en pie salvo donde aquí se cambia. Lo que es propuesta y no decisión de Isaac va
marcado **(propuesta)**. Nada de este plan escribe en la empresa real sin el «envíalo» de Isaac.

## 0. Respuesta corta

- **¿Es viable?** Sí. Los tres consultores dicen «viable con cambios» para usar **eFactura PTY**
  como PAC desde QBO y para **cerrar la facturación en Sage el 23 dic**.
- **¿Facturamos en QBO el 4 ene?** Ahora es más probable que no: Fable 40 %, Astra 60 %, Gemini
  65 % (el 14 dic eran 15, 35 y 35 %). Sube a entre 60 y 85 % si el **vie 18** hay respuestas
  escritas de eFactura, contador con fechas y las pruebas P1, P2 y P6 aprobadas; Fable da 75 % si el
  28 dic sale una factura «En vivo» con CUFE real.
- **¿Qué cambió?** Ya hay conector a QBO y emitió con CUFE en la real (modo prueba, 15 dic). El
  riesgo principal ya no es que QBO no pueda emitir una factura fiscal, sino que **emita una que no
  debía**: las facturas de saldo inicial o las de Sage.
- **¿Y si no llega?** Plan B1, decidido de antemano: corte el 31 ene y arranque el 1 feb.

## 1. Fechas

| Hito | Fecha |
|---|---|
| Control 1 (externo): eFactura por escrito, contador, certificado | **vie 18 dic** |
| Control 2: decisión del cierre del 23 (seis criterios, sección 1.1) | **mar 22 dic, 6 p. m.** |
| Última factura en Sage | mié 23 dic |
| Conteo físico | jue 24 dic (medio día); sigue el lun 28 si hace falta; ajustes en Sage el 29 |
| Control 4: autorizar el corte (factura «En vivo» de 1.00 con CUFE real) | lun 28 dic |
| Último día de Sage para cobros, pagos y planilla | jue 31 dic |
| Carga de saldos en la real, **una sola vez**, desde la extracción del 31 | 1 a 3 ene |
| Control 5: autorizar la operación (reconexión de eFactura primero en modo prueba) | dom 3 ene |
| Primer día de facturación en QBO | lun 4 ene |
| Límite para volver a Sage | vie 8 ene |
| Certificado digital (vence el 17 ene) | antes del 27 dic o entre el 11 y el 14 ene, instalado el mismo día en los dos PAC |
| Plan B1: corte y arranque | dom 31 ene y lun 1 feb |

Feriados: lun 21 dic, vie 25 dic y vie 1 ene; 24 y 31 dic son medios días. Quedan **cuatro días
hábiles** hasta la decisión del 22.

### 1.1 Cierre de facturación el 23 dic (decidido por Isaac el 14 dic, condicionado)

Si el mar 22 se cumplen los seis criterios, la última factura en Sage es el mié 23. Si falta uno,
se sigue facturando en Sage y se pasa a B1 ese mismo día. Una promesa de corregirlo después no
cuenta como cumplido.

| # | Criterio (ajustado con los tres consultores) | Evidencia el 22 |
|---|---|---|
| 1 | **PAC listo**: respuestas escritas de eFactura (sección 7.0, casi todas recibidas el 16 dic); afiliación presentada con constancia; decisión sobre el código QR (compartido o nuevo **solo después de la última factura de Sage**); comprobación anti-emisión aprobada (sección 7.2); casos fiscales de la sección 7.3 en modo prueba, incluidas líneas exentas, descuento y nota de crédito genérica aceptada por el contador | documentos y capturas |
| 2 | **PR-M** apto de Astra y de Gemini; **PR-S** apto de Astra y sin bloqueantes abiertos; el apto de Gemini de PR-S a más tardar el 28 **(propuesta)** | informes en los PR |
| 3 | **Ensayo de saldos** en sandbox en 0,00 con la extracción fresca A5, volumen completo, reanudación probada, cuadre por cuenta y auxiliares, OBE y 422 en 0,00, y la forma final de la CxC según el experimento | salida de `verificar` |
| 4 | **Maestros**: planes de las cuatro entidades contra la real sin bloqueos (cuentas, proveedores, clientes, artículos), incluidos choques con inactivos. Cargarlos antes del 23 ya no es condición | planes y huellas |
| 5 | **Personas y firma**: contador con fechas que además firma por escrito la sección 8 y las reglas del congelamiento; certificado con entrega comprometida **antes del 27 dic** o el `.p12` actual con su clave en mano | correos |
| 6 | **Protocolo de congelamiento** (sección 1.2) comunicado al personal y aviso en la tienda web | captura del aviso |

### 1.2 Reglas del congelamiento del 24 al 31 dic

- **Sin ventas ni recepción de mercancía.** Urgencias: cero excepciones, o lista cerrada que se
  factura en Sage con autorización de Isaac (decide Isaac antes del 22).
- **Sigue en Sage**: cobros, pagos, planilla, bancos, **facturas de proveedores y gastos fechados
  en diciembre** (para que el pasivo y el crédito de ITBMS queden en su período) y los ajustes del
  conteo. Prohibidas las devoluciones de mercancía.
- **Pedidos web** del 24 dic al 3 ene: se toman, **no se despachan** hasta tener factura (4 ene);
  aviso en la tienda. Lo cobrado y no facturado al 31 va a un pasivo «Anticipos de pedidos web»,
  que se aplica en QBO el 4 ene. El contador confirma el trato fiscal antes del 22.
- **Cotizaciones en QBO del 24 al 31 (propuesta de Isaac, 16 dic)**: se pueden hacer cotizaciones
  (Estimate) en la real; el 4 ene se convierten en factura con fecha 4 ene y se despacha en enero.
  Una cotización no es documento fiscal ni mueve inventario ni saldos, y la app de eFactura sigue
  desconectada hasta el 3 ene (según eFactura, la app lee facturas, notas, clientes y productos).
  Condiciones: clientes y artículos cargados en la real **a más tardar el 23** (C1b) con sus precios
  (los de nivel 2 en pantalla si P3 no se hace); capacitación básica de cotizar antes del 24; **en QBO
  solo cotizaciones**, ninguna factura, recibo ni cobro antes de los saldos, con revisión diaria por
  API de que hay 0 transacciones; no se entrega mercancía hasta la factura del 4 ene.
- **Mercancía que llegue**: en cuarentena física («2027, no contar») con lista; si se paga antes de
  recibirla, va a mercancía en tránsito o anticipo a proveedor, nunca a la 12000. El contador decide
  el período.
- **Descongelar**: si falla el Control 4 del 28 dic, se vuelve a vender en Sage el 29 y se pasa a B1.
- **Saldos**: del 28 al 30 el ensayo con los datos del 23 corre **en el sandbox**. En la real los
  saldos se cargan **una sola vez**, del 1 al 3 ene, desde la extracción final del 31 dic (con los
  cobros, pagos y planilla del 24 al 31 ya dentro), con plan y huella nuevos. La comparación entre
  el 23 y el 31 es un reporte de control, nunca una carga.

## 2. Estado al 16 dic

- **Real**: 984 clientes, todos inactivos (incluye el de prueba 8313); 9 cuentas activas (347
  Inventario, 315 Ganancias acumuladas, 346 Costo de ventas, 422 segunda «Ganancias acumuladas» que
  QBO no deja tocar, 295, 299 y 302 de banca en línea, 421 y 423); 0 transacciones; 2 artículos
  viejos activos que usan la 421; 4 plazos y 4 métodos de pago. USD sin multidivisa. Costeo MAC
  (comprobar que funciona, sección 5, P2).
- **Impuesto configurado el 15 dic** en la real (agencia de Panamá, mensual, devengo, tasa
  «7% S»). Comprobar si creó una cuenta de pasivo de impuesto y conciliarla en B1 sin mezclarla con
  la 23100.
- **eFactura**: probada el 15 dic en la real (factura 52854, autorizada con CUFE en modo prueba,
  punto 050; DV y tipo los puso eFactura; luego anulada y borrada). **App desconectada por Isaac el
  16 dic.** Cotización EST-009196 (9,000 folios, 240.75; firma 107 aparte), sin pagar.
- **HKA** sigue emitiendo desde Sage (módulo de Best Software) hasta el 23 dic; no se cancela.
- No existen aún en la real las cuentas de sistema de CxC, CxP, OBE ni Fondos no depositados.
- Pendientes del 15 que siguen abiertos: extracción A5 y pruebas P1 a P6.

## 3. Reglas que no cambian

1. Sage siempre solo lectura para la migración. Extracciones con Sage cerrado.
2. Sandbox libre. Cada escritura en la real: script con candados, ensayo en sandbox, auditoría de
   Astra y Gemini en T3 y «envíalo» de Isaac con la huella. Nada a la real revisado solo por Fable.
3. Una sola auditoría o consulta de T3 a la vez.
4. Sin datos personales en el repo ni en las consultas.
5. Lo contable lo firma el contador antes que Isaac.
6. **Sin auditoría única de emergencia** (pedido de Astra; sustituye la propuesta de la v2): si del
   1 al 3 ene hay que cambiar código y no caben las dos auditorías, B1.
7. **La app de eFactura solo se conecta en ventanas anunciadas** con «envíalo» hasta el 3 ene.

## 4. Camino crítico

1. **Que no se emita lo que no debe**: experimento anti-emisión (7.2) y candado del cargador (8.6).
2. **«En vivo» sin romper HKA**: afiliación, certificado y código QR compartido, en semana de
   feriados.
3. **Pruebas de API** P1, P2 y P6 y la extracción A5, con un día de atraso.
4. **Cola de auditoría**: dos PR, cuatro auditorías en serie.
5. **Contador**: firma de la sección 8, congelamiento y apertura.
6. **Datos fiscales** de los clientes que compran en enero.

## 5. Pasos

### Fase A — Frentes externos y datos (16 a 18 dic)

| # | Paso | Hace | Fecha | Verificación |
|---|---|---|---|---|
| A1 | Dictamen de los tres sobre v2 y v3 | Claude | 14 y 16 dic | hecho |
| A2 | **Preguntas escritas a eFactura** (sección 7.1) y a HKA (código QR compartido). Pagar la cotización cuando eFactura confirme por escrito el QR compartido y el certificado, a más tardar el vie 18, para iniciar la afiliación **(propuesta)** | Isaac; Claude redacta | hoy 16 | respuestas escritas el 18 |
| A3 | Certificado: seguir el trámite propio; confirmar si el de eFactura entrega `.p12` válido para HKA; no comprar una segunda firma sin justificarla | Isaac | 16-18 dic | fecha de entrega ≤ 27 dic |
| A4 | Contador: fechas por escrito y revisión de la sección 8 y de las reglas 1.2 | Isaac | jue 17 | correo |
| A5 | Extracción completa de Sage con Sage cerrado; recalcular cuentas en uso; lista corta de clientes, artículos y proveedores; conciliar CxC y CxP contra 11000 y 20000 y valuación contra 12000 | Claude; Isaac cierra Sage | **noche del 16** | balanza en 0; diferencias medidas |
| A6 | Firmas de datos en una sola sesión: fusiones, 71 dudosos, proveedores, artículos | Isaac | jue 17 | acta con huellas |
| A7 | Datos fiscales en tabla del esquema `sage_qbo` del CDP (fuente de verdad); alimenta «Otro», dirección y código postal en QBO. Leer por API (solo lectura) el cliente 8313 para saber a qué campo va «Otro» y su largo máximo | Claude | 16-17 dic | cliente de prueba leído por API |
| A8 | Ubicación DGI: completar antes del 28 los clientes con RUC que compraron en los últimos 6 meses o tienen saldo (o el 90 % de las ventas); el resto marcado «falta ubicación» para su primera compra. **Nunca** inventar 8-8-7 ni pasar a consumidor final a quien tiene RUC | Claude prepara; equipo completa | 17-28 dic | faltantes = 0 en ese grupo |

### Fase B — Pruebas y cargadores en sandbox (16 a 22 dic)

Antes de B5, sandbox con balance en 0,00.

**Ensayo completo esta semana (propuesta de Isaac, 16 dic)**: migración de ensayo de punta a punta
(B0 a B5: configuración, cuentas, clientes, proveedores, artículos y saldos con la extracción A5) en
el sandbox vacío 897a, medir tiempos y diferencias, borrar (resetear o crear otro sandbox) y repetir
las veces que haga falta antes del 22. Se hace en el sandbox porque en la real QuickBooks no deja
borrar clientes, cuentas ni artículos, solo desactivarlos. En la real: maestros el 23 y saldos una
sola vez del 1 al 3 ene. Lo ejecuta el hilo «Ensayar carga de cuentas y clientes».

| # | Prueba de concepto (sandbox, 16-17 dic) | Si falla |
|---|---|---|
| P1 | Factura de saldo inicial con artículo de servicio contra OBE, por API | cuenta puente que el contador neutraliza |
| P2 | Cantidad y costo iniciales de un artículo de inventario; costo de venta tras una compra a otro precio (MAC) | crear artículos de inventario en el corte, con su cantidad |
| P3 | Precios de nivel 2 por API | **se sacrifica**: en pantalla del 24 al 30 |
| P4 | Campos personalizados de cliente | **se sacrifica**: A7 no los usa |
| P5 | Nota de crédito y crédito de proveedor de saldo inicial; anticipo de cliente | ajustar B5 |
| P6 | `requestid` y marca propia para no duplicar al reintentar | bloquea el motor |

Código: dos PR de escritura, cada uno con Astra y luego Gemini.

- **PR-M (motor y maestros)**: candados de `limpiar_empresa.py` más idempotencia (P6). Planes B0 a
  B4. A Astra el jue 17, a Gemini el vie 18.
- **PR-S (saldos)**: CxC, CxP, notas, créditos, inventario, asiento de apertura y comprobaciones;
  incluye el **candado de eFactura** (sección 8.6) y el prefijo `SI-` en las facturas de saldo
  inicial. A Astra el sáb 19 o dom 20, a Gemini el lun 21.
- Comprobaciones automáticas auditadas de antemano. Del 1 al 3 ene cambian los datos, no el código.

| # | Cargador o paso | Verificación en sandbox |
|---|---|---|
| B0 | Configuración: plazos, métodos, ITBMS 7 % y exento, cuentas de sistema, inventario; apagar recordatorios, envío automático, pagos en línea y aplicación automática de créditos | lectura |
| B1 | Cuentas: la 315 por Id; sin 422; cuenta de impuesto creada el 15 dic; destino de 421, 423 y los 2 artículos | plan sin bloqueos |
| B2 | Clientes de la lista corta: nombres únicos también contra inactivos, correo o teléfono, plazo, impuesto, campos fiscales | conteo; muestra de 30 |
| B3 | Proveedores firmados | conteo y muestra |
| B4 | Artículos según P2. Si P2 exige cantidad inicial al crear, los de inventario se cargan después del conteo del 24 | venta gravada y exenta |
| B5 | Saldos (sección 8) con la extracción A5 | ensayo general, volumen completo, tiempo medido |
| B6 | Plantilla en español con teléfono y correo; usuarios; regla escrita de no editar facturas emitidas (QBO no bloquea por documento; se corrige con nota de crédito) | PDF de prueba |

### Fase C — Real y eFactura (18 a 30 dic)

| # | Paso | Firma | Verificación |
|---|---|---|---|
| C0 | Revisar apps conectadas (captura de «Mis apps» sin eFactura), banca en línea de 295, 299 y 302, reglas bancarias; registro de auditoría de QBO de lo que escribió la app en la 52854 (línea base); configuración B0 | «envíalo» | capturas y lectura |
| C1a | Cuentas y proveedores en la real | «envíalo» | `verificar --huella` |
| C1b | Clientes y artículos, piloto de 5 y luego el resto, **a más tardar el 23** para poder cotizar en QBO desde el 24 (si no se cotiza en QBO, puede correr del 23 al 29) | «envíalo» | conteos; muestra |
| C2 | **Ventana de eFactura en modo prueba** (vie 18, unos 60 min, app conectada y luego desconectada): experimento 7.2 y casos 7.3. Si eFactura admite una empresa QBO de prueba aparte, se usa esa | «envíalo» | capturas del portal y relectura por API |
| C3 | **Control 4 (28 dic)**: con eFactura «En vivo», una factura de 1.00 con CUFE verificable en la DGI y su nota de crédito, con visto bueno del contador | «envíalo» | CUFE en la DGI |
| C4 | Capacitación con el sandbox (del 28 al 30) | Isaac | cada usuario factura, cobra y hace nota de crédito |
| C5 | Shopify y feed del CDP. Nunca por asiento. Pedidos web retenidos (1.2) se facturan el 4 ene | Isaac | decisión escrita |

### Fase D — Congelamiento y cierre de Sage (24 a 31 dic)

| # | Paso | Verificación |
|---|---|---|
| D1 | Tandas de cambios de maestros Sage→QBO el 24, 28 y 30 | delta = 0 |
| D2 | Contador confirma o anula asientos con fecha futura en Sage | lista firmada |
| D3 | Conteo el 24 (y 28), reconteo de diferencias, ajustes en Sage el 29 | negativas = 0 |
| D4 | Tokens de producción de Intuit renovados | mié 30 |
| D5 | 31 dic: reportes finales de Sage (balanza, antigüedad, valuación, ITBMS, bancos y pasarelas, anticipos web, mercancía en tránsito), documentos abiertos no contables, respaldo de Sage verificado | archivos fuera del repo |

### Fase E — Apertura (1 a 3 ene)

| # | Paso | Firma | Verificación |
|---|---|---|---|
| E1 | Extracción final con Sage cerrado; última tanda de maestros | «envíalo» | balanza extraída = reporte de Sage |
| E2 | Plan de saldos y ensayo en sandbox | — | como B5 |
| E3 | Saldos en la real, con tanda piloto y candado de eFactura (8.6) | contador y «envíalo» | QBO = Sage por cuenta; OBE y 422 en 0,00 |
| E4 | Reconectar eFactura **en modo prueba** 20 a 30 min: 0 documentos en su portal y relectura de los saldos sin cambios; luego «En vivo». Fijar por escrito el primer número de 2027 del punto 050. Desactivar el artículo «Saldo inicial»; cierre de libros al 31 dic con contraseña | contador e Isaac | acta |

### Fase F — Arranque (desde el 4 ene)

- Conciliación diaria con la conexión de solo lectura: toda factura desde el 4 ene tiene CUFE,
  ninguna anterior lo tiene, conteos y totales de QBO = portal de eFactura; registro de auditoría de
  QBO: la app solo toca facturas y notas del día.
- Relectura de todos los saldos iniciales a las 24 h de reconectar y tras los primeros cobros.
- **Contingencia del 4 ene**: no hay emisión en lote (la app emite cada documento al guardarlo), así
  que «facturar en QBO y emitir dos o tres días después» no es posible con la app conectada. Si la
  app o la DGI fallan: no se entrega mercancía sin factura; se usa el portal web de eFactura solo si
  eFactura y el contador definen antes del 28 cómo evitar la doble emisión al volver a la app. Soporte
  de eFactura: WhatsApp, horario de oficina.
- **Vuelta atrás** hasta el 8 ene: las facturas del 4 al 7 ya emitidas por eFactura no se regraban
  en Sage como facturas nuevas (HKA las emitiría otra vez); el contador define cómo entran
  (asiento o registro sin emisión) antes del 28 dic.
- Delta de cierre de 2026 en enero, como en la v2.

## 6. Lo que quizá la API de QBO no hace

Sin comprobar: OBE con artículo de servicio; cantidad y costo iniciales; reglas de precio; campos
personalizados; identificador fiscal enmascarado; **listar las apps conectadas a la empresa** (los
tres creen que la API no puede: por eso el candado de 8.6 no depende de eso); a qué campo de la API
va «Otro» y su largo.

## 7. eFactura PTY

### 7.0 Respuestas de eFactura (Eduardo Méndez, 16 dic)

| Tema | Respuesta | Efecto en el plan |
|---|---|---|
| Disparo | emite cada factura o nota de crédito al guardarla en QBO; no lee cotizaciones | cotizaciones del 24 al 31 sin riesgo |
| Documentos viejos | no emite lo creado antes de conectar la app, aunque se le aplique un pago en enero | saldos iniciales como facturas, sin filtro |
| Excluir saldos iniciales | no hay forma; cargarlos antes de conectar | **«saldos primero, app después» es obligatorio** (8.6) |
| Emisión en lote | no existe | se cae la idea de emitir dos o tres días después (Fase F) |
| Código QR | se puede usar el de HKA o uno nuevo; el nuevo es inmediato | uno nuevo solo después de la última factura en Sage |
| En vivo | inmediato y reversible; piden archivos de firma y PIN | Control 4 el 28 sigue |
| Numeración | el número de QBO; un número repetido se rechaza salvo que sea la misma factura | fijar el primer número de 2027 (E4); `SI-` no llega a eFactura |
| Notas de crédito | genéricas, sin el CUFE de la factura original | el contador acepta notas genéricas sobre facturas de Sage |
| Ubicación del receptor | por código postal, aún en pruebas en eFactura (el aviso 1617 no bloquea) | A8 sigue, sin bloquear |
| CPBS | solo gobierno | sin cambio |
| ITBMS por línea | prueba de 3 líneas correcta | falta prueba con exenta y descuento (7.3) |
| Soporte | WhatsApp, horario de oficina | riesgo del 24 dic al 8 ene |
| Abierto | plazo de anulación («7 días»), editar o borrar en QBO una factura emitida, precio sobre 9,000 folios, qué borran al desconectar | se preguntan antes del 22 |

### 7.1 Lo que debía quedar por escrito (enviado el 16 dic; ver 7.0)

1. **Código QR**: que se usa el mismo código de seguridad que tiene HKA y no se genera uno nuevo
   antes del 23 dic (pedir lo mismo a HKA). Un código nuevo desactiva el de HKA y deja a Sage sin
   facturar y sin vuelta atrás.
2. **Certificado**: si el suyo de 107 entrega `.p12` exportable válido también en HKA, o si usan el
   que tramita Isaac; con cuál salen «En vivo».
3. **Qué dispara la emisión**: crear, editar, cobrar; factura, recibo de venta, nota de crédito,
   reembolso. Si **emite hacia atrás** al reconectar. Cómo se **excluye** un documento (por fecha
   ≥ 1 ene 2027 o por prefijo `SI-`), con filtro en su servidor.
4. Qué pasa al **editar, anular o borrar** en QBO una factura ya autorizada.
5. **Numeración**: qué número fiscal usa (¿el de QBO?), punto 050 sin choque con Sage, reintentos.
6. **Nota de crédito sobre una factura de Sage** (CUFE de HKA): de dónde lee la app el CUFE
   referenciado.
7. Rechazos, duplicados y **contingencia** si la DGI o su servicio no responden.
8. Quién pasa de prueba a vivo y si es reversible; qué campos escribe en QBO; QBO edición de EE. UU.
9. **Folios**: 9,000 no alcanzan (unas 45 facturas al día dan 11,000 a 13,500 al año más notas);
   precio del excedente y qué pasa al agotarse.
10. **Soporte con nombre del 24 dic al 8 ene**.
11. Tratamiento de datos (lee unos 5,100 clientes con RUC y correo), retención, borrado al
    desconectar y **exportación de XML y PDF** si se deja el servicio.
12. Ambiente de pruebas con el sandbox de Intuit o una empresa QBO de prueba.

### 7.2 Comprobación anti-emisión (vie 18, modo prueba, ventana C2)

eFactura dice que no emite lo creado antes de conectar, ni al aplicarle un pago. Se comprueba igual,
porque un error ahí emite cientos de facturas ante la DGI:

1. Con la app **desconectada**, crear una factura fechada en diciembre con el artículo «Saldo
   inicial», prefijo `SI-`, sin impuesto, y una nota de crédito de saldo inicial.
2. Reconectar en modo prueba y esperar 15 a 30 min: **0 emisiones, 0 correos** en el portal.
3. Aplicarle un **cobro parcial** y editar su memo: tampoco emite.
4. Crear una factura nueva legítima: emite **exactamente una vez**.
5. Desconectar; captura de «Mis apps».

Si emite en cualquier caso, la CxC inicial se carga como **asiento por documento** (línea de CxC con
cliente) en lugar de facturas; lo decide el contador antes del 22 y PR-S lo soporta. Como no hay
exclusión, **nunca se crea una factura de saldo inicial con la app conectada**: el cargador lo
impide (8.6) y los saldos van antes de reconectar (E3 antes de E4).

### 7.3 Casos fiscales a probar (vie 18, modo prueba)

Comparar el total de QBO contra el del documento fiscal al centavo y revisar el XML:
jurídica con crédito y de contado; persona natural contribuyente con cédula; consumidor final con y
sin nombre; extranjero con pasaporte; gobierno con CPBS; RUC sin DV en Sage y RUC antiguo o «NT»
(cotejar el DV de eFactura contra el de Sage); exenta y mixta; 15 o más líneas con descuento
(redondeo por línea); recibo de venta; nota de crédito parcial.

## 8. Saldos iniciales (propuesta, pendiente del contador)

Fecha de apertura 31 dic 2026. Ningún documento de saldo inicial lleva ITBMS.

1. **CxC**: una factura abierta por documento, número `SI-` + número de Sage (no mueve la
   secuencia de 2027), fechas originales, CUFE de Sage guardado, artículo «Saldo inicial CxC» sin
   impuesto. Saldos a favor y anticipos como nota de crédito. Si el experimento 7.2 falla: asiento
   por documento.
2. **CxP**: factura de proveedor abierta por documento; saldos a favor como crédito.
3. **Inventario**: cantidad y costo según P2, después del conteo. Nunca ajuste por asiento a la
   cuenta de inventario.
4. **Resto del balance** en un asiento de apertura, con Ganancias acumuladas calculadas desde Sage;
   bancos con partidas en tránsito una por una; pasivo de anticipos de pedidos web.
5. **OBE = 0,00 por sí sola**; un residuo lo explica y firma el contador.
6. **Candado de eFactura del cargador** (bloqueante): la API no dice qué apps están conectadas, así
   que el cargador exige (a) captura fechada de «Mis apps» sin eFactura dentro del manifiesto que
   firma el «envíalo»; (b) tanda piloto de un documento, espera y relectura: `SyncToken` en 0, sin
   CUFE, sin adjunto, sin campos nuevos, correo «no enviar»; si algo cambió, aborta; (c) relectura
   de todos los saldos a los 30 min y a las 24 h de reconectar (E4). Además: marca fija, prefijo
   `SI-`, automatismos apagados (B0) y el feed del CDP excluye lo anterior al 1 ene 2027.
7. **Cuenta 422** en 0,00; usar la 315 por Id.
8. Para el contador: ITBMS retenido por clientes; anticipos web; mercancía en tránsito; cómo entran
   en Sage las facturas del 4 al 7 si se vuelve atrás.

## 9. Riesgos

| Riesgo | Prob. | Respuesta |
|---|---|---|
| eFactura emite saldos iniciales o facturas de 2026 al reconectar o al cobrar | baja (eFactura dice que no) | 7.2, 8.6, saldos antes de reconectar, reconexión en modo prueba (E4) |
| Alguien crea una factura con la app conectada antes de los saldos | media | la app no se conecta hasta E4; solo cotizaciones del 24 al 31 |
| La app o la DGI fallan el 4 ene y no hay emisión en lote | media | no entregar sin factura; contingencia definida antes del 28 (Fase F) |
| Notas de crédito genéricas sin CUFE original | segura | el contador las acepta antes del 22 |
| Soporte solo por WhatsApp en horario de oficina | segura | pruebas antes del 24; contacto con nombre |
| Código QR nuevo desactiva HKA | media | 7.1.1 por escrito con los dos PAC |
| «En vivo» no llega antes del 28 (afiliación, certificado) | media | pagar el 18; Control 4; B1 |
| Certificado vence el 17 ene | media | A3; `.p12` actual en mano |
| Folios insuficientes | alta | 7.1.9 |
| Contador no disponible | alta | A4 el 17 |
| Cola de auditoría | alta | dos PR; sin auditoría única |
| La API no hace algo que el plan supone | alta | P1, P2, P5, P6 el 16-17 |
| Datos fiscales mal inferidos (natural, extranjero, gobierno, DV viejo) | media | 7.3; A8 |
| Pedidos web cobrados sin factura o despachados | media | 1.2 |
| Saldos cargados dos veces o con delta | media | carga única desde el 31 (1.2) |
| Tercero con escritura en la real | segura | ventanas, conciliación diaria, revocación probada |
| Vuelta a Sage con facturas ya emitidas en QBO | baja | contador define antes del 28 |
| Procesos largos cortados en T3 | alta | tandas cortas; cargas largas en tmux del VPS como `codex` **(propuesta)** |

## 10. Plan B1 (decidido de antemano)

Se activa el **vie 18** si falla la comprobación anti-emisión (7.2) sin que el contador acepte la
CxC por asiento, o no hay contador; el **mar 22** si falla un criterio; el **lun 28** si falla el Control 4.

- Enero se factura en Sage. El certificado se renueva igual.
- En diciembre se cargan solo cuentas y proveedores en la real.
- eFactura sigue en preparación (afiliación, pruebas) con calma; ensayo general con la balanza
  real del 31 dic entre el 12 y el 16 ene.
- La apertura al 31 ene incluye los resultados acumulados de enero por cuenta.
- Si el 31 ene tampoco se puede, el 28 feb.

## 11. Decisiones que necesita Isaac

1. Aprobar esta versión 3 y los seis criterios del 22.
2. Enviar hoy las preguntas de la sección 7.1 a eFactura (y la del código QR a HKA).
3. Pagar la cotización cuando eFactura confirme por escrito el código QR y el certificado, a más
   tardar el vie 18.
4. Ventana de eFactura en modo prueba el vie 18 (C2), con «envíalo».
5. Urgencias del 24 al 31: cero excepciones o lista cerrada.
6. Noche de la extracción A5: hoy 16.
7. Contador: fechas y firma de la sección 8 y de las reglas 1.2.
8. Dónde corren las cargas largas: tu consola o tmux en el VPS.
