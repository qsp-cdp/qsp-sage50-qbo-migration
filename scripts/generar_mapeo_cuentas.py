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
    "10000": (B, "CashOnHand", "Caja General", ""),
    "10100": (B, "CashOnHand", "Caja Menuda", ""),
    "10300": (B, "Checking", "Cuenta Corriente", "Confirmar banco y últimos 4 dígitos para el nombre."),
    "10400": (B, "Savings", "Cuenta Ahorro - Yappy", ""),
    "10450": (B, "Checking", "Paguelo Fácil", "Pasarela de cobro; como Bank para poder conciliarla."),
    "10455": (B, "Checking", "Tilo Pay", "Pasarela de cobro; como Bank para poder conciliarla."),
    "11000": (AR, "AccountsReceivable", "Cuentas por Cobrar", "Usar la cuenta A/R que trae QBO, renombrada. El saldo entra como facturas abiertas por cliente, no por asiento."),
    "11010": (OCA, "LoansToOthers", None, "QBO factura siempre contra una sola cuenta A/R: las CxC de personas pasan a otro activo corriente."),
    "11020": (OCA, "LoansToOthers", None, ""),
    "11030": (OCA, "LoansToOthers", None, ""),
    "11040": (OCA, "LoansToStockholders", None, ""),
    "11045": (OCA, "LoansToStockholders", None, ""),
    "11050": (OCA, "LoansToOthers", None, ""),
    "11060": (OCA, "LoansToStockholders", None, ""),
    "11065": (OCA, "LoansToOthers", None, ""),
    "11100": (OCA, "LoansToOthers", "CxC Préstamo a Tercero 11100", "Nombre neutro en el repo (sin datos personales); confirmar con el contador origen y plazo."),
    "11101": (OCA, "OtherCurrentAssets", "Fianzas por Cobrar (Colateral)", ""),
    "11105": (OCA, "LoansToOthers", None, ""),
    "11200": (OCA, "PrepaidExpenses", "Interés pagado por adelantado", ""),
    "11400": (OCA, "LoansToOthers", None, ""),
    "11500": (OCA, "AllowanceForBadDebts", "Reserva para Cuentas Malas", "Saldo sin movimiento desde 2019: confirmar con el contador."),
    "12000": (OCA, "Inventory", "Inventario", "Usar la cuenta Inventory Asset de QBO. Su saldo debe nacer de las cantidades y costos de los artículos, no de un asiento (decisión 3)."),
    "13000": (OCA, "OtherCurrentAssets", "Adelanto a Compras", ""),
    "14000": (OCA, "PrepaidExpenses", "Gastos Pagados por Adelantado", ""),
    "14100": (OCA, "OtherCurrentAssets", "Provisión para Compra de Vehículo", ""),
    "14700": (OCA, "OtherCurrentAssets", None, ""),
    "14701": (B, "Checking", "PayPal", "En Sage es tipo CxC; en QBO va como Bank para conciliarla."),
    "15000": (FA, "FurnitureAndFixtures", "Mobiliario de Oficina", ""),
    "15100": (FA, "MachineryAndEquipment", "Equipos", ""),
    "15105": (FA, "MachineryAndEquipment", None, ""),
    "15109": (FA, "MachineryAndEquipment", None, ""),
    "15110": (FA, "FixedAssetPhone", "Equipo Telefónico", ""),
    "15120": (FA, "FixedAssetComputers", "Equipo Computacional", ""),
    "15200": (FA, "Vehicles", "Automóvil", ""),
    "15201": (FA, "Vehicles", None, ""),
    "15202": (FA, "Vehicles", "Hyundai Getz", "En Sage es 'otros activos'; un vehículo es activo fijo. Saldo sin movimiento desde 2019: confirmar si el carro sigue en la empresa."),
    "15203": (FA, "Vehicles", None, ""),
    "15204": (FA, "Vehicles", "Toyota Prado Plateada 2012", ""),
    "15400": (FA, "LeaseholdImprovements", None, ""),
    "15500": (FA, "Buildings", None, ""),
    "15600": (FA, "Buildings", None, ""),
    "15700": (OCA, "Investment_Other", "Inversiones", "En Sage es tipo efectivo."),
    "16900": (FA, "Land", None, ""),
    "17000": (FA, "AccumulatedDepreciation", "Depreciación Acum. - Mobiliario", ""),
    "17100": (FA, "AccumulatedDepreciation", "Depreciación Acum. - Equipo", ""),
    "17200": (FA, "AccumulatedDepreciation", "Depreciación Acum. - Automóvil", ""),
    "17300": (FA, "AccumulatedDepreciation", None, ""),
    "17400": (FA, "AccumulatedAmortization", None, ""),
    "17500": (FA, "AccumulatedDepreciation", None, ""),
    "17600": (FA, "AccumulatedDepreciation", None, ""),
    "19000": (OA, "SecurityDeposits", "Depósitos de Garantía", ""),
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
    "20030": (OCL, "LoanPayable", None, ""),
    "20035": (OCL, "LoanPayable", None, ""),
    "20036": (LTL, "NotesPayable", "Préstamo Hyundai Getz", ""),
    "20040": (OCL, "LoanPayable", None, ""),
    "20100": (LTL, "NotesPayable", "Préstamos por Pagar", ""),
    "20101": (LTL, "NotesPayable", "Préstamo Auto Prado BAC", ""),
    "20102": (LTL, "NotesPayable", "Préstamo Prado Plateada", ""),
    "23000": (OCL, "PayrollTaxPayable", "Retenciones de Planilla", ""),
    "23100": (OCL, "OtherCurrentLiabilities", "ITBMS por Pagar (saldo de Sage)", "QBO crea su propia cuenta de impuesto al configurar el ITBMS 7% y no deja asentar en ella: el saldo de Sage al corte va aquí y se liquida en enero (decisión 4)."),
    "23110": (OCL, "OtherCurrentLiabilities", "Impuestos Municipales por Pagar", "En Sage es CxP; no es proveedor. Renombrada por la consulta del 3 dic."),
    "23111": (OCL, "PayrollTaxPayable", "Seguro Social por Pagar", "En Sage es CxP. Hay asientos con fecha futura (hasta 30 dic 2026)."),
    "23112": (OCL, "PayrollTaxPayable", "Seguro Educativo por Pagar", "En Sage es CxP."),
    "23113": (OCL, "PayrollTaxPayable", "ISR Retenido por Pagar", "En Sage es CxP."),
    "23114": (OCL, "PayrollTaxPayable", "Riesgo Profesional por Pagar", "En Sage es CxP."),
    "23200": (OCL, "OtherCurrentLiabilities", "Salarios por Pagar", ""),
    "23300": (OCL, "OtherCurrentLiabilities", "Deprec. Acum. por pagar", "Nombre raro para un pasivo y saldo sin movimiento desde 2019: confirmar con el contador si se reclasifica antes del corte."),
    "23400": (OCL, "OtherCurrentLiabilities", "Faltante y Sobrante (pasivo)", "Distinguir de 62500 (consulta del 3 dic)."),
    "24700": (OCL, "OtherCurrentLiabilities", None, ""),
    "39002": (EQ, "CommonStock", "Capital Social Autorizado", ""),
    "39003": (EQ, "PaidInCapitalOrSurplus", None, ""),
    "39004": (EQ, "OpeningBalanceEquity", "Opening Balance Equity", "Cuenta de sistema de QBO; no se crea."),
    "39005": (EQ, "RetainedEarnings", "Utilidades Retenidas", "Cuenta de sistema de QBO (Retained Earnings), renombrada; recibe la utilidad acumulada al corte."),
    "39006": (EQ, "OwnersEquity", "Impuesto Complementario", "Impuesto complementario: confirmar tratamiento con el contador."),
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
    "40100": (INC, "ServiceFeeIncome", "Ingreso por Servicios", ""),
    "40101": (INC, "ServiceFeeIncome", "Ingreso Servicios de Entrega", ""),
    "40102": (INC, "ServiceFeeIncome", "Servientrega - Mensajería", ""),
    "40103": (INC, "ServiceFeeIncome", "Envíos de Exportación", ""),
    "40500": (INC, "DiscountsRefundsGiven", None, ""),
    "40800": (OINC, "InterestEarned", "Ingresos por Interés", ""),
    "41000": (OINC, "OtherMiscellaneousIncome", "Otros Ingresos", ""),
    "41100": (OINC, "OtherMiscellaneousIncome", "Otros Ingresos - Faltante y Sobrante", ""),
    "41200": (INC, "SalesOfProductIncome", "Ventas Amazon", ""),
    "45400": (OINC, "InterestEarned", None, ""),
    "49000": (INC, "DiscountsRefundsGiven", None, ""),
    "50000": (COGS, "SuppliesMaterialsCogs", "Costo de Ventas", "Cuenta de sistema: la Cost of Goods Sold de QBO renombrada; única cuenta de costo de los artículos (consulta del 3 dic: los tres consultores)."),
    "50001": (COGS, "OtherCostsOfServiceCos", None, ""),
    "50002": (COGS, "ShippingFreightDeliveryCos", "Costo de Envío Mensajería", ""),
    "50003": (OCA, "OtherCurrentAssets", "Puente Compras Internacionales", "Cuenta puente: va al balance para que un saldo pendiente no se cierre contra utilidades (consulta del 3 dic)."),
    "50005": (COGS, "ShippingFreightDeliveryCos", "Costo de Envío", ""),
    "50005.1": (COGS, "ShippingFreightDeliveryCos", None, "Número con punto: comprobar en sandbox que QBO lo acepta (máx. 7 caracteres)."),
    "50006": (COGS, "ShippingFreightDeliveryCos", "Costo Envíos al Interior", ""),
    "50007": (COGS, "ShippingFreightDeliveryCos", "Servientrega - Envío", ""),
    "50010": (COGS, "SuppliesMaterialsCogs", "Compra (Amazon)", ""),
    "50015": (COGS, "OtherCostsOfServiceCos", "Otros Costos", ""),
    "50016": (COGS, "OtherCostsOfServiceCos", "Impuesto de Introducción", ""),
    "50020": (COGS, "OtherCostsOfServiceCos", None, ""),
    "50025": (COGS, "OtherCostsOfServiceCos", "Tasa Aduanera", ""),
    "50100": (COGS, "SuppliesMaterialsCogs", None, ""),
    "50500": (COGS, "ShippingFreightDeliveryCos", "Flete (costo)", "Nombre repetido con 57500; QBO exige nombres únicos."),
    "57500": (EXP, "ShippingFreightDelivery", "Flete (gasto)", "Nombre repetido con 50500."),
    "60000": (EXP, "PayrollExpenses", "Salarios", "Hay asientos con fecha futura (hasta 30 dic 2026)."),
    "60050": (EXP, "PayrollExpenses", "Vacaciones", ""),
    "60100": (EXP, "PayrollExpenses", "XIII Mes", ""),
    "60150": (EXP, "PayrollExpenses", "Seguro Social Patronal", ""),
    "60160": (EXP, "PayrollExpenses", "Seguro Educativo Patronal", ""),
    "60161": (EXP, "PayrollExpenses", None, ""),
    "60162": (EXP, "PayrollExpenses", "Seguro Educativo - Empleados", ""),
    "60170": (EXP, "PayrollExpenses", "Riesgos Profesionales", ""),
    "60175": (EXP, "CostOfLabor", None, ""),
    "60176": (EXP, "CostOfLabor", None, ""),
    "60177": (EXP, "TaxesPaid", None, ""),
    "60200": (EXP, "OfficeGeneralAdministrativeExpenses", "Aplicaciones", ""),
    "60500": (EXP, "OfficeGeneralAdministrativeExpenses", None, ""),
    "62000": (EXP, "BankCharges", "Cargos Bancarios", ""),
    "62010": (EXP, "BankCharges", "Cargos Financieros", ""),
    "62011": (EXP, "BankCharges", None, ""),
    "62012": (EXP, "BankCharges", None, ""),
    "62015": (OEXP, "PenaltiesSettlements", "Multas", ""),
    "62500": (EXP, "OtherBusinessExpenses", "Faltante / Sobrante (gasto)", "Distinguir de 23400 (consulta del 3 dic)."),
    "63000": (EXP, "CharitableContributions", None, ""),
    "63450": (EXP, "CommissionsAndFees", None, ""),
    "63500": (EXP, "CommissionsAndFees", "Comisiones", ""),
    "63501": (EXP, "CommissionsAndFees", "Comisión TILOPAY", ""),
    "64000": (OEXP, "Depreciation", "Depreciación", ""),
    "64100": (EXP, "BadDebts", "Cuentas Malas", ""),
    "64500": (EXP, "DuesSubscriptions", "Cuotas y Suscripciones", ""),
    "65000": (EXP, "OtherBusinessExpenses", "Atenciones a Empleados", ""),
    "65500": (EXP, "Insurance", "Seguros", ""),
    "65501": (EXP, "Insurance", None, ""),
    "65510": (EXP, "Insurance", "Seguro de Automóvil", ""),
    "66000": (EXP, "TaxesPaid", "Impuestos", ""),
    "66050": (EXP, "TaxesPaid", None, ""),
    "66060": (EXP, "TaxesPaid", "Tasa Única", ""),
    "66070": (EXP, "TaxesPaid", "Impuesto sobre la Renta Estimada", ""),
    "66080": (EXP, "TaxesPaid", "Impuesto Municipal", ""),
    "66500": (EXP, "InterestPaid", "Intereses Pagados", ""),
    "68500": (EXP, "LegalProfessionalFees", "Servicios Profesionales", ""),
    "68501": (EXP, "LegalProfessionalFees", "Servicio Profesional Extranjero", ""),
    "68510": (EXP, "LegalProfessionalFees", None, ""),
    "68511": (EXP, "LegalProfessionalFees", "Servicios Contables", ""),
    "70000": (EXP, "RepairMaintenance", "Mantenimiento", ""),
    "70001": (EXP, "RepairMaintenance", "Instalaciones de Cómputo", ""),
    "70002": (EXP, "OfficeGeneralAdministrativeExpenses", "Software", ""),
    "70010": (EXP, "RentOrLeaseOfBuildings", "Alquiler de Oficina", ""),
    "70100": (EXP, "Auto", "Mantenimiento de Automóvil", ""),
    "70105": (EXP, "Auto", None, ""),
    "70500": (EXP, "Entertainment", None, ""),
    "71000": (EXP, "OfficeGeneralAdministrativeExpenses", "Materiales de Oficina",
              "OfficeExpenses no es válido en la edición US (sandbox, 4 dic)."),
    "71100": (EXP, "AdvertisingPromotional", "Publicidad Facebook", ""),
    "71101": (EXP, "AdvertisingPromotional", "Sitio de Internet", ""),
    "71102": (EXP, "AdvertisingPromotional", "Publicidad Google", ""),
    "71500": (EXP, "TaxesPaid", "Otros Impuestos", ""),
    "71600": (EXP, "TaxesPaid", None, ""),
    "72000": (EXP, "DuesSubscriptions", "Suscripciones", ""),
    "73500": (EXP, "OtherBusinessExpenses", "Varios", ""),
    "74000": (EXP, "RentOrLeaseOfBuildings", "Arrendamiento", ""),
    "74100": (EXP, "RentOrLeaseOfBuildings", None, ""),
    "74500": (EXP, "RepairMaintenance", None, ""),
    "75000": (EXP, "PayrollExpenses", "Salarios (antigua)", "Nombre repetido con 60000."),
    "75500": (EXP, "OtherBusinessExpenses", None, ""),
    "75550": (EXP, "Utilities", "Agua", ""),
    "75600": (EXP, "Utilities", "Electricidad", ""),
    "76000": (EXP, "Utilities", "Teléfono", ""),
    "76100": (EXP, "Utilities", None, ""),
    "76200": (EXP, "OtherBusinessExpenses", "Seguridad", ""),
    "76500": (EXP, "Travel", None, ""),
    "76600": (EXP, "Auto", "Reparación de Automóvil", ""),
    "77500": (EXP, "Auto", "Combustible", ""),
    "77510": (EXP, "ShippingFreightDelivery", "Transporte y Mensajería", ""),
    "89000": (OEXP, "OtherMiscellaneousExpense", None, ""),
    "90000": (OEXP, "OtherMiscellaneousExpense", "Ganancia / Pérdida en Venta de Activos", ""),
    "99999": (OCA, "OtherCurrentAssets", "Cuenta Puente", "Cuenta puente: va al balance (consulta del 3 dic); saldo en cero."),
    "IVANC": (OCL, "LoanPayable", "Cuentas por Pagar (sin uso)", "Nombre repetido con 20000; sin movimiento."),
}

