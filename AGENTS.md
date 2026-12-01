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

Desde el 2026-12-01 **T3 Code, en el VPS, es el espacio de trabajo**: ahí se
escribe el código y los documentos, por rama y PR en borrador. El **proyecto de
Claude coordina**: plan, encargos, decisiones y aprobaciones de Isaac, registro de
tareas y comprobación de los hallazgos. El reparto vigente está en
`docs/operations/reparto-modelos.md`.

- Escribe, en un hilo de T3 Code sobre la copia de escritura, el modelo que fija el
  reparto (Claude, aprobado por Isaac el 2026-12-01). Solo en su rama.
- Revisan y auditan, en hilos de T3 Code **de solo lectura**, los roles de
  `.codex/agents/` y `GEMINI.md`, sobre la copia de lectura (dueño `claude`), que
  T3 Code no puede modificar. Antes de pegar el encargo se comprueba en el
  hilo el modelo y el modo de permisos: si dice escritura, se cambia o no se usa.
- Quien escribe un cambio no lo revisa, y quien revisa es de otra familia de
  modelos que quien escribe.

Lo delicado lleva consulta previa y dos auditorías en serie, ambas de Astra y
Gemini Carbon (ver `docs/operations/consulta-previa.md`); su opinión es consejo. Máximo dos
escritores a la vez y una
sola revisión o auditoría a la vez, contada entre todos los proyectos que
comparten el VPS (Isaac, 2026-11-30). Revisores y auditoría no lanzan subtareas. Toda prueba
lleva límite de tiempo y ningún proceso hijo lanza otro igual.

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
paso. El orquestador actualiza el registro de tareas antes de terminar.
Procedimiento completo: `docs/operations/agent-workflow.md`.
