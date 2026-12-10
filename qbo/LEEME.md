# Conexión con la empresa de pruebas de QuickBooks (sandbox)

`qbo_sandbox.py` conecta la app **Test App** (espacio «QSS - Sandbox») de Intuit Developer con una empresa de
pruebas mediante OAuth 2.0 (flujo authorization_code). Solo usa la biblioteca estándar de
Python 3.9 o superior: no hay nada que instalar. **Solo habla con el sandbox**: la dirección de
la API es fija (`sandbox-quickbooks.api.intuit.com`) y no hay modo producción.

Origen: `qbo-sandbox/` de los archivos del proyecto de Claude (23 nov 2026). Novedad aquí: el
modo `--pegar`, para conectar desde el VPS, que no tiene navegador.

## Antes de la primera vez

1. Iniciar sesión en developer.intuit.com y aceptar los términos de servicio si los pide.
2. En la app, pestaña **Keys and credentials**, sección **Development**, la lista de Redirect
   URIs debe incluir exactamente `http://localhost:8000/callback`.
3. En esa misma pestaña está el **Client Secret**. Se pega solo en la consola, cuando el
   comando lo pide. Nunca en chats, archivos ni commits.

## Empresa de pruebas

«Advanced Sandbox Company US b028», realmId `9341458808616337`, edición Advanced como la empresa
real (creada el 2 dic 2026). Hay otra, «IES Sandbox Company US 2dc6» (Enterprise Suite), que no se
usa. `QBO_REALM_ID` hace que `conectar` rechace cualquier empresa que no sea la Advanced.

## En el VPS con la consola web (comandos cortos)

La consola web del VPS estropea los pegados largos (pierde letras o deja pegado el Shift) y no
deja copiar texto hacia fuera. Por eso el client ID y la empresa Advanced vienen ya en el script
y el secreto lo pide el propio script sin mostrarlo. Como usuario `codex`, en una consola nueva:

```bash
cd /srv/migracion-qbo/workspaces/codex/qsp-sage50-qbo-migration
git pull
python3 qbo/qbo_sandbox.py conectar --codigo
```

El script pide el Client Secret y luego «Código:». Se autoriza con el enlace que da Claude en el
chat (eligiendo la empresa Advanced) y se pega solo el valor entre `code=` y `&state` de la
dirección final. Sin la dirección completa no hay `state` que comprobar; en este modo no hay
servidor escuchando, así que no hace falta. Comprobación: `python3 qbo/qbo_sandbox.py empresa`.

Ojo: el chat del proyecto oculta los números de 16 dígitos seguidos; por eso el realm ID no se
teclea.

## Guardar el secreto en el VPS (decidido por Isaac el 3 dic 2026)

Para que los agentes de T3 Code usen el sandbox sin que Isaac teclee el secreto cada vez, como
usuario `codex`:

```bash
python3 qbo/qbo_sandbox.py guardar-secreto
```

Lo pide sin mostrarlo y lo guarda en `/home/codex/.qsp-qbo/client_secret` (carpeta 700, archivo
600: solo `codex` y root lo leen). El script lo usa solo si no hay `QBO_CLIENT_SECRET`, y se
niega a leerlo si otros usuarios tienen permiso. Gemini tiene prohibido leer `/home/codex/.qsp-qbo`
(`config/antigravity-settings.json`). Solo vale para el sandbox: las llaves de producción de la
empresa real no se guardan así. Para quitarlo: `python3 qbo/qbo_sandbox.py borrar-secreto`.

## En el VPS con SSH (un comando por línea)

Como usuario `codex`, desde la copia de escritura ya actualizada a `main`
(`/srv/migracion-qbo/workspaces/codex/qsp-sage50-qbo-migration`):

```bash
read -rsp 'Client Secret: ' QBO_CLIENT_SECRET; echo; export QBO_CLIENT_SECRET QBO_CLIENT_ID=ABcFQH3dTPpVnQbxmSXIPPmndw8x7jBwqaNLd235dDEk9lK1GN QBO_REALM_ID=9341458808616337
python3 qbo/qbo_sandbox.py conectar --pegar
python3 qbo/qbo_sandbox.py empresa
```

`conectar --pegar` muestra una dirección de Intuit. Se abre en el navegador de la PC, se inicia
sesión y se elige la empresa de pruebas. Al final el navegador va a
`http://localhost:8000/callback?...` y dice que no puede abrir la página: es lo esperado. Se copia
la dirección completa de la barra y se pega en la consola. El código de esa dirección sirve una
sola vez y caduca en minutos.

`read -s` no muestra lo que se pega ni lo guarda en el historial. La variable vive solo en esa
consola; al cerrarla desaparece.

## En una PC con navegador (PowerShell)

```powershell
$env:QBO_CLIENT_ID     = 'ABcFQH3dTPpVnQbxmSXIPPmndw8x7jBwqaNLd235dDEk9lK1GN'
$env:QBO_REALM_ID      = '9341458808616337'
$env:QBO_CLIENT_SECRET = Read-Host 'Pega el Client Secret'
python qbo\qbo_sandbox.py conectar   # abre el navegador y espera en localhost:8000
```

## Comandos

| Comando | Qué hace |
|---|---|
| `conectar` / `conectar --pegar` | Autoriza con un `state` aleatorio, lo verifica, canjea el código y guarda tokens y `realmId`. |
| `empresa` | `GET /v3/company/<realmId>/companyinfo/<realmId>`: nombre y país de la empresa de pruebas. |
| `usuario` | `userinfo` de OpenID: quién autorizó. |
| `renovar` | Fuerza la renovación. También se renueva solo si faltan menos de 2 minutos o la API da 401. |
| `estado` | Vigencias de los tokens, sin mostrarlos. |

