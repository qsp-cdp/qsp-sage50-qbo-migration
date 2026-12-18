#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
marcas.py · Al TERMINAR la carga: guarda la correspondencia Sage ↔ QBO y borra las marcas técnicas (ENSAYO, 897a)

    python3 qbo/marcas.py muestra [--n 20] | todos

Decisión de Isaac (18 dic 2026, opción 1): el equipo debe ver las fichas limpias. Las marcas «MIG <huella>
<IdSage>» sirven a los cargadores para reconocer lo suyo y no duplicar; se usan durante la carga y se borran
al final. Antes de tocar nada se escribe ~/.qsp-qbo/correspondencias-sandbox-<realm>.csv (600) con
entidad, Id de Sage e Id de QBO de todo lo marcado; se añade, nunca se reescribe.

- Clientes: de Notes se quitan la marca MIG y la línea «FISCAL|…» de cargas anteriores (DV, tipo y ubicación
  quedan en los planes y en el CDP). El resto de las notas se conserva.
- Proveedores: se vacía AcctNum si solo tiene la marca MIG.

Correr SOLO como último paso: después, los cargadores ya no reconocen por marca (habría que leer el archivo
de correspondencias). Solo sandbox. Imprime conteos, nunca datos.
Exit codes: 0 = OK · 1 = diferencias o errores de la API · 2 = error de uso o de entorno.
"""

import argparse
import csv
import io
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
    campo = r.get("Notes") if ent == "Customer" else r.get("AcctNum")
    for x in (campo or "").splitlines():
        m = MARCA.match(x.strip())
        if m:
            return m.group(1)
    return None


def main():
    p = argparse.ArgumentParser(description="Correspondencias y limpieza de marcas (último paso del ensayo)")
    p.add_argument("modo", choices=("muestra", "todos"))
    p.add_argument("--n", type=int, default=20)
    args = p.parse_args()
    import qbo_sandbox as qs  # URL fija del sandbox
    import crear_cuentas as cc

    try:
        cfg = qs.leer_config()
        realm = qs.cargar_tokens(cfg["token_file"])["realm_id"]
        if realm != cfg["realm_esperado"] or realm == qs.SANDBOX_REALM_ID:
            print("ERROR: solo en el sandbox vacío (897a). No se hace nada.", file=sys.stderr)
            return 2
        regs = {ent: leer_todo(cfg, realm, qs, cc, ent, "where Active in (true, false)")
                for ent in ("Customer", "Vendor")}
    except qs.ErrorQBO as e:
        print("ERROR: " + error(e), file=sys.stderr)
        return getattr(e, "exit_code", 2)

    # 1) Correspondencias, antes de tocar nada.
    filas = [(ent, marca_de(r, ent), r["Id"]) for ent, rs in regs.items() for r in rs if marca_de(r, ent)]
    ruta = BASE / f"correspondencias-sandbox-{realm}.csv"
    previas = ruta.read_text(encoding="utf-8") if ruta.exists() else "entidad,sage_id,qbo_id\n"
    buf = io.StringIO()
    csv.writer(buf).writerows(filas)
    escribir_privado(ruta, previas + buf.getvalue())
    print(f"Correspondencias: {len(filas)} filas añadidas a {ruta} (600).")

    # 2) Limpieza.
    pend = []
    for r in regs["Customer"]:
        nuevas, cambia = notas_limpias(r.get("Notes"))
        if cambia:
            pend.append(("Customer", r, {"Notes": nuevas}))
    for r in regs["Vendor"]:
        if MARCA.match((r.get("AcctNum") or "").strip()):
            pend.append(("Vendor", r, {"AcctNum": ""}))
    if args.modo == "muestra":
        if not 1 <= args.n <= 100:
            print("ERROR: --n va de 1 a 100 (es una muestra).", file=sys.stderr)
            return 2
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
    return 0 if not (quedan or errores) else 1


if __name__ == "__main__":
    sys.exit(main())
