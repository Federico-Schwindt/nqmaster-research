"""Corre el protocolo pre-registrado (research/PROTOCOLO.md) y escribe research/results.json.

    python3 -m helix.research.protocol                 # todo
    python3 -m helix.research.protocol --families A,B  # parcial (depuración)
"""
from __future__ import annotations

import argparse
import itertools
import json
import multiprocessing as mp
import sys
import time

import numpy as np

from ..config import DATA_DIR, RESULTS_DIR
from . import carry as carry_mod
from . import ml as ml_mod
from . import strategies as S
from .engine import CostModel, SimResult, metrics, simulate
from .steps import StepPanel, build_steps
from .universe import liquidity, universe

IS, OOS = ("2020-01-01", "2024-01-01"), ("2024-01-01", "2026-12-01")
KW = dict(target_vol=0.20, lev_cap=2.0, wmax=0.25)
BAND = 0.0
WINDOWS = {"rapida": (5, 10, 20), "media": (20, 40, 80), "lenta": (60, 120, 180), "mezcla": (10, 30, 90)}
ACCEPT = {"is_sharpe": 1.0, "oos_sharpe": 0.5, "delay_keep": 0.7, "plateau": 0.7}

_G: dict = {}          # paneles compartidos con los procesos hijos (fork)


def grid() -> list[dict]:
    out = []
    for (wi, wn), side, n in itertools.product(enumerate(WINDOWS), ("LS", "LO"), (10, 20, 40)):
        out.append({"id": f"A|{wn}|{side}|N{n}", "family": "A", "p": {"win": wn, "side": side, "n": n},
                    "axes": {"win": (wi, "cat"), "side": (side, "cat"), "n": (n, "ord")}})
    for k, sign, n in itertools.product((1, 3, 7, 14, 30, 60), ("mom", "rev"), (20, 40)):
        out.append({"id": f"B|k{k}|{sign}|N{n}", "family": "B", "p": {"k": k, "sign": sign, "n": n},
                    "axes": {"k": (k, "ord"), "sign": (sign, "fixed"), "n": (n, "ord")}})
    for k, n in itertools.product((3, 7, 14), (20, 40)):
        out.append({"id": f"C1|k{k}|N{n}", "family": "C1", "p": {"k": k, "n": n},
                    "axes": {"k": (k, "ord"), "n": (n, "ord")}})
    for thr, k in itertools.product((0.0, 0.05, 0.10), (3, 7)):
        out.append({"id": f"C2|thr{int(thr * 100)}|k{k}", "family": "C2", "p": {"thr": thr, "k": k},
                    "axes": {"thr": (thr, "ord"), "k": (k, "ord")}})
    for h, n in itertools.product((1, 3), (20, 40)):
        out.append({"id": f"D|h{h}|N{n}", "family": "D", "p": {"h": h, "n": n},
                    "axes": {"h": (h, "ord"), "n": (n, "ord")}})
    return out


ORD = {"n": {"A": (10, 20, 40), "B": (20, 40), "C1": (20, 40), "D": (20, 40)}, "k": {"B": (1, 3, 7, 14, 30, 60), "C1": (3, 7, 14), "C2": (3, 7)},
       "thr": {"C2": (0.0, 0.05, 0.10)}, "h": {"D": (1, 3)}}


def neighbors(c: dict, all_cfg: list[dict]) -> list[str]:
    out = []
    for o in all_cfg:
        if o["family"] != c["family"] or o["id"] == c["id"]:
            continue
        diff = [a for a in c["axes"] if c["axes"][a][0] != o["axes"][a][0]]
        if len(diff) != 1:
            continue
        a = diff[0]
        kind = c["axes"][a][1]
        if kind == "fixed":
            continue
        if kind == "ord":
            seq = ORD[a][c["family"]]
            if abs(seq.index(c["axes"][a][0]) - seq.index(o["axes"][a][0])) != 1:
                continue
        out.append(o["id"])
    return out


def weights(c: dict, sp: StepPanel, ctx: dict) -> np.ndarray:
    p, U = c["p"], ctx["U"][c["p"].get("n", 20)]
    if c["family"] == "A":
        return S.tsmom(sp, U, WINDOWS[p["win"]], long_only=p["side"] == "LO", **KW)
    if c["family"] == "B":
        return S.xs_momentum(sp, U, p["k"], reversal=p["sign"] == "rev", **KW)
    if c["family"] == "C1":
        return S.xs_funding(sp, U, p["k"], **KW)
    if c["family"] == "D":
        pred = ctx["pred"][(p["h"], p["n"], c.get("null", False))]
        return ml_mod.ml_weights(sp, U, pred, p["h"], **KW)
    raise ValueError(c["family"])


def periods(sp: StepPanel) -> dict:
    return {"IS": (sp.index_of(IS[0]), sp.index_of(IS[1])), "OOS": (sp.index_of(OOS[0]), sp.index_of(OOS[1]))}


