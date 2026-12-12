"""Rutas y variables de entorno. Ningún secreto vive en el código ni en el repo."""
from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]            # carpeta binance/
DATA_DIR = Path(os.environ.get("HELIX_DATA_DIR", ROOT / "data"))
STATE_DIR = Path(os.environ.get("HELIX_STATE_DIR", ROOT / "state"))
RESULTS_DIR = ROOT / "research"                       # protocolo y resultados: chico, va al repo

HOUR_MS = 3_600_000
DAY_MS = 86_400_000


def load_dotenv(path: Path | None = None) -> None:
    """Carga binance/.env (ignorado por git) sin pisar variables ya definidas."""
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


def env(name: str, default: str = "") -> str:
    return os.environ.get(name, default)
