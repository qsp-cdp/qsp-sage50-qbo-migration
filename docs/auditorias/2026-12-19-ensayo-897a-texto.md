# Orden de auditoría: cargadores del ensayo completo en el sandbox 897a (17 y 18 dic 2026)

Texto exacto que se pega en el hilo de T3 Code (Astra 6.3 primero, luego Gemini 4 Carbon) y que recibe
Fable. Auditor en solo lectura.

---

Eres auditor en solo lectura de este repositorio (rama `claude/project-thread-f59qoc`, commit 038624e).
No ejecutes nada que hable con QuickBooks, con la base de datos ni con la red; no edites archivos ni hagas
commits. Puedes leer archivos, usar `git log/show/diff` y `python3 -m py_compile`.

**Contexto.** Quick Service Supplies migra de Sage 50 a QuickBooks Online Advanced. Corte 31 dic 2026; la
carga oficial en la empresa REAL será el 23 dic y, salvo decisión de Isaac, solo saldos iniciales (clientes,
proveedores, artículos con existencia, asiento de apertura, CxC y CxP por documento). Los días 17 y 18 se
ensayó TODO en el sandbox vacío 897a con estos cargadores, que corre el usuario Unix `qbo-mig` por el
lanzador de lista cerrada `scripts/qbo-mig-run.sh` (lo auditó Gemini: APTO en 35dd5aad) y `qbo/vacio.sh`.
Nada de esto ha tocado la empresa real. Tu última revisión de los cargadores fue `saldos.py` en 39ca30c0.

Diferencia a auditar: `git diff 39ca30c0 038624e` (18 archivos, ~2,300 líneas). Por archivo:

| Archivo | Qué hace | Resultado en 897a |
|---|---|---|
| qbo/proveedores.py, qbo/saldos.py | marca del proveedor en AcctNum (Vendor no guarda Notes); preferencias | 220 proveedores; CxC 639 docs y CxP 131 = plan |
| qbo/articulos.py + scripts/articulos_arranque.sql | 1,734 artículos con existencia y costo al 30 nov; negativos en cero | 1,733 verificados; 1 DUPLICADO (ver abajo) |
| qbo/apertura.py + scripts/apertura_arranque.sql + generar_mapeo_cuentas.py | asiento de apertura desde el balance de Sage; cuentas de ajuste | 40 líneas, 568,894.77, sin diferencias |
| qbo/clientes.py, qbo/clientes_fe.py, qbo/marcas.py | RUC en «Otro», plazos Neto 30/60, teléfonos; marcas.py borra las marcas MIG al final | 3,457 + 189 actualizados |
| qbo/ordenes.py + scripts/ordenes_arranque.sql | OC, OV (como Estimate) y cotizaciones vigentes | 1,177 de 1,331 |
| qbo/diciembre.py + scripts/diciembre_arranque.sql | movimientos 1-17 dic: facturas, notas, compras, cobros, pagos, gastos, asientos | 1,190 docs; 5,374 clientes y 215 proveedores con saldo igual a Sage |

Hechos conocidos (no hace falta volver a encontrarlos):
- `articulos.py`: una respuesta HTTP 200 sin `Item` cortó la primera corrida; el artículo se creó igual y al
  repetir con el mismo requestid QBO dio 6000 y luego quedó DUPLICADO (dos Items con el mismo nombre). El
  requestid no protegió. Desde 7f47f735, tras un error o una respuesta sin entidad se busca por nombre antes de
  seguir y al final se listan nombres repetidos.
- `JournalEntry.TotalAmt` siempre vale 0 en la API; `diciembre.py` ya suma los débitos (038624e).
- `diciembre.py` corrige el bloqueo de asientos en la carga y no en el plan, para no cambiar la huella.
- La API de QBO no tiene órdenes de venta; van como Estimate «OV-».
- 150 cotizaciones y 18 movimientos quedaron fuera por clientes que no estaban en la lista corta de clientes.

**Preguntas** (prioridad: lo que pasará a la empresa REAL el 23 dic: proveedores, saldos, artículos,
apertura, clientes, clientes_fe y marcas):
1. ¿Algún cargador puede duplicar o dejar a medias un registro tras una respuesta dudosa (error, 200 sin
   entidad, corte), o dar por hecho algo que no se verificó al releer?
2. ¿Algún cargador puede escribir fuera del sandbox o en una empresa distinta de la esperada? (`vacio.sh`,
   comprobación de realm, b028.)
3. `apertura.py`: ¿la regla del asiento (resultados del año a 39005, diferencia mayor vs auxiliar a 11900,
   12900 y 20900, descuadre de Sage a 39900) puede dejar mal la apertura si CxC, CxP o artículos se cargan
   con otro plan o a medias?
4. `marcas.py` es el último paso: ¿puede borrar una marca antes de que exista la correspondencia guardada, o
   dejar a los cargadores sin forma de reconocer lo suyo en una reanudación?
5. `diciembre.py`: ¿la aplicación de cobros y pagos a documentos SI- por (contraparte, número) puede aplicar a
   un documento equivocado? ¿El orden de las operaciones puede crear un pago antes que su factura?
6. Privacidad: ¿algún mensaje imprime nombres, RUC, correos o teléfonos? ¿Algún archivo con datos va dentro
   del repo o sin permisos 600?
7. ¿Qué cambiarías antes de usar proveedores, saldos, artículos, apertura, clientes_fe y marcas en la
   empresa real (que hoy NO tienen modo real; habría que añadirlo)?

Marca BLOQUEANTE solo con un escenario realista y concreto. Termina con un dictamen: APTO, APTO CON CAMBIOS
(lista numerada) o NO APTO (motivo).
