"""Anexo F del protocolo: los trades de NQMaster re-preciados con costos de Binance (QQQUSDT).

Se corre desde la raíz del repo o desde binance/:
    python3 -m helix.research.nq_on_qqq
Necesita los datos de NQ restaurados (bash tools/cloud_setup.sh) y data/um_1m/QQQUSDT.npz.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from ..config import DATA_DIR, RESULTS_DIR

REPO = Path(__file__).resolve().parents[3]
MINE = REPO / "research" / "mine"
MNQ_RT_USD = 2.90                       # $1,90 comisión + 1 tick por lado, ya descontado en `u`
SCEN = {                                # costo ida y vuelta en fracción del nocional
    "T05 taker 0,05%": 2 * 0.0005 + 2 * 0.00005,
    "T04 taker 0,04%": 2 * 0.0004 + 2 * 0.00005,
    "M0T4 maker+taker": 0.0004 + 0.00005,
}


def _pf(x: np.ndarray) -> float:
    pos, neg = x[x > 0].sum(), -x[x < 0].sum()
    return float(pos / neg) if neg > 0 else float("inf")


def load_trades() -> pd.DataFrame:
    cwd = os.getcwd()
    os.chdir(MINE)
    sys.path.insert(0, str(MINE))
    try:
        import core
        from nt_compare import research_set
        X, _ = research_set("ultra_d4_mnq")
        D = core.Data("mnq_fut.npz")
    finally:
        os.chdir(cwd)
    day_of = {int(d): i for i, d in enumerate(D.daydate)}
    fi, xi = np.full(len(X), -1), np.full(len(X), -1)
    for k, (date, tin, tout) in enumerate(zip(X.date.to_numpy(), X.tin.to_numpy(), X.tout.to_numpy())):
        di = day_of.get(int(date))
        if di is None:
            continue
        s, e = int(D.ds[di]), int(D.de[di])
        sm = D.sm[s:e + 1]
        a = np.searchsorted(sm, int(tin))
        b = np.searchsorted(sm, int(tout))
        if a < len(sm) and b < len(sm):
            fi[k], xi[k] = s + a, s + b
    X = X[fi >= 0].copy()
    f, x = fi[fi >= 0], xi[fi >= 0]
    X["entry"] = D.o[f]
    X["bar_ret"] = X.d.to_numpy() * (D.c[x] / D.o[f] - 1.0)          # mismo trade medido con velas (para el seguimiento)
    X["gross"] = (X.u.to_numpy() + MNQ_RT_USD) / (D.pv * X.entry.to_numpy())
    base = pd.to_datetime(X.date.astype(str), format="%Y%m%d") - pd.Timedelta(hours=6)
    loc_in = (base + pd.to_timedelta(X.tin, unit="m")).dt.tz_localize("America/New_York", ambiguous="NaT", nonexistent="shift_forward")
    loc_out = (base + pd.to_timedelta(X.tout, unit="m")).dt.tz_localize("America/New_York", ambiguous="NaT", nonexistent="shift_forward")
    X["ms_in"] = loc_in.dt.tz_convert("UTC").dt.tz_localize(None).astype("datetime64[ms]").astype("int64")
    X["ms_out"] = loc_out.dt.tz_convert("UTC").dt.tz_localize(None).astype("datetime64[ms]").astype("int64")
    return X.reset_index(drop=True)


def cost_table(X: pd.DataFrame) -> dict:
    w = X.w.to_numpy()
    g = X.gross.to_numpy()
    years = (pd.to_datetime(str(X.date.max())) - pd.to_datetime(str(X.date.min()))).days / 365.25
    mnq_cost = MNQ_RT_USD / (2.0 * X.entry.to_numpy())
    rows = {}
    scen = {"MNQ ($2,90 ida y vuelta)": mnq_cost, **{k: np.full(len(X), v) for k, v in SCEN.items()}}
    for name, c in scen.items():
        net, stress = (g - c) * w, (g - 1.5 * c) * w
        rows[name] = {
            "costo_rt_pct": float(np.mean(c) * 100),
            "pf": _pf(net), "pf_estres": _pf(stress),
            "neto_por_trade_pct": float(np.mean(g - c) * 100),
            "win_rate": float(np.mean(g - c > 0)),
            "retorno_anual_sobre_nocional_pct": float(net.sum() / years * 100),
            "pasa": bool(_pf(net) >= 1.2 and _pf(stress) >= 1.1),
        }
    by_mod = {}
    for m, G in X.groupby("mod"):
        gg, ww = G.gross.to_numpy(), G.w.to_numpy()
        by_mod[m] = {"n": int(len(G)), "bruto_pct": float(gg.mean() * 100),
                     "pf_mnq": _pf((gg - MNQ_RT_USD / (2 * G.entry.to_numpy())) * ww),
                     **{f"pf_{k.split()[0]}": _pf((gg - v) * ww) for k, v in SCEN.items()}}
    return {"trades": int(len(X)), "desde": int(X.date.min()), "hasta": int(X.date.max()), "anios": round(years, 2),
            "bruto_medio_pct": float(g.mean() * 100), "bruto_mediana_abs_pct": float(np.median(np.abs(g)) * 100),
            "escenarios": rows, "por_modulo": by_mod}


def tracking(X: pd.DataFrame) -> dict:
    z = np.load(DATA_DIR / "um_1m" / "QQQUSDT.npz")
    t, o, c = z["t"], z["o"], z["c"]
    a, b = np.searchsorted(t, X.ms_in.to_numpy()), np.searchsorted(t, X.ms_out.to_numpy())
    ok = (a < len(t)) & (b < len(t))
    ok &= (t[np.minimum(a, len(t) - 1)] == X.ms_in.to_numpy()) & (t[np.minimum(b, len(t) - 1)] == X.ms_out.to_numpy())
    Y = X[ok].copy()
    q = Y.d.to_numpy() * (c[b[ok]] / o[a[ok]] - 1.0)
    m = Y.bar_ret.to_numpy()
    if len(Y) < 20:
        return {"n": int(len(Y))}
    slope = float(np.polyfit(m, q, 1)[0])
    return {"n": int(len(Y)), "desde": int(Y.date.min()), "hasta": int(Y.date.max()),
            "correlacion": float(np.corrcoef(m, q)[0, 1]), "pendiente": slope,
            "suma_mnq_pct": float(m.sum() * 100), "suma_qqq_pct": float(q.sum() * 100),
            "dif_media_pb": float(np.mean(q - m) * 1e4), "dif_abs_mediana_pb": float(np.median(np.abs(q - m)) * 1e4),
            "dif_abs_p90_pb": float(np.percentile(np.abs(q - m), 90) * 1e4)}


def main() -> int:
    X = load_trades()
    out = {"costos": cost_table(X), "seguimiento": tracking(X)}
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    (RESULTS_DIR / "nq_on_qqq.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    c = out["costos"]
    print(f"trades {c['trades']}  {c['desde']} -> {c['hasta']}  bruto medio {c['bruto_medio_pct']:.4f}% del nocional")
    for k, v in c["escenarios"].items():
        print(f"  {k:26s} costo {v['costo_rt_pct']:.4f}%  PF {v['pf']:.2f}  PF estres {v['pf_estres']:.2f}  "
              f"neto/trade {v['neto_por_trade_pct']:+.4f}%  WR {v['win_rate']:.1%}  anual/nocional {v['retorno_anual_sobre_nocional_pct']:+.1f}%  "
              f"{'PASA' if v['pasa'] else 'NO PASA'}")
    print("seguimiento QQQUSDT vs MNQ:", json.dumps(out["seguimiento"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
