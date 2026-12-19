#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
diciembre.py · Movimientos de Sage del 1 al 17 dic 2026 sobre los saldos del 30 nov (ENSAYO, sandbox 897a)

Criterio del ensayo (18 dic 2026, Isaac: «probar todo en el sandbox desde ya, tabla por tabla»). La carga
oficial sigue siendo solo saldos salvo que Isaac decida otra cosa.

    python3 qbo/diciembre.py plan --entrada ARRANQUE.csv --copia-esperada AAAA-MM-DD
        Sin red. De scripts/diciembre_arranque.sql arma, en este orden:
          FA factura (8) → Invoice          NC nota de crédito (9) → CreditMemo
          FP compra (11) → Bill             CP crédito de proveedor (12) → VendorCredit
          RT retención de ITBMS de un cobro → CreditMemo «RT-…» (para que el cobro cuadre)
          CO cobro (3) → Payment aplicado a facturas y notas (de diciembre o saldos SI- del 30 nov)
          AN nota enlazada a su factura en Sage → Payment de 0 que las cruza
          PG pago (5) a compras → BillPayment     GA resto del pago (gastos) → Purchase
          AS asiento general (1) → JournalEntry
        ITBMS (fila tipo 5 o cuenta 23100 en ventas): línea con el artículo de servicio «ITBMS 7% (ensayo)»
        contra la cuenta 23100, para que facturas y saldos queden como en Sage (en la real lo hará el
        código de impuesto). Otras líneas sin artículo en ventas: artículo «MIG CTA <cuenta>».
        Imprime solo conteos y sumas.

    python3 qbo/diciembre.py muestra | todos   [--plan PLAN.json]
        Solo sandbox 897a. muestra = solo lo del 1 de diciembre. Cliente y proveedor por su marca MIG,
        artículo por nombre, cuenta por número. Documento con marca «MIG-DI <huella> <clase> <IdSage>» en
        PrivateNote y requestid; ante una respuesta dudosa se busca por marca antes de seguir. Relee cada
        documento y al final compara el saldo de cada cliente y proveedor en QBO con el de Sage.

