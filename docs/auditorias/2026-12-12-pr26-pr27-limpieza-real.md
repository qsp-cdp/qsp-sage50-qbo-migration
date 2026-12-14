# Auditoría de los PR 26 y 27 (limpieza de la empresa real) · 12 dic 2026

Hecha en T3 Code, copia de lectura, a pedido de Isaac («todo revisado desde T3»), antes de correr
`aplicar real --huella 4dded91d3ad0 --todo`. Orden exacta en
[2026-12-12-pr26-pr27-texto.md](2026-12-12-pr26-pr27-texto.md).

## Ronda 1 · GPT-6.3 Astra High (hilo T3 854a0aef) · main 0f4a555

Dictamen: **APTO CON CAMBIOS**, sin BLOQUEANTE; no revertir lo hecho; pausar hasta resolver:

1. ALTO. Al reanudar, una cuenta que QBO dejó como antes (p. ej. aceptó la 1.ª escritura e ignoró
   los cambios) se daba por conservada sin haber recibido nunca el rechazo de banca en línea.
2. MEDIO. Detección de banca en línea demasiado amplia (cualquier 6000 con esa palabra).
3. MEDIO. Una restauración que devuelve el nombre pero no el número no se podía revertir sola.
4. MEDIO. El plan 4dded91d3ad0 se hizo antes del PR 26: un inactivo « (eliminado)» guardaría el
   sufijo en su «antes». Comprobar que no haya ninguno.

La prueba simulada no la pudo correr (comando rechazado por error del filtro de aprobaciones); se
corrió aparte en la misma copia: TODO PASA.

Cambios (commit 17c0c6b): JSON con solo errores 6000 y el texto exacto; fase `rechazo` en el diario
antes de restaurar y exigida para conciliar; `revertir` admite la restauración sin número;
`aplicar` se niega si el plan guarda un nombre inactivo con sufijo (si el plan real tiene alguno,
para antes de escribir y se hace un plan nuevo). 14 comprobaciones nuevas (61); las 8 que tocan
estos casos fallan con el código de 0f4a555.

## Ronda 2 · orden

Revisa los cambios que respondieron a tu auditoría anterior en este mismo hilo:
`git diff 0f4a555 17c0c6b -- qbo/` (rama claude/project-thread-qf1ss6, ya en esta copia). Solo
lectura, sin red ni QuickBooks; puedes correr `python3 qbo/prueba_limpiar_simulada.py`.
¿Resuelven tus 4 puntos? ¿Introducen algún riesgo nuevo para la corrida real en curso (diario
existente de la 295 sin línea `rechazo`, reanudación con el plan 4dded91d3ad0)? BLOQUEANTE solo con
escenario realista. Dictamen: APTO, APTO CON CAMBIOS (lista) o NO APTO (motivo).

## Ronda 2 · resultado (mismo hilo, rama en 2922b46, auditado 17c0c6b)

Dictamen: **APTO**, cero BLOQUEANTES. Los 4 puntos resueltos; el diario real de la 295 (cerrada como
conservada sin línea `rechazo`) sigue valiendo; la huella y los controles no cambian. Corrió la
prueba: 61 de 61. Observaciones no bloqueantes: la detección en inglés es algo más amplia (la
empresa está en español); faltaba una prueba del diario viejo de la 295, añadida después (63).

## Gemini Carbon · orden

Eres auditor en solo lectura de este repositorio (copia de lectura, rama
claude/project-thread-qf1ss6). No ejecutes nada que hable con QuickBooks ni con la red, no edites
archivos ni hagas commits. Puedes leer archivos, usar git log/show/diff y correr
`python3 qbo/prueba_limpiar_simulada.py` (API simulada, sin red). Para que tu revisión sea
independiente, no abras docs/auditorias/2026-12-12-pr26-pr27-limpieza-real.md.

Lee el contexto y las 4 preguntas en docs/auditorias/2026-12-12-pr26-pr27-texto.md (debajo de la
línea «---»). Audita `git diff d6e16f0 HEAD -- qbo/`: los PR 26 y 27 ya integrados y los cambios
posteriores de esta rama (detección estricta del rechazo de banca en línea, fase `rechazo` en el
diario, restauración parcial en `revertir`, negativa a aplicar un plan con nombre inactivo con
sufijo). Además: el diario real ya cerró la cuenta 295 como conservada sin línea `rechazo`;
¿se sigue aceptando sin reescribirla? Marca BLOQUEANTE solo con un escenario realista y concreto.
Termina con APTO, APTO CON CAMBIOS (lista) o NO APTO (motivo).

## Gemini 4 Carbon High · resultado (hilo T3 442101d5, auditado 3fb58da)

Dictamen: **APTO**, sin BLOQUEANTES ni MEDIOS. Corrió la prueba: 63 de 63. Confirma que la 295
se acepta sin reescribirla. Dos observaciones bajas que fallan en modo seguro: un error HTTP de más
de 600 caracteres no se reconocería como banca en línea (el script para); una cuenta conservada que
chocara con el mapeo de Sage la detecta `crear_cuentas.py` al planear. Recuerda la vigencia de 24 h
del plan; si vence, plan nuevo con `--conservar 347,315,295` y nueva firma.

## 13 dic · PR 30 (`conciliar`, tras el corte de T3 en el cliente 7422)

- Astra ronda 3 (9f9162d): APTO CON CAMBIOS, cero BLOQUEANTES para el 7422. Pedía reanudar una
  conciliación cortada tras 'post', no atribuirse tokens ajenos y comprobar el Id. Aplicado.
- Astra ronda 4 (a59b5d1): APTO. Riesgo bajo (cuenta desactivada sin 'post'): aplicado en aae7f00.
- Gemini 4 Carbon (hilo 1cc7ed2b, aae7f00): APTO, 74 de 74. Baja: `reusar` del sandbox tras un
  diario de `conciliar`. Matices del plan nuevo con `--conservar 347,315,295`: aplicar y verificar sin
  demora (un cambio de SyncToken de la 295 los para sin escribir); revertir primero el plan nuevo.

## 14 dic · PR 31 (conservar las dos RetainedEarnings, 315 y 422)

Astra ronda 5 (hilo 854a0aef) y Gemini (hilo f46f030b), sobre 651ec0d: APTO los dos, 77 de 77.
Bajo, aplicado: `conservadas` se compara ordenada (el orden de QBO podía parar `aplicar` sin motivo).
Medio, pendiente para la carga: `crear_cuentas.py` debe fijar 39005 → Id 315 y excluir la 422; comprobar
si QBO deja renombrar la 315 con la 422 activa. Antes de firmar: 295, 315, 346, 347 y 422 fuera de los pasos.
