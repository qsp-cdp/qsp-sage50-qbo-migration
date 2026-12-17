#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""clientes_sinteticos.py · 30 clientes inventados (casos difíciles) para ensayar qbo/clientes.py en el
sandbox sin datos personales (copia ficticia 2000-01-01: usar --copia-esperada 2000-01-01). Escribe ~/.qsp-qbo/clientes/sinteticos.csv (600). Todo lleva PRUEBA-MIG."""
import csv, os, pathlib
d = pathlib.Path.home() / ".qsp-qbo" / "clientes"; d.mkdir(parents=True, exist_ok=True); os.chmod(d, 0o700)
cols = "sage_id,nombre,inactivo,correo,telefono,telefono2,ruc,dv,tipo,linea1,linea2,ciudad,provincia,codigo_postal,pais,plazo_dias,nivel_precio,saldo_julio,ultima_factura,en_copia_completa,por_factura_2026,por_saldo,por_institucional,copia_completa_de".split(",")
casos = [
 ("Ferretería Ñandú, S.A.", "compras@nandu-prueba.pa", "6000-0001", "", "155600001-2-2020", "45", "J", "Vía España, Edificio Ñ", "Local 3", "Panamá", "", "8-8-7"),
 ("José O'Brien", "jose.prueba@example.com", "", "", "8-123-456", "", "F", "Calle 50", "", "Panamá", "", ""),
 ("Ministerio de Prueba & Afines", "facturas@prueba.gob.pa", "500-0000", "", "8-NT-1-12345", "12", "G", "Avenida Perú", "", "Panamá", "Panamá", "8-8-1"),
 ("Cliente Sin Contacto", "", "", "", "00-00-00", "", "N", "", "", "", "", ""),
 ("Correos Varios S.A.", "a@prueba.pa; b@prueba.pa, malo@", "6000-0002", "6000-0003", "155600002-2-2021", "7", "J", "Calle 1", "", "Colón", "", ""),
 ("DUPLICADO PRUEBA", "dup1@prueba.pa", "", "", "", "", "F", "", "", "", "", ""),
 ("duplicado  prueba", "dup2@prueba.pa", "", "", "", "", "F", "", "", "", "", ""),
 ("Nombre Muy Largo " + "X" * 95, "largo@prueba.pa", "", "", "155600003-2-2022", "1", "J", "Calle 2", "", "David", "Chiriquí", "4-1-1"),
 ("Extranjero Ltd.", "foreign@example.com", "+1 305 555 0100", "", "PASSPORT123", "", "E", "1 Main St", "", "Miami", "FL", "33101"),
 ("RUC Parecido a Tarjeta S.A.", "tarjeta@prueba.pa", "6000-0006", "", "4111111-1-111114", "33", "J", "Calle 4", "", "Panamá", "", ""),
 ("Solo Linea Dos S.A.", "linea2@prueba.pa", "6000-0007", "", "", "", "J", "", "Local 9, Calle 7", "", "", ""),
 ("Teléfono Largo Corp", "", "6000-0004 ext 1234 / 6000-0005 ext 99", "", "155600004-2-2023", "33", "J", "Calle 3", "", "Panamá", "", ""),
]
with open(d / "sinteticos.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh); w.writerow(cols)
    for i in range(30):
        n, c, t, t2, ruc, dv, tipo, l1, l2, ci, pr, cp = casos[i % len(casos)]
        if i >= len(casos):
            n = f"{n} {i}" if not n.lower().startswith("duplicado") else n
        w.writerow([f"PRUEBA-MIG-{i:03d}", f"PRUEBA-MIG {n}", "0", c, t, t2, ruc, dv, tipo, l1, l2, ci, pr, cp, "Panamá", "30", "1", "0", "2026-12-01", "true", "true", "false", "false", "2000-01-01"])
os.chmod(d / "sinteticos.csv", 0o600)
print("ok", d / "sinteticos.csv")
