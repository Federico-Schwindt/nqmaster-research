"""Universo punto-en-el-tiempo: qué perpetuos se pueden operar en cada paso."""
from __future__ import annotations

import json
import warnings
from pathlib import Path

import numpy as np

from .steps import StepPanel

# Pares que no son cripto direccional: estables, fiat, índices de Binance.
NOT_CRYPTO = {
    "USDCUSDT", "BUSDUSDT", "TUSDUSDT", "FDUSDUSDT", "USDPUSDT", "DAIUSDT", "USDEUSDT", "USD1USDT",
    "EURUSDT", "GBPUSDT", "USDBRLUSDT", "USDEXUSDT", "BTCDOMUSDT", "DEFIUSDT", "FOOTBALLUSDT",
    "BLUEBIRDUSDT", "PAXGUSDT", "XAUTUSDT",
}
_TYPES = Path(__file__).resolve().parents[1] / "data" / "symbol_types.json"


def symbol_types() -> dict[str, str]:
    """underlyingType por símbolo (COIN, EQUITY, COMMODITY, ...), tomado de exchangeInfo."""
    return json.loads(_TYPES.read_text()) if _TYPES.exists() else {}


def is_crypto(sym: list[str]) -> np.ndarray:
    types = symbol_types()
    return np.array([(s not in NOT_CRYPTO) and types.get(s, "COIN") == "COIN" for s in sym])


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
        elig &= is_crypto(sp.sym)[None, :]
    key = np.where(elig, -med, np.inf)
    rank = np.argsort(np.argsort(key, axis=1, kind="stable"), axis=1, kind="stable")
    return elig & (rank < top_n)
