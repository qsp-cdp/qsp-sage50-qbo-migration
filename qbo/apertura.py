#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
apertura.py · Asiento de apertura del resto de cuentas, desde el balance de comprobación de Sage (ENSAYO, 897a)

    python3 qbo/apertura.py plan --entrada ARRANQUE.csv --copia-esperada AAAA-MM-DD --corte AAAA-MM-DD [--salida PLAN.json]
        Sin red. Una línea por cuenta de balance con saldo en Sage al corte (cuenta = AcctNum de QBO, el número de
        Sage). Reglas del ensayo (18 dic 2026; para la oficial pasan por los tres consultores):
        - Ingresos, costos y gastos del año no van línea por línea: su neto va a 39005 Utilidades Retenidas.
        - 11000, 12000 y 20000 ya se cargaron por sus auxiliares (facturas abiertas y artículos, contra Opening
          Balance Equity). Aquí: la línea de OBE que cancela lo cargado y la diferencia contra el mayor en
          11900 / 12900 / 20900 «Ajuste Migración …», visible para el contador.
        - El descuadre del propio balance de Sage (débitos ≠ créditos) va a 39900 «Descuadre Balance Sage».
        Lee los planes de cxc, cxp y articulos (~/.qsp-qbo/*/plan.json) para saber lo cargado. Solo conteos y sumas.

    python3 qbo/apertura.py cargar [--plan PLAN.json]
        Solo sandbox. Un JournalEntry con DocNumber «AP-<huella>». Antes de enviar busca ese DocNumber: si ya está
        con la marca del plan, no reenvía (lección del duplicado de artículos del 18 dic). Envía con requestid; si la
        respuesta no trae el asiento, vuelve a buscar por DocNumber en vez de reenviar. Relee y compara cuenta
        por cuenta.

Exit codes: 0 = OK · 1 = bloqueos, diferencias o errores de la API · 2 = error de uso o de entorno.
"""

import argparse
import csv
import hashlib
import json
import sys
import uuid
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from clientes import escribir_privado, fuera_del_repo, revisar_manifiesto  # noqa: E402
from saldos import error, publicar  # noqa: E402
import generar_mapeo_cuentas as gm  # noqa: E402

BASE = Path.home() / ".qsp-qbo"
CARPETA = BASE / "apertura"
C2 = Decimal("0.01")
RESULTADOS = {gm.INC, gm.OINC, gm.COGS, gm.EXP, gm.OEXP}
OBE, UTILIDADES, DESCUADRE = "39004", "39005", "39900"
AUXILIARES = {  # cuenta de control → (plan que la cargó, cuenta de ajuste, signo de lo cargado)
    "11000": ("cxc", "11900", Decimal("1")),
    "12000": ("articulos", "12900", Decimal("1")),
    "20000": ("cxp", "20900", Decimal("-1")),
}


def dec(v):
    try:
        return Decimal(str(v).replace(",", "").strip() or "0").quantize(C2)
    except InvalidOperation:
        return None


def cargado(que, corte):
    """Total cargado por el auxiliar según su plan (positivo = saldo deudor/acreedor natural). (total, problema)."""
    ruta = BASE / que / "plan.json"
    if not ruta.exists():
        return None, f"bloqueo_falta_plan_{que}"
    p = json.loads(ruta.read_text(encoding="utf-8"))
    if p.get("corte") != corte.isoformat():
        return None, f"bloqueo_plan_{que}_con_otro_corte"
    if que == "articulos":
        tot = sum((Decimal(a["valor_qbo"]) for a in p["articulos"]
                   if not any(x.startswith("bloqueo") for x in a["problemas"])), Decimal("0"))
    else:
        tot = sum((Decimal(d["monto"]) for d in p["documentos"]), Decimal("0"))
    return tot.quantize(C2), None


def armar_plan(filas, corte):
    lineas, prob, resultado, total = {}, [], Decimal("0"), Decimal("0")

    def sumar(cta, monto, origen):
        if monto:
            ln = lineas.setdefault(cta, {"cuenta": cta, "monto": Decimal("0"), "origen": []})
            ln["monto"] += monto
            ln["origen"].append(origen)

    vistos = set()
    for f in filas:
        cta, deb, cre = (f.get("cuenta") or "").strip(), dec(f.get("debito")), dec(f.get("credito"))
        if not cta or deb is None or cre is None or cta in vistos:
            prob.append(f"bloqueo_fila_invalida_o_repetida_{f.get('fila_origen')}")
            continue
        vistos.add(cta)
        saldo = deb - cre  # + deudor, − acreedor
        total += saldo
        m = gm.M.get(cta) or gm.NUEVAS.get(cta)
        if not m:
            prob.append(f"bloqueo_cuenta_{cta}_no_esta_en_el_mapeo")
            continue
        if m[0] in RESULTADOS:
            resultado += saldo
        elif cta in AUXILIARES:
            que, ajuste, signo = AUXILIARES[cta]
            tot, p = cargado(que, corte)
            if p:
                prob.append(p)
                continue
            sumar(OBE, signo * tot, f"cancela lo cargado por {que}")
            sumar(ajuste, saldo - signo * tot, f"mayor {cta} menos {que}")
        else:
            sumar(cta, saldo, "saldo de Sage")
    sumar(UTILIDADES, resultado, "neto de ingresos, costos y gastos del año")
    sumar(DESCUADRE, -total, "descuadre del balance de Sage")
    lns = [dict(ln, monto=str(ln["monto"])) for ln in sorted(lineas.values(), key=lambda x: x["cuenta"]) if ln["monto"]]
    suma = sum((Decimal(ln["monto"]) for ln in lns), Decimal("0"))
    if suma:
        prob.append("bloqueo_asiento_no_cuadra")
    base = json.dumps(lns, sort_keys=True, separators=(",", ":"))
    huella = hashlib.sha256((corte.isoformat() + base).encode("utf-8")).hexdigest()[:12]
    return {"corte": corte.isoformat(), "huella": huella, "lineas": lns, "problemas": sorted(set(prob)),
            "descuadre_sage": str(-total), "resultado_del_anio": str(resultado), "doc": f"AP-{huella}",
            "marca": f"MIG-AP {huella}"}


def modo_plan(args):
    entrada = fuera_del_repo(args.entrada)
    salida = fuera_del_repo(args.salida or CARPETA / "plan.json")
    try:
        corte = date.fromisoformat(args.corte)
    except ValueError:
        print("ERROR: --corte debe ser AAAA-MM-DD.", file=sys.stderr)
        return 2
    with open(entrada, newline="", encoding="utf-8") as fh:
        filas = list(csv.DictReader(fh))
    copia = {f.get("copia_completa_de") for f in filas} - {None, ""}
    if not filas or copia != {args.copia_esperada}:
        print(f"ERROR: el CSV trae la copia {', '.join(sorted(copia)) or 'ninguna'} y se esperaba "
              f"{args.copia_esperada}. No se arma el plan.", file=sys.stderr)
        return 2
    err = revisar_manifiesto(entrada, args.copia_esperada)
    if err:
        print(f"ERROR: {err}. No se arma el plan.", file=sys.stderr)
        return 2
    plan = armar_plan(filas, corte)
    plan["entrada"] = {"sha256": hashlib.sha256(entrada.read_bytes()).hexdigest(), "filas": len(filas)}
    escribir_privado(salida, json.dumps(plan, ensure_ascii=False, indent=1))
    deb = sum((Decimal(x["monto"]) for x in plan["lineas"] if Decimal(x["monto"]) > 0), Decimal("0"))
    print(f"Plan {plan['huella']} · asiento {plan['doc']} al {plan['corte']} · {len(plan['lineas'])} líneas · "
          f"débitos = créditos = {deb}")
    print(f"  Neto del año a 39005: {plan['resultado_del_anio']} · descuadre de Sage a 39900: {plan['descuadre_sage']}")
    for x in plan["lineas"]:
        print(f"  {x['cuenta']}  {Decimal(x['monto']):>14}  {'; '.join(x['origen'])}")
    for p in plan["problemas"]:
        print(f"  {p}")
    bloqueos = sum(1 for p in plan["problemas"] if p.startswith("bloqueo"))
    print(f"Guardado en {salida} (600). Bloqueos: {bloqueos}.")
    return 1 if bloqueos else 0


def cuerpo_asiento(plan, ids, obe):
    lineas, faltan = [], []
    for x in plan["lineas"]:
        qid = obe if x["cuenta"] == OBE else ids.get(x["cuenta"])
        if not qid:
            faltan.append(x["cuenta"])
            continue
        m = Decimal(x["monto"])
        lineas.append({"DetailType": "JournalEntryLineDetail", "Amount": float(abs(m)),
                       "Description": f"Apertura Sage al {plan['corte']} · {x['cuenta']}",
                       "JournalEntryLineDetail": {"PostingType": "Debit" if m > 0 else "Credit",
                                                  "AccountRef": {"value": qid}}})
    return {"TxnDate": plan["corte"], "DocNumber": plan["doc"], "PrivateNote": plan["marca"],
            "Line": lineas}, faltan


def por_cuenta(asiento):
    t = {}
    for ln in asiento.get("Line", []):
        d = ln.get("JournalEntryLineDetail") or {}
        if not d:
            continue
        s = Decimal(str(ln.get("Amount", 0))) * (1 if d.get("PostingType") == "Debit" else -1)
        k = (d.get("AccountRef") or {}).get("value")
        t[k] = t.get(k, Decimal("0")) + s
    return {k: v.quantize(C2) for k, v in t.items() if v}


def modo_cargar(args):
    import qbo_sandbox as qs  # URL fija del sandbox
    import crear_cuentas as cc
    from saldos import cuenta_saldo_inicial

    plan = json.loads(fuera_del_repo(args.plan or CARPETA / "plan.json").read_text(encoding="utf-8"))
    if any(p.startswith("bloqueo") for p in plan["problemas"]):
        print("ERROR: el plan tiene bloqueos. No se carga.", file=sys.stderr)
        return 1
    try:
        cfg = qs.leer_config()
        realm = qs.cargar_tokens(cfg["token_file"])["realm_id"]
        if realm != cfg["realm_esperado"] or realm == qs.SANDBOX_REALM_ID:
            print("ERROR: solo en el sandbox vacío (897a). No se hace nada.", file=sys.stderr)
            return 2
        ids = cc.ids_por_numero(cc.cuentas_actuales(cfg, realm))
        obe = cuenta_saldo_inicial(cfg, realm, qs, cc)
        cuerpo, faltan = cuerpo_asiento(plan, ids, obe)
        if faltan:
            print(f"ERROR: faltan en QBO las cuentas {', '.join(faltan)} (correr «cuentas aplicar»). No se carga.",
                  file=sys.stderr)
            return 1

        def buscar():
            q = f"select * from JournalEntry where DocNumber = '{plan['doc']}'"
            return qs.api_get(cfg, cc._url(realm, "query", query=q)).get("QueryResponse", {}).get("JournalEntry", [])

        hay = buscar()
        if len(hay) > 1 or (hay and (hay[0].get("PrivateNote") or "").strip() != plan["marca"]):
            print(f"ERROR: ya hay {len(hay)} asiento(s) {plan['doc']} que no son exactamente el de este plan. "
                  "No se toca.", file=sys.stderr)
            return 1
        estado = "ya estaba"
        if not hay:
            rid = str(uuid.uuid5(uuid.NAMESPACE_URL, f"qsp-mig-ap/{plan['huella']}"))
            try:
                r = publicar(cfg, cc._url(realm, "journalentry", requestid=rid), cuerpo, qs, cc)
            except qs.ErrorQBO as e:
                print(f"Respuesta de error de la API: {error(e)}. Se busca por número antes de decidir.")
                r = {}
            hay = [r["JournalEntry"]] if isinstance(r.get("JournalEntry"), dict) else buscar()
            estado = "creado"
            if len(hay) != 1:
                print(f"ERROR: tras enviar hay {len(hay)} asientos {plan['doc']}. Revisar a mano.", file=sys.stderr)
                return 1
        actual = qs.api_get(cfg, cc._url(realm, f"journalentry/{hay[0]['Id']}"))["JournalEntry"]
    except qs.ErrorQBO as e:
        print("ERROR: " + error(e), file=sys.stderr)
        return getattr(e, "exit_code", 2)
    esperado, guardado = por_cuenta(cuerpo), por_cuenta(actual)
    dif = sorted(k for k in set(esperado) | set(guardado) if esperado.get(k) != guardado.get(k))
    nombres = {v: k for k, v in ids.items()}
    for k in dif:
        print(f"  Cuenta {nombres.get(k, 'OBE' if k == obe else k)}: plan {esperado.get(k, 0)} · QBO {guardado.get(k, 0)}")
    deb = sum((v for v in guardado.values() if v > 0), Decimal("0"))
    print(f"Sandbox · apertura · plan {plan['huella']} · asiento {plan['doc']} (Id {actual['Id']}) {estado} · "
          f"{len(actual.get('Line', []))} líneas · débitos {deb} · cuentas con diferencia {len(dif)}")
    print("  Revisar el balance general de QBO contra el de Sage al corte.")
    return 1 if dif else 0


def main():
    p = argparse.ArgumentParser(description="Asiento de apertura desde el balance de Sage (ensayo en sandbox)")
    sub = p.add_subparsers(dest="modo", required=True)
    a = sub.add_parser("plan")
    a.add_argument("--entrada", required=True)
    a.add_argument("--salida")
    a.add_argument("--copia-esperada", required=True)
    a.add_argument("--corte", required=True)
    b = sub.add_parser("cargar")
    b.add_argument("--plan")
    args = p.parse_args()
    return modo_plan(args) if args.modo == "plan" else modo_cargar(args)


if __name__ == "__main__":
    sys.exit(main())
