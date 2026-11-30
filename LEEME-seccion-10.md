# Datos de la sección 10 (guía T3 Code), al 30 nov 2026

Este kit trae los archivos de la sección 4 adaptados a la migración. Está
preparado para un repositorio propio; si Isaac elige el del CDP, se reduce a una
subcarpeta y un anexo al reparto del CDP. No contiene secretos ni datos de clientes.

| Pregunta | Respuesta | Fuente / estado |
|---|---|---|
| ¿Tiene repositorio el proyecto? | Isaac eligió repo propio privado el 30 nov: `qsp-cdp/qsp-sage50-qbo-migration`. Falta crearlo en GitHub. | Decidido 30 nov |
| ¿Dónde vive hoy el trabajo? | Tres sitios: archivos del proyecto de Claude (`migracion-qbo/`, `qbo-sandbox/`); repo del CDP (`docs/sage-qbo-migracion/`, `extract/`, `staging/`, esquema `sage_qbo` en Supabase); carpeta `G:\Mi unidad\Claude\Inventario` en el PC Gerencia (auditoría fase 0, guía ODBC, respaldo `.ptb`). Plan en Claude Doc. | Comprobado 23 y 30 nov |
| ¿Mismo VPS y mismo T3 Code? | T3 Code separado del CDP (Isaac, 30 nov). Propuesta: misma máquina con instancia y puerto propios, en `/srv/migracion-qbo/workspaces/claude/qsp-sage50-qbo-migration`. | Decidido en parte 30 nov |
| ¿Quién orquesta, revisa y audita? | Orquesta Claude; revisa Sol; auditan Astra y Gemini Carbon, en serie. | Decidido 30 nov; Gemini corre en T3 Code (Isaac, 30 nov) |
| Lista de lo delicado | En `docs/operations/reparto-modelos.md` del kit (7 puntos). | Propuesta |
| ¿Empresa de pruebas? ¿Empresa real? | Pruebas: sandbox «Sandbox Company US a976», edición Plus (se puede crear una Advanced). Real: «Quick Service Supplies», Advanced. | Comprobado 23 nov |
| ¿Qué pasos necesitan el PC con Windows? | Extracción ODBC de Sage (driver de 32 bits, Sage cerrado), respaldos, informe de valoración de inventario. Los ejecuta Isaac o un hilo con acceso a Gerencia. | Comprobado 23 nov |
| ¿Dónde se guardan encargos e informes? | Encargos en `docs/review/encargos/`; informes como comentario en el PR (copia opcional en `docs/review/informes/`). | Propuesta |
