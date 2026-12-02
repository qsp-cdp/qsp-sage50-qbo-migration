# Flujo de trabajo de la migración

Desde el 2026-12-01 se escribe en T3 Code y se coordina desde el proyecto de Claude.

## Consultar antes de decidir

En lo delicado, antes de decidir o programar, se pide opinión a Astra y a Gemini
Carbon según [consulta-previa.md](consulta-previa.md). Decide Isaac.

## Encargar

1. El proyecto de Claude escribe el encargo en `docs/review/encargos/<fecha>-<tarea>.md`
   (o lo pega en el hilo): objetivo y criterio de aceptación, modelo, SHA base,
   archivos propios, límites (sin escribir en QBO real ni en Sage, sin datos
   crudos), pruebas con límite de tiempo y formato de retorno.
2. Se abre un hilo de escritura en T3 Code (proveedor «Claude»), en la copia de
   escritura y rama
   `claude/<tarea>` (`AGENTS.md`). Se comprueba el modelo efectivo antes de pegar el encargo.
3. El escritor trabaja, corre las pruebas, hace commit y abre el PR en borrador.
   No integra, no aprueba su propio PR y no activa la integración automática.

## Revisar y auditar

1. El candidato queda congelado: un commit exacto en el PR en borrador.
2. El proyecto de Claude escribe el encargo de revisión: papel (solo lectura), PR
   y commit, estado de la empresa real y del sandbox con fecha, puntos a comprobar
   uno por uno, lo que el autor no pudo verificar y forma de entrega.
3. Isaac da la orden por escrito en el hilo del proyecto de Claude.
4. Se pone la copia de lectura en el commit a revisar y se abre en T3 Code un hilo
   **nuevo** sobre ella, en Supervised, con el rol de revisor o auditor. Antes de pegar el encargo se comprueba en el hilo el modelo
   y el modo de permisos. Si el hilo arranca con escritura o revisión automática
   (se vio con Astra el 2026-12-01), se cambia a solo lectura o no se usa.
   En lo delicado hay dos auditorías: primero Astra, luego Gemini Carbon, con el
   mismo encargo y el mismo commit, cada una sin ver el informe de la otra.
5. Cada informe queda como comentario en el PR.
6. El proyecto de Claude comprueba cada hallazgo; las correcciones vuelven al
   hilo de escritura como commit nuevo. Solo entonces se pide «intégralo»,
   «despliégalo» o «envíalo».

Una revisión por entrega; una segunda ronda solo por un hallazgo concreto.

## Pasos que corren en el PC con Windows

Extracción ODBC de Sage (PowerShell de 32 bits, Sage cerrado), respaldos y
cualquier cosa que necesite el driver Pervasive. Los ejecuta Isaac o un hilo con
acceso a ese equipo; el resultado que vuelve al repo son totales y conteos,
nunca los CSV.

## Integrar

Solo con «intégralo» de Isaac para ese PR y ese commit. Tras integrar: confirmar
SHA, actualizar el registro de tareas y retirar solo recursos propios.
