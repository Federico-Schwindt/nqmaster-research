"""Mantiene al día las velas de 1 h y el funding en el mismo formato .npz que usa la investigación.

Arranque: `python -m helix.data.archive` baja la historia del archivo público. Después, este
módulo agrega por REST solo las velas ya cerradas. El mismo `build_steps` sirve para backtest y vivo.
"""
from __future__ import annotations

import time
from pathlib import Path

import numpy as np

from ..config import DATA_DIR, HOUR_MS

COLS = ("o", "h", "l", "c", "v", "qv", "n", "tbq")


def _load(f: Path) -> dict:
    if not f.exists():
        return {"t": np.zeros(0, dtype="int64"), **{k: np.zeros(0) for k in COLS}}
    z = np.load(f)
    return {k: z[k] for k in ("t",) + COLS}


def append_klines(f: Path, rows: list, now_ms: int) -> int:
    """Agrega filas de /fapi/v1/klines (solo velas cerradas). Devuelve cuántas entraron."""
    d = _load(f)
    last = int(d["t"][-1]) if len(d["t"]) else -1
    new = [r for r in rows if int(r[0]) > last and int(r[0]) + HOUR_MS <= now_ms]
    if not new:
        return 0
    a = np.array([[float(r[0]), float(r[1]), float(r[2]), float(r[3]), float(r[4]), float(r[5]), float(r[7]), float(r[8]), float(r[10])]
                  for r in new])
    out = {"t": np.concatenate([d["t"], a[:, 0].astype("int64")])}
    for i, k in enumerate(COLS):
        out[k] = np.concatenate([d[k], a[:, i + 1]])
    f.parent.mkdir(parents=True, exist_ok=True)
    tmp = f.with_suffix(".tmp.npz")
    np.savez_compressed(tmp, **out)
    tmp.replace(f)
    return len(new)


def sync_klines(client, symbols: list[str], now_ms: int | None = None, data_dir: Path | None = None,
                max_back_h: int = 1400, pause: float = 0.05) -> dict:
    """Trae por REST lo que falta de cada símbolo. Un pedido por símbolo si faltan < 1500 horas."""
    now_ms = now_ms or int(time.time() * 1000)
    root = (data_dir or DATA_DIR) / "um_1h"
    added, errors = 0, []
    for s in symbols:
        f = root / f"{s}.npz"
        d = _load(f)
        start = int(d["t"][-1]) + HOUR_MS if len(d["t"]) else now_ms - max_back_h * HOUR_MS
        if start + HOUR_MS > now_ms:
            continue
        try:
            while start + HOUR_MS <= now_ms:
                lim = int(min(1500, (now_ms - start) // HOUR_MS + 2))       # pedir solo lo que falta cuesta menos peso de API
                rows = client.klines(s, "1h", start_ms=start, limit=lim)
                n = append_klines(f, rows, now_ms)
                added += n
                if len(rows) < lim or n == 0:
                    break
                start = int(rows[-1][0]) + HOUR_MS
            time.sleep(pause)
        except Exception as e:  # un símbolo caído no frena al resto; queda registrado
            errors.append((s, str(e)[:160]))
    return {"added": added, "errors": errors}


def sync_funding(client, symbols: list[str], data_dir: Path | None = None, pause: float = 0.05) -> dict:
    root = (data_dir or DATA_DIR) / "um_funding"
    root.mkdir(parents=True, exist_ok=True)
    added, errors = 0, []
    for s in symbols:
        f = root / f"{s}.npz"
        if f.exists():
            z = np.load(f)
            t, hours, rate = z["t"], z["hours"], z["rate"]
        else:
            t, hours, rate = np.zeros(0, dtype="int64"), np.zeros(0), np.zeros(0)
        start = int(t[-1]) + 1 if len(t) else None
        try:
            rows = client.funding_history(s, start_ms=start, limit=1000)
            rows = [r for r in rows if not len(t) or int(r["fundingTime"]) > int(t[-1])]
            if rows:
                t = np.concatenate([t, np.array([int(r["fundingTime"]) for r in rows], dtype="int64")])
                rate = np.concatenate([rate, np.array([float(r["fundingRate"]) for r in rows])])
                hours = np.concatenate([hours, np.full(len(rows), 8.0)])
                tmp = f.with_suffix(".tmp.npz")
                np.savez_compressed(tmp, t=t, hours=hours, rate=rate)
                tmp.replace(f)
                added += len(rows)
            time.sleep(pause)
        except Exception as e:
            errors.append((s, str(e)[:160]))
    return {"added": added, "errors": errors}


def staleness_hours(symbols: list[str], now_ms: int, data_dir: Path | None = None) -> float:
    """Horas desde la última vela cerrada del símbolo más atrasado de la lista."""
    root = (data_dir or DATA_DIR) / "um_1h"
    worst = 0.0
    for s in symbols:
        d = _load(root / f"{s}.npz")
        if not len(d["t"]):
            return float("inf")
        worst = max(worst, (now_ms - (int(d["t"][-1]) + HOUR_MS)) / HOUR_MS)
    return worst
