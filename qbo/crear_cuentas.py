#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
crear_cuentas.py · Carga el plan de cuentas del mapeo en la empresa de PRUEBAS de QuickBooks

Lee mapeo/plan-de-cuentas.csv (decisión de Isaac del 2 dic 2026: solo las cuentas en uso) y:
  - crea las cuentas con acción «crear» (número de Sage, nombre, tipo y subtipo de QBO);
  - renombra las cuentas de sistema que QBO ya trae (acción «usar la de QBO»), buscándolas por
    subtipo: Cuentas por Cobrar, Inventario, Cuentas por Pagar, Opening Balance Equity y
    Utilidades Retenidas.

Uso (como usuario codex, desde la raíz del repo):
    python3 qbo/crear_cuentas.py plan       # solo lee el sandbox y dice qué haría
    python3 qbo/crear_cuentas.py aplicar    # crea y renombra en el sandbox

Es repetible: lo que ya existe con el mismo número o nombre se salta. Solo habla con el sandbox
(usa la conexión y los tokens de qbo_sandbox.py, cuya URL de API es fija). No toca la empresa real.
Exit codes: 0 = OK · 1 = hubo errores de la API · 2 = error de uso o de entorno.
"""

import argparse
import csv
import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import qbo_sandbox as qs  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
CSV_MAPEO = RAIZ / "mapeo" / "plan-de-cuentas.csv"
MINOR = "75"

# Subtipo de la cuenta que QBO ya trae, por número de Sage.
SISTEMA = {
    "11000": "AccountsReceivable",
    "12000": "Inventory",
    "20000": "AccountsPayable",
    "39004": "OpeningBalanceEquity",
    "39005": "RetainedEarnings",
}


def leer_mapeo(ruta=CSV_MAPEO):
    filas = list(csv.DictReader(open(ruta, encoding="utf-8")))
    usar = [f for f in filas if f["accion"] in ("crear", "usar la de QBO")]
    if len(filas) != 195 or len(usar) != 90:
        raise qs.ErrorQBO(f"El mapeo no es el esperado: {len(filas)} filas, {len(usar)} en uso (195 y 90).", 2)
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


def planear(mapeo, existentes):
    """Devuelve una lista de pasos (accion, fila, cuenta_qbo_o_None, motivo)."""
    por_num = {c.get("AcctNum"): c for c in existentes if c.get("AcctNum")}
    por_nombre = {c["Name"].casefold(): c for c in existentes}
    pasos = []
    for f in mapeo:
        num, nombre = f["qbo_numero"], f["qbo_nombre"]
        if f["accion"] == "usar la de QBO":
            subtipo = SISTEMA[num]
            candidatas = [c for c in existentes if c.get("AccountSubType") == subtipo and c.get("Active", True)]
            hecha = [c for c in candidatas if c.get("AcctNum") == num and c["Name"] == nombre]
            if hecha:
                pasos.append(("ya está", f, hecha[0], "renombrada antes"))
            elif not candidatas:
                pasos.append(("crear", f, None, f"QBO no trae una cuenta {subtipo}; se crea"))
            else:
                elegida = sorted(candidatas, key=lambda c: int(c["Id"]))[0]
                motivo = f"renombrar «{elegida['Name']}»"
                if len(candidatas) > 1:
                    motivo += f" (hay {len(candidatas)} de ese subtipo; se usa la más antigua)"
                pasos.append(("renombrar", f, elegida, motivo))
            continue
        if num in por_num:
            c = por_num[num]
            igual = c["Name"] == nombre and c.get("AccountSubType") == f["qbo_account_subtype"]
            pasos.append(("ya está" if igual else "conflicto", f, c,
                          "creada antes" if igual else f"el número ya lo usa «{c['Name']}»"))
        elif nombre.casefold() in por_nombre:
            c = por_nombre[nombre.casefold()]
            pasos.append(("conflicto", f, c, f"ya existe una cuenta con ese nombre (Id {c['Id']})"))
        else:
            pasos.append(("crear", f, None, ""))
    return pasos


def aplicar_paso(cfg, realm, accion, f, cuenta):
    if accion == "renombrar":
        cuerpo = {"Id": cuenta["Id"], "SyncToken": cuenta["SyncToken"], "sparse": True,
                  "Name": f["qbo_nombre"], "AcctNum": f["qbo_numero"]}
    else:
        cuerpo = {"Name": f["qbo_nombre"], "AcctNum": f["qbo_numero"],
                  "AccountType": f["qbo_account_type"], "AccountSubType": f["qbo_account_subtype"]}
    return api_post(cfg, _url(realm, "account"), cuerpo)["Account"]


def activar_numeros(cfg, realm):
    prefs = qs.api_get(cfg, _url(realm, "preferences"))["Preferences"]
    if prefs.get("AccountingInfoPrefs", {}).get("UseAccountNumbers"):
        return "ya estaban activos"
    api_post(cfg, _url(realm, "preferences"), {
        "SyncToken": prefs["SyncToken"], "sparse": True,
        "AccountingInfoPrefs": {"UseAccountNumbers": True},
    })
    return "activados"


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
        pasos = planear(mapeo, cuentas_actuales(cfg, realm))
    except qs.ErrorQBO as e:
        print("ERROR: " + str(e), file=sys.stderr)
        return e.exit_code

    cuenta = {}
    for accion, *_ in pasos:
        cuenta[accion] = cuenta.get(accion, 0) + 1
    print("Sandbox Advanced · " + ", ".join(f"{k}: {v}" for k, v in sorted(cuenta.items())))
    for accion, f, _, motivo in pasos:
        if accion in ("renombrar", "conflicto") or motivo.startswith("QBO no trae"):
            print(f"  {accion:10} {f['qbo_numero']:8} {f['qbo_nombre']} · {motivo}")

    if args.modo == "plan":
        print("Modo plan: no se escribió nada.")
        return 0

    errores = 0
    try:
        print("Números de cuenta: " + activar_numeros(cfg, realm))
    except qs.ErrorQBO as e:
        errores += 1
        print(f"  ERROR al activar números de cuenta: {e}")
    hechas = 0
    for accion, f, c, _ in pasos:
        if accion not in ("crear", "renombrar"):
            continue
        try:
            aplicar_paso(cfg, realm, accion, f, c)
            hechas += 1
        except qs.ErrorQBO as e:
            errores += 1
            print(f"  ERROR {f['qbo_numero']} {f['qbo_nombre']}: {e}")
    print(f"Hechas: {hechas} · errores: {errores}")
    total = [c for c in cuentas_actuales(cfg, realm) if c.get("AcctNum") in {f["qbo_numero"] for f in mapeo}]
    print(f"Cuentas del mapeo presentes en el sandbox: {len(total)} de {len(mapeo)}")
    return 1 if errores else 0


if __name__ == "__main__":
    sys.exit(main())
