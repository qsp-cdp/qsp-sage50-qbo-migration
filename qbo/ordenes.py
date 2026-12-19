#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ordenes.py · Órdenes de compra y de venta abiertas y cotizaciones vigentes de Sage (ENSAYO, sandbox 897a)

Criterio del ensayo (18 dic 2026, Isaac: «probar todo en el sandbox desde ya, tabla por tabla»). La carga
oficial sigue siendo solo saldos salvo que Isaac decida otra cosa.

    python3 qbo/ordenes.py plan --entrada ARRANQUE.csv --copia-esperada AAAA-MM-DD
        Sin red. Agrupa por documento las líneas de scripts/ordenes_arranque.sql:
          OC (orden de compra, diario 10)  → PurchaseOrder, solo lo pendiente (cantidad − recibido)
          OV (orden de venta, diario 11)   → Estimate «OV-…» (la API de QBO no tiene órdenes de venta)
          CO (cotización, diario 12)       → Estimate «CO-…» con vencimiento = «válida hasta» de Sage
        El ITBMS de Sage (filas tipo 5) no se carga: se informa (el impuesto lo pone QBO). Imprime solo conteos.

    python3 qbo/ordenes.py muestra [--n 20] | todos   [--plan PLAN.json]
        Solo sandbox 897a. Cliente o proveedor por su marca MIG (Notes / AcctNum); artículo por nombre (= Id de
        Sage). Documento con marca «MIG-OR <huella> <tipo> <IdSage>» en PrivateNote y requestid; ante una
        respuesta dudosa se busca por DocNumber y marca antes de seguir (lección del duplicado del 18 dic).
        Relee y compara total y líneas.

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

CARPETA = Path.home() / ".qsp-qbo" / "ordenes"
ENTIDAD = {"OC": "PurchaseOrder", "OV": "Estimate", "CO": "Estimate"}
MAX_DOC = 21
C2 = Decimal("0.01")


def dec(v):
    try:
        return Decimal(str(v).replace(",", "").strip())
    except (InvalidOperation, AttributeError):
        return None


