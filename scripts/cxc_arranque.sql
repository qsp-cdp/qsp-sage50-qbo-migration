-- cxc_arranque.sql · Documentos abiertos de cuentas por cobrar al 30 nov 2026, uno por fila, tal como
-- salen del informe de antigüedad de Sage (AgedReceivables, lote aged_20261130 subido el 17 dic 2026 a
-- sage_qbo.antiguedad_cxc_20261130). Criterio del ensayo (17 dic): esta es la fuente de la carga; lo lee
-- qbo/saldos.py plan --que cxc. Solo lectura. La salida lleva datos de clientes: va fuera del repo.
-- copia_completa_de = fecha de carga del lote (no la del corte; el corte va aparte en --corte).

with copia as (
    select max(loaded_at)::date::text as copia_completa_de
      from sage_qbo.extract_batches where batch_id = 'aged_20261130' and tabla = 'AgedReceivables'
)
select a.sage_id, a.documento, a.fecha, a.monto_pendiente, a.monto_original, a.fila_origen, copia.copia_completa_de
  from sage_qbo.antiguedad_cxc_20261130 a cross join copia
 order by a.fila_origen::int;
