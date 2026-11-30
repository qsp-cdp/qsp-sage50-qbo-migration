# Reparto del equipo de agentes de la migración

Isaac decidió el 2026-11-30 que auditan Astra y Gemini Carbon, y que la migración
usa un T3 Code separado del CDP mientras dure. Resto del reparto: propuesta. No autoriza integraciones ni cargas.

| Papel | Quién | Dónde corre | Puede escribir |
|---|---|---|---|
| Orquestador | Claude | Proyecto de Claude, un hilo por trabajo | Sí, por rama y PR |
| Ejecutor | Claude Sonnet | Subagente del hilo | Solo archivos del encargo |
| Mecánico | Claude Haiku | Subagente del hilo | Renombres y formatos |
| Precisión | Claude Opus | Subagente del hilo | Sí, con más cuidado |
| Revisor de rutina | GPT Sol (`gpt-6.2-sol`) | Hilo de T3 Code | No |
| Auditor de lo delicado (1) | GPT Astra (`gpt-6.2-astra`) | Hilo del T3 Code de la migración | No |
| Auditor de lo delicado (2) | Gemini Carbon | Hilo del T3 Code de la migración (rol en `GEMINI.md`, ver [auditor-gemini.md](auditor-gemini.md)) | No |
| Integración y GO | Isaac | GitHub, QuickBooks real | Decide |

Quien escribe no revisa, y quien revisa es de otra familia de modelos.

## Qué es «delicado» en la migración

Doble auditoría obligatoria (Astra y Gemini Carbon, una después de la otra) antes
de pedir el GO:

1. Todo código que escribe en QuickBooks: clientes, proveedores, artículos,
   facturas, pagos, asientos, plan de cuentas.
2. Saldos iniciales (cuentas por cobrar, por pagar, inventario, bancos).
3. Conversión del plan de cuentas y de impuestos (ITBMS 7 %, exentos).
4. Reglas de fusión y exclusión de clientes y artículos.
5. Manejo de credenciales de Intuit y del acceso ODBC a Sage.
6. Cualquier código que lea datos personales de clientes o empleados.
7. Lo que afecte a la factura fiscal (campos que pide HKA) o al enlace con el CDP.

Para lo demás (documentos, informes, scripts de solo lectura) basta Sol.

## Reglas de carga del VPS

El VPS tiene 8 GB y lo comparten el CDP, el Agente AI y la migración.

- Revisores y auditoría no lanzan subtareas ni delegan.
- Toda batería de pruebas lleva límite de tiempo; un proceso hijo no lanza otro igual.
- Máximo dos escritores a la vez.
- Una sola revisión o auditoría a la vez **entre todos los proyectos del VPS**
  (Isaac, 2026-11-30: «Puede trabajar 1 auditor por vez»). Las dos auditorías de un mismo cambio van
  en serie, nunca a la vez.
- El T3 Code de la migración es una instancia propia, separada de la del CDP,
  mientras dure la migración. Corre en el mismo VPS (Isaac, 2026-11-30) con su
  propio puerto y
  se apaga cuando no hay revisión en curso.
- Un escritor por copia de trabajo.
- Los auditores no reciben datos contables crudos: código, totales y muestras sin nombres.