Exit codes: 0 = OK · 1 = bloqueos, diferencias o errores de la API · 2 = error de uso o de entorno.
"""

import argparse
import csv
import hashlib
import json
import sys
import uuid
from decimal import Decimal, InvalidOperation
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from clientes import escribir_privado, fuera_del_repo, revisar_manifiesto  # noqa: E402
from saldos import error, leer_todo, por_marca, publicar  # noqa: E402

CARPETA = Path.home() / ".qsp-qbo" / "diciembre"
C2 = Decimal("0.01")
ITBMS = "23100"
CXC, CXP = "11000", "20000"
ITEM_ITBMS = "ITBMS 7% (ensayo)"
MAX_DOC = 21
ENT = {"FA": "Invoice", "NC": "CreditMemo", "RT": "CreditMemo", "FP": "Bill", "CP": "VendorCredit",
       "CO": "Payment", "AN": "Payment", "PG": "BillPayment", "GA": "Purchase", "AS": "JournalEntry"}
ORDEN = ["FA", "NC", "FP", "CP", "RT", "CO", "AN", "PG", "GA", "AS"]  # orden del plan (entra en la huella)
# Orden de CARGA: compras antes que ventas, para que la mercancía entre antes de facturarla (Gemini, 19 dic).
# Se aplica al cargar y no en el plan, para no cambiar la huella de lo ya cargado.
CARGA = ["FP", "CP", "PG", "FA", "NC", "RT", "CO", "AN", "GA", "AS"]


def dec(v):
    try:
        return Decimal(str(v).replace(",", "").strip())
    except (InvalidOperation, AttributeError):
        return None


def linea_venta(f, s):
    """Línea de factura (s = -1) o nota (s = +1) de Sage → dict del plan. None si no aporta nada."""
    imp = (s * dec(f["importe"])).quantize(C2)
    if f["tipo_fila"] == "5" or (not f["articulo"] and f["cuenta"] == ITBMS):
        return {"cuenta": ITBMS, "importe": str(imp), "descripcion": "ITBMS"} if imp else None
    if not f["articulo"]:
        if not imp:
            return None
        return {"cuenta": f["cuenta"], "importe": str(imp), "descripcion": (f["descripcion"] or "").strip()[:4000]}
    cant = dec(f["cantidad"]) * (1 if s < 0 else -1)
    precio = dec(f["precio"])
    if not cant:
        cant, precio = Decimal(1), imp
    elif (cant * precio).quantize(C2) != imp:
        precio = (imp / cant).quantize(Decimal("0.00001"))
    return {"articulo": f["articulo"], "cantidad": str(cant), "precio": str(precio), "importe": str(imp),
            "descripcion": (f["descripcion"] or "").strip()[:4000]}


def linea_compra(f, s):
    """Línea de compra (s = +1) o crédito de proveedor (s = -1)."""
    imp = (s * dec(f["importe"])).quantize(C2)
    if not f["articulo"]:
        return {"cuenta": f["cuenta"], "importe": str(imp), "descripcion": (f["descripcion"] or "").strip()[:4000]} if imp else None
    cant, precio = dec(f["cantidad"]) * s, dec(f["precio"])
    if not cant:
        cant, precio = Decimal(1), imp
    elif (cant * precio).quantize(C2) != imp:
        precio = (imp / cant).quantize(Decimal("0.00001"))
    return {"articulo": f["articulo"], "cantidad": str(cant), "precio": str(precio), "importe": str(imp),
            "descripcion": (f["descripcion"] or "").strip()[:4000]}


def destino(f):
    """A qué documento apunta un enlace: de diciembre (por IdSage) o saldo SI- (contraparte + número)."""
    if (f["enlace_fecha"] or "") >= "2026-12-01":
        return {"dic": f["enlace"], "ex": f["enlace_ex"]}
    return {"si": [f["enlace_contraparte"], (f["enlace_ref"] or "").strip()], "ex": f["enlace_ex"]}


def armar_plan(filas):
    docs, saldos = {}, {"C": {}, "P": {}}
    for f in filas:
        if f["ex"] in ("SC", "SP"):
            saldos[f["ex"][1]][f["contraparte_id"]] = str(dec(f["importe"]).quantize(C2))
            continue
        d = docs.setdefault(f["sage_doc"], {"ex": f["ex"], "sage_doc": f["sage_doc"], "fecha": f["fecha"],
                                            "ref": (f["referencia"] or "").strip(), "cv": f["contraparte_id"],
                                            "cab": None, "filas": []})
        if f["fila"] == "0":
            d["cab"] = f
        else:
            d["filas"].append(f)
    ops, cm_en_cobro = [], set()
    for d in docs.values():
        if d["ex"] == "3":
            cm_en_cobro |= {f["enlace"] for f in d["filas"] if f["enlace_ex"] == "9"}
    for d in sorted(docs.values(), key=lambda x: (x["fecha"], int(x["sage_doc"]))):
        ex, filas, cab, prob = d["ex"], d["filas"], d["cab"], []
        base = {"sage_doc": d["sage_doc"], "fecha": d["fecha"], "ref": d["ref"], "cv": d["cv"]}
        if cab is None:
            prob.append("bloqueo_sin_cabecera")
        if ex in ("8", "9"):
            s = -1 if ex == "8" else 1
            lineas = [x for x in (linea_venta(f, s) for f in filas) if x]
            if any(x.get("cuenta") == CXC for x in lineas):
                prob.append("bloqueo_linea_a_cxc")
            total = sum((Decimal(x["importe"]) for x in lineas), Decimal(0))
            if cab and total != (-s * dec(cab["importe"])).quantize(C2):
                prob.append("bloqueo_total_no_cuadra")
            ops.append(dict(base, clase="FA" if ex == "8" else "NC", lineas=lineas, total=str(total), problemas=prob))
            if ex == "9" and d["sage_doc"] not in cm_en_cobro:
                facs = {}
                for f in filas:
                    if f["enlace_ex"] == "8":
                        facs.setdefault(f["enlace"], f)
                if len(facs) == 1:
                    f = next(iter(facs.values()))
                    ops.append(dict(base, clase="AN", total="0", problemas=[],
                                    aplica=[dict(destino(f), importe=str(total)),
                                            {"dic": d["sage_doc"], "ex": "9", "importe": str(total)}]))
        elif ex in ("11", "12"):
            s = 1 if ex == "11" else -1
            lineas = [x for x in (linea_compra(f, s) for f in filas) if x]
            if any(x.get("cuenta") in (CXP, CXC) for x in lineas):
                prob.append("bloqueo_linea_a_cxc_o_cxp")
            total = sum((Decimal(x["importe"]) for x in lineas), Decimal(0))
            if cab and total != (s * -dec(cab["importe"])).quantize(C2):
                prob.append("bloqueo_total_no_cuadra")
            ops.append(dict(base, clase="FP" if ex == "11" else "CP", lineas=lineas, total=str(total), problemas=prob))
        elif ex == "3":
            aplica, ret = [], Decimal(0)
            for f in filas:
                imp = dec(f["importe"]).quantize(C2)
                if not imp:
                    continue
                if f["enlace_ex"] in ("8", "9"):
                    aplica.append(dict(destino(f), importe=str(abs(imp))))
                elif f["cuenta"] == ITBMS:
                    ret += imp
                else:
                    prob.append("bloqueo_cobro_con_linea_sin_factura")
            total = dec(cab["importe"]).quantize(C2) if cab else Decimal(0)
            if ret:
                ops.append(dict(base, clase="RT", total=str(ret), problemas=list(prob),
                                lineas=[{"cuenta": ITBMS, "importe": str(ret), "descripcion": "ITBMS retenido"}]))
                aplica.append({"dic": "RT" + d["sage_doc"], "ex": "RT", "importe": str(ret)})
            neto = sum((Decimal(a["importe"]) * (-1 if a["ex"] in ("9", "RT") else 1) for a in aplica), Decimal(0))
            if neto != total:
                prob.append("bloqueo_total_no_cuadra")
            ops.append(dict(base, clase="CO", cuenta=cab["cuenta"] if cab else None, total=str(total),
                            aplica=aplica, problemas=prob))
        elif ex == "5":
            aplica, gastos = [], []
            for f in filas:
                imp = dec(f["importe"]).quantize(C2)
                if not imp:
                    continue
                if f["enlace_ex"] in ("11", "12"):
                    aplica.append(dict(destino(f), importe=str(abs(imp))))
                else:
                    gastos.append({"cuenta": f["cuenta"], "importe": str(imp),
                                   "descripcion": (f["descripcion"] or "").strip()[:4000]})
            total = -dec(cab["importe"]).quantize(C2) if cab else Decimal(0)
            pg = sum((Decimal(a["importe"]) * (-1 if a["ex"] == "12" else 1) for a in aplica), Decimal(0))
            ga = sum((Decimal(g["importe"]) for g in gastos), Decimal(0))
            if pg + ga != total:
                prob.append("bloqueo_total_no_cuadra")
            if aplica:
                ops.append(dict(base, clase="PG", cuenta=cab["cuenta"] if cab else None, total=str(pg),
                                aplica=aplica, problemas=list(prob)))
            if gastos:
                if any(g["cuenta"] in (CXC, CXP) for g in gastos):
                    prob.append("bloqueo_linea_a_cxc_o_cxp")
                ops.append(dict(base, clase="GA", cuenta=cab["cuenta"] if cab else None, total=str(ga),
                                lineas=gastos, problemas=prob))
        elif ex == "1":
            lineas = [{"cuenta": f["cuenta"], "importe": str(dec(f["importe"]).quantize(C2)),
                       "descripcion": (f["descripcion"] or "").strip()[:4000]}
                      for f in ([cab] if cab else []) + filas if dec(f["importe"])]
            if any(x["cuenta"] in (CXC, CXP) for x in lineas):
                prob.append("bloqueo_linea_a_cxc_o_cxp")
            if sum((Decimal(x["importe"]) for x in lineas), Decimal(0)) != 0:
                prob.append("bloqueo_asiento_descuadrado")
            ops.append(dict(base, clase="AS", lineas=lineas,
                            total=str(sum((Decimal(x["importe"]) for x in lineas if Decimal(x["importe"]) > 0), Decimal(0))),
                            problemas=prob))
    # Números: el de Sage; repetidos dentro de la clase (por proveedor en compras) llevan «-IdSage».
    for op in ops:
        pref = {"RT": "RT-", "AN": "AN-", "GA": "", "PG": ""}.get(op["clase"], "")
        op["numero"] = (pref + (op["ref"] or "S" + op["sage_doc"]))[:MAX_DOC]
    vistos = {}
    for op in ops:
        k = (op["clase"], op["cv"] if op["clase"] in ("FP", "CP") else "", op["numero"].casefold())
        vistos[k] = vistos.get(k, 0) + 1
    for op in ops:
        k = (op["clase"], op["cv"] if op["clase"] in ("FP", "CP") else "", op["numero"].casefold())
        if vistos[k] > 1:
            suf = "-" + op["sage_doc"]
            op["numero"] = op["numero"][:MAX_DOC - len(suf)] + suf
    ops.sort(key=lambda o: (ORDEN.index(o["clase"]), o["fecha"], int(o["sage_doc"])))
    cuerpo_plan = json.dumps([ops, saldos], ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    huella = hashlib.sha256(cuerpo_plan.encode("utf-8")).hexdigest()[:12]
    for op in ops:
        op["marca"] = f"MIG-DI {huella} {op['clase']} {op['sage_doc']}"
    return {"huella": huella, "operaciones": ops, "saldos_sage": saldos}


def modo_plan(args):
    entrada = fuera_del_repo(args.entrada)
    salida = fuera_del_repo(args.salida or CARPETA / "plan.json")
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
    plan = armar_plan(filas)
    escribir_privado(salida, json.dumps(plan, ensure_ascii=False, indent=1))
    ops = plan["operaciones"]
    print(f"Plan {plan['huella']} · {len(filas)} filas del CSV · {len(ops)} documentos de QBO")
    for c in ORDEN:
        sel = [o for o in ops if o["clase"] == c]
        if sel:
            print(f"  {c} {ENT[c]:13} {len(sel):5} · total {sum((Decimal(o['total']) for o in sel), Decimal(0))}")
    conteo = {}
    for o in ops:
        for p in o["problemas"]:
            conteo[p] = conteo.get(p, 0) + 1
    for p, n in sorted(conteo.items()):
        print(f"  {p:34} {n}")
    for q, nom in (("C", "clientes"), ("P", "proveedores")):
        v = plan["saldos_sage"][q]
        print(f"  Saldo en Sage hoy, {nom}: {len(v)} con saldo · {sum((Decimal(x) for x in v.values()), Decimal(0))}")
    print(f"Guardado en {salida} (600). Documentos con bloqueo: {sum(1 for o in ops if any(p.startswith('bloqueo') for p in o['problemas']))}.")
    return 0


# ---------------------------------------------------------------------------
# Carga en el sandbox
# ---------------------------------------------------------------------------
class Contexto:
    def __init__(self, cfg, realm, qs, cc):
        self.cfg, self.realm, self.qs, self.cc = cfg, realm, qs, cc

    def get(self, q):
        return self.qs.api_get(self.cfg, self.cc._url(self.realm, "query", query=q)).get("QueryResponse", {})

    def post(self, ent, cuerpo, rid):
        return publicar(self.cfg, self.cc._url(self.realm, ent.lower(), requestid=rid), cuerpo, self.qs, self.cc)


def articulo_servicio(cx, nombre, cuenta_id, items):
    """Artículo de servicio (no gravable) contra una cuenta; se busca por nombre antes y después de crear."""
    k = nombre.casefold()
    if k in items:
        return items[k]["Id"]
    rid = str(uuid.uuid5(uuid.NAMESPACE_URL, f"qsp-mig-di/item/{nombre}/{cx.realm}"))
    try:
        cx.post("Item", {"Name": nombre, "Type": "Service", "IncomeAccountRef": {"value": cuenta_id},
                         "Taxable": False, "Description": "Ensayo de migración: línea de Sage sin artículo"}, rid)
    except cx.qs.ErrorQBO as e:
        print(f"  Artículo «{nombre}»: respuesta de error ({error(e)}); se busca por nombre")
    hay = cx.get(f"select * from Item where Name = '{nombre}'").get("Item", [])
    if len(hay) != 1:
        raise cx.qs.ErrorQBO(f"El artículo «{nombre}» no quedó único ({len(hay)}).", 1)
    items[k] = hay[0]
    return hay[0]["Id"]


def notas(op):
    return f"{op['marca']}\nSage {op['ref'] or '(sin número)'} · {op['fecha']}"


def cuerpo_doc(op, r):
    """r: resolutor con .cuenta(num), .item(nombre), .item_cta(num), .cv, .doc(destino) y .pago(num)."""
    c = op["clase"]
    if c in ("FA", "NC", "RT"):
        lineas = []
        for x in op["lineas"]:
            if x.get("articulo"):
                det = {"ItemRef": {"value": r.item(x["articulo"])}, "Qty": float(x["cantidad"]),
                       "UnitPrice": float(x["precio"])}
            else:
                det = {"ItemRef": {"value": r.item_cta(x["cuenta"])}, "Qty": 1, "UnitPrice": float(x["importe"])}
            det["TaxCodeRef"] = {"value": "NON"}
            lineas.append({"DetailType": "SalesItemLineDetail", "Amount": float(x["importe"]),
                           "Description": x["descripcion"], "SalesItemLineDetail": det})
        return {"TxnDate": op["fecha"], "DocNumber": op["numero"], "PrivateNote": notas(op),
                "CustomerRef": {"value": r.cv}, "Line": lineas}
    if c in ("FP", "CP", "GA"):
        lineas = []
        for x in op["lineas"]:
            if x.get("articulo"):
                lineas.append({"DetailType": "ItemBasedExpenseLineDetail", "Amount": float(x["importe"]),
                               "Description": x["descripcion"],
                               "ItemBasedExpenseLineDetail": {"ItemRef": {"value": r.item(x["articulo"])},
                                                              "Qty": float(x["cantidad"]), "UnitPrice": float(x["precio"])}})
            else:
                lineas.append({"DetailType": "AccountBasedExpenseLineDetail", "Amount": float(x["importe"]),
                               "Description": x["descripcion"],
                               "AccountBasedExpenseLineDetail": {"AccountRef": {"value": r.cuenta(x["cuenta"])}}})
        cab = {"TxnDate": op["fecha"], "DocNumber": op["numero"], "PrivateNote": notas(op), "Line": lineas}
        if c == "GA":
            cuenta, tipo = r.pago(op["cuenta"])
            cab.update({"AccountRef": {"value": cuenta}, "PaymentType": "CreditCard" if tipo == "Credit Card" else "Check"})
            if r.cv:
                cab["EntityRef"] = {"value": r.cv, "type": "Vendor"}
        else:
            cab["VendorRef"] = {"value": r.cv}
        return cab
    if c in ("CO", "AN"):
        lineas = [{"Amount": float(a["importe"]), "LinkedTxn": [{"TxnId": r.doc(a), "TxnType":
                   "Invoice" if a["ex"] == "8" else "CreditMemo"}]} for a in op["aplica"]]
        cab = {"TxnDate": op["fecha"], "PrivateNote": notas(op), "CustomerRef": {"value": r.cv},
               "TotalAmt": float(op["total"]), "Line": lineas}
        if c == "CO":
            cab["PaymentRefNum"] = op["numero"]
            cab["DepositToAccountRef"] = {"value": r.pago(op["cuenta"])[0]}
        return cab
    if c == "PG":
        cuenta, tipo = r.pago(op["cuenta"])
        lineas = [{"Amount": float(a["importe"]), "LinkedTxn": [{"TxnId": r.doc(a), "TxnType":
                   "Bill" if a["ex"] == "11" else "VendorCredit"}]} for a in op["aplica"]]
        cab = {"TxnDate": op["fecha"], "DocNumber": op["numero"], "PrivateNote": notas(op),
               "VendorRef": {"value": r.cv}, "TotalAmt": float(op["total"]), "Line": lineas}
        if tipo == "Credit Card":
            cab.update({"PayType": "CreditCard", "CreditCardPayment": {"CCAccountRef": {"value": cuenta}}})
        else:
            cab.update({"PayType": "Check", "CheckPayment": {"BankAccountRef": {"value": cuenta}}})
        return cab
    if c == "AS":
        return {"TxnDate": op["fecha"], "DocNumber": op["numero"], "PrivateNote": notas(op), "Line": [
            {"Amount": float(abs(Decimal(x["importe"]))), "Description": x["descripcion"],
             "DetailType": "JournalEntryLineDetail",
             "JournalEntryLineDetail": {"PostingType": "Debit" if Decimal(x["importe"]) > 0 else "Credit",
                                        "AccountRef": {"value": r.cuenta(x["cuenta"])}}} for x in op["lineas"]]}
    raise ValueError(c)


class Falta(Exception):
    pass


def modo_carga(args):
    import qbo_sandbox as qs  # URL fija del sandbox
    import crear_cuentas as cc

    plan = json.loads(fuera_del_repo(args.plan or CARPETA / "plan.json").read_text(encoding="utf-8"))
    huella, ops = plan["huella"], plan["operaciones"]
    if args.modo == "muestra":
        ops = [o for o in ops if o["fecha"] == "2026-12-01"]
    try:
        cfg = qs.leer_config()
        realm = qs.cargar_tokens(cfg["token_file"])["realm_id"]
        if realm != cfg["realm_esperado"] or realm == qs.SANDBOX_REALM_ID:
            print("ERROR: solo en el sandbox vacío (897a). No se hace nada.", file=sys.stderr)
            return 2
        cx = Contexto(cfg, realm, qs, cc)
        clientes_qbo = leer_todo(cfg, realm, qs, cc, "Customer", "where Active in (true, false)")
        proveedores_qbo = leer_todo(cfg, realm, qs, cc, "Vendor", "where Active in (true, false)")
        clientes = por_marca(clientes_qbo, "Notes")
        proveedores = por_marca(proveedores_qbo, "AcctNum")
        items = {}
        for it in leer_todo(cfg, realm, qs, cc, "Item", "where Active in (true, false)"):
            items.setdefault(it["Name"].casefold(), []).append(it)
        repetidos = {k for k, v in items.items() if len(v) > 1}
        items = {k: v[0] for k, v in items.items() if len(v) == 1}
        cuentas = {}
        for a in cc.cuentas_actuales(cfg, realm):
            if a.get("AcctNum"):
                cuentas.setdefault(a["AcctNum"], []).append(a)
        # Documentos ya en QBO: los de este plan por marca y los saldos SI- del 30 nov por (contraparte, número).
        hechos, ajenos, si = {}, 0, {}
        for ent in sorted(set(ENT.values())):
            for doc in leer_todo(cfg, realm, qs, cc, ent):
                nota = (doc.get("PrivateNote") or "").splitlines()
                primera = nota[0] if nota else ""
                if primera.startswith(f"MIG-DI {huella} "):
                    hechos.setdefault(primera, []).append(doc)
                elif primera.startswith("MIG-DI "):
                    ajenos += 1
                elif primera.startswith("MIG-SI ") and len(nota) > 1 and nota[1].startswith("Sage "):
                    numero = nota[1][5:].split(" · ")[0].strip()
                    quien = (doc.get("CustomerRef") or doc.get("VendorRef") or {}).get("value")
                    si.setdefault((ent, quien, numero), []).append(doc["Id"])
        if ajenos:
            print(f"ERROR: hay {ajenos} documentos de diciembre de OTRO plan en esta empresa. No se carga encima.",
                  file=sys.stderr)
            return 2
        id_item_itbms = None
    except qs.ErrorQBO as e:
        print("ERROR: " + error(e), file=sys.stderr)
        return getattr(e, "exit_code", 2)

    por_sage = {}  # (clase, IdSage) → Id de QBO de lo ya hecho
    for marca, docs in hechos.items():
        _, _, clase, sid = marca.split(" ", 3)
        if len(docs) == 1:
            por_sage[(clase, sid)] = docs[0]["Id"]

    class Resolutor:
        def __init__(self, op):
            self.op = op
            ventas = op["clase"] in ("FA", "NC", "RT", "CO", "AN")
            self.cv = None
            if op["cv"]:
                self.cv = (clientes if ventas else proveedores).get(op["cv"])
                if not self.cv:
                    raise Falta("sin_cliente_o_proveedor_con_marca")
            elif op["clase"] not in ("GA", "AS"):
                raise Falta("sin_cliente_o_proveedor_en_sage")

        def cuenta(self, num):
            hay = cuentas.get(num or "", [])
            if len(hay) != 1:
                raise Falta(f"cuenta_{num}_no_unica_en_qbo")
            return hay[0]["Id"]

        def pago(self, num):
            hay = cuentas.get(num or "", [])
            if len(hay) != 1:
                raise Falta(f"cuenta_{num}_no_unica_en_qbo")
            return hay[0]["Id"], hay[0].get("AccountType")

        def item(self, nombre):
            k = nombre.casefold()
            if k in repetidos:
                raise Falta("articulo_repetido_en_qbo")
            if k not in items:
                raise Falta("articulo_no_esta_en_qbo")
            return items[k]["Id"]

        def item_cta(self, num):
            nonlocal id_item_itbms
            if num == ITBMS:
                if id_item_itbms is None:
                    id_item_itbms = articulo_servicio(cx, ITEM_ITBMS, self.cuenta(ITBMS), items)
                return id_item_itbms
            return articulo_servicio(cx, f"MIG CTA {num}", self.cuenta(num), items)

        def doc(self, a):
            if "dic" in a:
                clase = {"8": "FA", "9": "NC", "11": "FP", "12": "CP", "RT": "RT"}[a["ex"]]
                sid = a["dic"][2:] if a["ex"] == "RT" else a["dic"]
                qid = por_sage.get((clase, sid))
                if not qid:
                    raise Falta("documento_enlazado_no_cargado")
                return qid
            quien, numero = a["si"]
            ent = {"8": "Invoice", "9": "CreditMemo", "11": "Bill", "12": "VendorCredit"}[a["ex"]]
            qcv = (clientes if a["ex"] in ("8", "9") else proveedores).get(quien)
            hay = si.get((ent, qcv, numero), [])
            if len(hay) != 1:
                raise Falta("saldo_si_enlazado_no_hallado" if not hay else "saldo_si_enlazado_repetido")
            return hay[0]

    diario = escribir_privado(CARPETA / f"diario-sandbox-{realm}-{huella}.jsonl", "", "a")
    creados, ya, errores, malos, faltas = [], 0, 0, 0, {}
    with open(diario, "a", encoding="utf-8") as dj:
        for i, op in enumerate(sorted(ops, key=lambda o: (CARGA.index(o["clase"]), o["fecha"], int(o["sage_doc"])))):
            if i and i % 200 == 0:
                print(f"  ... {i} de {len(ops)}", flush=True)
            clave = (op["clase"], op["sage_doc"])
            # Los asientos generales de Sage no tienen fila 0 (todas sus filas son líneas): su «sin cabecera» no
            # bloquea. Se corrige aquí y no en el plan para no cambiar la huella de lo ya cargado (caef20683e05).
            bloq = [p for p in op["problemas"] if p.startswith("bloqueo")
                    and not (op["clase"] == "AS" and p == "bloqueo_sin_cabecera")]
            if bloq:
                k = "bloqueo: " + ", ".join(bloq)
                faltas[k] = faltas.get(k, 0) + 1
                continue
            previos = hechos.get(op["marca"], [])
            if len(previos) > 1:
                malos += 1
                print(f"  {op['clase']} {op['sage_doc']}: {len(previos)} documentos con la misma marca (duplicado)")
                continue
            if previos:
                ya += 1
                creados.append((op, previos[0]["Id"]))
                continue
            ent = ENT[op["clase"]]
            try:
                cuerpo = cuerpo_doc(op, Resolutor(op))
            except Falta as e:
                faltas[str(e)] = faltas.get(str(e), 0) + 1
                continue
            except qs.ErrorQBO as e:
                errores += 1
                print(f"  {op['clase']} {op['sage_doc']}: ERROR al preparar: {error(e)}")
                continue
            rid = str(uuid.uuid5(uuid.NAMESPACE_URL, f"qsp-mig-di/{huella}/{op['clase']}/{op['sage_doc']}"))
            dj.write(json.dumps({"op": op["clase"], "doc": op["sage_doc"], "requestid": rid, "va": True}) + "\n")
            dj.flush()
            hecho = None
            try:
                hecho = cx.post(ent, cuerpo, rid).get(ent)
            except qs.ErrorQBO as e:
                print(f"  {op['clase']} {op['sage_doc']}: respuesta de error ({error(e)}); se busca por marca")
            if not hecho or "Id" not in hecho:
                try:
                    hay = [x for x in leer_todo(cfg, realm, qs, cc, ent, f"where TxnDate = '{op['fecha']}'")
                           if ((x.get("PrivateNote") or "").splitlines() or [""])[0] == op["marca"]]
                except qs.ErrorQBO as e:
                    hay = None
                    print(f"  {op['clase']} {op['sage_doc']}: no se pudo buscar ({error(e)})")
                if not hay or len(hay) != 1:
                    errores += 1
                    print(f"  {op['clase']} {op['sage_doc']}: no quedó creado (o quedó repetido: {len(hay or [])})")
                    continue
                hecho = hay[0]
            dj.write(json.dumps({"op": op["clase"], "doc": op["sage_doc"], "qbo_id": hecho["Id"]}) + "\n")
            dj.flush()
            por_sage[clave] = hecho["Id"]
            creados.append((op, hecho["Id"]))

    # Verificación: cada documento por su total; luego el saldo de cada cliente y proveedor contra Sage.
    try:
        actuales = {}
        for ent in sorted(set(ENT.values())):
            for doc in leer_todo(cfg, realm, qs, cc, ent):
                actuales[(ent, doc["Id"])] = doc
        clientes_qbo = leer_todo(cfg, realm, qs, cc, "Customer", "where Active in (true, false)")
        proveedores_qbo = leer_todo(cfg, realm, qs, cc, "Vendor", "where Active in (true, false)")
    except qs.ErrorQBO as e:
        print("ERROR al releer: " + error(e), file=sys.stderr)
        return 1
    marcas_rep = {}
    for (ent, _), doc in actuales.items():
        primera = ((doc.get("PrivateNote") or "").splitlines() or [""])[0]
        if primera.startswith(f"MIG-DI {huella} "):
            marcas_rep[primera] = marcas_rep.get(primera, 0) + 1
    dup = sum(1 for n in marcas_rep.values() if n > 1)
    if dup:
        malos += dup
        print(f"  Marcas repetidas en QBO (duplicados): {dup}")
    sumas = {}
    for op, qid in creados:
        doc = actuales.get((ENT[op["clase"]], qid))
        if doc is None:
            malos += 1
            print(f"  {op['clase']} {op['sage_doc']}: {qid} no aparece al releer")
            continue
        total = Decimal(str(doc.get("TotalAmt", "0"))).quantize(C2)
        if op["clase"] == "AS":  # JournalEntry.TotalAmt siempre es 0 en la API (doc de Intuit): se suman los débitos
            total = sum((Decimal(str(x.get("Amount", 0))) for x in doc.get("Line", [])
                         if (x.get("JournalEntryLineDetail") or {}).get("PostingType") == "Debit"), Decimal(0)).quantize(C2)
        if total != Decimal(op["total"]).quantize(C2):
            malos += 1
            print(f"  {op['clase']} {op['sage_doc']}: QBO {qid} quedó con total {total} (esperado {op['total']})")
            continue
        sumas[op["clase"]] = sumas.get(op["clase"], Decimal(0)) + total
    print(f"Sandbox · diciembre · plan {huella} · lote {len(ops)} · creados {len(creados) - ya} · ya estaban {ya} · "
          f"con problema {malos} · errores de la API {errores} · no cargados {sum(faltas.values())}")
    for c in ORDEN:
        plan_c = sum((Decimal(o["total"]) for o in ops if o["clase"] == c), Decimal(0))
        n = sum(1 for o in ops if o["clase"] == c)
        if n:
            print(f"  {c} {ENT[c]:13} {n:5} · plan {plan_c} · cargado y verificado {sumas.get(c, Decimal(0))}")
    for k, n in sorted(faltas.items()):
        print(f"  no cargado · {k:40} {n}")
    if args.modo == "todos":
        for q, lista, campo, nom in (("C", clientes_qbo, "Notes", "clientes"), ("P", proveedores_qbo, "AcctNum", "proveedores")):
            sage = {k: Decimal(v) for k, v in plan["saldos_sage"][q].items()}
            marca = por_marca(lista, campo)
            por_id = {r["Id"]: r for r in lista}
            iguales, distintos, dif, sin_qbo, monto_sin = 0, 0, Decimal(0), 0, Decimal(0)
            for sid in set(sage) | {s for s in marca if marca[s]}:
                qid = marca.get(sid)
                if not qid:
                    sin_qbo += 1
                    monto_sin += sage.get(sid, Decimal(0))
                    continue
                bal = Decimal(str(por_id[qid].get("Balance", 0))).quantize(C2)
                if bal == sage.get(sid, Decimal(0)):
                    iguales += 1
                else:
                    distintos += 1
                    dif += bal - sage.get(sid, Decimal(0))
            print(f"  Saldos {nom} QBO vs Sage hoy: iguales {iguales} · distintos {distintos} (QBO − Sage {dif}) · "
                  f"con saldo en Sage y sin marca en QBO {sin_qbo} ({monto_sin}) · total Sage "
                  f"{sum(sage.values(), Decimal(0))}")
    print(f"  Diario: {diario}")
    return 0 if not (malos or errores or faltas) else 1  # lo que quedó fuera también hace fallar la carga


def main():
    p = argparse.ArgumentParser(description="Movimientos del 1 al 17 dic sobre los saldos del 30 nov (ensayo en sandbox)")
    sub = p.add_subparsers(dest="modo", required=True)
    a = sub.add_parser("plan")
    a.add_argument("--entrada", required=True)
    a.add_argument("--salida")
    a.add_argument("--copia-esperada", required=True)
    for m in ("muestra", "todos"):
        b = sub.add_parser(m)
        b.add_argument("--plan")
    args = p.parse_args()
    return modo_plan(args) if args.modo == "plan" else modo_carga(args)


if __name__ == "__main__":
    sys.exit(main())
