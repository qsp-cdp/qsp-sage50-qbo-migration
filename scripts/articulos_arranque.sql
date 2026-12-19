-- articulos_arranque.sql · Artículos de Sage para QBO con su existencia y costo al corte (ensayo, 18 dic 2026)
--
-- Criterio del ensayo: todos los artículos ACTIVOS de Sage, más los inactivos que tengan existencia en el
-- informe de valoración al 30 nov (Inventory Valuation Report, subido a sage_qbo.valoracion_inv_20261130,
-- lote val_20261130). Cantidad y valor salen de ese informe, no de los movimientos (raw_inventorycosts no da
-- un total confiable). Las cuentas van con el número de Sage (accountid), que es el AcctNum de las cuentas
-- creadas en QBO por qbo/crear_cuentas.py.
-- Solo lectura. Sin datos personales; igual va a un CSV fuera del repo como los demás.
-- copia_completa_de = fecha del lote del maestro de artículos (raw_lineitem_20261217).

with copia as (
    select max(loaded_at)::date::text as copia_completa_de from sage_qbo.extract_batches where archivo = 'raw_lineitem_20261217'
),
val as (
    select item_id, cantidad, valor, fila_origen from sage_qbo.valoracion_inv_20261130
),
cta as (
    select glacntnumber, accountid from sage_qbo.raw_chart_20261217
)
select l.itemid                                          as sage_id,
       l.itemdescription                                 as descripcion,
       l.salesdescription                                as desc_venta,
       l.purchasedescription                             as desc_compra,
       l.itemclass                                       as clase,
       l.itemisinactive                                  as inactivo,
       l.upc_sku                                         as sku,
       l.pricelevel1amount                               as precio,
       l.laborcost                                       as costo_ultimo,
       l.taxflag                                         as taxflag,
       cv.accountid                                      as cta_venta,
       ci.accountid                                      as cta_inventario,
       cc.accountid                                      as cta_costo,
       v.cantidad                                        as cantidad_corte,
       v.valor                                           as valor_corte,
       v.fila_origen                                     as fila_valoracion,
       copia.copia_completa_de
  from sage_qbo.raw_lineitem_20261217 l
  left join val v on v.item_id = l.itemid
  left join cta cv on cv.glacntnumber = l.saleacctrecordnumber
  left join cta ci on ci.glacntnumber = l.invacctrecordnumber
  left join cta cc on cc.glacntnumber = l.cogsacctrecordnumber
 cross join copia
 where l.itemisinactive = '0'
    -- y todo artículo inactivo con existencia en la valoración al corte
    or v.item_id is not null
 order by l.itemid
