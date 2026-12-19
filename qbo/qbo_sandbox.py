#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
qbo_sandbox.py · Conexión OAuth 2.0 con la empresa de PRUEBAS (sandbox) de QuickBooks Online

Solo biblioteca estándar de Python 3.9+ (no hay nada que instalar).

Uso:
    python qbo_sandbox.py conectar   # paso 1 y 2: autoriza en el navegador y guarda los tokens
    python qbo_sandbox.py conectar --codigo
                                     # para consolas que no copian ni pegan líneas largas: se
                                     # autoriza con el enlace que da Claude y solo se pega el code
    python qbo_sandbox.py conectar --pegar
                                     # igual, para un servidor sin navegador (el VPS): se autoriza
                                     # en el navegador de la PC y se pega aquí la dirección final
    python qbo_sandbox.py empresa    # paso 3: datos de la empresa de pruebas (API de contabilidad)
    python qbo_sandbox.py usuario    # paso 3: datos del usuario que autorizó (OpenID)
    python qbo_sandbox.py renovar    # paso 4: fuerza la renovación del access token
    python qbo_sandbox.py estado     # muestra vigencias, nunca los tokens
    python qbo_sandbox.py guardar-secreto
                                     # guarda el Client Secret en ~/.qsp-qbo/client_secret (600)
                                     # para que los agentes usen el sandbox sin pedirlo
    python qbo_sandbox.py borrar-secreto

Variables de entorno:
    QBO_CLIENT_ID       opcional. Por defecto, el de Test App (espacio «QSS - Sandbox»).
    QBO_CLIENT_SECRET   Client Secret de Test App. Orden: esta variable, luego el archivo de
                        'guardar-secreto' y, si no hay ninguno, el script lo pide sin mostrarlo.
                        Nunca va en el repositorio ni en el historial de la consola.
    QBO_SECRET_FILE     opcional. Por defecto ~/.qsp-qbo/client_secret (fuera del repo, permisos 600).
    QBO_REDIRECT_URI    opcional. Por defecto http://localhost:8000/callback.
                        Debe estar registrada tal cual en la app (Redirect URIs).
    QBO_REALM_ID        opcional. Por defecto, la empresa de pruebas Advanced. 'conectar' rechaza
                        cualquier otra.
    QBO_TOKEN_FILE      opcional. Por defecto ~/.qsp-qbo/tokens_sandbox.json (fuera del repo).

Reglas de seguridad:
    - Este script SOLO habla con el sandbox: la URL de la API es fija y no hay modo producción.
    - El client secret solo se lee de la variable de entorno; jamás se imprime ni se guarda.
    - Los tokens se guardan en un archivo fuera del repositorio y jamás se imprimen.

Fuentes (developer.intuit.com):
    OAuth 2.0: /app/developer/qbo/docs/develop/authentication-and-authorization/oauth-2.0
    Autorizar: https://appcenter.intuit.com/connect/oauth2
    Tokens:    https://oauth.platform.intuit.com/oauth2/v1/tokens/bearer

