#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
saldos.py · Saldos iniciales de cuentas por cobrar (CxC) y por pagar (CxP), documento por documento,
para el ENSAYO en la empresa de pruebas (sandbox 897a)

Criterio del ensayo (17 dic 2026, prioridad de Isaac: que las listas de CxC y CxP migren bien): la fuente es
el informe de antigüedad de Sage por documento (subido a sage_qbo.antiguedad_cxc_* / antiguedad_cxp_*), no
una reconstrucción desde los asientos (los abiertos de 2017-2022 no están en la extracción). Antes de la carga
oficial la fuente de saldos pasa por Fable, Astra y Gemini.

    python3 qbo/saldos.py plan --que cxc|cxp --entrada ARRANQUE.csv --copia-esperada AAAA-MM-DD --corte AAAA-MM-DD
        Sin red. Un documento de QBO por fila del informe: CxC → factura (monto > 0) o nota de crédito (< 0);
        CxP → factura de proveedor (> 0) o crédito de proveedor (< 0). Contrapartida: la cuenta de saldo
        inicial (Opening Balance Equity). Número «SI-» + número de Sage. Los documentos con fecha posterior
        al corte NO se cargan (se cuentan aparte). Los negativos chicos y los anteriores a 2023 se cargan como
        vienen y se resumen para que Isaac y el contador decidan. Imprime solo conteos y sumas.

    python3 qbo/saldos.py cxc-muestra|cxc-todos|cxp-muestra|cxp-todos [--plan PLAN.json] [--n 20]
        Solo sandbox (nunca b028 para «todos»). Ubica a cada cliente o proveedor por su marca «MIG <huella>
        <IdSage>» en las notas (la de cualquier plan), crea el documento con requestid (idempotente, P6),
        lo relee y compara total y saldo. Repetir no duplica: lo que ya tiene la marca del plan cuenta como hecho.

