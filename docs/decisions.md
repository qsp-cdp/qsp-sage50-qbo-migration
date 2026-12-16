# Decisiones de Isaac

> Solo se añade. Una decisión revertida se registra como entrada nueva.
> Formato: fecha, contexto, decisión, quién decidió y fuente (mensaje o hilo).

## 2026-07 Descartar Zoho Books
Fuente: chat «Migración de Sage 50 a QuickBooks Online» (jul 2026).

## 2026-08-26 Aplazar la migración a fin de año
Fuente: `qsp-cdp-docs`, `docs/design/2026-08-26-sage-cdp-feed.md`.

## 2026-11-23 Empresa destino «Quick Service Supplies», edición Advanced
Fuente: Isaac en el proyecto de Claude.

## 2026-11-23 Factura fiscal con The Factory HKA Panamá
Fuente: Isaac en el proyecto de Claude. Módulo para QBO por confirmar con HKA.

## 2026-11-23 Fusión de clientes solo si no rompe los datos migrados
Fuente: Isaac en el proyecto de Claude.

## 2026-11-30 Repositorio propio privado para la migración
Contexto: guía del Proyecto CDP para trabajar con T3 Code.
Decisión: la migración vive en `qsp-cdp/qsp-sage50-qbo-migration`; los scripts de
extracción de Sage siguen en `qsp-cdp/qsp-cdp-docs` y se citan por SHA.
Quién decidió: Isaac, en el hilo «Llevar la migración a T3 Code».

## 2026-11-30 Doble auditoría y T3 Code separado
Contexto: la guía proponía a Astra como único auditor y un T3 Code compartido.
Decisión: auditan Astra y Gemini Carbon («Ambos auditan, es un proyecto vital
para nosotros»). La migración usa un T3 Code separado del CDP mientras dure.
Quién decidió: Isaac, en el chat del proyecto.
Actualización 2026-11-30: Isaac confirmó que Gemini Carbon está instalado en T3 Code.
Actualización 2026-11-30: un solo auditor trabaja a la vez («Puede trabajar 1 auditor
por vez»), contando todos los proyectos del VPS.
Actualización 2026-11-30: el T3 Code de la migración va en el mismo VPS, con
instancia y puerto propios («Si en el mismo VPS»).

## 2026-12-01 T3 Code es el espacio de trabajo; el proyecto de Claude coordina
Contexto: hasta ahora T3 Code solo revisaba y auditaba, y escribía el proyecto de Claude.
Decisión: los modelos escriben en el repo desde T3 Code, por rama y PR en borrador;
el proyecto de Claude coordina. Se mantienen: Sage solo lectura, nada en QuickBooks
sin la firma de Isaac, auditan Astra y Gemini Carbon, un solo auditor a la vez.
Quién decidió: Isaac, en el chat del proyecto («Pero T3 Code sería el nuevo espacio
de trabajo», «Desde aquí coordinamos») y en una tarjeta de decisión («Se trabaja en
T3 Code»).
Actualización 2026-12-01: Isaac aprobó el equipo (escribe Claude; revisa Sol;
consultan y auditan Astra y Gemini 4 Carbon) y la lista de comandos de lectura
para Gemini («Aprobado el equipo y los ajustes de Gemini»).

## 2026-12-01 Astra y Gemini Carbon también son consultores
Decisión: antes de cambios delicados, como fusionar clientes, se pide opinión a
Astra y a Gemini Carbon, además de la auditoría posterior. Su opinión es consejo;
decide Isaac.
Quién decidió: Isaac, en el chat del proyecto («La idea es que también actúen como
Consultores…»).

## 2026-12-01 Escribir en el sandbox de QuickBooks no necesita firma
Contexto: la auditoría de prueba de Astra (hallazgo 1) vio que `AGENTS.md` pedía la
firma de Isaac para todo QuickBooks y la política dejaba el sandbox en Nivel 1.
Decisión: el sandbox es libre dentro del encargo; la empresa real sigue necesitando
«envíalo» para cada carga. Sage sigue siendo solo lectura en todos los niveles.
Quién decidió: Isaac, en una tarjeta de decisión («No, el sandbox es libre»).

## 2026-12-02 Plan de cuentas: solo las cuentas en uso
Contexto: el mapeo (`docs/mapeo-plan-de-cuentas.md`) halló 105 de 195 cuentas de Sage
sin saldo ni movimiento en 12 meses (copia del 2026-07-23).
Decisión: en QBO se crean solo las 90 en uso (85 nuevas y 5 de sistema renombradas).
Una cuenta «no crear» con saldo en la balanza del 31 dic pasa a «crear».
Quién decidió: Isaac, en una tarjeta de decisión («Solo las 90 en uso»).

## 2026-12-03 Consultar a Fable 5.2, Astra 6.2 y Gemini Carbon en los pasos decisivos
Decisión: en los pasos decisivos o complicados se pide consultoría a los tres antes de avanzar.
Amplía la consulta previa del 2026-12-01 (que era solo con Astra y Gemini Carbon).
Quién decidió: Isaac, en el chat del proyecto («Para avanzar sin dudas»).
Primera aplicación: `docs/consultas/2026-12-03-plan-de-cuentas.md`.

## 2026-12-04 Dejar fuera del plan cuatro cuentas sin movimiento
Decisión: no se crean 66060 (Tasa Única), 50016 y 50025 (aduana) ni 40500 (devoluciones), que no
tuvieron movimiento en 12 meses; si hicieran falta, se crean a mano.
Quién decidió: Isaac, en el chat del proyecto («Podemos dejar fuera las 4 cuentas»).


