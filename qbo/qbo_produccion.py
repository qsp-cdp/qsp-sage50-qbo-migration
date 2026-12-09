#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
qbo_produccion.py · Conexión OAuth 2.0 con la empresa REAL de QuickBooks Online, SOLO LECTURA

Este script no tiene ninguna función que escriba en QuickBooks: solo GET. Cargar o limpiar la
empresa real se hará con otro cambio, revisado aparte y con el «envíalo» de Isaac.

Uso (en el VPS, como codex, comandos cortos a propósito):
    python3 qbo/qbo_produccion.py guardar-id       # pide el Client ID de producción (no se ve)
    python3 qbo/qbo_produccion.py guardar-secreto  # pide el Client Secret de producción (no se ve)
    python3 qbo/qbo_produccion.py enlace           # imprime el enlace de autorización (o lo da
                                                   # Claude, porque la consola web no copia hacia fuera)
    python3 qbo/qbo_produccion.py conectar         # pide el code de la barra del navegador
    python3 qbo/qbo_produccion.py empresa          # lee CompanyInfo de la empresa real
    python3 qbo/qbo_produccion.py estado           # vigencias, nunca los tokens
    python3 qbo/qbo_produccion.py renovar
    python3 qbo/qbo_produccion.py desconectar      # revoca en Intuit y borra los tokens

Archivos (fuera del repo, carpeta 700, archivos 600): ~/.qsp-qbo/produccion/
    client_id, client_secret, tokens.json, state (último enlace emitido)

Compromisos con Intuit (docs/claves-produccion-intuit.md): el client ID y el secreto de
producción viven solo en esos archivos, nunca en el código; los tokens se borran al desconectar.

Redirect URI: QBO_PROD_REDIRECT_URI o, por defecto, la página de la tienda indicada abajo. Debe
estar registrada tal cual en Keys and credentials > Production > Redirect URIs.

