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

(Se añaden cuando estén las tres.)
