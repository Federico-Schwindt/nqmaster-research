"""Ajustes del panel: valores por defecto y validación. Lo que el supervisor puede cambiar está en LLM_WRITABLE (nada)."""
from __future__ import annotations

from typing import Any

DEFAULTS = {
    "llm_backend": "off",            # off | claude_code (suscripción de Claude Code en esta PC) | api (ANTHROPIC_API_KEY)
    "llm_model": "",                 # vacío = el modelo por defecto del motor
    "llm_daily_budget_usd": 1.0,     # solo con el motor api
    "llm_every_hours": 0,            # 0 = solo a mano; si no, una revisión cada tantas horas mientras el panel está abierto
    "llm_can_pause": False,          # permiso para que el supervisor cree el archivo de pausa (nunca lo borra)
    "bankroll_start": 1000.0,        # caja inicial para evals
    "seat": "",                      # configuración de campaña que se muestra (vacío = la elegida por el experimento vigente)
    "stale_minutes": 15,             # sin telemetría por más de esto con el mercado abierto = aviso
    "pause_file": "pause_trading.txt",
}
LIMITS = {"llm_daily_budget_usd": (0.0, 50.0), "llm_every_hours": (0, 24), "bankroll_start": (0.0, 1_000_000.0), "stale_minutes": (6, 240)}
ENUMS = {"llm_backend": ("off", "claude_code", "api")}
BOOLS = ("llm_can_pause",)
LLM_WRITABLE: tuple[str, ...] = ()   # el supervisor no cambia ajustes: su única acción es crear el archivo de pausa


class SettingError(ValueError):
    pass


def pause_name_error(name: str) -> str | None:
    """Por qué `name` no sirve como archivo de pausa, o None si sirve.

    El panel crea y BORRA ese archivo dentro de la carpeta de NinjaTrader: el nombre no puede apuntar a otra cosa. Tiene que ser un .txt
    suelto y no puede ser uno de los archivos de estado de NQMaster (nqmaster_prop_*, nqmaster_edge_*), que también son .txt."""
    s = str(name or "").strip()
    if not s or any(c in s for c in '/\\:*?"<>|') or s.startswith("."):
        return "pause_file es un nombre de archivo simple, sin carpetas (el mismo que el parámetro PauseFile de NQMaster)"
    if not s.lower().endswith(".txt") or len(s) > 80:
        return "pause_file tiene que terminar en .txt (como pause_trading.txt)"
    if s.lower().startswith("nqmaster_"):
        return "pause_file no puede ser un archivo de estado de NQMaster (nqmaster_...)"
    return None


def validate(key: str, value: Any) -> Any:
    if key not in DEFAULTS:
        raise SettingError(f"ajuste desconocido: {key}")
    if key in BOOLS:
        if not isinstance(value, bool):
            raise SettingError(f"{key} tiene que ser verdadero o falso")
        return value
    if key in ENUMS:
        if value not in ENUMS[key]:
            raise SettingError(f"{key} tiene que ser uno de: {', '.join(ENUMS[key])}")
        return value
    if key in LIMITS:
        lo, hi = LIMITS[key]
        try:
            v = float(value)
        except (TypeError, ValueError):
            raise SettingError(f"{key} tiene que ser un número") from None
        if v != v or not lo <= v <= hi:
            raise SettingError(f"{key} tiene que estar entre {lo:g} y {hi:g}")
        return int(v) if isinstance(DEFAULTS[key], int) else v
    if key == "pause_file":
        s = str(value).strip()
        bad = pause_name_error(s)
        if bad:
            raise SettingError(bad)
        return s
    if key == "llm_model":
        s = str(value).strip()
        if len(s) > 80 or any(not (c.isascii() and (c.isalnum() or c in "._-[]:")) for c in s):
            raise SettingError("llm_model es un identificador de modelo (letras, números, punto, guion), o vacío para el modelo por defecto")
        return s
    return str(value)[:200]


def load(store) -> dict:
    s = dict(DEFAULTS)
    s.update({k: v for k, v in store.all_settings().items() if k in DEFAULTS})
    if pause_name_error(s["pause_file"]):        # un nombre guardado por una versión anterior que hoy no pasa la validación: vuelve el de fábrica
        s["pause_file"] = DEFAULTS["pause_file"]
    return s


def apply(store, key: str, value: Any, actor: str = "human") -> Any:
    if actor != "human" and key not in LLM_WRITABLE:
        raise SettingError(f"{actor} no puede cambiar {key}")
    v = validate(key, value)
    store.set(key, v, by=actor)
    store.decision(actor, "ajuste", {key: v}, "", True)
    return v