Plan y diario llevan datos de clientes y proveedores: van fuera del repo (~/.qsp-qbo/cxc/ y ~/.qsp-qbo/cxp/).
Exit codes: 0 = OK · 1 = bloqueos, diferencias o errores de la API · 2 = error de uso o de entorno.
"""

import argparse
import csv
import hashlib
import json
import re
import sys
import uuid
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from clientes import escribir_privado, fuera_del_repo, revisar_manifiesto, sin_datos  # noqa: E402

BASE = Path.home() / ".qsp-qbo"
TIPOS = {  # monto > 0, monto < 0 → entidad de QBO
    "cxc": ("Invoice", "CreditMemo", "Customer"),
    "cxp": ("Bill", "VendorCredit", "Vendor"),
}
CHICO = Decimal("1.00")       # |saldo| menor que esto: «negativo chico» (redondeos y sobrantes)
ANTIGUO = date(2023, 1, 1)    # documentos anteriores: se resumen aparte
MAX_DOC = 21                  # largo máximo de DocNumber en QBO
ITEM_SALDO = "SALDO INICIAL MIGRACION"
MARCA = re.compile(r"^MIG [0-9a-f]{12} (.+)$")


def error(e):
    """Errores HTTP de QBO sin datos (solo código y campo); los propios del script, con su texto (no llevan datos)."""
    return sin_datos(e) if getattr(e, "status", None) else str(e)


def monto(v):
    try:
        return Decimal(str(v).replace(",", "").strip()).quantize(Decimal("0.01"))
    except (InvalidOperation, AttributeError):
        return None


def fecha(v):
    try:
        return date.fromisoformat(str(v).strip()[:10])
    except ValueError:
        return None


def armar_plan(que, filas, corte):
    pos, neg, _ = TIPOS[que]
    docs, excluidos = [], {"posterior_al_corte": [], "monto_cero": [], "invalido": []}
    for f in filas:
        m, d, sid, num = monto(f.get("monto_pendiente")), fecha(f.get("fecha")), (f.get("sage_id") or "").strip(), \
            (f.get("documento") or "").strip()
        clave = {"fila": str(f.get("fila_origen", "")).strip(), "monto": str(m) if m is not None else None}
        if m is None or d is None or not sid or not clave["fila"]:
            excluidos["invalido"].append(clave)
            continue
        if m == 0:
            excluidos["monto_cero"].append(clave)
            continue
        if d > corte:
            excluidos["posterior_al_corte"].append(clave)
            continue
        problemas = []
        numero = "SI-" + num if num else "SI-F" + clave["fila"]
        if len(numero) > MAX_DOC:
            numero = "SI-" + num[-(MAX_DOC - 3):]
            problemas.append("numero_recortado")
        if not num:
            problemas.append("sin_numero_en_sage")
        if m < 0:
            problemas.append("negativo_chico" if -m < CHICO else "negativo")
        if d < ANTIGUO:
            problemas.append("anterior_a_2023")
        docs.append({"fila": clave["fila"], "sage_id": sid, "documento": num, "fecha": d.isoformat(),
                     "monto": str(m), "original": str(monto(f.get("monto_original")) or ""),
                     "entidad": pos if m > 0 else neg, "numero": numero, "problemas": problemas})
    filas_dup = {d["fila"] for d in docs if [x["fila"] for x in docs].count(d["fila"]) > 1}
    for d in docs:
        if d["fila"] in filas_dup:
            d["problemas"].append("bloqueo_fila_repetida")
    base = json.dumps(docs, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    huella = hashlib.sha256((que + corte.isoformat() + base).encode("utf-8")).hexdigest()[:12]
    for d in docs:
        d["marca"] = f"MIG-SI {huella} {que} {d['fila']}"
    return {"que": que, "corte": corte.isoformat(), "huella": huella, "documentos": docs,
            "excluidos": {k: {"n": len(v), "suma": str(sum((Decimal(x["monto"]) for x in v if x["monto"]),
                                                           Decimal("0")))} for k, v in excluidos.items()}}


def resumen(plan):
    docs = plan["documentos"]
    total = sum((Decimal(d["monto"]) for d in docs), Decimal("0"))
    print(f"Plan {plan['huella']} · {plan['que']} al {plan['corte']} · {len(docs)} documentos · total {total}")
    for ent in sorted({d["entidad"] for d in docs}):
        sel = [Decimal(d["monto"]) for d in docs if d["entidad"] == ent]
        print(f"  {ent:14} {len(sel):5} · {sum(sel, Decimal('0'))}")
    conteo = {}
    for d in docs:
        for p in d["problemas"]:
            n, s = conteo.get(p, (0, Decimal("0")))
            conteo[p] = (n + 1, s + Decimal(d["monto"]))
    for p, (n, s) in sorted(conteo.items()):
        print(f"  {p:26} {n:5} · {s}")
    for k, v in plan["excluidos"].items():
        if v["n"]:
            print(f"  NO se carga · {k:18} {v['n']:5} · {v['suma']}")
    return sum(n for p, (n, _) in conteo.items() if p.startswith("bloqueo"))


def modo_plan(args):
    entrada = fuera_del_repo(args.entrada)
    salida = fuera_del_repo(args.salida or BASE / args.que / "plan.json")
    corte = fecha(args.corte)
    if corte is None:
        print("ERROR: --corte debe ser AAAA-MM-DD.", file=sys.stderr)
        return 2
    with open(entrada, newline="", encoding="utf-8") as fh:
        filas = list(csv.DictReader(fh))
    copia = {f.get("copia_completa_de") for f in filas} - {None, ""}
    if not filas or copia != {args.copia_esperada}:
        print(f"ERROR: el CSV trae la copia {', '.join(sorted(copia)) or 'ninguna'} y se esperaba "
              f"{args.copia_esperada}. No se arma el plan.", file=sys.stderr)
        return 2
    error = revisar_manifiesto(entrada, args.copia_esperada)
    if error:
        print(f"ERROR: {error}. No se arma el plan.", file=sys.stderr)
        return 2
    plan = armar_plan(args.que, filas, corte)
    plan["entrada"] = {"sha256": hashlib.sha256(entrada.read_bytes()).hexdigest(), "filas": len(filas),
                       "copia_completa_de": args.copia_esperada}
    escribir_privado(salida, json.dumps(plan, ensure_ascii=False, indent=1))
    bloqueos = resumen(plan)
    print(f"Guardado en {salida} (600). Bloqueos: {bloqueos}.")
    return 1 if bloqueos else 0


# ---------------------------------------------------------------------------
# Ensayo en el sandbox
# ---------------------------------------------------------------------------
def leer_todo(cfg, realm, qs, cc, ent, filtro=""):
    todos, inicio = [], 1
    while True:
        q = f"select * from {ent} {filtro} startposition {inicio} maxresults 1000"
        lote = qs.api_get(cfg, cc._url(realm, "query", query=q)).get("QueryResponse", {}).get(ent, [])
        todos += lote
        if len(lote) < 1000:
            return todos
        inicio += 1000


def por_marca(registros, campo):
    """sage_id → Id de QBO, según la línea «MIG <huella> <IdSage>» de las notas. Repetidos: None (bloqueo)."""
    mapa = {}
    for r in registros:
        for linea in (r.get(campo) or "").splitlines():
            m = MARCA.match(linea.strip())
            if m:
                sid = m.group(1)
                mapa[sid] = None if sid in mapa and mapa[sid] != r["Id"] else r["Id"]
    return mapa


def cuenta_saldo_inicial(cfg, realm, qs, cc):
    q = "select * from Account where AccountSubType = 'OpeningBalanceEquity'"
    cuentas = qs.api_get(cfg, cc._url(realm, "query", query=q)).get("QueryResponse", {}).get("Account", [])
    if len(cuentas) != 1:
        raise qs.ErrorQBO(f"Se esperaba una sola cuenta de saldo inicial (Opening Balance Equity) y hay {len(cuentas)}.", 2)
    return cuentas[0]["Id"]


def articulo_saldo(cfg, realm, qs, cc, cuenta):
    q = f"select * from Item where Name = '{ITEM_SALDO}' and Active in (true, false)"
    hay = qs.api_get(cfg, cc._url(realm, "query", query=q)).get("QueryResponse", {}).get("Item", [])
    if hay:
        it = hay[0]
        if it.get("Type") != "Service" or it.get("IncomeAccountRef", {}).get("value") != cuenta or not it.get("Active", True):
            raise qs.ErrorQBO(f"El artículo «{ITEM_SALDO}» existe pero no es de servicio, activo y contra la cuenta de saldo inicial.", 2)
        return it["Id"]
    cuerpo = {"Name": ITEM_SALDO, "Type": "Service", "IncomeAccountRef": {"value": cuenta},
              "Description": "Saldo inicial migrado de Sage 50 (contrapartida: saldo inicial)"}
    rid = str(uuid.uuid5(uuid.NAMESPACE_URL, f"qsp-mig/item/{ITEM_SALDO}/{realm}"))
    return cc.api_post(cfg, cc._url(realm, "item", requestid=rid), cuerpo)["Item"]["Id"]


def cuerpo_doc(que, d, contraparte, cuenta, item):
    importe = float(abs(Decimal(d["monto"])))
    desc = f"Saldo inicial migrado de Sage, documento {d['documento'] or '(sin número)'}"
    nota = f"{d['marca']}\nSage {d['documento']} · fecha {d['fecha']} · original {d['original']}"
    cab = {"TxnDate": d["fecha"], "DocNumber": d["numero"], "PrivateNote": nota[:4000]}
    if que == "cxc":
        cab["CustomerRef"] = {"value": contraparte}
        cab["Line"] = [{"Amount": importe, "Description": desc, "DetailType": "SalesItemLineDetail",
                        "SalesItemLineDetail": {"ItemRef": {"value": item}, "Qty": 1, "UnitPrice": importe,
                                                "TaxCodeRef": {"value": "NON"}}}]
    else:
        cab["VendorRef"] = {"value": contraparte}
        cab["Line"] = [{"Amount": importe, "Description": desc, "DetailType": "AccountBasedExpenseLineDetail",
                        "AccountBasedExpenseLineDetail": {"AccountRef": {"value": cuenta}}}]
    return cab


def modo_carga(args):
    import qbo_sandbox as qs  # URL fija del sandbox
    import crear_cuentas as cc

    que, alcance = args.modo.split("-")
    plan = json.loads(fuera_del_repo(args.plan or BASE / que / "plan.json").read_text(encoding="utf-8"))
    if plan.get("que") != que:
        print(f"ERROR: el plan es de {plan.get('que')}, no de {que}.", file=sys.stderr)
        return 2
    huella, docs = plan["huella"], plan["documentos"]
    pos, neg, contra = TIPOS[que]
    if alcance == "muestra":
        if not 1 <= args.n <= 100:
            print("ERROR: --n va de 1 a 100 (es una muestra).", file=sys.stderr)
            return 2
        paso = max(1, len(docs) // args.n)
        docs = docs[::paso][:args.n]
    try:
        cfg = qs.leer_config()
        realm = qs.cargar_tokens(cfg["token_file"])["realm_id"]
        if realm != cfg["realm_esperado"]:
            print("ERROR: los tokens no son de la empresa de pruebas. No se hace nada.", file=sys.stderr)
            return 2
        if alcance == "todos" and realm == qs.SANDBOX_REALM_ID:
            print("ERROR: 'todos' no va en b028 (lo usan otras pruebas). Usa qbo/vacio.sh.", file=sys.stderr)
            return 2
        cuenta = cuenta_saldo_inicial(cfg, realm, qs, cc)
        item = articulo_saldo(cfg, realm, qs, cc, cuenta) if que == "cxc" else None
        contrapartes = por_marca(leer_todo(cfg, realm, qs, cc, contra, "where Active in (true, false)"), "Notes")
        existentes = {}
        for ent in (pos, neg):
            for r in leer_todo(cfg, realm, qs, cc, ent):
                primera = (r.get("PrivateNote") or "").splitlines()[:1]
                if primera and primera[0].startswith(f"MIG-SI {huella} {que} "):
                    existentes.setdefault(primera[0], []).append(r)
    except qs.ErrorQBO as e:
        print("ERROR: " + error(e), file=sys.stderr)
        return getattr(e, "exit_code", 2)

    diario = escribir_privado(BASE / que / f"diario-sandbox-{realm}-{huella}.jsonl", "", "a")
    hechos, ya, malos, errores, sin_contra, p6 = [], 0, 0, 0, [], None
    with open(diario, "a", encoding="utf-8") as dj:
        for i, d in enumerate(docs):
            if i and i % 200 == 0:
                print(f"  ... {i} de {len(docs)}", flush=True)
            if any(p.startswith("bloqueo") for p in d["problemas"]):
                malos += 1
                continue
            previos = existentes.get(d["marca"], [])
            if len(previos) > 1:
                malos += 1
                print(f"  fila {d['fila']}: hay {len(previos)} documentos con la misma marca (duplicado)")
                continue
            if previos:
                ya += 1
                hechos.append((d, previos[0]["Id"]))
                continue
            cid = contrapartes.get(d["sage_id"])
            if not cid:
                sin_contra.append(Decimal(d["monto"]))
                continue
            ent = d["entidad"]
            rid = str(uuid.uuid5(uuid.NAMESPACE_URL, f"qsp-mig-si/{huella}/{que}/{d['fila']}"))
            url = cc._url(realm, ent.lower(), requestid=rid)
            cuerpo = cuerpo_doc(que, d, cid, cuenta, item)
            dj.write(json.dumps({"fila": d["fila"], "requestid": rid, "va": True}) + "\n")
            dj.flush()
            try:
                creado = cc.api_post(cfg, url, cuerpo)[ent]
            except qs.ErrorQBO as e:
                errores += 1
                print(f"  fila {d['fila']} ({ent}): ERROR de la API: {sin_datos(e)}")
                continue
            dj.write(json.dumps({"fila": d["fila"], "requestid": rid, "qbo_id": creado["Id"], "ent": ent}) + "\n")
            dj.flush()
            hechos.append((d, creado["Id"]))
            if p6 is None:
                try:
                    otra = cc.api_post(cfg, url, cuerpo)[ent]
                    p6 = otra["Id"] == creado["Id"]
                    print(f"  P6 idempotencia con requestid: {'OK' if p6 else 'FALLA'} ({ent} {creado['Id']} y {otra['Id']})")
                except qs.ErrorQBO as e:
                    p6 = False
                    print(f"  P6 idempotencia con requestid: FALLA, error de la API: {sin_datos(e)}")
                malos += 0 if p6 else 1
                dj.write(json.dumps({"p6": p6, "fila": d["fila"]}) + "\n")
                dj.flush()

    # Verificación: releer y comparar total y saldo pendiente de cada documento.
    try:
        actuales = {}
        for ent in (pos, neg):
            for r in leer_todo(cfg, realm, qs, cc, ent):
                actuales[(ent, r["Id"])] = r
    except qs.ErrorQBO as e:
        print("ERROR al releer: " + sin_datos(e), file=sys.stderr)
        return 1
    cargado = Decimal("0")
    for d, qid in hechos:
        r = actuales.get((d["entidad"], qid))
        esperado = abs(Decimal(d["monto"]))
        if r is None:
            malos += 1
            print(f"  fila {d['fila']}: {d['entidad']} {qid} no aparece al releer")
            continue
        total = Decimal(str(r.get("TotalAmt", "0"))).quantize(Decimal("0.01"))
        saldo = r.get("Balance")
        if total != esperado or (saldo is not None and Decimal(str(saldo)).quantize(Decimal("0.01")) != esperado):
            malos += 1
            print(f"  fila {d['fila']}: {d['entidad']} {qid} quedó con total {total} y saldo {saldo} (esperado {esperado})")
            continue
        cargado += Decimal(d["monto"])
    plan_total = sum((Decimal(d["monto"]) for d in docs), Decimal("0"))
    if sin_contra:
        print(f"  Sin {contra} con marca MIG para su Id de Sage: {len(sin_contra)} documentos · "
              f"{sum(sin_contra, Decimal('0'))} (no se cargan)")
    print(f"Sandbox · {que} · plan {huella} · documentos {len(docs)} · creados {len(hechos) - ya} · ya estaban {ya} · "
          f"con problema {malos} · errores de la API {errores} · sin {contra} {len(sin_contra)}")
    print(f"  Total del plan {plan_total} · cargado y verificado {cargado} · diferencia {plan_total - cargado}. Diario: {diario}")
    return 0 if not (malos or errores or sin_contra) else 1


def main():
    p = argparse.ArgumentParser(description="Saldos iniciales de CxC y CxP por documento (ensayo en sandbox)")
    sub = p.add_subparsers(dest="modo", required=True)
    a = sub.add_parser("plan")
    a.add_argument("--que", required=True, choices=sorted(TIPOS))
    a.add_argument("--entrada", required=True)
    a.add_argument("--salida")
    a.add_argument("--copia-esperada", required=True)
    a.add_argument("--corte", required=True, help="AAAA-MM-DD; lo posterior no se carga")
    for m in ("cxc-muestra", "cxc-todos", "cxp-muestra", "cxp-todos"):
        b = sub.add_parser(m)
        b.add_argument("--plan")
        b.add_argument("--n", type=int, default=20)
    args = p.parse_args()
    return modo_plan(args) if args.modo == "plan" else modo_carga(args)


if __name__ == "__main__":
    sys.exit(main())
