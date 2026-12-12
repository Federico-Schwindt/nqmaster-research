"""De la investigación a los pesos de hoy: el vivo usa las mismas funciones que el backtest.

Una "manga" es una configuración del protocolo (por ejemplo `A|mezcla|LS|N20`). Solo operan
las mangas habilitadas en ajustes y, si `require_validated` está activo, con veredicto ACEPTADA.
"""
from __future__ import annotations

import json

import numpy as np

from ..research import ml as ml_mod
from ..research import protocol as P
from ..research.steps import StepPanel
from ..research.strategies import scale_portfolio, step_returns
from ..research.universe import liquidity, universe
from ..settings import HARD


def verdicts(store) -> dict[str, str]:
    return {r["id"]: r["verdict"] for r in store.q("SELECT id, verdict FROM research")}


def active_sleeves(settings: dict, verd: dict[str, str]) -> dict[str, float]:
    out = {}
    for sid, cfg in (settings.get("sleeves") or {}).items():
        if not cfg.get("enabled") or float(cfg.get("alloc", 0)) <= 0:
            continue
        if settings.get("require_validated", True) and verd.get(sid) != "ACEPTADA":
            continue
        out[sid] = float(cfg["alloc"])
    return out


def context(sp: StepPanel, settings: dict, need_ml: list[dict] | None = None) -> dict:
    med, rank = liquidity(sp)
    sizes = {10, 20, 40, int(settings.get("universe_size", 20))}
    ctx = {"rank": rank, "med": med, "U": {n: universe(sp, n, med=med) for n in sizes}, "pred": {}}
    for c in need_ml or []:
        h, n = c["p"]["h"], c["p"]["n"]
        X = ml_mod.build_features(sp, ctx["U"][n], rank)
        pred, info = ml_mod.walk_forward(sp, ctx["U"][n], X, h)
        ctx["pred"][(h, n, False)] = pred
        ctx.setdefault("ml_info", {})[c["id"]] = info
    return ctx


def all_weights(sp: StepPanel, settings: dict, sleeves: dict[str, float], ctx: dict | None = None) -> tuple[np.ndarray, dict[str, np.ndarray]]:
    """Pesos combinados [R, N] y por manga. Sin mangas activas devuelve ceros (el sistema queda plano)."""
    cfg = {c["id"]: c for c in P.grid()}
    chosen = [cfg[s] for s in sleeves if s in cfg and cfg[s]["family"] != "C2"]
    ctx = ctx or context(sp, settings, [c for c in chosen if c["family"] == "D"])
    kw = dict(target_vol=min(float(settings["target_vol"]), HARD["max_target_vol"]),
              lev_cap=min(float(settings["gross_leverage_cap"]), HARD["max_gross_leverage"]),
              wmax=min(float(settings["weight_cap"]), HARD["max_weight_per_asset"]))
    old = dict(P.KW)
    P.KW.update(kw)
    try:
        per = {c["id"]: P.weights(c, sp, ctx) for c in chosen}
    finally:
        P.KW.clear()
        P.KW.update(old)
    total = np.zeros(sp.shape)
    asum = sum(sleeves[c["id"]] for c in chosen)
    for c in chosen:
        total += sleeves[c["id"]] / asum * per[c["id"]]
    if chosen:
        total = scale_portfolio(total, step_returns(sp.C), **kw) * min(1.0, asum)
    return total, per


def last_targets(sp: StepPanel, W: np.ndarray, per: dict[str, np.ndarray]) -> tuple[dict[str, float], dict[str, dict[str, float]]]:
    row = lambda a: {sp.sym[i]: float(a[-1, i]) for i in np.flatnonzero(np.abs(a[-1]) > 1e-9)}
    return row(W), {k: row(v) for k, v in per.items()}


