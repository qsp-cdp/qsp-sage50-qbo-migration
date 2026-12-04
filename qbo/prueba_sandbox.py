#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
prueba_sandbox.py · Prueba del plan de cuentas en la empresa de PRUEBAS de QuickBooks

Comprueba en el sandbox lo que el mapeo dejó como «por comprobar» (docs/mapeo-plan-de-cuentas.md):
  1. ITBMS 7 % en ventas: una factura de 100 debe llevar 7 de impuesto.
  2. ITBMS en compras: una factura de proveedor de 100 + 7 a la 13100 debe sumar 107.
  3. Si la cuenta de impuesto que crea QBO para el ITBMS admite asientos (informativa: el 4 dic la de
     Arizona del sandbox sí los admitió).
  4. Inventario: un artículo con 10 unidades a costo 5; al vender 1, Inventario baja 5 (el costo
     va a 50000 Costo de Ventas).

Uso (como usuario codex, desde la raíz del repo):
    python3 qbo/prueba_sandbox.py leer      # solo lee: configuración de impuesto y cuentas clave
    python3 qbo/prueba_sandbox.py aplicar   # crea los datos de prueba y dice qué pasó

Todo lo que crea lleva «PRUEBA-MIG» en el nombre o número de documento. Repetir no duplica:
reutiliza lo que ya existe. Solo habla con el sandbox (URL y empresa fijas en qbo_sandbox.py).
Exit codes: 0 = todo lo esperado · 1 = alguna prueba no dio lo esperado · 2 = error de uso o entorno.
"""

import argparse
import datetime
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import qbo_sandbox as qs  # noqa: E402
import crear_cuentas as cc  # noqa: E402

PREFIJO = "PRUEBA-MIG"
CODIGO_ITBMS = "ITBMS 7%"
AGENCIA = "DGI Panama"
HOY = datetime.date.today().isoformat()
CLAVE = {"10000", "13100", "23100", "12000", "40000", "50000", "71000", "99999"}


def consulta(cfg, realm, sql):
    return qs.api_get(cfg, cc._url(realm, "query", query=sql)).get("QueryResponse", {})


def uno(cfg, realm, entidad, campo, valor):
    filas = consulta(cfg, realm, f"select * from {entidad} where {campo} = '{valor}'").get(entidad, [])
    return filas[0] if filas else None


def crear(cfg, realm, entidad, cuerpo):
    return cc.api_post(cfg, cc._url(realm, entidad.lower()), cuerpo)[entidad]


def cuentas_por_numero(cfg, realm):
    return {c["AcctNum"]: c for c in cc.cuentas_actuales(cfg, realm) if c.get("AcctNum") and c.get("Active", True)}


def cuenta_impuesto_qbo(cfg, realm):
    """La cuenta de impuesto que QBO creó para la agencia del ITBMS; si no hay, la primera que exista."""
    imp = [c for c in cc.cuentas_actuales(cfg, realm)
           if c.get("AccountSubType") in ("SalesTaxPayable", "GlobalTaxPayable") and c.get("Active", True)]
    return next((c for c in imp if AGENCIA in c["Name"]), imp[0] if imp else None)


def leer(cfg, realm):
    prefs = qs.api_get(cfg, cc._url(realm, "preferences"))["Preferences"]
    tax = prefs.get("TaxPrefs", {})
    print(f"Impuesto: UsingSalesTax={tax.get('UsingSalesTax')} · PartnerTaxEnabled={tax.get('PartnerTaxEnabled')}")
    for ent, campos in (("TaxAgency", ("Id", "DisplayName")), ("TaxRate", ("Id", "Name", "RateValue", "Active")),
                        ("TaxCode", ("Id", "Name", "Active", "Taxable"))):
        filas = consulta(cfg, realm, f"select * from {ent} maxresults 100").get(ent, [])
        print(f"{ent}: {len(filas)}")
        for f in filas[:20]:
            print("   " + " · ".join(str(f.get(k)) for k in campos))
    ctas = cuentas_por_numero(cfg, realm)
    for n in sorted(CLAVE):
        c = ctas.get(n)
        print(f"Cuenta {n}: " + (f"{c['Name']} · {c.get('AccountSubType')} · saldo {c.get('CurrentBalance')}"
                                 if c else "NO ESTÁ"))
    c = cuenta_impuesto_qbo(cfg, realm)
    print("Cuenta de impuesto de QBO: " + (f"{c['Name']} (Id {c['Id']}, {c['AccountSubType']})" if c else "ninguna"))
    return 0 if all(n in ctas for n in CLAVE) else 1


def codigo_itbms(cfg, realm):
    tc = uno(cfg, realm, "TaxCode", "Name", CODIGO_ITBMS)
    if tc:
        return tc["Id"], "ya existía"
    # TaxAgency no admite filtrar por DisplayName en la consulta (error 4001): se filtra aquí.
    agencias = consulta(cfg, realm, "select * from TaxAgency maxresults 100").get("TaxAgency", [])
    agencia = next((a for a in agencias if a.get("DisplayName") == AGENCIA), None) or crear(
        cfg, realm, "TaxAgency", {"DisplayName": AGENCIA})
    r = cc.api_post(cfg, cc._url(realm, "taxservice/taxcode"), {
        "TaxCode": CODIGO_ITBMS,
        "TaxRateDetails": [{"TaxRateName": "ITBMS 7", "RateValue": "7", "TaxAgencyId": agencia["Id"],
                            "TaxApplicableOn": "Sales"}],
    })
    return r["TaxCodeId"], "creado"


def maestro(cfg, realm, entidad, campo, nombre, extra):
    return uno(cfg, realm, entidad, campo, nombre) or crear(cfg, realm, entidad, dict({campo: nombre}, **extra))


def documento(cfg, realm, entidad, numero, cuerpo):
    previo = uno(cfg, realm, entidad, "DocNumber", numero)
    return (previo, "ya existía") if previo else (crear(cfg, realm, entidad, dict(cuerpo, DocNumber=numero)), "creada")


def prueba_venta(cfg, realm, ctas):
    tc_id, como = codigo_itbms(cfg, realm)
    cli = maestro(cfg, realm, "Customer", "DisplayName", f"{PREFIJO} Cliente", {})
    srv = maestro(cfg, realm, "Item", "Name", f"{PREFIJO} Servicio",
                  {"Type": "Service", "Taxable": True, "IncomeAccountRef": {"value": ctas["40000"]["Id"]}})
    inv, estado = documento(cfg, realm, "Invoice", f"{PREFIJO}-1", {
        "CustomerRef": {"value": cli["Id"]}, "TxnDate": HOY,
        "Line": [{"DetailType": "SalesItemLineDetail", "Amount": 100,
                  "SalesItemLineDetail": {"ItemRef": {"value": srv["Id"]}, "Qty": 1, "UnitPrice": 100,
                                          "TaxCodeRef": {"value": "TAX"}}}],
        "TxnTaxDetail": {"TxnTaxCodeRef": {"value": tc_id}},
    })
    impuesto = float(inv.get("TxnTaxDetail", {}).get("TotalTax", 0))
    return (abs(impuesto - 7) < 0.005,
            f"código {CODIGO_ITBMS} {como}; factura {estado}: total {inv.get('TotalAmt')}, impuesto {impuesto}")


def prueba_compra(cfg, realm, ctas):
    prov = maestro(cfg, realm, "Vendor", "DisplayName", f"{PREFIJO} Proveedor", {})
    bill, estado = documento(cfg, realm, "Bill", f"{PREFIJO}-1", {
        "VendorRef": {"value": prov["Id"]}, "TxnDate": HOY,
        "Line": [{"DetailType": "AccountBasedExpenseLineDetail", "Amount": monto,
                  "AccountBasedExpenseLineDetail": {"AccountRef": {"value": ctas[n]["Id"]}}}
                 for n, monto in (("71000", 100), ("13100", 7))],
    })
    return abs(float(bill.get("TotalAmt", 0)) - 107) < 0.005, f"factura de proveedor {estado}: total {bill.get('TotalAmt')}"


def prueba_asiento_impuesto(cfg, realm, ctas):
    imp = cuenta_impuesto_qbo(cfg, realm)
    if not imp:
        return False, "QBO no tiene cuenta de impuesto (¿no se creó el código de ITBMS?)"
    try:
        je = crear(cfg, realm, "JournalEntry", {"TxnDate": HOY, "DocNumber": f"{PREFIJO}-IMP", "Line": [
            {"DetailType": "JournalEntryLineDetail", "Amount": 1, "JournalEntryLineDetail": {
                "PostingType": t, "AccountRef": {"value": a}}}
            for t, a in (("Debit", imp["Id"]), ("Credit", ctas["99999"]["Id"]))]})
    except qs.ErrorQBO as e:
        return None, f"«{imp['Name']}» rechaza asientos ({str(e)[:120]})"
    cc.api_post(cfg, cc._url(realm, "journalentry", operation="delete"), {"Id": je["Id"], "SyncToken": je["SyncToken"]})
    # Informativa: el 4 dic la cuenta de impuesto de Arizona del sandbox SÍ admitió un asiento.
    return None, f"«{imp['Name']}» admite asientos (el de prueba se borró)"


def prueba_inventario(cfg, realm, ctas):
    art = uno(cfg, realm, "Item", "Name", f"{PREFIJO} Artículo")
    if not art:
        art = crear(cfg, realm, "Item", {
            "Name": f"{PREFIJO} Artículo", "Type": "Inventory", "TrackQtyOnHand": True, "QtyOnHand": 10,
            "InvStartDate": HOY, "PurchaseCost": 5, "UnitPrice": 10, "Taxable": False,
            "AssetAccountRef": {"value": ctas["12000"]["Id"]},
            "IncomeAccountRef": {"value": ctas["40000"]["Id"]},
            "ExpenseAccountRef": {"value": ctas["50000"]["Id"]}})
    if uno(cfg, realm, "Invoice", "DocNumber", f"{PREFIJO}-2"):
        art = uno(cfg, realm, "Item", "Id", art["Id"])
        return float(art.get("QtyOnHand", 0)) == 9, f"ya hecha antes: existencias {art.get('QtyOnHand')}"
    antes = float(cuentas_por_numero(cfg, realm)["12000"].get("CurrentBalance", 0))
    cli = maestro(cfg, realm, "Customer", "DisplayName", f"{PREFIJO} Cliente", {})
    crear(cfg, realm, "Invoice", {"CustomerRef": {"value": cli["Id"]}, "TxnDate": HOY, "DocNumber": f"{PREFIJO}-2",
                                  "Line": [{"DetailType": "SalesItemLineDetail", "Amount": 10,
                                            "SalesItemLineDetail": {"ItemRef": {"value": art["Id"]}, "Qty": 1,
                                                                    "UnitPrice": 10, "TaxCodeRef": {"value": "NON"}}}]})
    despues = float(cuentas_por_numero(cfg, realm)["12000"].get("CurrentBalance", 0))
    art = uno(cfg, realm, "Item", "Id", art["Id"])
    return (abs((antes - despues) - 5) < 0.005 and float(art.get("QtyOnHand", 0)) == 9,
            f"Inventario {antes} -> {despues} (se esperaba -5); existencias {art.get('QtyOnHand')}")


def aplicar(cfg, realm):
    ctas = cuentas_por_numero(cfg, realm)
    faltan = sorted(CLAVE - set(ctas))
    if faltan:
        print(f"Faltan cuentas del mapeo: {faltan}. Corre antes qbo/crear_cuentas.py aplicar.")
        return 2
    malas = 0
    for nombre, prueba in (("ITBMS en ventas", prueba_venta), ("ITBMS en compras", prueba_compra),
                           ("Asiento en la cuenta de impuesto", prueba_asiento_impuesto),
                           ("Inventario y costo de ventas", prueba_inventario)):
        try:
            ok, detalle = prueba(cfg, realm, ctas)
        except qs.ErrorQBO as e:
            ok, detalle = False, f"error de la API: {e}"
        malas += ok is False
        print(f"{'INFO ' if ok is None else 'OK   ' if ok else 'FALLA'} {nombre}: {detalle}")
    print(f"Pruebas con resultado distinto del esperado: {malas}")
    return 1 if malas else 0


def main():
    p = argparse.ArgumentParser(description="Prueba el plan de cuentas en el sandbox de QBO")
    p.add_argument("modo", choices=["leer", "aplicar"])
    args = p.parse_args()
    try:
        cfg = qs.leer_config()
        realm = qs.cargar_tokens(cfg["token_file"])["realm_id"]
        if realm != qs.SANDBOX_REALM_ID:
            raise qs.ErrorQBO("Los tokens no son de la empresa de pruebas Advanced. No se hace nada.", 2)
        return leer(cfg, realm) if args.modo == "leer" else aplicar(cfg, realm)
    except (qs.ErrorQBO, ValueError, KeyError) as e:
        print("ERROR: " + str(e), file=sys.stderr)
        return getattr(e, "exit_code", 2)


if __name__ == "__main__":
    sys.exit(main())
