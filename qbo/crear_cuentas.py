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
    python3 qbo/crear_cuentas.py plan --empresa real   # solo LEE la empresa real (qbo_produccion.py)
    python3 qbo/crear_cuentas.py probar-sistema         # sandbox: ¿la API deja crear CxC, CxP, OBE y
                                                        # Fondos no depositados? (en la real no existen)

Reglas (consulta a Fable 5.2, Astra 6.2 y Gemini Carbon del 3 dic 2026):
  - Cualquier bloqueo (cuenta de sistema ausente o ambigua, choque de número o nombre) impide
    'aplicar' antes de la primera escritura.
  - Si no se pueden activar los números de cuenta, se detiene.
  - Antes de escribir guarda un respaldo de cuentas y preferencias fuera del repo.
  - Al final relee y compara cada cuenta por Id, estado, número, nombre, tipo y subtipo; cualquier
    diferencia da código 1. Un segundo 'plan' debe proponer cero escrituras.
Escribe solo en el sandbox (conexión y tokens de qbo_sandbox.py, URL fija). Con --empresa real solo
existe 'plan', que lee con qbo_produccion.py (módulo sin funciones de escritura). En la real, Ganancias
acumuladas es la cuenta de Id 315 (la 422 es una segunda que QBO no deja tocar): se elige por Id.
Exit codes: 0 = OK · 1 = bloqueos o errores de la API · 2 = error de uso o de entorno.
"""

import argparse
import json
import re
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


def candado_marcas(realm):
    """Archivo que marcas.py deja al terminar: desde ahí los cargadores ya no reconocen lo suyo por marca."""
    return Path.home() / ".qsp-qbo" / f"marcas-borradas-{realm}"


def api_post(cfg, url, cuerpo):
    """POST JSON con Bearer. Si la API responde 401, renueva una vez y reintenta.
    Se niega a escribir en una empresa cuyas marcas ya se borraron (marcas.py fue el último paso)."""
    m = re.search(r"/company/(\d+)/", url)
    if m and candado_marcas(m.group(1)).exists():
        raise qs.ErrorQBO("las marcas de esta empresa ya se borraron (marcas.py es el último paso): ningún "
                          "cargador escribe aquí después. Para repetir, empezar en un sandbox limpio.", 2)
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


# Cuentas de sistema que en la empresa real se eligen por Id y no por subtipo (decisión del 14 dic 2026).
FIJAS_REAL = {"39005": "315", "50000": "346"}  # 346 = «Costo de ventas» en español; se exige además el subtipo


def cuentas_actuales(cfg, realm, leer=None):
    """leer(ruta_relativa) para la real; sin él, GET al sandbox."""
    leer = leer or (lambda ruta: qs.api_get(cfg, f"{qs.API_BASE}/v3/company/{realm}/{ruta}"))
    cuentas, inicio = [], 1
    while True:
        q = f"select * from Account where Active in (true, false) startposition {inicio} maxresults 1000"
        ruta = "query?" + urllib.parse.urlencode({"query": q, "minorversion": MINOR})
        lote = leer(ruta).get("QueryResponse", {}).get("Account", [])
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


def planear(mapeo, existentes, fijas=None):
    """Lista de pasos (accion, fila, cuenta_qbo_o_None, motivo). accion: crear, renombrar, ya está, bloqueo."""
    pasos = []
    # 1) Cuentas de sistema: se identifican primero, para que su Id no cuente como choque.
    for f in mapeo:
        if f["accion"] != "usar la de QBO":
            continue
        subtipo, nombre_fabrica = SISTEMA[f["qbo_numero"]]
        cand = [c for c in existentes if c.get("AccountSubType") == subtipo and c.get("Active", True)]
        if fijas and f["qbo_numero"] in fijas:
            cand = [c for c in cand if c["Id"] == fijas[f["qbo_numero"]]]
            nombre_fabrica = None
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


PRUEBA_SISTEMA = [("Accounts Receivable", "AccountsReceivable"), ("Accounts Payable", "AccountsPayable"),
                  ("Equity", "OpeningBalanceEquity"), ("Other Current Asset", "UndepositedFunds")]


def probar_sistema():
    """Solo sandbox: intenta crear una cuenta de cada subtipo de sistema que falta en la real y la
    desactiva después. Dice cuáles acepta la API. Repetir reutiliza las que ya existan."""
    cfg = qs.leer_config()
    realm = qs.cargar_tokens(cfg["token_file"])["realm_id"]
    if realm != cfg["realm_esperado"]:
        raise qs.ErrorQBO("Los tokens no son de la empresa de pruebas Advanced. No se hace nada.", 2)
    existentes = {c["Name"]: c for c in cuentas_actuales(cfg, realm)}
    fallos = 0
    for tipo, subtipo in PRUEBA_SISTEMA:
        nombre = f"PRUEBA-MIG {subtipo}"
        c = existentes.get(nombre)
        borrada = existentes.get(nombre + " (deleted)")  # QBO renombra así las inactivas
        if not c and borrada and not borrada.get("Active", True):
            c = borrada
        if c and c.get("AccountSubType") != subtipo:
            print(f"  {subtipo:22} ya existe «{c['Name']}» con otro subtipo (Id {c['Id']}): no se toca")
            fallos += 1
            continue
        try:
            if not c:
                c = api_post(cfg, _url(realm, "account"),
                             {"Name": nombre, "AccountType": tipo, "AccountSubType": subtipo})["Account"]
            ok = c.get("AccountSubType") == subtipo
            print(f"  {subtipo:22} {'ACEPTA' if ok else 'cambia el subtipo a ' + str(c.get('AccountSubType'))} (Id {c['Id']})")
            if c.get("Active", True):
                cuerpo = {k: v for k, v in c.items() if k not in ("MetaData", "CurrentBalance",
                          "CurrentBalanceWithSubAccounts", "FullyQualifiedName", "domain")}
                cuerpo["Active"] = False
                try:
                    api_post(cfg, _url(realm, "account"), cuerpo)
                except qs.ErrorQBO as e:
                    fallos += 1
                    print(f"  {subtipo:22} no se pudo desactivar la de prueba: {str(e)[:250]}")
        except qs.ErrorQBO as e:
            print(f"  {subtipo:22} RECHAZA: {str(e)[:250]}")
    return 1 if fallos else 0


def plan_real():
    """Solo lectura de la empresa real: qué haría el cargador allí (paso B1 del plan v2)."""
    import qbo_produccion as qp  # solo GET: ese módulo no tiene funciones de escritura
    try:
        mapeo = leer_mapeo()
        cfg = qp.config()
        existentes = cuentas_actuales(cfg, qp.REALM_REAL, leer=lambda ruta: qp.api_get(cfg, ruta))
    except (qs.ErrorQBO, qp.ErrorQBO, ValueError) as e:
        print("ERROR: " + str(e), file=sys.stderr)
        return getattr(e, "exit_code", 2)
    pasos = planear(mapeo, existentes, fijas=FIJAS_REAL)
    conteo = {}
    for accion, *_ in pasos:
        conteo[accion] = conteo.get(accion, 0) + 1
    activas = sum(1 for c in existentes if c.get("Active", True))
    print(f"Empresa REAL (solo lectura) · {len(existentes)} cuentas, {activas} activas · {len(mapeo)} del mapeo · "
          + ", ".join(f"{k}: {v}" for k, v in sorted(conteo.items())))
    for accion, f, _, motivo in pasos:
        if accion in ("renombrar", "bloqueo", "ya está"):
            print(f"  {accion:10} {f['qbo_numero']:8} {f['qbo_nombre']} · {motivo}")
    print("Modo plan en la real: no se escribió nada.")
    return 1 if conteo.get("bloqueo") else 0


def main():
    p = argparse.ArgumentParser(description="Carga el plan de cuentas del mapeo en el sandbox de QBO")
    p.add_argument("modo", choices=["plan", "aplicar", "probar-sistema"])
    p.add_argument("--empresa", choices=["sandbox", "real"], default="sandbox")
    args = p.parse_args()
    if args.empresa == "real":
        if args.modo != "plan":
            print("ERROR: en la empresa real solo existe 'plan' (lectura).", file=sys.stderr)
            return 2
        return plan_real()
    if args.modo == "probar-sistema":
        try:
            return probar_sistema()
        except qs.ErrorQBO as e:
            print("ERROR: " + str(e), file=sys.stderr)
            return getattr(e, "exit_code", 2)
    try:
        mapeo = leer_mapeo()
        cfg = qs.leer_config()
        realm = qs.cargar_tokens(cfg["token_file"])["realm_id"]
        if realm != cfg["realm_esperado"]:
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
