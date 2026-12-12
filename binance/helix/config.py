"""Rutas y variables de entorno. Ningún secreto vive en el código ni en el repo."""
from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]            # carpeta binance/


def load_dotenv(path: Path | None = None) -> None:
    """Carga binance/.env (ignorado por git) sin pisar variables ya definidas.

    Con HELIX_NO_DOTENV=1 no se lee el archivo por defecto (lo usan los tests, para no tocar claves reales).
    """
    if path is None and os.environ.get("HELIX_NO_DOTENV") == "1":
        return
    p = path or (ROOT / ".env")
    if not p.exists():
        return
    for line in p.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k, v = k.strip(), v.strip().strip('"').strip("'")
        if k and k not in os.environ:
            os.environ[k] = v


load_dotenv()                                         # antes de leer las rutas: HELIX_DATA_DIR y HELIX_STATE_DIR pueden venir del .env
DATA_DIR = Path(os.environ.get("HELIX_DATA_DIR", ROOT / "data"))
STATE_DIR = Path(os.environ.get("HELIX_STATE_DIR", ROOT / "state"))
RESULTS_DIR = ROOT / "research"                       # protocolo y resultados: chico, va al repo

HOUR_MS = 3_600_000
DAY_MS = 86_400_000


def env(name: str, default: str = "") -> str:
    return os.environ.get(name, default)
