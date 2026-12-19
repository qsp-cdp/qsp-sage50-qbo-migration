#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
clientes.py · Plan de clientes para QBO y ensayo de carga en la empresa de PRUEBAS

Paso B2 del plan de acción v2 (docs/plan-de-accion.md). Dos modos:

    python3 qbo/clientes.py plan --entrada ARRANQUE.csv --salida PLAN.json --copia-esperada AAAA-MM-DD
        Fuera de línea, sin red. Lee la lista corta (salida de scripts/clientes_arranque.sql) y arma
        un cliente de QBO por fila: nombre único, correo, teléfonos en formato 999-9999 / 9999-9999,
        dirección y el RUC en «Otro» (AlternatePhone), donde lo lee eFactura. Las notas solo llevan la
        marca «MIG <huella> <IdSage>», que qbo/marcas.py borra al terminar (Isaac, 18 dic). DV, tipo y
        ubicación DGI quedan en el plan (y en el CDP). Imprime solo conteos, nunca datos de clientes.

    python3 qbo/clientes.py todos --plan PLAN.json     (ensayo general: el plan entero, igual que muestra)
    python3 qbo/clientes.py muestra --plan PLAN.json --n 30
        Solo sandbox. Crea N clientes repartidos por todo el plan, los relee y compara campo por
        campo. Prueba además la idempotencia (P6): reenvía el primero con el mismo requestid y exige
        que QBO devuelva el mismo Id sin duplicarlo. Repetir no duplica: lo que ya existe con la
        marca del plan cuenta como hecho.

