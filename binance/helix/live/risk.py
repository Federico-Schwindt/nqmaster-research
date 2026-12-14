"""Control de riesgo: lo único que puede pasar entre una señal y una orden.

Orden de aplicación: interruptor > pausa > escala de riesgo (humano × supervisor) > tope por activo > tope de apalancamiento.
El límite diario frena órdenes nuevas por el resto del día UTC y deja aviso; no cierra posiciones (eso lo hace el interruptor).
Los topes HARD de settings.py no se pueden superar desde el panel ni desde el supervisor.
"""
from __future__ import annotations

from dataclasses import dataclass

from ..settings import HARD


@dataclass
class RiskState:
    day: str = ""                 # fecha UTC del día en curso
    day_start_equity: float = 0.0 # equity al cierre del día anterior (el P&L del día es de cierre a cierre)
    peak_equity: float = 0.0
    paused_until_day: str = ""    # pausa automática por límite diario
    last_equity: float = 0.0      # última valuación vista

    @classmethod
    def load(cls, d: dict | None) -> "RiskState":
        return cls(**{k: v for k, v in (d or {}).items() if k in cls.__dataclass_fields__})


def clamp_targets(weights: dict[str, float], settings: dict) -> dict[str, float]:
    """Aplica escala de riesgo y topes. Nunca aumenta un peso."""
    scale = (max(0.0, min(1.0, float(settings.get("risk_scale", 1.0))))
             * max(0.0, min(1.0, float(settings.get("llm_risk_scale", 1.0)))))
    wcap = min(float(settings.get("weight_cap", 0.25)), HARD["max_weight_per_asset"])
    gcap = min(float(settings.get("gross_leverage_cap", 2.0)), HARD["max_gross_leverage"])
    w = {s: max(-wcap, min(wcap, v * scale)) for s, v in weights.items() if v == v and abs(v) > 0}
    gross = sum(abs(v) for v in w.values())
    if gross > gcap > 0:
        k = gcap / gross
        w = {s: v * k for s, v in w.items()}
    return w


def check_equity(state: RiskState, equity: float, day: str, settings: dict) -> list[tuple[str, str]]:
    """Actualiza el estado y devuelve acciones [(acción, motivo)]: 'pause_day' o 'kill'."""
    actions: list[tuple[str, str]] = []
    if day != state.day:                                  # el día arranca desde la última valuación del anterior
        state.day, state.day_start_equity = day, (state.last_equity or equity)
    state.last_equity = equity
    state.peak_equity = max(state.peak_equity, equity)
    if state.day_start_equity > 0:
        dd_day = equity / state.day_start_equity - 1.0
        lim = float(settings.get("daily_loss_limit", 0.04))
        if dd_day <= -lim and state.paused_until_day != day:
            state.paused_until_day = day
            actions.append(("pause_day", f"pérdida del día {dd_day:.2%} supera el límite {lim:.2%}"))
    if state.peak_equity > 0:
        dd = equity / state.peak_equity - 1.0
        kill = min(float(settings.get("drawdown_kill", 0.25)), HARD["max_drawdown_kill"])
        if dd <= -kill:
            actions.append(("kill", f"caída desde el máximo {dd:.2%} supera el interruptor {kill:.2%}"))
    return actions


def trading_allowed(state: RiskState, day: str, settings: dict) -> tuple[bool, str]:
    if settings.get("kill"):
        return False, "interruptor activado"
    if settings.get("paused"):
        return False, "pausado"
    if state.paused_until_day == day:
        return False, "pausa automática por límite diario"
    return True, ""