def _summ(res: SimResult, per: dict) -> dict:
    return {k: metrics(res, a, b) for k, (a, b) in per.items()}


def _run_one(cid: str) -> tuple[str, dict]:
    c, sp0, sp1, ctx = _G["cfg"][cid], _G["sp0"], _G["sp1"], _G["ctx"]
    per = periods(sp0)
    if c["family"] == "C2":
        sims = {
            "base": carry_mod.cash_and_carry(sp0, _G["spot0"], ["BTCUSDT", "ETHUSDT"], c["p"]["thr"], c["p"]["k"]),
            "stress": carry_mod.cash_and_carry(sp0, _G["spot0"], ["BTCUSDT", "ETHUSDT"], c["p"]["thr"], c["p"]["k"], cost_mult=2.0),
            "delay": carry_mod.cash_and_carry(sp1, _G["spot1"], ["BTCUSDT", "ETHUSDT"], c["p"]["thr"], c["p"]["k"]),
        }
    else:
        W = weights(c, sp0, ctx)
        sims = {
            "base": simulate(sp0, W, ctx["rank"], CostModel(), band=BAND),
            "stress": simulate(sp0, W, ctx["rank"], CostModel(mult=2.0), band=BAND),
            "delay": simulate(sp1, W, ctx["rank"], CostModel(), band=BAND),
        }
    out = {k: _summ(v, per) for k, v in sims.items()}
    out["_ret"] = sims["base"].ret
    out["_parts"] = np.stack([sims["base"].gross, sims["base"].funding, sims["base"].cost])
    return cid, out


def prepare(families: set[str], verbose: bool = True) -> None:
    t0 = time.time()
    sp0, sp1 = build_steps(24, 0, 0), build_steps(24, 0, 1)
    med, rank = liquidity(sp0)
    ctx = {"rank": rank, "med": med, "U": {n: universe(sp0, n, med=med) for n in (10, 20, 40)}, "pred": {}}
    _G.update(sp0=sp0, sp1=sp1, ctx=ctx)
    if verbose:
        print(f"panel {sp0.shape} listo en {time.time() - t0:.0f}s", flush=True)
    if "C2" in families:
        _G["spot0"] = build_steps(24, 0, 0, market="spot")
        _G["spot1"] = build_steps(24, 0, 1, market="spot")
    if "D" in families:
        ml_info = {}
        for n in (20, 40):
            X = ml_mod.build_features(sp0, ctx["U"][n], rank)
            for h in (1, 3):
                for null in (False, True):
                    t1 = time.time()
                    pred, info = ml_mod.walk_forward(sp0, ctx["U"][n], X, h, null=null)
                    ctx["pred"][(h, n, null)] = pred
                    per = periods(sp0)
                    ic = info["ic"]
                    row = {"fits": info["fits"],
                           **{f"ic_{k}": float(np.nanmean(ic[a:b])) for k, (a, b) in per.items()},
                           **{f"ic_t_{k}": float(np.nanmean(ic[a:b]) / (np.nanstd(ic[a:b]) / np.sqrt(max(1, np.isfinite(ic[a:b]).sum()))))
                              for k, (a, b) in per.items()}}
                    if not null and info["model"] is not None:
                        tr, m = info["last_train"]
                        row["importance"] = ml_mod.permutation_importance(info["model"], X[tr][m], info["y"][tr][m])
                        row["ic_series"] = [None if not np.isfinite(v) else round(float(v), 4) for v in ic]
                    ml_info[f"h{h}|N{n}|{'null' if null else 'real'}"] = row
                    if verbose:
                        print(f"  ML h{h} N{n} {'nulo' if null else 'real'}: {info['fits']} ajustes, IC IS {row['ic_IS']:+.4f} OOS {row['ic_OOS']:+.4f} ({time.time() - t1:.0f}s)", flush=True)
        _G["ml_info"] = ml_info


