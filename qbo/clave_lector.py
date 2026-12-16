#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
clave_lector.py · Prepara la conexión de solo lectura del usuario Unix `qbo-mig` a la base del CDP

    python3 qbo/clave_lector.py [--host HOST]

Genera una clave al azar para el rol `qbo_mig_lector`, la guarda en ~/.pgpass (600) junto con
~/.pg_service.conf (servicio `qbo_mig`) y muestra SOLO el verificador SCRAM-SHA-256 de esa clave.
El verificador no sirve para entrar: se pega en el chat y Claude lo aplica con
`alter role qbo_mig_lector password '<verificador>'`. Así la clave nunca sale del VPS ni pasa por
el editor de SQL ni por los registros de la base.
Se niega a correr como `codex` o root, y a pisar una clave que ya existe.
"""

import argparse
import base64
import getpass
import hashlib
import hmac
import os
import secrets
import sys
from pathlib import Path

PROYECTO = "tuyheailysudfxiuppmg"
ROL = "qbo_mig_lector"


def scram(clave, iteraciones=4096):
    sal = secrets.token_bytes(16)
    salada = hashlib.pbkdf2_hmac("sha256", clave.encode("utf-8"), sal, iteraciones)
    cliente = hmac.new(salada, b"Client Key", hashlib.sha256).digest()
    guardada = hashlib.sha256(cliente).digest()
    servidor = hmac.new(salada, b"Server Key", hashlib.sha256).digest()
    b = lambda x: base64.b64encode(x).decode()  # noqa: E731
    return f"SCRAM-SHA-256${iteraciones}:{b(sal)}${b(guardada)}:{b(servidor)}"


def escribir(ruta, texto):
    fd = os.open(ruta, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        fh.write(texto)


def main():
    p = argparse.ArgumentParser(description="Clave del rol de solo lectura para qbo-mig")
    p.add_argument("--host", default="aws-0-us-east-1.pooler.supabase.com",
                   help="host del pooler de Supabase (modo sesión, puerto 5432); está en Supabase > Connect")
    args = p.parse_args()
    if getpass.getuser() in ("codex", "root", "claude") or os.geteuid() == 0:
        print("ERROR: esto se corre como el usuario qbo-mig, no como codex, claude ni root.", file=sys.stderr)
        return 2
    casa = Path.home()
    pgpass, servicio = casa / ".pgpass", casa / ".pg_service.conf"
    if pgpass.exists() or servicio.exists():
        print("ERROR: ya existe ~/.pgpass o ~/.pg_service.conf; no se pisa. Bórralos a mano si quieres rehacer.",
              file=sys.stderr)
        return 2
    os.umask(0o077)
    clave = secrets.token_urlsafe(32)
    usuario = f"{ROL}.{PROYECTO}"  # el pooler de Supabase pide rol.proyecto
    escribir(pgpass, f"{args.host}:5432:postgres:{usuario}:{clave}\n")
    # sslmode=require como mínimo; pasar a verify-full con el certificado raíz de Supabase cuando esté en el VPS.
    escribir(servicio, f"[qbo_mig]\nhost={args.host}\nport=5432\ndbname=postgres\nuser={usuario}\n"
                       "sslmode=require\napplication_name=qbo-mig-extraer\n")
    print("Listo: ~/.pgpass y ~/.pg_service.conf creados (600). Pega en el chat solo esta línea:")
    print(scram(clave))
    return 0


if __name__ == "__main__":
    sys.exit(main())