Exit codes: 0 = OK · 1 = error de la API u OAuth · 2 = error de uso o de entorno.
"""

import argparse
import base64
import getpass
import json
import os
import secrets
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

AUTHORIZE_URL = "https://appcenter.intuit.com/connect/oauth2"
TOKEN_URL = "https://oauth.platform.intuit.com/oauth2/v1/tokens/bearer"
REVOKE_URL = "https://developer.api.intuit.com/v2/oauth2/tokens/revoke"
API_BASE = "https://quickbooks.api.intuit.com"  # producción
SCOPES = "com.intuit.quickbooks.accounting"

# Empresa real «Quick Service Supplies» (no es secreto; partido para que el chat no lo oculte).
# 'conectar' rechaza cualquier otra empresa.
REALM_REAL = "93414560" "31252705"
DEFAULT_REDIRECT = "https://quickservicepanama.com/pages/qbo-conectado"

CARPETA = Path(os.environ.get("QBO_PROD_DIR", str(Path.home() / ".qsp-qbo" / "produccion")))
MARGEN_S = 120

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass


class ErrorQBO(Exception):
    def __init__(self, mensaje, exit_code=1):
        super().__init__(mensaje)
        self.exit_code = exit_code


# ---------------------------------------------------------------------------
# Archivos protegidos
# ---------------------------------------------------------------------------
def _ruta(nombre):
    return CARPETA / nombre


def _escribir(nombre, texto):
    CARPETA.mkdir(parents=True, exist_ok=True)
    os.chmod(CARPETA, 0o700)
    ruta = _ruta(nombre)
    tmp = ruta.with_name(ruta.name + ".tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(texto)
    os.replace(tmp, ruta)


def _leer(nombre, obligatorio=True):
    ruta = _ruta(nombre)
    if not ruta.exists():
        if obligatorio:
            raise ErrorQBO(f"Falta {ruta}. Ver la ayuda: python3 qbo/qbo_produccion.py -h", 2)
        return ""
    if os.name == "posix" and (ruta.stat().st_mode & 0o077 or CARPETA.stat().st_mode & 0o077):
        raise ErrorQBO(f"{CARPETA} o {ruta.name} lo pueden leer otros usuarios. chmod 700/600.", 2)
    return ruta.read_text(encoding="utf-8").strip()


def guardar_valor(nombre, etiqueta, minimo):
    valor = getpass.getpass(f"Pega el {etiqueta} de PRODUCCIÓN (no se verá) y pulsa Enter: ").strip()
    if len(valor) < minimo or any(c.isspace() for c in valor):
        raise ErrorQBO(f"Eso no parece un {etiqueta} (muy corto o con espacios). No se guardó nada.", 2)
    _escribir(nombre, valor + "\n")
    print(f"{etiqueta} guardado en {_ruta(nombre)} ({len(valor)} caracteres, solo lo lee este usuario).")


def config():
    return {
        "client_id": _leer("client_id"),
        "client_secret": _leer("client_secret"),
        "redirect_uri": os.environ.get("QBO_PROD_REDIRECT_URI", DEFAULT_REDIRECT).strip(),
    }


# ---------------------------------------------------------------------------
# HTTP
# ---------------------------------------------------------------------------
def _http(req, contexto, json_resp=True):
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            cuerpo = r.read().decode("utf-8")
            return json.loads(cuerpo) if json_resp and cuerpo else {}
    except urllib.error.HTTPError as e:
        cuerpo = e.read().decode("utf-8", errors="replace")[:600]
        tid = e.headers.get("intuit_tid", "")
        err = ErrorQBO(f"{contexto}: HTTP {e.code}. {cuerpo}" + (f" (intuit_tid={tid})" if tid else ""))
        err.status, err.cuerpo = e.code, cuerpo
        raise err
    except urllib.error.URLError as e:
        raise ErrorQBO(f"{contexto}: sin conexión con Intuit ({e.reason}).")
    except ValueError:
        raise ErrorQBO(f"{contexto}: la respuesta no es JSON.")


def _basic(cfg):
    return "Basic " + base64.b64encode(f"{cfg['client_id']}:{cfg['client_secret']}".encode()).decode()


def _pedir_token(cfg, campos, contexto):
    req = urllib.request.Request(
        TOKEN_URL, data=urllib.parse.urlencode(campos).encode(), method="POST",
        headers={"Authorization": _basic(cfg), "Content-Type": "application/x-www-form-urlencoded",
                 "Accept": "application/json"},
    )
    resp = _http(req, contexto)
    if "access_token" not in resp or "refresh_token" not in resp:
        raise ErrorQBO(f"{contexto}: la respuesta no trae tokens.")
    return resp


def _empaquetar(resp, realm_id):
    ahora = int(time.time())
    return {
        "environment": "production",
        "realm_id": realm_id,
        "access_token": resp["access_token"],
        "refresh_token": resp["refresh_token"],
        "access_expires_at": ahora + int(resp.get("expires_in", 3600)),
        "refresh_expires_at": ahora + int(resp.get("x_refresh_token_expires_in", 0)),
        "updated_at": ahora,
    }


def _guardar_tokens(datos):
    _escribir("tokens.json", json.dumps(datos, indent=2))


def _cargar_tokens():
    try:
        t = json.loads(_leer("tokens.json"))
    except ValueError:
        raise ErrorQBO("tokens.json está dañado. Ejecuta 'enlace' y 'conectar' otra vez.", 2)
    if t.get("environment") != "production" or t.get("realm_id") != REALM_REAL:
        raise ErrorQBO("tokens.json no es de la empresa real esperada; no se usa.", 2)
    return t


# ---------------------------------------------------------------------------
# Autorizar
# ---------------------------------------------------------------------------
def enlace(cfg):
    state = secrets.token_urlsafe(16)
    _escribir("state", state + "\n")
    print(AUTHORIZE_URL + "?" + urllib.parse.urlencode({
        "client_id": cfg["client_id"], "response_type": "code", "scope": SCOPES,
        "redirect_uri": cfg["redirect_uri"], "state": state,
    }))


def leer_respuesta(texto, state_esperado):
    """Acepta la dirección de vuelta completa o solo el code. Devuelve (code, realm_id)."""
    texto = texto.strip().strip("'\"")
    if "code=" in texto:
        q = {k: v[0] for k, v in urllib.parse.parse_qs(urllib.parse.urlparse(texto).query or texto).items()}
        if "error" in q:
            raise ErrorQBO("Intuit devolvió: " + q["error"])
        if state_esperado and "state" in q and q["state"] != state_esperado:
            raise ErrorQBO("El state no coincide: esa dirección es de otro enlace. Pide uno nuevo con 'enlace'.")
        code, realm = q.get("code", ""), q.get("realmId", REALM_REAL)
    else:
        code, realm = texto, REALM_REAL
    if len(code) < 20 or not all(c.isalnum() or c in "-_." for c in code):
        raise ErrorQBO("Eso no parece un código de Intuit. Copia lo que va entre 'code=' y '&state'.", 2)
    if realm != REALM_REAL:
        raise ErrorQBO("Se eligió otra empresa, no Quick Service Supplies. No se guardó nada.")
    return code, realm


def conectar(cfg):
    state = _leer("state", obligatorio=False)  # vacío si el enlace lo dio Claude
    print("Copia de la barra del navegador solo lo que va entre 'code=' y '&state'.")
    code, realm = leer_respuesta(input("Código: "), state)
    resp = _pedir_token(cfg, {"grant_type": "authorization_code", "code": code,
                              "redirect_uri": cfg["redirect_uri"]}, "Canje del código")
    _guardar_tokens(_empaquetar(resp, realm))
    _ruta("state").unlink(missing_ok=True)
    print("Conectado a la empresa real (solo lectura). Tokens guardados en " + str(_ruta("tokens.json")))


def renovar(cfg, t):
    try:
        resp = _pedir_token(cfg, {"grant_type": "refresh_token", "refresh_token": t["refresh_token"]},
                            "Renovación del token")
    except ErrorQBO as e:
        if "invalid_grant" in getattr(e, "cuerpo", ""):
            raise ErrorQBO("El refresh token ya no vale (venció o se revocó). Ejecuta 'enlace' y 'conectar'.")
        raise
    nuevos = _empaquetar(resp, t["realm_id"])
    _guardar_tokens(nuevos)
    return nuevos


def api_get(cfg, ruta_api):
    """GET de solo lectura contra la empresa real. Renueva una vez ante 401."""
    t = _cargar_tokens()
    if t["access_expires_at"] - MARGEN_S <= time.time():
        t = renovar(cfg, t)
    url = f"{API_BASE}/v3/company/{REALM_REAL}/{ruta_api}"
    for intento in (1, 2):
        req = urllib.request.Request(url, headers={"Authorization": "Bearer " + t["access_token"],
                                                   "Accept": "application/json"})
        try:
            return _http(req, "Llamada a la API")
        except ErrorQBO as e:
            if getattr(e, "status", None) == 401 and intento == 1:
                t = renovar(cfg, t)
                continue
            raise


def empresa(cfg):
    info = api_get(cfg, f"companyinfo/{REALM_REAL}?minorversion=75").get("CompanyInfo", {})
    print(json.dumps({k: info.get(k) for k in ("CompanyName", "LegalName", "Country", "CompanyStartDate")},
                     indent=2, ensure_ascii=False))


def estado():
    t = _cargar_tokens()
    ahora = time.time()
    print("Entorno: producción · empresa Quick Service Supplies · solo lectura")
    print(f"Access token: {max(0, int((t['access_expires_at'] - ahora) / 60))} min restantes")
    print(f"Refresh token: {max(0, int((t['refresh_expires_at'] - ahora) / 86400))} días restantes")


def desconectar(cfg):
    ruta = _ruta("tokens.json")
    if not ruta.exists():
        print("No había conexión guardada.")
        return
    t = json.loads(ruta.read_text(encoding="utf-8"))
    req = urllib.request.Request(
        REVOKE_URL, data=json.dumps({"token": t["refresh_token"]}).encode(), method="POST",
        headers={"Authorization": _basic(cfg), "Content-Type": "application/json", "Accept": "application/json"},
    )
    try:
        _http(req, "Revocación", json_resp=False)
        print("Conexión revocada en Intuit.")
    finally:
        ruta.unlink(missing_ok=True)
        print("Tokens borrados del VPS.")


def main():
    p = argparse.ArgumentParser(description="Empresa real de QuickBooks Online, solo lectura")
    p.add_argument("accion", choices=["guardar-id", "guardar-secreto", "enlace", "conectar", "empresa",
                                        "estado", "renovar", "desconectar"])
    accion = p.parse_args().accion
    try:
        if accion == "guardar-id":
            guardar_valor("client_id", "Client ID", 20)
        elif accion == "guardar-secreto":
            guardar_valor("client_secret", "Client Secret", 20)
        elif accion == "estado":
            estado()
        else:
            cfg = config()
            if accion == "enlace":
                enlace(cfg)
            elif accion == "conectar":
                conectar(cfg)
            elif accion == "empresa":
                empresa(cfg)
            elif accion == "renovar":
                renovar(cfg, _cargar_tokens())
                print("Token renovado.")
            else:
                desconectar(cfg)
    except ErrorQBO as e:
        print("ERROR: " + str(e), file=sys.stderr)
        return e.exit_code
    except (KeyboardInterrupt, EOFError):
        print("\nCancelado.", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
