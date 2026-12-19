#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
clientes_fe.py · Plazo de crédito, RUC en «Otro» y teléfonos en formato eFactura de los clientes ya cargados (ENSAYO, 897a)

    python3 qbo/clientes_fe.py plan --entrada ARRANQUE.csv --copia-esperada AAAA-MM-DD [--salida PLAN.json]
        Sin red. Desde el CSV de scripts/clientes_arranque.sql: RUC (campo 1 de Sage) para el campo «Otro» del
        cliente, que es donde eFactura PTY lo lee (su guía; en la API es AlternatePhone, máx. 30). Se quita un
        « DV nn» pegado al final (el DV lo calcula eFactura). RUC vacío o solo ceros y guiones: no se pone.
        Plazo: 30 o 60 días de Sage → término «Neto 30» / «Neto 60»; 0 = contado, sin término. Solo conteos.

    python3 qbo/clientes_fe.py muestra [--n 20] | todos   [--plan PLAN.json]
        Solo sandbox. Crea los términos que falten, ubica a cada cliente por su marca «MIG <huella> <IdSage>» en
        Notes (de cualquier plan de clientes) y hace un sparse update solo de AlternatePhone, SalesTermRef,
        PrimaryPhone y Mobile (teléfonos como 999-9999 / 9999-9999, que eFactura toma del principal). No
        toca a un cliente sin marca. Relee y compara.

