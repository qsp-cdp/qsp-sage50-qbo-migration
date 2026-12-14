# Flujo de trabajo de la migración

Todo se hace desde T3 Code y todo se revisa; el proyecto de Claude coordina
(Isaac, 2026-12-01 y 2026-12-12). El proyecto de Claude es el orquestador
directo de T3 Code: abre cada hilo, pega el encargo, sigue el trabajo y recoge el
resultado; Isaac no hace de mensajero. Papeles en [reparto-modelos.md](reparto-modelos.md).

## Cómo viaja un trabajo

1. **Isaac pide algo** en el chat del proyecto. El coordinador abre un hilo.
2. **Consulta previa**, si es un paso delicado o decisivo: Fable, Astra y Gemini
   opinan antes de decidir ([consulta-previa.md](consulta-previa.md)). Decide Isaac.
3. **Encargo de escritura.** El proyecto de Claude lo escribe (en
   `docs/review/encargos/<fecha>-<tarea>.md` o en la carpeta compartida):
   objetivo y criterio de aceptación, modelo, SHA base, archivos propios, límites
   (sin escribir en QBO real ni en Sage, sin datos crudos), pruebas con límite de
   tiempo y formato de retorno.
4. **Se escribe en T3 Code**: el orquestador abre un hilo con proveedor «Claude» en la copia de
   escritura y rama `claude/<tarea>`. Se comprueba el modelo efectivo antes de
   pegar el encargo. El escritor puede lanzar ayudantes de `.claude/agents/`
   (máximo dos escribiendo a la vez), corre las pruebas, hace commit y abre el PR
   en borrador. No integra, no aprueba su propio PR y no activa la integración
   automática.
5. **Se congela el candidato**: un commit exacto en el PR en borrador.
6. **Revisión, siempre.** Rutina: Sol. Delicado: Astra y Gemini Carbon, más
   Fable si Isaac lo confirma como auditor.
7. **El proyecto de Claude comprueba cada hallazgo.** Las correcciones vuelven al
   hilo de escritura como commit nuevo; solo se vuelve a auditar la diferencia
   cuando un hallazgo concreto lo justifica.
8. **«intégralo»** de Isaac para ese PR y ese commit.
9. **«despliégalo»** si es código que corre solo (tarea programada, puente).
10. **«envíalo»** para escribir en la empresa real o mandar datos a un tercero.
    Primero en el sandbox; en la real, una tanda pequeña y luego el resto.
11. **Se anota el resultado** en el registro de tareas y en la memoria del
    proyecto, con fecha, fuente y alcance.

## Revisar, auditar o consultar en T3 Code

1. El proyecto de Claude escribe el encargo en un archivo: papel (solo lectura),
   PR y commit exactos, estado de la empresa real y del sandbox con fecha, puntos
   a comprobar uno por uno, **lo que el autor no pudo comprobar** y forma de
   entrega.
2. Isaac da la orden por escrito en el hilo del proyecto de Claude, con sus
   palabras.
3. Se comprueba que ningún hilo de T3 Code (de ningún proyecto) está revisando o
   auditando, y que nadie está actualizando herramientas del VPS.
4. El orquestador pone la copia de lectura en el commit a revisar y abre en T3 Code un hilo
   **nuevo** sobre ella, en Supervised, con el rol de revisor o auditor. Antes de
   pegar el encargo se comprueba el modelo y el modo de permisos; si el hilo
   arranca con escritura, se cambia o no se usa.
5. En lo delicado, Astra, Gemini y Fable auditan en serie, el mismo encargo y el
   mismo commit, cada uno sin ver el informe de los otros.
6. El informe trae un veredicto por cada paso (por ejemplo «apto para el sandbox»
   y «no apto para la real» en el mismo informe), hallazgos por gravedad con
   archivo y línea, y lo que no pudo comprobar. El orquestador lo copia **como
   comentario en el PR**, junto al código. Las auditorías de escrituras en la empresa real se
   resumen además en `docs/auditorias/`.

## Pasos que corren en el PC con Windows

Extracción ODBC de Sage (PowerShell de 32 bits, Sage cerrado), respaldos y
cualquier cosa que necesite el driver Pervasive. Los ejecuta Isaac o un hilo con
acceso a ese equipo; el resultado que vuelve al repo son totales y conteos,
nunca los CSV.

## Integrar

Solo con «intégralo» de Isaac para ese PR y ese commit. Tras integrar: confirmar
SHA, actualizar el registro de tareas, poner las dos copias del VPS en la rama
principal y retirar solo recursos propios.
