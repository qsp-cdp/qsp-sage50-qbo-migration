# Consulta: plan v3 con eFactura PTY y cierre de facturación el 23 dic

Fecha: 2026-12-16. Consultores: Fable 5.2, GPT-6.3 Astra y Gemini 4 Carbon, por separado, con este
mismo texto y sin ver las otras respuestas (`docs/operations/consulta-previa.md`).

## Qué se decide

1. Si se adopta **eFactura PTY** como PAC para emitir desde QuickBooks (HKA sigue con Sage hasta el
   corte), con su app conectada a la empresa real con acceso de lectura y escritura.
2. Si el **cierre de facturación en Sage el 23 dic** (decidido por Isaac con condiciones) está bien
   planteado, y cómo queda el calendario del 16 al 31 dic.

Ya decidido y no se reabre: solo saldos iniciales; QBO Advanced US con ubicación Panamá, USD sin
multidivisa; reglas de firma y auditoría; cierre del 23 sujeto a cinco criterios el mar 22 dic.

## Material

- `docs/plan-de-accion.md`: la sección «Cambios de la versión 3» y el apartado «Cambio del 14 dic»
  son lo nuevo; el resto es la versión 2 que ya dictaminaste el 14 dic.
- `docs/decisions.md`: la decisión del 2026-12-14 sobre el cierre del 23.
- Hoy es miércoles 16 dic 2026. Feriado el lunes 21 dic. Control externo el vie 18; decisión del
  cierre el mar 22; última factura en Sage el mié 23.

## Preguntas

1. **Viabilidad.** Con eFactura probado en la real (CUFE en modo prueba), ¿cómo cambia tu
   probabilidad de facturar en QBO el 4 ene? ¿Qué es ahora el camino crítico?
2. **eFactura como PAC.** ¿Riesgos de operar con dos PAC (HKA con Sage hasta el 23 o el 31, eFactura
   con QBO desde el 4 ene): código QR, certificado, punto de facturación, numeración, notas de
   crédito sobre facturas de Sage? ¿Qué debe quedar por escrito con eFactura antes de pagar?
3. **Acceso de un tercero.** ¿Es aceptable que la app de eFactura tenga lectura y escritura en la
   empresa real? ¿Con qué condiciones (cuándo se conecta, qué se vigila, cómo se revoca)?
4. **Desconexión y reconexión.** Se desconecta hoy y se reconecta después de cargar saldos. ¿Qué
   hay que comprobar antes de reconectar para que no emita las facturas de saldo inicial ni otras
   abiertas? ¿Qué candado debe tener el cargador?
5. **Datos fiscales.** RUC en «Otro», ubicación DGI en el código postal, DV y tipo calculados por
   eFactura. ¿Qué casos hay que probar antes del 22 (persona natural, extranjero, gobierno,
   consumidor final, RUC sin DV en Sage) y qué hacer con los clientes sin ubicación?
6. **Cierre del 23.** ¿De acuerdo con congelar ventas y recepción de mercancía del 24 al 31, conteo el
   24, ensayo completo del 28 al 30 con datos reales del 23 y apertura del 1 al 3 ene? ¿Qué riesgos
   añade (cobros y pagos del 24 al 31, compras en tránsito, pedidos web)?
7. **Criterios del mar 22.** ¿Son correctos los cinco criterios, con el criterio 1 ajustado a
   eFactura? ¿Cambiarías alguno?
8. **Calendario del 16 al 23.** ¿Qué orden propones para estos 5 días hábiles (extracción de Sage,
   firmas, pruebas de API, dos PR con doble auditoría, cuentas y proveedores en la real, pruebas de
   eFactura)? ¿Qué sacrificarías si no da el tiempo?
9. Cualquier otra corrección.

## Forma de la respuesta