## Dónde quedan los tokens

En `~/.qsp-qbo/tokens_sandbox.json` del usuario que lo ejecuta (en el VPS, `/home/codex/.qsp-qbo/`),
con permisos 600 y fuera de cualquier repositorio (`.gitignore` además excluye `tokens*.json`).
Se cambia con `QBO_TOKEN_FILE`. El access token dura una hora; el refresh token unos 100 días y
cambia con el uso, por eso se guarda siempre el último.

## Errores frecuentes

- **«Sign up or Sign in ... Terms of Service»** en Intuit Developer: falta aceptar los términos
  nuevos en developer.intuit.com.
- **Faltan variables de entorno**: se abrió otra consola; repite la línea `read ...`.
- **redirect_uri no es válida**: falta `http://localhost:8000/callback` en la app, o no coincide
  carácter por carácter.
- **state no coincide**: se pegó la dirección de un intento anterior. Repite `conectar --pegar`.
- **invalid_grant al canjear**: el código caducó o ya se usó. Repite `conectar --pegar`.
- **El refresh token ya no es válido**: ejecuta `conectar` otra vez.
- Los errores de la API incluyen `intuit_tid`, el identificador que pide el soporte de Intuit.

## Lo que se dejó fuera a propósito

- **Pagos**: la migración no cobra tarjetas; no se pide `com.intuit.quickbooks.payment`.
- **Alcances `phone` y `address`**: no hacen falta.

## Cargar el plan de cuentas en el sandbox

`crear_cuentas.py` toma el mapeo de `scripts/generar_mapeo_cuentas.py` y crea en la empresa Advanced 92 cuentas:
85 nuevas y 7 de sistema que solo se renombran. Antes hay que tener activo el seguimiento de
inventario en QBO (crea «Inventory Asset» y «Cost of Goods Sold») y los números de cuenta:
el sandbox ignoró el cambio por API (4 dic), así que se activan a mano en Account and
settings > Advanced > Chart of accounts > Enable account numbers. Usa los
tokens de `qbo_sandbox.py`, así que corre como usuario `codex`, desde la raíz del repo:

```bash
python3 qbo/crear_cuentas.py plan
python3 qbo/crear_cuentas.py aplicar
```

`plan` solo lee y dice qué haría; si hay bloqueos (cuenta de sistema ausente o ambigua, choque
de número o nombre) termina con código 1 y `aplicar` no escribe nada. `aplicar` guarda un
respaldo en `~/.qsp-qbo/respaldos/`, activa los números de cuenta (o se detiene), crea, renombra
y verifica cada cuenta. Es repetible: un segundo `plan` debe decir «ya está: 92». Probado contra
un servidor falso local, no contra Intuit.

## Probar ITBMS e inventario en el sandbox

`prueba_sandbox.py` comprueba lo que el mapeo dejó pendiente: ITBMS 7 % en una venta de 100, una
factura de proveedor con 7 de ITBMS en la 13100, si la cuenta de impuesto de QBO admite asientos
(se espera que no) y que vender un artículo de inventario descuente su costo. Lo que crea lleva
«PRUEBA-MIG»; repetirlo no duplica. Como `codex`, desde la raíz del repo:

```bash
python3 qbo/prueba_sandbox.py leer
python3 qbo/prueba_sandbox.py aplicar
```

## Empresa real, solo lectura (`qbo_produccion.py`, 9 dic)

Intuit habilitó las claves de producción de «Test App» el 9 dic. Este script es aparte del
sandbox y **no tiene ninguna función que escriba**: solo lee. Cargar o limpiar la empresa real
será otro cambio, revisado aparte y con el «envíalo» de Isaac.

- Client ID, secreto y tokens de producción en `~/.qsp-qbo/produccion/` (700/600), nunca en el
  código (compromiso con Intuit). Se guardan con `guardar-id` y `guardar-secreto`, sin verse.
- Redirect URI de producción: `https://quickservicepanama.com/pages/qbo-conectado`. La página no
  existe; la tienda muestra «no encontrada» y se copia el `code` de la barra.
- `conectar` rechaza cualquier empresa que no sea Quick Service Supplies.
- Orden: `guardar-id`, `guardar-secreto`, autorizar con el enlace que da Claude, `conectar`,
  `empresa`. Para cortar el acceso: `desconectar` (revoca en Intuit y borra los tokens).

## Limpieza de restos (`limpiar_empresa.py`, ensayo en el sandbox)

Procedimiento en `docs/limpieza-empresa-real.md`. Como `codex`, desde la raíz del repo:

```bash
python3 qbo/limpiar_empresa.py inventario sandbox
python3 qbo/limpiar_empresa.py sembrar sandbox
python3 qbo/limpiar_empresa.py plan sandbox --prefijo ensayo-HHMMSS-
python3 qbo/limpiar_empresa.py plan sandbox --prefijo ensayo-HHMMSS- --borrar-datos
python3 qbo/limpiar_empresa.py aplicar sandbox --tanda 5
python3 qbo/limpiar_empresa.py aplicar sandbox
python3 qbo/limpiar_empresa.py reusar sandbox
python3 qbo/limpiar_empresa.py revertir sandbox
```

Con la empresa real solo `inventario real` y `plan real` (lectura). Escribir en la real no está
habilitado en este script.
