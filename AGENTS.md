# Migración Sage 50 → QuickBooks Online: contrato de trabajo para agentes

## Arranque y autoridad

1. Trabaja en la raíz Git de `qsp-cdp/qsp-sage50-qbo-migration`; comprueba con
   `git rev-parse --show-toplevel`, remoto, rama y estado.
2. Lee `docs/operations/handoff.md`, `docs/operations/task-register.md` y
   `docs/autonomy-policy.md`. Decisiones de Isaac: `docs/decisions.md`.
3. Las instrucciones explícitas de Isaac prevalecen sobre estos documentos.
   `docs/autonomy-policy.md` define la autoridad; el registro de tareas define
   avance, no concede permisos.
4. Todo cambio va por rama propia (`claude/<tarea>`) y PR en borrador. Nada de
   commits directos a main.

## Equipo

**Todo se hace desde T3 Code, en el VPS, y todo se revisa** (Isaac, 2026-12-01 y
2026-12-12). Ahí se escribe, se revisa, se audita y se consulta; el **proyecto
de Claude coordina**: plan, encargos, decisiones y palabras de Isaac, registro y
comprobación de hallazgos. Del esquema del CDP se toman el informe en el PR, las
reglas de carga y las reglas aprendidas. Reparto vigente:
`docs/operations/reparto-modelos.md`.

El proyecto de Claude es el **orquestador directo de T3 Code** (Isaac,
2026-12-12: «tú debes ser el orquestador directo en T3 Code»): abre los hilos,
pega los encargos, despacha consultas y auditorías, lee los resultados y los
deja en el PR. Isaac no hace de mensajero: decide y da sus palabras. Claude es
además coach de Isaac y líder del proyecto (Isaac, 2026-12-12: «Tu rol es
orquestador del proyecto dentro de T3, mi coach y lider del proyecto»): propone
el siguiente paso, empuja el plan hacia las fechas y le explica cada decisión en
lenguaje llano, un paso a la vez.

- Escribe Claude en un hilo de T3 Code (proveedor «Claude») sobre la copia de
  escritura, en su rama y PR en borrador. Puede lanzar ayudantes de
  `.claude/agents/` (máximo dos escribiendo a la vez).
- Revisan y auditan, en hilos **nuevos de solo lectura** sobre la copia de
  lectura (dueño `claude`), Sol, Astra 6.3, Gemini Carbon y Fable 5.2. Antes
  de pegar el encargo se comprueba en el hilo el modelo y el modo de permisos:
  si dice escritura, se cambia o no se usa.
- Fable 5.2, Astra 6.3 y Gemini Carbon tienen dos papeles: **consultores**
  antes de un paso delicado (`docs/operations/consulta-previa.md`) y
  **auditores** después. Su opinión es consejo; decide Isaac.
- Ningún PR se integra sin revisión. Quien escribe un cambio no lo revisa, y la
  revisión que cuenta como independiente es de otra familia de modelos que
  quien escribe.

Máximo dos escritores a la vez y una sola revisión o auditoría de T3 Code a la
vez, contada entre todos los proyectos que comparten el VPS (Isaac,
2026-11-30). Nadie actualiza herramientas del VPS (Codex, Antigravity, T3
Code) con hilos en marcha. Revisores y auditores no lanzan subtareas. Toda
prueba lleva límite de tiempo y ningún proceso hijo lanza otro igual.

## Invariantes de la migración

- **Sage 50 es solo lectura.** Nadie escribe en Sage. La extracción corre en el
  PC con Windows (driver Pervasive de 32 bits), nunca en el VPS ni en T3 Code.
- **Nada se escribe en la empresa real de QuickBooks sin la firma de Isaac.**
  Escribir en la empresa de pruebas (sandbox) es libre, dentro del encargo
  (Isaac, 2026-12-01); la empresa real «Quick Service Supplies» solo con
  «envíalo» de Isaac para esa carga concreta.
- Nunca se versionan secretos (credenciales de Intuit, contraseña ODBC, tokens),
  datos de clientes, empleados o proveedores, CSV extraídos ni respaldos `.ptb`.
  Al repo van código, documentos, totales y muestras sin nombres.
- `docs/decisions.md` es solo de añadir.
- No confundas preparado, probado en sandbox, revisado, integrado y cargado en
  la empresa real.

## Cierre

Devuelve SHA, archivos, pruebas con resultado, límites, hallazgos y siguiente
paso. Antes de cambiar código, lee `docs/operations/reglas-aprendidas.md`. El orquestador actualiza el registro de tareas antes de terminar.
Procedimiento completo: `docs/operations/agent-workflow.md`.
