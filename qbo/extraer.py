#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
extraer.py · Corre las SQL de arranque del repo contra sage_qbo (solo lectura) y deja los CSV con manifiesto

    python3 qbo/extraer.py --que clientes|proveedores|cxc|cxp [--salida DIR]

Lo corre el usuario Unix `qbo-mig` del VPS (no `codex`), con el rol `qbo_mig_lector` de la base del CDP
(solo SELECT en sage_qbo; aprobado por Isaac el 16 dic 2026 tras consultar a Fable, Astra y Gemini).
La conexión sale de ~/.pg_service.conf (servicio `qbo_mig`, con sslmode=verify-full y el certificado raíz
de Supabase) y la clave de ~/.pgpass: nada de esto va en el
repo ni en la línea de comandos. Usa `psql` (postgresql-client).

Escribe en ~/.qsp-qbo/<que>/ (700): arranque.csv (600) y arranque.manifiesto.json con sha256 de la SQL
y del CSV, filas, copia completa de Sage y hora. Los cargadores (`plan --copia-esperada`) lo validan.
Exit codes: 0 = OK · 2 = error de uso, de entorno o de la consulta.
"""

import argparse
import csv
import hashlib
import io
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SQL = {"clientes": RAIZ / "scripts" / "clientes_arranque.sql",
       "proveedores": RAIZ / "scripts" / "proveedores_arranque.sql",
       "cxc": RAIZ / "scripts" / "cxc_arranque.sql",
       "cxp": RAIZ / "scripts" / "cxp_arranque.sql",
       "articulos": RAIZ / "scripts" / "articulos_arranque.sql",
       "apertura": RAIZ / "scripts" / "apertura_arranque.sql",
       "ordenes": RAIZ / "scripts" / "ordenes_arranque.sql",
       "diciembre": RAIZ / "scripts" / "diciembre_arranque.sql"}


def main():
    p = argparse.ArgumentParser(description="Extrae de sage_qbo los CSV de arranque (solo lectura)")
    p.add_argument("--que", required=True, choices=sorted(SQL))
    p.add_argument("--salida")
    args = p.parse_args()
    sql = SQL[args.que].read_text(encoding="utf-8")
    destino = Path(args.salida or Path.home() / ".qsp-qbo" / args.que).expanduser().resolve()
    if destino == RAIZ or RAIZ in destino.parents:
        print("ERROR: la salida no puede estar dentro del repo (datos personales).", file=sys.stderr)
        return 2
    os.umask(0o077)
    destino.mkdir(parents=True, exist_ok=True, mode=0o700)
    # Una sola transacción de solo lectura; ON_ERROR_STOP para no dejar un CSV a medias como si fuera bueno.
    envuelto = "begin isolation level repeatable read read only;\n" + sql.rstrip().rstrip(";") + "\n;\ncommit;\n"  # «;» en línea propia: un comentario final no se lo traga
    r = subprocess.run(["psql", "service=qbo_mig", "-X", "-q", "--csv",
                        "-v", "ON_ERROR_STOP=1", "-f", "-"],
                       input=envuelto, capture_output=True, text=True, timeout=600)
    if r.returncode != 0:
        # Sin el texto de psql: puede citar valores. Solo la primera palabra del mensaje (FATAL, ERROR...) y el
        # código SQLSTATE si lo trae.
        estado = re.search(r"\b((?=[0-9A-Z]*[0-9])[0-9A-Z]{5})\b", r.stderr or "")
        nivel = (r.stderr or "").strip().split(":")[0][:40]
        print(f"ERROR de psql (salida {r.returncode}): {nivel} {estado.group(1) if estado else ''}".rstrip(),
              file=sys.stderr)
        return 2
    texto = r.stdout
    filas = list(csv.DictReader(io.StringIO(texto)))
    if not filas:
        print("ERROR: la consulta no devolvió filas. No se escribe nada.", file=sys.stderr)
        return 2
    copia = sorted({f.get("copia_completa_de") for f in filas} - {None, ""})
    tmp = destino / "arranque.csv.tmp"
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8", newline="") as fh:
        fh.write(texto)
    os.replace(tmp, destino / "arranque.csv")  # atómico: nunca queda un CSV a medias con el nombre bueno
    manifiesto = {"que": args.que, "sql": str(SQL[args.que].relative_to(RAIZ)),
                  "sql_sha256": hashlib.sha256(sql.encode("utf-8")).hexdigest(),
                  "csv_sha256": hashlib.sha256(texto.encode("utf-8")).hexdigest(),
                  "filas": len(filas), "copia_completa_de": copia,
                  "extraido_utc": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    tmp = destino / "arranque.manifiesto.json.tmp"
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        json.dump(manifiesto, fh, ensure_ascii=False, indent=1)
    os.replace(tmp, destino / "arranque.manifiesto.json")
    print(f"{args.que}: {len(filas)} filas · copia completa {', '.join(copia) or 'ninguna'} · "
          f"csv {manifiesto['csv_sha256'][:12]} · en {destino}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