Exit codes: 0 = OK · 1 = error de la API u OAuth · 2 = error de uso o de entorno.
"""

import argparse
import base64
import getpass
import hmac
import json
import os
import secrets
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

AUTHORIZE_URL = "https://appcenter.intuit.com/connect/oauth2"
TOKEN_URL = "https://oauth.platform.intuit.com/oauth2/v1/tokens/bearer"
API_BASE = "https://sandbox-quickbooks.api.intuit.com"  # sandbox, fijo a propósito
USERINFO_URL = "https://sandbox-accounts.platform.intuit.com/v1/openid_connect/userinfo"

# Contabilidad para la migración; openid/profile/email solo para el ejemplo de usuario.
# El alcance de pagos (com.intuit.quickbooks.payment) no se pide: la migración no cobra.
SCOPES = "com.intuit.quickbooks.accounting openid profile email"

# Datos públicos del sandbox (no son secretos). Van aquí para no teclearlos en la consola:
# la consola web del VPS estropea los pegados largos y el chat oculta números de 16 dígitos.
SANDBOX_CLIENT_ID = "ABcFQH3dTPpVnQbxmSXIPPmndw8x7jBwqaNLd235dDEk9lK1GN"  # Test App
SANDBOX_REALM_ID = "93414588" "08616337"  # Advanced Sandbox Company US b028

DEFAULT_REDIRECT = "http://localhost:8000/callback"
DEFAULT_TOKEN_FILE = Path.home() / ".qsp-qbo" / "tokens_sandbox.json"
DEFAULT_SECRET_FILE = Path.home() / ".qsp-qbo" / "client_secret"
MARGEN_S = 120          # renovar si al access token le quedan menos de 2 minutos
ESPERA_CALLBACK_S = 300  # tiempo máximo esperando la autorización en el navegador

try:  # consola Windows redirigida: nunca reventar por un acento
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass


class ErrorQBO(Exception):
    """Error con mensaje ya apto para mostrar (sin secretos)."""

    def __init__(self, mensaje, exit_code=1):
        super().__init__(mensaje)
        self.exit_code = exit_code


# ---------------------------------------------------------------------------
# Configuración
# ---------------------------------------------------------------------------
def ruta_secreto():
    return Path(os.environ.get("QBO_SECRET_FILE", str(DEFAULT_SECRET_FILE)))


def leer_secreto_guardado():
    ruta = ruta_secreto()
    if not ruta.exists():
        return ""
    if os.name == "posix" and ruta.stat().st_mode & 0o077:
        raise ErrorQBO(f"{ruta} lo pueden leer otros usuarios. Ejecuta: chmod 600 {ruta}", 2)
    return ruta.read_text(encoding="utf-8").strip()


def pedir_secreto():
    return getpass.getpass("Pega el Client Secret de Test App (no se verá) y pulsa Enter: ").strip()


def guardar_secreto():
    secreto = pedir_secreto()
    if len(secreto) < 20 or any(c.isspace() for c in secreto):
        raise ErrorQBO("Eso no parece un Client Secret (muy corto o con espacios). No se guardó nada.", 2)
    ruta = ruta_secreto()
    ruta.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(ruta.parent, 0o700)
    except OSError:
        pass
    tmp = ruta.with_suffix(".tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(secreto + "\n")
    os.replace(tmp, ruta)
    print(f"Secreto guardado en {ruta} ({len(secreto)} caracteres, solo lo lee este usuario).")


def borrar_secreto():
    ruta = ruta_secreto()
    if ruta.exists():
        ruta.unlink()
        print(f"Borrado {ruta}.")
    else:
        print("No había secreto guardado.")


def leer_config():
    client_id = os.environ.get("QBO_CLIENT_ID", "").strip() or SANDBOX_CLIENT_ID
    client_secret = os.environ.get("QBO_CLIENT_SECRET", "").strip() or leer_secreto_guardado()
    if not client_secret and sys.stdin.isatty():
        client_secret = pedir_secreto()
    if not client_secret:
        raise ErrorQBO(
            "Falta el Client Secret. Guárdalo con 'guardar-secreto', defínelo en QBO_CLIENT_SECRET o"
            " ejecuta el comando en una consola interactiva para que lo pida.",
            exit_code=2,
        )
    return {
        "client_id": client_id,
        "client_secret": client_secret,
        "redirect_uri": os.environ.get("QBO_REDIRECT_URI", DEFAULT_REDIRECT).strip(),
        "realm_esperado": os.environ.get("QBO_REALM_ID", "").strip() or SANDBOX_REALM_ID,
        "token_file": Path(os.environ.get("QBO_TOKEN_FILE", str(DEFAULT_TOKEN_FILE))),
    }


# ---------------------------------------------------------------------------
# Almacén de tokens (archivo JSON fuera del repo)
# ---------------------------------------------------------------------------
def guardar_tokens(ruta, datos):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    tmp = ruta.with_suffix(".tmp")
    tmp.write_text(json.dumps(datos, indent=2), encoding="utf-8")
    try:
        os.chmod(tmp, 0o600)
    except OSError:
        pass
    os.replace(tmp, ruta)  # atómico: nunca queda un archivo a medias


def cargar_tokens(ruta):
    if not ruta.exists():
        raise ErrorQBO(f"No hay tokens guardados en {ruta}. Ejecuta primero: python qbo_sandbox.py conectar", 2)
    try:
        return json.loads(ruta.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise ErrorQBO(f"No se pudo leer {ruta} ({type(e).__name__}). Vuelve a ejecutar 'conectar'.", 2)


def _empaquetar(respuesta, realm_id):
    ahora = int(time.time())
    return {
        "environment": "sandbox",
        "realm_id": realm_id,
        "access_token": respuesta["access_token"],
        "refresh_token": respuesta["refresh_token"],
        "access_expires_at": ahora + int(respuesta.get("expires_in", 3600)),
        "refresh_expires_at": ahora + int(respuesta.get("x_refresh_token_expires_in", 0)),
        "updated_at": ahora,
    }


# ---------------------------------------------------------------------------
# HTTP
# ---------------------------------------------------------------------------
def _http(req, contexto):
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        cuerpo = e.read().decode("utf-8", errors="replace")[:600]
        tid = e.headers.get("intuit_tid", "")
        err = ErrorQBO(f"{contexto}: HTTP {e.code}. {cuerpo}" + (f" (intuit_tid={tid})" if tid else ""))
        err.status = e.code
        err.cuerpo = cuerpo
        raise err
    except urllib.error.URLError as e:
        raise ErrorQBO(f"{contexto}: sin conexión con Intuit ({e.reason}).")
    except ValueError:
        raise ErrorQBO(f"{contexto}: la respuesta no es JSON.")


def _pedir_token(cfg, campos, contexto):
    basic = base64.b64encode(f"{cfg['client_id']}:{cfg['client_secret']}".encode()).decode()
    req = urllib.request.Request(
        TOKEN_URL,
        data=urllib.parse.urlencode(campos).encode(),
        headers={
            "Authorization": "Basic " + basic,
            "Content-Type": "application/x-www-form-urlencoded",
            "Accept": "application/json",
        },
        method="POST",
    )
    resp = _http(req, contexto)
    if "access_token" not in resp or "refresh_token" not in resp:
        raise ErrorQBO(f"{contexto}: la respuesta no trae tokens.")
    return resp


# ---------------------------------------------------------------------------
# Paso 1 y 2 · Autorizar y canjear el código
# ---------------------------------------------------------------------------
def url_autorizacion(cfg, state):
    return AUTHORIZE_URL + "?" + urllib.parse.urlencode({
        "client_id": cfg["client_id"],
        "response_type": "code",
        "scope": SCOPES,
        "redirect_uri": cfg["redirect_uri"],
        "state": state,
    })


def _esperar_callback(redirect_uri, state):
    destino = urllib.parse.urlparse(redirect_uri)
    if destino.hostname not in ("localhost", "127.0.0.1") or destino.scheme != "http":
        raise ErrorQBO("QBO_REDIRECT_URI debe ser http://localhost:<puerto>/... para este script.", 2)
    resultado = {}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):  # no registrar la URL: lleva el código
            pass

        def do_GET(self):
            u = urllib.parse.urlparse(self.path)
            if u.path != destino.path:
                self.send_response(404)
                self.end_headers()
                return
            q = {k: v[0] for k, v in urllib.parse.parse_qs(u.query).items()}
            if not hmac.compare_digest(q.get("state", ""), state):
                resultado["error"] = "El parámetro state no coincide; se descarta la respuesta."
            elif "error" in q:
                resultado["error"] = "Intuit devolvió: " + q["error"]
            elif not q.get("code") or not q.get("realmId"):
                resultado["error"] = "La respuesta no trae code o realmId."
            else:
                resultado.update(code=q["code"], realm_id=q["realmId"])
            ok = "error" not in resultado
            self.send_response(200 if ok else 400)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            msg = "Conexión autorizada. Ya puedes cerrar esta pestaña." if ok else resultado["error"]
            self.wfile.write(f"<html><body><h3>{msg}</h3></body></html>".encode("utf-8"))

    try:
        servidor = HTTPServer((destino.hostname, destino.port or 80), Handler)
    except OSError as e:
        raise ErrorQBO(f"No se pudo abrir el puerto {destino.port}: {e}. Cierra lo que lo esté usando.", 2)
    servidor.timeout = 1
    limite = time.time() + ESPERA_CALLBACK_S
    try:
        while not resultado and time.time() < limite:
            servidor.handle_request()
    finally:
        servidor.server_close()
    if not resultado:
        raise ErrorQBO("Se agotó el tiempo esperando la autorización en el navegador.")
    if "error" in resultado:
        raise ErrorQBO(resultado["error"])
    return resultado["code"], resultado["realm_id"]


def leer_respuesta_pegada(texto, redirect_uri, state):
    """Extrae code y realmId de la dirección que el navegador mostró al volver de Intuit."""
    u = urllib.parse.urlparse(texto.strip())
    destino = urllib.parse.urlparse(redirect_uri)
    if u.path != destino.path or not u.query:
        raise ErrorQBO("Eso no parece la dirección de vuelta (debe empezar por " + redirect_uri + "?code=...).", 2)
    q = {k: v[0] for k, v in urllib.parse.parse_qs(u.query).items()}
    if not hmac.compare_digest(q.get("state", ""), state):
        raise ErrorQBO("El parámetro state no coincide: esa dirección es de otro intento. Repite 'conectar --pegar'.")
    if "error" in q:
        raise ErrorQBO("Intuit devolvió: " + q["error"])
    if not q.get("code") or not q.get("realmId"):
        raise ErrorQBO("La dirección no trae code o realmId.")
    return q["code"], q["realmId"]


def leer_codigo(texto, cfg):
    """Acepta solo el code, o la dirección de vuelta completa. Devuelve (code, realm_id).

    Sin la dirección no hay state que comprobar: el state protege al servidor local que escucha
    en localhost, y en este modo no hay servidor ni nadie más que pueda inyectar un code.
    """
    texto = texto.strip().strip("'\"")
    if "code=" in texto:
        q = {k: v[0] for k, v in urllib.parse.parse_qs(urllib.parse.urlparse(texto).query or texto).items()}
        if "error" in q:
            raise ErrorQBO("Intuit devolvió: " + q["error"])
        code, realm = q.get("code", ""), q.get("realmId", cfg["realm_esperado"])
    else:
        code, realm = texto, cfg["realm_esperado"]
    if not code or len(code) < 20 or not all(c.isalnum() or c in "-_." for c in code):
        raise ErrorQBO("Eso no parece un código de Intuit. Copia el valor que va entre 'code=' y '&state'.", 2)
    return code, realm


def conectar(cfg, pegar=False, codigo=False):
    state = secrets.token_urlsafe(24)
    url = url_autorizacion(cfg, state)
    if not codigo:
        print("Abre esta dirección, inicia sesión en Intuit y elige la empresa de PRUEBAS:\n")
        print("  " + url + "\n")
    if codigo:
        print("Autoriza con el enlace que te dio Claude, eligiendo la empresa Advanced.")
        print("Luego copia solo el código: lo que va entre 'code=' y '&state' en la barra del navegador.\n")
        code, realm_id = leer_codigo(input("Código: "), cfg)
    elif pegar:
        print("Al terminar, el navegador irá a " + cfg["redirect_uri"] + " y dirá que no puede")
        print("abrir la página. Es normal. Copia la dirección completa de la barra y pégala aquí.\n")
        texto = input("Dirección: ")
        code, realm_id = leer_respuesta_pegada(texto, cfg["redirect_uri"], state)
    else:
        webbrowser.open(url)
        code, realm_id = _esperar_callback(cfg["redirect_uri"], state)
    if cfg.get("realm_esperado") and realm_id != cfg["realm_esperado"]:
        raise ErrorQBO(f"Elegiste la empresa {realm_id}, pero QBO_REALM_ID pide {cfg['realm_esperado']}. "
                       "Repite 'conectar' y elige la empresa correcta. No se guardó nada.")
    resp = _pedir_token(
        cfg,
        {"grant_type": "authorization_code", "code": code, "redirect_uri": cfg["redirect_uri"]},
        "Canje del código de autorización",
    )
    guardar_tokens(cfg["token_file"], _empaquetar(resp, realm_id))
    print(f"Conectado a la empresa de pruebas {realm_id}. Tokens guardados en {cfg['token_file']}")


# ---------------------------------------------------------------------------
# Paso 4 · Renovar
# ---------------------------------------------------------------------------
def renovar(cfg, tokens):
    try:
        resp = _pedir_token(
            cfg,
            {"grant_type": "refresh_token", "refresh_token": tokens["refresh_token"]},
            "Renovación del token",
        )
    except ErrorQBO as e:
        if "invalid_grant" in getattr(e, "cuerpo", ""):
            raise ErrorQBO("El refresh token ya no es válido (venció o se revocó). Ejecuta 'conectar' otra vez.")
        raise
    # Intuit puede devolver un refresh token NUEVO: siempre se guarda el último.
    nuevos = _empaquetar(resp, tokens["realm_id"])
    guardar_tokens(cfg["token_file"], nuevos)
    return nuevos


def tokens_vigentes(cfg):
    tokens = cargar_tokens(cfg["token_file"])
    if tokens.get("environment") != "sandbox":
        raise ErrorQBO("El archivo de tokens no es del sandbox; este script no lo usa.", 2)
    if tokens.get("realm_id") != cfg["realm_esperado"]:  # tokens de otra empresa: no se usan (Gemini)
        raise ErrorQBO("Los tokens son de otra empresa distinta de la esperada (QBO_REALM_ID); no se usan.", 2)
    if tokens["access_expires_at"] - MARGEN_S <= time.time():
        tokens = renovar(cfg, tokens)
    return tokens


# ---------------------------------------------------------------------------
# Paso 3 · Llamadas al sandbox
# ---------------------------------------------------------------------------
def api_get(cfg, url):
    """GET con Bearer. Si la API responde 401, renueva una vez y reintenta."""
    tokens = tokens_vigentes(cfg)
    for intento in (1, 2):
        req = urllib.request.Request(
            url, headers={"Authorization": "Bearer " + tokens["access_token"], "Accept": "application/json"}
        )
        try:
            return _http(req, "Llamada a la API")
        except ErrorQBO as e:
            if getattr(e, "status", None) == 401 and intento == 1:
                tokens = renovar(cfg, tokens)
                continue
            raise


def empresa(cfg):
    realm = cargar_tokens(cfg["token_file"])["realm_id"]
    datos = api_get(cfg, f"{API_BASE}/v3/company/{realm}/companyinfo/{realm}")
    info = datos.get("CompanyInfo", {})
    print(json.dumps(
        {k: info.get(k) for k in ("CompanyName", "LegalName", "Country", "CompanyStartDate", "Id")},
        indent=2, ensure_ascii=False,
    ))


def usuario(cfg):
    datos = api_get(cfg, USERINFO_URL)
    print(json.dumps({k: datos.get(k) for k in ("sub", "email", "emailVerified", "givenName", "familyName")},
                     indent=2, ensure_ascii=False))


def estado(cfg):
    t = cargar_tokens(cfg["token_file"])
    ahora = time.time()
    print(f"Entorno: {t.get('environment')} · Empresa (realmId): {t.get('realm_id')}")
    print(f"Access token: {max(0, int((t['access_expires_at'] - ahora) / 60))} min restantes")
    print(f"Refresh token: {max(0, int((t['refresh_expires_at'] - ahora) / 86400))} días restantes")


def main():
    p = argparse.ArgumentParser(description="Conexión OAuth 2.0 con el sandbox de QuickBooks Online")
    p.add_argument("accion", choices=["conectar", "empresa", "usuario", "renovar", "estado",
                                        "guardar-secreto", "borrar-secreto"])
    modo = p.add_mutually_exclusive_group()
    modo.add_argument("--pegar", action="store_true",
                      help="con 'conectar': no abrir navegador ni puerto; pegar la dirección de vuelta")
    modo.add_argument("--codigo", action="store_true",
                      help="con 'conectar': pegar solo el code (autorizando con un enlace externo)")
    args = p.parse_args()
    accion = args.accion
    try:
        if accion == "guardar-secreto":
            guardar_secreto()
            return 0
        if accion == "borrar-secreto":
            borrar_secreto()
            return 0
        cfg = leer_config()
        if accion == "conectar":
            conectar(cfg, pegar=args.pegar, codigo=args.codigo)
        elif accion == "empresa":
            empresa(cfg)
        elif accion == "usuario":
            usuario(cfg)
        elif accion == "renovar":
            renovar(cfg, cargar_tokens(cfg["token_file"]))
            print("Token renovado.")
        else:
            estado(cfg)
    except ErrorQBO as e:
        print("ERROR: " + str(e), file=sys.stderr)
        return e.exit_code
    except (KeyboardInterrupt, EOFError):
        print("\nCancelado.", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
