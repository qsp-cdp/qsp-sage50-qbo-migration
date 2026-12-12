# Reparto del equipo de agentes de la migración

Esquema del Proyecto CDP, propuesto el 2026-12-12: **Claude escribe desde el
proyecto de Claude; T3 Code solo lee y opina.** Isaac añadió ese día que Fable
5.2, Astra 6.3 y Gemini Carbon tengan dos papeles, consultores y auditores.
Sustituye el reparto del 2026-12-01 (los modelos escribían en T3 Code) cuando
Isaac integre el PR que lo trae. No autoriza integraciones ni cargas.

| Papel | Quién | Dónde corre | Puede escribir |
|---|---|---|---|
| Orquestador | Claude (hilo del proyecto) | Proyecto de Claude, un hilo por trabajo | Sí, por rama y PR en borrador |
| Ejecutor | Claude Sonnet 5.5 (`qbo-ejecutor`) | Ayudante lanzado por el hilo | Sí, solo los archivos del encargo |
| Mecánico | Claude Haiku 5.5 (`qbo-mecanico`) | Ayudante lanzado por el hilo | Sí, renombres, formatos, búsquedas |
| Código delicado | Claude Opus 5.5 (`qbo-precision`) | Ayudante lanzado por el hilo | Sí, con alcance fijado y pruebas |
| Revisor de rutina | Sol, GPT-6.2 (`gpt-6.2-sol`), `high` | T3 Code, proveedor «Codex», copia de lectura, Supervised | No |
| Consultor y auditor | Astra, GPT-6.3 (`gpt-6.3-astra`), `high` | T3 Code, proveedor «Codex», copia de lectura, Supervised (o `openai-auditor` en la PC Gerencia) | No |
| Consultor y auditor | Gemini 4 Carbon (`gemini-4-carbon`) | T3 Code, proveedor «Antigravity», copia de lectura, Supervised; Isaac aprueba solo lecturas ([auditor-gemini](auditor-gemini.md)) | No |
| Consultor y auditor | Claude Fable 5.2 (`qbo-fable`) | Ayudante de solo lectura lanzado por el hilo, contexto nuevo; no usa el VPS | No (solo herramientas de lectura) |
| Integración y GO | Isaac | GitHub, QuickBooks real | Decide |

Un nombre de modelo escrito en un archivo dice qué se pidió, no qué se usó:
cuenta la configuración real de cada hilo. Proveedores y versiones de T3 Code:
ver el registro de tareas y `docs/operations/auditor-gemini.md`.

- **El orquestador** fija el alcance, reparte los encargos, comprueba cada
  resultado y cada hallazgo, prepara el PR y pide a Isaac la palabra que toca.
  Lleva el registro de tareas y la memoria del proyecto.
- **Los ayudantes de Claude** devuelven al orquestador lo que cambiaron, las
  pruebas que corrieron y lo que no pudieron comprobar. No publican, no integran
  y no despliegan.
- **Consultores y auditores** solo leen. Un dictamen no es un permiso.

## Separación de familias

Quien escribe no revisa, y la revisión o auditoría que cuenta como independiente
es de **otra familia de modelos** que quien escribe. Como escribe Claude:

- Sol, Astra y Gemini Carbon son de otra familia: su auditoría cuenta como
  independiente.
- **Fable 5.2 es de la familia de Claude.** Como consultor no hay problema: da
  una opinión más antes de decidir. Como auditor de código escrito por Claude no
  cumple la separación, aunque corra en un contexto nuevo sin el razonamiento del
  autor. Su auditoría es una opinión adicional, rápida y sin carga en el VPS, que
  **no sustituye** a la de Astra ni a la de Gemini. (Punto que Isaac confirma al
  integrar; ver el PR.)

## Cómo se garantiza la solo lectura

T3 Code no tiene modo de solo lectura para Codex ni para Antigravity: el modo se
elige en cada hilo (Supervised, Auto-accept edits, Auto, Full access) y prevalece
sobre `.codex/config.toml` (comprobado el 2026-12-01). Por eso la protección es de
archivos: revisores, consultores y auditores trabajan en la **copia de lectura**
`/srv/migracion-qbo/workspaces/claude/qsp-sage50-qbo-migration`, de dueño
`claude`, que `codex` (el usuario de T3) no puede escribir. Antes de cada encargo
se comprueba en el hilo: modelo, esfuerzo, modo y copia, y que la copia está en
el commit a revisar (un rol nuevo solo carga si la copia trae la rama principal).

Fable corre como ayudante de Claude con solo herramientas de lectura
(`.claude/agents/qbo-fable.md`).

La copia de `codex` creada el 2026-12-01 ya no se usa para editar código: solo
para correr, en `main`, los scripts de `qbo/` con las credenciales de `codex`
(`qbo/LEEME.md`). Ahí corre Claude, en un hilo de T3, los ensayos en el sandbox
(Isaac, 2026-12-12: así Isaac no teclea cada comando); ese hilo ejecuta, no edita
el repo. Lo que escribe en la empresa real se corre desde la consola de Isaac
(`reglas-aprendidas.md`).

## Qué es «delicado» en la migración

Auditoría obligatoria antes de pedir el GO: **Astra y Gemini Carbon**, una
después de la otra (decisión del 2026-11-30), más la opinión de **Fable** si
Isaac la confirma como auditor. Antes de decidir, consulta previa a los tres.

1. Todo código que escribe en QuickBooks: clientes, proveedores, artículos,
   facturas, pagos, asientos, plan de cuentas.
2. Saldos iniciales (cuentas por cobrar, por pagar, inventario, bancos).
3. Conversión del plan de cuentas y de impuestos (ITBMS 7 %, exentos).
4. Reglas de fusión y exclusión de clientes y artículos.
5. Manejo de credenciales de Intuit y del acceso ODBC a Sage.
6. Cualquier código que lea datos personales de clientes o empleados.
7. Lo que afecte a la factura fiscal (campos que pide HKA) o al enlace con el CDP.

Para lo demás (documentos, informes, scripts de solo lectura) basta Sol.

Una auditoría por entrega; una ronda más se justifica por un hallazgo concreto,
no por costumbre. Si se corrige, se audita solo la diferencia.

## Reglas de carga del VPS

El VPS tiene 8 GB y lo comparten el CDP, el Agente AI y la migración.

- Revisores y auditoría no lanzan subtareas ni delegan.
- Toda batería de pruebas lleva límite de tiempo; un proceso hijo no lanza otro igual.
- Máximo dos escritores a la vez.
- Una sola revisión o auditoría a la vez **entre todos los proyectos del VPS**
  (Isaac, 2026-11-30: «Puede trabajar 1 auditor por vez»). Las dos auditorías
  de un mismo cambio van en serie, nunca a la vez.
- Fable no cuenta en este límite: no corre en el VPS.
- Nadie actualiza herramientas del VPS (Codex, Antigravity, T3 Code) con hilos
  en marcha: el 2026-12-12 una actualización de Codex en caliente cortó un hilo.
- T3 Code es hoy una sola instancia compartida con el CDP (comprobado el
  2026-12-01). La instancia propia que decidió Isaac el 2026-11-30 sigue pendiente
  en el registro de tareas.
- Un escritor por copia de trabajo.
- Los auditores no reciben datos contables crudos: código, totales y muestras sin nombres.