def choose(fam: str, cfgs: list[dict], res: dict) -> dict:
    """Aplica la regla pre-registrada a una familia."""
    ids = [c["id"] for c in cfgs if c["family"] == fam]
    sh = {i: res[i]["base"]["IS"].get("sharpe", -9) for i in ids}
    nb = {c["id"]: neighbors(c, cfgs) for c in cfgs if c["family"] == fam}
    plateau = {i: (np.mean([sh[j] for j in nb[i]]) if nb[i] else -9) for i in ids}
    cand = [i for i in ids if sh[i] > 0 and plateau[i] >= ACCEPT["plateau"] * sh[i]]
    pick = max(cand, key=lambda i: sh[i]) if cand else max(ids, key=lambda i: sh[i])
    r = res[pick]
    o, st, dl = r["base"]["OOS"], r["stress"]["OOS"], r["delay"]["OOS"]
    nb_oos = [res[j]["base"]["OOS"].get("sharpe", 0) for j in nb[pick]]
    checks = {
        "1_is_sharpe": bool(sh[pick] >= ACCEPT["is_sharpe"]),
        "2_oos_sharpe": bool(o.get("sharpe", -9) >= ACCEPT["oos_sharpe"] and o.get("total", -1) > 0),
        "3_oos_estres": bool(st.get("total", -1) > 0),
        "4_oos_demora": bool(dl.get("sharpe", -9) >= ACCEPT["delay_keep"] * o.get("sharpe", 0) and o.get("sharpe", 0) > 0),
        "5_vecinos_oos": bool(len(nb_oos) > 0 and float(np.median(nb_oos)) > 0),
    }
    return {"family": fam, "pick": pick, "plateau_ok": pick in cand, "is_sharpe": sh[pick], "plateau_mean": plateau[pick],
            "neighbors": nb[pick], "neighbors_oos_sharpe": nb_oos, "checks": checks, "accepted": bool(all(checks.values()) and pick in cand)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--families", default="A,B,C1,C2,D")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--out", default="results.json")
    a = ap.parse_args(argv)
    fams = set(a.families.split(","))
    t0 = time.time()
    prepare(fams)
    cfgs = [c for c in grid() if c["family"] in fams]
    if "D" in fams:                                   # control nulo: mismas 4 configs con objetivo mezclado
        cfgs += [{**c, "id": c["id"] + "|nulo", "family": "Dnull", "null": True} for c in grid() if c["family"] == "D"]
    _G["cfg"] = {c["id"]: {**c, "family": "D" if c["family"] == "Dnull" else c["family"]} for c in cfgs}
    with mp.get_context("fork").Pool(a.workers) as pool:
        raw = dict(pool.imap_unordered(_run_one, [c["id"] for c in cfgs]))
    rets = {k: v.pop("_ret") for k, v in raw.items()}
    parts = {k: v.pop("_parts") for k, v in raw.items()}
    real = [c for c in cfgs if c["family"] != "Dnull"]
    sel = {f: choose(f, real, raw) for f in sorted({c["family"] for c in real})}
    n_is = sum(1 for c in real if raw[c["id"]]["base"]["IS"].get("sharpe", -9) >= ACCEPT["is_sharpe"])
    n_both = sum(1 for c in real if raw[c["id"]]["base"]["IS"].get("sharpe", -9) >= ACCEPT["is_sharpe"]
                 and raw[c["id"]]["base"]["OOS"].get("sharpe", -9) >= ACCEPT["oos_sharpe"])
    sp0 = _G["sp0"]
    out = {"protocol": {"IS": IS, "OOS": OOS, "accept": ACCEPT, "kw": KW, "configs": len(real)},
           "panel": {"steps": int(sp0.shape[0]), "symbols": int(sp0.shape[1]), "t0": int(sp0.t[0]), "t1": int(sp0.t[-1])},
           "configs": raw, "selection": sel, "base_rate": {"pasan_IS": n_is, "pasan_IS_y_OOS": n_both, "total": len(real)},
           "ml": _G.get("ml_info", {})}
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    (RESULTS_DIR / a.out).write_text(json.dumps(out, indent=1, ensure_ascii=False, default=float))
    np.savez_compressed(DATA_DIR / "cache" / ("rets_" + a.out.replace(".json", ".npz")), t=sp0.t[:-1],
                        **{k.replace("|", "__"): v for k, v in rets.items()},
                        **{"P__" + k.replace("|", "__"): v for k, v in parts.items()})
    print(f"\n{len(real)} configuraciones en {time.time() - t0:.0f}s. Pasan IS: {n_is}; pasan IS y OOS: {n_both}")
    hdr = f"{'config':24s} {'IS Sh':>6s} {'IS CAGR':>8s} {'IS DD':>7s} | {'OOS Sh':>6s} {'OOS CAGR':>8s} {'OOS DD':>7s} {'estres':>7s} {'demora':>6s} {'rot/año':>7s}"
    print(hdr)
    for c in cfgs:
        r = raw[c["id"]]
        i, o = r["base"]["IS"], r["base"]["OOS"]
        if "sharpe" not in i or "sharpe" not in o:
            print(f"{c['id']:24s} sin datos suficientes")
            continue
        print(f"{c['id']:24s} {i['sharpe']:6.2f} {i['cagr']:8.1%} {i['maxdd']:7.1%} | {o['sharpe']:6.2f} {o['cagr']:8.1%} {o['maxdd']:7.1%} "
              f"{r['stress']['OOS']['cagr']:7.1%} {r['delay']['OOS']['sharpe']:6.2f} {o['turnover_yr']:7.0f}")
    print()
    for f, s in sel.items():
        print(f"familia {f}: elegida {s['pick']} (IS Sharpe {s['is_sharpe']:.2f}, plateau {'ok' if s['plateau_ok'] else 'NO'}) "
              f"checks {s['checks']} -> {'ACEPTADA' if s['accepted'] else 'rechazada'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
