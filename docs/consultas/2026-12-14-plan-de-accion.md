# Consulta: viabilidad y plan de acción de la migración hasta el 4 ene 2027

Fecha: 2026-12-14. Consultores: Fable 5.2, GPT-6.3 Astra y Gemini 4 Carbon, cada uno por
separado, con este mismo texto y sin ver las otras respuestas
(`docs/operations/consulta-previa.md`). Pedido de Isaac (14 dic): «hay que hacer un plan bien
elaborado y meticuloso, para evitar errores. Si es viable la migración, si tenemos el tiempo
para hacerlo y como hacerlo».

## Qué se decide

Si la migración de Sage 50 a QuickBooks Online Advanced es viable con corte el 31 dic 2026 y
facturación en QBO desde el 4 ene 2027, y si el plan de `docs/plan-de-accion.md` (versión 1)
es el correcto para llegar. Ya decidido y no se reabre: solo saldos iniciales, no historial;
empresa destino y edición; moneda base USD sin multidivisa; HKA como PAC; lista corta de
clientes; 92 cuentas; reglas de firma y auditoría.

## Material

- `docs/plan-de-accion.md` (versión 1): el plan completo. Es el objeto de la consulta.
- `docs/decisions.md`, `docs/mapeo-plan-de-cuentas.md`, `docs/limpieza-empresa-real.md`,
  `qbo/` (scripts existentes): contexto.

## Recomendación del proyecto de Claude

Viable con cambios y con una condición externa: el 4 ene solo es posible si HKA (u otro
integrador) habilita un camino QBO→HKA probado antes del 28 dic. Todo lo demás depende del
proyecto y cabe en 13 días hábiles si se reduce la auditoría repetida con un módulo común de
escritura. Si la factura fiscal no llega, plan B1 (corte el 31 ene) decidido de antemano.

## Preguntas

1. **Viabilidad.** ¿Es viable facturar en QBO el 4 ene con lo que queda? ¿Qué probabilidad le
   das y de qué depende?
2. **Tiempo.** ¿Alcanzan 13 días hábiles para lo de las fases A a E? ¿Qué paso está
   subestimado?
3. **Orden y dependencias.** ¿Está bien el orden (cuentas → proveedores → clientes → artículos
   → saldos) y las dependencias de cada fase? ¿Falta algún paso?
4. **Punto de control.** ¿Son correctos los criterios del 18 dic y la decisión final del 28 dic?
   ¿Cambiarías alguno o las fechas?
5. **Saldos iniciales.** ¿Es correcto el método de la sección 6 (CxC y CxP por documento contra
   Opening Balance Equity, inventario desde los artículos, asiento para el resto, cierre de OBE a
   Ganancias acumuladas)? ¿Qué riesgo ves con ITBMS, inventario promedio o la cuenta 422 que QBO
   no deja tocar?
6. **Factura fiscal.** ¿Cómo reducirías el riesgo de HKA? ¿Dónde deben vivir RUC, DV, tipo de
   cliente y dirección desglosada para que un puente los lea (campos de QBO por API o tabla
   externa)?
7. **Riesgos.** ¿Qué riesgo falta en la sección 7 o está mal calificado?
8. **Plan B.** ¿Es B1 el plan B correcto? ¿Hay uno mejor?
9. **Gobierno.** ¿El esquema de firmas y auditorías (sección 3) cabe en el tiempo? ¿Qué
   simplificarías sin perder seguridad?
10. Cualquier otra cosa que deba corregirse antes de ejecutar este plan.

## Forma de la respuesta

Por pregunta: de acuerdo o en desacuerdo, motivo y cambio concreto propuesto (con fecha si
aplica). Al final un veredicto: «viable tal cual», «viable con cambios» o «no viable para el
4 ene» y, en una línea, la probabilidad que le das a facturar en QBO el 4 ene. Sin secretos ni
datos personales.

## Respuestas

(Se añaden cuando estén las tres.)
