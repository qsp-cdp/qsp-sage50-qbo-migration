# Limpieza de la empresa real antes de la carga (borrador para consulta)

Estado: **borrador**. No se ejecuta nada hasta que pase la consulta a Fable 5.2, Astra 6.2 y
Gemini Carbon (`docs/consultas/2026-12-04-limpieza-empresa-real.md`) e Isaac dé su «envíalo»
sobre la versión final.

Actualización del 9 dic: las claves de producción de «Test App» ya están habilitadas y el VPS
lee la empresa real con `qbo/qbo_produccion.py`, que **no tiene funciones de escritura**
(PR #15). Para limpiar hará falta un script aparte con escrituras, revisado y auditado por
separado, que solo se ejecute en la real tras el «envíalo».

## Situación

- Empresa real (Id. terminado en 2705), QBO Advanced, suscrita hace **más de 60 días**.
- Lectura del 3 dic (solo mirando): 157 cuentas, 983 clientes; 0 facturas, productos y
  proveedores. Isaac: son de un intento de migración fallido, no hay nada que conservar;
  los datos verdaderos están en Sage 50.
- La purga total de Intuit (`purgecompany`) solo existe en los primeros 60 días:
  [ayuda de Intuit](https://quickbooks.intuit.com/learn-support/en-us/help-article/intuit-subscriptions/delete-data-start-quickbooks-online/L0cpXkDlh_US_en_US).
  Queda descartada.
- La API de QuickBooks **no borra** clientes ni cuentas: solo los desactiva
  (`Active = false`). Las transacciones sí se pueden borrar.
- La «segunda empresa» que se vio era la pantalla de autorización del conector, que repetía
  la misma. Isaac cerró sesión y volvió a entrar (3 dic): QuickBooks no le ofrece elegir otra.
  Hay **una sola empresa destino**, la terminada en 2705, salvo que al conectar con claves de
  producción aparezca otro realm.

## Caminos

| Camino | Ventaja | Coste o riesgo |
|---|---|---|
| ~~A. Usar la segunda empresa~~ | Descartado el 3 dic: no existe otra empresa | — |
| B. Suscripción nueva para una empresa nueva | Empresa sin restos | Pago adicional mientras se cancela la vieja; reconfigurar usuarios, idioma, moneda, impuesto |
| C. Limpiar esta empresa por partes con nuestra app (este documento) | Sin coste; casi todo reversible | Quedan registros inactivos y cuentas que QBO no deja desactivar |

Recomendación: C, ensayado antes en una empresa de pruebas con datos de ejemplo.

## Procedimiento C

Herramienta: un script nuevo `qbo/limpiar_empresa.py` con los mismos modos que
`qbo/crear_cuentas.py` (`plan` solo lee; `aplicar` escribe) y las mismas protecciones:
la empresa debe coincidir con la autorizada, respaldo completo antes de escribir,
verificación al final.

### Paso 0. Requisitos

- Claves de producción y autorización de la app en la empresa real: **hecho el 9 dic**
  (solo lectura). Falta el script de limpieza con escrituras, auditado.
- Ensayo completo en una empresa sandbox con datos de ejemplo, con resultado limpio.
- «Envíalo» de Isaac sobre esta versión del procedimiento.

### Paso 1. Inventario y respaldo (solo lectura)

Contar y guardar en JSON, fuera del repo (`~/.qsp-qbo/respaldos/real-<fecha>/`):
cuentas, clientes, proveedores, empleados, productos, clases, ubicaciones, términos,
métodos de pago, impuestos (agencias, tasas, códigos), preferencias y **todas** las
transacciones por tipo (facturas, pagos, recibos, depósitos, asientos, cheques, gastos,
facturas de proveedor, notas de crédito, estimaciones, órdenes de compra).
Isaac recibe el resumen con totales, sin nombres. Si aparece algo inesperado
(transacciones, impuestos configurados, campos personalizados), el procedimiento se
detiene y se revisa.

### Paso 2. Transacciones (solo si el inventario encuentra alguna)

Se listan una por una y se borran con la API. **Es lo único irreversible**; por eso va
aparte y con su propio «envíalo». La lectura del 3 dic no vio ninguna factura, pero el
inventario debe confirmar que no hay otras.

### Paso 3. Clientes (983)

Para cada cliente, en dos escrituras:

1. Renombrar el nombre visible a `zz-viejo-<Id>` (único y sin datos personales), para
   que ningún nombre viejo choque con los clientes que se cargarán desde Sage. En QBO el
   nombre visible es único entre clientes, proveedores y empleados, también inactivos.
2. Desactivar (`Active = false`).

Los subclientes se desactivan antes que sus padres. Un cliente con saldo no se
desactiva: se detiene y se revisa. Reversible desde el respaldo.

### Paso 4. Cuentas (157)

- **Cuentas de sistema** (Cuentas por Cobrar, Cuentas por Pagar, Inventario, Costo de
  Ventas, Opening Balance Equity, Utilidades Retenidas, Fondos no Depositados): se
  conservan; `qbo/crear_cuentas.py` las identifica por subtipo y les pone nombre y número
  del mapeo. Si hay varias del mismo subtipo, las sobrantes se tratan como las demás.
- **Resto**: hijas antes que padres; renombrar a `zz-viejo <Id>`, quitar el número
  de cuenta y desactivar. Una cuenta con saldo o movimientos no se toca: se detiene.
- **Cuentas que QBO no deja desactivar** (por ejemplo las ligadas al impuesto de ventas o
  a funciones activas): se listan y se resuelven una por una; el cargador las verá y se
  detendrá si chocan con el mapeo.

### Paso 5. Resto de la configuración

Impuesto (ubicación Panamá), términos, métodos de pago, campos personalizados y
preferencias que dejó el intento fallido: no se tocan en este procedimiento. Se revisan
con el inventario y se deciden con la configuración del ITBMS.

### Paso 6. Verificación

- 0 clientes activos; solo cuentas de sistema activas (más las que QBO no deja tocar, ya
  listadas).
- `python3 qbo/crear_cuentas.py plan` contra la empresa real: **0 bloqueos**.
- Informe a Isaac con totales antes y después.

## Herramienta: `qbo/limpiar_empresa.py` (9 dic, para el ensayo)

Recoge lo que pidieron Fable 5.2 y Astra 6.2 en la consulta (Gemini pendiente; el resumen va a la
consulta cuando estén las tres):

- `inventario` y `plan` leen la empresa (sandbox o **real**, solo lectura) y guardan respaldo y plan
  en `~/.qsp-qbo/limpieza/<destino>/` (700/600). Nada se escribe antes de un plan sin bloqueos.
- Bloquea: cualquier transacción, balance de comprobación distinto de cero, cliente o cuenta con
  saldo, entidad que la API no deja consultar (salvo que Isaac la revise en pantalla:
  `--revisado`), y más de una cuenta activa del mismo subtipo de sistema (se elige cuál se
  conserva por Id con `--conservar`; ninguna se toca hasta decidirlo).
- `aplicar` rehace la lectura, se niega si la empresa cambió desde el plan (SyncToken o registros
  nuevos), **para al primer error**, deja diario antes y después de cada escritura y salta lo ya
  hecho al reanudar. `--tanda 5` hace solo 5 clientes y 3 cuentas.
- Clientes: una sola escritura (nombre `zz-viejo-<Id>` y desactivar). Cuentas: actualización
  completa (nombre `zz-viejo <Id>`, número vacío o `Z<Id>` con `--sin-numero z`, desactivar).
  Hijos antes que padres.
- `revertir` devuelve nombre, número y estado desde los diarios. `sembrar` y `reusar` (solo
  sandbox) crean registros de ensayo y prueban que nombre y número quedaron libres.
- Cuentas: dos escrituras (el ensayo mostró que QBO ignora nombre y número si en la misma
  escritura se desactiva): primero nombre y número con la cuenta activa, luego desactivar.
- **Empresa real (11 dic, PR #23, tras dos auditorías de Astra):**
  - `aplicar real` exige `--huella` del último plan, plan de menos de 24 horas y `--tanda N` o
    `--todo`; usa solo las opciones del plan. La huella cubre el plan entero (id único, opciones,
    cuentas conservadas, manifiesto con el SyncToken de TODOS los clientes y cuentas, y cada paso con
    su antes y después) y se recalcula al leerlo.
  - Antes de la primera escritura compara toda la empresa con el manifiesto: un registro nuevo,
    borrado o cambiado (también fuera del plan, como la 347) o a medias para todo sin escribir.
  - Solo se escriben clientes (en modo sparse) y cuentas del plan. Cada escritura queda en el
    diario con su SyncToken (fsync del archivo y de la carpeta). Un proceso a la vez.
  - `revertir real --huella` toma del plan qué registros y a qué estado volver; del diario solo el
    último SyncToken. Solo deshace lo que sigue exactamente como lo dejamos (también reanuda una
    reversión cortada); si alguien tocó un registro, o una escritura quedó sin respuesta, para sin
    escribir y pide conciliarlo a mano.
  - `verificar real --huella` comprueba cada paso contra su «después», las cuentas conservadas y
    que no haya registros nuevos activos.
  - No se puede hacer un plan nuevo con registros a medias; `--revisado` solo vale para lo que de
    verdad no se pudo consultar; un informe de saldos ilegible bloquea. `sembrar`, `reusar` y
    `--borrar-datos` se niegan en la real.
  - Nombres: el diario se escribe en JSON ASCII y se lee por LF (un nombre con U+2028 no lo rompe);
    en un registro activo el nombre se toma literal aunque termine en « (deleted)».
  - `revertir real` se niega si la empresa ya tiene transacciones o saldos: eso sería otra cosa.
  - Pruebas con API simulada: `python3 qbo/prueba_limpiar_simulada.py` (73 comprobaciones).
  - Ejecutarlo requiere el «envíalo» de Isaac.

Pendiente de decidir con Isaac (salió en la consulta): si a los clientes inactivos se les borran
también correo, teléfono y dirección; revocar la app del intento fallido si sigue conectada;
la moneda base ya no es motivo para el camino B: Isaac la cambió de PAB a USD el 10 dic (ver
`docs/decisions.md`); el inventario debe confirmar USD y la multidivisa apagada.

## Resultado del ensayo en el sandbox (10-11 dic)

- Tanda de 5 (8 de 8 escrituras), luego el resto (29 de 29); `verificar`: 0 clientes y cuentas de
  prueba activos y balance sin cambio (147,429.32).
- `reusar`: el nombre y el número quedaron libres (se creó un cliente y una cuenta con ellos).
- Segunda siembra: 19 de 19 escrituras y `revertir` las deshizo todas (19 de 19).
- QBO añade «(deleted)» al nombre de lo inactivo; por eso se renombra antes. En la empresa real
  (en español) añade « (eliminado)»: lo descubrió la primera escritura real el 12 dic (cliente 7330,
  el script paró); el script ya acepta ambos y reanuda contando ese cliente como hecho.
- 12 dic, segunda parada: QBO no deja desactivar la cuenta 295 «Activo no categorizado» porque
  forma parte de la banca en línea (HTTP 400, código 6000). Quedó renombrada y activa. El script
  ahora, ante ese rechazo, le devuelve su nombre y número originales y la conserva (anotado en el
  diario como `conservada_qbo`), y al reanudar termina la 295 desde donde quedó.
- 12 dic, auditoría de Astra 6.3 (T3 Code) de los PR 26 y 27: APTO CON CAMBIOS, sin bloqueantes.
  Aplicados: solo cuenta como banca en línea el JSON de QBO con únicamente errores 6000 y el texto
  «No puede eliminar esta cuenta … Banca en línea»; el rechazo se anota en el diario (fase `rechazo`)
  antes de restaurar, y sin esa línea una cuenta que quedó como antes no se da por conservada;
  `revertir` admite la restauración que devolvió el nombre pero no el número; `aplicar` se niega si
  el plan guarda un nombre inactivo con el sufijo de QBO (plan hecho antes del PR 26).
- 12 dic 19:18 UTC, corrida `--todo` desde T3 Code: T3 mató el proceso al cerrar el turno del hilo
  (aun con setsid y nohup). Quedaron 93 clientes hechos y el cliente 7422 con 'va' y sin respuesta.
  Con un 'va' abierto, `aplicar` y `plan` se niegan (a propósito). `conciliar real --huella H --id N`
  cierra ese registro mirando QBO: hecho si está como pide el plan con SyncToken = el de antes + 1
  (cliente), anulado si sigue intacto, y si no, a mano. Solo lee QBO y solo escribe en el diario.
  En T3 las corridas largas van en primer plano y por tandas.

## Plan de la empresa real (11 dic, solo lectura)

983 clientes y 157 cuentas; 0 proveedores, 0 empleados, 2 productos (aviso), sin transacciones,
balance 0, moneda USD, multidivisa apagada. Con `--conservar 347,315`: 983 clientes y 154 cuentas
por limpiar, se conservan 347, 315 y 346; sin bloqueos. No existen todavía las cuentas de sistema
de A/R, A/P, Opening Balance Equity ni Fondos no depositados: QBO las crea al primer uso y
`crear_cuentas.py` debe ajustarse para la real (aparte).

## Propuesta para el «envíalo»

1. Antes: nadie trabaja en QBO durante la limpieza; revocar en QBO cualquier app del intento
   fallido que siga conectada; Isaac revisa en pantalla lo que la API no ve (reglas de precios,
   campos personalizados, reglas bancarias).
2. Antes, repetir el ensayo en el sandbox con esta versión. Luego `plan real --conservar 347,315`
   (da la huella nueva).
3. `aplicar real --huella <huella> --tanda 5` (Claude revisa la salida y el diario).
4. Si todo cuadra: `aplicar real --huella <huella> --todo` (unas 983 + 2 × 154 escrituras, 12 a 15
   min) y `verificar real --huella <huella>`.
5. Si algo sale mal: para al primer error; `revertir real --huella <huella>` deshace con los diarios.

## Por comprobar en el ensayo (resuelto)

1. Si QBO añade «(deleted)» al nombre de lo desactivado y si eso libera el nombre.
2. Si al quitar el número de cuenta de una cuenta inactiva el número queda libre.
3. Qué cuentas creadas por QBO no se dejan desactivar.
4. Cuánto tarda: unas 2 × 983 + 3 × 157 escrituras; respetar el límite de la API
   (500 peticiones por minuto por empresa) con pausas y reintentos.