# Cuentas que ya trae QBO: se renombran, no se crean.
SISTEMA = {"10200", "11000", "12000", "20000", "39004", "39005", "50000"}

# Cuentas que no existen en Sage y se añaden en QBO (consulta del 2026-12-03).
NUEVAS = {
    "10200": (OCA, "UndepositedFunds", "Fondos por Depositar", "Cuenta de sistema de QBO (Undeposited Funds), renombrada y numerada."),
    "13100": (OCA, "OtherCurrentAssets", "ITBMS en Compras (crédito fiscal)", "La edición de EE. UU. no calcula ITBMS en compras: se registra como línea aparte en cada factura de proveedor y se cruza al liquidar."),
    # Ensayo del 18 dic 2026: diferencias entre el mayor de Sage y sus auxiliares (antigüedad, valoración) y el
    # descuadre del propio balance de Sage (7,979.44 al 30 nov). Visibles para que el contador las depure en 2027.
    "11900": (OCA, "OtherCurrentAssets", "Ajuste Migración CxC", "Mayor 11000 menos facturas abiertas cargadas."),
    "12900": (OCA, "OtherCurrentAssets", "Ajuste Migración Inventario", "Mayor 12000 menos valoración cargada."),
    "20900": (OCL, "OtherCurrentLiabilities", "Ajuste Migración CxP", "Mayor 20000 menos facturas de proveedor cargadas."),
    "39900": (EQ, "AccumulatedAdjustment", "Descuadre Balance Sage", "Débitos y créditos del balance de Sage no cuadran."),
}

