-- apertura_arranque.sql · Balance de comprobación de Sage al corte, para el asiento de apertura (ensayo, 18 dic 2026)
--
-- Fuente: informe «General Ledger Trial Balance» de Sage al 30 nov 2026, subido a
-- sage_qbo.balance_comprobacion_20261130 (lote bal_20261130, sha256 del PDF en extract_batches).
-- Solo lectura. Sin datos personales. copia_completa_de = fecha de carga de ese lote.

with copia as (
    select max(loaded_at)::date::text as copia_completa_de from sage_qbo.extract_batches where batch_id = 'bal_20261130'
)
select b.cuenta, b.descripcion, b.debito, b.credito, b.fila_origen, copia.copia_completa_de
  from sage_qbo.balance_comprobacion_20261130 b
 cross join copia
 order by b.cuenta
