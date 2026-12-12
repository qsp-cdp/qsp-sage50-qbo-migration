# Auditoría del PR #23: escribir en la empresa real con `limpiar_empresa.py`

Auditor: Astra (gpt-6.2-astra, herramienta `openai-auditor` desde la PC Gerencia), 11 dic 2026.
Material: diff, script, prueba simulada y su salida (copias en
`G:\Mi unidad\Claude\Inventario\consulta-limpieza-qbo\auditoria-pr23\`).

| Ronda | Dictamen | Lo principal que pidió |
|---|---|---|
| 1 | NO APTO | huella de todo el plan; comprobar todo antes del primer POST; revertir sin pisar cambios ajenos; diario por escritura con fsync |
| 2 | NO APTO | revertir guiado por el plan; reanudar una reversión cortada; manifiesto de todos los registros (cambios fuera del plan, como la 347) |
| 3 | NO APTO | diario que no se rompa con U+2028 en un nombre; no quitar « (deleted)» de nombres activos |
| 4 | APTO CON CAMBIOS | verificar contra el plan; comprobar la primera escritura de cuenta antes de desactivar; revisión vigente de lo no consultable |
| 5 | APTO CON CAMBIOS | reversión que no vacía el número Z; revisión solo de lo que hoy falla |

Todo lo pedido quedó aplicado; `python3 qbo/prueba_limpiar_simulada.py` cubre cada punto
(39 comprobaciones). Condiciones de Astra que siguen en pie: repetir el ciclo en el sandbox con
esta versión (aplicar, verificar, revertir y comparar por Id; con otra siembra, aplicar y reusar)
antes de la real; en la real, ventana sin otros usuarios; el «envíalo» de Isaac identifica la huella,
los 983 clientes, las 154 cuentas y que 347, 315 y 346 quedan fuera.
