-- ordenes_arranque.sql · Órdenes abiertas y cotizaciones vigentes de Sage, una fila por línea (ENSAYO, 18 dic 2026)
--
-- Diarios de Sage (comprobado el 18 dic con las líneas: el 10 lleva proveedor y el 11 cliente):
--   10 = orden de compra (proveedor)  · abiertas: posoisclosed = '0'
--   11 = orden de venta (cliente)     · abiertas: posoisclosed = '0'
--   12 = cotización (cliente)         · vigentes: goodthrudate >= fecha de la copia (no se cierran en Sage)
-- Líneas: rowtype 0 con artículo = línea de artículo; rowtype 0 sin artículo = solo texto; rowtype 5 = ITBMS
-- (se informa, no se carga: el impuesto lo pone QBO). La fila 0 es la cabecera (CxC o CxP) y no se lee.
-- Lo recibido (qtyreceived) se descuenta en qbo/ordenes.py: solo se carga lo pendiente.
-- Solo lectura. Lleva Ids de clientes y proveedores y descripciones: el CSV va fuera del repo.
-- copia_completa_de = fecha de carga de raw_jrnlhdr_20261217.

with copia as (
    select max(loaded_at)::date as dia from sage_qbo.extract_batches where archivo = 'raw_jrnlhdr_20261217'
),
h as (
    select h.postorder, h.jrnlkey_journal as diario, h.reference, h.transactiondate::date as fecha,
           h.goodthrudate::date as vence, h.custvendid
      from sage_qbo.raw_jrnlhdr_20261217 h cross join copia
     where (h.jrnlkey_journal in ('10', '11') and h.posoisclosed = '0')
        or (h.jrnlkey_journal = '12' and h.goodthrudate::date >= copia.dia)
)
select case h.diario when '10' then 'OC' when '11' then 'OV' else 'CO' end as tipo,
       h.postorder                                   as sage_doc,
       h.reference                                   as referencia,
       h.fecha, h.vence,
       coalesce(c.customerid, v.vendorid)             as contraparte_id,
       r.rownumber                                   as fila,
       r.rowtype                                     as tipo_fila,
       l.itemid                                      as articulo,
       r.rowdescription                              as descripcion,
       r.quantity                                    as cantidad,
       r.qtyreceived                                 as recibido,
       r.unitcost                                    as precio,
       r.amount                                      as importe,
       (select dia::text from copia)                 as copia_completa_de
  from h
  join sage_qbo.raw_jrnlrow_20261217 r on r.postorder = h.postorder and r.rownumber <> '0'
  left join sage_qbo.raw_lineitem_20261217 l on l.itemrecordnumber = r.itemrecordnumber and r.itemrecordnumber <> '0'
  left join sage_qbo.raw_customers_20261217 c on h.diario in ('11', '12') and c.customerrecordnumber = h.custvendid
  left join sage_qbo.raw_vendors_20261217 v on h.diario = '10' and v.vendorrecordnumber = h.custvendid
 order by h.diario, h.postorder::int, r.rownumber::int