def save_research(store, results: dict, nq_on_qqq: dict | None = None) -> None:
    """Vuelca research/results.json a la tabla `research` (lo que ve el panel y lo que habilita mangas)."""
    sel = results.get("selection", {})
    picks = {s["pick"]: s for s in sel.values()}
    rows = []
    for cid, r in results["configs"].items():
        if cid.endswith("|nulo"):
            fam, verdict = "D (control nulo)", "control"
        else:
            fam = cid.split("|")[0]
            s = picks.get(cid)
            verdict = ("ACEPTADA" if s["accepted"] else "elegida, rechazada") if s else "no elegida"
        rows.append((cid, fam, json.dumps({"checks": picks[cid]["checks"]} if cid in picks else {}),
                     json.dumps(r["base"]["IS"], default=float), json.dumps(r["base"]["OOS"], default=float),
                     json.dumps({"stress": r["stress"]["OOS"], "delay": r["delay"]["OOS"]}, default=float), verdict))
    store.x("DELETE FROM research")
    store.xm("INSERT INTO research (id, family, params, is_m, oos_m, stress_m, verdict, updated_at) VALUES (?,?,?,?,?,?,?,strftime('%s','now')*1000)", rows)
    store.set("research_summary", {"selection": sel, "base_rate": results.get("base_rate"), "protocol": results.get("protocol"),
                                   "panel": results.get("panel"), "extra": results.get("extra")})
    if nq_on_qqq is not None:
        store.set("nq_on_qqq", nq_on_qqq)
    # modelos ML: lo que aprendió cada uno y contra qué control se lo comparó
    ml = results.get("ml") or {}
    pick_d = (sel.get("D") or {}).get("pick")
    store.x("DELETE FROM models")
    for key, m in ml.items():
        h, n, kind = key.split("|")
        if kind != "real":
            continue
        cid = f"D|{h}|{n}"
        cfg = results["configs"].get(cid, {})
        null = ml.get(f"{h}|{n}|null", {})
        verdict = next((s_["accepted"] for s_ in sel.values() if s_["pick"] == cid), None)
        status = "champion" if verdict else ("sombra" if cid == pick_d else "rechazado")
        metrics = {"ic_is": m.get("ic_IS"), "ic_oos": m.get("ic_OOS"), "ic_nulo": null.get("ic_OOS"), "t_ic_oos": m.get("ic_t_OOS"),
                   "folds": m.get("fits"), "horizon_days": int(h[1:]), "universo": int(n[1:]),
                   "sharpe_is": cfg.get("base", {}).get("IS", {}).get("sharpe"), "sharpe_oos": cfg.get("base", {}).get("OOS", {}).get("sharpe"),
                   "config": cid}
        store.x("INSERT INTO models (name, trained_at, train_rows, metrics, importance, status, path) VALUES (?,strftime('%s','now')*1000,?,?,?,?,?)",
                (f"hgb_rank_{h}_{n}", None, json.dumps(metrics, default=float), json.dumps(m.get("importance") or {}), status, ""))


def market_context(sp: StepPanel, U: np.ndarray) -> dict:
    """Foto del mercado con datos conocidos en la última fila: es lo que ve el supervisor."""
    C, r = sp.C, sp.shape[0] - 1
    if r < 31 or "BTCUSDT" not in sp.sym:
        return {"label": "sin_datos"}
    btc = sp.sym.index("BTCUSDT")
    ret = lambda k, i: float(C[r, i] / C[r - k, i] - 1.0) if np.isfinite(C[r, i]) and np.isfinite(C[r - k, i]) else None
    u = np.flatnonzero(U[r])
    r30 = np.array([ret(30, i) for i in u if ret(30, i) is not None])
    d1 = step_returns(C)[r - 29: r + 1, btc]
    vol = float(np.nanstd(d1, ddof=1) * np.sqrt(365.0))
    fund = np.nanmean(sp.F[r - 6: r + 1][:, u]) * 365.0 if len(u) else np.nan
    b30 = ret(30, btc)
    label = "sin_datos" if b30 is None else ("alta_volatilidad" if vol > 0.80 else "alcista" if b30 > 0.10 else "bajista" if b30 < -0.10 else "lateral")
    f = lambda v: None if v is None or not np.isfinite(v) else round(float(v), 4)
    return {"label": label, "fuente": "regla (BTC 30 d y volatilidad)", "btc_ret_1d": f(ret(1, btc)), "btc_ret_7d": f(ret(7, btc)),
            "btc_ret_30d": f(b30), "btc_vol_30d": f(vol), "amplitud_30d": f(np.mean(r30 > 0)) if len(r30) else None,
            "dispersion_30d": f(np.std(r30)) if len(r30) else None, "funding_anual_universo": f(fund),
            "universo": [sp.sym[i] for i in u][:40], "ts": int(sp.t[r])}
