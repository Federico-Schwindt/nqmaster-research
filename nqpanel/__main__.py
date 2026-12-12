"""Línea de comandos del panel.

    python -m nqpanel               arranca el panel (http://127.0.0.1:8765)
    python -m nqpanel open          arranca el panel y abre el navegador ya con el token (lo que usa el acceso directo)
    python -m nqpanel ingest        una pasada de lectura de la carpeta de NinjaTrader y sale (para probar la instalación)
    python -m nqpanel token         muestra el enlace de entrada con el token
    python -m nqpanel verificar     revisa la telemetría que escribió la estrategia, punto por punto (primera sesión en Sim); no cambia nada
    python -m nqpanel demo          arranca el panel con datos de DEMOSTRACIÓN (carpeta falsa, base aparte, puerto 8766); con --abrir abre el navegador
"""
from __future__ import annotations

import os
import sys


def main(argv: list[str]) -> int:
    for stream in (sys.stdout, sys.stderr):          # una consola de Windows con otra página de códigos no tiene que tumbar el arranque
        try:
            stream.reconfigure(errors="replace")
        except (AttributeError, ValueError):
            pass
    cmd = argv[0] if argv else "run"
    if cmd in ("-h", "--help", "help"):
        print(__doc__)
        return 0
    if cmd == "demo":
        from . import demo
        nt = demo.generate()
        os.environ["NQPANEL_STATE_DIR"] = str(demo.DEMO_DIR)
        os.environ["NQPANEL_NT_DIR"] = str(nt)
        os.environ.setdefault("NQPANEL_PORT", "8766")       # otro puerto: la demo puede estar abierta junto al panel real
        from .app import main as serve
        from .ingest import scan
        from .store import Store
        store = Store()
        demo.seed_store(store)
        scan(store, nt)
        print("[nqpanel] MODO DEMO: datos simulados, ningún número es un resultado.", flush=True)
        return serve(store, open_browser="--abrir" in argv)
    if cmd in ("verificar", "verify"):
        from .verify import main as verify_main
        return verify_main(argv[1:])
    from .config import cfg_summary
    from .store import Store
    if cmd == "ingest":
        from .config import nt_dir
        from .ingest import scan
        st = scan(Store(), nt_dir())
        print(f"carpeta: {st['nt_dir']}  ({'existe' if st['ok'] else 'NO EXISTE'})")
        print(f"archivos leídos: {st['files']} · eventos: {st['events']} · operaciones: {st['trades']} · fotos de estado: {st['state']} · líneas ilegibles: {st['bad']}")
        return 0 if st["ok"] else 1
    if cmd == "token":
        from .app import resolve_token
        tok, _ = resolve_token(Store())
        h, p = cfg_summary()
        print(f"http://{h}:{p}/#token={tok}")
        return 0
    if cmd in ("run", "open"):
        from .app import main as serve
        return serve(open_browser=cmd == "open")
    print(f"comando desconocido: {cmd}\n{__doc__}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
