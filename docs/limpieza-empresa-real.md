# Limpieza de la empresa real antes de la carga (borrador para consulta)

Estado: **borrador**. No se ejecuta nada hasta que pase la consulta a Fable 5.2, Astra 6.2 y
Gemini Carbon (`docs/consultas/2026-12-04-limpieza-empresa-real.md`) e Isaac dé su «envíalo»
sobre la versión final. Ejecutarlo requiere además las claves de producción de Intuit
para la app propia «Test App» del espacio «QSS - Sandbox» (registro de tareas).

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

- Claves de producción y autorización de la app en la empresa real (Isaac la conecta).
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

## Por comprobar en el ensayo

1. Si QBO añade «(deleted)» al nombre de lo desactivado y si eso libera el nombre.
2. Si al quitar el número de cuenta de una cuenta inactiva el número queda libre.
3. Qué cuentas creadas por QBO no se dejan desactivar.
4. Cuánto tarda: unas 2 × 983 + 3 × 157 escrituras; respetar el límite de la API
   (500 peticiones por minuto por empresa) con pausas y reintentos.
