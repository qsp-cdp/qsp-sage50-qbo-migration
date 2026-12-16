-- proveedores_arranque.sql · Proveedores de Sage para QBO (ensayo de la simulación total, 16 dic 2026)
--
-- Criterio provisional (sin decisión de Isaac): todos los proveedores ACTIVOS de Sage, más los inactivos
-- con saldo por pagar distinto de 0 (para que el saldo inicial de CxP tenga a quién apuntar).
-- Lee sage_qbo.raw_vendors y raw_address (copia completa de Sage; la de julio hasta la extracción A5).
-- Solo lectura. La salida lleva datos de contacto: va a un CSV FUERA del repo y lo lee
-- qbo/proveedores.py plan, que exige --copia-esperada igual a copia_completa_de.
--
-- Uso típico: psql "$URL" -v ON_ERROR_STOP=1 --csv -f scripts/proveedores_arranque.sql > ~/.qsp-qbo/proveedores/arranque.csv

with copia as (
    select max(loaded_at)::date::text as copia_completa_de from sage_qbo.extract_batches where tabla = 'Vendors'
),
dir as (
    select distinct on (vendorrecordnumber)
           vendorrecordnumber, addressline1, addressline2, city, state, zip, country
      from sage_qbo.raw_address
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
  from sage_qbo.raw_vendors v
  left join dir d on d.vendorrecordnumber = v.vendorrecordnumber
 cross join copia
 where v.isinactive = '0' or coalesce(nullif(v.balance, '')::numeric, 0) <> 0
