# Flujo de trabajo de la migración

## Delegar

Cada encargo a un subagente dice: objetivo y criterio de aceptación, papel y
modelo, SHA base y copia de trabajo, archivos propios, límites (sin escribir en
QBO real, sin datos crudos), pruebas con límite de tiempo y formato de retorno
(archivos, pruebas con resultado, lo no comprobado).

## Revisar y auditar en T3 Code

1. El orquestador termina el cambio, corre las pruebas y congela el candidato:
   un commit exacto en un PR en borrador.
2. Escribe el encargo en `docs/review/encargos/<fecha>-<pr>.md`: papel (solo
   lectura), PR y commit, estado de la empresa real y del sandbox con fecha,
   puntos a comprobar uno por uno, lo que el autor no pudo verificar y forma de
   entrega.
3. Isaac da la orden por escrito en el hilo del proyecto de Claude.
4. El orquestador abre el T3 Code de la migración (instancia propia, no la del
   CDP), crea un hilo nuevo con copia de trabajo
   propia y el rol de revisor o auditor, comprueba el modelo y el modo de
   permisos efectivos, y pega el encargo.
   En lo delicado hay dos auditorías: primero Astra, luego Gemini Carbon con el
   mismo encargo y el mismo commit, cada una sin ver el informe de la otra.
5. Cada informe queda como comentario en el PR (y, si se quiere copia, en
   `docs/review/informes/`, sin datos de clientes).
6. El orquestador comprueba cada hallazgo, corrige en un commit nuevo si hace
   falta y solo entonces pide «intégralo», «despliégalo» o «envíalo».

Una revisión por entrega; una segunda ronda solo por un hallazgo concreto.

## Pasos que corren en el PC con Windows

Extracción ODBC de Sage (PowerShell de 32 bits, Sage cerrado), respaldos y
cualquier cosa que necesite el driver Pervasive. Los ejecuta Isaac o un hilo con
acceso a ese equipo; el resultado que vuelve al repo son totales y conteos,
nunca los CSV.

## Integrar

Solo con «intégralo» de Isaac para ese PR y ese commit. Tras integrar: confirmar
SHA, actualizar el registro de tareas y retirar solo recursos propios.
