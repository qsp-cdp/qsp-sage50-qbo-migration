-- diciembre_arranque.sql · Movimientos de Sage del 1 al 17 dic 2026, una fila por línea (ENSAYO, 18 dic 2026)
--
-- Se aplican en QBO encima de los saldos al 30 nov (qbo/diciembre.py). journalex de Sage:
--   8 factura · 9 nota de crédito · 3 cobro · 11 compra · 12 crédito de proveedor · 5 pago · 1 asiento general
-- (14, ajustes de inventario, vienen sin cantidad ni monto en la extracción: no se leen).
-- Filas: la 0 es la cabecera (cuenta de CxC/CxP o de caja); rowtype 0 = línea, 5 = ITBMS; 1, 2, 9, 10 son
-- costo e inventario que calcula QBO y no se leen. Enlaces (linktoanothertrx): cobro → factura o nota,
-- pago → compra o crédito, nota → factura. Del documento enlazado se da tipo, fecha, número y contraparte,
-- para hallarlo en QBO entre los de diciembre o entre los saldos SI- del 30 nov.
-- Al final, filas «SC»/«SP»: saldo actual de cada cliente y proveedor en Sage (raw_*.balance, misma copia),
-- que es el control de la carga.
-- Solo lectura. Lleva Ids de clientes y proveedores: el CSV va fuera del repo.

with copia as (
    select max(loaded_at)::date as dia from sage_qbo.extract_batches where archivo = 'raw_jrnlhdr_20261217'
),
h as (
    select h.* from sage_qbo.raw_jrnlhdr_20261217 h
     where h.transactiondate::date between date '2026-12-01' and date '2026-12-17'
       and h.journalex in ('1', '3', '5', '8', '9', '11', '12')
),
cv as (
    select customerrecordnumber as rec, customerid as id, 'C' as que from sage_qbo.raw_customers_20261217
    union all
    select vendorrecordnumber, vendorid, 'P' from sage_qbo.raw_vendors_20261217
)
select h.journalex                                         as ex,
       h.postorder                                         as sage_doc,
       h.reference                                         as referencia,
       h.transactiondate::date                             as fecha,
       c.id                                                as contraparte_id,
       r.rownumber                                         as fila,
       r.rowtype                                           as tipo_fila,
       l.itemid                                            as articulo,
       a.accountid                                         as cuenta,
       r.rowdescription                                    as descripcion,
       r.quantity                                          as cantidad,
       r.unitcost                                          as precio,
       r.amount                                            as importe,
       nullif(r.linktoanothertrx, '0')                     as enlace,
       d.journalex                                         as enlace_ex,
       d.reference                                         as enlace_ref,
       d.transactiondate::date                             as enlace_fecha,
       dc.id                                               as enlace_contraparte,
       (select dia::text from copia)                       as copia_completa_de
  from h
  join sage_qbo.raw_jrnlrow_20261217 r on r.postorder = h.postorder and r.rowtype in ('0', '5')
  left join sage_qbo.raw_lineitem_20261217 l on l.itemrecordnumber = r.itemrecordnumber and r.itemrecordnumber <> '0'
  left join sage_qbo.raw_chart_20261217 a on a.glacntnumber = r.glacntnumber
  left join cv c on c.rec = h.custvendid and c.que = case when h.journalex in ('3', '8', '9') then 'C' else 'P' end
                and h.journalex <> '1'
  left join sage_qbo.raw_jrnlhdr_20261217 d on d.postorder = r.linktoanothertrx and r.linktoanothertrx <> '0'
  left join cv dc on dc.rec = d.custvendid and dc.que = case when d.journalex in ('3', '8', '9') then 'C' else 'P' end
union all
select 'SC', null, null, null, customerid, null, null, null, null, null, null, null, balance, null, null, null, null, null,
       (select dia::text from copia)
  from sage_qbo.raw_customers_20261217 where balance::numeric <> 0
union all
select 'SP', null, null, null, vendorid, null, null, null, null, null, null, null, balance, null, null, null, null, null,
       (select dia::text from copia)
  from sage_qbo.raw_vendors_20261217 where balance::numeric <> 0
 order by 1, 2, 6
