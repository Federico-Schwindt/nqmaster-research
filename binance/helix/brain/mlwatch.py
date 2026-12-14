"""ML en sombra: el modelo sigue aprendiendo y midiéndose con datos nuevos, sin operar.

La familia D no pasó el protocolo (Sharpe IS < 1,0), así que no mueve dinero. Acá se reentrena
con el mismo walk-forward y se guarda su IC reciente: si algún día se propone promoverlo, hay
un historial medido en vivo y no solo un backtest.
"""
from __future__ import annotations

import numpy as np

from ..research import ml as ml_mod
from ..research.steps import StepPanel
from ..store import Store

H, MIN_ROWS = 3, 500


def update(store: Store, sp: StepPanel, rank: np.ndarray, U: np.ndarray, retrain: int = 30) -> dict:
    R = sp.shape[0]
    if R < MIN_ROWS:
        out = {"status": "sin historia suficiente", "rows": int(R)}
        store.set("ml_live", out)
        return out
    X = ml_mod.build_features(sp, U, rank)
    pred, info = ml_mod.walk_forward(sp, U, X, H, retrain=retrain, start=max(0, R - 400))
    ic = info["ic"]
    f = lambda a: None if not np.isfinite(a) else round(float(a), 4)
    out = {"status": "sombra (no opera)", "horizon_days": H, "fits": int(info["fits"]),
           "ic_30d": f(np.nanmean(ic[-30 - H:-H])) if R > 40 else None, "ic_90d": f(np.nanmean(ic[-90 - H:-H])) if R > 100 else None,
           "ic_365d": f(np.nanmean(ic[-365 - H:-H])) if R > 380 else None, "ts": int(sp.t[-1])}
    if info["model"] is not None:
        tr, m = info["last_train"]
        imp = ml_mod.permutation_importance(info["model"], X[tr][m], info["y"][tr][m], max_rows=15000)
        out["top_features"] = sorted(((k, round(v, 5)) for k, v in imp.items()), key=lambda kv: -abs(kv[1]))[:8]
        out["train_rows"] = int(m.sum())
    store.set("ml_live", out)
    return out
