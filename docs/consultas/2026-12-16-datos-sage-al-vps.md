# Consulta 2026-12-16 · Cómo llegan los datos de Sage a los cargadores de QBO

Para: Fable 5.2, GPT-6.3 Astra y Gemini 4 Carbon (consultores). Pide Isaac: «haz las consultas a los
consultores… me refiero a la migración de datos». Respuesta pedida: dictamen (A, B, C u otra), cambios
necesarios, bloqueantes con escenario realista, y riesgos para la simulación de esta semana y la carga
oficial del 23 dic. Lectura del repo permitida (rama `claude/project-thread-f59qoc`, PR 33).

## Contexto

- Plan v3 aprobado: clientes, proveedores y artículos cargados en la empresa real de QBO a más tardar el
  23 dic; saldos iniciales con la extracción del 31 dic (carga única); facturar en QBO el 4 ene.
- Isaac aprobó una «simulación total» esta semana en un sandbox vacío (897a): cargar todo, verificar,
  borrar y repetir. El plan de cuentas ya está ahí (92 de 92).
- Los cargadores (`qbo/clientes.py`, `qbo/crear_cuentas.py`, y los que vienen: proveedores, artículos,
  saldos) corren en el VPS qsp-cdp-dev como usuario `codex`, porque ahí están los tokens de QBO
  (sandbox y producción) en `~/.qsp-qbo/` (600). Escriben el plan y el diario fuera del repo, 600.
- Los datos de Sage viven en el Supabase del CDP, esquema `sage_qbo`: `feed_customers` (al día, por el
  feed del CDP), `raw_*` (copia completa del 23 jul 2026: clientes, direcciones, proveedores, artículos,
  líneas) y lo que suba la extracción nueva (A5) que Isaac corre desde la PC Gerencia con Sage cerrado
  (`extract/extract.ps1` del repo qsp-cdp-docs: ODBC → CSV → carga a `sage_qbo`).
- `codex` NO tiene hoy forma de leer esa base: sin psql, psycopg, `.pgpass`, variables ni `.env`.
- Hoy la lista corta de clientes (`scripts/clientes_arranque.sql`, 5,367 filas) solo la puede correr
  Claude por el conector de Supabase del proyecto, cuya salida queda en la conversación, no en el VPS.
- Datos personales: el CSV de clientes lleva nombre, RUC, correo, teléfono y dirección. Regla del
  proyecto: nada de datos personales en el repo ni en las consultas; Sage siempre solo lectura.
- El usuario `codex` también es el que usan los hilos de T3 Code que escriben (modelos de Claude, y
  Sol/Astra/Gemini leen la copia de `claude`).

## Opciones

**A. Usuario de solo lectura en la base del CDP.** Crear un rol `qbo_mig_lector` con LOGIN, `SELECT`
solo sobre `sage_qbo` (sin `public` ni otros esquemas), `CONNECTION LIMIT 2`, `statement_timeout`,
`VALID UNTIL '2027-02-28'`. Isaac guarda la clave en `/home/codex/.pgpass` (600) y root instala
`postgresql-client` o `python3-psycopg`. Un script `qbo/extraer.py` corre las SQL versionadas del repo y
escribe los CSV en `~/.qsp-qbo/` (600). Ventaja: repetible para cada ensayo y para la carga del 23 y la
del 31, mismo SQL, huella de la consulta; nadie copia archivos a mano. Costos: DDL en la base de
producción del CDP (Supabase) y una credencial nueva en el VPS, legible por cualquier proceso de
`codex` (incluidos los hilos de T3 que escriben); depende de la red VPS→Supabase.

**B. Copia a mano.** Tras cada extracción, Isaac exporta los CSV desde la PC Gerencia (los que deja
`extract.ps1`, o una consulta en el panel de Supabase) y los sube al VPS (`scp` o pegar) a
`~/.qsp-qbo/`. Sin credencial nueva ni DDL. Costos: un paso manual de Isaac por cada ensayo y cada
carga (al menos 4-5 veces hasta el 31), riesgo de subir un archivo viejo o equivocado (se mitiga con
huella del archivo y fecha de copia dentro del CSV), los CSV crudos de Sage no traen la lógica de la
lista corta (habría que replicar el SQL en Python o hacer que Isaac corra el SQL).

**C. Claude como puente.** Claude corre las SQL con el conector de Supabase y deja los CSV en el VPS
por la sesión de Remote Control. Sin credencial ni DDL. Costos: los datos personales pasan por el
contexto del modelo y por la nube de la sesión; el volumen (miles de filas) cabe mal en las respuestas
del conector; hoy el modo automático de esa sesión bloquea algunas acciones.

## Preguntas

1. ¿Qué opción recomiendan para la simulación de esta semana y cuál para las cargas oficiales (23 y
   31 dic)? ¿La misma?
2. Si A: ¿qué candados mínimos exigen al rol y a la credencial (alcance, caducidad, revocación tras el
   arranque, quién la puede leer en el VPS)? ¿Debe vivir en un usuario distinto de `codex`?
3. Si B: ¿cómo se garantiza que el archivo que se carga es el de la extracción correcta?
4. ¿Ven un riesgo de integridad en mezclar `feed_customers` (al día) con `raw_*` (copia de julio) para
   la simulación? ¿Exigen esperar la extracción A5 antes de simular?
5. Cualquier bloqueante con escenario realista.