def armar_plan(filas):
    docs, orden = {}, []
    for f in filas:
        clave = (f["tipo"], f["sage_doc"])
        if clave not in docs:
            docs[clave] = {"tipo": f["tipo"], "sage_doc": f["sage_doc"], "referencia": (f.get("referencia") or "").strip(),
                           "fecha": f["fecha"], "vence": f.get("vence") or None, "contraparte": f["contraparte_id"],
                           "lineas": [], "itbms_sage": "0", "omitidas": 0, "problemas": []}
            orden.append(clave)
        d = docs[clave]
        if f["tipo_fila"] == "5":
            d["itbms_sage"] = str(Decimal(d["itbms_sage"]) + abs(dec(f["importe"]) or 0))
            continue
        desc = (f.get("descripcion") or "").strip()[:4000]
        if not f.get("articulo"):
            if desc:
                d["lineas"].append({"articulo": None, "descripcion": desc})
            continue
        cant, rec, precio, importe = dec(f["cantidad"]), dec(f["recibido"]) or 0, dec(f["precio"]), dec(f["importe"])
        if cant is None or precio is None or importe is None:
            d["problemas"].append("bloqueo_linea_invalida")
            continue
        importe = abs(importe)
        if d["tipo"] == "OC" and rec:
            cant = cant - rec
            if cant <= 0:
                d["omitidas"] += 1  # ya recibida entera
                continue
            importe = (cant * precio).quantize(C2)
        if cant <= 0:
            cant, precio = Decimal(1), importe
        elif (cant * precio).quantize(C2) != importe.quantize(C2):
            precio = (importe / cant).quantize(Decimal("0.00001"))
        d["lineas"].append({"articulo": f["articulo"], "descripcion": desc, "cantidad": str(cant),
                            "precio": str(precio), "importe": str(importe.quantize(C2))})
    salida = []
    for clave in orden:
        d = docs[clave]
        if not any(x["articulo"] for x in d["lineas"]):
            continue  # nada pendiente (OC recibida entera) o solo texto
        ref = d["referencia"] or "S" + d["sage_doc"]
        d["numero"] = f"{d['tipo']}-{ref}"[:MAX_DOC]
        d["total"] = str(sum((Decimal(x["importe"]) for x in d["lineas"] if x["articulo"]), Decimal("0")))
        salida.append(d)
    # Referencias repetidas (cotizaciones revisadas con el mismo número): se desambiguan con el Id de Sage.
    vistos = {}
    for d in salida:
        vistos[d["numero"].casefold()] = vistos.get(d["numero"].casefold(), 0) + 1
    for d in salida:
        if vistos[d["numero"].casefold()] > 1:
            suf = "-" + d["sage_doc"]
            d["numero"] = d["numero"][:MAX_DOC - len(suf)] + suf
            d["problemas"].append("numero_repetido_desambiguado")
    base = json.dumps(salida, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    huella = hashlib.sha256(base.encode("utf-8")).hexdigest()[:12]
    for d in salida:
        d["marca"] = f"MIG-OR {huella} {d['tipo']} {d['sage_doc']}"
    return {"huella": huella, "documentos": salida}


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
    docs = plan["documentos"]
    print(f"Plan {plan['huella']} · {len(filas)} filas del CSV · {len(docs)} documentos")
    for t, nom in (("OC", "órdenes de compra"), ("OV", "órdenes de venta"), ("CO", "cotizaciones")):
        sel = [d for d in docs if d["tipo"] == t]
        print(f"  {t} {nom:18} {len(sel):5} docs · {sum(len([x for x in d['lineas'] if x['articulo']]) for d in sel):5} líneas · "
              f"total sin ITBMS {sum((Decimal(d['total']) for d in sel), Decimal('0'))} · "
              f"ITBMS en Sage {sum((Decimal(d['itbms_sage']) for d in sel), Decimal('0'))}")
    omit = sum(d["omitidas"] for d in docs)
    if omit:
        print(f"  líneas de OC ya recibidas enteras (no se cargan): {omit}")
    conteo = {}
    for d in docs:
        for p in d["problemas"]:
            conteo[p] = conteo.get(p, 0) + 1
    for p, n in sorted(conteo.items()):
        print(f"  {p:30} {n}")
    bloqueos = sum(n for p, n in conteo.items() if p.startswith("bloqueo"))
    print(f"Guardado en {salida} (600). Bloqueos: {bloqueos}.")
    return 1 if bloqueos else 0


def cuerpo(d, contraparte, items):
    """items: nombre casefold → registro Item de QBO. La fecha del documento no puede ser anterior al inicio del
    inventario de sus artículos (QBO: 6270; se cargaron con existencia al 30 nov): se corre a esa fecha y la
    de Sage queda en la nota."""
    fecha = d["fecha"]
    for x in d["lineas"]:
        if x["articulo"]:
            fecha = max(fecha, items[x["articulo"].casefold()].get("InvStartDate") or fecha)
    lineas = []
    for x in d["lineas"]:
        if not x["articulo"]:
            lineas.append({"DetailType": "DescriptionOnly", "Description": x["descripcion"],
                           "DescriptionLineDetail": {}})
            continue
        det = {"ItemRef": {"value": items[x["articulo"].casefold()]["Id"]}, "Qty": float(x["cantidad"]),
               "UnitPrice": float(x["precio"])}
        if d["tipo"] == "OC":
            lineas.append({"DetailType": "ItemBasedExpenseLineDetail", "Amount": float(x["importe"]),
                           "Description": x["descripcion"], "ItemBasedExpenseLineDetail": det})
        else:
            det["TaxCodeRef"] = {"value": "NON"}
            lineas.append({"DetailType": "SalesItemLineDetail", "Amount": float(x["importe"]),
                           "Description": x["descripcion"], "SalesItemLineDetail": det})
    nota = (f"{d['marca']}\nSage {d['referencia'] or '(sin número)'} · fecha en Sage {d['fecha']} · "
            f"ITBMS en Sage {d['itbms_sage']}")
    c = {"TxnDate": fecha, "DocNumber": d["numero"], "PrivateNote": nota, "Line": lineas}
    if d["tipo"] == "OC":
        c["VendorRef"] = {"value": contraparte}
        c["POStatus"] = "Open"
    else:
        c["CustomerRef"] = {"value": contraparte}
        c["TxnStatus"] = "Pending"
        if d["tipo"] == "CO" and d.get("vence"):
            c["ExpirationDate"] = d["vence"]
    return c


def marcados(cfg, realm, qs, cc, huella):
    """Documentos con marca MIG-OR ya en QBO: (los de este plan por marca, cuántos de otro plan)."""
    propios, ajenos = {}, 0
    for ent in ("PurchaseOrder", "Estimate"):
        for r in leer_todo(cfg, realm, qs, cc, ent):
            primera = ((r.get("PrivateNote") or "").splitlines() or [""])[0]
            if primera.startswith(f"MIG-OR {huella} "):
                propios.setdefault(primera, []).append(r)
            elif primera.startswith("MIG-OR "):
                ajenos += 1
    return propios, ajenos


def por_numero(cfg, realm, qs, cc, d):
    ent = ENTIDAD[d["tipo"]]
    q = f"select * from {ent} where DocNumber = '{d['numero']}'"
    hay = qs.api_get(cfg, cc._url(realm, "query", query=q)).get("QueryResponse", {}).get(ent, [])
    return [r for r in hay if ((r.get("PrivateNote") or "").splitlines() or [""])[0] == d["marca"]]


def modo_carga(args):
    import qbo_sandbox as qs  # URL fija del sandbox
    import crear_cuentas as cc

    plan = json.loads(fuera_del_repo(args.plan or CARPETA / "plan.json").read_text(encoding="utf-8"))
    huella, docs = plan["huella"], plan["documentos"]
    if args.modo == "muestra":
        if not 1 <= args.n <= 100:
            print("ERROR: --n va de 1 a 100 (es una muestra).", file=sys.stderr)
            return 2
        oc = [d for d in docs if d["tipo"] == "OC"][:3]
        ov = [d for d in docs if d["tipo"] == "OV"][:3]
        co = [d for d in docs if d["tipo"] == "CO"]
        docs = oc + ov + co[:max(0, args.n - len(oc) - len(ov))]
    try:
        cfg = qs.leer_config()
        realm = qs.cargar_tokens(cfg["token_file"])["realm_id"]
        if realm != cfg["realm_esperado"] or realm == qs.SANDBOX_REALM_ID:
            print("ERROR: solo en el sandbox vacío (897a). No se hace nada.", file=sys.stderr)
            return 2
        clientes = por_marca(leer_todo(cfg, realm, qs, cc, "Customer", "where Active in (true, false)"), "Notes")
        proveedores = por_marca(leer_todo(cfg, realm, qs, cc, "Vendor", "where Active in (true, false)"), "AcctNum")
        items = {}
        for r in leer_todo(cfg, realm, qs, cc, "Item", "where Active in (true, false)"):
            items.setdefault(r["Name"].casefold(), []).append(r)
        repetidos = {k for k, v in items.items() if len(v) > 1}
        items = {k: v[0] for k, v in items.items() if len(v) == 1}
        propios, ajenos = marcados(cfg, realm, qs, cc, huella)
        if ajenos:
            print(f"ERROR: hay {ajenos} órdenes o cotizaciones de OTRO plan en esta empresa. No se carga encima.",
                  file=sys.stderr)
            return 2
    except qs.ErrorQBO as e:
        print("ERROR: " + error(e), file=sys.stderr)
        return getattr(e, "exit_code", 2)

    diario = escribir_privado(CARPETA / f"diario-sandbox-{realm}-{huella}.jsonl", "", "a")
    hechos, ya, errores, malos = [], 0, 0, 0
    sin = {"contraparte": 0, "articulo": 0, "articulo_repetido": 0}
    with open(diario, "a", encoding="utf-8") as dj:
        for i, d in enumerate(docs):
            if i and i % 200 == 0:
                print(f"  ... {i} de {len(docs)}", flush=True)
            if any(p.startswith("bloqueo") for p in d["problemas"]):
                malos += 1
                continue
            previos = propios.get(d["marca"], [])
            if len(previos) > 1:
                malos += 1
                print(f"  {d['tipo']} {d['sage_doc']}: {len(previos)} documentos con la misma marca (duplicado)")
                continue
            if previos:
                ya += 1
                hechos.append((d, previos[0]["Id"]))
                continue
            cid = (proveedores if d["tipo"] == "OC" else clientes).get(d["contraparte"])
            if not cid:
                sin["contraparte"] += 1
                continue
            arts = [x["articulo"].casefold() for x in d["lineas"] if x["articulo"]]
            if any(a in repetidos for a in arts):
                sin["articulo_repetido"] += 1
                continue
            if any(a not in items for a in arts):
                sin["articulo"] += 1
                continue
            ent = ENTIDAD[d["tipo"]]
            rid = str(uuid.uuid5(uuid.NAMESPACE_URL, f"qsp-mig-or/{huella}/{d['tipo']}/{d['sage_doc']}"))
            dj.write(json.dumps({"doc": d["sage_doc"], "tipo": d["tipo"], "requestid": rid, "va": True}) + "\n")
            dj.flush()
            creado = None
            try:
                creado = (publicar(cfg, cc._url(realm, ent.lower(), requestid=rid), cuerpo(d, cid, items), qs, cc)
                          .get(ent))
            except qs.ErrorQBO as e:
                print(f"  {d['tipo']} {d['sage_doc']}: respuesta de error ({error(e)}); se busca por número y marca")
            if not creado or "Id" not in creado:
                try:
                    hay = por_numero(cfg, realm, qs, cc, d)
                except qs.ErrorQBO as e:
                    hay = None
                    print(f"  {d['tipo']} {d['sage_doc']}: no se pudo buscar ({error(e)})")
                if not hay or len(hay) != 1:
                    errores += 1
                    print(f"  {d['tipo']} {d['sage_doc']}: no quedó creado (o quedó repetido: {len(hay or [])})")
                    continue
                creado = hay[0]
            dj.write(json.dumps({"doc": d["sage_doc"], "tipo": d["tipo"], "qbo_id": creado["Id"]}) + "\n")
            dj.flush()
            hechos.append((d, creado["Id"]))

    try:
        actuales = {}
        for ent in ("PurchaseOrder", "Estimate"):
            for r in leer_todo(cfg, realm, qs, cc, ent):
                actuales[(ent, r["Id"])] = r
        propios, _ = marcados(cfg, realm, qs, cc, huella)
    except qs.ErrorQBO as e:
        print("ERROR al releer: " + error(e), file=sys.stderr)
        return 1
    dup = sum(1 for v in propios.values() if len(v) > 1)
    if dup:
        malos += dup
        print(f"  Marcas repetidas en QBO (duplicados): {dup}")
    cargado = {t: Decimal("0") for t in ENTIDAD}
    for d, qid in hechos:
        r = actuales.get((ENTIDAD[d["tipo"]], qid))
        if r is None:
            malos += 1
            print(f"  {d['tipo']} {d['sage_doc']}: {qid} no aparece al releer")
            continue
        total = Decimal(str(r.get("TotalAmt", "0"))).quantize(C2)
        n_qbo = sum(1 for x in r.get("Line", []) if x.get("DetailType") in ("SalesItemLineDetail", "ItemBasedExpenseLineDetail"))
        n_plan = sum(1 for x in d["lineas"] if x["articulo"])
        if total != Decimal(d["total"]).quantize(C2) or n_qbo != n_plan or r.get("DocNumber") != d["numero"]:
            malos += 1
            print(f"  {d['tipo']} {d['sage_doc']}: QBO {qid} quedó con total {total} y {n_qbo} líneas "
                  f"(esperado {d['total']} y {n_plan})")
            continue
        cargado[d["tipo"]] += total
    print(f"Sandbox · órdenes y cotizaciones · plan {huella} · lote {len(docs)} · creados {len(hechos) - ya} · "
          f"ya estaban {ya} · con problema {malos} · errores de la API {errores} · sin cliente/proveedor con marca "
          f"{sin['contraparte']} · con artículo que no está en QBO {sin['articulo']} · con artículo repetido "
          f"{sin['articulo_repetido']}")
    for t in ENTIDAD:
        plan_t = sum((Decimal(d["total"]) for d in docs if d["tipo"] == t), Decimal("0"))
        print(f"  {t}: plan {plan_t} · cargado y verificado {cargado[t]}")
    print(f"  Diario: {diario}")
    return 0 if not (malos or errores or any(sin.values())) else 1  # lo que quedó fuera hace fallar


def main():
    p = argparse.ArgumentParser(description="Órdenes abiertas y cotizaciones vigentes (ensayo en sandbox)")
    sub = p.add_subparsers(dest="modo", required=True)
    a = sub.add_parser("plan")
    a.add_argument("--entrada", required=True)
    a.add_argument("--salida")
    a.add_argument("--copia-esperada", required=True)
    for m in ("muestra", "todos"):
        b = sub.add_parser(m)
        b.add_argument("--plan")
        b.add_argument("--n", type=int, default=20)
    args = p.parse_args()
    return modo_plan(args) if args.modo == "plan" else modo_carga(args)


if __name__ == "__main__":
    sys.exit(main())
