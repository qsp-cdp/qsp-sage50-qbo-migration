#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
articulos.py · Artículos de Sage con su existencia al corte, para el ENSAYO en la empresa de pruebas (897a)

    python3 qbo/articulos.py plan --entrada ARRANQUE.csv --copia-esperada AAAA-MM-DD --corte AAAA-MM-DD [--salida PLAN.json]
        Sin red. Un artículo de QBO por fila de scripts/articulos_arranque.sql: clase 1 de Sage → Inventory
        (existencia y costo promedio del informe de valoración al corte), 7 → Service, 2 → NonInventory.
        Criterio del ensayo (Isaac, 17 dic): las existencias NEGATIVAS entran en CERO y quedan en una lista para
        el conteo físico (~/.qsp-qbo/articulos/en-cero-para-conteo.csv). Imprime solo conteos y sumas.

    python3 qbo/articulos.py muestra [--n 20] | todos   [--plan PLAN.json]
        Solo sandbox ('todos' nunca en b028). Crea con requestid (P6), relee y compara tipo, existencia, costo,
        precio y cuentas. Nombre del artículo = Id de Sage (único en Sage; QBO exige nombre único). Lo propio se
        reconoce por nombre + diario; un artículo ajeno con el mismo nombre es bloqueo (no se toca).