El plan y el diario llevan datos personales: van fuera del repo (por defecto ~/.qsp-qbo/clientes/).
No hay modo para la empresa real: eso va en el motor común con candados (PR-M), auditado.
Exit codes: 0 = OK · 1 = bloqueos, diferencias o errores de la API · 2 = error de uso o de entorno.
"""

import argparse
import csv
import hashlib
import json
import os
import re
import sys
import time
import unicodedata
import uuid
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
CARPETA = Path.home() / ".qsp-qbo" / "clientes"
TIPOS = {"J", "F", "N", "G", "E"}  # como vienen de Sage (customfield3); su traducción a la DGI no se decide aquí
CORREO = re.compile(r"^[A-Za-z0-9._%+'\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")  # solo ASCII: QBO rechaza tildes (error 2210, ensayo del 16 dic)
UBICACION = re.compile(r"^\d{1,2}-\d{1,2}-\d{1,2}$")  # provincia-distrito-corregimiento
MAX = {"DisplayName": 500, "CompanyName": 100, "correo": 100, "telefono": 30, "Line": 500, "City": 255,
       "PostalCode": 30, "Notes": 2000}


PAUSA_S = 0.2              # entre escrituras: el límite de Intuit es ~500 peticiones por minuto
ESPERAS_429 = (5, 15, 45)  # reintentos ante HTTP 429 (mismo patrón que limpiar_empresa.py)


def publicar(cfg, url, cuerpo, qs, cc):
    """POST con pausa y reintento ante HTTP 429 (QBO rechazó la petición: no la procesó).
    Ante cualquier otra respuesta dudosa el que llama busca el registro; nunca reenvía."""
    for espera in ESPERAS_429 + (None,):
        time.sleep(PAUSA_S)
        try:
            return cc.api_post(cfg, url, cuerpo)
        except qs.ErrorQBO as e:
            if getattr(e, "status", None) != 429 or espera is None:
                raise
            print(f"  HTTP 429: espero {espera} s", flush=True)
            time.sleep(espera)


def limpio(v):
    """Sin caracteres de control ni espacios repetidos; vacío -> None."""
    if v is None:
        return None
    v = "".join(" " if unicodedata.category(c).startswith("C") else c for c in str(v))
    v = re.sub(r"\s+", " ", v).strip()
    return v or None


def ruc_util(v):
    """Los RUC en ceros (00-00-00) son marcadores de Sage: se tratan como sin RUC."""
    v = limpio(v)
    return None if v is None or re.fullmatch(r"[0\-\s.]+", v) else v


DV_FINAL = re.compile(r"\s*D\.?\s*V\.?\s*[:#]?\s*\d{1,2}\s*$", re.IGNORECASE)
MAX_OTRO = 30


def ruc_otro(v):
    """RUC para el campo «Otro» (AlternatePhone), donde lo lee eFactura: con guiones como en la DGI, sin DV ni
    otro texto (correo de eFactura del 18 dic). Devuelve (ruc o None, problema o None)."""
    r = DV_FINAL.sub("", limpio(v) or "").strip().strip("-").strip()  # sin guion colgando (Gemini, 19 dic)
    if not r or not re.search(r"[1-9]", r):
        return None, "sin_ruc_o_en_ceros"
    if len(r) > MAX_OTRO:
        return None, "ruc_demasiado_largo"
    return r, None


def telefonos(*valores):
    """Números en el formato que acepta eFactura (999-9999 o 9999-9999; si no, lo ignora). Separa varios números
    por «/», «,» o «;», quita extensiones y descarta trozos de menos de 7 cifras. Devuelve (lista, problemas)."""
    nums, prob = [], set()
    for v in valores:
        for parte in re.split(r"[/,;]| y ", limpio(v) or ""):
            if re.search(r"ext", parte, re.IGNORECASE):
                prob.add("telefono_con_extension")
                parte = re.split(r"ext", parte, flags=re.IGNORECASE)[0]
            d = re.sub(r"\D", "", parte)
            if len(d) in (10, 11) and d.startswith("507"):  # prefijo de país de Panamá (Gemini, 19 dic)
                d = d[3:]
            if len(d) == 7:
                n = f"{d[:3]}-{d[3:]}"
            elif len(d) == 8:
                n = f"{d[:4]}-{d[4:]}"
            elif len(d) > 8:
                prob.add("telefono_no_panameno_o_largo")
                n = parte.strip()[:MAX["telefono"]]
            else:
                continue
            if n not in nums:
                nums.append(n)
    if len(nums) > 2:
        prob.add("telefono_mas_de_dos")
    return nums, prob


def correos(v):
    partes = [p for p in re.split(r"[;,\s]+", limpio(v) or "") if p]
    validos = [p for p in partes if CORREO.match(p)]
    return validos, len(partes) - len(validos)


def cliente(fila):
    """Una fila del CSV -> cliente del plan (cuerpo para QBO + datos fiscales + problemas)."""
    prob = []
    nombre = limpio(fila.get("nombre"))
    if not nombre:
        prob.append("sin_nombre")
        nombre = f"Cliente Sage {fila['sage_id']}"
    if ":" in nombre:
        prob.append("nombre_con_dos_puntos")
    validos, malos = correos(fila.get("correo"))
    correo = ", ".join(validos) or None
    if malos:
        prob.append("correo_invalido")
    if correo and len(correo) > MAX["correo"]:
        prob.append("correo_largo")
        correo = validos[0]
    nums, ptel = telefonos(fila.get("telefono"), fila.get("telefono2"))
    prob += sorted(ptel)
    tel, tel2 = (nums + [None, None])[:2]
    if not correo and not tel and not tel2:
        prob.append("sin_correo_ni_telefono")  # el CDP exige uno de los dos

    en_copia = str(fila.get("en_copia_completa", "")).lower() in ("t", "true", "1")
    ruc, dv = ruc_util(fila.get("ruc")), limpio(fila.get("dv"))
    tipo = (limpio(fila.get("tipo")) or "").upper() or None
    cp = limpio(fila.get("codigo_postal"))
    ubic = cp if cp and UBICACION.match(cp) else None
    if str(fila.get("por_factura_posterior", "")).lower() in ("t", "true", "1"):
        prob.append("revisar_factura_posterior_al_corte")
    if not en_copia:
        prob.append("sin_copia_completa")  # creado después de la última copia de Sage: sin fiscales ni dirección
    if not ruc:
        prob.append("sin_ruc")
    elif not dv:
        prob.append("ruc_sin_dv")
    if tipo and tipo not in TIPOS:
        prob.append("tipo_desconocido")
    if not tipo:
        prob.append("sin_tipo")
    if ruc and not ubic:
        prob.append("contribuyente_sin_ubicacion_dgi")

    linea1, linea2 = limpio(fila.get("linea1")), limpio(fila.get("linea2"))
    if linea2 and not linea1:  # QBO descarta Line2 si no hay Line1 (28 casos en el ensayo del 16 dic)
        linea1, linea2 = linea2, None
    if not linea1:
        prob.append("sin_direccion")
    dire = {k: v for k, v in {"Line1": linea1, "Line2": linea2, "City": limpio(fila.get("ciudad")),
                              "CountrySubDivisionCode": limpio(fila.get("provincia")),
                              "PostalCode": cp, "Country": limpio(fila.get("pais"))}.items() if v}
    for k, v in dire.items():
        if len(v) > MAX.get(k, MAX["Line"]):
            prob.append("direccion_larga")
            break

    fiscal = {"ruc": ruc, "dv": dv, "tipo": tipo, "ubicacion": ubic}
    # Notas limpias (Isaac, 18 dic): sin línea FISCAL; DV, tipo y ubicación quedan en el plan y en el CDP. La
    # marca MIG se añade abajo y se borra al final de la carga con qbo/marcas.py.
    cuerpo = {"DisplayName": nombre[:MAX["DisplayName"]], "CompanyName": nombre[:MAX["CompanyName"]]}
    otro, _ = ruc_otro(fila.get("ruc"))
    if otro:
        cuerpo["AlternatePhone"] = {"FreeFormNumber": otro}
    if len(nombre) > MAX["CompanyName"]:
        prob.append("nombre_largo")
    if correo:
        cuerpo["PrimaryEmailAddr"] = {"Address": correo}
    if tel:
        cuerpo["PrimaryPhone"] = {"FreeFormNumber": tel}
    if tel2:
        cuerpo["Mobile"] = {"FreeFormNumber": tel2}
    if dire:
        cuerpo["BillAddr"] = dire
    return {"sage_id": fila["sage_id"], "cuerpo": cuerpo, "fiscal": fiscal, "problemas": sorted(set(prob))}


def armar_plan(filas):
    clientes = [cliente(f) for f in filas]
    # Nombres únicos (QBO exige DisplayName único entre clientes, proveedores y empleados, sin importar
    # mayúsculas). Los repetidos no se fusionan aquí (eso lo firma Isaac): llevan el Id de Sage.
    grupos = {}
    for c in clientes:
        grupos.setdefault(c["cuerpo"]["DisplayName"].casefold(), []).append(c)
    for grupo in grupos.values():
        if len(grupo) > 1:
            for c in grupo:
                sufijo = f" [{c['sage_id']}]"
                c["cuerpo"]["DisplayName"] = c["cuerpo"]["DisplayName"][:MAX["DisplayName"] - len(sufijo)] + sufijo
                c["problemas"] = sorted(set(c["problemas"]) | {"nombre_repetido_pendiente_fusion"})
    finales = {}
    for c in clientes:
        finales.setdefault(c["cuerpo"]["DisplayName"].casefold(), []).append(c)
    for grupo in finales.values():
        if len(grupo) > 1:  # el sufijo chocó con un nombre literal: se bloquean todos los del grupo
            for c in grupo:
                c["problemas"] = sorted(set(c["problemas"]) | {"bloqueo_nombre_duplicado"})
    base = json.dumps(clientes, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    huella = hashlib.sha256(base.encode("utf-8")).hexdigest()[:12]
    for c in clientes:
        c["cuerpo"]["Notes"] = f"MIG {huella} {c['sage_id']}"
        if len(c["cuerpo"]["Notes"]) > MAX["Notes"]:
            c["problemas"] = sorted(set(c["problemas"]) | {"bloqueo_notas_largas"})
    return {"huella": huella, "clientes": clientes}


def fuera_del_repo(ruta):
    ruta = Path(ruta).expanduser().resolve()
    if ruta == RAIZ or RAIZ in ruta.parents:
        raise SystemExit(f"ERROR: {ruta} está dentro del repo; el plan lleva datos personales. Usa {CARPETA}.")
    return ruta


def escribir_privado(ruta, texto, modo="w"):
    """Crea o abre el archivo con permisos 600 desde el inicio, en una carpeta 700 fuera del repo."""
    ruta = fuera_del_repo(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True, mode=0o700)  # una carpeta que ya existe se deja como está
    flags = os.O_WRONLY | os.O_CREAT | (os.O_APPEND if modo == "a" else os.O_TRUNC)
    fd = os.open(ruta, flags, 0o600)
    os.fchmod(fd, 0o600)
    with os.fdopen(fd, modo, encoding="utf-8") as fh:
        fh.write(texto)
    return ruta


def revisar_manifiesto(entrada, copia_esperada):
    """Si qbo/extraer.py dejó un manifiesto junto al CSV, el CSV debe ser exactamente ese y de la copia esperada.
    Devuelve un texto de error o None. Sin manifiesto (datos sintéticos) solo se avisa."""
    man = entrada.with_name(entrada.name.rsplit(".", 1)[0] + ".manifiesto.json")
    if not man.exists():
        print("Aviso: el CSV no tiene manifiesto de qbo/extraer.py (válido solo para datos sintéticos).")
        return None
    m = json.loads(man.read_text(encoding="utf-8"))
    if m.get("csv_sha256") != hashlib.sha256(entrada.read_bytes()).hexdigest():
        return "el CSV no coincide con su manifiesto (se editó o es de otra extracción)"
    if m.get("copia_completa_de") != [copia_esperada]:
        return f"el manifiesto dice copia {m.get('copia_completa_de')} y se esperaba {copia_esperada}"
    print(f"Manifiesto OK: {m.get('filas')} filas, extraído {m.get('extraido_utc')}.")
    return None


def modo_plan(args):
    entrada = fuera_del_repo(args.entrada)
    salida = fuera_del_repo(args.salida)
    with open(entrada, newline="", encoding="utf-8") as fh:
        filas = list(csv.DictReader(fh))
    ids = [f.get("sage_id") for f in filas]
    if not filas or None in ids or len(set(ids)) != len(ids):
        print("ERROR: el CSV está vacío, no trae sage_id o lo repite.", file=sys.stderr)
        return 2
    copia = {f.get("copia_completa_de") for f in filas} - {None, ""}
    if copia != {args.copia_esperada}:
        # Candado pedido por los tres consultores (16 dic): con una extracción vieja o mezclada no se arma plan.
        print(f"ERROR: el CSV trae la copia {', '.join(sorted(copia)) or 'ninguna'} y se esperaba "
              f"{args.copia_esperada}. No se arma el plan.", file=sys.stderr)
        return 2
    error = revisar_manifiesto(entrada, args.copia_esperada)
    if error:
        print(f"ERROR: {error}. No se arma el plan.", file=sys.stderr)
        return 2
    sin_copia = sum(1 for f in filas if str(f.get("en_copia_completa", "")).lower() not in ("t", "true", "1"))
    if sin_copia > args.max_sin_copia:
        print(f"ERROR: {sin_copia} clientes sin copia completa (máximo permitido {args.max_sin_copia}). "
              "La extracción está incompleta o es vieja; no se arma el plan.", file=sys.stderr)
        return 2
    print(f"Copia completa de Sage: {args.copia_esperada} · sin copia completa: {sin_copia} (máximo {args.max_sin_copia}).")
    plan = armar_plan(filas)
    plan["entrada"] = {"sha256": hashlib.sha256(entrada.read_bytes()).hexdigest(), "filas": len(filas),
                       "copia_completa_de": args.copia_esperada}
    escribir_privado(salida, json.dumps(plan, ensure_ascii=False, indent=1))
    conteo = {}
    for c in plan["clientes"]:
        for p in c["problemas"]:
            conteo[p] = conteo.get(p, 0) + 1
    limpios = sum(1 for c in plan["clientes"] if not c["problemas"])
    print(f"Plan {plan['huella']} · {len(plan['clientes'])} clientes · {limpios} sin ninguna observación")
    for p, n in sorted(conteo.items(), key=lambda x: -x[1]):
        print(f"  {p:38} {n}")
    bloqueos = sum(n for p, n in conteo.items() if p.startswith("bloqueo"))
    print(f"Guardado en {salida} (600). Bloqueos: {bloqueos}.")
    return 1 if bloqueos else 0


# ---------------------------------------------------------------------------
# Ensayo en el sandbox
# ---------------------------------------------------------------------------
def nombres_ocupados(cfg, realm, qs, cc):
    """DisplayName de clientes, proveedores y empleados, activos e inactivos, en minúsculas."""
    ocupados = {}
    for ent in ("Customer", "Vendor", "Employee"):
        inicio = 1
        while True:
            q = (f"select * from {ent} where Active in (true, false) "
                 f"startposition {inicio} maxresults 1000")
            lote = qs.api_get(cfg, cc._url(realm, "query", query=q)).get("QueryResponse", {}).get(ent, [])
            for r in lote:
                ocupados[r["DisplayName"].casefold()] = (ent, r)
            if len(lote) < 1000:
                break
            inicio += 1000
    return ocupados


def leer_cliente(cfg, realm, qs, cc, cid):
    return qs.api_get(cfg, cc._url(realm, f"customer/{cid}"))["Customer"]


def sin_datos(e):
    """Resumen de un error de la API sin los valores enviados (QBO los repite en el mensaje: un correo, un
    nombre). Solo códigos y campos; el texto completo no se imprime."""
    t = str(e)
    codigos = sorted(set(re.findall(r'"code"\s*:\s*"?(\w+)', t)))
    campos = sorted(set(re.findall(r'"element"\s*:\s*"([^"]{0,60})"', t)))
    http = re.search(r"\b(4\d\d|5\d\d)\b", t)
    return (f"HTTP {http.group(1) if http else '?'} · código {', '.join(codigos) or '?'} · "
            f"campo {', '.join(campos) or '?'}")


def como_difiere(a, b):
    """Cómo difieren dos textos sin mostrar su contenido: largos y, en la primera diferencia, el código
    Unicode de cada lado (U+000A es salto de línea, U+000D retorno, U+00A0 espacio duro)."""
    if not isinstance(a, str) or not isinstance(b, str):
        return f"esperado {type(a).__name__}, QBO {type(b).__name__}"
    i = next((k for k, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
    cp = lambda t: f"U+{ord(t[i]):04X}" if i < len(t) else "fin"  # noqa: E731
    return f"largo {len(a)} y {len(b)}, primera diferencia en {i}: {cp(a)} y {cp(b)}"


def diferencias(esperado, real, detalle=False):
    """Campos del cuerpo enviado que QBO no guardó igual (con detalle sin datos si se pide)."""
    dif = []
    for k, v in esperado.items():
        r = real.get(k)
        if isinstance(v, dict):
            for kk, vv in v.items():
                rr = (r or {}).get(kk)
                if rr != vv:
                    dif.append(f"{k}.{kk}" + (f" ({como_difiere(vv, rr)})" if detalle else ""))
        elif r != v:
            dif.append(k + (f" ({como_difiere(v, r)})" if detalle else ""))
    return dif


def modo_muestra(args):
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import qbo_sandbox as qs  # URL fija del sandbox
    import crear_cuentas as cc

    plan = json.loads(fuera_del_repo(args.plan).read_text(encoding="utf-8"))
    huella, todos = plan["huella"], plan["clientes"]
    if args.modo == "todos":
        muestra = todos  # ensayo general: el plan entero, solo en un sandbox
    else:
        if not 1 <= args.n <= 100:
            print("ERROR: --n va de 1 a 100 (es una muestra).", file=sys.stderr)
            return 2
        paso = max(1, len(todos) // args.n)
        muestra = todos[::paso][:args.n]  # repartida por todo el plan, determinista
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

    diario = escribir_privado(CARPETA / f"diario-sandbox-{realm}-{huella}.jsonl", "", "a")  # uno por empresa
    hechos, errores, malos, ya = [], 0, 0, 0
    with open(diario, "a", encoding="utf-8") as dj:
        for i, c in enumerate(muestra):
            if i and i % 200 == 0:
                print(f"  ... {i} de {len(muestra)}", flush=True)
            cuerpo, sid = c["cuerpo"], c["sage_id"]
            if any(p.startswith("bloqueo") for p in c["problemas"]):
                print(f"  {i + 1:3} bloqueo del plan: no se crea")
                malos += 1
                continue
            previo = ocupados.get(cuerpo["DisplayName"].casefold())
            if previo:
                ent, r = previo
                propia = ent == "Customer" and f"MIG {huella} {sid}" in (r.get("Notes") or "").splitlines()
                if propia and r.get("Active", True):
                    ya += 1
                    hechos.append((c, r["Id"]))
                    continue
                motivo = "está inactivo" if propia else "sin la marca exacta del plan"
                print(f"  {i + 1:3} bloqueo: el nombre ya lo usa un {ent} (Id {r['Id']}) {motivo}")
                malos += 1
                continue
            rid = str(uuid.uuid5(uuid.NAMESPACE_URL, f"qsp-mig/{huella}/{sid}"))
            url = cc._url(realm, "customer", requestid=rid)
            dj.write(json.dumps({"sage_id": sid, "requestid": rid, "va": True}) + "\n")
            dj.flush()
            creado = None
            try:
                creado = publicar(cfg, url, cuerpo, qs, cc).get("Customer")
            except qs.ErrorQBO as e:
                print(f"  {i + 1:3} respuesta de error ({sin_datos(e)}); se busca por nombre y marca")
            if not creado or "Id" not in creado:
                # Respuesta dudosa (error o 200 sin Customer): QBO pudo crearlo. Se busca, nunca se reenvía.
                try:
                    nq = cuerpo["DisplayName"].replace("\\", "\\\\").replace("'", "\\'")
                    hay = qs.api_get(cfg, cc._url(realm, "query", query=f"select * from Customer where DisplayName = '{nq}'"
                                     " and Active in (true, false)")).get("QueryResponse", {}).get("Customer", [])
                except qs.ErrorQBO:
                    hay = None
                hay = [r for r in (hay or []) if f"MIG {huella} {sid}" in (r.get("Notes") or "").splitlines()]
                if len(hay) != 1:
                    errores += 1
                    print(f"  {i + 1:3} ERROR: no quedó creado (o no se pudo comprobar)")
                    continue
                creado = hay[0]
            dj.write(json.dumps({"sage_id": sid, "requestid": rid, "qbo_id": creado["Id"]}) + "\n")
            dj.flush()
            hechos.append((c, creado["Id"]))

    actuales = {r["Id"]: r for ent, r in nombres_ocupados(cfg, realm, qs, cc).values() if ent == "Customer"}
    for c, cid in hechos:
        dif = diferencias(c["cuerpo"], actuales.get(cid) or leer_cliente(cfg, realm, qs, cc, cid), True)
        if dif:
            malos += 1
            print(f"  Id {cid}: QBO guardó distinto {', '.join(dif)}")
    print(f"Sandbox · plan {huella} · muestra {len(muestra)} · creados {len(hechos) - ya} · ya estaban {ya} · "
          f"con problema {malos} · errores de la API {errores}. Diario: {diario}")
    return 0 if not malos and not errores else 1


def main():
    p = argparse.ArgumentParser(description="Plan de clientes para QBO y ensayo en el sandbox")
    sub = p.add_subparsers(dest="modo", required=True)
    a = sub.add_parser("plan")
    a.add_argument("--entrada", required=True)
    a.add_argument("--salida", default=str(CARPETA / "plan.json"))
    a.add_argument("--copia-esperada", required=True, help="fecha AAAA-MM-DD de la copia completa de Sage que debe traer el CSV")
    a.add_argument("--max-sin-copia", type=int, default=0,
                   help="clientes sin copia completa tolerados (0 en la carga oficial; más solo para ensayar con datos viejos)")
    b = sub.add_parser("muestra")
    b.add_argument("--plan", default=str(CARPETA / "plan.json"))
    b.add_argument("--n", type=int, default=30)
    t = sub.add_parser("todos", help="el plan entero; solo sandbox (ensayo general)")
    t.add_argument("--plan", default=str(CARPETA / "plan.json"))
    args = p.parse_args()
    return modo_plan(args) if args.modo == "plan" else modo_muestra(args)


if __name__ == "__main__":
    sys.exit(main())
