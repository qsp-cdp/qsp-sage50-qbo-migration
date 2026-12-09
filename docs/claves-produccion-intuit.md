# Claves de producción de Intuit para «Test App» (borrador de respuestas)

Por qué: el conector de QuickBooks de Claude no está disponible en Panamá (3 dic), así que la
empresa real se leerá y cargará con nuestra app propia, «Test App» del espacio «QSS - Sandbox».
Intuit exige el mismo trámite a las apps privadas. Nada de esto toca la empresa real: las
claves solo permiten conectarla, y cada escritura en ella sigue necesitando el «envíalo» de Isaac.

Portal: developer.intuit.com > Test App > Keys and credentials > Production.
Dos bloques: **App details** (6 tareas, unos 10 min) y **Compliance** (cuestionario, unos 40 min).

## App details

| # | Tarea | Respuesta propuesta |
|---|---|---|
| 1 | Perfil del portal y verificar el correo | Isaac revisa nombre y empresa (Quick Service Supplies, Panamá) y pulsa el enlace de verificación que llega a su correo. |
| 2 | EULA y política de privacidad | Dos páginas públicas en el sitio de la empresa (texto abajo). Pendiente: dónde se publican. |
| 3 | Dominio, launch URL, disconnect URL, connect/reconnect URL | Dominio de la empresa; launch y disconnect a una página sencilla del mismo sitio (Intuit acepta una URL que no se use). Connect/reconnect igual que launch. |
| 4 | Categoría | Accounting (o la más cercana: «Accounting» / «Data migration»). |
| 5 | Industrias reguladas | Ninguna: distribuidora comercial; sin datos de salud, financieros de terceros ni gobierno. |
| 6 | Dónde se aloja | VPS propio (Linux), proveedor y país según el contrato del VPS; uso interno solo por la empresa. **Comprobar que Panamá aparece como país de uso.** |

Además, en **Keys and credentials > Production > Redirect URIs** hace falta una dirección
https que no sea `localhost`. Propuesta: `https://<dominio>/qbo-callback`, una página que no hace
nada; tras autorizar, el navegador muestra esa dirección con el código y se pega en
`qbo_sandbox.py` (ya admite pegar la respuesta).

## Compliance (borrador, a ajustar cuando se vea el cuestionario)

- Uso de la app: herramienta interna de una sola empresa para migrar su contabilidad de Sage 50 a
  QuickBooks Online (plan de cuentas, clientes, proveedores, artículos y saldos iniciales) y
  conciliar después. Sin clientes externos, sin venta ni Marketplace.
- Usuarios: el dueño (administrador principal) y el equipo técnico de la migración.
- Alcance OAuth: solo `com.intuit.quickbooks.accounting`. Sin pagos ni nómina.
- Autenticación: OAuth 2.0 con renovación de token; probado en sandbox («Advanced Sandbox Company
  US b028», 3 y 4 dic).
- Almacenamiento: tokens y secreto en el VPS, en un archivo legible solo por el usuario del
  servicio; nunca en el repositorio ni en registros. Respaldos JSON locales antes de cada escritura.
- Datos: no se comparten ni se venden; se usan solo para la migración de la propia empresa.
- Errores y límites: reintento ante 401 con renovación; se respetan los límites de la API.
- Desconexión: al desconectar se borran los tokens del VPS.

## Texto de las páginas (inglés, como las revisa Intuit)

### End-User License Agreement

> This application is an internal tool of Quick Service Supplies (Panama). It is used only by
> Quick Service Supplies to move and reconcile its own accounting data in QuickBooks Online. It
> is not offered, sold or licensed to any other person or company. Access is limited to
> authorised staff of Quick Service Supplies. The tool is provided as is, for internal use only.
> Contact: (correo de la empresa).

### Privacy Policy

> Quick Service Supplies uses this internal application only to access its own QuickBooks Online
> company. Data read from QuickBooks is used solely to migrate and reconcile the company's own
> records. It is not shared with, sold to or disclosed to third parties. Access tokens are
> stored on a company-controlled server, readable only by the service account, and are deleted
> when the app is disconnected. Requests about this policy: (correo de la empresa).

## Compromisos declarados a Intuit (9 dic)

- Producción: el client ID y el client secret de producción se guardan solo en archivos del VPS
  legibles por `codex` (como hoy el secreto del sandbox), nunca en el código ni en el repositorio.
  Hecho el 9 dic con `qbo/qbo_produccion.py` (solo lectura, archivos en `~/.qsp-qbo/produccion/`).
- Respuestas veraces: los datos los leen asistentes de IA (Anthropic; modelos de OpenAI y Google
  en las consultas) en nombre de la empresa; endpoints de OAuth fijos en el código, no por
  discovery document; `intuit_tid` se muestra solo en errores; sin webhooks, CDC ni WebSocket.


## Estado (9 dic)

Cuestionario enviado; Intuit muestra «LIVE PRODUCTION DATA» en Keys and credentials > Production.
Redirect URI de producción: `https://quickservicepanama.com/pages/qbo-conectado`.
