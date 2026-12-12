# Reglas aprendidas

Reglas cortas que salieron del trabajo y de las auditorías. Se leen antes de
cambiar código y se podan cuando dejan de servir. Cada una lleva fecha y fuente.

## QuickBooks

- QBO en español añade « (eliminado)» al nombre de lo inactivo; en inglés,
  « (deleted)». Todo lo que compara nombres acepta los dos (PR #26, 2026-12-12).
- Hay cuentas que QBO no deja desactivar, como las enlazadas a la banca en línea;
  el plan debe poder conservarlas en vez de fallar a media carga (PR #27, 2026-12-12).
- Lo que escribe en QBO lleva candados: huella del plan aprobado, manifiesto,
  diario por escritura, reanudación tras un corte y reversión guiada por el plan
  (auditoría de Astra al PR #23, `docs/auditorias/2026-12-11-pr23-limpieza-real.md`).

## T3 Code y el VPS

- Un proceso largo que escribe en la empresa real no se corre dentro de un hilo de
  T3 Code: el 2026-12-12 T3 cortó un `aplicar` (código 137). Va en la consola de
  Isaac o en una sesión que no dependa de T3.
- No se actualizan Codex, Antigravity ni T3 Code con hilos en marcha (2026-12-12:
  una actualización de Codex en caliente cortó un hilo).
- Cambiar el modelo en un archivo no basta: la copia de lectura del VPS debe
  traer la rama principal y se comprueba el modelo en el hilo.
- Un nombre de modelo en un archivo dice qué se pidió, no qué se usó.

## Auditorías

- El encargo honesto rinde más: decir al auditor lo que el autor no pudo
  comprobar dirige la auditoría a donde hace falta.
- Astra es muy exigente: se le pide marcar BLOQUEANTE solo con un escenario
  realista (PR #23, cinco rondas).
