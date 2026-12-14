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

Recogidas el 2026-12-14, cada consultor con el mismo texto (consulta, plan v1 en 5524d42 y
`docs/decisions.md`) y sin ver las otras respuestas. Las tres dicen **«viable con cambios»**.
Texto completo fuera del repo: `/mnt/project-files/migracion-qbo/consulta-plan/` del proyecto de
Claude y, el de Gemini, en el VPS `/home/claude/navegador/salidas/gemini-plan-2026-12-14.md`.

| Consultor | Cómo | Hora (UTC) | Veredicto | Facturar el 4 ene |
|---|---|---|---|---|
| Fable 5.2 | subagente de Claude, solo lectura, leyó la rama | ~20:35 | viable con cambios | 15 % (≈50 % si el 18 dic hay conector existente con DEMO) |
| GPT-6.3 Astra | `openai-auditor` en la PC Gerencia, `gpt-6.3-astra`, material como archivo | ~20:40 | viable con cambios | 35 % (65-75 % si el 18 dic están resueltas factura fiscal y apertura) |
| Gemini 4 Carbon | T3 Code, Antigravity, High, Supervised, hilo 638e13f6; no pidió comandos | 20:19-20:27 | viable con cambios | 35 % (≈70 % con conector probado en DEMO y contador reservado) |

### Coincidencias de los tres

- Lo que decide el 4 ene es un conector QBO→HKA **que ya exista**, con DEMO; no un desarrollo a la
  medida. Llamar a HKA el 15 dic, no el 16, y abrir integradores en paralelo.
- El certificado digital (vence el 17 ene) es urgente en cualquier escenario.
- La fase B no cabe en cuatro días: probar primero lo que puede fallar en la API (OBE con artículo
  de servicio, cantidad y costo iniciales, reglas de precio, campos de cliente).
- Datos fiscales en una tabla externa como fuente de verdad, con copia legible en QBO; no depender
  de campos personalizados de cliente por API.
- Faltan documentos abiertos de saldo inicial (notas de crédito, anticipos, saldos negativos) y la
  partida a partida de bancos en tránsito.
- Shopify nunca por asiento diario.
- B1 es el plan B correcto, con los resultados de enero dentro de la apertura del 31 ene.
- Auditorías lentas: probabilidad alta.

### Aportes propios

- **Fable**: cuatro bloqueantes; dos nuevos: idempotencia al crear (identificador de petición y
  marca propia: los candados de la limpieza solo cubrían actualizaciones) y candados para que los
  saldos iniciales no se emitan ante HKA, no se envíen ni cuenten como ventas. OBE debe dar 0 sin
  asiento de cierre; delta de cierre en enero; vuelta atrás hasta el 8 ene; conteo físico al
  mediodía del 31 o el 2 ene; decisión final el 23 dic.
- **Astra**: cuatro caminos críticos independientes; controles el 16, 18, 22, 28 dic y 3 ene; una
  factura de prueba no basta; B4 depende de B5; tabla Sage→QBO; D1 también para cambios; delta
  final el 31; no pasar a consumidor final a quien tiene RUC; aclarar «Sol o doble auditoría».
- **Gemini**: el feriado del 20 dic se traslada al **lunes 21** (comprobado: Telemetro y La
  Estrella); en la real faltan las cuentas de sistema de CxC, CxP, OBE y Fondos no depositados;
  paso de configuración B0; cargar clientes y artículos en la real solo después de probar en DEMO;
  dos PR de escritura con doble auditoría; sandbox con balance en 0 para el ensayo; correr cargas
  largas fuera de T3; retención de ITBMS; documentos no contables abiertos; tokens el 30 dic.

### Diferencia a resolver

Fable y Astra: un residuo de OBE no se lleva a ganancias acumuladas; Gemini: el redondeo de
inventario se absorbe al cerrar OBE contra la 315 con firma del contador. En el plan v2: OBE debe
dar 0 por sí sola; cualquier residuo es una diferencia que el contador explica y firma con su
asiento aparte, nunca un cierre automático.

Lo que cambió en el plan está en `docs/plan-de-accion.md` versión 2.
