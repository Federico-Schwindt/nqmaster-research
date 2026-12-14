"""Ajustes y bitácora de auditoría de las herramientas que operan (`acciones.py`).

Los topes viven en ~/.ntmcp/config.json (o en la carpeta de NTMCP_HOME). Los edita Federico a mano: ninguna herramienta
del servidor escribe ese archivo, así que Claude no puede ampliar sus propios permisos.
"""
from __future__ import annotations

import fnmatch
import json
import os
from datetime import datetime
from pathlib import Path

DEFAULTS = {
    "ordenes_habilitadas": True,          # interruptor general de las órdenes nuevas (cerrar y aplanar siempre funcionan)
    "cuentas_permitidas": ["Sim*"],       # patrones de nombre de cuenta (Account.Name). Para cuentas reales, agregá su nombre o "*"
    "instrumentos_permitidos": ["MNQ", "NQ", "MES", "ES", "MYM", "YM", "M2K", "RTY", "MGC", "GC"],
    "max_contratos_por_orden": 2,
    "max_posicion_por_cuenta": 4,         # contratos abiertos por cuenta y familia (MNQ y NQ son la misma familia)
    "max_ordenes_por_dia": 30,            # freno contra un bucle de reintentos
    "bloquear_coberturas": True,          # Lucid y MFFU prohíben posiciones opuestas entre cuentas propias
    "permitir_otros_instrumentos_con_nqmaster": False,
    "espera_consumo_s": 5.0,              # cuánto esperar a que NinjaTrader tome el archivo de la carpeta incoming
    "espera_estado_s": 10.0,              # cuánto esperar el estado de una orden en la carpeta outgoing
}
CONFIG_NAME = "config.json"
AUDIT_NAME = "auditoria.jsonl"


def home() -> Path:
    v = os.environ.get("NTMCP_HOME")
    return Path(v) if v else Path.home() / ".ntmcp"


def cargar() -> dict:
    cfg = dict(DEFAULTS)
    p = home() / CONFIG_NAME
    try:
        data = json.loads(p.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        data = {}
    for k, v in (data.items() if isinstance(data, dict) else ()):
        d = DEFAULTS.get(k)
        if isinstance(d, bool):
            ok = isinstance(v, bool)
        elif isinstance(d, float):
            ok = isinstance(v, (int, float)) and not isinstance(v, bool) and v > 0
        elif isinstance(d, int):
            ok = isinstance(v, int) and not isinstance(v, bool) and v > 0
        elif isinstance(d, list):
            ok = isinstance(v, list) and all(isinstance(x, str) for x in v)
        else:
            ok = False
        if ok:
            cfg[k] = float(v) if isinstance(d, float) else v
    cfg["_archivo"] = str(p)
    cfg["_existe"] = p.is_file()
    return cfg


def crear_config_si_falta() -> Path:
    """Solo para el instalador (python -m ntmcp --crear-config): deja el archivo de topes con los valores por defecto si no existe.
    No es una herramienta del servidor."""
    p = home() / CONFIG_NAME
    if not p.exists():
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(DEFAULTS, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return p


def cuenta_permitida(cfg: dict, cuenta: str) -> bool:
    return any(fnmatch.fnmatchcase(cuenta.lower(), str(pat).lower()) for pat in cfg["cuentas_permitidas"])


def auditar(evento: dict) -> None:
    """Agrega una línea a la bitácora de auditoría. Si no se puede escribir, la acción igual se informa al usuario."""
    try:
        h = home()
        h.mkdir(parents=True, exist_ok=True)
        row = {"t": datetime.now().isoformat(timespec="seconds"), **evento}
        with (h / AUDIT_NAME).open("a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False, default=str) + "\n")
    except OSError:
        pass


def leer_auditoria(limite: int = 50) -> list[dict]:
    p = home() / AUDIT_NAME
    try:
        lines = p.read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    out = []
    for ln in lines[-max(1, int(limite)) * 4:]:
        try:
            out.append(json.loads(ln))
        except ValueError:
            continue
    return out[-int(limite):]


def ordenes_de_hoy() -> int:
    hoy = datetime.now().strftime("%Y-%m-%d")
    return sum(1 for r in leer_auditoria(100000) if r.get("tipo") == "orden" and r.get("enviada") and str(r.get("t", "")).startswith(hoy))


def mis_ids() -> set[str]:
    return {i for r in leer_auditoria(100000) for i in (r.get("ids") or [])}
