"""Panel por pasos: todo lo que una estrategia puede saber en cada instante de decisión.

Cada paso r tiene un instante t[r] (por defecto las 00:00 UTC de cada día). Las columnas
"conocidas" (C, Hi, Lo, QV, F) usan solo velas de 1 h ya cerradas antes de t[r]. La orden
se llena en px[r], la apertura de la vela que empieza en t[r] (+ demora opcional).
Así ninguna señal puede mirar el futuro: el motor solo combina W[r] con px[r] y px[r+1].
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from ..config import DATA_DIR, HOUR_MS

T0_MS = 1_567_296_000_000          # 2019-09-01 00:00 UTC, origen de la grilla horaria
FFILL_H = 48                       # un hueco de datos más largo = símbolo sin cotizar


@dataclass
class StepPanel:
    sym: list[str]
    t: np.ndarray        # [R] ms del instante de decisión
    px: np.ndarray       # [R,N] precio de ejecución
    C: np.ndarray        # [R,N] último cierre conocido
    Hi: np.ndarray       # [R,N] máximo de la ventana previa
    Lo: np.ndarray       # [R,N] mínimo de la ventana previa
    QV: np.ndarray       # [R,N] volumen en USDT de la ventana previa
    F: np.ndarray        # [R,N] funding acumulado de la ventana previa (ya conocido)
    G: np.ndarray        # [R,N] flujo de funding por unidad de peso del período que sigue
    last: np.ndarray     # [R,N] último precio conocido (para liquidar delistados)
    step_h: int = 24

    @property
    def shape(self) -> tuple[int, int]:
        return self.px.shape

    def slice(self, r0: int, r1: int) -> "StepPanel":
        f = lambda a: a[r0:r1]
        return StepPanel(self.sym, f(self.t), f(self.px), f(self.C), f(self.Hi), f(self.Lo), f(self.QV),
                         f(self.F), f(self.G), f(self.last), self.step_h)

    def index_of(self, date: str) -> int:
        """Primer paso con t >= fecha (YYYY-MM-DD, UTC)."""
        ms = int(np.datetime64(date, "ms").astype("int64"))
        return int(np.searchsorted(self.t, ms, side="left"))


def _grid(sym_file: Path, T: int):
    z = np.load(sym_file)
    gi = ((z["t"] - T0_MS) // HOUR_MS).astype("int64")
    ok = (gi >= 0) & (gi < T)
    gi = gi[ok]
    out = {}
    for k in ("o", "h", "l", "c", "qv"):
        a = np.full(T, np.nan)
        a[gi] = z[k][ok]
        out[k] = a
    return out


def _ffill(a: np.ndarray, limit: int | None) -> np.ndarray:
    idx = np.where(np.isfinite(a), np.arange(len(a)), -1)
    np.maximum.accumulate(idx, out=idx)
    out = np.where(idx >= 0, a[np.maximum(idx, 0)], np.nan)
    if limit is not None:
        out[(np.arange(len(a)) - idx) > limit] = np.nan
    return out


def build_steps(step_h: int = 24, offset_h: int = 0, delay_h: int = 0, market: str = "um",
                end: str | int = "2026-12-01", symbols: list[str] | None = None, cache: bool = True,
                data_dir=None) -> StepPanel:
    """`end` es una fecha (YYYY-MM-DD) o un instante en ms (exclusivo). En vivo se pasa la hora
    actual + 1 h: la última fila queda en el instante de decisión de hoy y px cae al último cierre."""
    root = DATA_DIR if data_dir is None else data_dir
    kdir, fdir = root / f"{market}_1h", root / "um_funding"
    files = sorted(kdir.glob("*.npz"))
    if symbols is not None:
        files = [f for f in files if f.stem in set(symbols)]
    sym = [f.stem for f in files]
    key = hashlib.sha1(json.dumps([step_h, offset_h, delay_h, market, str(end), sym,
                                   [int(f.stat().st_mtime) for f in files]]).encode()).hexdigest()[:16]
    cfile = root / "cache" / f"steps_{key}.npz"
    if cache and cfile.exists():
        z = np.load(cfile, allow_pickle=False)
        return StepPanel(sym, z["t"], z["px"], z["C"], z["Hi"], z["Lo"], z["QV"], z["F"], z["G"], z["last"], step_h)

    end_ms = int(end) if isinstance(end, (int, np.integer)) else int(np.datetime64(end, "ms").astype("int64"))
    T = int((end_ms - T0_MS) // HOUR_MS)
    first = step_h + offset_h                      # primer instante con una ventana previa completa
    R = (T - delay_h - first - 1) // step_h + 1    # incluye el último instante con índice válido
    idx = first + step_h * np.arange(R)            # índice horario de cada decisión
    N = len(sym)
    px, C, Hi, Lo, QV, F, G, last = (np.full((R, N), np.nan) for _ in range(8))
    for n, f in enumerate(files):
        g = _grid(f, T)
        cff = _ffill(g["c"], FFILL_H)
        call = _ffill(g["c"], None)
        C[:, n] = cff[idx - 1]
        o = g["o"][idx + delay_h]
        prev = cff[idx + delay_h - 1]
        px[:, n] = np.where(np.isfinite(o), o, prev)
        px[~np.isfinite(C[:, n]), n] = np.nan      # sin cierre reciente no se opera
        last[:, n] = call[idx + delay_h - 1]
        win = lambda a: a[first - step_h: first - step_h + R * step_h].reshape(R, step_h)
        with np.errstate(all="ignore"):
            import warnings
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                Hi[:, n] = np.nanmax(win(g["h"]), axis=1)
                Lo[:, n] = np.nanmin(win(g["l"]), axis=1)
                QV[:, n] = np.nansum(win(g["qv"]), axis=1)
        ff = fdir / f.name
        if market == "um" and ff.exists():
            z = np.load(ff)
            fi = np.rint((z["t"] - T0_MS) / HOUR_MS).astype("int64")
            ok = (fi >= 1) & (fi < T)
            rate = np.zeros(T)
            np.add.at(rate, fi[ok], z["rate"][ok])
            # conocido en r: marcas de funding en (idx[r-1], idx[r]]
            sh = rate[first - step_h + 1: first - step_h + 1 + R * step_h].reshape(R, step_h)
            F[:, n] = sh.sum(axis=1)
            # período que sigue a r: marcas en (idx[r]+d, idx[r+1]+d], sobre el nocional vigente
            mark = np.where(np.isfinite(g["o"]), g["o"], np.roll(call, 1))
            cash = np.nan_to_num(rate * mark)
            hi = first + delay_h + 1 + R * step_h
            pad = np.concatenate([cash, np.zeros(max(0, hi - T))])
            nx = pad[first + delay_h + 1: hi].reshape(R, step_h).sum(axis=1)
            with np.errstate(all="ignore"):
                G[:, n] = nx / px[:, n]
        F[~np.isfinite(C[:, n]), n] = np.nan
    QV[~np.isfinite(C)] = np.nan
    G = np.nan_to_num(G)
    t = T0_MS + idx.astype("int64") * HOUR_MS
    sp = StepPanel(sym, t, px, C, Hi, Lo, QV, F, G, last, step_h)
    if cache:
        cfile.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(cfile, t=t, px=px, C=C, Hi=Hi, Lo=Lo, QV=QV, F=F, G=G, last=last)
    return sp
