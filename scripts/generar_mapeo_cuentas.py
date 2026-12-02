"""Genera mapeo/plan-de-cuentas.csv: plan de cuentas de Sage 50 -> QuickBooks Online.

Entrada: volcado de actividad por cuenta (id|tipo_sage|nombre|ultimo_mov|mov_12m|saldo_no_cero),
sacado en solo lectura de sage_qbo.raw_chart + raw_jrnlrow (copia de Sage del 2026-07-23).
Uso: python3 scripts/generar_mapeo_cuentas.py <actividad.txt> > mapeo/plan-de-cuentas.csv
No escribe en QuickBooks ni en Sage.
"""
import csv
import sys

# Tipos de cuenta de Sage 50 US (campo AccountType de CHART).
SAGE_TIPO = {
    "0": "Efectivo", "1": "Cuentas por cobrar", "2": "Inventario",
    "4": "Otros activos corrientes", "5": "Activo fijo", "6": "Depreciación acumulada",
    "8": "Otros activos", "10": "Cuentas por pagar", "12": "Otros pasivos corrientes",
    "14": "Pasivo a largo plazo", "16": "Patrimonio (no se cierra)",
    "18": "Patrimonio (utilidades retenidas)", "19": "Patrimonio (se cierra)",
    "21": "Ingresos", "23": "Costo de ventas", "24": "Gastos",
}
BALANCE = {"0", "1", "2", "4", "5", "6", "8", "10", "12", "14", "16", "18", "19"}

B, OCA, FA, OA = "Bank", "Other Current Asset", "Fixed Asset", "Other Asset"
AR, AP, CC = "Accounts Receivable", "Accounts Payable", "Credit Card"
OCL, LTL, EQ = "Other Current Liability", "Long Term Liability", "Equity"
INC, OINC, COGS = "Income", "Other Income", "Cost of Goods Sold"
EXP, OEXP = "Expense", "Other Expense"

