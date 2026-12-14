"""Universo punto-en-el-tiempo: qué perpetuos se pueden operar en cada paso."""
from __future__ import annotations

import json
import warnings
from pathlib import Path

import numpy as np

from ..config import STATE_DIR
from .steps import StepPanel

# Pares que no son cripto direccional: estables, fiat, índices de Binance.
NOT_CRYPTO = {
    "USDCUSDT", "BUSDUSDT", "TUSDUSDT", "FDUSDUSDT", "USDPUSDT", "DAIUSDT", "USDEUSDT", "USD1USDT",
    "EURUSDT", "GBPUSDT", "USDBRLUSDT", "USDEXUSDT", "BTCDOMUSDT", "DEFIUSDT", "FOOTBALLUSDT",
    "BLUEBIRDUSDT", "PAXGUSDT", "XAUTUSDT",
}
_TYPES = Path(__file__).resolve().parents[1] / "data" / "symbol_types.json"
TRADFI_SINCE_MS = 1_761_955_200_000      # 2025-11-01 UTC: antes no había perpetuos TradFi


def symbol_types() -> dict[str, str]:
    """underlyingType por símbolo (COIN, EQUITY, COMMODITY, ...), tomado de exchangeInfo.

    El mapa del repo (testnet + lista manual) se pisa con `state/symbol_types.json`, que el
    corredor escribe en el servidor con el exchangeInfo real: ahí la clasificación es exacta.
    """
    out = json.loads(_TYPES.read_text()) if _TYPES.exists() else {}
    live = STATE_DIR / "symbol_types.json"
    if live.exists():
        out.update({k: v for k, v in json.loads(live.read_text()).items() if v != "OTHER"})
    return out


def is_crypto(sym: list[str], first_ms: np.ndarray | None = None) -> np.ndarray:
    """True si el perpetuo es cripto direccional.

    Un símbolo sin tipo en el mapa cuenta como cripto solo si empezó a cotizar antes de
    TRADFI_SINCE_MS: desde esa fecha Binance lista perpetuos de acciones, ETF y materias
    primas con el mismo sufijo USDT, y el mapa (hecho con exchangeInfo de testnet) no los
    trae a todos. Ante la duda queda afuera: en 2026-11 el cripto sin tipo más líquido
    listado después de esa fecha mueve ~8 M USDT/día y no entraría al top 40 de todos modos.
    """
    types = symbol_types()
    out = np.zeros(len(sym), dtype=bool)
    for i, s in enumerate(sym):
        if s in NOT_CRYPTO:
            continue
        ty = types.get(s)
        if ty is None:
            out[i] = first_ms is None or not np.isfinite(first_ms[i]) or first_ms[i] < TRADFI_SINCE_MS
        else:
            out[i] = ty == "COIN"
    return out


def first_listing_ms(sp: StepPanel) -> np.ndarray:
    """Primer paso con precio de cada símbolo (ms); NaN si nunca cotizó en el panel."""
    valid = np.isfinite(sp.px)
    idx = valid.argmax(axis=0)
    return np.where(valid.any(axis=0), sp.t[idx].astype(float), np.nan)


def rolling_median(a: np.ndarray, win: int, min_valid: int) -> np.ndarray:
    """Mediana móvil por columna con datos hasta la fila r inclusive."""
    out = np.full(a.shape, np.nan)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        for r in range(a.shape[0]):
            blk = a[max(0, r - win + 1): r + 1]
            cnt = np.isfinite(blk).sum(axis=0)
            med = np.nanmedian(blk, axis=0)
            out[r] = np.where(cnt >= min_valid, med, np.nan)
    return out


def liquidity(sp: StepPanel, win: int = 30) -> tuple[np.ndarray, np.ndarray]:
    """Mediana de volumen diario en USDT (30 pasos) y su ranking (1 = el más líquido)."""
    per_day = sp.QV * (24.0 / sp.step_h)
    med = rolling_median(per_day, win, max(5, int(win * 0.66)))
    key = np.where(np.isfinite(med), -med, np.inf)
    rank = np.argsort(np.argsort(key, axis=1, kind="stable"), axis=1, kind="stable") + 1.0
    rank[~np.isfinite(med)] = 1e9
    return med, rank


def universe(sp: StepPanel, top_n: int, min_age: int = 60, crypto_only: bool = True,
             med: np.ndarray | None = None) -> np.ndarray:
    """Máscara [R,N]: top_n por liquidez entre los elegibles (historia suficiente y cotizando)."""
    if med is None:
        med, _ = liquidity(sp)
    valid = np.isfinite(sp.C)
    age = np.cumsum(valid, axis=0)                       # pasos con precio hasta r
    elig = valid & (age >= min_age) & np.isfinite(med) & np.isfinite(sp.px)
    if crypto_only:
        elig &= is_crypto(sp.sym, first_listing_ms(sp))[None, :]
    key = np.where(elig, -med, np.inf)
    rank = np.argsort(np.argsort(key, axis=1, kind="stable"), axis=1, kind="stable")
    return elig & (rank < top_n)
