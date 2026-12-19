"""sin_traza · Corre un script de qbo/ y, si falla con una excepción no prevista, imprime solo el tipo y la
línea, nunca el mensaje (un ValueError o un KeyError pueden llevar dentro un valor de cliente o un token).
Lo usan qbo-mig-run y vacio.sh (pedido de Gemini, 17 dic 2026). Uso: python3 qbo/sin_traza.py SCRIPT [ARGS]"""
import os
import runpy
import sys
import traceback

if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("uso: sin_traza.py SCRIPT [ARGUMENTOS]")
    script = os.path.abspath(sys.argv[1])
    sys.argv = [script] + sys.argv[2:]
    sys.path.insert(0, os.path.dirname(script))
    try:
        runpy.run_path(script, run_name="__main__")
    except SystemExit:
        raise
    except KeyboardInterrupt:
        sys.exit(130)
    except BaseException as e:  # noqa: BLE001 · a propósito: ningún mensaje sale
        marcos = traceback.extract_tb(e.__traceback__)
        donde = f"{os.path.basename(marcos[-1].filename)}:{marcos[-1].lineno}" if marcos else "?"
        print(f"Error inesperado {type(e).__name__} en {donde} (mensaje omitido: puede llevar datos).",
              file=sys.stderr)
        sys.exit(1)
