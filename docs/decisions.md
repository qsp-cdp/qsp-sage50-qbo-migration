# Decisiones de Isaac

> Solo se añade. Una decisión revertida se registra como entrada nueva.
> Formato: fecha, contexto, decisión, quién decidió y fuente (mensaje o hilo).

## 2026-07 Descartar Zoho Books
Fuente: chat «Migración de Sage 50 a QuickBooks Online» (jul 2026).

## 2026-08-26 Aplazar la migración a fin de año
Fuente: `qsp-cdp-docs`, `docs/design/2026-08-26-sage-cdp-feed.md`.

## 2026-11-23 Empresa destino «Quick Service Supplies», edición Advanced
Fuente: Isaac en el proyecto de Claude.

## 2026-11-23 Factura fiscal con The Factory HKA Panamá
Fuente: Isaac en el proyecto de Claude. Módulo para QBO por confirmar con HKA.

## 2026-11-23 Fusión de clientes solo si no rompe los datos migrados
Fuente: Isaac en el proyecto de Claude.

## 2026-11-30 Repositorio propio privado para la migración
Contexto: guía del Proyecto CDP para trabajar con T3 Code.
Decisión: la migración vive en `qsp-cdp/qsp-sage50-qbo-migration`; los scripts de
extracción de Sage siguen en `qsp-cdp/qsp-cdp-docs` y se citan por SHA.
Quién decidió: Isaac, en el hilo «Llevar la migración a T3 Code».
Pendiente: auditor (Astra o Gemini Carbon), T3 Code compartido o propio, límite
de auditorías entre proyectos.