## 2026-12-10 Moneda base USD en la empresa real
Decisión: la moneda base de la empresa real pasa de PAB a USD, igual que el sandbox, Sage y los
demás sistemas. QBO lo permite mientras la multidivisa no se haya activado nunca (ayuda de Intuit);
la DGI acepta USD y PAB en la factura electrónica (falta que HKA lo confirme para su módulo de QBO).
No activar la multidivisa: fijaría la moneda para siempre.
Quién decidió: Isaac, en el chat del proyecto («lo cambié»; lo hizo él en pantalla). Pendiente de
confirmar con `python3 qbo/limpiar_empresa.py inventario real`.

## 2026-12-10 Los clientes viejos conservan sus datos de contacto
Decisión: al limpiar la empresa real, los clientes del intento fallido se renombran y desactivan,
pero no se les borra correo, teléfono ni dirección (`limpiar_empresa.py` sin `--borrar-datos`).
Quién decidió: Isaac, en una tarjeta de decisión («No, dejarlos»), tras la consulta del 9-10 dic.

## 2026-12-11 Cuentas de sistema que se conservan en la empresa real
Decisión: de las cuentas de sistema repetidas del intento fallido se conservan la Id 347
«Activo de inventario» (Inventory) y la Id 315 «Ganancias acumuladas» (RetainedEarnings); la 346
«Costo de las ventas» se conserva por ser la única de su subtipo. Las demás repetidas (334, 409 y
422) se limpian con el resto.
Quién decidió: Isaac eligió la 347 en una tarjeta de decisión; la 315 la propuso Claude por ser la
original (la 422 es la copia «( 422 )»). Plan de solo lectura del 11 dic sin bloqueos.

## 2026-12-12 La cuenta 295 «Activo no categorizado» se conserva
Decisión: QuickBooks no deja desactivar la 295 porque forma parte de la banca en línea (HTTP 400,
código 6000). Se dejó con su nombre y número originales, activa, y se conserva; los planes nuevos de
limpieza la excluyen con `--conservar 347,315,295`. Si hubiera que revertir toda la limpieza, se
revierte primero el plan nuevo y después el 4dded91d3ad0 del 12 dic (cada huella cubre lo suyo).
Quién decidió: Isaac, en una tarjeta de decisión («Intégralo y sigue», PR 27), tras la parada en la 295.

## 2026-12-12 Astra pasa a GPT-6.3 Astra
Decisión: el consultor y primer auditor Astra usa GPT-6.3 Astra (`gpt-6.3-astra`) en lugar de
GPT-6.2 Astra, en la herramienta `openai-auditor` de la PC Gerencia y en T3 Code (proveedor «Codex»,
copia de lectura). Identificador comprobado el 12 dic en la lista de modelos de OpenAI
(developers.openai.com/api/docs/models). Sol sigue en GPT-6.2 Sol. Las consultas y auditorías ya
hechas con la 6.2 no se repiten ni se reescriben; las condiciones que dejó Astra 6.2 en el PR #23
siguen en pie.
Quién decidió: Isaac, en el chat del proyecto («Vamos a cambiar el modelo GPT 6.2 a 6.3 Astra el
nuevo modelo»).

## 2026-12-14 La cuenta 422 (segunda «Ganancias acumuladas») se conserva
Decisión: QuickBooks rechaza cualquier cambio a la 422 («Solo puede haber una cuenta del tipo de
detalles Ganancias acumuladas»), porque ya existe la 315. Se deja como está, activa y sin saldo, junto
a la 315; los planes de limpieza la excluyen con `--conservar 347,315,295,422`. El cargador de cuentas
debe usar la 315.
Quién decidió: Isaac, en una tarjeta de decisión («Sí, concilia y haz el plan»), tras la parada en la 422.

## 2026-12-14 Cierre de facturación en Sage el 23 dic, condicionado
Contexto: plan de acción v2 (`docs/plan-de-accion.md`) y consulta a los tres consultores del 14 dic.
Decisión: si el martes 22 dic se cumplen los cinco criterios de «avance sólido» (conector QBO→HKA
existente con una factura con CUFE en DEMO; los dos PR de escritura aptos de Astra y Gemini; ensayo
de saldos cuadrado en sandbox; cuentas y proveedores en la real y clientes y artículos con plan sin
bloqueos; certificado en trámite con fecha y contador con fecha), la última factura en Sage es el
23 dic. Del 24 al 31 dic no hay ventas ni recepción de mercancía; Sage sigue para cobros, pagos y
planilla hasta el 31. Pedidos web se toman y se facturan en QBO el 4 ene. 28 a 30 dic: pruebas con
los datos reales del 23. Si falta un criterio, se sigue facturando en Sage y el corte pasa al 31 ene.
Quién decidió: Isaac, en el chat del proyecto («Hay posibilidades que podemos hacer un cierre el día
23 de diciembre… Eso podría autorizarlo… Siempre y cuando tengamos un avance sólido» y «Si, asi como
indicas»); confirmó por separado ventas, recepciones y pedidos web («Si», 14 dic 19:29 hora de Panamá). Pendiente: pasar el cambio por los tres consultores el 15 dic.

## 2026-12-16 Consulta del plan v3: eFactura y cierre del 23
Contexto: plan v3 (`docs/plan-de-accion.md`) y consulta `docs/consultas/2026-12-16-efactura-y-cierre-23.md`.
Resultado: Fable, Astra y Gemini dicen «adelante con cambios» para eFactura PTY como PAC desde QBO y
para el cierre del 23 dic; probabilidad del 4 ene 40, 60 y 65 %. Cambios incorporados al plan v3.
Hecho: Isaac desconectó la app de eFactura de la empresa real el 16 dic.
Isaac aprobó el plan v3 y los seis criterios del 22 en una tarjeta de decisión («Sí, apruebo la versión 3», 16 dic, 11:10 hora de Panamá).
