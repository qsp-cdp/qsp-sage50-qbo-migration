# Política de autonomía de la migración

Versión 2 — 2026-12-12 (propuesta; vale cuando Isaac integre su PR). Versión 1 — 2026-11-30. Copia de los niveles del CDP
(`qsp-cdp/qsp-cdp-docs`, `docs/autonomy-policy.md` v2.2), adaptada a la migración.

## Dónde se trabaja

Desde el 2026-12-12 (esquema del CDP) se escribe desde los hilos del proyecto
de Claude y T3 Code solo lee: revisa, audita y aconseja. Los niveles valen igual
en todas partes: un hilo con permiso de escritura no amplía lo que el encargo
permite, y un dictamen de un consultor o auditor no concede ningún permiso.

## Nivel 1 — Trabajo reversible dentro del encargo

Leer, analizar, documentar, programar y probar en local o contra la empresa de
pruebas de QuickBooks avanza sin pedir permiso a cada paso. Todo cambio va en una
rama y su PR nace en borrador. Leer Sage en solo lectura entra aquí cuando el
encargo lo incluye.

## Nivel 2 — Integrar un PR

Necesita «intégralo» de Isaac para ese PR y ese commit. Quien escribe no integra,
no aprueba su propio PR y no activa la integración automática. Si el código cambia
después de la aprobación, se revisa la diferencia y se vuelve a pedir.

## Nivel 3 — Datos reales y decisiones de negocio

Cargar o cambiar datos en la empresa real de QuickBooks, tocar credenciales de
Intuit, emitir facturas fiscales reales o enviar datos a terceros necesitan
encargo y autorización específicos. Sage no se cambia en ningún nivel: es solo
lectura (`AGENTS.md`). No se hace «una prueba
pequeña» en la empresa real para completar una prueba en sandbox.

## Palabras de aprobación

Cada una vale solo para lo que nombra:

- «intégralo»: integrar ese PR.
- «despliégalo»: instalar o programar código que corre solo (por ejemplo, una
  tarea programada o un puente Sage → QBO).
- «envíalo»: cargar datos reales en la empresa real de QuickBooks o enviarlos a
  otro sistema externo (HKA, Shopify, CDP).

Una aprobación anterior no cubre un paso nuevo. Si el código cambió después de
la aprobación, se revisa la diferencia antes de usarla. Los envíos a la empresa
real empiezan por una tanda pequeña y se amplían por pasos; cada paso necesita
su palabra, salvo que el «envíalo» ya lo nombre. Las decisiones que necesitan a Isaac se le presentan agrupadas, con una
recomendación. Los informes para Isaac van en lenguaje llano y nunca muestran
claves ni valores de secretos.