# id: (AccountType, AccountSubType, nombre en QBO o None = igual que Sage, nota)
M = {
    "10000": (B, "CashOnHand", None, ""),
    "10100": (B, "CashOnHand", None, ""),
    "10300": (B, "Checking", None, "Confirmar banco y últimos 4 dígitos para el nombre."),
    "10400": (B, "Savings", None, ""),
    "10450": (B, "Checking", "Paguelo Fácil", "Pasarela de cobro; como Bank para poder conciliarla."),
    "10455": (B, "Checking", None, "Pasarela de cobro; como Bank para poder conciliarla."),
    "11000": (AR, "AccountsReceivable", "Cuentas por Cobrar", "Usar la cuenta A/R que trae QBO, renombrada. El saldo entra como facturas abiertas por cliente, no por asiento."),
    "11010": (OCA, "LoansToOthers", None, "QBO factura siempre contra una sola cuenta A/R: las CxC de personas pasan a otro activo corriente."),
    "11020": (OCA, "LoansToOthers", None, ""),
    "11030": (OCA, "LoansToOthers", None, ""),
    "11040": (OCA, "LoansToStockholders", None, ""),
    "11045": (OCA, "LoansToStockholders", None, ""),
    "11050": (OCA, "LoansToOthers", None, ""),
    "11060": (OCA, "LoansToStockholders", None, ""),
    "11065": (OCA, "LoansToOthers", None, ""),
    "11100": (OCA, "LoansToOthers", "CxC Ivan Cardenas", ""),
    "11101": (OCA, "OtherCurrentAssets", None, ""),
    "11105": (OCA, "LoansToOthers", "CxC Jorime", ""),
    "11200": (OCA, "PrepaidExpenses", "Interés pagado por adelantado", ""),
    "11400": (OCA, "LoansToOthers", None, ""),
    "11500": (OCA, "AllowanceForBadDebts", None, "Saldo sin movimiento desde 2019: confirmar con el contador."),
    "12000": (OCA, "Inventory", "Inventario", "Usar la cuenta Inventory Asset de QBO. Su saldo debe nacer de las cantidades y costos de los artículos, no de un asiento (decisión 3)."),
    "13000": (OCA, "OtherCurrentAssets", "Adelanto a Compras", ""),
    "14000": (OCA, "PrepaidExpenses", None, ""),
    "14100": (OCA, "OtherCurrentAssets", "Provisión para Compra de Vehículo", ""),
    "14700": (OCA, "OtherCurrentAssets", None, ""),
    "14701": (B, "Checking", "PayPal", "En Sage es tipo CxC; en QBO va como Bank para conciliarla."),
    "15000": (FA, "FurnitureAndFixtures", None, ""),
    "15100": (FA, "MachineryAndEquipment", None, ""),
    "15105": (FA, "MachineryAndEquipment", None, ""),
    "15109": (FA, "MachineryAndEquipment", None, ""),
    "15110": (FA, "FixedAssetPhone", None, ""),
    "15120": (FA, "FixedAssetComputers", None, ""),
    "15200": (FA, "Vehicles", None, ""),
    "15201": (FA, "Vehicles", None, ""),
    "15202": (FA, "Vehicles", None, "En Sage es 'otros activos'; un vehículo es activo fijo. Saldo sin movimiento desde 2019: confirmar si el carro sigue en la empresa."),
    "15203": (FA, "Vehicles", None, ""),
    "15204": (FA, "Vehicles", "Toyota Prado Plateada 2012", ""),
    "15400": (FA, "LeaseholdImprovements", None, ""),
    "15500": (FA, "Buildings", None, ""),
    "15600": (FA, "Buildings", None, ""),
    "15700": (OCA, "Investment_Other", "Inversiones", "En Sage es tipo efectivo."),
    "16900": (FA, "Land", None, ""),
    "17000": (FA, "AccumulatedDepreciation", "Depreciación Acum. - Mobiliario", ""),
    "17100": (FA, "AccumulatedDepreciation", None, ""),
    "17200": (FA, "AccumulatedDepreciation", None, ""),
    "17300": (FA, "AccumulatedDepreciation", None, ""),
    "17400": (FA, "AccumulatedAmortization", None, ""),
    "17500": (FA, "AccumulatedDepreciation", None, ""),
    "17600": (FA, "AccumulatedDepreciation", None, ""),
    "19000": (OA, "SecurityDeposits", None, ""),
    "19100": (OA, "OrganizationalCosts", None, ""),
    "19150": (OA, "AccumulatedAmortizationOfOtherAssets", "Amortización Gastos de Organización", ""),
    "19900": (OA, "OtherLongTermAssets", None, ""),
    "20000": (AP, "AccountsPayable", "Cuentas por Pagar", "Usar la cuenta A/P que trae QBO, renombrada. El saldo entra como facturas de proveedor abiertas, no por asiento. Hay asientos con fecha futura (hasta 31 dic 2026)."),
    "20005": (CC, "CreditCard", "Credomatic Amex", "En Sage es CxP; en QBO tarjeta de crédito para conciliar el estado de cuenta."),
    "20010": (OCL, "LoanPayable", None, "Deuda con el dueño: corto o largo plazo lo define el contador."),
    "20011": (OCL, "LoanPayable", None, ""),
    "20015": (OCL, "LoanPayable", None, ""),
    "20016": (OCL, "OtherCurrentLiabilities", "Depósito sin Identificar", ""),
    "20020": (OCL, "LoanPayable", None, ""),
    "20030": (OCL, "LoanPayable", "Cuentas por Pagar - Gloria", ""),
    "20035": (OCL, "LoanPayable", None, ""),
    "20036": (LTL, "NotesPayable", "Préstamo Hyundai Getz", ""),
    "20040": (OCL, "LoanPayable", None, ""),
    "20100": (LTL, "NotesPayable", "Préstamos por Pagar", ""),
    "20101": (LTL, "NotesPayable", "Préstamo Auto Prado BAC", ""),
    "20102": (LTL, "NotesPayable", "Préstamo Prado Plateada", ""),
    "23000": (OCL, "PayrollTaxPayable", None, ""),
    "23100": (OCL, "OtherCurrentLiabilities", "ITBMS por Pagar (saldo de Sage)", "QBO crea su propia cuenta de impuesto al configurar el ITBMS 7% y no deja asentar en ella: el saldo de Sage al corte va aquí y se liquida en enero (decisión 4)."),
    "23110": (OCL, "OtherCurrentLiabilities", None, "En Sage es CxP; no es proveedor."),
    "23111": (OCL, "PayrollTaxPayable", "Seguro Social por Pagar", "En Sage es CxP. Hay asientos con fecha futura (hasta 30 dic 2026)."),
    "23112": (OCL, "PayrollTaxPayable", "Seguro Educativo por Pagar", "En Sage es CxP."),
    "23113": (OCL, "PayrollTaxPayable", "ISR Retenido por Pagar", "En Sage es CxP."),
    "23114": (OCL, "PayrollTaxPayable", "Riesgo Profesional por Pagar", "En Sage es CxP."),
    "23200": (OCL, "OtherCurrentLiabilities", None, ""),
    "23300": (OCL, "OtherCurrentLiabilities", None, "Nombre raro para un pasivo y saldo sin movimiento desde 2019: confirmar con el contador si se reclasifica antes del corte."),
    "23400": (OCL, "OtherCurrentLiabilities", "Faltante y Sobrante", ""),
    "24700": (OCL, "OtherCurrentLiabilities", None, ""),
    "39002": (EQ, "CommonStock", None, ""),
    "39003": (EQ, "PaidInCapitalOrSurplus", None, ""),
    "39004": (EQ, "OpeningBalanceEquity", "Opening Balance Equity", "Cuenta de sistema de QBO; no se crea."),
    "39005": (EQ, "RetainedEarnings", "Utilidades Retenidas", "Cuenta de sistema de QBO (Retained Earnings), renombrada; recibe la utilidad acumulada al corte."),
    "39006": (EQ, "OwnersEquity", None, "Impuesto complementario: confirmar tratamiento con el contador."),
    "39007": (EQ, "PartnerDistributions", None, ""),
    "40000": (INC, "SalesOfProductIncome", "Ventas", ""),
    "40001": (INC, "SalesOfProductIncome", None, ""),
    "40010": (INC, "ServiceFeeIncome", None, ""),
    "40011": (INC, "ServiceFeeIncome", None, ""),
    "40012": (INC, "ServiceFeeIncome", "Alquiler Proy. BENQ BP6100", ""),
    "40013": (INC, "ServiceFeeIncome", "Alquiler Proy. Toshiba TDP-S20", ""),
    "40014": (INC, "ServiceFeeIncome", None, ""),
    "40015": (INC, "ServiceFeeIncome", None, ""),
    "40020": (INC, "ServiceFeeIncome", None, ""),
    "40021": (INC, "ServiceFeeIncome", "Pantalla Draper Diplomat 80 pulg", "QBO no acepta comillas en el nombre."),
    "40100": (INC, "ServiceFeeIncome", None, ""),
    "40101": (INC, "ServiceFeeIncome", None, ""),
    "40102": (INC, "ServiceFeeIncome", "Servientrega - Mensajería", ""),
    "40103": (INC, "ServiceFeeIncome", "Envíos de Exportación", ""),
    "40500": (INC, "DiscountsRefundsGiven", None, ""),
    "40800": (OINC, "InterestEarned", None, ""),
    "41000": (OINC, "OtherMiscellaneousIncome", None, ""),
    "41100": (OINC, "OtherMiscellaneousIncome", "Otros Ingresos - Faltante y Sobrante", ""),
    "41200": (INC, "SalesOfProductIncome", "Ventas Amazon", ""),
    "45400": (OINC, "InterestEarned", None, ""),
    "49000": (INC, "DiscountsRefundsGiven", None, ""),
    "50000": (COGS, "SuppliesMaterialsCogs", "Compras", "Con inventario en QBO el costo de lo vendido lo asienta cada artículo; definir si es esta cuenta o la 'Cost of Goods Sold' de QBO (decisión 3)."),
    "50001": (COGS, "OtherCostsOfServiceCos", None, ""),
    "50002": (COGS, "ShippingFreightDeliveryCos", "Costo de Envío Mensajería", ""),
    "50003": (COGS, "SuppliesMaterialsCogs", None, "Cuenta puente: su saldo debería quedar en cero al corte."),
    "50005": (COGS, "ShippingFreightDeliveryCos", None, ""),
    "50005.1": (COGS, "ShippingFreightDeliveryCos", None, "Número con punto: comprobar en sandbox que QBO lo acepta (máx. 7 caracteres)."),
    "50006": (COGS, "ShippingFreightDeliveryCos", "Costo Envíos al Interior", ""),
    "50007": (COGS, "ShippingFreightDeliveryCos", "Servientrega - Envío", ""),
    "50010": (COGS, "SuppliesMaterialsCogs", "Compra (Amazon)", ""),
    "50015": (COGS, "OtherCostsOfServiceCos", None, ""),
    "50016": (COGS, "OtherCostsOfServiceCos", "Impuesto de Introducción", ""),
    "50020": (COGS, "OtherCostsOfServiceCos", None, ""),
    "50025": (COGS, "OtherCostsOfServiceCos", "Tasa Aduanera", ""),
    "50100": (COGS, "SuppliesMaterialsCogs", None, ""),
    "50500": (COGS, "ShippingFreightDeliveryCos", "Flete (costo)", "Nombre repetido con 57500; QBO exige nombres únicos."),
    "57500": (EXP, "ShippingFreightDelivery", "Flete (gasto)", "Nombre repetido con 50500."),
    "60000": (EXP, "PayrollExpenses", None, "Hay asientos con fecha futura (hasta 30 dic 2026)."),
    "60050": (EXP, "PayrollExpenses", None, ""),
    "60100": (EXP, "PayrollExpenses", None, ""),
    "60150": (EXP, "PayrollExpenses", None, ""),
    "60160": (EXP, "PayrollExpenses", None, ""),
    "60161": (EXP, "PayrollExpenses", None, ""),
    "60162": (EXP, "PayrollExpenses", None, ""),
    "60170": (EXP, "PayrollExpenses", None, ""),
    "60175": (EXP, "CostOfLabor", None, ""),
    "60176": (EXP, "CostOfLabor", None, ""),
    "60177": (EXP, "TaxesPaid", None, ""),
    "60200": (EXP, "OfficeGeneralAdministrativeExpenses", None, ""),
    "60500": (EXP, "OfficeGeneralAdministrativeExpenses", None, ""),
    "62000": (EXP, "BankCharges", None, ""),
    "62010": (EXP, "BankCharges", None, ""),
    "62011": (EXP, "BankCharges", None, ""),
    "62012": (EXP, "BankCharges", None, ""),
    "62015": (OEXP, "PenaltiesSettlements", None, ""),
    "62500": (EXP, "OtherBusinessExpenses", None, ""),
    "63000": (EXP, "CharitableContributions", None, ""),
    "63450": (EXP, "CommissionsAndFees", None, ""),
    "63500": (EXP, "CommissionsAndFees", None, ""),
    "63501": (EXP, "CommissionsAndFees", "Comisión TILOPAY", ""),
    "64000": (OEXP, "Depreciation", None, ""),
    "64100": (EXP, "BadDebts", None, ""),
    "64500": (EXP, "DuesSubscriptions", None, ""),
    "65000": (EXP, "OtherBusinessExpenses", None, ""),
    "65500": (EXP, "Insurance", None, ""),
    "65501": (EXP, "Insurance", None, ""),
    "65510": (EXP, "Insurance", None, ""),
    "66000": (EXP, "TaxesPaid", None, ""),
    "66050": (EXP, "TaxesPaid", None, ""),
    "66060": (EXP, "TaxesPaid", "Tasa Única", ""),
    "66070": (EXP, "TaxesPaid", "Impuesto sobre la Renta Estimada", ""),
    "66080": (EXP, "TaxesPaid", None, ""),
    "66500": (EXP, "InterestPaid", None, ""),
    "68500": (EXP, "LegalProfessionalFees", None, ""),
    "68501": (EXP, "LegalProfessionalFees", "Servicio Profesional Extranjero", ""),
    "68510": (EXP, "LegalProfessionalFees", None, ""),
    "68511": (EXP, "LegalProfessionalFees", "Servicios Contables", ""),
    "70000": (EXP, "RepairMaintenance", None, ""),
    "70001": (EXP, "RepairMaintenance", "Instalaciones de Cómputo", ""),
    "70002": (EXP, "OfficeGeneralAdministrativeExpenses", None, ""),
    "70010": (EXP, "RentOrLeaseOfBuildings", None, ""),
    "70100": (EXP, "Auto", None, ""),
    "70105": (EXP, "Auto", None, ""),
    "70500": (EXP, "Entertainment", None, ""),
    "71000": (EXP, "OfficeExpenses", None, ""),
    "71100": (EXP, "AdvertisingPromotional", None, ""),
    "71101": (EXP, "AdvertisingPromotional", None, ""),
    "71102": (EXP, "AdvertisingPromotional", None, ""),
    "71500": (EXP, "TaxesPaid", None, ""),
    "71600": (EXP, "TaxesPaid", None, ""),
    "72000": (EXP, "DuesSubscriptions", "Suscripciones", ""),
    "73500": (EXP, "OtherBusinessExpenses", None, ""),
    "74000": (EXP, "RentOrLeaseOfBuildings", None, ""),
    "74100": (EXP, "RentOrLeaseOfBuildings", None, ""),
    "74500": (EXP, "RepairMaintenance", None, ""),
    "75000": (EXP, "PayrollExpenses", "Salarios (antigua)", "Nombre repetido con 60000."),
    "75500": (EXP, "OtherBusinessExpenses", None, ""),
    "75550": (EXP, "Utilities", None, ""),
    "75600": (EXP, "Utilities", None, ""),
    "76000": (EXP, "Utilities", None, ""),
    "76100": (EXP, "Utilities", None, ""),
    "76200": (EXP, "OtherBusinessExpenses", None, ""),
    "76500": (EXP, "Travel", None, ""),
    "76600": (EXP, "Auto", None, ""),
    "77500": (EXP, "Auto", None, ""),
    "77510": (EXP, "ShippingFreightDelivery", "Transporte y Mensajería", ""),
    "89000": (OEXP, "OtherMiscellaneousExpense", None, ""),
    "90000": (OEXP, "OtherMiscellaneousExpense", "Ganancia / Pérdida en Venta de Activos", ""),
    "99999": (EXP, "OtherBusinessExpenses", None, "Cuenta puente; saldo en cero."),
    "IVANC": (OCL, "LoanPayable", "Cuentas por Pagar - IVANC", "Nombre repetido con 20000; sin movimiento."),
}

