Eres consultor independiente del proyecto de migración de Sage 50 a QuickBooks Online Advanced
de Quick Service Supplies (Panamá). Responde en español. Solo opinas: no ejecutes nada, no
escribas archivos ni comandos. No verás las respuestas de los otros consultores.

Lee la consulta y el material que siguen y responde:
1. Veredicto: «adelante», «adelante con cambios» o «no».
2. Respuesta concreta a cada una de las 6 preguntas, numerada.
3. Cambios concretos al procedimiento, en orden de importancia.
4. Lo que el ensayo en el sandbox debe demostrar antes de pedir el «envíalo» de Isaac.
Señala con claridad qué afirmas por documentación de Intuit y qué es suposición tuya.
Máximo unas 900 palabras.

==================== CONSULTA ====================
# Consulta: limpiar la empresa real antes de la carga

Fecha: 2026-12-04. Consultores: Fable 5.2, Astra 6.2 y Gemini Carbon (regla de Isaac del
3 dic). Cada uno responde por separado, sin ver las otras respuestas
(`docs/operations/consulta-previa.md`).

## Qué se decide

Cómo dejar la empresa real de QuickBooks Online Advanced lista para cargar desde cero el
plan de cuentas (92 cuentas) y los clientes de Sage 50. La empresa tiene restos de un intento
de migración fallido: 157 cuentas y 983 clientes, sin facturas, productos ni proveedores.
Isaac decidió (3 dic) que no hay nada que conservar. La suscripción tiene más de 60 días,
así que la purga total de Intuit no está disponible.

Ya decidido (no se reabre): empezar de cero; Sage siempre solo lectura; nada se ejecuta en
la empresa real sin el «envíalo» de Isaac.

## Material

- `docs/limpieza-empresa-real.md`: caminos A, B y C y el procedimiento C paso a paso.
- `qbo/crear_cuentas.py`: el cargador de cuentas, cuyas protecciones (empresa autorizada,
  respaldo, `plan` antes de `aplicar`, verificación) copiaría el script de limpieza.
- `docs/mapeo-plan-de-cuentas.md`, sección «La empresa real no está en blanco».

## Recomendación del proyecto de Claude

Camino C (el A quedó descartado: hay una sola empresa), ensayado antes en un sandbox
con datos de ejemplo: renombrar a un nombre neutro y desactivar clientes y cuentas, conservar
las cuentas de sistema para que el cargador las renombre, y no borrar nada salvo
transacciones, que irían aparte con su propio «envíalo».

Nota del 9 dic: la consulta se lanza hoy (Isaac: «Sí, empieza»). Desde el 9 dic el VPS lee la
empresa real en solo lectura con `qbo/qbo_produccion.py`; el script de limpieza con escrituras
está por escribir.

## Preguntas

1. ¿B o C? ¿Hay un riesgo de dejar registros inactivos en la empresa que justifique pagar
   una suscripción nueva (B)?
2. ¿Renombrar a `zz-viejo-<Id>` antes de desactivar es necesario y suficiente para evitar
   choques de nombre con lo que se cargará? ¿Y quitar el número de cuenta?
3. ¿Qué cuentas o registros creados por QBO (impuesto de ventas, funciones activas) no se
   dejan desactivar, y cómo tratarlos para que no choquen con el mapeo?
4. ¿Falta algo en el inventario del paso 1 (otras entidades o configuraciones que un intento
   de migración pudo dejar: impuesto de Panamá, campos personalizados, reglas de precios,
   listas de precios, reglas bancarias)?
5. ¿El orden (inventario, transacciones, clientes, cuentas, verificación) es correcto? ¿Qué
   condición debe detener el proceso?
6. ¿Qué comprobar en el ensayo en el sandbox antes de pedir el «envíalo»?

Responder con un veredicto («adelante», «adelante con cambios» o «no») y los cambios
concretos.

## Respuestas

Pendientes.

==================== PROCEDIMIENTO (docs/limpieza-empresa-real.md) ====================
# Limpieza de la empresa real antes de la carga (borrador para consulta)

Estado: **borrador**. No se ejecuta nada hasta que pase la consulta a Fable 5.2, Astra 6.2 y
Gemini Carbon (`docs/consultas/2026-12-04-limpieza-empresa-real.md`) e Isaac dé su «envíalo»
sobre la versión final.

