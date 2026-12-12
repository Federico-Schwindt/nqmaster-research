"""Rutas y opciones del panel. Todo se puede cambiar con variables de entorno o con `state/config.json` (lo escribe el instalador)."""
from __future__ import annotations

import json
import os
from pathlib import Path

PKG = Path(__file__).resolve().parent
REPO = PKG.parent
DATA = PKG / "data"
STATIC = PKG / "static"


def state_dir() -> Path:
    v = os.environ.get("NQPANEL_STATE_DIR")
    return Path(v) if v else PKG / "state"


def _file_cfg() -> dict:
    try:
        return json.loads((state_dir() / "config.json").read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}


def nt_dir() -> Path:
    """Carpeta de datos de NinjaTrader 8 (Core.Globals.UserDataDir): por defecto Documentos\\NinjaTrader 8."""
    v = os.environ.get("NQPANEL_NT_DIR") or _file_cfg().get("nt_dir")
    if v:
        return Path(v)
    home = Path.home()
    for cand in (home / "Documents" / "NinjaTrader 8", home / "OneDrive" / "Documents" / "NinjaTrader 8",
                 home / "OneDrive" / "Documentos" / "NinjaTrader 8", home / "Documentos" / "NinjaTrader 8"):
        if cand.is_dir():
            return cand
    return home / "Documents" / "NinjaTrader 8"


def host() -> str:
    return os.environ.get("NQPANEL_HOST") or str(_file_cfg().get("host") or "127.0.0.1")


def port() -> int:
    return int(os.environ.get("NQPANEL_PORT") or _file_cfg().get("port") or 8765)


PAUSE_FILE = "pause_trading.txt"          # el valor por defecto del parámetro PauseFile de NQMaster
LOCAL_HOSTS = ("127.0.0.1", "localhost", "::1")


def cfg_summary() -> tuple[str, int]:
    h = host()
    return ("localhost" if h in ("0.0.0.0", "") else h), port()
