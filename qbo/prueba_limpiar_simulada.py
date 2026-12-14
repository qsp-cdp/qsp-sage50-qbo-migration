#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
prueba_limpiar_simulada.py · Pruebas de limpiar_empresa.py contra una API simulada (sin red)

Cubre lo que pidieron las dos auditorías de Astra del PR #23:
  1. Si cambia el ÚLTIMO registro del plan (fuera de la tanda), 'aplicar --tanda 1' no hace ningún POST.
  2. Caída entre las dos escrituras de una cuenta: reanudar la termina; 'revertir' la deshace.
  3. Edición humana después de la limpieza: 'revertir' para sin escribir nada.
  4. Huella falsa, plan alterado, falta --tanda/--todo, opciones al aplicar, escritura fuera del plan.
  5. Ciclo normal: tanda, todo, verificar --huella y revertir.
  6. Diario alterado (otro «antes» o una cuenta conservada): revertir usa el plan, cero POST ajenos.
  7. Reversión interrumpida en una cuenta que estaba inactiva: se reanuda y termina.
  8. Cambio en una cuenta conservada (347) o cliente nuevo inactivo: cero POST.
  9. POST aceptado con respuesta perdida: reanudar y revertir piden conciliar a mano, cero POST.
 10. Registros a medias impiden un plan nuevo; --revisado sin fallo real se rechaza.
 11. Nombres con U+2028 o con « (deleted)» literal: aplicar y revertir devuelven el nombre EXACTO.
 12. Línea 'post' huérfana en el diario: para con cero POST.
 13. Transacción nueva: revertir real se niega. 347 cambiada después de aplicar: verificar falla.
 14. 'aplicar ensayo' con un último plan global se niega.
 15. Primera escritura de cuenta deja el número viejo: no se desactiva y queda anotada.
 16. Un Id intacto desaparece: verificar falla. Última línea dañada CON salto de línea: se detiene.
 17. Reversión en que QBO no vacía el número Z<Id>: para y el segundo intento la termina.
 18. Empresa en español (« (eliminado)»): el script viejo para en el 1.º; el nuevo lo cuenta hecho.
 19. Cuenta ligada a la banca en línea (QBO no deja desactivarla): vuelve a su estado y se conserva;
     también si una corrida vieja la dejó renombrada y activa.
 20. Auditoría de Astra 6.3 a los PR 26 y 27: solo el rechazo exacto de banca en línea cuenta (otro
     6000 para); sin rechazo anotado, una cuenta que QBO dejó como antes NO se da por conservada;
     una restauración que no devuelve el número para, y 'revertir' la deja EXACTA; un plan viejo con
     un inactivo « (eliminado)» en su «antes» no se aplica.
 21. 'conciliar' (13 dic, cliente 7422): un 'va' sin respuesta se cierra como hecho si QBO aplicó el
     cambio, se anula si no llegó, y para si alguien más lo tocó; después aplicar y revertir siguen.
     También: cliente con 'post' sin 'hecho' (con y sin cambio ajeno) y cuentas en sus dos escrituras.
 22. --conservar con TODAS las cuentas de un subtipo de sistema repetido (14 dic, RetainedEarnings
     315 y 422): se conservan todas, sin bloqueo; si falta alguna, sigue el bloqueo.

