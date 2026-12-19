#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
marcas.py · Al TERMINAR la carga: guarda la correspondencia Sage ↔ QBO y borra las marcas técnicas (ENSAYO, 897a)

    python3 qbo/marcas.py muestra [--n 20] | todos

Decisión de Isaac (18 dic 2026, opción 1): el equipo debe ver las fichas limpias. Las marcas «MIG <huella>
<IdSage>» sirven a los cargadores para reconocer lo suyo y no duplicar; se usan durante la carga y se borran
al final. Antes de tocar nada se escribe ~/.qsp-qbo/correspondencias-sandbox-<realm>.csv (600) con
entidad, Id de Sage, Id de QBO, huella del plan y la línea FISCAL que se va a borrar. El archivo solo crece
(O_APPEND + fsync); una fila que ya está no se repite (auditoría del 19 dic, B4).

- Clientes con marca MIG: de Notes se quitan la marca y la línea «FISCAL|…» que puso la migración (DV, tipo
  y ubicación quedan en los planes y en el CDP). El resto de las notas se conserva. A un cliente sin marca
  MIG no se le toca nada.
- Proveedores: se vacía AcctNum si solo tiene la marca MIG.

Correr SOLO como último paso. Con «todos» sin errores deja el candado ~/.qsp-qbo/marcas-borradas-<realm>:
desde ahí crear_cuentas.api_post (por donde escriben todos los cargadores) se niega a escribir en esa
empresa, y marcas.py tampoco vuelve a correr. Solo sandbox. Imprime conteos, nunca datos.
Exit codes: 0 = OK · 1 = diferencias o errores de la API · 2 = error de uso o de entorno.
"""

import argparse
import csv
import io
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from clientes import escribir_privado  # noqa: E402
from saldos import MARCA, error, leer_todo, publicar  # noqa: E402

BASE = Path.home() / ".qsp-qbo"


def notas_limpias(texto):
    lineas = (texto or "").splitlines()
    quedan = [x for x in lineas if not MARCA.match(x.strip()) and not x.strip().startswith("FISCAL|")]
    return "\n".join(quedan).strip(), len(quedan) != len(lineas)


def marca_de(r, ent):
    """(huella, IdSage) de la marca MIG del registro, o None."""
    campo = r.get("Notes") if ent == "Customer" else r.get("AcctNum")
    for x in (campo or "").splitlines():
        m = MARCA.match(x.strip())
        if m:
            return x.strip().split(" ")[1], m.group(1)
    return None


def fiscal_de(r):
    return next((x.strip() for x in (r.get("Notes") or "").splitlines() if x.strip().startswith("FISCAL|")), "")


def anadir(ruta, filas):
    """Añade sin reescribir: abre con O_APPEND (600) y hace fsync. No repite filas que ya están."""
    vistas = set()
    if ruta.exists():
        with open(ruta, newline="", encoding="utf-8") as fh:
            vistas = {tuple(f[:3]) for f in csv.reader(fh)}
    nuevas = [f for f in filas if tuple(f[:3]) not in vistas]
    buf = io.StringIO()
    w = csv.writer(buf)
    if not vistas:
        w.writerow(("entidad", "sage_id", "qbo_id", "huella", "fiscal"))
    w.writerows(nuevas)
    fd = os.open(ruta, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
    try:
        os.write(fd, buf.getvalue().encode("utf-8"))
        os.fsync(fd)
    finally:
        os.close(fd)
    os.chmod(ruta, 0o600)
    return len(nuevas), len(filas) - len(nuevas)


def main():
    p = argparse.ArgumentParser(description="Correspondencias y limpieza de marcas (último paso del ensayo)")
    p.add_argument("modo", choices=("muestra", "todos"))
    p.add_argument("--n", type=int, default=20)
    args = p.parse_args()
    if args.modo == "muestra" and not 1 <= args.n <= 100:
        print("ERROR: --n va de 1 a 100 (es una muestra).", file=sys.stderr)
        return 2
    import qbo_sandbox as qs  # URL fija del sandbox
    import crear_cuentas as cc

    try:
        cfg = qs.leer_config()
        realm = qs.cargar_tokens(cfg["token_file"])["realm_id"]
        if realm != cfg["realm_esperado"] or realm == qs.SANDBOX_REALM_ID:
            print("ERROR: solo en el sandbox vacío (897a). No se hace nada.", file=sys.stderr)
            return 2
        if cc.candado_marcas(realm).exists():
            print("ERROR: las marcas de esta empresa ya se borraron. No se hace nada.", file=sys.stderr)
            return 2
        regs = {ent: leer_todo(cfg, realm, qs, cc, ent, "where Active in (true, false)")
                for ent in ("Customer", "Vendor")}
    except qs.ErrorQBO as e:
        print("ERROR: " + error(e), file=sys.stderr)
        return getattr(e, "exit_code", 2)

    # 1) Correspondencias, antes de tocar nada.
    filas = [(ent, marca_de(r, ent)[1], r["Id"], marca_de(r, ent)[0], fiscal_de(r) if ent == "Customer" else "")
             for ent, rs in regs.items() for r in rs if marca_de(r, ent)]
    ruta = BASE / f"correspondencias-sandbox-{realm}.csv"
    try:
        nuevas, repetidas = anadir(ruta, filas)
    except OSError as e:
        print(f"ERROR: no se pudo guardar la correspondencia ({e.__class__.__name__}). No se borra nada.",
              file=sys.stderr)
        return 2
    print(f"Correspondencias: {nuevas} filas añadidas, {repetidas} ya estaban, en {ruta} (600).")

    # 2) Limpieza.
    pend = []
    for r in regs["Customer"]:
        if not marca_de(r, "Customer"):  # solo fichas de la migración
            continue
        nuevas, cambia = notas_limpias(r.get("Notes"))
        if cambia:
            pend.append(("Customer", r, {"Notes": nuevas}))
    for r in regs["Vendor"]:
        if MARCA.match((r.get("AcctNum") or "").strip()):
            pend.append(("Vendor", r, {"AcctNum": ""}))
    if args.modo == "muestra":
        pend = [x for x in pend if x[0] == "Customer"][: args.n - 2] + [x for x in pend if x[0] == "Vendor"][:2]
    errores, hechos = 0, []
    for i, (ent, r, cambio) in enumerate(pend):
        if i and i % 500 == 0:
            print(f"  ... {i} de {len(pend)}", flush=True)
        try:
            publicar(cfg, cc._url(realm, ent.lower()), dict(cambio, Id=r["Id"], SyncToken=r["SyncToken"], sparse=True),
                     qs, cc)
            hechos.append((ent, r["Id"]))
        except qs.ErrorQBO as e:
            errores += 1
            print(f"  {ent} {r['Id']}: ERROR de la API: {error(e)}")

    try:
        actuales = {ent: {r["Id"]: r for r in leer_todo(cfg, realm, qs, cc, ent, "where Active in (true, false)")}
                    for ent in ("Customer", "Vendor")}
    except qs.ErrorQBO as e:
        print("ERROR al releer: " + error(e), file=sys.stderr)
        return 1
    quedan = sum(1 for ent, qid in hechos if marca_de(actuales[ent].get(qid, {}), ent)
                 or "FISCAL|" in (actuales[ent].get(qid, {}).get("Notes") or ""))
    total = sum(1 for ent, rs in actuales.items() for r in rs.values() if marca_de(r, ent))
    print(f"Sandbox · marcas · limpiados {len(hechos)} (clientes {sum(1 for e, _ in hechos if e == 'Customer')}, "
          f"proveedores {sum(1 for e, _ in hechos if e == 'Vendor')}) · con marca aún tras limpiar {quedan} · "
          f"errores de la API {errores} · marcas que quedan en la empresa {total}")
    if args.modo == "todos" and not (quedan or errores or total):
        escribir_privado(cc.candado_marcas(realm), f"marcas borradas; correspondencias en {ruta.name}\n")
        print("  Candado puesto: ningún cargador vuelve a escribir en esta empresa.")
    return 0 if not (quedan or errores) else 1


if __name__ == "__main__":
    sys.exit(main())
