-- clientes_arranque.sql · Lista corta de clientes para QBO (criterio aprobado por Isaac el 23 nov 2026)
--
-- Arranque = última factura en 2026, o saldo por cobrar distinto de 0, o tipo G (institucional).
-- Lee el esquema sage_qbo del Supabase del CDP: feed_customers (al día) y raw_customers y raw_address
-- (copia completa de Sage; la de julio hasta la nueva extracción A5). Solo lectura.
-- La salida tiene datos personales: va a un CSV FUERA del repo (.gitignore ya excluye *.csv) y lo lee
-- qbo/clientes.py plan. Los clientes creados después de la última copia completa salen sin datos
-- fiscales ni dirección (columna en_copia_completa = false).
--
-- Saldo y tipo G salen de la copia completa: para el arranque hay que correrla sobre la copia del corte
-- (extracción A5 y la final), no sobre la de julio; con la de julio un cliente que ya pagó entra por su saldo
-- viejo y una institución nueva sin factura queda fuera. Correrla antes del 1 ene 2027: si el feed ya trae
-- una factura de 2027, la última factura no dice si hubo otra en 2026.
--
-- copia_completa_de: fecha de carga de la última copia de raw_customers; qbo/clientes.py plan la imprime.
-- 17 dic 2026: lee la copia fresca (tablas _20261217, lote 20261217_111920). La fecha de copia sale del
-- lote de ESA tabla (archivo), no de la última carga de cualquier tabla con el mismo nombre. Para la copia
-- del corte hay que cambiar el sufijo en las tres referencias.
-- por_factura_posterior marca a quien ya facturó en 2027 (se corrió tarde): hay que revisarlo a mano.
--
-- Uso típico: psql "$URL" -v ON_ERROR_STOP=1 --csv -f scripts/clientes_arranque.sql > ~/.qsp-qbo/clientes/arranque.csv

with copia as (
    select max(loaded_at)::date::text as copia_completa_de from sage_qbo.extract_batches where archivo = 'raw_customers_20261217'
),
dir as (
    -- Dirección de facturación (tipo 0). Si hubiera más de una, la de número de registro menor.
    select distinct on (customerrecordnumber)
           customerrecordnumber, addressline1, addressline2, city, state, zip, country
      from sage_qbo.raw_address_20261217
     where customerrecordnumber not in ('', '0') and addresstypenumber = '0'
     order by customerrecordnumber, addressrecordnumber::bigint
),
base as (
    select f.customerid                                         as sage_id,
           f.customer_bill_name                                 as nombre,
           f.customerisinactive                                 as inactivo,
           f.email_address                                      as correo,
           f.phone_number                                       as telefono,
           r.phonenumber2                                       as telefono2,
           r.customfield1                                       as ruc,
           r.customfield2                                       as dv,
           r.customfield3                                       as tipo,
           d.addressline1                                       as linea1,
           d.addressline2                                       as linea2,
           d.city                                               as ciudad,
           d.state                                              as provincia,
           d.zip                                                as codigo_postal,
           d.country                                            as pais,
           r.terms_duedays                                      as plazo_dias,
           f.pricelevel                                         as nivel_precio,
           coalesce(nullif(r.balance, '')::numeric, 0)          as saldo_copia,
           f.lastinvoicedate                                    as ultima_factura,
           (r.customerid is not null)                           as en_copia_completa,
           (f.lastinvoicedate between '2026-01-01' and '2026-12-31') as por_factura_2026,
           (coalesce(nullif(r.balance, '')::numeric, 0) <> 0)   as por_saldo,
           (upper(trim(coalesce(r.customfield3, ''))) = 'G')    as por_institucional,
           (f.lastinvoicedate > '2026-12-31')                   as por_factura_posterior
      from sage_qbo.feed_customers f
      left join sage_qbo.raw_customers_20261217 r using (customerid)
      left join dir d on d.customerrecordnumber = f.customerrecordnumber
)
select base.*, copia.copia_completa_de
  from base cross join copia
 where por_factura_2026 or por_saldo or por_institucional or por_factura_posterior
    -- y todo cliente con documentos abiertos en la antigüedad al corte (Gemini, 17 dic): si pagó después
    -- del corte su saldo de hoy es 0 y quedaría fuera, sin a quién cargarle el documento.
    or exists (select 1 from sage_qbo.antiguedad_cxc_20261130 a where a.sage_id = base.sage_id)
 order by sage_id;