Pendiente para la carga oficial (no en el ensayo): ITBMS por artículo (Taxable / código de impuesto de la
empresa de Panamá) y si los inactivos con existencia quedan activos.
Exit codes: 0 = OK · 1 = bloqueos, diferencias o errores de la API · 2 = error de uso o de entorno.
"""

import argparse
import csv
import hashlib
import io
import json
import os
import sys
import uuid
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from clientes import escribir_privado, fuera_del_repo, limpio, revisar_manifiesto  # noqa: E402
from saldos import error, leer_todo, publicar  # noqa: E402

CARPETA = Path.home() / ".qsp-qbo" / "articulos"
TIPO = {"1": "Inventory", "7": "Service", "2": "NonInventory"}
CUENTA_VENTA_POR_DEFECTO = "40000"
MAX_NOMBRE, MAX_DESC = 100, 4000
C2, C4 = Decimal("0.01"), Decimal("0.0001")


def num(v):
    try:
        return Decimal(str(v).replace(",", "").strip())
    except (InvalidOperation, AttributeError):
        return None


def articulo(f, corte):
    prob, sid = [], (f.get("sage_id") or "").strip()
    tipo = TIPO.get(str(f.get("clase", "")).strip())
    if not tipo:
        prob.append("bloqueo_clase_desconocida")
        tipo = "NonInventory"
    if not sid or ":" in sid or len(sid) > MAX_NOMBRE:
        prob.append("bloqueo_nombre_invalido")
    if str(f.get("inactivo", "")).strip() == "1":
        prob.append("inactivo_en_sage_con_existencia")
    desc = limpio(f.get("desc_venta")) or limpio(f.get("descripcion")) or sid
    cuerpo = {"Name": sid, "Type": tipo, "Description": desc[:MAX_DESC],
              "IncomeAccountRef": f.get("cta_venta") or None}
    sku = limpio(f.get("sku"))
    if sku:
        cuerpo["Sku"] = sku[:100]
    compra = limpio(f.get("desc_compra"))
    if compra:
        cuerpo["PurchaseDesc"] = compra[:MAX_DESC]
    precio = num(f.get("precio"))
    if precio is not None and precio > 0:
        cuerpo["UnitPrice"] = float(precio)
    if not cuerpo["IncomeAccountRef"]:
        # Sage permite artículos sin cuenta de venta; QBO la exige. Se usa la de ventas general y se reporta.
        cuerpo["IncomeAccountRef"] = CUENTA_VENTA_POR_DEFECTO
        prob.append("sin_cuenta_de_venta_usa_40000")
    cant = num(f.get("cantidad_corte")) or Decimal("0")
    valor = num(f.get("valor_corte")) or Decimal("0")
    costo = (valor / cant).quantize(C4) if cant else (num(f.get("costo_ultimo")) or Decimal("0")).quantize(C4)
    en_cero = None
    if tipo == "Inventory":
        if not f.get("cta_inventario") or not f.get("cta_costo"):
            prob.append("bloqueo_sin_cuenta_de_inventario_o_costo")
        if cant < 0:
            prob.append("negativo_en_cero")
            en_cero = {"cantidad_sage": str(cant), "valor_sage": str(valor.quantize(C2))}
            cant = Decimal("0")
        elif cant != cant.to_integral_value():
            prob.append("cantidad_con_decimales")
        if cant > 0 and not valor:
            prob.append("existencia_sin_costo")
        cuerpo.update({"TrackQtyOnHand": True, "QtyOnHand": float(cant), "InvStartDate": corte.isoformat(),
                       "PurchaseCost": float(costo if costo > 0 else 0),
                       "AssetAccountRef": f.get("cta_inventario"), "ExpenseAccountRef": f.get("cta_costo")})
    else:
        if cant:
            prob.append("bloqueo_existencia_en_articulo_sin_inventario")
        if tipo == "NonInventory" and f.get("cta_costo"):
            cuerpo["ExpenseAccountRef"] = f.get("cta_costo")
    valor_qbo = (cant * (costo if costo > 0 else 0)).quantize(C2) if tipo == "Inventory" else Decimal("0")
    return {"sage_id": sid, "cuerpo": cuerpo, "valor_sage": str(valor.quantize(C2)),
            "valor_qbo": str(valor_qbo), "en_cero": en_cero, "problemas": sorted(set(prob))}


def armar_plan(filas, corte):
    arts = [articulo(f, corte) for f in filas]
    vistos = {}
    for a in arts:
        vistos[a["sage_id"].casefold()] = vistos.get(a["sage_id"].casefold(), 0) + 1
    for a in arts:
        if vistos[a["sage_id"].casefold()] > 1:
            a["problemas"] = sorted(set(a["problemas"]) | {"bloqueo_nombre_repetido"})
    base = json.dumps(arts, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    huella = hashlib.sha256((corte.isoformat() + base).encode("utf-8")).hexdigest()[:12]
    return {"corte": corte.isoformat(), "huella": huella, "articulos": arts}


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
    plan["entrada"] = {"sha256": hashlib.sha256(entrada.read_bytes()).hexdigest(), "filas": len(filas),
                       "copia_completa_de": args.copia_esperada}
    escribir_privado(salida, json.dumps(plan, ensure_ascii=False, indent=1))
    arts = plan["articulos"]
    lista = io.StringIO()
    w = csv.writer(lista)
    w.writerow(["sage_id", "descripcion", "cantidad_sage_al_corte", "valor_sage_al_corte", "cantidad_cargada"])
    for a in arts:
        if a["en_cero"]:
            w.writerow([a["sage_id"], a["cuerpo"]["Description"][:80], a["en_cero"]["cantidad_sage"],
                        a["en_cero"]["valor_sage"], 0])
    escribir_privado(CARPETA / "en-cero-para-conteo.csv", lista.getvalue())
    print(f"Plan {plan['huella']} · {len(arts)} artículos · copia {args.copia_esperada} · corte {plan['corte']}")
    for t in sorted({a["cuerpo"]["Type"] for a in arts}):
        print(f"  {t:14} {sum(1 for a in arts if a['cuerpo']['Type'] == t):5}")
    inv = [a for a in arts if a["cuerpo"]["Type"] == "Inventory"]
    con = [a for a in inv if a["cuerpo"]["QtyOnHand"] > 0]
    vs = sum((Decimal(a["valor_sage"]) for a in arts), Decimal("0"))
    vq = sum((Decimal(a["valor_qbo"]) for a in arts), Decimal("0"))
    neg = sum((Decimal(a["en_cero"]["valor_sage"]) for a in arts if a["en_cero"]), Decimal("0"))
    print(f"  Con existencia > 0: {len(con)} · valor en Sage {vs} · valor a cargar {vq} "
          f"(negativos en cero {neg}; redondeo del costo {vq - (vs - neg)})")
    conteo = {}
    for a in arts:
        for p in a["problemas"]:
            conteo[p] = conteo.get(p, 0) + 1
    for p, n in sorted(conteo.items(), key=lambda z: -z[1]):
        print(f"  {p:44} {n}")
    bloqueos = sum(n for p, n in conteo.items() if p.startswith("bloqueo"))
    print(f"Guardado en {salida} (600). Lista para el conteo: {CARPETA / 'en-cero-para-conteo.csv'}. Bloqueos: {bloqueos}.")
    return 1 if bloqueos else 0


class SinItem(Exception):
    """QBO respondió 200 sin el artículo (p. ej. un Fault en el cuerpo)."""


def item_de(resp):
    if isinstance(resp, dict) and isinstance(resp.get("Item"), dict) and resp["Item"].get("Id"):
        return resp["Item"]
    errs = ((resp or {}).get("Fault") or {}).get("Error") or [] if isinstance(resp, dict) else []
    codigos = ", ".join(sorted({str(x.get("code")) for x in errs if isinstance(x, dict)})) or "sin código"
    claves = ", ".join(sorted(resp)) if isinstance(resp, dict) else type(resp).__name__
    raise SinItem(f"códigos {codigos}; claves de la respuesta: {claves}")  # sin datos del artículo


def cuerpo_qbo(a, cuentas):
    """Cambia los números de cuenta de Sage por los Id de QBO. Devuelve (cuerpo, faltantes)."""
    c, faltan = dict(a["cuerpo"]), []
    for k in ("IncomeAccountRef", "AssetAccountRef", "ExpenseAccountRef"):
        if c.get(k):
            qid = cuentas.get(c[k])
            if qid:
                c[k] = {"value": qid}
            else:
                faltan.append(c[k])
        else:
            c.pop(k, None)
    return c, faltan


def diferencias(c, r):
    d = []
    for k in ("Type", "Sku", "UnitPrice", "PurchaseCost", "QtyOnHand", "TrackQtyOnHand"):
        if k in c:
            a, b = c[k], r.get(k)
            if isinstance(a, float):
                if b is None or abs(Decimal(str(a)) - Decimal(str(b))) > C4:
                    d.append(k)
            elif a != b:
                d.append(k)
    for k in ("IncomeAccountRef", "AssetAccountRef", "ExpenseAccountRef"):
        if k in c and (r.get(k) or {}).get("value") != c[k]["value"]:
            d.append(k)
    if "InvStartDate" in c and r.get("InvStartDate") != c["InvStartDate"]:
        d.append("InvStartDate")
    if r.get("Active") is not True:  # todo lo que se carga entra activo
        d.append("Active")
    return d


def modo_carga(args):
    import qbo_sandbox as qs  # URL fija del sandbox
    import crear_cuentas as cc

    plan = json.loads(fuera_del_repo(args.plan or CARPETA / "plan.json").read_text(encoding="utf-8"))
    huella, arts = plan["huella"], plan["articulos"]
    if args.modo == "muestra":
        if not 1 <= args.n <= 100:
            print("ERROR: --n va de 1 a 100 (es una muestra).", file=sys.stderr)
            return 2
        con = [a for a in arts if a["cuerpo"].get("QtyOnHand", 0) > 0]
        n = max(1, args.n - 4)
        arts = con[::max(1, len(con) // n)][:n] + [a for a in arts if a["en_cero"]][:2] + \
            [a for a in arts if a["cuerpo"]["Type"] != "Inventory"][:2]
    try:
        cfg = qs.leer_config()
        realm = qs.cargar_tokens(cfg["token_file"])["realm_id"]
        if realm != cfg["realm_esperado"]:
            print("ERROR: los tokens no son de la empresa de pruebas. No se hace nada.", file=sys.stderr)
            return 2
        if realm == qs.SANDBOX_REALM_ID:
            print("ERROR: no va en b028 (lo usan otras pruebas). Usa qbo/vacio.sh.", file=sys.stderr)
            return 2
        prefs = qs.api_get(cfg, cc._url(realm, "preferences"))["Preferences"]
        if (prefs.get("ProductAndServicesPrefs") or {}).get("QuantityOnHand") is not True:
            print("ERROR: la empresa no lleva existencias (Cuenta y configuración > Ventas > Productos y servicios > "
                  "Llevar cantidad disponible). Actívalo y repite.", file=sys.stderr)
            return 2
        cuentas = cc.ids_por_numero(cc.cuentas_actuales(cfg, realm))
        por_nombre = {}
        for r in leer_todo(cfg, realm, qs, cc, "Item", "where Active in (true, false)"):
            por_nombre.setdefault(r["Name"].casefold(), []).append(r)
    except qs.ErrorQBO as e:
        print("ERROR: " + error(e), file=sys.stderr)
        return getattr(e, "exit_code", 2)

    # Estado de cada artículo según los diarios (auditoría del 19 dic, B1 de Fable, Astra y Gemini): nunca se
    # reenvía un alta que pudo haber llegado. «va» sin «qbo_id» ni «rechazado» después = DUDOSO: solo se
    # reconoce leyendo (un único Item con ese nombre e iguales campos al plan); si no, se para para revisión.
    propios, estado = {}, {}
    for d in sorted(CARPETA.glob(f"diario-sandbox-{realm}-*.jsonl")):
        for linea in d.read_text(encoding="utf-8").splitlines():
            try:
                x = json.loads(linea)
            except ValueError:
                continue
            sid = x.get("sage_id")
            if not sid:
                continue
            if x.get("qbo_id"):
                propios[x["qbo_id"]] = sid
                estado[sid] = "hecho"
            elif x.get("va"):
                estado[sid] = "va"
            elif x.get("rechazado"):
                estado[sid] = "rechazado"
    diario = escribir_privado(CARPETA / f"diario-sandbox-{realm}-{huella}.jsonl", "", "a")
    hechos, ya, malos, errores, revisar = [], 0, 0, 0, 0

    def buscar(nombre):
        q = "select * from Item where Name = '" + nombre.replace("\\", "\\\\").replace("'", "\\'") + "'"
        return qs.api_get(cfg, cc._url(realm, "query", query=q)).get("QueryResponse", {}).get("Item", [])

    with open(diario, "a", encoding="utf-8") as dj:
        def anota(**x):
            dj.write(json.dumps(x) + "\n")
            dj.flush()
            os.fsync(dj.fileno())

        for i, a in enumerate(arts):
            if i and i % 200 == 0:
                print(f"  ... {i} de {len(arts)}", flush=True)
            if any(p.startswith("bloqueo") for p in a["problemas"]):
                malos += 1
                continue
            cuerpo, faltan = cuerpo_qbo(a, cuentas)
            if faltan:
                malos += 1
                print(f"  {a['sage_id']}: faltan en QBO las cuentas {', '.join(sorted(set(faltan)))}")
                continue
            previos = por_nombre.get(a["sage_id"].casefold(), [])
            if len(previos) > 1:
                malos += 1
                print(f"  {a['sage_id']}: hay {len(previos)} artículos con ese nombre en QBO; revisar a mano")
                continue
            previo = previos[0] if previos else None
            if previo and previo["Id"] not in propios and estado.get(a["sage_id"]) == "va":
                # Corrida cortada tras enviar: se reconoce leyendo, nunca reenviando.
                if not diferencias(cuerpo, previo):
                    propios[previo["Id"]] = a["sage_id"]
                    anota(sage_id=a["sage_id"], qbo_id=previo["Id"], reconocido_por_lectura=True)
                    print(f"  {a['sage_id']}: reconocido leyendo (Item {previo['Id']}, campos iguales al plan)")
            if previo:
                if propios.get(previo["Id"]) == a["sage_id"]:
                    ya += 1
                    hechos.append((a, cuerpo, previo["Id"]))
                else:
                    malos += 1
                    print(f"  {a['sage_id']}: ya hay un artículo con ese nombre que no es de este diario o no coincide "
                          f"con el plan (Id {previo['Id']}); no se toca")
                continue
            if estado.get(a["sage_id"]) == "va":
                # Se envió antes, no quedó Id y no aparece por nombre: QBO pudo crearlo y no verse aún. No se reenvía.
                revisar += 1
                print(f"  {a['sage_id']}: se envió en una corrida anterior sin respuesta clara y no aparece; revisar a mano")
                continue
            rid = str(uuid.uuid5(uuid.NAMESPACE_URL, f"qsp-mig-item/{huella}/{a['sage_id']}"))
            anota(sage_id=a["sage_id"], requestid=rid, va=True)
            try:
                creado = item_de(publicar(cfg, cc._url(realm, "item", requestid=rid), cuerpo, qs, cc))
            except (qs.ErrorQBO, SinItem) as e:
                errores += 1
                txt = error(e) if isinstance(e, qs.ErrorQBO) else f"respuesta sin Item: {e}"
                try:
                    hallados = buscar(a["sage_id"])
                except qs.ErrorQBO:
                    hallados = None
                if hallados is not None and len(hallados) == 1 and not diferencias(cuerpo, hallados[0]):
                    creado = hallados[0]
                    errores -= 1
                    print(f"  {a['sage_id']}: ERROR de la API ({txt}), pero QBO sí lo creó (Item {creado['Id']}); se adopta")
                else:
                    if hallados == [] and getattr(e, "status", None) == 400:
                        anota(sage_id=a["sage_id"], requestid=rid, rechazado=True)  # rechazo claro: se puede repetir
                    print(f"  {a['sage_id']} ({cuerpo['Type']}): ERROR de la API: {txt}"
                          + (f" · hay {len(hallados)} con ese nombre: revisar a mano" if hallados else ""))
                    continue
            anota(sage_id=a["sage_id"], requestid=rid, qbo_id=creado["Id"])
            hechos.append((a, cuerpo, creado["Id"]))

    try:
        actuales = {r["Id"]: r for r in leer_todo(cfg, realm, qs, cc, "Item", "where Active in (true, false)")}
    except qs.ErrorQBO as e:
        print("ERROR al releer: " + error(e), file=sys.stderr)
        return 1
    nombres = {}
    for r in actuales.values():
        nombres.setdefault(r["Name"].casefold(), []).append(r["Id"])
    repetidos = {k: v for k, v in nombres.items() if len(v) > 1}
    if repetidos:
        malos += len(repetidos)
        print(f"  NOMBRES REPETIDOS en QBO: {len(repetidos)} (Ids {', '.join('/'.join(v) for v in repetidos.values())})")
    valor_plan = sum((Decimal(a["valor_qbo"]) for a in arts if not any(p.startswith("bloqueo") for p in a["problemas"])),
                     Decimal("0"))
    valor_qbo = Decimal("0")
    for a, cuerpo, qid in hechos:
        r = actuales.get(qid)
        if r is None:
            malos += 1
            print(f"  {a['sage_id']}: Item {qid} no aparece al releer")
            continue
        dif = diferencias(cuerpo, r)
        if dif:
            malos += 1
            print(f"  {a['sage_id']}: QBO guardó distinto {', '.join(dif)}")
        if r.get("Type") == "Inventory":
            valor_qbo += (Decimal(str(r.get("QtyOnHand") or 0)) * Decimal(str(r.get("PurchaseCost") or 0))).quantize(C2)
    # H5 de Astra: el valor por artículo no basta; se muestra el saldo de la(s) cuenta(s) de inventario en QBO.
    try:
        usadas = {(r.get("AssetAccountRef") or {}).get("value") for r in actuales.values() if r.get("Type") == "Inventory"}
        saldos_inv = {c.get("AcctNum") or c["Id"]: Decimal(str(c.get("CurrentBalance") or 0))
                      for c in cc.cuentas_actuales(cfg, realm) if c["Id"] in usadas}
        print("  Saldo en QBO de las cuentas de inventario: "
              + ", ".join(f"{k} {v}" for k, v in sorted(saldos_inv.items())))
    except qs.ErrorQBO as e:
        malos += 1
        print("  No se pudo leer el saldo de las cuentas de inventario: " + error(e))
    print(f"Sandbox · artículos · plan {huella} · lote {len(arts)} · creados {len(hechos) - ya} · ya estaban {ya} · "
          f"con problema {malos} · errores de la API {errores} · a revisar a mano {revisar}")
    print(f"  Valor del inventario (cantidad × costo): plan {valor_plan} · en QBO {valor_qbo} · diferencia "
          f"{valor_plan - valor_qbo}. Revisar también el balance (cuenta de inventario) en QBO. Diario: {diario}")
    return 0 if not (malos or errores or revisar) else 1


def main():
    p = argparse.ArgumentParser(description="Artículos de Sage con existencia al corte (ensayo en sandbox)")
    sub = p.add_subparsers(dest="modo", required=True)
    a = sub.add_parser("plan")
    a.add_argument("--entrada", required=True)
    a.add_argument("--salida")
    a.add_argument("--copia-esperada", required=True)
    a.add_argument("--corte", required=True)
    for m in ("muestra", "todos"):
        b = sub.add_parser(m)
        b.add_argument("--plan")
        b.add_argument("--n", type=int, default=20)
    args = p.parse_args()
    return modo_plan(args) if args.modo == "plan" else modo_carga(args)


if __name__ == "__main__":
    sys.exit(main())