# Cuentas que ya trae QBO: se renombran, no se crean.
SISTEMA = {"11000", "12000", "20000", "39004", "39005"}


def accion(cid, tipo, mov12, saldo):
    if cid in SISTEMA:
        return "usar la de QBO"
    if tipo in BALANCE:
        return "crear" if (mov12 > 0 or saldo) else "no crear"
    return "crear" if mov12 > 0 else "no crear"


def main(path):
    rows = [l.rstrip("\n").split("|") for l in open(path, encoding="utf-8") if l.strip()]
    out = csv.writer(sys.stdout, lineterminator="\n")
    out.writerow(["sage_numero", "sage_nombre", "sage_tipo", "ultimo_movimiento", "movimientos_12m",
                  "saldo_distinto_de_cero", "accion", "qbo_numero", "qbo_nombre",
                  "qbo_account_type", "qbo_account_subtype", "nota"])
    nombres = {}
    for cid, tipo, nombre, ultimo, mov12, saldo in rows:
        qt, qs, qn, nota = M[cid]
        qn = qn or " ".join(nombre.split())
        assert '"' not in qn and ":" not in qn and len(qn) <= 100, cid
        assert ":" not in cid and len(cid) <= 7, cid
        clave = qn.casefold()
        assert clave not in nombres, f"nombre repetido {qn}: {nombres.get(clave)} y {cid}"
        nombres[clave] = cid
        mov12, s = int(mov12), saldo == "1"
        out.writerow([cid, nombre, f"{tipo} {SAGE_TIPO[tipo]}", ultimo, mov12,
                      "sí" if s else ("n/a (resultados)" if tipo not in BALANCE else "no"),
                      accion(cid, tipo, mov12, s), cid, qn, qt, qs, nota])
    assert len(rows) == len(M) == 195, (len(rows), len(M))


if __name__ == "__main__":
    main(sys.argv[1])
