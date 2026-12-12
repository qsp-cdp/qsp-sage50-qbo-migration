# Reparto del equipo de agentes de la migración

Isaac decidió el 2026-11-30 que auditan Astra y Gemini Carbon, y el 2026-12-01
que T3 Code es el espacio de trabajo y el proyecto de Claude coordina. Isaac
aprobó este equipo el 2026-12-01 («Aprobado el equipo y los ajustes de Gemini»). No autoriza
integraciones ni cargas.

| Papel | Modelo | Proveedor en T3 Code | Copia y permisos |
|---|---|---|---|
| Coordinación | Claude | Proyecto de Claude (fuera de T3) | No programa; documentos de coordinación por PR |
| Escritor | Claude Sonnet 5.5 lo rutinario, Claude Opus 5.5 lo delicado (Haiku lo mecánico como subagente, `.claude/agents/`) | «Claude» (Claude Code 2.1.330) | Copia de escritura, rama propia, PR en borrador |
| Revisor de rutina | GPT-6.2 Sol, `high` | «Codex» (v0.171.0) | Copia de lectura, Supervised |
| Consultor y auditor 1 | GPT-6.3 Astra (`gpt-6.3-astra`), `high`; sustituye a GPT-6.2 Astra desde el 2026-12-12 | «Codex» | Copia de lectura, Supervised |
| Consultor y auditor 2 | Gemini 4 Carbon (`gemini-4-carbon`) | «Antigravity» v1.5.19 | Copia de lectura, Supervised; Isaac aprueba solo comandos de lectura |
| Integración y GO | Isaac | GitHub, QuickBooks real | Decide |

Proveedores y versiones vistos en Ajustes de T3 Code (0.1.13) el 2026-12-01. Ojo:
«Orchestrator (Carbon)» (`gemini-pro-orchestrator`) es otro modelo; el auditor es
`gemini-4-carbon`.

## Cómo se garantiza la solo lectura

T3 Code no tiene modo de solo lectura para Codex ni para Antigravity: el modo se
elige en cada hilo (Supervised, Auto-accept edits, Auto, Full access) y prevalece
sobre `.codex/config.toml` (comprobado el 2026-12-01: un hilo de Astra arrancó en
workspace-write y esfuerzo Medium). Por eso la protección es de archivos:

- **Copia de lectura**: `/srv/migracion-qbo/workspaces/claude/qsp-sage50-qbo-migration`,
  de dueño `claude`, permisos 755. T3 corre como `codex`, que puede leerla pero no
  escribir. Ahí trabajan revisor, consultores y auditores, en Supervised.
- **Copia de escritura**: una copia aparte de dueño `codex` (creada el 2026-12-01,
  `/srv/migracion-qbo/workspaces/codex/qsp-sage50-qbo-migration`). Solo
  la usa el escritor.
- Antes de cada encargo se comprueba en el hilo: modelo, esfuerzo, modo y copia.
- Pendiente de comprobar: si git en `codex` acepta la copia de lectura (aviso de
  propiedad dudosa; el hilo mostró «Initialize Git») y, por tanto, si carga los
  roles de `.codex/agents/` y `GEMINI.md`.

Quien escribe no revisa, y quien revisa es de otra familia de modelos. Con Claude
escribiendo, Sol, Astra y Gemini son de otra familia. Si escribiera un modelo GPT
(Sol o Astra), la revisión de rutina pasaría a Gemini y solo la auditoría de
Gemini contaría como independiente.

Astra y Gemini Carbon también son consultores: opinan antes de decidir algo
delicado, como fusionar clientes ([consulta previa](consulta-previa.md)). Su
opinión es consejo; decide Isaac.

## Coordinación desde el proyecto de Claude

El proyecto de Claude no programa en el repo. Prepara el plan y los encargos,
lleva a Isaac las decisiones y las palabras de aprobación, comprueba cada
hallazgo de revisión o auditoría, mantiene el registro de tareas y la memoria, y
pide «intégralo», «despliégalo» o «envíalo» cuando corresponde.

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
  (Isaac, 2026-11-30: «Puede trabajar 1 auditor por vez»). Las dos auditorías
  de un mismo cambio van en serie, nunca a la vez.
- El T3 Code de la migración es una instancia propia, separada de la del CDP,
  mientras dure la migración. Corre en el mismo VPS (Isaac, 2026-11-30) con su
  propio puerto. El 2026-12-01 el repo se abrió como proyecto en la misma
  instancia de T3 Code del CDP (según el hilo «Revisar hilo de T3 Code»);
  separarla sigue pendiente.
- Un escritor por copia de trabajo.
- Los auditores no reciben datos contables crudos: código, totales y muestras sin nombres.