Exit codes: 0 = OK · 1 = bloqueos, diferencias o errores de la API · 2 = error de uso o de entorno.
"""

import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from clientes import escribir_privado, fuera_del_repo, revisar_manifiesto, ruc_otro, telefonos  # noqa: E402
from saldos import error, leer_todo, por_marca, publicar  # noqa: E402

CARPETA = Path.home() / ".qsp-qbo" / "clientes_fe"
TERMINOS = {30: "Neto 30", 60: "Neto 60"}
def armar_plan(filas):
    cli, conteo = [], {}
    for f in filas:
        sid = (f.get("sage_id") or "").strip()
        if not sid:
            continue
        ruc, p = ruc_otro(f.get("ruc"))
        if p:
            conteo[p] = conteo.get(p, 0) + 1
        try:
            plazo = int(float(f.get("plazo_dias") or 0))
        except ValueError:
            plazo = 0
        termino = TERMINOS.get(plazo)
        if plazo and not termino:
            conteo[f"plazo_{plazo}_sin_termino"] = conteo.get(f"plazo_{plazo}_sin_termino", 0) + 1
        nums, ptel = telefonos(f.get("telefono"), f.get("telefono2"))
        for x in ptel:
            conteo[x] = conteo.get(x, 0) + 1
        tel, movil = (nums + [None, None])[:2]
        if ruc or termino or tel:
            cli.append({"sage_id": sid, "otro": ruc, "termino": termino, "tel": tel, "movil": movil})
    base = json.dumps(cli, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return {"huella": hashlib.sha256(base.encode("utf-8")).hexdigest()[:12], "clientes": cli, "conteo": conteo}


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
    c = plan["clientes"]
    print(f"Plan {plan['huella']} · {len(filas)} clientes en el CSV · {len(c)} con algo que poner · "
          f"RUC en «Otro» {sum(1 for x in c if x['otro'])} · "
          + " · ".join(f"{t} {sum(1 for x in c if x['termino'] == t)}" for t in TERMINOS.values())
          + f" · teléfono {sum(1 for x in c if x.get('tel'))} · móvil {sum(1 for x in c if x.get('movil'))}")
    for k, n in sorted(plan["conteo"].items()):
        print(f"  {k:28} {n}")
    print(f"Guardado en {salida} (600).")
    return 0


def modo_carga(args):
    import qbo_sandbox as qs  # URL fija del sandbox
    import crear_cuentas as cc

    plan = json.loads(fuera_del_repo(args.plan or CARPETA / "plan.json").read_text(encoding="utf-8"))
    cli = plan["clientes"]
    if args.modo == "muestra":
        if not 1 <= args.n <= 100:
            print("ERROR: --n va de 1 a 100 (es una muestra).", file=sys.stderr)
            return 2
        con_t = [x for x in cli if x["termino"]][: max(1, args.n // 4)]
        cli = con_t + [x for x in cli if not x["termino"]][: args.n - len(con_t)]
    try:
        cfg = qs.leer_config()
        realm = qs.cargar_tokens(cfg["token_file"])["realm_id"]
        if realm != cfg["realm_esperado"] or realm == qs.SANDBOX_REALM_ID:
            print("ERROR: solo en el sandbox vacío (897a). No se hace nada.", file=sys.stderr)
            return 2
        terminos = {}
        for nombre, dias in ((v, k) for k, v in TERMINOS.items()):
            def buscar(n=nombre):
                q = f"select * from Term where Name = '{n}'"
                return qs.api_get(cfg, cc._url(realm, "query", query=q)).get("QueryResponse", {}).get("Term", [])
            hay = buscar()
            if not hay:
                try:
                    publicar(cfg, cc._url(realm, "term"), {"Name": nombre, "DueDays": dias}, qs, cc)
                except qs.ErrorQBO as e:
                    print(f"  Término {nombre}: respuesta de error ({error(e)}); se busca por nombre")
                hay = buscar()
            if len(hay) != 1 or hay[0].get("DueDays") != dias:
                print(f"ERROR: el término «{nombre}» no quedó único y con {dias} días.", file=sys.stderr)
                return 1
            terminos[nombre] = hay[0]["Id"]
        clientes = leer_todo(cfg, realm, qs, cc, "Customer", "where Active in (true, false)")
    except qs.ErrorQBO as e:
        print("ERROR: " + error(e), file=sys.stderr)
        return getattr(e, "exit_code", 2)

    ids = por_marca(clientes, "Notes")
    por_id = {r["Id"]: r for r in clientes}
    hechos, ya, sin, errores, malos = [], 0, 0, 0, 0
    for i, x in enumerate(cli):
        if i and i % 500 == 0:
            print(f"  ... {i} de {len(cli)}", flush=True)
        if x["sage_id"] not in ids:
            sin += 1
            continue
        qid = ids[x["sage_id"]]
        if qid is None:
            malos += 1
            print(f"  {i + 1:5}: su marca está en más de un cliente de QBO; no se toca")
            continue
        r = por_id[qid]
        cambio = {}
        if x["otro"] and (r.get("AlternatePhone") or {}).get("FreeFormNumber") != x["otro"]:
            cambio["AlternatePhone"] = {"FreeFormNumber": x["otro"]}
        if x["termino"] and (r.get("SalesTermRef") or {}).get("value") != terminos[x["termino"]]:
            cambio["SalesTermRef"] = {"value": terminos[x["termino"]]}
        for campo, k in (("PrimaryPhone", "tel"), ("Mobile", "movil")):
            if x.get(k) and (r.get(campo) or {}).get("FreeFormNumber") != x[k]:
                cambio[campo] = {"FreeFormNumber": x[k]}
        if not cambio:
            ya += 1
            hechos.append((i, x, qid))
            continue
        try:
            publicar(cfg, cc._url(realm, "customer"),
                     dict(cambio, Id=qid, SyncToken=r["SyncToken"], sparse=True), qs, cc)
        except qs.ErrorQBO as e:
            errores += 1
            print(f"  {i + 1:5}: ERROR de la API: {error(e)}")
            continue
        hechos.append((i, x, qid))

    try:
        actuales = {r["Id"]: r for r in leer_todo(cfg, realm, qs, cc, "Customer", "where Active in (true, false)")}
    except qs.ErrorQBO as e:
        print("ERROR al releer: " + error(e), file=sys.stderr)
        return 1
    for i, x, qid in hechos:
        r = actuales.get(qid) or {}
        dif = []
        if x["otro"] and (r.get("AlternatePhone") or {}).get("FreeFormNumber") != x["otro"]:
            dif.append("Otro")
        if x["termino"] and (r.get("SalesTermRef") or {}).get("value") != terminos[x["termino"]]:
            dif.append("término")
        for campo, nom, k in (("PrimaryPhone", "teléfono", "tel"), ("Mobile", "móvil", "movil")):
            if x.get(k) and (r.get(campo) or {}).get("FreeFormNumber") != x[k]:
                dif.append(nom)
        if dif:
            malos += 1
            print(f"  {i + 1:5}: QBO guardó distinto {', '.join(dif)}")
    print(f"Sandbox · clientes_fe · plan {plan['huella']} · lote {len(cli)} · actualizados {len(hechos) - ya} · "
          f"ya estaban {ya} · sin cliente con marca en QBO {sin} · con problema {malos} · errores de la API {errores}")
    print("  Revisar en QBO un cliente con RUC: debe verse en «Otro» (así lo lee eFactura) y su plazo en «Términos».")
    if not hechos:  # H4 de Astra: cero clientes reconocidos no es «todo bien»
        print("ERROR: no se reconoció ningún cliente del plan en QBO (¿marcas borradas o plan de otra carga?).",
              file=sys.stderr)
        return 1
    return 0 if not (malos or errores or sin) else 1


def main():
    p = argparse.ArgumentParser(description="Plazo de crédito y RUC en «Otro» de los clientes (ensayo en sandbox)")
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