Por pregunta: de acuerdo o en desacuerdo, motivo y cambio concreto con fecha. Al final un veredicto
(«adelante», «adelante con cambios» o «no») sobre eFactura y otro sobre el cierre del 23, y la
probabilidad de facturar en QBO el 4 ene. BLOQUEANTE solo con escenario realista de daño. Sin
secretos ni datos personales.

## Respuestas

Las tres respondieron por separado el 16 dic. Textos completos fuera del repo: Fable y Astra en
`/mnt/project-files/migracion-qbo/consulta-plan-v3/respuestas-fable-astra.md`; Gemini en el VPS,
`/home/claude/navegador/salidas/gemini-plan-v3-2026-12-16.md` (hilo T3 be09b29a, leyó FETCH_HEAD
7b2643f; también leyó con su lector archivos de main de la copia de trabajo).

| | Fable 5.2 | GPT-6.3 Astra | Gemini 4 Carbon |
|---|---|---|---|
| eFactura como PAC para QBO | adelante con cambios | adelante con cambios | adelante con cambios |
| Cierre del 23 dic | adelante con cambios | adelante con cambios | adelante con cambios |
| Facturar en QBO el 4 ene | 40 % (60 % el 18; 75 % con factura en vivo el 28) | 60 % (85 % si pasan los criterios) | 65 % (80-85 % el 18) |

**Bloqueantes en que coinciden**

1. **Código QR**: uno nuevo desactiva el de HKA y deja a Sage sin facturar y sin vuelta atrás.
   Mismo código compartido, confirmado por escrito por los dos PAC (los tres).
2. **Emisión de saldos iniciales**: la app emite al guardar; un cobro en enero actualiza la factura
   de saldo inicial. Experimento en modo prueba antes del 22 con reconexión, edición y cobro; si
   emite, filtro en el servidor de eFactura o CxC por asiento (los tres).
3. **Candado del cargador**: la API no lista apps conectadas; candado con captura en el manifiesto,
   piloto con relectura y relectura tras reconectar (Fable y Gemini; Astra pide evidencia
   documentada y autorización limitada).
4. **Saldos una sola vez** en la real desde la extracción del 31; «solo lo que se movió» era
   ambiguo (Astra y Fable bloqueante; Gemini lo corrige en la pregunta 9).
5. **Pedidos web cobrados del 24 al 3 ene**: pasivo de anticipos y sin despacho hasta facturar
   (Gemini bloqueante; Astra y Fable lo piden al contador).

**Otros cambios adoptados en el plan v3**: preguntas escritas a eFactura (disparadores, exclusión,
numeración, nota sobre CUFE de HKA, contingencia, soporte, folios, datos, exportación); certificado
`.p12` válido para los dos PAC; folios insuficientes; prefijo `SI-` en saldos iniciales; casos
fiscales (natural, extranjero, gobierno, RUC viejo, mixta, redondeo, recibo, nota parcial); A8 sin
inventar 8-8-7; criterios del 22 reforzados y un sexto (protocolo comunicado); Control 4 con una
factura «En vivo» real; sin auditoría única de emergencia (Astra); en Sage del 24 al 31 también
facturas de proveedor y gastos de diciembre; mercancía en cuarentena; descongelar el 29 si falla el
Control 4; vuelta atrás sin regrabar en Sage lo emitido; contingencia del 4 ene; conciliación
diaria desde el 4 ene; plan reescrito sin restos de HKA (Fable).

**Diferencias y cómo se resolvieron (propuesta)**: Fable propone que el apto de Gemini de PR-S
llegue el 28 (PR-S no escribe en la real hasta el 1 ene); Astra y Gemini lo quieren el 22. El plan
pide los dos aptos de PR-M y el de Astra de PR-S el 22 y el de Gemini de PR-S a más tardar el 28.
Pago de la cotización: Fable, pagar el 17 o 18 para iniciar la afiliación; Astra y Gemini, después de
respuestas escritas. El plan paga cuando eFactura confirme por escrito el código QR y el
certificado, a más tardar el 18.