Actualización del 9 dic: las claves de producción de «Test App» ya están habilitadas y el VPS
lee la empresa real con `qbo/qbo_produccion.py`, que **no tiene funciones de escritura**
(PR #15). Para limpiar hará falta un script aparte con escrituras, revisado y auditado por
separado, que solo se ejecute en la real tras el «envíalo».

## Situación

- Empresa real (Id. terminado en 2705), QBO Advanced, suscrita hace **más de 60 días**.
- Lectura del 3 dic (solo mirando): 157 cuentas, 983 clientes; 0 facturas, productos y
  proveedores. Isaac: son de un intento de migración fallido, no hay nada que conservar;
  los datos verdaderos están en Sage 50.
- La purga total de Intuit (`purgecompany`) solo existe en los primeros 60 días:
  [ayuda de Intuit](https://quickbooks.intuit.com/learn-support/en-us/help-article/intuit-subscriptions/delete-data-start-quickbooks-online/L0cpXkDlh_US_en_US).
  Queda descartada.
- La API de QuickBooks **no borra** clientes ni cuentas: solo los desactiva
  (`Active = false`). Las transacciones sí se pueden borrar.
- La «segunda empresa» que se vio era la pantalla de autorización del conector, que repetía
  la misma. Isaac cerró sesión y volvió a entrar (3 dic): QuickBooks no le ofrece elegir otra.
  Hay **una sola empresa destino**, la terminada en 2705, salvo que al conectar con claves de
  producción aparezca otro realm.

## Caminos

| Camino | Ventaja | Coste o riesgo |
|---|---|---|
| ~~A. Usar la segunda empresa~~ | Descartado el 3 dic: no existe otra empresa | — |
| B. Suscripción nueva para una empresa nueva | Empresa sin restos | Pago adicional mientras se cancela la vieja; reconfigurar usuarios, idioma, moneda, impuesto |
| C. Limpiar esta empresa por partes con nuestra app (este documento) | Sin coste; casi todo reversible | Quedan registros inactivos y cuentas que QBO no deja desactivar |

Recomendación: C, ensayado antes en una empresa de pruebas con datos de ejemplo.

## Procedimiento C

Herramienta: un script nuevo `qbo/limpiar_empresa.py` con los mismos modos que
`qbo/crear_cuentas.py` (`plan` solo lee; `aplicar` escribe) y las mismas protecciones:
la empresa debe coincidir con la autorizada, respaldo completo antes de escribir,
verificación al final.

### Paso 0. Requisitos

- Claves de producción y autorización de la app en la empresa real: **hecho el 9 dic**
  (solo lectura). Falta el script de limpieza con escrituras, auditado.
- Ensayo completo en una empresa sandbox con datos de ejemplo, con resultado limpio.
- «Envíalo» de Isaac sobre esta versión del procedimiento.

### Paso 1. Inventario y respaldo (solo lectura)

Contar y guardar en JSON, fuera del repo (`~/.qsp-qbo/respaldos/real-<fecha>/`):
cuentas, clientes, proveedores, empleados, productos, clases, ubicaciones, términos,
métodos de pago, impuestos (agencias, tasas, códigos), preferencias y **todas** las
transacciones por tipo (facturas, pagos, recibos, depósitos, asientos, cheques, gastos,
facturas de proveedor, notas de crédito, estimaciones, órdenes de compra).
Isaac recibe el resumen con totales, sin nombres. Si aparece algo inesperado
(transacciones, impuestos configurados, campos personalizados), el procedimiento se
detiene y se revisa.

### Paso 2. Transacciones (solo si el inventario encuentra alguna)

Se listan una por una y se borran con la API. **Es lo único irreversible**; por eso va
aparte y con su propio «envíalo». La lectura del 3 dic no vio ninguna factura, pero el
inventario debe confirmar que no hay otras.

### Paso 3. Clientes (983)

Para cada cliente, en dos escrituras:

1. Renombrar el nombre visible a `zz-viejo-<Id>` (único y sin datos personales), para
   que ningún nombre viejo choque con los clientes que se cargarán desde Sage. En QBO el
   nombre visible es único entre clientes, proveedores y empleados, también inactivos.
2. Desactivar (`Active = false`).

Los subclientes se desactivan antes que sus padres. Un cliente con saldo no se
desactiva: se detiene y se revisa. Reversible desde el respaldo.

### Paso 4. Cuentas (157)

- **Cuentas de sistema** (Cuentas por Cobrar, Cuentas por Pagar, Inventario, Costo de
  Ventas, Opening Balance Equity, Utilidades Retenidas, Fondos no Depositados): se
  conservan; `qbo/crear_cuentas.py` las identifica por subtipo y les pone nombre y número
  del mapeo. Si hay varias del mismo subtipo, las sobrantes se tratan como las demás.
- **Resto**: hijas antes que padres; renombrar a `zz-viejo <Id>`, quitar el número
  de cuenta y desactivar. Una cuenta con saldo o movimientos no se toca: se detiene.
- **Cuentas que QBO no deja desactivar** (por ejemplo las ligadas al impuesto de ventas o
  a funciones activas): se listan y se resuelven una por una; el cargador las verá y se
  detendrá si chocan con el mapeo.

### Paso 5. Resto de la configuración

Impuesto (ubicación Panamá), términos, métodos de pago, campos personalizados y
preferencias que dejó el intento fallido: no se tocan en este procedimiento. Se revisan
con el inventario y se deciden con la configuración del ITBMS.

### Paso 6. Verificación

- 0 clientes activos; solo cuentas de sistema activas (más las que QBO no deja tocar, ya
  listadas).
- `python3 qbo/crear_cuentas.py plan` contra la empresa real: **0 bloqueos**.
- Informe a Isaac con totales antes y después.

## Por comprobar en el ensayo

1. Si QBO añade «(deleted)» al nombre de lo desactivado y si eso libera el nombre.
2. Si al quitar el número de cuenta de una cuenta inactiva el número queda libre.
3. Qué cuentas creadas por QBO no se dejan desactivar.
4. Cuánto tarda: unas 2 × 983 + 3 × 157 escrituras; respetar el límite de la API
   (500 peticiones por minuto por empresa) con pausas y reintentos.

==================== docs/mapeo-plan-de-cuentas.md (sección de la empresa real) ====================
## La empresa real no está en blanco (lectura del 3 dic, solo mirando)

Se leyó la configuración de la empresa real (Id. terminado en 2705) sin cambiar nada:
QBO Advanced suscrito; dirección y ubicación del impuesto en Panamá; moneda base balboa
(PAB) con multidivisa desactivada; año fiscal desde enero, devengo; reglas de precios e
inventario activados, costo promedio (MAC); idioma español. **Ya tiene 157 cuentas y 983
clientes**, y ninguna factura, producto ni proveedor. Se creyó ver una segunda empresa con el
mismo nombre; era la pantalla del conector repitiendo la misma.

Consecuencias para el plan (no se toca la empresa real; se sigue ensayando en el sandbox):

1. **Cuál es la empresa destino.** Una sola, la terminada en 2705 (la «segunda» era la
   pantalla del conector repitiendo la misma).
2. **Las 92 cuentas no se cargan en blanco.** Hay que conciliarlas con las 157 existentes:
   cuáles ya están (por número, nombre y tipo), cuáles sobran y cuáles faltan.
   `qbo/crear_cuentas.py plan` ya se detiene ante choques de número o nombre; para la real
   hará falta un inventario de esas 157 cuentas y una tabla de equivalencias.
3. **Los 983 clientes.** Saber quién los cargó y de dónde antes de decidir si se conservan,
   se emparejan con los de Sage o se reemplazan; afecta a la fusión de clientes.
4. **Moneda.** La real está en PAB y el sandbox es US en USD. PAB y USD van a la par, pero
   los informes, plantillas y el ensayo deben contar con la diferencia; ver si el sandbox
   puede ponerse en PAB.
5. **ITBMS.** Con la ubicación del impuesto en Panamá, el impuesto de ventas puede
   configurarse distinto del sandbox US (el supuesto de que la cuenta de impuesto no admite
   asientos y el tratamiento de 13100 se revisan en la real).
6. **Inventario.** Costo promedio, igual que debe configurarse el sandbox.

**Aclaración de Isaac (3 dic):** esas cuentas y clientes son de un intento de migración
fallido; se puede empezar de cero. Limpiar la empresa real es irreversible: no se hace sin
consulta a los tres modelos y el «envíalo» de Isaac sobre un procedimiento escrito.

==================== qbo/crear_cuentas.py (cargador cuyas protecciones copiaría la limpieza) ====================
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
crear_cuentas.py · Carga el plan de cuentas del mapeo en la empresa de PRUEBAS de QuickBooks

Toma las cuentas de scripts/generar_mapeo_cuentas.py (las de Sage en uso, decisión de Isaac del
2 dic 2026, más las nuevas de la consulta del 3 dic; el CSV del mapeo no va al repo) y:
  - crea las cuentas con acción «crear» (número, nombre, tipo y subtipo de QBO);
  - renombra y numera las cuentas de sistema que QBO ya trae (acción «usar la de QBO»).

Uso (como usuario codex, desde la raíz del repo):
    python3 qbo/crear_cuentas.py plan       # solo lee el sandbox y dice qué haría
    python3 qbo/crear_cuentas.py aplicar    # crea y renombra en el sandbox

Reglas (consulta a Fable 5.2, Astra 6.2 y Gemini Carbon del 3 dic 2026):
  - Cualquier bloqueo (cuenta de sistema ausente o ambigua, choque de número o nombre) impide
    'aplicar' antes de la primera escritura.
  - Si no se pueden activar los números de cuenta, se detiene.
  - Antes de escribir guarda un respaldo de cuentas y preferencias fuera del repo.
  - Al final relee y compara cada cuenta por Id, estado, número, nombre, tipo y subtipo; cualquier
    diferencia da código 1. Un segundo 'plan' debe proponer cero escrituras.
Solo habla con el sandbox (conexión y tokens de qbo_sandbox.py, URL fija). No toca la empresa real.
Exit codes: 0 = OK · 1 = bloqueos o errores de la API · 2 = error de uso o de entorno.
"""

import argparse
import json
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import qbo_sandbox as qs  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "scripts"))
import generar_mapeo_cuentas as gm  # noqa: E402

MINOR = "75"
RESPALDOS = Path.home() / ".qsp-qbo" / "respaldos"

# Cómo reconocer cada cuenta de sistema de QBO: subtipo y, si el subtipo no basta, nombre de fábrica.
SISTEMA = {
    "10200": ("UndepositedFunds", None),
    "11000": ("AccountsReceivable", None),
    "12000": ("Inventory", None),
    "20000": ("AccountsPayable", None),
    "39004": ("OpeningBalanceEquity", None),
    "39005": ("RetainedEarnings", None),
    "50000": ("SuppliesMaterialsCogs", "Cost of Goods Sold"),
}
AYUDA_SISTEMA = {
    "Inventory": "activa el seguimiento de inventario en QBO (Configuración > Productos y servicios) y repite",
    "SuppliesMaterialsCogs": "activa el seguimiento de inventario en QBO para que cree «Cost of Goods Sold» y repite",
}


def leer_mapeo():
    usar = gm.cuentas_en_uso()
    sistema = {f["qbo_numero"] for f in usar if f["accion"] != "crear"}
    if sistema != set(SISTEMA):
        raise qs.ErrorQBO(f"Las cuentas de sistema del mapeo no coinciden con el cargador: {sorted(sistema)}", 2)
    return usar


def _url(realm, ruta, **params):
    params["minorversion"] = MINOR
    return f"{qs.API_BASE}/v3/company/{realm}/{ruta}?" + urllib.parse.urlencode(params)


def api_post(cfg, url, cuerpo):
    """POST JSON con Bearer. Si la API responde 401, renueva una vez y reintenta."""
    tokens = qs.tokens_vigentes(cfg)
    datos = json.dumps(cuerpo).encode("utf-8")
    for intento in (1, 2):
        req = urllib.request.Request(url, data=datos, method="POST", headers={
            "Authorization": "Bearer " + tokens["access_token"],
            "Accept": "application/json",
            "Content-Type": "application/json",
        })
        try:
            return qs._http(req, "Escritura en el sandbox")
        except qs.ErrorQBO as e:
            if getattr(e, "status", None) == 401 and intento == 1:
                tokens = qs.renovar(cfg, tokens)
                continue
            raise


def cuentas_actuales(cfg, realm):
    cuentas, inicio = [], 1
    while True:
        q = f"select * from Account where Active in (true, false) startposition {inicio} maxresults 1000"
        lote = qs.api_get(cfg, _url(realm, "query", query=q)).get("QueryResponse", {}).get("Account", [])
        cuentas += lote
        if len(lote) < 1000:
            return cuentas
        inicio += 1000


def ids_por_numero(cuentas):
    return {c["AcctNum"]: c["Id"] for c in cuentas if c.get("Active", True) and c.get("AcctNum")}


def coincide(c, f, ids=None):
    """La cuenta c de QBO es la fila f del mapeo. Si f tiene padre, se exige que cuelgue de él."""
    if f.get("qbo_padre"):
        padre = (c.get("ParentRef") or {}).get("value")
        if not padre or (ids is not None and padre != ids.get(f["qbo_padre"])):
            return False
    return (c.get("Active", True) and c.get("AcctNum") == f["qbo_numero"] and c["Name"] == f["qbo_nombre"]
            and c.get("AccountType") == f["qbo_account_type"]
            and c.get("AccountSubType") == f["qbo_account_subtype"])


def planear(mapeo, existentes):
    """Lista de pasos (accion, fila, cuenta_qbo_o_None, motivo). accion: crear, renombrar, ya está, bloqueo."""
    pasos = []
    # 1) Cuentas de sistema: se identifican primero, para que su Id no cuente como choque.
    for f in mapeo:
        if f["accion"] != "usar la de QBO":
            continue
        subtipo, nombre_fabrica = SISTEMA[f["qbo_numero"]]
        cand = [c for c in existentes if c.get("AccountSubType") == subtipo and c.get("Active", True)]
        hechas = [c for c in cand if coincide(c, f)]
        if not hechas and nombre_fabrica:
            cand = [c for c in cand if c["Name"] == nombre_fabrica]
        if hechas:
            pasos.append(("ya está", f, hechas[0], "renombrada antes"))
        elif len(cand) == 1:
            pasos.append(("renombrar", f, cand[0], f"renombrar «{cand[0]['Name']}» (Id {cand[0]['Id']})"))
        elif not cand:
            pasos.append(("bloqueo", f, None, f"no hay cuenta de sistema {subtipo}: "
                          + AYUDA_SISTEMA.get(subtipo, "revisar la configuración de QBO")))
        else:
            ids = ", ".join(c["Id"] for c in cand)
            pasos.append(("bloqueo", f, None, f"hay {len(cand)} cuentas {subtipo} (Id {ids}); elegir a mano"))
    # 2) Choques de número o nombre con cuentas que no son la propia (también inactivas).
    propias = {p[1]["qbo_numero"]: p[2]["Id"] for p in pasos if p[2] is not None}
    for f in mapeo:
        num, nombre = f["qbo_numero"], f["qbo_nombre"]
        if f["accion"] == "crear":
            hecha = [c for c in existentes if coincide(c, f, ids_por_numero(existentes))]
            if hecha:
                pasos.append(("ya está", f, hecha[0], "creada antes"))
                propias[num] = hecha[0]["Id"]
                continue
        mia = propias.get(num)
        choques = [c for c in existentes if c["Id"] != mia
                   and (c.get("AcctNum") == num or c["Name"].casefold() == nombre.casefold())]
        for c in choques:
            que = "número" if c.get("AcctNum") == num else "nombre"
            estado = "" if c.get("Active", True) else ", inactiva"
            pasos.append(("bloqueo", f, c, f"el {que} ya lo usa «{c['Name']}» (Id {c['Id']}{estado})"))
        if f["accion"] == "crear" and not choques:
            pasos.append(("crear", f, None, ""))
    return pasos


def respaldar(cfg, realm, existentes):
    RESPALDOS.mkdir(parents=True, exist_ok=True)
    prefs = qs.api_get(cfg, _url(realm, "preferences"))
    ruta = RESPALDOS / f"antes-de-crear-cuentas-{time.strftime('%Y%m%d-%H%M%S')}.json"
    ruta.write_text(json.dumps({"realm_id": realm, "cuentas": existentes, "preferencias": prefs},
                               ensure_ascii=False, indent=1), encoding="utf-8")
    return ruta


def activar_numeros(cfg, realm):
    prefs = qs.api_get(cfg, _url(realm, "preferences"))["Preferences"]
    if prefs.get("AccountingInfoPrefs", {}).get("UseAccountNumbers"):
        return "ya estaban activos"
    api_post(cfg, _url(realm, "preferences"), {
        "SyncToken": prefs["SyncToken"], "sparse": True,
        "AccountingInfoPrefs": {"UseAccountNumbers": True},
    })
    despues = qs.api_get(cfg, _url(realm, "preferences"))["Preferences"]
    if not despues.get("AccountingInfoPrefs", {}).get("UseAccountNumbers"):
        raise qs.ErrorQBO("QBO no activó los números de cuenta. Actívalos a mano (Configuración > "
                          "Avanzado > Plan de cuentas) y repite.")
    return "activados"


def aplicar_paso(cfg, realm, accion, f, cuenta, ids):
    if accion == "renombrar":
        # Actualización completa sobre la cuenta leída: no se depende de sparse en Account.
        cuerpo = {k: v for k, v in cuenta.items() if k not in ("MetaData", "CurrentBalance",
                                                                 "CurrentBalanceWithSubAccounts",
                                                                 "FullyQualifiedName", "domain")}
        cuerpo.update(Name=f["qbo_nombre"], AcctNum=f["qbo_numero"])
    else:
        cuerpo = {"Name": f["qbo_nombre"], "AcctNum": f["qbo_numero"],
                  "AccountType": f["qbo_account_type"], "AccountSubType": f["qbo_account_subtype"]}
        if f.get("qbo_padre"):
            if f["qbo_padre"] not in ids:
                raise qs.ErrorQBO(f"falta la cuenta padre {f['qbo_padre']}; no se crea")
            cuerpo["ParentRef"] = {"value": ids[f["qbo_padre"]]}
    return api_post(cfg, _url(realm, "account"), cuerpo)["Account"]


def verificar(cfg, realm, mapeo):
    actuales = cuentas_actuales(cfg, realm)
    ids = ids_por_numero(actuales)
    malas = [f for f in mapeo if not any(coincide(c, f, ids) for c in actuales)]
    for f in malas:
        print(f"  FALTA o difiere {f['qbo_numero']} {f['qbo_nombre']}")
    print(f"Cuentas del mapeo correctas en el sandbox: {len(mapeo) - len(malas)} de {len(mapeo)}")
    return not malas


def main():
    p = argparse.ArgumentParser(description="Carga el plan de cuentas del mapeo en el sandbox de QBO")
    p.add_argument("modo", choices=["plan", "aplicar"])
    args = p.parse_args()
    try:
        mapeo = leer_mapeo()
        cfg = qs.leer_config()
        realm = qs.cargar_tokens(cfg["token_file"])["realm_id"]
        if realm != qs.SANDBOX_REALM_ID:
            raise qs.ErrorQBO("Los tokens no son de la empresa de pruebas Advanced. No se hace nada.", 2)
        existentes = cuentas_actuales(cfg, realm)
        pasos = planear(mapeo, existentes)
    except (qs.ErrorQBO, ValueError) as e:
        print("ERROR: " + str(e), file=sys.stderr)
        return getattr(e, "exit_code", 2)

    conteo = {}
    for accion, *_ in pasos:
        conteo[accion] = conteo.get(accion, 0) + 1
    print(f"Sandbox Advanced · {len(mapeo)} cuentas · "
          + ", ".join(f"{k}: {v}" for k, v in sorted(conteo.items())))
    for accion, f, _, motivo in pasos:
        if accion in ("renombrar", "bloqueo"):
            print(f"  {accion:10} {f['qbo_numero']:8} {f['qbo_nombre']} · {motivo}")
    bloqueos = conteo.get("bloqueo", 0)

    if args.modo == "plan":
        print("Modo plan: no se escribió nada." + (" Hay bloqueos: 'aplicar' no escribirá." if bloqueos else ""))
        return 1 if bloqueos else 0
    if bloqueos:
        print("No se escribe nada: resuelve los bloqueos y repite.")
        return 1

    try:
        print(f"Respaldo: {respaldar(cfg, realm, existentes)}")
        print("Números de cuenta: " + activar_numeros(cfg, realm))
    except qs.ErrorQBO as e:
        print(f"ERROR: {e}. No se crearon cuentas.", file=sys.stderr)
        return 1
    errores = 0
    ids = ids_por_numero(existentes)
    for accion, f, c, _ in pasos:
        if accion not in ("crear", "renombrar"):
            continue
        try:
            hecha = aplicar_paso(cfg, realm, accion, f, c, ids)
            ids[hecha.get("AcctNum") or f["qbo_numero"]] = hecha["Id"]
        except qs.ErrorQBO as e:
            errores += 1
            print(f"  ERROR {f['qbo_numero']} {f['qbo_nombre']}: {e}")
    ok = verificar(cfg, realm, mapeo)
    print(f"Errores de la API: {errores}")
    return 0 if ok and not errores else 1


if __name__ == "__main__":
    sys.exit(main())
