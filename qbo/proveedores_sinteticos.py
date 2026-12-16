#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""proveedores_sinteticos.py · 12 proveedores inventados (PRUEBA-MIG) para ensayar qbo/proveedores.py en el
sandbox sin datos reales. Uno repite el nombre de un cliente sintético (prueba el nombre alterno).
Escribe ~/.qsp-qbo/proveedores/sinteticos.csv (600), copia ficticia 2000-01-01."""
import csv, os, pathlib
d = pathlib.Path.home() / ".qsp-qbo" / "proveedores"; d.mkdir(parents=True, exist_ok=True); os.chmod(d, 0o700)
cols = ("sage_id,nombre,inactivo,contacto,correo,telefono,telefono2,fax,web,nuestra_cuenta,ruc,dv,linea1,linea2,"
        "ciudad,provincia,codigo_postal,pais,plazo_dias,saldo_copia,ultima_factura,en_copia_completa,copia_completa_de").split(",")
casos = [
 ("Ferretería Ñandú, S.A.", "ventas@nandu-prueba.pa", "6000-0101", "", "www.nandu-prueba.pa", "QSS-001", "155600001-2-2020", "45", "Vía España"),
 ("Importadora O'Neil", "", "6000-0102", "6000-0103", "", "", "", "", ""),
 ("Fábrica & Compañía", "a@prueba.pa; malo@", "", "", "https://fabrica.prueba.pa", "", "8-NT-1-1", "", "Calle 2"),
 ("Proveedor Sin Nada", "", "", "", "", "", "00-00-00", "", ""),
]
with open(d / "sinteticos.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh); w.writerow(cols)
    for i in range(12):
        n, c, t, fax, web, cta, ruc, dv, l1 = casos[i % len(casos)]
        n = n if i < len(casos) else f"{n} {i}"
        w.writerow([f"PRUEBA-MIG-P{i:03d}", f"PRUEBA-MIG {n}", "0", "", c, t, "", fax, web, cta, ruc, dv, l1, "",
                    "Panamá" if l1 else "", "", "", "Panamá" if l1 else "", "30", "0", "2026-11-01", "true", "2000-01-01"])
os.chmod(d / "sinteticos.csv", 0o600)
print("ok", d / "sinteticos.csv")
