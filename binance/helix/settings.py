"""Ajustes editables desde el panel, con topes duros que ni el panel ni el LLM pueden pasar.

Tres niveles:
  HARD      constantes del código. Cambiarlas exige editar este archivo y reiniciar.
  ajustes   valores en SQLite, editables por el humano desde el panel dentro de HARD.
  LLM       el supervisor solo puede REDUCIR riesgo: mueve su propia escala `llm_risk_scale`
            entre 0 y 1 (multiplica a la del humano, nunca la supera), puede pausar y escribir
            notas. No puede levantar una pausa, cambiar de modo ni tocar ningún otro ajuste.
"""
from __future__ import annotations

from typing import Any

HARD = {
    "max_gross_leverage": 3.0,        # apalancamiento bruto máximo absoluto
    "max_weight_per_asset": 0.35,
    "max_target_vol": 0.40,
    "min_daily_loss_limit": 0.01,     # el límite diario no se puede apagar: entre 1 % y 15 %
    "max_daily_loss_limit": 0.15,
    "max_drawdown_kill": 0.50,
    "max_universe": 60,
}

DEFAULTS: dict[str, Any] = {
    "mode": "paper",                  # paper | testnet | live  (live exige HELIX_ALLOW_LIVE=1 en el entorno)
    "capital_base": 10000.0,          # capital de referencia en USDT para el modo papel
    "paused": False,                  # sin nuevas órdenes (las posiciones quedan)
    "kill": False,                    # interruptor: cierra todo y no opera hasta que un humano lo levante
    "risk_scale": 1.0,                # multiplicador global 0..1, del humano
    "llm_risk_scale": 1.0,            # multiplicador 0..1 del supervisor; riesgo efectivo = risk_scale × llm_risk_scale
    "target_vol": 0.20,
    "gross_leverage_cap": 2.0,
    "weight_cap": 0.25,
    "universe_size": 20,
    "rebalance_hour_utc": 0,
    "no_trade_band": 0.01,            # no opera diferencias de peso menores a 1 % del capital
    "daily_loss_limit": 0.04,         # pérdida diaria que pausa hasta el día siguiente
    "drawdown_kill": 0.25,            # caída desde el máximo que activa el interruptor
    "position_stop": 1.0,             # cierra una posición que va 100 % en contra desde el rebalanceo (0 = apagado; anexo G)
    "require_validated": True,        # solo operan mangas con veredicto ACEPTADA en la investigación
    "sleeves": {},                    # {id: {"enabled": bool, "alloc": float}} lo llena la investigación
    "llm_backend": "off",             # off | claude_code (suscripción) | api (ANTHROPIC_API_KEY)
    "llm_model": "",                  # vacío = el de por defecto del backend
    "llm_every_hours": 6,
    "llm_can_reduce_risk": True,
    "llm_can_pause": True,
    "llm_daily_budget_usd": 2.0,      # solo backend api
    "ml_retrain_days": 30,
}

LIMITS = {  # (mínimo, máximo) de lo que acepta el panel
    "capital_base": (100.0, 1e9),
    "risk_scale": (0.0, 1.0),
    "llm_risk_scale": (0.0, 1.0),
    "target_vol": (0.02, HARD["max_target_vol"]),
    "gross_leverage_cap": (0.1, HARD["max_gross_leverage"]),
    "weight_cap": (0.02, HARD["max_weight_per_asset"]),
    "universe_size": (5, HARD["max_universe"]),
    "rebalance_hour_utc": (0, 23),
    "no_trade_band": (0.0, 0.10),
    "daily_loss_limit": (HARD["min_daily_loss_limit"], HARD["max_daily_loss_limit"]),
    "drawdown_kill": (0.05, HARD["max_drawdown_kill"]),
    "position_stop": (0.0, 5.0),
    "llm_every_hours": (1, 168),
    "llm_daily_budget_usd": (0.0, 100.0),
    "ml_retrain_days": (7, 180),
}
ENUMS = {"mode": ("paper", "testnet", "live"), "llm_backend": ("off", "claude_code", "api")}
BOOLS = ("paused", "kill", "require_validated", "llm_can_reduce_risk", "llm_can_pause")
LLM_WRITABLE = ("llm_risk_scale", "paused")      # su propia escala (0..1) y pausar, nunca despausar


class SettingError(ValueError):
    pass


def validate(key: str, value: Any, current: dict | None = None, actor: str = "human", allow_live: bool = False) -> Any:
    """Devuelve el valor normalizado o lanza SettingError. `actor` = human | llm | system."""
    if key not in DEFAULTS:
        raise SettingError(f"ajuste desconocido: {key}")
    if actor == "llm":
        if key not in LLM_WRITABLE:
            raise SettingError(f"el supervisor no puede cambiar {key}")
        if key == "paused" and not bool(value):
            raise SettingError("el supervisor no puede levantar una pausa")
    if key in ENUMS:
        if value not in ENUMS[key]:
            raise SettingError(f"{key} debe ser uno de {ENUMS[key]}")
        if key == "mode" and value == "live" and not allow_live:
            raise SettingError("modo live bloqueado: definí HELIX_ALLOW_LIVE=1 en el .env del servidor")
        return value
    if key in BOOLS:
        if not isinstance(value, bool):
            raise SettingError(f"{key} debe ser true o false")
        return value
    if key in LIMITS:
        lo, hi = LIMITS[key]
        try:
            v = float(value)
        except (TypeError, ValueError):
            raise SettingError(f"{key} debe ser un número") from None
        if not (lo <= v <= hi):
            raise SettingError(f"{key} fuera de rango [{lo}, {hi}]")
        return int(v) if isinstance(DEFAULTS[key], int) and not isinstance(DEFAULTS[key], bool) else v
    if key == "sleeves":
        if not isinstance(value, dict):
            raise SettingError("sleeves debe ser un objeto")
        out = {}
        for sid, cfg in value.items():
            alloc = float(cfg.get("alloc", 0.0))
            if not (0.0 <= alloc <= 1.0):
                raise SettingError(f"alloc de {sid} fuera de [0, 1]")
            out[str(sid)] = {"enabled": bool(cfg.get("enabled", False)), "alloc": alloc}
        if sum(c["alloc"] for c in out.values() if c["enabled"]) > 1.0 + 1e-9:
            raise SettingError("la suma de alloc de las mangas activas no puede pasar de 1")
        return out
    if key == "llm_model":
        return str(value)[:80]
    raise SettingError(f"ajuste sin validador: {key}")


def load(store) -> dict:
    """Ajustes vigentes = DEFAULTS pisados por lo guardado."""
    s = dict(DEFAULTS)
    s.update({k: v for k, v in store.all_settings().items() if k in DEFAULTS})
    return s


def apply(store, key: str, value: Any, actor: str = "human", allow_live: bool = False) -> Any:
    v = validate(key, value, load(store), actor=actor, allow_live=allow_live)
    store.set(key, v, by=actor)
    store.event("info", "settings", "change", f"{key} = {v!r} ({actor})", {"key": key, "value": v, "actor": actor})
    return v
