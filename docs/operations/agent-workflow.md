# Flujo de trabajo de la migración

Esquema del Proyecto CDP (propuesto el 2026-12-12): se escribe desde los hilos del
proyecto de Claude y T3 Code solo lee. Papeles en [reparto-modelos.md](reparto-modelos.md).

## Cómo viaja un trabajo

1. **Isaac pide algo** en el chat del proyecto. El coordinador abre un hilo.
2. **Consulta previa**, si es un paso delicado o decisivo: Fable, Astra y Gemini
   opinan antes de decidir ([consulta-previa.md](consulta-previa.md)). Decide Isaac.
3. **El hilo investiga y escribe** en su rama `claude/<tarea>`. Si el trabajo se
   puede partir, lanza ayudantes de `.claude/agents/` (máximo dos escribiendo a la
   vez, cada uno en sus archivos). El encargo a un ayudante dice objetivo y
   criterio de aceptación, archivos propios, límites (sin escribir en QBO real ni
   en Sage, sin datos crudos), pruebas con límite de tiempo y formato de retorno.
4. **Prueba y congela el candidato**: un commit exacto en un PR en borrador.
   Desde ahí no se toca mientras se revisa.
5. **Revisión o auditoría** (abajo). Rutina: Sol. Delicado: Astra y Gemini
   Carbon, más Fable si Isaac lo confirma como auditor.
6. **El orquestador comprueba cada hallazgo.** Si hay que corregir, lo hace en un
   commit nuevo y solo vuelve a auditar la diferencia cuando un hallazgo concreto
   lo justifica.
7. **«intégralo»** de Isaac para ese PR y ese commit.
8. **«despliégalo»** si es código que corre solo (tarea programada, puente).
9. **«envíalo»** para escribir en la empresa real o mandar datos a un tercero.
   Primero en el sandbox; en la real, una tanda pequeña y luego el resto.
10. **Se anota el resultado** en el registro de tareas y en la memoria del
    proyecto, con fecha, fuente y alcance.

## Revisar y auditar en T3 Code (Sol, Astra, Gemini)

1. El orquestador escribe el encargo en un archivo (carpeta compartida del
   proyecto o `docs/consultas/`): papel (solo lectura), PR y commit exactos,
   estado de la empresa real y del sandbox con fecha, puntos a comprobar uno por
   uno, **lo que el autor no pudo comprobar** y forma de entrega.
2. Isaac da la orden por escrito en el hilo del proyecto de Claude, con sus
   palabras. Una tarjeta no basta para el control de permisos del VPS.
3. Se comprueba que ningún hilo de T3 Code (de ningún proyecto) está revisando o
   auditando, y que nadie está actualizando herramientas del VPS.
4. Se pone la copia de lectura en el commit a revisar y se abre en T3 Code un hilo
   **nuevo** sobre ella, en Supervised, con el rol de revisor o auditor. Antes de
   pegar el encargo se comprueba el modelo y el modo de permisos; si el hilo
   arranca con escritura, se cambia o no se usa.
5. Astra y Gemini auditan en serie, el mismo encargo y el mismo commit, cada uno
   sin ver el informe del otro.
6. El informe trae un veredicto por cada paso (por ejemplo «apto para el sandbox»
   y «no apto para la real» en el mismo informe), hallazgos por gravedad con
   archivo y línea, y lo que no pudo comprobar. **Queda como comentario en el
   PR**, junto al código. Las auditorías de escrituras en la empresa real se
   resumen además en `docs/auditorias/`.

## Auditar o consultar con Fable

El hilo lanza el ayudante `qbo-fable` (solo herramientas de lectura) con el mismo
encargo, en contexto nuevo y sin el razonamiento del autor. No ocupa el turno del
VPS. Su informe va al PR como comentario, marcado como de Fable. No cuenta como
auditoría independiente (ver [separación de familias](reparto-modelos.md#separación-de-familias)).

## Pasos que corren en el PC con Windows

Extracción ODBC de Sage (PowerShell de 32 bits, Sage cerrado), respaldos y
cualquier cosa que necesite el driver Pervasive. Los ejecuta Isaac o un hilo con
acceso a ese equipo; el resultado que vuelve al repo son totales y conteos,
nunca los CSV.

## Integrar

Solo con «intégralo» de Isaac para ese PR y ese commit. Tras integrar: confirmar
SHA, actualizar el registro de tareas, poner la copia de lectura del VPS en la
rama principal y retirar solo recursos propios.