Uso: python3 qbo/prueba_limpiar_simulada.py   (exit 0 = todo pasa)
"""
import copy
import io
import json
import sys
import tempfile
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import limpiar_empresa as le  # noqa: E402
import qbo_sandbox as qs  # noqa: E402

REALM = "R-PRUEBA"
le.PAUSA_S = 0


class Falsa:
    """Empresa simulada: clientes y cuentas con SyncToken; cuenta cada POST."""

    def __init__(self):
        self.reg = {"Customer": {}, "Account": {}}
        for i in range(1, 8):
            self.reg["Customer"][str(i)] = {"Id": str(i), "SyncToken": "0", "DisplayName": f"Cliente {i}",
                                            "Active": True, "Balance": 0}
        cuentas = [("100", "Banco", "Bank", "Checking"), ("101", "Gastos", "Expense", "OtherMiscellaneousExpense"),
                   ("102", "Otros", "Expense", "OtherMiscellaneousExpense"),
                   ("347", "Activo de inventario", "Other Current Asset", "Inventory"),
                   ("334", "Inventario", "Other Current Asset", "Inventory"),
                   ("200", "Vieja inactiva", "Expense", "OtherMiscellaneousExpense")]
        for i, n, ty, sub in cuentas:
            self.reg["Account"][i] = {"Id": i, "SyncToken": "0", "Name": n, "AcctNum": "1" + i, "Active": i != "200",
                                      "AccountType": ty, "AccountSubType": sub, "CurrentBalance": 0}
        self.reg["Account"]["200"]["Name"] += " (deleted)"
        self.posts = 0
        self.caer_en = None  # (tipo, Id, n.º de POST de ese registro) para simular una caída
        self.perder_en = None  # igual, pero QBO SÍ aplica el cambio y se pierde la respuesta
        self.ignorar_numero = None  # Id de cuenta en que QBO no quita el número en la 1.ª escritura
        self.sufijo = " (deleted)"  # lo que QBO añade a lo inactivo
        self.banca = set()  # Ids de cuentas que QBO no deja desactivar (banca en línea)
        self.texto_banca = ("No puede eliminar esta cuenta debido a que forma parte de la característica "
                            "Banca en línea.")
        self.ignorar_cambios = set()  # Ids en que QBO acepta el POST pero no aplica nada
        self.no_poner_numero = set()  # Ids en que QBO no repone un número pedido

    def post(self, ruta, cuerpo):
        tipo = {"customer": "Customer", "account": "Account"}[ruta]
        r = self.reg[tipo][cuerpo["Id"]]
        if cuerpo["SyncToken"] != r["SyncToken"]:
            e = qs.ErrorQBO("HTTP 400 stale object"); e.status = 400
            raise e
        if tipo == "Account" and cuerpo["Id"] in self.banca and cuerpo.get("Active") is False:
            cuerpo_err = json.dumps({"Fault": {"Error": [{"Message": "Se produjo un error", "Detail":
                                    "Error de validación comercial: " + self.texto_banca, "code": "6000"}]}},
                                    ensure_ascii=False)
            e = qs.ErrorQBO("Escritura en la empresa real: HTTP 400. " + cuerpo_err)
            e.status, e.cuerpo = 400, cuerpo_err
            raise e
        self.posts += 1
        r.setdefault("_n", 0)
        r["_n"] += 1
        if self.caer_en == (tipo, cuerpo["Id"], r["_n"]):
            e = qs.ErrorQBO("HTTP 500 simulado"); e.status = 500
            raise e
        if cuerpo["Id"] in self.ignorar_cambios:
            r["SyncToken"] = str(int(cuerpo["SyncToken"]) + 1)
            return {tipo: copy.deepcopy(r)}
        nuevo = {k: v for k, v in cuerpo.items() if k not in ("sparse", "_n")}
        if cuerpo["Id"] in self.no_poner_numero and nuevo.get("AcctNum"):
            del nuevo["AcctNum"]
        if self.ignorar_numero == cuerpo["Id"] and "AcctNum" not in nuevo:
            nuevo["AcctNum"] = r.get("AcctNum")
        if not cuerpo.get("sparse"):
            r = {k: v for k, v in r.items() if k in ("_n", "CurrentBalance", "Balance")}
        r.update(nuevo)
        r["SyncToken"] = str(int(cuerpo["SyncToken"]) + 1)
        campo = "Name" if tipo == "Account" else "DisplayName"
        if r.get("Active") is False and campo in r and not r[campo].endswith(self.sufijo):
            r[campo] += self.sufijo
        if r.get("Active") is True and campo in r and r[campo].endswith(self.sufijo) and campo not in nuevo:
            r[campo] = r[campo][:-len(self.sufijo)]
        self.reg[tipo][cuerpo["Id"]] = r
        if self.perder_en == (tipo, cuerpo["Id"], r["_n"]):
            e = qs.ErrorQBO("tiempo de espera agotado"); e.status = None
            raise e
        return {tipo: copy.deepcopy(r)}

    def editar(self, tipo, id_, **campos):  # una persona toca un registro en pantalla
        r = self.reg[tipo][id_]
        r.update(campos)
        r["SyncToken"] = str(int(r["SyncToken"]) + 1)


EMPRESA = Falsa()


class DestinoFalso(le.Destino):
    def __init__(self, nombre):
        self.nombre, self.realm, self.permitidos = nombre, REALM, set()

    def get(self, ruta, **params):
        if ruta.startswith(("customer/", "account/")):
            tipo, id_ = ruta.split("/")
            tipo = tipo.capitalize()
            return {tipo: copy.deepcopy(EMPRESA.reg[tipo][id_])}
        if ruta.startswith("reports/"):
            return {"Header": {}, "Rows": {"Row": []}}
        return {}

    def consultar(self, entidad, donde=""):
        return copy.deepcopy(list(EMPRESA.reg.get(entidad, {}).values()))

    def _post(self, ruta, cuerpo):
        return EMPRESA.post(ruta, cuerpo)


le.Destino = DestinoFalso


def correr(*argv):
    sys.argv = ["limpiar_empresa.py", *argv]
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        rc = le.main()
    return rc, out.getvalue() + err.getvalue()


def huella_de(salida):
    for linea in salida.splitlines():
        if linea.startswith("Plan "):
            return linea.split()[1].rstrip(":")
    raise AssertionError(salida)


FALLOS = []


def comprobar(nombre, cond, salida=""):
    print(("OK    " if cond else "FALLA ") + nombre)
    if not cond:
        FALLOS.append(nombre)
        print("      " + salida.replace("\n", "\n      ")[:1500])


def foto():
    return {(t_, i): (x.get("DisplayName", x.get("Name")), x.get("AcctNum"), x["Active"])
            for t_ in ("Customer", "Account") for i, x in EMPRESA.reg[t_].items()}


def nueva_empresa():
    global EMPRESA
    EMPRESA = Falsa()


def main():
    with tempfile.TemporaryDirectory() as tmp:
        le.CARPETA = Path(tmp) / "limpieza"

        # 4. Usos indebidos
        rc, s = correr("plan", "real", "--conservar", "347")
        h = huella_de(s)
        comprobar("plan real sin bloqueos", rc == 0, s)
        rc, s = correr("aplicar", "real", "--tanda", "2")
        comprobar("aplicar real sin --huella se niega", rc == 2 and EMPRESA.posts == 0, s)
        rc, s = correr("aplicar", "real", "--huella", h)
        comprobar("aplicar real sin --tanda ni --todo se niega", rc == 2 and EMPRESA.posts == 0, s)
        rc, s = correr("aplicar", "real", "--huella", "000000000000", "--todo")
        comprobar("huella falsa se niega", rc == 2 and EMPRESA.posts == 0, s)
        rc, s = correr("aplicar", "real", "--huella", h, "--todo", "--conservar", "334")
        comprobar("opciones al aplicar se niegan", rc == 2 and EMPRESA.posts == 0, s)
        rc, s = correr("aplicar", "real", "--huella", h, "--todo", "--borrar-datos")
        comprobar("--borrar-datos en la real se niega", rc == 2 and EMPRESA.posts == 0, s)
        ruta_plan = sorted((le.CARPETA / "real").glob("plan-*.json"))[-1]
        plan = json.loads(ruta_plan.read_text())
        plan["pasos"][0]["despues"]["DisplayName"] = "otro"
        ruta_plan.chmod(0o600)
        ruta_plan.write_text(json.dumps(plan))
        rc, s = correr("aplicar", "real", "--huella", h, "--todo")
        comprobar("plan alterado (no cuadra con su huella) se niega", rc == 2 and EMPRESA.posts == 0, s)
        d = DestinoFalso("real")
        try:
            d.post("customer", {"Id": "1", "SyncToken": "0", "sparse": True, "Active": False})
            comprobar("escritura fuera de lo permitido se niega", False)
        except qs.ErrorQBO:
            comprobar("escritura fuera de lo permitido se niega", EMPRESA.posts == 0)

        # 1. Cambia el último registro del plan -> cero POST
        nueva_empresa()
        rc, s = correr("plan", "real", "--conservar", "347")
        h = huella_de(s)
        plan = json.loads(sorted((le.CARPETA / "real").glob("plan-*.json"))[-1].read_text())
        ultimo_paso = plan["pasos"][-1]
        EMPRESA.editar(ultimo_paso["tipo"], ultimo_paso["Id"], Name="Editado")
        rc, s = correr("aplicar", "real", "--huella", h, "--tanda", "1")
        comprobar("último paso cambiado, fuera de la tanda: cero POST", rc != 0 and EMPRESA.posts == 0, s)

        # 5. Ciclo normal: tanda, todo, verificar, revertir
        nueva_empresa()
        EMPRESA.reg["Customer"]["5"]["DisplayName"] = "Cliente\u2028raro\u0085"
        EMPRESA.reg["Customer"]["6"]["DisplayName"] = "Cliente Norte (deleted)"  # activo, sufijo literal
        inicial = foto()
        rc, s = correr("plan", "real", "--conservar", "347")
        h = huella_de(s)
        rc, s = correr("aplicar", "real", "--huella", h, "--tanda", "2")
        comprobar("tanda 2: 2 clientes + 2 cuentas (6 POST)", rc == 0 and EMPRESA.posts == 6, s)
        rc, s = correr("aplicar", "real", "--huella", h, "--todo")
        comprobar("todo: reanuda sin repetir lo hecho", rc == 0 and "ya hechos 4" in s, s)
        rc, s = correr("verificar", "real")
        comprobar("verificar real sin --huella se niega", rc == 2, s)
        rc, s = correr("verificar", "real", "--huella", h)
        comprobar("verificar real --huella: todo como lo aprobado", rc == 0, s)
        comprobar("347 intacta y 334 (inventario repetido) limpia",
                  EMPRESA.reg["Account"]["347"]["SyncToken"] == "0"
                  and EMPRESA.reg["Account"]["334"]["Active"] is False)
        rc, s = correr("revertir", "real", "--huella", h)
        todos = all(x["Active"] and not x.get("DisplayName", x.get("Name", "")).startswith("zz-viejo")
                    for t_ in ("Customer", "Account") for x in EMPRESA.reg[t_].values())
        todos = all(x["Active"] == (x["Id"] != "200") for t_ in ("Customer", "Account")
                    for x in EMPRESA.reg[t_].values()) and not any(
            x.get("DisplayName", x.get("Name", "")).startswith("zz-viejo")
            for t_ in ("Customer", "Account") for x in EMPRESA.reg[t_].values())
        nums = EMPRESA.reg["Account"]["101"].get("AcctNum") == "1101"
        comprobar("revertir: todo vuelve como antes (nombre, estado, número)", rc == 0 and todos and nums, s)
        comprobar("revertir: nombres, números y estados EXACTOS por Id (U+2028 y « (deleted)» literal)",
                  foto() == inicial, str({k: (v, foto().get(k)) for k, v in inicial.items() if foto().get(k) != v}))

        # 2. Caída entre las dos escrituras de una cuenta
        nueva_empresa()
        rc, s = correr("plan", "real", "--conservar", "347")
        h = huella_de(s)
        EMPRESA.caer_en = ("Account", "102", 2)  # renombra bien y falla al desactivar
        rc, s = correr("aplicar", "real", "--huella", h, "--todo")
        comprobar("caída a mitad de cuenta: para", rc == 1, s)
        EMPRESA.caer_en = None
        antes = EMPRESA.posts
        rc, s = correr("aplicar", "real", "--huella", h, "--todo")
        c102 = EMPRESA.reg["Account"]["102"]
        comprobar("reanudar con cuenta a medias (renombrada y activa, token nuestro): la termina",
                  rc == 0 and c102["Active"] is False and c102["Name"].startswith("zz-viejo 102"), s)
        rc, s = correr("revertir", "real", "--huella", h)
        cta = EMPRESA.reg["Account"]["102"]
        comprobar("revertir deshace también la cuenta a medias",
                  rc == 0 and cta["Name"] == "Otros" and cta["Active"] is True, s)

        # 3. Edición humana después de la limpieza -> revertir no escribe
        nueva_empresa()
        rc, s = correr("plan", "real", "--conservar", "347")
        h = huella_de(s)
        rc, s = correr("aplicar", "real", "--huella", h, "--todo")
        EMPRESA.editar("Customer", "3", DisplayName="Lo cambió una persona")
        antes = EMPRESA.posts
        rc, s = correr("revertir", "real", "--huella", h)
        comprobar("edición humana: revertir para con cero POST", rc != 0 and EMPRESA.posts == antes, s)

        # 6. Diario alterado: otro «antes» y una línea sobre la 347
        nueva_empresa()
        rc, s = correr("plan", "real", "--conservar", "347")
        h = huella_de(s)
        rc, s = correr("aplicar", "real", "--huella", h, "--tanda", "1")
        dia = sorted((le.CARPETA / "real").glob(f"diario-*-{h}.jsonl"))[-1]
        dia.chmod(0o600)
        filas = [json.loads(x) for x in dia.read_text().splitlines()]
        for f in filas:
            if f["fase"] == "va":
                f["antes"]["DisplayName"] = "Nombre inventado"
        filas.append(dict(filas[-1], tipo="Account", Id="347", SyncToken="0", fase="post"))
        dia.write_text("\n".join(json.dumps(f) for f in filas) + "\n")
        antes = EMPRESA.posts
        rc, s = correr("revertir", "real", "--huella", h)
        comprobar("diario con línea sobre la 347 (ajena al plan): para con cero POST",
                  rc != 0 and EMPRESA.posts == antes
                  and EMPRESA.reg["Account"]["347"]["SyncToken"] == "0", s)
        dia.write_text("\n".join(json.dumps(f) for f in filas[:-1]) + "\n")
        antes = EMPRESA.posts
        rc, s = correr("revertir", "real", "--huella", h)
        nombres = {x["DisplayName"] for x in EMPRESA.reg["Customer"].values()}
        comprobar("diario con «antes» inventado: revertir usa el del plan",
                  rc == 0 and EMPRESA.posts > antes and "Nombre inventado" not in nombres
                  and "Cliente 1" in nombres, s)

        # 7. Reversión interrumpida en una cuenta que estaba inactiva (200)
        nueva_empresa()
        rc, s = correr("plan", "real", "--conservar", "347")
        h = huella_de(s)
        rc, s = correr("aplicar", "real", "--huella", h, "--todo")
        n200 = EMPRESA.reg["Account"]["200"]["_n"]
        EMPRESA.caer_en = ("Account", "200", n200 + 2)  # revertir: renombra y falla al desactivar
        rc, s = correr("revertir", "real", "--huella", h)
        comprobar("reversión interrumpida: para", rc == 1, s)
        EMPRESA.caer_en = None
        rc, s = correr("revertir", "real", "--huella", h)
        a200 = EMPRESA.reg["Account"]["200"]
        comprobar("reversión reanudada: termina y la 200 vuelve inactiva con su nombre",
                  rc == 0 and a200["Active"] is False and a200["Name"].startswith("Vieja inactiva"), s)

        # 8. Cambio en la 347 o cliente nuevo inactivo entre plan y tanda
        nueva_empresa()
        rc, s = correr("plan", "real", "--conservar", "347")
        h = huella_de(s)
        EMPRESA.editar("Account", "347", Name="Inventario renombrado")
        rc, s = correr("aplicar", "real", "--huella", h, "--tanda", "1")
        comprobar("347 cambiada: cero POST", rc != 0 and EMPRESA.posts == 0, s)
        nueva_empresa()
        rc, s = correr("plan", "real", "--conservar", "347")
        h = huella_de(s)
        EMPRESA.reg["Customer"]["99"] = {"Id": "99", "SyncToken": "0", "DisplayName": "zz-viejo-99",
                                         "Active": False, "Balance": 0}
        rc, s = correr("aplicar", "real", "--huella", h, "--tanda", "1")
        comprobar("cliente nuevo inactivo: cero POST", rc != 0 and EMPRESA.posts == 0, s)

        # 9. POST aceptado con respuesta perdida
        nueva_empresa()
        rc, s = correr("plan", "real", "--conservar", "347")
        h = huella_de(s)
        EMPRESA.perder_en = ("Customer", "2", 1)
        rc, s = correr("aplicar", "real", "--huella", h, "--todo")
        EMPRESA.perder_en = None
        antes = EMPRESA.posts
        rc2, s2 = correr("aplicar", "real", "--huella", h, "--todo")
        comprobar("respuesta perdida: reanudar pide conciliar, cero POST", rc2 != 0 and EMPRESA.posts == antes, s2)
        rc3, s3 = correr("revertir", "real", "--huella", h)
        comprobar("respuesta perdida: revertir pide conciliar, cero POST",
                  rc3 != 0 and EMPRESA.posts == antes and "conciliar a mano" in s3, s3)

        # 10. Registros a medias impiden un plan nuevo; --revisado sin fallo real
        rc, s = correr("plan", "real", "--conservar", "347")
        comprobar("plan nuevo con registros a medias se niega", rc == 2 and "a medias" in s, s)
        nueva_empresa()
        le.CARPETA = Path(tmp) / "limpieza2"
        rc, s = correr("plan", "real", "--conservar", "347", "--revisado", "Invoice")
        comprobar("--revisado de algo que sí se consultó se rechaza", rc == 2, s)

        # 12. Línea 'post' huérfana para un Id del plan no ejecutado
        le.CARPETA = Path(tmp) / "limpieza3"
        nueva_empresa()
        rc, s = correr("plan", "real", "--conservar", "347")
        h = huella_de(s)
        rc, s = correr("aplicar", "real", "--huella", h, "--tanda", "1")
        dia = sorted((le.CARPETA / "real").glob(f"diario-*-{h}.jsonl"))[-1]
        filas = [json.loads(x) for x in dia.read_text().splitlines()]
        filas.append(dict(filas[-1], tipo="Customer", Id="7", SyncToken="0", fase="post"))
        dia.write_text("\n".join(json.dumps(f) for f in filas) + "\n")
        antes = EMPRESA.posts
        rc, s = correr("revertir", "real", "--huella", h)
        comprobar("post huérfano en el diario: para con cero POST", rc != 0 and EMPRESA.posts == antes, s)
        dia.write_text("\n".join(json.dumps(f) for f in filas[:-1]) + "\n")

        # 13. Transacción nueva: revertir real se niega; 347 cambiada después: verificar falla
        Falsa_tx = {"Invoice": [{"Id": "1"}]}
        viejo = DestinoFalso.consultar
        DestinoFalso.consultar = lambda self, ent, donde="": Falsa_tx.get(ent) or viejo(self, ent, donde)
        antes = EMPRESA.posts
        rc, s = correr("revertir", "real", "--huella", h)
        comprobar("transacción nueva: revertir real se niega con cero POST", rc == 2 and EMPRESA.posts == antes, s)
        DestinoFalso.consultar = viejo
        rc, s = correr("aplicar", "real", "--huella", h, "--todo")
        EMPRESA.editar("Account", "347", Name="Renombrada después")
        rc, s = correr("verificar", "real", "--huella", h)
        comprobar("347 cambiada después de aplicar: verificar falla", rc == 1 and "347" in s, s)

        # 14. 'aplicar ensayo' con un último plan global
        nueva_empresa()
        rc, s = correr("plan", "sandbox", "--conservar", "347")
        rc, s = correr("aplicar", "ensayo")
        comprobar("'aplicar ensayo' con plan global se niega, cero POST", rc == 2 and EMPRESA.posts == 0, s)

        # 15. Primera escritura de cuenta deja el número viejo
        le.CARPETA = Path(tmp) / "limpieza4"
        nueva_empresa()
        rc, s = correr("plan", "real", "--conservar", "347")
        h = huella_de(s)
        plan = json.loads(sorted((le.CARPETA / "real").glob("plan-*.json"))[-1].read_text())
        primera_cta = [x for x in plan["pasos"] if x["tipo"] == "Account"][0]["Id"]
        EMPRESA.ignorar_numero = primera_cta
        rc, s = correr("aplicar", "real", "--huella", h, "--todo")
        cta = EMPRESA.reg["Account"][primera_cta]
        dia = sorted((le.CARPETA / "real").glob(f"diario-*-{h}.jsonl"))[-1].read_text()
        comprobar("número no liberado: para sin desactivar y con el token anotado",
                  rc == 1 and cta["Active"] is True and f'"SyncToken": "{cta["SyncToken"]}"' in dia, s)
        EMPRESA.ignorar_numero = None
        rc, s = correr("revertir", "real", "--huella", h)
        c2 = EMPRESA.reg["Account"][primera_cta]
        comprobar("y revertir lo deja como antes", rc == 0 and c2["Active"] is True
                  and not c2["Name"].startswith("zz-viejo") and c2["AcctNum"] == "1" + primera_cta, s)

        # 16. Id intacto desaparece; última línea dañada con LF
        le.CARPETA = Path(tmp) / "limpieza5"
        nueva_empresa()
        EMPRESA.reg["Customer"]["99"] = {"Id": "99", "SyncToken": "0", "DisplayName": "zz-viejo-99",
                                         "Active": False, "Balance": 0}
        rc, s = correr("plan", "real", "--conservar", "347")
        h = huella_de(s)
        rc, s = correr("aplicar", "real", "--huella", h, "--todo")
        del EMPRESA.reg["Customer"]["99"]
        rc, s = correr("verificar", "real", "--huella", h)
        comprobar("Id intacto desaparecido: verificar falla", rc == 1 and "99" in s, s)
        dia = sorted((le.CARPETA / "real").glob(f"diario-*-{h}.jsonl"))[-1]
        dia.write_text(dia.read_text() + "{roto\n")
        rc, s = correr("revertir", "real", "--huella", h)
        comprobar("última línea dañada con LF: revertir se detiene", rc == 2 and "dañada" in s, s)

        # 17. Reversión en que QBO no vacía el número Z<Id> (cuenta originalmente sin número)
        le.CARPETA = Path(tmp) / "limpieza6"
        nueva_empresa()
        EMPRESA.reg["Account"]["102"].pop("AcctNum")
        rc, s = correr("plan", "real", "--conservar", "347", "--sin-numero", "z")
        h = huella_de(s)
        rc, s = correr("aplicar", "real", "--huella", h, "--todo")
        EMPRESA.ignorar_numero = "102"
        rc, s = correr("revertir", "real", "--huella", h)
        parada = rc == 1
        EMPRESA.ignorar_numero = None
        rc, s = correr("revertir", "real", "--huella", h)
        c102 = EMPRESA.reg["Account"]["102"]
        comprobar("reversión con número Z sin vaciar: para y el segundo intento la termina",
                  parada and rc == 0 and c102["Name"] == "Otros" and not c102.get("AcctNum")
                  and c102["Active"] is True, s)

        # 18. Empresa en español: QBO añade « (eliminado)»; un diario 'difiere' de ese caso se reanuda
        le.CARPETA = Path(tmp) / "limpieza7"
        nueva_empresa()
        EMPRESA.sufijo = " (eliminado)"
        EMPRESA.reg["Account"]["200"]["Name"] = "Vieja inactiva (eliminado)"
        inicial = foto()
        rc, s = correr("plan", "real", "--conservar", "347")
        h = huella_de(s)
        primero = json.loads(sorted((le.CARPETA / "real").glob("plan-*.json"))[-1].read_text())["pasos"][0]
        viejo = le.SUFIJOS_INACTIVO
        le.SUFIJOS_INACTIVO = (" (deleted)",)  # como el script del 12 dic
        rc, s = correr("aplicar", "real", "--huella", h, "--tanda", "5")
        para = rc == 1 and "no dejó el nombre" in s and EMPRESA.posts == 1
        le.SUFIJOS_INACTIVO = viejo
        rc, s = correr("aplicar", "real", "--huella", h, "--tanda", "5")
        comprobar("español: el viejo para en el 1.º; el nuevo lo cuenta hecho y sigue",
                  para and rc == 0 and "ya hechos 1" in s and EMPRESA.reg[primero["tipo"]][primero["Id"]]["SyncToken"] == "1", s)
        rc, s = correr("aplicar", "real", "--huella", h, "--todo")
        rc2, s2 = correr("verificar", "real", "--huella", h)
        comprobar("español: todo y verificar pasan", rc == 0 and rc2 == 0, s + s2)
        rc3, s3 = correr("plan", "real", "--conservar", "347")
        comprobar("español: tras conciliar, no queda nada a medias (plan nuevo permitido)", rc3 == 0, s3)
        rc, s = correr("revertir", "real", "--huella", h)
        comprobar("español: revertir deja todo EXACTO", rc == 0 and foto() == inicial,
                  s + str({k: (v, foto().get(k)) for k, v in inicial.items() if foto().get(k) != v}))

        # 19. Cuenta de banca en línea
        le.CARPETA = Path(tmp) / "limpieza8"
        nueva_empresa()
        EMPRESA.sufijo = " (eliminado)"
        EMPRESA.reg["Account"]["200"]["Name"] = "Vieja inactiva (eliminado)"
        EMPRESA.banca = {"101"}
        inicial = foto()
        rc, s = correr("plan", "real", "--conservar", "347")
        h = huella_de(s)
        viejo = le.protegida_por_qbo
        le.protegida_por_qbo = lambda e: False  # como el script del 12 dic: para en el rechazo
        rc, s = correr("aplicar", "real", "--huella", h, "--todo")
        c101 = EMPRESA.reg["Account"]["101"]
        para = rc == 1 and c101["Name"] == "zz-viejo 101" and c101["Active"] is True
        le.protegida_por_qbo = viejo
        rc, s = correr("aplicar", "real", "--huella", h, "--todo")
        c101 = EMPRESA.reg["Account"]["101"]
        comprobar("banca en línea: la corrida vieja para; la nueva la deja como estaba y termina",
                  para and rc == 0 and c101["Name"] == "Gastos" and c101["AcctNum"] == "1101"
                  and c101["Active"] is True and "se conserva" in s, s)
        EMPRESA.editar("Account", "101", CurrentBalance=0)  # el feed del banco toca la cuenta
        rc, s = correr("aplicar", "real", "--huella", h, "--todo")
        comprobar("banca en línea: reanudar no la vuelve a tocar", rc == 0 and "ahora 0 clientes y 0 cuentas" in s, s)
        rc, s = correr("verificar", "real", "--huella", h)
        comprobar("banca en línea: verificar acepta la conservada", rc == 0, s)
        rc, s = correr("revertir", "real", "--huella", h)
        comprobar("banca en línea: revertir deja todo EXACTO", rc == 0 and foto() == inicial, s)

        # 20. Auditoría de Astra 6.3
        def err400(detalle, code="6000"):
            c = json.dumps({"Fault": {"Error": [{"Message": "Se produjo un error", "Detail": detalle, "code": code}]}})
            e = qs.ErrorQBO("HTTP 400. " + c)
            e.status, e.cuerpo = 400, c
            return e
        exacto = "Error de validación comercial: No puede eliminar esta cuenta debido a que forma parte de la característica Banca en línea."
        comprobar("detección: el rechazo exacto sí cuenta", le.protegida_por_qbo(err400(exacto)))
        comprobar("detección: otro 6000 que menciona la banca en línea no cuenta",
                  not le.protegida_por_qbo(err400("La conciliación de Banca en línea está en curso.")))
        comprobar("detección: el mismo texto con otro código no cuenta", not le.protegida_por_qbo(err400(exacto, "6190")))
        e = err400(exacto); e.status = 500
        comprobar("detección: el mismo texto con otro HTTP no cuenta", not le.protegida_por_qbo(e))
        dos = json.dumps({"Fault": {"Error": [{"Detail": exacto, "code": "6000"}, {"Detail": "Otra cosa", "code": "6000"}]}})
        e = qs.ErrorQBO("HTTP 400. " + dos); e.status, e.cuerpo = 400, dos
        comprobar("detección: un segundo error distinto en la misma respuesta no cuenta", not le.protegida_por_qbo(e))
        e = qs.ErrorQBO("HTTP 400. " + exacto + ' "code":"6000"'); e.status = 400
        comprobar("detección: texto sin JSON no cuenta", not le.protegida_por_qbo(e))

        le.CARPETA = Path(tmp) / "limpieza9"
        nueva_empresa()
        EMPRESA.sufijo = " (eliminado)"
        EMPRESA.reg["Account"]["200"]["Name"] = "Vieja inactiva (eliminado)"
        EMPRESA.banca = {"101"}
        EMPRESA.texto_banca = "La conciliación de Banca en línea está en curso."
        rc, s = correr("plan", "real", "--conservar", "347")
        h = huella_de(s)
        rc, s = correr("aplicar", "real", "--huella", h, "--todo")
        c101 = EMPRESA.reg["Account"]["101"]
        comprobar("otro 6000 de banca en línea: para sin restaurar ni conservar",
                  rc == 1 and c101["Name"] == "zz-viejo 101" and c101["Active"] is True and "se conserva" not in s, s)

        le.CARPETA = Path(tmp) / "limpieza10"
        nueva_empresa()
        EMPRESA.sufijo = " (eliminado)"
        EMPRESA.reg["Account"]["200"]["Name"] = "Vieja inactiva (eliminado)"
        EMPRESA.ignorar_cambios = {"101"}
        inicial = foto()
        rc, s = correr("plan", "real", "--conservar", "347")
        h = huella_de(s)
        rc, s = correr("aplicar", "real", "--huella", h, "--todo")
        para = rc == 1 and EMPRESA.reg["Account"]["101"]["Name"] == "Gastos"
        EMPRESA.ignorar_cambios = set()
        antes_posts = EMPRESA.posts
        rc, s = correr("aplicar", "real", "--huella", h, "--todo")
        comprobar("QBO acepta e ignora la 1.ª escritura: al reanudar NO se da por conservada (cero POST)",
                  para and rc != 0 and EMPRESA.posts == antes_posts and "101" in s and "se conserva" not in s, s)
        rc, s = correr("verificar", "real", "--huella", h)
        comprobar("QBO acepta e ignora la 1.ª escritura: verificar no la acepta", rc != 0, s)
        rc, s = correr("revertir", "real", "--huella", h)
        comprobar("QBO acepta e ignora la 1.ª escritura: revertir deja todo EXACTO", rc == 0 and foto() == inicial, s)

        le.CARPETA = Path(tmp) / "limpieza11"
        nueva_empresa()
        EMPRESA.sufijo = " (eliminado)"
        EMPRESA.reg["Account"]["200"]["Name"] = "Vieja inactiva (eliminado)"
        EMPRESA.banca = {"101"}
        EMPRESA.no_poner_numero = {"101"}
        inicial = foto()
        rc, s = correr("plan", "real", "--conservar", "347")
        h = huella_de(s)
        rc, s = correr("aplicar", "real", "--huella", h, "--todo")
        c101 = EMPRESA.reg["Account"]["101"]
        diario = "".join(x.read_text() for x in (le.CARPETA / "real").glob("diario-*.jsonl"))
        comprobar("restauración sin número: para, con el rechazo anotado en el diario",
                  rc == 1 and c101["Name"] == "Gastos" and not c101.get("AcctNum") and '"fase": "rechazo"' in diario, s)
        EMPRESA.no_poner_numero = set()
        antes_posts = EMPRESA.posts
        rc, s = correr("aplicar", "real", "--huella", h, "--todo")
        comprobar("restauración sin número: reanudar para con cero POST", rc != 0 and EMPRESA.posts == antes_posts, s)
        rc, s = correr("revertir", "real", "--huella", h)
        comprobar("restauración sin número: revertir deja todo EXACTO", rc == 0 and foto() == inicial,
                  s + str({k: (v, foto().get(k)) for k, v in inicial.items() if foto().get(k) != v}))

        le.CARPETA = Path(tmp) / "limpieza12"
        nueva_empresa()
        EMPRESA.sufijo = " (eliminado)"
        EMPRESA.reg["Account"]["102"].update(Name="Otros (eliminado)", Active=False)
        viejo = le.SUFIJOS_INACTIVO
        le.SUFIJOS_INACTIVO = (" (deleted)",)  # plan hecho con el script anterior al PR 26
        rc, s = correr("plan", "real", "--conservar", "347")
        le.SUFIJOS_INACTIVO = viejo
        h = huella_de(s)
        rc, s = correr("aplicar", "real", "--huella", h, "--todo")
        comprobar("plan viejo con un inactivo « (eliminado)» en su «antes»: aplicar se niega, cero POST",
                  rc != 0 and EMPRESA.posts == 0 and "Account Id 102" in s, s)

        # Diario de la corrida real del 12 dic (PR 27): 295 cerrada como conservada SIN línea 'rechazo'
        le.CARPETA = Path(tmp) / "limpieza13"
        nueva_empresa()
        EMPRESA.sufijo = " (eliminado)"
        EMPRESA.reg["Account"]["200"]["Name"] = "Vieja inactiva (eliminado)"
        EMPRESA.banca = {"101"}
        inicial = foto()
        rc, s = correr("plan", "real", "--conservar", "347")
        h = huella_de(s)
        rc, s = correr("aplicar", "real", "--huella", h, "--todo")
        for ruta in (le.CARPETA / "real").glob("diario-*.jsonl"):
            lineas = [x for x in ruta.read_text().splitlines(True) if '"fase": "rechazo"' not in x]
            ruta.chmod(0o600)
            ruta.write_text("".join(lineas))
        antes_posts = EMPRESA.posts
        rc, s = correr("aplicar", "real", "--huella", h, "--todo")
        rc2, s2 = correr("verificar", "real", "--huella", h)
        comprobar("diario viejo (conservada sin 'rechazo'): reanudar no escribe y verificar pasa",
                  rc == 0 and EMPRESA.posts == antes_posts and "ahora 0 clientes y 0 cuentas" in s and rc2 == 0, s + s2)
        rc, s = correr("revertir", "real", "--huella", h)
        comprobar("diario viejo (conservada sin 'rechazo'): revertir deja todo EXACTO", rc == 0 and foto() == inicial, s)

        # 21. conciliar
        for nombre_caso, flag in (("aplicado", "perder_en"), ("no llegó", "caer_en"), ("tocado", "perder_en")):
            le.CARPETA = Path(tmp) / f"limpieza-conc-{flag}-{len(nombre_caso)}"
            nueva_empresa()
            EMPRESA.sufijo = " (eliminado)"
            EMPRESA.reg["Account"]["200"]["Name"] = "Vieja inactiva (eliminado)"
            inicial = foto()
            rc, s = correr("plan", "real", "--conservar", "347")
            h = huella_de(s)
            cliente = [x for x in json.loads(sorted((le.CARPETA / "real").glob("plan-*.json"))[-1].read_text())["pasos"]
                       if x["tipo"] == "Customer"][1]["Id"]
            setattr(EMPRESA, flag, ("Customer", cliente, 1))
            rc, s = correr("aplicar", "real", "--huella", h, "--todo")
            setattr(EMPRESA, flag, None)
            if nombre_caso == "tocado":
                EMPRESA.editar("Customer", cliente, Notes="tocado")
            rc1, s1 = correr("aplicar", "real", "--huella", h, "--todo")
            rc2, s2 = correr("plan", "real", "--conservar", "347")
            antes_posts = EMPRESA.posts
            rc3, s3 = correr("conciliar", "real", "--huella", h, "--id", cliente)
            sin_post = EMPRESA.posts == antes_posts
            if nombre_caso == "tocado":
                comprobar("conciliar: registro tocado por otro → para sin escribir",
                          rc1 != 0 and rc2 == 2 and rc3 == 1 and sin_post and "a mano" in s3, s1 + s2 + s3)
                continue
            esperado = "anotado como hecho" if nombre_caso == "aplicado" else "anulado en el diario"
            rc4, s4 = correr("aplicar", "real", "--huella", h, "--todo")
            rc5, s5 = correr("verificar", "real", "--huella", h)
            comprobar(f"conciliar ({nombre_caso}): bloqueado antes; tras conciliar, aplicar termina y verificar pasa",
                      rc1 != 0 and rc2 == 2 and rc3 == 0 and sin_post and esperado in s3 and rc4 == 0 and rc5 == 0,
                      s1 + s2 + s3 + s4 + s5)
            rc6, s6 = correr("revertir", "real", "--huella", h)
            comprobar(f"conciliar ({nombre_caso}): revertir deja todo EXACTO", rc6 == 0 and foto() == inicial, s6)
        rc, s = correr("conciliar", "real", "--huella", h, "--id", "1")
        comprobar("conciliar: un registro sin paso abierto no se toca", rc == 1 and "a mano" in s, s)

        # 21b. Cliente con 'post' anotado y sin 'hecho' (corte entre ambos): se concilia; con un cambio
        # ajeno posterior, no.
        for ajeno in (False, True):
            le.CARPETA = Path(tmp) / f"limpieza-conc-post-{ajeno}"
            nueva_empresa()
            EMPRESA.sufijo = " (eliminado)"
            EMPRESA.reg["Account"]["200"]["Name"] = "Vieja inactiva (eliminado)"
            rc, s = correr("plan", "real", "--conservar", "347")
            h = huella_de(s)
            rc, s = correr("aplicar", "real", "--huella", h, "--todo")
            for ruta in (le.CARPETA / "real").glob("diario-*.jsonl"):
                lineas = [x for x in ruta.read_text().splitlines(True)
                          if not ('"fase": "hecho"' in x and '"Id": "3"' in x and '"Customer"' in x)]
                ruta.chmod(0o600)
                ruta.write_text("".join(lineas))
            if ajeno:
                EMPRESA.editar("Customer", "3", Notes="otra persona")
            rc1, s1 = correr("conciliar", "real", "--huella", h, "--id", "3")
            if ajeno:
                comprobar("conciliar: cliente con 'post' y cambio ajeno después → a mano", rc1 == 1 and "a mano" in s1, s1)
            else:
                rc2, s2 = correr("conciliar", "real", "--huella", h, "--id", "3")
                rc3, s3 = correr("plan", "real", "--conservar", "347")
                comprobar("conciliar: cliente con 'post' sin 'hecho' → hecho; repetir no hace nada; plan nuevo permitido",
                          rc1 == 0 and "anotado como hecho" in s1 and rc2 == 1 and rc3 == 0, s1 + s2 + s3)

        # 21c. Cuentas: segunda escritura aplicada sin respuesta → hecho; primera sin respuesta → a mano
        for n_post, espera in ((2, "hecho"), (1, "mano")):
            le.CARPETA = Path(tmp) / f"limpieza-conc-cta-{n_post}"
            nueva_empresa()
            EMPRESA.sufijo = " (eliminado)"
            EMPRESA.reg["Account"]["200"]["Name"] = "Vieja inactiva (eliminado)"
            inicial = foto()
            rc, s = correr("plan", "real", "--conservar", "347")
            h = huella_de(s)
            EMPRESA.perder_en = ("Account", "101", n_post)
            rc, s = correr("aplicar", "real", "--huella", h, "--todo")
            EMPRESA.perder_en = None
            rc1, s1 = correr("conciliar", "real", "--huella", h, "--tipo", "Account", "--id", "101")
            if espera == "mano":
                antes_posts = EMPRESA.posts
                rc2, s2 = correr("revertir", "real", "--huella", h)
                comprobar("conciliar: cuenta con la 1.ª escritura sin respuesta → a mano; revertir también para, cero POST",
                          rc1 == 1 and "a mano" in s1 and rc2 != 0 and EMPRESA.posts == antes_posts, s1 + s2)
                continue
            rc2, s2 = correr("aplicar", "real", "--huella", h, "--todo")
            rc3, s3 = correr("verificar", "real", "--huella", h)
            rc4, s4 = correr("revertir", "real", "--huella", h)
            comprobar("conciliar: cuenta con la 2.ª escritura sin respuesta → hecho; aplicar, verificar y revertir EXACTO",
                      rc1 == 0 and "anotado como hecho" in s1 and rc2 == 0 and rc3 == 0 and rc4 == 0
                      and foto() == inicial, s1 + s2 + s3 + s4)

        # 22. Conservar todas las de un subtipo de sistema repetido
        le.CARPETA = Path(tmp) / "limpieza-dos-sistema"
        nueva_empresa()
        EMPRESA.reg["Account"]["348"] = {"Id": "348", "SyncToken": "0", "Name": "Inventario 3", "AcctNum": None,
                                         "Active": True, "AccountType": "Other Current Asset",
                                         "AccountSubType": "Inventory", "CurrentBalance": 0}
        rc, s = correr("plan", "real", "--conservar", "347,334")
        comprobar("dos de tres Inventory nombradas: sigue el bloqueo", rc != 0 and "BLOQUEO" in s, s)
        del EMPRESA.reg["Account"]["348"]
        inicial = foto()
        rc, s = correr("plan", "real", "--conservar", "347,334")
        h = huella_de(s)
        plan = json.loads(sorted((le.CARPETA / "real").glob("plan-*.json"))[-1].read_text())
        ids = {x["Id"] for x in plan["pasos"] if x["tipo"] == "Account"}
        comprobar("todas las Inventory nombradas: se conservan las dos, sin bloqueo y fuera de los pasos",
                  rc == 0 and "BLOQUEO" not in s and {"347", "334"} <= set(plan["conservadas"])
                  and not ids & {"347", "334"}, s)
        rc, s = correr("aplicar", "real", "--huella", h, "--todo")
        rc2, s2 = correr("verificar", "real", "--huella", h)
        c = EMPRESA.reg["Account"]
        comprobar("…aplicar y verificar pasan y las dos siguen intactas",
                  rc == 0 and rc2 == 0 and c["347"]["SyncToken"] == "0" and c["334"]["SyncToken"] == "0", s + s2)
        rc, s = correr("revertir", "real", "--huella", h)
        comprobar("…revertir deja todo EXACTO", rc == 0 and foto() == inicial, s)

    print("\n" + ("TODO PASA" if not FALLOS else f"{len(FALLOS)} FALLAN"))
    return 0 if not FALLOS else 1


if __name__ == "__main__":
    sys.exit(main())