# Las 90 cuentas de Sage en uso (decisión de Isaac del 2026-12-02), según la copia de Sage
# del 2026-07-23, más 12 con saldo en el balance al 30 nov 2026 (ensayo del 18 dic). Al corte se recalcula con la extracción fresca. qbo/crear_cuentas.py carga
# desde aquí (más NUEVAS), porque el CSV no va al repo (.gitignore excluye *.csv).
# main() comprueba que coincide con la actividad.
# QBO exige que las cuentas de depreciación acumulada sean subcuentas de un activo fijo
# (error 6000 en el sandbox, 4 dic). Cuenta -> cuenta padre.
PADRES = {"17000": "15000", "17100": "15100", "17200": "15200"}

EN_USO = frozenset("""
10000 10100 10300 10400 10450 10455 11000 11100 11101 11500 12000 15000 15100 15110 15120
15200 15202 17000 17100 17200 19000 20000 20005 23100 23110 23111 23112 23113 23114 23200
13000 14000 14701 20016 23000 50015 57500 60162 62010 70001 75000 76600
23300 23400 39002 39004 39005 39006 40000 40100 40101 40102 40800 41000 50000 50002 50003
50005 50007 50500 60000 60050 60100 60150 60160 60170 60200 62000 62015 62500 63500 63501
64000 64100 64500 65000 65500 65510 66000 66080 66500 68500 68511 70000 70002 70010 70100
71000 71100 71101 71102 71500 72000 73500 74000 75550 75600 76000 76200 77500 77510 99999
""".split())


def cuentas_en_uso():
    """Filas a cargar en QBO, sin datos de Sage: número, nombre, tipo, subtipo y acción."""
    filas = []
    for cid in sorted(EN_USO | set(NUEVAS)):
        qt, qs, qn, _ = M.get(cid) or NUEVAS[cid]
        if qn is None:
            raise ValueError(f"{cid}: falta el nombre QBO explícito en M")
        filas.append({"qbo_numero": cid, "qbo_nombre": qn, "qbo_account_type": qt,
                      "qbo_account_subtype": qs, "qbo_padre": PADRES.get(cid),
                      "accion": "usar la de QBO" if cid in SISTEMA else "crear"})
    numeros = [f["qbo_numero"] for f in filas]
    for hija, padre in PADRES.items():
        assert numeros.index(padre) < numeros.index(hija), (hija, padre)
    return filas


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
    calculadas = {r[0] for r in rows if accion(r[0], r[1], int(r[4]), r[5] == "1") != "no crear"}
    assert calculadas == EN_USO, sorted(calculadas ^ EN_USO)


if __name__ == "__main__":
    main(sys.argv[1])
