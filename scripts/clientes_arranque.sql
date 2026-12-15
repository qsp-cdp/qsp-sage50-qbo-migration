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
-- Uso típico: psql "$URL" -v ON_ERROR_STOP=1 --csv -f scripts/clientes_arranque.sql > ~/.qsp-qbo/clientes/arranque.csv

with dir as (
    -- Dirección de facturación (tipo 0). Si hubiera más de una, la de número de registro menor.
    select distinct on (customerrecordnumber)
           customerrecordnumber, addressline1, addressline2, city, state, zip, country
      from sage_qbo.raw_address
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
           coalesce(nullif(r.balance, '')::numeric, 0)          as saldo_julio,
           f.lastinvoicedate                                    as ultima_factura,
           (r.customerid is not null)                           as en_copia_completa,
           (f.lastinvoicedate between '2026-01-01' and '2026-12-31') as por_factura_2026,
           (coalesce(nullif(r.balance, '')::numeric, 0) <> 0)   as por_saldo,
           (upper(trim(coalesce(r.customfield3, ''))) = 'G')    as por_institucional
      from sage_qbo.feed_customers f
      left join sage_qbo.raw_customers r using (customerid)
      left join dir d on d.customerrecordnumber = f.customerrecordnumber
)
select *
  from base
 where por_factura_2026 or por_saldo or por_institucional
 order by sage_id;
