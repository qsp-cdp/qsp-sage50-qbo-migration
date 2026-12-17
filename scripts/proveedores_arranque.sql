-- proveedores_arranque.sql · Proveedores de Sage para QBO (ensayo de la simulación total, 16 dic 2026)
--
-- Criterio provisional (sin decisión de Isaac): todos los proveedores ACTIVOS de Sage, más los inactivos
-- con saldo por pagar distinto de 0 (para que el saldo inicial de CxP tenga a quién apuntar).
-- Lee sage_qbo.raw_vendors y raw_address (copia completa de Sage; la de julio hasta la extracción A5).
-- 17 dic 2026: lee la copia fresca (tablas _20261217, lote 20261217_111920). La fecha de copia sale del
-- lote de ESA tabla (archivo), no de la última carga de cualquier tabla con el mismo nombre. Para la copia
-- del corte hay que cambiar el sufijo en las tres referencias.
-- Solo lectura. La salida lleva datos de contacto: va a un CSV FUERA del repo y lo lee
-- qbo/proveedores.py plan, que exige --copia-esperada igual a copia_completa_de.
--
-- Uso típico: psql "$URL" -v ON_ERROR_STOP=1 --csv -f scripts/proveedores_arranque.sql > ~/.qsp-qbo/proveedores/arranque.csv

with copia as (
    select max(loaded_at)::date::text as copia_completa_de from sage_qbo.extract_batches where archivo = 'raw_vendors_20261217'
),
dir as (
    select distinct on (vendorrecordnumber)
           vendorrecordnumber, addressline1, addressline2, city, state, zip, country
      from sage_qbo.raw_address_20261217
     where vendorrecordnumber not in ('', '0') and addresstypenumber = '0'
     order by vendorrecordnumber, addressrecordnumber::bigint
)
select v.vendorid                                        as sage_id,
       v.name                                            as nombre,
       v.isinactive                                      as inactivo,
       v.contact                                         as contacto,
       v.email                                           as correo,
       v.phonenumber                                     as telefono,
       v.phonenumber2                                    as telefono2,
       v.faxnumber                                       as fax,
       v.webaddress                                      as web,
       v.ouraccountwiththem                              as nuestra_cuenta,
       v.customfield1                                    as ruc,
       v.customfield2                                    as dv,
       d.addressline1                                    as linea1,
       d.addressline2                                    as linea2,
       d.city                                            as ciudad,
       d.state                                           as provincia,
       d.zip                                             as codigo_postal,
       d.country                                         as pais,
       v.duedays                                         as plazo_dias,
       coalesce(nullif(v.balance, '')::numeric, 0)       as saldo_copia,
       v.lastinvoicedate                                 as ultima_factura,
       true                                              as en_copia_completa,
       copia.copia_completa_de
  from sage_qbo.raw_vendors_20261217 v
  left join dir d on d.vendorrecordnumber = v.vendorrecordnumber
 cross join copia
 where v.isinactive = '0' or coalesce(nullif(v.balance, '')::numeric, 0) <> 0
    -- y todo proveedor con documentos abiertos en la antigüedad al corte
    or exists (select 1 from sage_qbo.antiguedad_cxp_20261130 a where a.sage_id = v.vendorid)
