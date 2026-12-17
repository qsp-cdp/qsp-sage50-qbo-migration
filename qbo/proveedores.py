#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
proveedores.py · Plan de proveedores para QBO y ensayo de carga en la empresa de PRUEBAS

Mismo patrón que qbo/clientes.py (simulación total, 16 dic 2026):

    python3 qbo/proveedores.py plan --entrada ARRANQUE.csv --copia-esperada AAAA-MM-DD [--salida PLAN.json]
        Fuera de línea. Lee la salida de scripts/proveedores_arranque.sql y arma un proveedor de QBO por
        fila. Se niega si el CSV no trae exactamente la copia esperada. Imprime solo conteos.

    python3 qbo/proveedores.py muestra --plan PLAN.json --n 10
    python3 qbo/proveedores.py todos --plan PLAN.json
        Solo sandbox ('todos' nunca en b028). Crea, relee y compara; P6 con requestid; repetir no duplica.

Nombres: QBO exige DisplayName único entre clientes, proveedores y empleados. Si el nombre ya lo usa un
cliente o un empleado (caso normal: un mismo negocio es cliente y proveedor), el proveedor se crea como
«<nombre> (Proveedor)», un nombre alterno que ya va en el plan. Lo propio se reconoce por la marca
«MIG <huella> <sage_id>» en las notas.
Exit codes: 0 = OK · 1 = bloqueos, diferencias o errores de la API · 2 = error de uso o de entorno.
"""

import argparse
import csv
import hashlib
import json
import sys
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from clientes import (MAX, correos, diferencias, escribir_privado, fuera_del_repo, limpio,  # noqa: E402
                      nombres_ocupados, revisar_manifiesto, ruc_util, sin_datos)

CARPETA = Path.home() / ".qsp-qbo" / "proveedores"
ALTERNO = " (Proveedor)"


def proveedor(fila):
    prob = []
    nombre = limpio(fila.get("nombre"))
    if not nombre:
        prob.append("sin_nombre")
        nombre = f"Proveedor Sage {fila['sage_id']}"
    if ":" in nombre:
        prob.append("nombre_con_dos_puntos")
    validos, malos = correos(fila.get("correo"))
    correo = ", ".join(validos) or None
    if malos:
        prob.append("correo_invalido")
    if correo and len(correo) > MAX["correo"]:
        prob.append("correo_largo")
        correo = validos[0]
    tel, tel2, fax = limpio(fila.get("telefono")), limpio(fila.get("telefono2")), limpio(fila.get("fax"))
    if not correo and not tel and not tel2:
        prob.append("sin_correo_ni_telefono")
    if str(fila.get("inactivo", "")).strip() not in ("0", "", "false", "f"):
        prob.append("inactivo_con_saldo")
    ruc, dv = ruc_util(fila.get("ruc")), limpio(fila.get("dv"))
    if not ruc:
        prob.append("sin_ruc")
    l1, l2 = limpio(fila.get("linea1")), limpio(fila.get("linea2"))
    if l2 and not l1:  # QBO descarta Line2 si no hay Line1
        l1, l2 = l2, None
    dire = {k: v for k, v in {"Line1": l1, "Line2": l2,
                              "City": limpio(fila.get("ciudad")),
                              "CountrySubDivisionCode": limpio(fila.get("provincia")),
                              "PostalCode": limpio(fila.get("codigo_postal")),
                              "Country": limpio(fila.get("pais"))}.items() if v}
    if "Line1" not in dire:
        prob.append("sin_direccion")
    if any(len(v) > MAX.get(k, MAX["Line"]) for k, v in dire.items()):
        prob.append("direccion_larga")
    if len(nombre) > MAX["CompanyName"]:
        prob.append("nombre_largo")
    nombre = nombre[:MAX["DisplayName"] - len(ALTERNO)]
    # Vendor no tiene Notes en la API (QBO lo ignora: 10 proveedores de muestra en 897a, 17 dic). La marca MIG
    # va en AcctNum; RUC, DV y la cuenta de Sage quedan solo en el plan hasta decidir dónde van en QBO.
    cuerpo = {"DisplayName": nombre, "CompanyName": nombre[:MAX["CompanyName"]]}
    if correo:
        cuerpo["PrimaryEmailAddr"] = {"Address": correo}
    for campo, valor in (("PrimaryPhone", tel), ("Mobile", tel2), ("Fax", fax)):
        if valor:
            if len(valor) > MAX["telefono"]:
                prob.append("telefono_largo")
            cuerpo[campo] = {"FreeFormNumber": valor[:MAX["telefono"]]}
    web = limpio(fila.get("web"))
    if web:
        cuerpo["WebAddr"] = {"URI": web if "://" in web else "http://" + web}
    cuenta = limpio(fila.get("nuestra_cuenta"))
    if cuenta:
        prob.append("cuenta_sage_sin_campo_en_qbo")
    if dire:
        cuerpo["BillAddr"] = dire
    return {"sage_id": fila["sage_id"], "cuerpo": cuerpo, "alterno": nombre + ALTERNO,
            "fiscal": f"FISCAL|RUC={ruc or ''}|DV={dv or ''}", "nuestra_cuenta": cuenta,
            "problemas": sorted(set(prob))}


def armar_plan(filas):
    provs = [proveedor(f) for f in filas]
    usados = {}
    for p in provs:  # entre proveedores: repetidos con el Id de Sage, como en clientes
        usados.setdefault(p["cuerpo"]["DisplayName"].casefold(), []).append(p)
    for grupo in usados.values():
        if len(grupo) > 1:
            for p in grupo:
                suf = f" [{p['sage_id']}]"
                base = p["cuerpo"]["DisplayName"][:MAX["DisplayName"] - len(suf) - len(ALTERNO)] + suf
                p["cuerpo"]["DisplayName"], p["alterno"] = base, base + ALTERNO
                p["problemas"] = sorted(set(p["problemas"]) | {"nombre_repetido_pendiente_fusion"})
    todos = {}
    for p in provs:
        for n in (p["cuerpo"]["DisplayName"], p["alterno"]):
            todos.setdefault(n.casefold(), set()).add(p["sage_id"])
    for p in provs:
        if any(len(todos[n.casefold()]) > 1 for n in (p["cuerpo"]["DisplayName"], p["alterno"])):
            p["problemas"] = sorted(set(p["problemas"]) | {"bloqueo_nombre_duplicado"})
    base = json.dumps(provs, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    huella = hashlib.sha256(base.encode("utf-8")).hexdigest()[:12]
    for p in provs:
        p["cuerpo"]["AcctNum"] = f"MIG {huella} {p['sage_id']}"
    return {"huella": huella, "proveedores": provs}


def modo_plan(args):
    entrada, salida = fuera_del_repo(args.entrada), fuera_del_repo(args.salida)
    with open(entrada, newline="", encoding="utf-8") as fh:
        filas = list(csv.DictReader(fh))
    ids = [f.get("sage_id") for f in filas]
    if not filas or None in ids or len(set(ids)) != len(ids):
        print("ERROR: el CSV está vacío, no trae sage_id o lo repite.", file=sys.stderr)
        return 2
    copia = {f.get("copia_completa_de") for f in filas} - {None, ""}
    if copia != {args.copia_esperada}:
        print(f"ERROR: el CSV trae la copia {', '.join(sorted(copia)) or 'ninguna'} y se esperaba "
              f"{args.copia_esperada}. No se arma el plan.", file=sys.stderr)
        return 2
    error = revisar_manifiesto(entrada, args.copia_esperada)
    if error:
        print(f"ERROR: {error}. No se arma el plan.", file=sys.stderr)
        return 2
    plan = armar_plan(filas)
    plan["entrada"] = {"sha256": hashlib.sha256(entrada.read_bytes()).hexdigest(), "filas": len(filas),
                       "copia_completa_de": args.copia_esperada}
    escribir_privado(salida, json.dumps(plan, ensure_ascii=False, indent=1))
    conteo = {}
    for p in plan["proveedores"]:
        for x in p["problemas"]:
            conteo[x] = conteo.get(x, 0) + 1
    print(f"Plan {plan['huella']} · {len(filas)} proveedores · copia {args.copia_esperada}")
    for x, n in sorted(conteo.items(), key=lambda z: -z[1]):
        print(f"  {x:38} {n}")
    bloqueos = sum(n for x, n in conteo.items() if x.startswith("bloqueo"))
    print(f"Guardado en {salida} (600). Bloqueos: {bloqueos}.")
    return 1 if bloqueos else 0


def modo_carga(args):
    import qbo_sandbox as qs  # URL fija del sandbox
    import crear_cuentas as cc

    plan = json.loads(fuera_del_repo(args.plan).read_text(encoding="utf-8"))
    huella, todos = plan["huella"], plan["proveedores"]
    if args.modo == "todos":
        lote = todos
    else:
        if not 1 <= args.n <= 100:
            print("ERROR: --n va de 1 a 100 (es una muestra).", file=sys.stderr)
            return 2
        lote = todos[::max(1, len(todos) // args.n)][:args.n]
    try:
        cfg = qs.leer_config()
        realm = qs.cargar_tokens(cfg["token_file"])["realm_id"]
        if realm != cfg["realm_esperado"]:
            print("ERROR: los tokens no son de la empresa de pruebas. No se hace nada.", file=sys.stderr)
            return 2
        if args.modo == "todos" and realm == qs.SANDBOX_REALM_ID:
            print("ERROR: 'todos' no va en b028 (lo usan otras pruebas). Usa qbo/vacio.sh.", file=sys.stderr)
            return 2
        ocupados = nombres_ocupados(cfg, realm, qs, cc)
    except qs.ErrorQBO as e:
        print("ERROR: " + str(e), file=sys.stderr)
        return getattr(e, "exit_code", 2)

    diario = escribir_privado(CARPETA / f"diario-sandbox-{realm}-{huella}.jsonl", "", "a")
    p6_antes = False
    for linea in diario.read_text(encoding="utf-8").splitlines():
        try:
            p6_antes = p6_antes or json.loads(linea).get("p6") is True
        except ValueError:
            pass
    # Proveedores que este script ya creó aquí con otro plan (diarios de otras huellas), para adoptarlos en vez
    # de chocar por nombre: los 10 de muestra del 17 dic se crearon sin marca porque Vendor no guarda Notes.
    previos = {}
    for otro in CARPETA.glob(f"diario-sandbox-{realm}-*.jsonl"):
        if otro == diario:
            continue
        for linea in otro.read_text(encoding="utf-8").splitlines():
            try:
                d = json.loads(linea)
            except ValueError:
                continue
            if d.get("qbo_id") and d.get("sage_id"):
                previos[d["qbo_id"]] = d["sage_id"]
    hechos, errores, malos, ya, alternos, adoptados, p6 = [], 0, 0, 0, 0, 0, None
    with open(diario, "a", encoding="utf-8") as dj:
        for i, p in enumerate(lote):
            sid = p["sage_id"]
            marca = f"MIG {huella} {sid}"
            if any(x.startswith("bloqueo") for x in p["problemas"]):
                print(f"  {i + 1:3} bloqueo del plan: no se crea")
                malos += 1
                continue
            cuerpo, decidido = dict(p["cuerpo"]), None
            for nombre in (p["cuerpo"]["DisplayName"], p["alterno"]):
                previo = ocupados.get(nombre.casefold())
                if not previo:
                    decidido = nombre
                    break
                ent, r = previo
                if ent == "Vendor" and (r.get("AcctNum") or "") == marca:
                    decidido = ("ya", r)
                    break
                if ent == "Vendor" and previos.get(r["Id"]) == sid and not (r.get("AcctNum") or "").startswith("MIG "):
                    decidido = ("adoptar", r)
                    break
                if ent == "Vendor":  # otro proveedor ajeno con ese nombre: no se toca ni se esquiva
                    decidido = ("ajeno", ent, r)
                    break
            if isinstance(decidido, tuple) and decidido[0] == "adoptar":
                r = decidido[1]
                try:  # solo se le pone la marca; el resto ya es lo del plan y se compara al final
                    r = cc.api_post(cfg, cc._url(realm, "vendor"), {"Id": r["Id"], "SyncToken": r["SyncToken"],
                                                                     "sparse": True, "AcctNum": marca})["Vendor"]
                except qs.ErrorQBO as e:
                    errores += 1
                    print(f"  {i + 1:3} ERROR de la API al marcar el proveedor propio previo: {sin_datos(e)}")
                    continue
                dj.write(json.dumps({"sage_id": sid, "qbo_id": r["Id"], "adoptado": True}) + "\n")
                dj.flush()
                adoptados += 1
                decidido = ("ya", r)
            if isinstance(decidido, tuple) and decidido[0] == "ya":
                r = decidido[1]
                if not r.get("Active", True):
                    print(f"  {i + 1:3} bloqueo: el proveedor propio (Id {r['Id']}) está inactivo")
                    malos += 1
                    continue
                ya += 1
                cuerpo["DisplayName"] = r["DisplayName"]
                hechos.append((cuerpo, r["Id"]))
                continue
            if decidido is None or isinstance(decidido, tuple):
                quien = f"un {decidido[1]} (Id {decidido[2]['Id']})" if decidido else "otros registros"
                print(f"  {i + 1:3} bloqueo: el nombre y el alterno ya los usa {quien}")
                malos += 1
                continue
            if decidido != cuerpo["DisplayName"]:
                alternos += 1
                cuerpo["DisplayName"] = decidido
            rid = str(uuid.uuid5(uuid.NAMESPACE_URL, f"qsp-mig/{huella}/{sid}"))
            url = cc._url(realm, "vendor", requestid=rid)
            dj.write(json.dumps({"sage_id": sid, "requestid": rid, "nombre_alterno": decidido == p["alterno"],
                                 "va": True}) + "\n")
            dj.flush()
            try:
                creado = cc.api_post(cfg, url, cuerpo)["Vendor"]
            except qs.ErrorQBO as e:
                errores += 1
                print(f"  {i + 1:3} ERROR de la API: {sin_datos(e)}")
                continue
            dj.write(json.dumps({"sage_id": sid, "requestid": rid, "qbo_id": creado["Id"]}) + "\n")
            dj.flush()
            hechos.append((cuerpo, creado["Id"]))
            if p6 is None:
                try:
                    otra = cc.api_post(cfg, url, cuerpo)["Vendor"]
                    nq = cuerpo["DisplayName"].replace("'", "\\'")
                    q = f"select Id from Vendor where DisplayName = '{nq}'"
                    n = len(qs.api_get(cfg, cc._url(realm, "query", query=q)).get("QueryResponse", {}).get("Vendor", []))
                    p6 = otra["Id"] == creado["Id"] and n == 1
                    print(f"  P6 idempotencia con requestid: {'OK' if p6 else 'FALLA'} (Id {creado['Id']} y {otra['Id']}, {n})")
                except qs.ErrorQBO as e:
                    p6 = False
                    print(f"  P6 idempotencia con requestid: FALLA, error de la API: {sin_datos(e)}")
                malos += 0 if p6 else 1
                dj.write(json.dumps({"p6": p6, "sage_id": sid}) + "\n")
                dj.flush()

    if p6 is None and hechos and not p6_antes:
        malos += 1
        print("  P6 sin verificar: no hay en el diario una repetición con requestid que haya salido bien")
    actuales = {r["Id"]: r for ent, r in nombres_ocupados(cfg, realm, qs, cc).values() if ent == "Vendor"}
    for cuerpo, vid in hechos:
        real = actuales.get(vid) or qs.api_get(cfg, cc._url(realm, f"vendor/{vid}"))["Vendor"]
        dif = diferencias(cuerpo, real, True)
        if dif:
            malos += 1
            print(f"  Id {vid}: QBO guardó distinto {', '.join(dif)}")
    print(f"Sandbox · plan {huella} · lote {len(lote)} · creados {len(hechos) - ya} · ya estaban {ya} · "
          f"adoptados de otro plan {adoptados} · con nombre alterno {alternos} · con problema {malos} · errores de la API {errores}. Diario: {diario}")
    return 0 if not malos and not errores else 1


def main():
    p = argparse.ArgumentParser(description="Plan de proveedores para QBO y ensayo en el sandbox")
    sub = p.add_subparsers(dest="modo", required=True)
    a = sub.add_parser("plan")
    a.add_argument("--entrada", required=True)
    a.add_argument("--salida", default=str(CARPETA / "plan.json"))
    a.add_argument("--copia-esperada", required=True)
    for m in ("muestra", "todos"):
        b = sub.add_parser(m)
        b.add_argument("--plan", default=str(CARPETA / "plan.json"))
        if m == "muestra":
            b.add_argument("--n", type=int, default=10)
    args = p.parse_args()
    return modo_plan(args) if args.modo == "plan" else modo_carga(args)


if __name__ == "__main__":
    sys.exit(main())
