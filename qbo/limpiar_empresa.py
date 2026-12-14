#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
limpiar_empresa.py · Deja una empresa de QuickBooks sin los restos del intento de migración fallido

Procedimiento: docs/limpieza-empresa-real.md (consulta a Fable 5.2, Astra 6.2 y Gemini Carbon,
docs/consultas/2026-12-04-limpieza-empresa-real.md).

Uso (como usuario codex, desde la raíz del repo; comandos cortos a propósito):
    python3 qbo/limpiar_empresa.py inventario sandbox   # solo lee: cuenta todo y guarda respaldo
    python3 qbo/limpiar_empresa.py inventario real      # igual, en la empresa real (solo lectura)
    python3 qbo/limpiar_empresa.py plan sandbox         # solo lee: guarda el plan y dice qué haría
    python3 qbo/limpiar_empresa.py plan real            # igual, en la real (solo lectura)
    python3 qbo/limpiar_empresa.py aplicar sandbox      # ejecuta el último plan del sandbox
    python3 qbo/limpiar_empresa.py aplicar sandbox --tanda 5
                                                        # solo los primeros 5 clientes y 3 cuentas
    python3 qbo/limpiar_empresa.py revertir sandbox     # deshace el último plan aplicado en el sandbox
    python3 qbo/limpiar_empresa.py verificar sandbox    # cuenta lo que sigue activo

EMPRESA REAL (requiere el «envíalo» de Isaac, docs/autonomy-policy.md):
    python3 qbo/limpiar_empresa.py aplicar real --huella <huella> --tanda 5
    python3 qbo/limpiar_empresa.py aplicar real --huella <huella> --todo
    python3 qbo/limpiar_empresa.py revertir real --huella <huella>
    python3 qbo/limpiar_empresa.py conciliar real --huella <huella> --id <Id> [--tipo Account]
'conciliar' cierra en el diario un registro que quedó con 'va' y sin respuesta (proceso muerto a mitad
de una escritura): solo lee QBO y solo escribe en el diario. Si QBO lo tiene exactamente como pide el
plan y su SyncToken es el de antes más lo que escribimos nosotros, lo da por hecho; si sigue intacto
(mismo SyncToken, estado de antes), anula esa línea para que 'aplicar' lo vuelva a intentar; si no,
para y hay que mirarlo a mano.
'aplicar real' exige la huella del último plan (menos de 24 h; la huella cubre el plan entero) y
--tanda N o --todo; usa solo las opciones guardadas en el plan. Antes de la primera escritura compara
el plan entero con la empresa: cualquier registro cambiado o nuevo para todo sin escribir nada.
'revertir' solo deshace lo que sigue exactamente como lo dejó la limpieza; si otra persona tocó un
registro, para sin escribir. Solo clientes y cuentas del plan pueden escribirse. 'sembrar', 'reusar' y
--borrar-datos se niegan en la real. Un solo proceso a la vez por destino.

Reglas (consulta del 9 dic 2026):
  - Antes de la primera escritura: inventario completo, plan guardado y cero bloqueos. Cualquier
    transacción, saldo distinto de cero, entidad no consultable o cuenta de sistema ambigua bloquea.
  - 'aplicar' rehace la lectura y se niega si algo cambió desde el plan (SyncToken, conteos).
  - Para al PRIMER error de la API; no sigue con el resto. Lo hecho queda en el diario.
  - Cada registro se anota antes y cada escritura después (con SyncToken y fsync) en un diario
    JSONL fuera del repo; 'revertir' lo usa.
  - Una escritura cada medio segundo como mínimo (límite de Intuit: 500 por minuto y empresa).
  - Clientes: una sola escritura (nombre visible «zz-viejo-<Id>» y Active=false), subclientes antes
    que padres. Cuentas: nombre «zz-viejo <Id>», sin número, Active=false, subcuentas antes que padres.
    Se conservan las cuentas de sistema que usa el cargador (qbo/crear_cuentas.py, SISTEMA).
Exit codes: 0 = OK · 1 = bloqueos o errores de la API · 2 = error de uso o de entorno.
"""

import argparse
import fcntl
import hashlib
import json
import os
import sys
import time
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import qbo_sandbox as qs  # noqa: E402

MINOR = "75"
CARPETA = Path.home() / ".qsp-qbo" / "limpieza"
PAUSA_S = 0.5
PREFIJO_CLIENTE = "zz-viejo-"
PREFIJO_CUENTA = "zz-viejo "
# Lo que QBO añade al nombre de lo inactivo, según el idioma de la empresa (real en español: 12 dic).
SUFIJOS_INACTIVO = (" (deleted)", " (eliminado)")

# Subtipos de las cuentas de sistema que el cargador renombra (qbo/crear_cuentas.py, SISTEMA).
SUBTIPOS_SISTEMA = {
    "UndepositedFunds", "AccountsReceivable", "Inventory", "AccountsPayable",
    "OpeningBalanceEquity", "RetainedEarnings", "SuppliesMaterialsCogs",
}
# Listas y configuración: se cuentan y respaldan; solo clientes y cuentas se tocan.
LISTAS = ["Account", "Customer", "Vendor", "Employee", "Item", "Class", "Department", "Term",
          "PaymentMethod", "TaxAgency", "TaxRate", "TaxCode", "Budget", "Attachable",
          "CompanyCurrency"]
# Transacciones: si aparece una sola, se bloquea (paso 2 del procedimiento, con su propio «envíalo»).
TRANSACCIONES = ["Invoice", "Payment", "SalesReceipt", "Deposit", "JournalEntry", "Purchase", "Bill",
                 "BillPayment", "VendorCredit", "CreditMemo", "RefundReceipt", "Estimate",
                 "PurchaseOrder", "Transfer", "TimeActivity", "CreditCardPayment",
                 "InventoryAdjustment", "RecurringTransaction"]
# Datos de contacto que se borran de los clientes viejos con --borrar-datos (se guardan en el diario).
CONTACTO = ("GivenName", "MiddleName", "FamilyName", "Title", "Suffix", "CompanyName", "PrintOnCheckName",
            "PrimaryEmailAddr", "PrimaryPhone", "Mobile", "AlternatePhone", "Fax", "WebAddr",
            "BillAddr", "ShipAddr", "Notes")
SOLO_LECTURA = ("MetaData", "CurrentBalance", "CurrentBalanceWithSubAccounts", "FullyQualifiedName",
                "domain", "sparse")


# ---------------------------------------------------------------------------
# Destino: sandbox (lee y escribe) o real (solo lee)
# ---------------------------------------------------------------------------
class Destino:
    def __init__(self, nombre):
        self.nombre = nombre
        if nombre == "sandbox":
            self.cfg = qs.leer_config()
            self.realm = qs.cargar_tokens(self.cfg["token_file"])["realm_id"]
            if self.realm != qs.SANDBOX_REALM_ID:
                raise qs.ErrorQBO("Los tokens no son de la empresa de pruebas Advanced. No se hace nada.", 2)
            self.base = f"{qs.API_BASE}/v3/company/{self.realm}/"
        else:
            import qbo_produccion as qp  # solo GET: ese módulo no tiene funciones de escritura
            self.qp = qp
            self.cfg = qp.config()
            self.realm = qp.REALM_REAL
        # Registros que se pueden escribir en la real: los fija main() solo después de validar la
        # huella del plan (aplicar) o la del diario (revertir). Vacío = la real no se escribe.
        self.permitidos = set()

    def get(self, ruta, **params):
        params["minorversion"] = MINOR
        ruta = ruta + "?" + urllib.parse.urlencode(params)
        if self.nombre == "sandbox":
            return qs.api_get(self.cfg, self.base + ruta)
        try:
            return self.qp.api_get(self.cfg, ruta)
        except self.qp.ErrorQBO as e:
            err = qs.ErrorQBO(str(e), getattr(e, "exit_code", 1))
            err.status = getattr(e, "status", None)
            err.cuerpo = getattr(e, "cuerpo", None)
            raise err

    def post(self, ruta, cuerpo):
        """Escribe (sandbox, o real solo en self.permitidos). Ante HTTP 429 espera 5, 15 y 45 s antes de rendirse."""
        if self.nombre == "real":
            self.autorizado(ruta, cuerpo)
        for espera in (5, 15, 45, None):
            try:
                return self._post(ruta, cuerpo)
            except qs.ErrorQBO as e:
                if getattr(e, "status", None) != 429 or espera is None:
                    raise
                time.sleep(espera)

    def _post(self, ruta, cuerpo):
        if self.nombre == "real":
            return self._post_real(ruta, cuerpo)
        import json as _j
        import urllib.request
        url = self.base + ruta + "?" + urllib.parse.urlencode({"minorversion": MINOR})
        tokens = qs.tokens_vigentes(self.cfg)
        for intento in (1, 2):
            req = urllib.request.Request(url, data=_j.dumps(cuerpo).encode("utf-8"), method="POST", headers={
                "Authorization": "Bearer " + tokens["access_token"],
                "Accept": "application/json", "Content-Type": "application/json"})
            try:
                return qs._http(req, "Escritura en el sandbox")
            except qs.ErrorQBO as e:
                if getattr(e, "status", None) == 401 and intento == 1:
                    tokens = qs.renovar(self.cfg, tokens)
                    continue
                raise

    def autorizado(self, ruta, cuerpo):
        clave = ({"customer": "Customer", "account": "Account"}.get(ruta), str(cuerpo.get("Id")))
        if clave not in self.permitidos:
            raise qs.ErrorQBO(f"Escritura no autorizada en la real ({ruta} Id {cuerpo.get('Id')}).", 2)
        if ruta == "customer" and not cuerpo.get("sparse"):
            raise qs.ErrorQBO("En la real los clientes solo se escriben en modo sparse (sin borrar datos).", 2)

    def _post_real(self, ruta, cuerpo):
        """Escritura en la empresa real: solo clientes y cuentas del plan validado."""
        import urllib.request
        self.autorizado(ruta, cuerpo)
        qp = self.qp
        url = (f"{qp.API_BASE}/v3/company/{qp.REALM_REAL}/{ruta}?"
               + urllib.parse.urlencode({"minorversion": MINOR}))
        try:
            t = qp._cargar_tokens()
            if t["access_expires_at"] - qp.MARGEN_S <= time.time():
                t = qp.renovar(self.cfg, t)
            for intento in (1, 2):
                req = urllib.request.Request(url, data=json.dumps(cuerpo).encode("utf-8"), method="POST",
                                             headers={"Authorization": "Bearer " + t["access_token"],
                                                      "Accept": "application/json",
                                                      "Content-Type": "application/json"})
                try:
                    return qp._http(req, "Escritura en la empresa real")
                except qp.ErrorQBO as e:
                    if getattr(e, "status", None) == 401 and intento == 1:
                        t = qp.renovar(self.cfg, t)
                        continue
                    raise
        except qp.ErrorQBO as e:
            err = qs.ErrorQBO(str(e), getattr(e, "exit_code", 1))
            err.status = getattr(e, "status", None)
            err.cuerpo = getattr(e, "cuerpo", None)
            raise err

    def consultar(self, entidad, donde=""):
        """Todas las filas de una entidad, paginando. En listas incluye las inactivas."""
        filas, inicio = [], 1
        while True:
            q = f"select * from {entidad} {donde} startposition {inicio} maxresults 1000".replace("  ", " ")
            resp = self.get("query", query=q)
            if "QueryResponse" not in resp:  # vacía legítima = {"QueryResponse": {}}; ausente = error
                raise qs.ErrorQBO(f"Respuesta de {entidad} sin QueryResponse")
            lote = resp["QueryResponse"].get(entidad, [])
            filas += lote
            if len(lote) < 1000:
                return filas
            inicio += 1000


def carpeta(destino):
    """Carpeta privada (700). Si no se puede asegurar, no se sigue: guarda datos de clientes."""
    c = CARPETA / destino
    c.mkdir(parents=True, exist_ok=True)
    CARPETA.chmod(0o700)
    c.chmod(0o700)
    if c.stat().st_uid != os.getuid():
        raise qs.ErrorQBO(f"{c} no es de este usuario. No se hace nada.", 2)
    return c


def abrir_privado(ruta):
    """Crea un archivo nuevo con permisos 600 (falla si ya existe)."""
    fd = os.open(ruta, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    sync_dir(Path(ruta).parent)
    return os.fdopen(fd, "w", encoding="utf-8")


def sync_dir(c):
    """fsync de la carpeta: que la entrada del archivo nuevo o renombrado sobreviva a un corte."""
    fd = os.open(c, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def guardar(ruta, datos):
    with abrir_privado(ruta) as f:
        f.write(json.dumps(datos, ensure_ascii=False, indent=1))
        f.flush()
        os.fsync(f.fileno())
    return ruta


def bloquear(c):
    """Un solo proceso a la vez por destino (aplicar, revertir)."""
    f = open(c / ".bloqueo", "a")
    try:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        raise qs.ErrorQBO("Ya hay otra limpieza o reversión en marcha en este destino. No se hace nada.", 2)
    return f


# ---------------------------------------------------------------------------
# Inventario (solo lectura)
# ---------------------------------------------------------------------------
def inventario(d):
    datos = {"realm_id": d.realm, "fecha": time.strftime("%Y-%m-%d %H:%M:%S"), "listas": {},
             "transacciones": {}, "no_consultable": {}}
    for ent in LISTAS:
        donde = "where Active in (true, false)" if ent in ("Account", "Customer", "Vendor", "Employee",
                                                           "Item", "Class", "Department", "Term",
                                                           "PaymentMethod") else ""
        try:
            datos["listas"][ent] = d.consultar(ent, donde)
        except qs.ErrorQBO as e:
            datos["no_consultable"][ent] = str(e)[:200]
    for ent in TRANSACCIONES:
        try:
            datos["transacciones"][ent] = d.consultar(ent)
        except qs.ErrorQBO as e:
            datos["no_consultable"][ent] = str(e)[:200]
    for clave, ruta, params in (("empresa", f"companyinfo/{d.realm}", {}), ("preferencias", "preferences", {}),
                                ("balance_comprobacion", "reports/TrialBalance",
                                 {"start_date": "2000-01-01", "end_date": time.strftime("%Y-%m-%d"),
                                  "accounting_method": "Accrual"})):
        try:
            datos[clave] = d.get(ruta, **params)
        except qs.ErrorQBO as e:
            datos["no_consultable"][clave] = str(e)[:200]
    return datos


def total_balance(datos):
    """Suma de valores absolutos de la columna de importes del balance de comprobación."""
    rep = datos.get("balance_comprobacion")
    if not rep or "Rows" not in rep or "Header" not in rep:
        return None  # sin informe reconocible no hay evidencia de saldo cero
    total, desconocido = 0.0, []

    def recorrer(filas):
        nonlocal total
        for f in filas:
            if f.get("ColData"):  # filas de datos (QBO no siempre pone type="Data")
                for col in f["ColData"][1:]:
                    try:
                        total += abs(float(col.get("value") or 0))
                    except ValueError:
                        desconocido.append(col.get("value"))
            if "Rows" in f:
                recorrer(f["Rows"].get("Row", []))
    recorrer(rep.get("Rows", {}).get("Row", []))
    # Respaldo de la comprobación: saldos actuales de las cuentas, por si el informe viene vacío.
    for c in datos["listas"].get("Account", []):
        try:
            total += abs(float(c.get("CurrentBalance") or 0))
        except (TypeError, ValueError):
            desconocido.append(c.get("CurrentBalance"))
    return None if desconocido else round(total, 2)


def resumen(datos):
    lin = [f"Empresa {datos['realm_id'][-4:]} · {datos['fecha']}"]
    for ent, filas in datos["listas"].items():
        act = sum(1 for f in filas if f.get("Active", True))
        lin.append(f"  {ent:16} {len(filas):5} ({act} activos)")
    tx = {k: len(v) for k, v in datos["transacciones"].items() if v}
    lin.append("  Transacciones: " + (", ".join(f"{k} {v}" for k, v in tx.items()) if tx else "ninguna"))
    lin.append(f"  Balance de comprobación (suma de valores absolutos): {total_balance(datos)}")
    cur = (datos.get("preferencias") or {}).get("Preferences", {}).get("CurrencyPrefs", {})
    lin.append(f"  Moneda base: {(cur.get('HomeCurrency') or {}).get('value')} · "
               f"multidivisa: {'activada' if cur.get('MultiCurrencyEnabled') else 'apagada'}")
    if datos["no_consultable"]:
        lin.append("  NO CONSULTABLE: " + ", ".join(datos["no_consultable"]))
    return "\n".join(lin)


# ---------------------------------------------------------------------------
# Plan (solo lectura)
# ---------------------------------------------------------------------------
def profundidad(r, campo_padre, por_id):
    n, actual = 0, r
    while (actual.get(campo_padre) or {}).get("value") and n < 20:
        actual = por_id.get(actual[campo_padre]["value"], {})
        n += 1
    return n


def planear(datos, conservar_ids, prefijo="", revisado=(), sin_numero="vaciar", borrar_datos=False):
    """prefijo (solo ensayo en el sandbox): limita la limpieza a los registros sembrados, cuyo nombre
    empieza así; los bloqueos de empresa (transacciones, balance) pasan a avisos porque el sandbox trae
    datos de ejemplo. revisado: entidades no consultables que Isaac revisó a mano en pantalla."""
    bloqueos, avisos, pasos, conservadas = [], [], [], []
    de_empresa = avisos if prefijo else bloqueos
    for ent, err in datos["no_consultable"].items():
        if ent in revisado and ent not in ("Customer", "Account", "balance_comprobacion"):
            avisos.append(f"{ent} no consultable por la API; revisado a mano")
        else:
            bloqueos.append(f"no se pudo consultar {ent} (revisarlo a mano y repetir con --revisado {ent}): "
                            f"{err[:120]}")
    for ent, filas in datos["transacciones"].items():
        if filas:
            de_empresa.append(f"hay {len(filas)} {ent}: las transacciones van aparte, con su propio «envíalo»")
    tb = total_balance(datos)
    if tb is None:
        de_empresa.append("no se pudo comprobar el balance de comprobación (informe ausente o ilegible)")
    elif tb:
        de_empresa.append(f"el balance de comprobación no está en cero ({tb})")

    if not prefijo:
        for ent, lista in (("Vendor", bloqueos), ("Employee", avisos), ("Item", avisos)):
            n = sum(1 for x in datos["listas"].get(ent, []) if x.get("Active", True))
            if n:
                lista.append(f"hay {n} {ent} activos: comparten nombres con los clientes; revisar antes de cargar")

    def mio(nombre):
        return not prefijo or nombre.startswith(prefijo)

    clientes = datos["listas"].get("Customer", [])
    por_id = {c["Id"]: c for c in clientes}
    for c in sorted(clientes, key=lambda c: -profundidad(c, "ParentRef", por_id)):
        if not c.get("Active", True) and nombre_de(c, "Customer").startswith(PREFIJO_CLIENTE):
            continue  # ya limpio
        if not mio(c["DisplayName"]):
            continue
        if float(c.get("Balance") or 0) or float(c.get("BalanceWithJobs") or 0):
            bloqueos.append(f"cliente Id {c['Id']} tiene saldo")
            continue
        if not c.get("Active", True) and nombre_de(c, "Customer").endswith(SUFIJOS_INACTIVO):
            bloqueos.append(f"cliente Id {c['Id']} inactivo con sufijo de inactivo doble: nombre original ambiguo")
            continue
        paso = {"tipo": "Customer", "Id": c["Id"], "SyncToken": c["SyncToken"],
                "antes": {"DisplayName": nombre_de(c, "Customer"), "Active": c.get("Active", True)},
                "despues": {"DisplayName": f"{PREFIJO_CLIENTE}{c['Id']}", "Active": False}}
        if borrar_datos:
            paso["antes"].update({k: c[k] for k in CONTACTO if k in c})
            paso["despues"]["_borrar"] = True
        pasos.append(paso)

    cuentas = datos["listas"].get("Account", [])
    por_id = {a["Id"]: a for a in cuentas}
    for sub in sorted(SUBTIPOS_SISTEMA):
        cand = [a for a in cuentas if a.get("AccountSubType") == sub and a.get("Active", True)]
        elegidas = [a for a in cand if a["Id"] in conservar_ids]
        if len(cand) == 1:
            conservadas.append(cand[0]["Id"])
        elif len(cand) > 1 and len(elegidas) == 1:
            conservadas.append(elegidas[0]["Id"])
        elif len(cand) > 1 and len(elegidas) == len(cand):
            # Isaac las nombró todas: se conservan todas (14 dic: QBO no deja tocar la 422, segunda
            # RetainedEarnings, porque ya existe la 315)
            conservadas.extend(a["Id"] for a in cand)
        elif len(cand) > 1:
            conservadas.extend(a["Id"] for a in cand)  # ninguna se toca hasta decidir
            bloqueos.append(f"hay {len(cand)} cuentas activas {sub} (Id {', '.join(a['Id'] for a in cand)}): "
                            "decir cuál se conserva con --conservar")
    for a in sorted(cuentas, key=lambda a: -profundidad(a, "ParentRef", por_id)):
        if a["Id"] in conservadas or a["Id"] in conservar_ids:
            continue
        if not a.get("Active", True) and nombre_de(a, "Account").startswith(PREFIJO_CUENTA):
            continue
        if not mio(a["Name"]):
            continue
        if float(a.get("CurrentBalance") or 0) or float(a.get("CurrentBalanceWithSubAccounts") or 0):
            bloqueos.append(f"cuenta Id {a['Id']} tiene saldo")
            continue
        if not a.get("Active", True) and nombre_de(a, "Account").endswith(SUFIJOS_INACTIVO):
            bloqueos.append(f"cuenta Id {a['Id']} inactiva con sufijo de inactivo doble: nombre original ambiguo")
            continue
        pasos.append({"tipo": "Account", "Id": a["Id"], "SyncToken": a["SyncToken"],
                      "antes": {"Name": nombre_de(a, "Account"), "AcctNum": a.get("AcctNum"),
                                "Active": a.get("Active", True)},
                      "despues": {"Name": f"{PREFIJO_CUENTA}{a['Id']}",
                                  "AcctNum": "" if sin_numero == "vaciar" else f"Z{a['Id']}", "Active": False}})
    return {"realm_id": datos["realm_id"], "fecha": time.strftime("%Y-%m-%d %H:%M:%S"), "prefijo": prefijo,
            "conservadas": conservadas, "bloqueos": bloqueos, "avisos": avisos, "pasos": pasos}


def huella(plan):
    """Hash del plan completo (empresa, fecha, opciones, cuentas conservadas, pasos con antes y
    después), salvo la propia huella. Dos planes que harían cosas distintas tienen huellas distintas."""
    base = json.dumps({k: v for k, v in plan.items() if k != "huella"}, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(base.encode("utf-8")).hexdigest()[:12]


# ---------------------------------------------------------------------------
# Diarios: una línea por paso y por escritura, con fsync
# ---------------------------------------------------------------------------
class Diario:
    def __init__(self, ruta, huella_plan):
        self.ruta, self.huella = ruta, huella_plan
        self.f = abrir_privado(ruta)

    def __call__(self, **campos):
        # ensure_ascii: ningún carácter de un nombre (U+2028, U+0085...) puede partir la línea
        self.f.write(json.dumps({"t": time.time(), "huella": self.huella, **campos}, ensure_ascii=True) + "\n")
        self.f.flush()
        os.fsync(self.f.fileno())

    def cerrar(self):
        self.f.close()


def leer_diario(ruta):
    """Lee un diario. Una última línea cortada (caída a mitad de escritura) se ignora con aviso."""
    crudo = ruta.read_bytes()
    lineas = crudo.split(b"\n")
    if lineas and lineas[-1] == b"":
        lineas.pop()
    cola_cortada = bool(crudo) and not crudo.endswith(b"\n")  # solo esa puede venir de un corte
    filas = []
    for i, linea in enumerate(lineas):
        try:
            filas.append(json.loads(linea.decode("utf-8")))
        except ValueError:  # incluye UnicodeDecodeError
            if i != len(lineas) - 1 or not cola_cortada:
                raise qs.ErrorQBO(f"{ruta.name}: línea {i + 1} dañada. Revisarlo a mano.", 2)
            print(f"  aviso: {ruta.name} termina en una línea cortada; se ignora", file=sys.stderr)
    return filas


def registro(rutas, h):
    """Une diarios de aplicación y de reversión de la huella h, en orden de tiempo. Por registro:
    último SyncToken que escribimos, dirección del último paso ('despues' o 'antes') y si terminó.
    Una línea de otra huella o de un tipo desconocido detiene todo."""
    filas = []
    for ruta in rutas:
        for r in leer_diario(ruta):
            if r.get("huella") != h or r.get("tipo") not in ("Customer", "Account") \
                    or r.get("fase") not in ("va", "post", "hecho", "difiere", "rechazo", "anulado"):
                raise qs.ErrorQBO(f"{ruta.name}: línea ajena al plan {h}. Revisarlo a mano.", 2)
            filas.append(r)
    filas.sort(key=lambda r: r["t"])
    reg = {}
    for r in filas:
        k = (r["tipo"], r["Id"])
        if r["fase"] == "anulado":  # 'conciliar': un 'va' solitario cuya escritura nunca llegó a QBO
            e = reg.get(k)
            if not e or not e.get("abierto") or e["token"] is not None or e["lineas"] != 1:
                raise qs.ErrorQBO(f"Diario: anulado de {r['tipo']} Id {r['Id']} fuera de lugar. Revisarlo a mano.", 2)
            del reg[k]
            continue
        e = reg.setdefault(k, {"token": None, "final": False, "campo": None, "lineas": 0})
        e["lineas"] += 1
        if r["fase"] == "va":
            e["campo"], e["final"], e["abierto"], e["conservada"] = r["campo"], False, True, False
            e["rechazo"], e["base"], e["posts"] = False, r.get("SyncToken"), 0
        elif not e.get("abierto"):
            raise qs.ErrorQBO(f"Diario: {r['fase']} de {r['tipo']} Id {r['Id']} sin 'va' previo. Revisarlo a mano.", 2)
        elif r["fase"] == "rechazo":
            if r["tipo"] != "Account" or e["campo"] != "despues":
                raise qs.ErrorQBO(f"Diario: rechazo de {r['tipo']} Id {r['Id']} fuera de lugar. Revisarlo a mano.", 2)
            e["rechazo"] = True
        else:
            if r["fase"] == "post":
                e["posts"] = e.get("posts", 0) + 1
            e["token"], e["final"] = r["SyncToken"], r["fase"] == "hecho"
            e["conservada"] = bool(r.get("conservada_qbo"))
            if e["final"]:
                e["abierto"] = False
    return reg


def diarios_de(c, h):
    return sorted(c.glob(f"diario-*-{h}.jsonl")) + sorted(c.glob(f"reversion-*-{h}.jsonl"))


def plan_por_huella(c, h):
    """Busca el plan con esa huella y comprueba que el archivo no fue alterado."""
    for ruta in sorted(c.glob("plan-*.json"), reverse=True):
        plan = json.loads(ruta.read_text(encoding="utf-8"))
        if plan.get("huella") == h:
            if "manifiesto" not in plan or huella(plan) != h:
                raise qs.ErrorQBO(f"{ruta.name} no cuadra con su huella o es de una versión anterior.", 2)
            return plan
    raise qs.ErrorQBO(f"No hay plan con huella {h}.", 2)


# ---------------------------------------------------------------------------
# Escribir
# ---------------------------------------------------------------------------
def leer_uno(d, tipo, id_):
    return d.get(f"{tipo.lower()}/{id_}")[tipo]


class CuentaProtegida(Exception):
    """QBO no deja desactivar la cuenta (p. ej. ligada a la banca en línea): se devolvió a su estado
    original y se conserva."""
    def __init__(self, registro):
        super().__init__(f"Account Id {registro['Id']} protegida por QBO")
        self.registro = registro


def protegida_por_qbo(e):
    """Rechazo de QBO a desactivar una cuenta ligada a la banca en línea (12 dic, cuenta 295):
    HTTP 400 cuyo JSON trae SOLO errores 6000 y, en ese mismo error, el texto «No puede eliminar esta
    cuenta ... Banca en línea» (o su versión en inglés). Cualquier otra cosa no es esto y detiene la
    corrida (auditoría de Astra 6.3, 12 dic)."""
    if getattr(e, "status", None) != 400:
        return False
    crudo = getattr(e, "cuerpo", None) or str(e)
    try:
        errores = json.loads(crudo[crudo.index("{"):])["Fault"]["Error"]
    except (ValueError, KeyError, TypeError):
        return False
    if not isinstance(errores, list) or not errores:
        return False
    for x in errores:
        if not isinstance(x, dict) or str(x.get("code")) != "6000":
            return False
        texto = f"{x.get('Message', '')} {x.get('Detail', '')}"
        es = "No puede eliminar esta cuenta" in texto and "Banca en l" in texto
        en = "online banking" in texto.lower() and ("delete" in texto.lower() or "inactiv" in texto.lower())
        if not (es or en):
            return False
    return True


def escribir(d, tipo, actual, cambios, nota=lambda r: None, antes=None, rechazo=lambda e: None):
    """nota(registro) se llama tras cada POST aceptado, para dejar el SyncToken en el diario.
    rechazo(error) deja en el diario el rechazo de banca en línea ANTES de restaurar la cuenta."""
    if tipo == "Customer" and cambios.get("_borrar"):
        if d.nombre == "real":
            raise qs.ErrorQBO("Borrar datos de clientes no está permitido en la real.", 2)
        # Actualización completa sin los campos de contacto: QBO los vacía.
        cuerpo = {k: v for k, v in actual.items() if k not in SOLO_LECTURA and k not in CONTACTO}
        cuerpo.update({k: v for k, v in cambios.items() if k != "_borrar"})
    elif tipo == "Customer":
        cuerpo = {"Id": actual["Id"], "SyncToken": actual["SyncToken"], "sparse": True, **cambios}
    else:
        return escribir_cuenta(d, actual, cambios, nota, antes, rechazo)
    nueva = d.post(tipo.lower(), cuerpo)[tipo]
    nota(nueva)
    return nueva


def escribir_cuenta(d, actual, cambios, nota=lambda r: None, antes=None, rechazo=lambda e: None):
    """Ensayo del 10 dic: si la misma petición lleva Active=false, QBO desactiva la cuenta pero ignora
    el nombre y el número. Por eso van en dos escrituras: primero nombre y número con la cuenta activa
    (si estaba inactiva, se reactiva un momento) y después, si toca, desactivar."""
    cuerpo = {k: v for k, v in actual.items() if k not in SOLO_LECTURA}
    cuerpo.update(Name=cambios["Name"], Active=True)
    if cambios.get("AcctNum"):
        cuerpo["AcctNum"] = cambios["AcctNum"]
    else:
        cuerpo.pop("AcctNum", None)  # actualización completa sin el campo: QBO lo vacía (Gemini)
    nueva = d.post("account", cuerpo)["Account"]
    nota(nueva)
    if cambios["Active"]:
        return nueva
    falla = comprobar(nueva, "Account", {**cambios, "Active": True})
    if falla or nueva.get("Id") != actual["Id"]:
        raise qs.ErrorQBO(f"Account Id {actual['Id']}: tras la primera escritura el {falla or 'Id'} no es el "
                          "pedido; no se desactiva")
    time.sleep(PAUSA_S)
    cuerpo = {k: v for k, v in nueva.items() if k not in SOLO_LECTURA}
    cuerpo["Active"] = False
    try:
        desactivada = d.post("account", cuerpo)["Account"]
    except qs.ErrorQBO as e:
        if antes is None or not protegida_por_qbo(e) or antes.get("Active") is False:
            raise
        # QBO no deja desactivarla: se anota el rechazo (evidencia para reanudar y revertir) y se le
        # devuelven su nombre y número originales; se conserva.
        rechazo(e)
        time.sleep(PAUSA_S)
        cuerpo = {k: v for k, v in nueva.items() if k not in SOLO_LECTURA}
        cuerpo.update(Name=antes["Name"], Active=True)
        if antes.get("AcctNum"):
            cuerpo["AcctNum"] = antes["AcctNum"]
        else:
            cuerpo.pop("AcctNum", None)
        restaurada = d.post("account", cuerpo)["Account"]
        nota(restaurada)
        raise CuentaProtegida(restaurada)
    nota(desactivada)
    return desactivada


def nombre_de(r, tipo):
    """Nombre sin el sufijo que QBO añade a lo inactivo (« (deleted)» en inglés, « (eliminado)» en
    español). En un registro activo el nombre se toma literal (puede terminar así de verdad)."""
    n = r.get("DisplayName" if tipo == "Customer" else "Name", "")
    if not r.get("Active", True):
        for s in SUFIJOS_INACTIVO:
            if n.endswith(s):
                return n[:-len(s)]
    return n


def comprobar(r, tipo, esperado):
    if nombre_de(r, tipo) != esperado.get("DisplayName", esperado.get("Name")):
        return "nombre"
    if r.get("Active", True) != esperado["Active"]:
        return "estado"
    if tipo == "Account" and (r.get("AcctNum") or "") != (esperado.get("AcctNum") or ""):
        return "número"
    if esperado.get("_borrar") and any(r.get(k) for k in CONTACTO if k not in ("BillAddr", "ShipAddr")):
        return "contacto"
    return ""


def ejecutar(d, pasos, diario, campo):
    """Aplica pasos[i][campo] en orden. Antes de cada registro comprueba que su SyncToken sigue
    siendo el esperado (p["SyncToken"]). Para al primer error. Devuelve cuántos hizo."""
    hechos = 0
    for p in pasos:
        actual = leer_uno(d, p["tipo"], p["Id"])
        if actual["SyncToken"] != p["SyncToken"]:
            raise qs.ErrorQBO(f"{p['tipo']} Id {p['Id']} cambió después de la comprobación; se detiene")
        diario(fase="va", campo=campo, **p)
        try:
            nuevo = escribir(d, p["tipo"], actual, p[campo],
                             lambda r, p=p: diario(fase="post", tipo=p["tipo"], Id=p["Id"], SyncToken=r["SyncToken"]),
                             p["antes"] if campo == "despues" else None,
                             lambda e, p=p: diario(fase="rechazo", tipo=p["tipo"], Id=p["Id"],
                                                   motivo="banca en linea (HTTP 400, 6000)"))
        except CuentaProtegida as cp:
            r = cp.registro
            falla = comprobar(r, "Account", {**p["antes"], "Active": True})
            diario(fase="hecho" if not falla else "difiere", tipo="Account", Id=p["Id"], SyncToken=r["SyncToken"],
                   conservada_qbo=True, leido={"nombre": r.get("Name"), "AcctNum": r.get("AcctNum"),
                                               "Active": r.get("Active")})
            if falla:
                raise qs.ErrorQBO(f"Account Id {p['Id']}: QBO no deja desactivarla y no volvió a su {falla} original; "
                                  "se detiene")
            print(f"  Account Id {p['Id']} «{p['antes']['Name']}»: QBO no deja desactivarla (banca en línea); "
                  "se dejó como estaba y se conserva")
            hechos += 1
            time.sleep(PAUSA_S)
            continue
        falla = comprobar(nuevo, p["tipo"], p[campo])
        diario(fase="hecho" if not falla else "difiere", tipo=p["tipo"], Id=p["Id"], SyncToken=nuevo["SyncToken"],
               leido={"nombre": nuevo.get("DisplayName", nuevo.get("Name")), "AcctNum": nuevo.get("AcctNum"),
                      "Active": nuevo.get("Active")})
        if falla:
            raise qs.ErrorQBO(f"{p['tipo']} Id {p['Id']}: QBO no dejó el {falla} como se pidió; se detiene")
        hechos += 1
        time.sleep(PAUSA_S)
    return hechos


def actuales(datos):
    return {(t_, x["Id"]): x for t_ in ("Customer", "Account") for x in datos["listas"].get(t_, [])}


def preparar_aplicar(plan, datos, reg):
    """Compara TODO el plan con la empresa antes de la primera escritura. Devuelve (pendientes,
    hechos, conflictos). Pendiente: SyncToken igual al del plan y sin diario. Hecho: lo escribimos
    nosotros (SyncToken igual al último anotado) y está como pide el plan; si el diario no lo cerró
    ('difiere' o caída tras el POST), se apunta en conciliados para cerrarlo. Lo demás es conflicto."""
    act = actuales(datos)
    pendientes, hechos, conflictos = [], 0, []
    conciliados = []
    en_plan = {(p["tipo"], p["Id"]) for p in plan["pasos"]}
    man = {(t_, i): tok for t_, filas in plan["manifiesto"].items() for i, tok in filas.items()}
    for k, a in act.items():  # todo lo que no está en el plan debe seguir idéntico (incluidas 347, 315...)
        if k not in man:
            conflictos.append(f"{k[0]} Id {k[1]} es nuevo desde el plan")
        elif k not in en_plan and a["SyncToken"] != man[k]:
            conflictos.append(f"{k[0]} Id {k[1]} (fuera del plan) cambió desde el plan")
    for k in man.keys() - act.keys():
        conflictos.append(f"{k[0]} Id {k[1]} ya no existe")
    for k in reg.keys() - en_plan:
        conflictos.append(f"el diario menciona {k[0]} Id {k[1]}, que no está en el plan")
    for p in plan["pasos"]:
        k = (p["tipo"], p["Id"])
        a, r = act.get(k), reg.get(k)
        nombre_antes = p["antes"].get("DisplayName", p["antes"].get("Name")) or ""
        if p["antes"].get("Active") is False and nombre_antes.endswith(SUFIJOS_INACTIVO):
            # Plan hecho por un script que no conocía ese sufijo (« (eliminado)» antes del PR 26): su
            # «antes» lleva el sufijo de QBO y la reversión no sería exacta (auditoría de Astra 6.3).
            conflictos.append(f"{p['tipo']} Id {p['Id']}: el plan guarda su nombre inactivo con el sufijo de "
                              "QBO; hacer un plan nuevo")
        if a is None:
            conflictos.append(f"{p['tipo']} Id {p['Id']} ya no existe")
        elif r and r["final"] and r.get("conservada") \
                and not comprobar(a, p["tipo"], {**p["antes"], "Active": True}):
            hechos += 1  # QBO no la deja desactivar; volvió a su estado original y se conserva (su
            #              SyncToken puede cambiar con la banca en línea: basta el estado)
        elif r and r["final"] and r["campo"] == "despues" and r["token"] == a["SyncToken"]:
            falla = comprobar(a, p["tipo"], p["despues"])
            if falla:
                conflictos.append(f"{p['tipo']} Id {p['Id']} figura hecho pero el {falla} no cuadra")
            else:
                hechos += 1
        elif r and r["campo"] == "despues" and r["token"] == a["SyncToken"] \
                and not comprobar(a, p["tipo"], p["despues"]):
            hechos += 1  # sufijo de inactivo en otro idioma (12 dic) o caída después del POST
            conciliados.append((p, a["SyncToken"], False))
        elif r and r.get("rechazo") and p["tipo"] == "Account" and r["campo"] == "despues" \
                and r["token"] == a["SyncToken"] and p["antes"].get("Active") is not False \
                and not comprobar(a, "Account", {**p["antes"], "Active": True}):
            hechos += 1  # corte justo después de devolverle su estado a una cuenta protegida por QBO
            conciliados.append((p, a["SyncToken"], True))
        elif r and p["tipo"] == "Account" and r["campo"] == "despues" and r["token"] == a["SyncToken"] \
                and not comprobar(a, "Account", {**p["despues"], "Active": True}):
            # Cuenta que quedó renombrada y activa (paró entre sus dos escrituras): se continúa desde
            # ahí con el SyncToken que dejamos nosotros.
            pendientes.append({**p, "SyncToken": a["SyncToken"]})
        elif a["SyncToken"] == p["SyncToken"] and not r:
            pendientes.append(p)
        else:
            conflictos.append(f"{p['tipo']} Id {p['Id']} cambió desde el plan"
                              + (" (quedó a medias en una ejecución anterior)" if r else ""))
    return pendientes, hechos, conflictos, conciliados


def preparar_revertir(plan, datos, reg):
    """Qué y a qué estado se revierte sale del PLAN (Id, tipo y «antes» aprobados); del diario solo
    sale el último SyncToken que escribimos. Por registro: ya como antes (se salta), sigue como lo
    dejamos (se revierte, aunque esté a medias en una dirección u otra) o lo cambió otra persona
    (conflicto: no se escribe nada)."""
    act = actuales(datos)
    pasos, iguales, conflictos = [], 0, []
    for k in reg.keys() - {(p["tipo"], p["Id"]) for p in plan["pasos"]}:
        conflictos.append(f"el diario menciona {k[0]} Id {k[1]}, que no está en el plan")
    for p in plan["pasos"]:
        k = (p["tipo"], p["Id"])
        r, a = reg.get(k), act.get(k)
        if not r:
            continue  # este plan nunca lo tocó
        if a is None:
            conflictos.append(f"{k[0]} Id {k[1]} ya no existe")
        elif not comprobar(a, k[0], p["antes"]):
            iguales += 1
        elif r["token"] is not None and r["token"] == a["SyncToken"]:
            # Estados que pudimos dejar: el «después», o a medias (nombre y número de uno de los dos
            # extremos con el estado del otro, porque las cuentas van en dos escrituras).
            permitidos = [p["despues"], {**p["despues"], "Active": True}, {**p["antes"], "Active": True}]
            if k[0] == "Account":  # QBO renombró pero no liberó el número (se paró antes de desactivar)
                permitidos.append({**p["despues"], "AcctNum": p["antes"].get("AcctNum"), "Active": True})
                if (r["campo"] == "antes" and not r["final"]) or r.get("rechazo"):
                    # reversión cortada, o restauración tras el rechazo de banca en línea que devolvió el
                    # nombre pero no el número
                    permitidos.append({**p["antes"], "AcctNum": p["despues"].get("AcctNum"), "Active": True})
            if any(not comprobar(a, k[0], e) for e in permitidos):
                pasos.append({"tipo": k[0], "Id": k[1], "SyncToken": a["SyncToken"], "antes": p["antes"]})
            else:
                conflictos.append(f"{k[0]} Id {k[1]} no está en ningún estado que la limpieza pudiera dejar")
        else:
            conflictos.append(f"{k[0]} Id {k[1]} cambió después de la limpieza (o su escritura quedó sin "
                              "respuesta): conciliar a mano")
    pasos.reverse()  # padres antes que hijos al reactivar
    return pasos, iguales, conflictos


def conciliar(plan, a, e, tipo, id_):
    """Decide qué hacer con un registro abierto ('va' sin cierre) mirando QBO. Devuelve ('hecho',
    token), ('anulado', None) o ('mano', motivo). Escrituras que faltan por anotar según tipo y fase:
    cliente 1 en total; cuenta 2 en total; menos los 'post' ya anotados en este paso. El SyncToken de
    QBO debe ser exactamente el último anotado más las que faltan: si alguien más tocó el registro,
    no cuadra y va a mano. Una cuenta protegida por QBO no se concilia aquí."""
    if a.get("Id") != id_:
        return "mano", f"QBO devolvió el Id {a.get('Id')} en vez de {id_}"
    p = next(x for x in plan["pasos"] if (x["tipo"], x["Id"]) == (tipo, id_))
    if not e or not e.get("abierto") or e["final"]:
        return "mano", "no tiene un paso abierto en el diario"
    if e["campo"] != "despues" or e.get("rechazo") or e.get("base") is None:
        return "mano", "el paso abierto no es una aplicación simple"
    total = 1 if tipo == "Customer" else 2
    nuestras = total - e.get("posts", 0)
    if nuestras < 0:
        return "mano", "el diario tiene más escrituras de las posibles"
    base = int(e["token"] if e["token"] is not None else e["base"])
    if tipo == "Account" and nuestras == 2 and not comprobar(a, tipo, p["despues"]):
        # el script anota la 1.ª escritura antes de mandar la 2.ª: desactivada sin ningún 'post' no
        # cuadra con nuestra forma de escribir (Astra, ronda 4)
        return "mano", "cuenta desactivada sin ninguna escritura anotada"
    if not comprobar(a, tipo, p["despues"]) and int(a["SyncToken"]) == base + nuestras:
        return "hecho", a["SyncToken"]
    if e["token"] is None and e["lineas"] == 1 and a["SyncToken"] == e["base"] == p["SyncToken"] \
            and not comprobar(a, tipo, p["antes"]):
        return "anulado", None
    return "mano", (f"QBO lo tiene con SyncToken {a['SyncToken']} (esperado {base + nuestras} si se escribió, "
                    f"{e['base']} si no) y {'como pide el plan' if not comprobar(a, tipo, p['despues']) else 'en otro estado'}")


def ultimo(c, patron):
    archivos = sorted(c.glob(patron))
    if not archivos:
        raise qs.ErrorQBO(f"No hay ningún {patron} en {c}. Ejecuta antes el paso anterior.", 2)
    return archivos[-1]


# ---------------------------------------------------------------------------
# Ensayo en el sandbox: sembrar registros parecidos a los restos de la real y probar la reutilización
# ---------------------------------------------------------------------------
ENSAYO = "ensayo-"


def sembrar(d):
    """Crea en el sandbox clientes (con subclientes) y cuentas (con subcuentas y número) de ensayo."""
    sello = time.strftime("%H%M%S")
    print(f"Prefijo de este ensayo: {ENSAYO}{sello}-")
    creados = {"clientes": [], "cuentas": []}
    for i in range(1, 9):
        c = d.post("customer", {"DisplayName": f"{ENSAYO}{sello}-cliente {i}",
                                "PrimaryEmailAddr": {"Address": f"ensayo{i}@example.com"}})["Customer"]
        creados["clientes"].append(c["Id"])
        if i <= 2:
            h = d.post("customer", {"DisplayName": f"{ENSAYO}{sello}-cliente {i}-sub",
                                    "ParentRef": {"value": c["Id"]}, "Job": True})["Customer"]
            creados["clientes"].append(h["Id"])
        time.sleep(PAUSA_S)
    for i in range(1, 6):
        a = d.post("account", {"Name": f"{ENSAYO}{sello}-cuenta {i}", "AcctNum": f"9{sello[-3:]}{i}",
                               "AccountType": "Other Expense", "AccountSubType": "OtherMiscellaneousExpense"})["Account"]
        creados["cuentas"].append(a["Id"])
        if i <= 2:
            h = d.post("account", {"Name": f"{ENSAYO}{sello}-cuenta {i}-sub", "AcctNum": f"8{sello[-3:]}{i}",
                                   "AccountType": "Other Expense", "AccountSubType": "OtherMiscellaneousExpense",
                                   "SubAccount": True, "ParentRef": {"value": a["Id"]}})["Account"]
            creados["cuentas"].append(h["Id"])
        time.sleep(PAUSA_S)
    try:  # duplicado de una cuenta de sistema, como pudo dejar el intento fallido
        a = d.post("account", {"Name": f"{ENSAYO}{sello}-fondos duplicados", "AccountType": "Other Current Asset",
                               "AccountSubType": "UndepositedFunds"})["Account"]
        creados["cuentas"].append(a["Id"])
        print(f"  Creada una cuenta UndepositedFunds duplicada (Id {a['Id']})")
    except qs.ErrorQBO as e:
        print(f"  QBO no deja crear otra UndepositedFunds: {str(e)[:160]}")
    print(f"Sembrados con prefijo {ENSAYO}{sello}-: {len(creados['clientes'])} clientes y "
          f"{len(creados['cuentas'])} cuentas")
    return f"{ENSAYO}{sello}-"


def reusar(d, c):
    """Tras limpiar, intenta crear un cliente y una cuenta con el nombre y número originales."""
    diarios = [x for x in sorted(c.glob("diario-*.jsonl"))
                if any(r["fase"] == "hecho" for r in leer_diario(x))]
    if not diarios:
        raise qs.ErrorQBO("No hay diario con pasos hechos.", 2)
    cli = cta = None
    for r in leer_diario(diarios[-1]):
        if r["fase"] != "va":
            continue
        if r["tipo"] == "Customer" and not cli:
            cli = r["antes"]
        if r["tipo"] == "Account" and r["antes"].get("AcctNum") and not cta:
            cta = r["antes"]
    ok = True
    for tipo, cuerpo in (("customer", cli and {"DisplayName": cli["DisplayName"]}),
                         ("account", cta and {"Name": cta["Name"], "AcctNum": cta["AcctNum"],
                                              "AccountType": "Other Expense",
                                              "AccountSubType": "OtherMiscellaneousExpense"})):
        if not cuerpo:
            ok = False
            print(f"  {tipo}: PRUEBA INCOMPLETA, no hay registro limpiado con el que probar")
            continue
        try:
            nuevo = d.post(tipo, cuerpo)
            print(f"  {tipo}: el nombre{' y el número' if tipo == 'account' else ''} quedaron libres "
                  f"(creado Id {list(nuevo.values())[0]['Id']})")
        except qs.ErrorQBO as e:
            ok = False
            print(f"  {tipo}: NO quedó libre: {str(e)[:200]}")
    return ok


def mostrar_sistema(c):
    """Cuentas de los subtipos de sistema del último inventario, para elegir cuál se conserva."""
    datos = json.loads(ultimo(c, "inventario-*.json").read_text(encoding="utf-8"))
    cuentas = datos["listas"].get("Account", [])
    for sub in sorted(SUBTIPOS_SISTEMA):
        filas = [a for a in cuentas if a.get("AccountSubType") == sub]
        print(f"{sub}: {len(filas) or 'NINGUNA'}")
        for a in sorted(filas, key=lambda a: int(a["Id"])):
            creada = (a.get("MetaData") or {}).get("CreateTime", "")[:10]
            print(f"  Id {a['Id']:>5} · {a.get('AcctNum') or '-':>6} · {a['Name'][:40]:40} · "
                  f"creada {creada} · {'activa' if a.get('Active', True) else 'inactiva'}")
    return 0


# ---------------------------------------------------------------------------
def a_medias(c):
    """Huellas con algún registro cuyo último paso no terminó (diarios sin revertir)."""
    huellas = {r.stem.rsplit("-", 1)[-1] for r in c.glob("diario-*-*.jsonl")}
    huellas = {h for h in huellas if len(h) == 12 and all(ch in "0123456789abcdef" for ch in h)}
    return sorted(h for h in huellas if any(not e["final"] for e in registro(diarios_de(c, h), h).values()))


def positivo(texto):
    n = int(texto)
    if n <= 0:
        raise argparse.ArgumentTypeError("debe ser un entero mayor que cero")
    return n


def main():
    p = argparse.ArgumentParser(description="Limpieza de restos en una empresa de QuickBooks")
    p.add_argument("modo", choices=["inventario", "plan", "aplicar", "revertir", "verificar", "sembrar", "reusar",
                                     "sistema", "conciliar"])
    p.add_argument("destino", choices=["sandbox", "real", "ensayo"],
                   help="'ensayo' = sandbox limitado a lo sembrado (atajo de --prefijo ensayo-)")
    p.add_argument("--conservar", default="", help="Ids de cuentas de sistema a conservar, separados por coma")
    p.add_argument("--tanda", type=positivo, default=None, help="con 'aplicar': solo N clientes y N//2+1 cuentas")
    p.add_argument("--todo", action="store_true", help="con 'aplicar real': todo lo pendiente (sin --tanda)")
    p.add_argument("--prefijo", default="", help="solo sandbox: limpiar solo lo sembrado con este prefijo")
    p.add_argument("--revisado", default="", help="entidades no consultables revisadas a mano, separadas por coma")
    p.add_argument("--id", default="", help="con 'conciliar': Id del registro abierto")
    p.add_argument("--tipo", choices=["Customer", "Account"], default="Customer", help="con 'conciliar'")
    p.add_argument("--huella", default="", help="huella del plan aprobado (obligatoria en la real para aplicar y revertir)")
    p.add_argument("--borrar-datos", action="store_true",
                   help="borrar también correo, teléfono, dirección y nombres de los clientes viejos")
    p.add_argument("--sin-numero", choices=["vaciar", "z"], default="vaciar",
                   help="cómo liberar el número de cuenta: vaciarlo o cambiarlo por Z<Id>")
    args = p.parse_args()
    if args.destino == "ensayo":  # atajo para la consola del VPS, que parte las líneas largas
        args.destino = "sandbox"
        args.prefijo = args.prefijo or ENSAYO
    conservar = {x.strip() for x in args.conservar.split(",") if x.strip()}
    revisado = {x.strip() for x in args.revisado.split(",") if x.strip()}
    opciones = dict(prefijo=args.prefijo, revisado=revisado, sin_numero=args.sin_numero,
                    borrar_datos=args.borrar_datos)
    cerrojo = None
    try:
        if args.prefijo and (args.destino == "real" or not args.prefijo.startswith(ENSAYO)):
            raise qs.ErrorQBO(f"--prefijo solo vale en el sandbox y empezando por «{ENSAYO}».", 2)
        if args.modo in ("sembrar", "reusar") and args.destino == "real":
            raise qs.ErrorQBO("'sembrar' y 'reusar' son solo para el sandbox. No se hace nada.", 2)
        if args.destino == "real" and args.modo in ("aplicar", "revertir") and not args.huella:
            raise qs.ErrorQBO(f"En la empresa real '{args.modo}' necesita --huella. No se hace nada.", 2)
        if args.destino == "real" and args.borrar_datos:
            raise qs.ErrorQBO("--borrar-datos no se usa en la real (decisión de Isaac del 10 dic).", 2)
        if args.destino == "real" and args.modo == "aplicar" and bool(args.tanda) == args.todo:
            raise qs.ErrorQBO("En la real hay que elegir --tanda N o --todo. No se hace nada.", 2)
        if args.modo == "aplicar" and (args.conservar or args.revisado or args.borrar_datos
                                       or args.sin_numero != "vaciar"):
            raise qs.ErrorQBO("Al aplicar, las opciones las fija el plan; repite 'plan' con ellas.", 2)
        if args.modo == "sistema":  # solo lee el último inventario guardado; no llama a la API
            return mostrar_sistema(carpeta(args.destino))
        d = Destino(args.destino)
        c = carpeta(args.destino)
        sello = time.strftime("%Y%m%d-%H%M%S") + f"{time.time_ns() // 1000 % 10**6:06d}-{os.getpid()}"

        if args.modo == "sembrar":
            prefijo = sembrar(d)
            print(f"Siguiente: plan sandbox --prefijo {prefijo}")
            return 0
        if args.modo == "reusar":
            return 0 if reusar(d, c) else 1

        if args.modo in ("inventario", "verificar"):
            datos = inventario(d)
            ruta = guardar(c / f"inventario-{sello}.json", datos)
            print(resumen(datos))
            print(f"Respaldo completo: {ruta}")
            if args.modo == "verificar":
                mio = (lambda n: n.startswith(args.prefijo)) if args.prefijo else (lambda n: True)
                act_cli = sum(1 for x in datos["listas"].get("Customer", []) if x.get("Active", True)
                              and mio(x["DisplayName"]))
                act_cta = [x for x in datos["listas"].get("Account", []) if x.get("Active", True) and mio(x["Name"])]
                fallas = []
                if args.huella:  # contra el plan aplicado: cada paso con su «después» y nada nuevo activo
                    ult = plan_por_huella(c, args.huella)
                    act = actuales(datos)
                    reg = registro(diarios_de(c, args.huella), args.huella)
                    protegidas = {k[1] for k, e in reg.items() if e.get("conservada") and e["final"]}
                    for x in ult["pasos"]:
                        a = act.get((x["tipo"], x["Id"]))
                        if a is not None and x["Id"] in protegidas and x["tipo"] == "Account":
                            falla = comprobar(a, "Account", {**x["antes"], "Active": True})
                            if not falla:
                                continue  # conservada porque QBO no la deja desactivar
                        falla = "falta" if a is None else comprobar(a, x["tipo"], x["despues"])
                        if falla:
                            fallas.append(f"{x['tipo']} Id {x['Id']}: {falla} no es el aprobado")
                    man = {(t_, i): tok for t_, filas in ult["manifiesto"].items() for i, tok in filas.items()}
                    en_plan = {(x["tipo"], x["Id"]) for x in ult["pasos"]}
                    for k, a in act.items():
                        if k not in man and a.get("Active", True):
                            fallas.append(f"{k[0]} Id {k[1]} es nuevo y está activo")
                        elif k in man and k not in en_plan and a["SyncToken"] != man[k]:
                            fallas.append(f"{k[0]} Id {k[1]} (fuera del plan) cambió")
                    op = ult["opciones"]
                    opciones = dict(prefijo=op["prefijo"], revisado=set(op["revisado"]),
                                    sin_numero=op["sin_numero"], borrar_datos=op["borrar_datos"])
                    for k in man.keys() - act.keys():
                        fallas.append(f"{k[0]} Id {k[1]} ya no aparece")
                    conservar = set(ult["conservar"]) | protegidas
                    mio = (lambda n: n.startswith(op["prefijo"])) if op["prefijo"] else (lambda n: True)
                    act_cli = sum(1 for x in datos["listas"].get("Customer", []) if x.get("Active", True)
                                  and mio(x["DisplayName"]))
                    act_cta = [x for x in datos["listas"].get("Account", []) if x.get("Active", True)
                               and mio(x["Name"])]
                    for i in ult["conservadas"]:
                        if (act.get(("Account", i)) or {}).get("Active") is not True:
                            fallas.append(f"la cuenta conservada Id {i} falta o está inactiva")
                elif args.destino == "real":
                    raise qs.ErrorQBO("En la real 'verificar' necesita --huella del plan aplicado.", 2)
                plan = planear(datos, conservar, **opciones)
                print(f"Clientes activos: {act_cli} · Cuentas activas: {len(act_cta)} "
                      f"(conservadas de sistema: {len(plan['conservadas'])}) · Pasos pendientes: {len(plan['pasos'])}")
                for b in plan["bloqueos"] + fallas:
                    print("  FALLA " + b)
                return 0 if not act_cli and not plan["pasos"] and not plan["bloqueos"] and not fallas else 1
            return 0

        if args.modo == "plan":
            cerrojo = bloquear(c)
            medias = a_medias(c)
            if medias:
                raise qs.ErrorQBO(f"Hay registros a medias de un plan anterior ({', '.join(medias)}): "
                                  "terminar o revertir ese plan antes de hacer otro.", 2)
            datos = inventario(d)
            guardar(c / f"inventario-{sello}.json", datos)
            sobran = revisado - set(datos["no_consultable"])
            if sobran:
                raise qs.ErrorQBO(f"--revisado {', '.join(sorted(sobran))}: esas entidades sí se pudieron "
                                  "consultar; quitarlas.", 2)
            plan = planear(datos, conservar, **opciones)
            plan["creado_utc"] = int(time.time())
            plan["id"] = sello  # dos planes iguales nunca comparten huella ni diarios
            plan["no_consultable"] = sorted(datos["no_consultable"])
            plan["manifiesto"] = {t_: {x["Id"]: x["SyncToken"] for x in datos["listas"].get(t_, [])}
                                  for t_ in ("Customer", "Account")}
            plan["conservar"] = sorted(conservar)
            plan["opciones"] = {"prefijo": args.prefijo, "revisado": sorted(revisado),
                                "sin_numero": args.sin_numero, "borrar_datos": args.borrar_datos}
            plan["huella"] = huella(plan)
            ruta = guardar(c / f"plan-{sello}.json", plan)
            print(resumen(datos))
            n_cli = sum(1 for x in plan["pasos"] if x["tipo"] == "Customer")
            n_cta = len(plan["pasos"]) - n_cli
            print(f"Plan {plan['huella']}: {n_cli} clientes y {n_cta} cuentas por limpiar "
                  f"({n_cli + 2 * n_cta} escrituras); "
                  f"{len(plan['conservadas'])} cuentas de sistema se conservan (Id {', '.join(plan['conservadas'])})")
            for b in plan["bloqueos"]:
                print("  BLOQUEO " + b)
            for b in plan["avisos"]:
                print("  aviso   " + b)
            print(f"Plan guardado: {ruta}. Modo plan: no se escribió nada.")
            return 1 if plan["bloqueos"] else 0

        if args.modo == "conciliar":
            if not args.huella or not args.id:
                raise qs.ErrorQBO("'conciliar' necesita --huella y --id. No se hace nada.", 2)
            cerrojo = bloquear(c)
            plan = plan_por_huella(c, args.huella)
            if plan["realm_id"] != d.realm:
                raise qs.ErrorQBO("El plan es de otra empresa. No se hace nada.", 2)
            k = (args.tipo, args.id)
            if k not in {(x["tipo"], x["Id"]) for x in plan["pasos"]}:
                raise qs.ErrorQBO(f"{args.tipo} Id {args.id} no está en el plan. No se hace nada.", 2)
            reg = registro(diarios_de(c, args.huella), args.huella)
            a = leer_uno(d, args.tipo, args.id)
            que, dato = conciliar(plan, a, reg.get(k), args.tipo, args.id)
            if que == "mano":
                print(f"{args.tipo} Id {args.id}: no se concilia ({dato}). No se escribió nada; revisarlo a mano.")
                return 1
            diario = Diario(c / f"diario-{sello}-{args.huella}.jsonl", args.huella)
            if que == "hecho":  # una sola línea: un corte no deja nada a medias
                diario(fase="hecho", tipo=args.tipo, Id=args.id, SyncToken=dato, conciliado_manual=True,
                       leido={"nombre": a.get("DisplayName", a.get("Name")), "AcctNum": a.get("AcctNum"),
                              "Active": a.get("Active")})
                print(f"{args.tipo} Id {args.id}: QBO ya lo tiene como pide el plan (SyncToken {dato}); "
                      "anotado como hecho en el diario.")
            else:
                diario(fase="anulado", tipo=args.tipo, Id=args.id, conciliado_manual=True)
                print(f"{args.tipo} Id {args.id}: QBO no llegó a cambiarlo; anulado en el diario, 'aplicar' "
                      "lo volverá a intentar.")
            diario.cerrar()
            return 0

        if args.modo == "aplicar":
            cerrojo = bloquear(c)
            ruta_plan = ultimo(c, "plan-*.json")
            plan = json.loads(ruta_plan.read_text(encoding="utf-8"))
            if "manifiesto" not in plan or "opciones" not in plan:
                raise qs.ErrorQBO("Plan de una versión anterior del script. Repite 'plan'.", 2)
            if huella(plan) != plan.get("huella"):
                raise qs.ErrorQBO("El archivo del plan no coincide con su huella. Repite 'plan'.", 2)
            if args.huella and args.huella != plan["huella"]:
                raise qs.ErrorQBO(f"La huella no es la del último plan ({plan['huella']}). No se hace nada.", 2)
            if plan["realm_id"] != d.realm:
                raise qs.ErrorQBO("El plan es de otra empresa. No se hace nada.", 2)
            if plan["bloqueos"]:
                raise qs.ErrorQBO("El plan tiene bloqueos. No se escribe nada.")
            edad = time.time() - plan["creado_utc"]
            if args.destino == "real" and not 0 <= edad < 24 * 3600:
                raise qs.ErrorQBO("El plan tiene más de 24 horas (o fecha futura). Repite 'plan real'.", 2)
            op = plan["opciones"]
            if args.prefijo and args.prefijo != op["prefijo"]:
                raise qs.ErrorQBO(f"El último plan no es del ensayo «{args.prefijo}». No se hace nada.", 2)
            conservar = set(plan["conservar"])
            datos = inventario(d)
            if sorted(datos["no_consultable"]) != plan["no_consultable"]:
                raise qs.ErrorQBO("Lo que la API no deja consultar cambió desde el plan. Repite 'plan'.")
            ahora = planear(datos, conservar, prefijo=op["prefijo"], revisado=set(op["revisado"]),
                            sin_numero=op["sin_numero"], borrar_datos=op["borrar_datos"])
            if ahora["bloqueos"]:
                raise qs.ErrorQBO("La empresa cambió desde el plan (hay bloqueos). Repite 'plan'.")
            if sorted(ahora["conservadas"]) != sorted(plan["conservadas"]):
                raise qs.ErrorQBO("Las cuentas de sistema conservadas ya no son las del plan. Repite 'plan'.")
            nuevos = {(x["tipo"], x["Id"]) for x in ahora["pasos"]} - {(x["tipo"], x["Id"]) for x in plan["pasos"]}
            if nuevos:
                raise qs.ErrorQBO(f"Hay {len(nuevos)} registros nuevos que el plan no tiene. Repite 'plan'.")
            reg = registro(diarios_de(c, plan["huella"]), plan["huella"])
            pasos, ya, conflictos, conciliados = preparar_aplicar(plan, datos, reg)
            if conflictos:
                for x in conflictos[:20]:
                    print("  CONFLICTO " + x, file=sys.stderr)
                raise qs.ErrorQBO(f"{len(conflictos)} conflictos con el plan. No se escribió nada.")
            if args.tanda:
                cli = [x for x in pasos if x["tipo"] == "Customer"][:args.tanda]
                cta = [x for x in pasos if x["tipo"] == "Account"][:args.tanda // 2 + 1]
                pasos = cli + cta
            d.permitidos = {(x["tipo"], x["Id"]) for x in pasos}
            n_cta = sum(1 for x in pasos if x["tipo"] == "Account")
            diario = Diario(c / f"diario-{sello}-{plan['huella']}.jsonl", plan["huella"])
            for x, token, conservada in conciliados:  # cierra en el diario lo que ya estaba bien
                diario(fase="hecho", tipo=x["tipo"], Id=x["Id"], SyncToken=token, conciliado=True,
                       **({"conservada_qbo": True} if conservada else {}))
            print(f"Plan {plan['huella']} · ya hechos {ya} · ahora {len(pasos) - n_cta} clientes y {n_cta} cuentas "
                  f"({len(pasos) + n_cta} escrituras) · diario {diario.ruta}")
            try:
                n = ejecutar(d, pasos, diario, "despues")
            except qs.ErrorQBO as e:
                print(f"ERROR: {e}", file=sys.stderr)
                print(f"Parado. Lo hecho está en {diario.ruta}. 'revertir --huella {plan['huella']}' lo deshace; "
                      "si la última escritura quedó sin respuesta, ese registro se concilia a mano.")
                return 1
            finally:
                diario.cerrar()
            print(f"Hechos {n} de {len(pasos)} registros. Comprueba con 'verificar'.")
            return 0

        if args.modo == "revertir":
            cerrojo = bloquear(c)
            h = args.huella
            if not h:  # sandbox: la huella del último diario
                ult = sorted(c.glob("diario-*-*.jsonl"))
                if not ult:
                    raise qs.ErrorQBO("No hay diarios que revertir.", 2)
                h = ult[-1].stem.rsplit("-", 1)[-1]
            if len(h) != 12 or any(ch not in "0123456789abcdef" for ch in h):
                raise qs.ErrorQBO("Huella no válida (12 caracteres hexadecimales).", 2)
            plan = plan_por_huella(c, h)
            if plan["realm_id"] != d.realm:
                raise qs.ErrorQBO("El plan es de otra empresa. No se hace nada.", 2)
            diarios = sorted(c.glob(f"diario-*-{h}.jsonl"))
            if not diarios:
                raise qs.ErrorQBO(f"No hay diarios pendientes del plan {h}.", 2)
            datos = inventario(d)
            if datos["realm_id"] != d.realm or "Customer" in datos["no_consultable"] \
                    or "Account" in datos["no_consultable"]:
                raise qs.ErrorQBO("No se pudieron leer clientes y cuentas. No se hace nada.", 2)
            if args.destino == "real":
                sin_ver = [e for e in datos["no_consultable"] if e in TRANSACCIONES and e not in revisado]
                if sin_ver:
                    raise qs.ErrorQBO(f"La API no deja consultar {', '.join(sin_ver)}: revisarlas HOY en pantalla "
                                      f"y repetir con --revisado {','.join(sin_ver)}. No se hace nada.", 2)
                tx = [k for k, v in datos["transacciones"].items() if v]
                if tx or total_balance(datos) != 0 or set(datos["no_consultable"]) - set(plan["no_consultable"]):
                    raise qs.ErrorQBO("La empresa ya tiene transacciones o saldos (o no se pudo comprobar): "
                                      "revertir ahora es una conciliación aparte. No se hace nada.", 2)
            pasos, iguales, conflictos = preparar_revertir(plan, datos, registro(diarios_de(c, h), h))
            if conflictos:
                for x in conflictos[:20]:
                    print("  CONFLICTO " + x, file=sys.stderr)
                raise qs.ErrorQBO(f"{len(conflictos)} registros cambiaron después de la limpieza. "
                                  "No se escribió nada; revisarlos a mano.")
            d.permitidos = {(x["tipo"], x["Id"]) for x in pasos}
            diario = Diario(c / f"reversion-{sello}-{h}.jsonl", h)
            print(f"Revertir plan {h}: {len(pasos)} registros ({iguales} ya estaban como antes) · diario {diario.ruta}")
            try:
                n = ejecutar(d, pasos, diario, "antes")
            except qs.ErrorQBO as e:
                print(f"ERROR: {e}", file=sys.stderr)
                return 1
            finally:
                diario.cerrar()
            for ruta in diarios_de(c, h):
                ruta.rename(ruta.with_suffix(".revertido"))
            sync_dir(c)
            print(f"Revertidos {n}.")
            return 0
    except (qs.ErrorQBO, ValueError, KeyError) as e:
        print("ERROR: " + str(e), file=sys.stderr)
        return getattr(e, "exit_code", 2)
    finally:
        if cerrojo:
            cerrojo.close()  # suelta el bloqueo


if __name__ == "__main__":
    sys.exit(main())
