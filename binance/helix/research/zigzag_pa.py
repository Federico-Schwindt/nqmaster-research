"""Anexo I del protocolo: réplica del script de TradingView "[RS]ZigZag PA Strategy V4.1" sobre SOLUSDT.

La regla, las variantes, los costos y la aceptación están en research/PROTOCOLO.md (anexo I) y se escribieron
antes de correr esto.

    python3 -m helix.research.zigzag_pa      # escribe research/zigzag_pa.json y research/ZIGZAG_PA.md
Necesita data/um_1m/SOLUSDT.npz, data/um_5m/SOLUSDT.npz y data/um_funding/SOLUSDT.npz
(python3 -m helix.data.archive --interval 1m --symbols SOLUSDT --since 2020-09, y lo mismo con 5m).

Variantes de la señal de 1 h:
  TV    el pivote de la hora H se ve desde la primera vela del gráfico de la hora H (Pine v1 en el histórico)
  REAL  el pivote de la hora H se ve desde la primera vela de la hora H+1 (lo más temprano posible en vivo)
  CHART useAltTF = false: zigzag sobre la propia vela del gráfico
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np
from numba import njit

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
OUT_JSON = ROOT / "research" / "zigzag_pa.json"
OUT_MD = ROOT / "research" / "ZIGZAG_PA.md"

H_MS = 3_600_000
D_MS = 86_400_000
START = np.datetime64("2020-09-14")
IS_END = np.datetime64("2024-01-01")
OOS_END = np.datetime64("2026-12-01")
FEE, SLIP = 0.0005, 0.0002            # taker 0,05 % + 2 pb por lado (escalón top 10)
EW, TP, SL = 0.236, 0.618, -0.236     # valores por defecto del script (meta 1)
VARIANTS = ("TV", "REAL", "CHART")
CANDIDATES = ("REAL", "CHART")
TFS = ("1m", "5m", "15m")
SEED, N_CUTS = 4242, 5
# Ronda 2, agregada después de ver el resultado: con 5 cortes el control R1 no detectó la fuga de TV en 15m
# (sí en 1m y 5m). Se repite con 200 cortes en 15m. No cambia el veredicto ni cuenta como validación.
R2_CUTS, R2_TF = 200, "15m"
TV_QTY = 10_000.0                     # 10.000 SOL fijos, como el script


# ---------------------------------------------------------------- datos

def load_tf(tf: str) -> dict:
    """Velas del perpetuo SOLUSDT en la temporalidad del gráfico, hasta 2026-11-30 inclusive."""
    src = {"1m": "um_1m", "5m": "um_5m", "15m": "um_5m"}[tf]
    d = np.load(DATA / src / "SOLUSDT.npz")
    t, o, h, l, c = (d[k] for k in ("t", "o", "h", "l", "c"))
    end = OOS_END.astype("datetime64[ms]").astype(np.int64)
    m = t < end
    t, o, h, l, c = t[m], o[m], h[m], l[m], c[m]
    if tf == "15m":
        t, o, h, l, c = resample(t, o, h, l, c, 900_000)
    return {"t": t, "o": o, "h": h, "l": l, "c": c}


def resample(t, o, h, l, c, period_ms: int):
    key = t // period_ms
    starts = np.flatnonzero(np.r_[True, key[1:] != key[:-1]])
    ends = np.r_[starts[1:], len(t)] - 1
    return (key[starts] * period_ms, o[starts], np.maximum.reduceat(h, starts),
            np.minimum.reduceat(l, starts), c[ends])


def load_funding() -> tuple[np.ndarray, np.ndarray]:
    f = np.load(DATA / "um_funding" / "SOLUSDT.npz")
    return f["t"].astype(np.int64), f["rate"].astype(np.float64)


# ---------------------------------------------------------------- lógica del script

@njit(cache=True)
def zigzag(o, h, l, c):
    """zigzag() del script, vela por vela. NaN donde no hay pivote."""
    n = len(c)
    zz = np.full(n, np.nan)
    dir_prev = 0
    for k in range(n):
        is_up = c[k] >= o[k]
        is_dn = c[k] <= o[k]
        direction = dir_prev
        if k > 0:
            up_prev = c[k - 1] >= o[k - 1]
            dn_prev = c[k - 1] <= o[k - 1]
            if up_prev and is_dn:
                direction = -1
            elif dn_prev and is_up:
                direction = 1
            if up_prev and is_dn and dir_prev != -1:
                zz[k] = max(h[k], h[k - 1])
            elif dn_prev and is_up and dir_prev != 1:
                zz[k] = min(l[k], l[k - 1])
        dir_prev = direction
    return zz


def hourly(bars: dict):
    """Velas de 1 h armadas con las velas del gráfico, e índice de la hora de cada vela."""
    t, o, h, l, c = bars["t"], bars["o"], bars["h"], bars["l"], bars["c"]
    hk = t // H_MS
    starts = np.flatnonzero(np.r_[True, hk[1:] != hk[:-1]])
    ends = np.r_[starts[1:], len(t)] - 1
    H = {"t": hk[starts] * H_MS, "o": o[starts], "h": np.maximum.reduceat(h, starts),
         "l": np.minimum.reduceat(l, starts), "c": c[ends]}
    hour_idx = np.repeat(np.arange(len(starts)), np.diff(np.r_[starts, len(t)]))
    first = np.zeros(len(t), bool)
    first[starts[1:]] = True          # change(time(tf)) != 0; en la primera vela del gráfico es na
    return H, hour_idx, first


def pivots(bars: dict, variant: str) -> np.ndarray:
    """La serie `sz` del script en la temporalidad del gráfico."""
    if variant == "CHART":
        return zigzag(bars["o"], bars["h"], bars["l"], bars["c"])
    H, hour_idx, first = hourly(bars)
    zzH = zigzag(H["o"], H["h"], H["l"], H["c"])
    sz = np.full(len(bars["t"]), np.nan)
    idx = np.flatnonzero(first)
    if variant == "TV":
        sz[idx] = zzH[hour_idx[idx]]                   # la hora que recién empieza, ya terminada
    elif variant == "REAL":
        sz[idx] = zzH[hour_idx[idx] - 1]               # la última hora cerrada
    else:
        raise ValueError(variant)
    return sz


@njit(cache=True)
def _r(num, den):
    return num / den if den != 0.0 else np.nan


@njit(cache=True)
def _in(v, lo, hi):
    return v >= lo and v <= hi


@njit(cache=True)
def any_pattern(xab, xad, abc, bcd):
    """Los 17 patrones del script (las razones son simétricas; el sentido se mira aparte)."""
    if _in(xab, 0.382, 0.5) and _in(abc, 0.382, 0.886) and _in(bcd, 1.618, 2.618) and xad <= 0.618 and xad <= 1.0:
        return True                                                                          # Bat (con su error)
    if _in(xab, 0.5, 0.886) and _in(abc, 1.0, 2.618) and _in(bcd, 1.618, 2.618) and _in(xad, 0.886, 1.0):
        return True                                                                          # Anti Bat
    if xab <= 0.382 and _in(abc, 0.382, 0.886) and _in(bcd, 2.0, 3.618) and xad <= 1.13:
        return True                                                                          # Alt Bat
    if xab <= 0.786 and _in(abc, 0.382, 0.886) and _in(bcd, 1.618, 2.618) and _in(xad, 1.27, 1.618):
        return True                                                                          # Butterfly
    if _in(xab, 0.236, 0.886) and _in(abc, 1.13, 2.618) and _in(bcd, 1.0, 1.382) and _in(xad, 0.5, 0.886):
        return True                                                                          # Anti Butterfly
    if _in(abc, 0.382, 0.886) and _in(bcd, 1.13, 2.618):
        return True                                                                          # AB=CD
    if _in(xab, 0.5, 0.618) and _in(abc, 0.382, 0.886) and _in(bcd, 1.13, 2.618) and _in(xad, 0.75, 0.875):
        return True                                                                          # Gartley
    if _in(xab, 0.5, 0.886) and _in(abc, 1.0, 2.618) and _in(bcd, 1.5, 5.0) and _in(xad, 1.0, 5.0):
        return True                                                                          # Anti Gartley
    if _in(xab, 0.5, 0.875) and _in(abc, 0.382, 0.886) and _in(bcd, 2.0, 5.0) and _in(xad, 1.382, 5.0):
        return True                                                                          # Crab
    if _in(xab, 0.25, 0.5) and _in(abc, 1.13, 2.618) and _in(bcd, 1.618, 2.618) and _in(xad, 0.5, 0.75):
        return True                                                                          # Anti Crab
    if _in(xab, 0.5, 0.875) and _in(abc, 1.13, 1.618) and _in(bcd, 1.27, 2.24) and _in(xad, 0.886, 1.13):
        return True                                                                          # Shark
    if _in(xab, 0.382, 0.875) and _in(abc, 0.5, 1.0) and _in(bcd, 1.25, 2.618) and _in(xad, 0.5, 1.25):
        return True                                                                          # Anti Shark
    if _in(xab, 1.13, 1.618) and _in(abc, 1.618, 2.24) and _in(bcd, 0.5, 0.625) and _in(xad, 0.0, 0.236):
        return True                                                                          # 5-O
    if _in(xab, 1.27, 1.618) and _in(abc, 0.0, 5.0) and _in(bcd, 1.27, 1.618) and _in(xad, 0.0, 5.0):
        return True                                                                          # Wolf
    if _in(xab, 2.0, 10.0) and _in(abc, 0.9, 1.1) and _in(bcd, 0.236, 0.88) and _in(xad, 0.9, 1.1):
        return True                                                                          # Hombro-cabeza-hombro
    if _in(xab, 0.382, 0.618) and _in(abc, 0.382, 0.618) and _in(bcd, 0.382, 0.618) and _in(xad, 0.236, 0.764):
        return True                                                                          # Triángulo contractivo
    if _in(xab, 1.236, 1.618) and _in(abc, 1.0, 1.618) and _in(bcd, 1.236, 2.0) and _in(xad, 2.0, 2.236):
        return True                                                                          # Triángulo expansivo
    return False


@njit(cache=True)
def decide(h, l, c, sz, ew, tp, sl):
    """Posición objetivo decidida al cierre de cada vela (se ejecuta en la apertura siguiente)."""
    n = len(c)
    tgt = np.zeros(n, np.int8)
    X = A = B = C = D = np.nan
    pos = 0
    for i in range(n):
        if not np.isnan(sz[i]):
            X, A, B, C, D = A, B, C, D, sz[i]
        buy = sel = bclose = sclose = False
        if not (np.isnan(C) or np.isnan(D)):
            rng = abs(D - C)
            up = D > C
            f_ew = D - rng * ew if up else D + rng * ew
            f_tp = D - rng * tp if up else D + rng * tp
            f_sl = D - rng * sl if up else D + rng * sl
            xab = _r(abs(B - A), abs(X - A))
            xad = _r(abs(A - D), abs(X - A))
            abc = _r(abs(B - C), abs(A - B))
            bcd = _r(abs(C - D), abs(B - C))
            pat = any_pattern(xab, xad, abc, bcd)
            buy = pat and D < C and c[i] <= f_ew
            sel = pat and D > C and c[i] >= f_ew
            bclose = h[i] >= f_tp or l[i] <= f_sl
            sclose = l[i] <= f_tp or h[i] >= f_sl
        if pos == 1:
            if sel:
                pos = -1
            elif bclose:
                pos = 0
        elif pos == -1:
            if buy:
                pos = 1
            elif sclose:
                pos = 0
        else:
            if buy:
                pos = 1
            elif sel:
                pos = -1
        tgt[i] = pos
    return tgt


@njit(cache=True)
def simulate(t, o, tgt, delay, fee, slip, f_t, f_rate):
    """Nocional fijo = 1 por operación. Devuelve resultado por vela y la lista de operaciones."""
    n = len(o)
    bar = np.zeros(n)
    cap = n // 2 + 2
    e_i = np.zeros(cap, np.int64)
    x_i = np.zeros(cap, np.int64)
    side = np.zeros(cap, np.int8)
    gross = np.zeros(cap)
    cost = np.zeros(cap)
    fund = np.zeros(cap)
    nt = 0
    cur = 0
    entry = 0.0
    fj = 0
    per_side = fee + slip
    for k in range(n):
        j = k - 1 - delay
        new = tgt[j] if j >= 0 else 0
        if new != cur:
            if cur != 0:
                ex_cost = per_side * o[k] / entry
                bar[k] -= ex_cost
                x_i[nt] = k
                gross[nt] = cur * (o[k] - entry) / entry
                cost[nt] += ex_cost
                nt += 1
            if new != 0:
                entry = o[k]
                e_i[nt] = k
                side[nt] = new
                gross[nt] = 0.0
                cost[nt] = per_side
                fund[nt] = 0.0
                bar[k] -= per_side
            cur = new
        if cur != 0 and k + 1 < n:
            bar[k] += cur * (o[k + 1] - o[k]) / entry
        while fj < len(f_t) and f_t[fj] < t[k]:
            fj += 1
        while fj < len(f_t) and (k + 1 >= n or f_t[fj] < t[k + 1]):
            if cur != 0:
                pay = cur * f_rate[fj] * o[k] / entry
                bar[k] -= pay
                fund[nt] -= pay
            fj += 1
    return bar, e_i[:nt], x_i[:nt], side[:nt], gross[:nt], cost[:nt], fund[:nt]


# ---------------------------------------------------------------- métricas

def run(bars: dict, variant: str, funding, delay: int = 0, cost_mult: float = 1.0, with_funding: bool = True):
    sz = pivots(bars, variant)
    tgt = decide(bars["h"], bars["l"], bars["c"], sz, EW, TP, SL)
    f_t, f_r = funding if with_funding else (np.zeros(0, np.int64), np.zeros(0))
    out = simulate(bars["t"], bars["o"], tgt, delay, FEE * cost_mult, SLIP * cost_mult, f_t, f_r)
    return sz, tgt, out


def daily(t, bar):
    day = (t // D_MS).astype(np.int64)
    d0 = int(START.astype("datetime64[D]").astype(np.int64))
    d1 = int(OOS_END.astype("datetime64[D]").astype(np.int64))
    s = np.bincount(day - d0, weights=bar, minlength=d1 - d0)[: d1 - d0]
    return np.arange(d0, d1), s


def period_mask(days, period):
    lo, hi = (START, IS_END) if period == "IS" else (IS_END, OOS_END)
    lo = int(lo.astype("datetime64[D]").astype(np.int64))
    hi = int(hi.astype("datetime64[D]").astype(np.int64))
    return (days >= lo) & (days < hi)


def stats(bars, out, period, H=None) -> dict:
    t = bars["t"]
    bar, e_i, x_i, side, gross, cost, fund = out
    days, r = daily(t, bar)
    m = period_mask(days, period)
    r = r[m]
    tm = period_mask(t[e_i] // D_MS, period)
    g, net = gross[tm], (gross - cost + fund)[tm]
    nd = int(m.sum())
    cum = np.cumsum(r)
    dd = float(np.max(np.maximum.accumulate(np.r_[0.0, cum])[1:] - cum)) if nd else 0.0
    pos, neg = net[net > 0].sum(), -net[net < 0].sum()
    res = {
        "dias": nd, "operaciones": int(tm.sum()),
        "ops_por_dia": round(float(tm.sum()) / nd, 2) if nd else 0.0,
        "winrate": round(float((net > 0).mean()), 4) if len(net) else None,
        "bruto_pb": round(float(g.mean()) * 1e4, 2) if len(g) else None,
        "neto_pb": round(float(net.mean()) * 1e4, 2) if len(net) else None,
        "pf": round(float(pos / neg), 3) if neg > 0 else None,
        "sharpe": round(float(r.mean() / r.std() * np.sqrt(365)), 2) if r.std() > 0 else 0.0,
        "ret_anual": round(float(r.mean() * 365), 4),
        "dd_max": round(dd, 4),
    }
    years = (t[e_i][tm] // D_MS).astype("datetime64[D]").astype("datetime64[Y]").astype(int) + 1970
    res["por_anio"] = {int(y): round(float(net[years == y].sum()), 4) for y in np.unique(years)}
    yrs = nd / 365.0
    res["tres_casos_ret_anual"] = {
        "edge_completo": round(float(net.sum()) / yrs, 4) if yrs else None,
        "bruto_x065": round(float((0.65 * g - cost[tm] + fund[tm]).sum()) / yrs, 4) if yrs else None,
        "edge_cero": round(float((-cost[tm] + fund[tm]).sum()) / yrs, 4) if yrs else None,
    }
    if H is not None and len(e_i):
        hk = t[e_i[tm]] // H_MS
        hpos = np.searchsorted(H["t"] // H_MS, hk)
        hpos = np.clip(hpos, 0, len(H["t"]) - 1)
        color = np.sign(H["c"][hpos] - H["o"][hpos])
        ok = color != 0
        res["acierta_color_hora"] = round(float((side[tm][ok] == color[ok]).mean()), 4) if ok.any() else None
    return res


def tv_dollars(bars, out) -> dict:
    """Lo que mostraría TradingView: 10.000 SOL fijos, sin comisión, por año (variante TV sin costos)."""
    _, e_i, x_i, side, gross, _, _ = out
    o = bars["o"]
    pnl = side * (o[x_i] - o[e_i]) * TV_QTY
    years = (bars["t"][e_i] // D_MS).astype("datetime64[D]").astype("datetime64[Y]").astype(int) + 1970
    return {int(y): round(float(pnl[years == y].sum()), 0) for y in np.unique(years)}


def no_future_control(bars: dict, variant: str, n_cuts: int = N_CUTS) -> dict:
    """R1: con los datos cortados, la señal antes del corte tiene que ser idéntica."""
    rng = np.random.default_rng(SEED)
    n = len(bars["t"])
    cuts = np.sort(rng.integers(n // 10, n - 1, n_cuts))
    sz_full = pivots(bars, variant)
    tgt_full = decide(bars["h"], bars["l"], bars["c"], sz_full, EW, TP, SL)
    rows = []
    for m in cuts:
        b = {k: v[:m] for k, v in bars.items()}
        sz = pivots(b, variant)
        tgt = decide(b["h"], b["l"], b["c"], sz, EW, TP, SL)
        a, f = sz, sz_full[:m]
        d_sz = int(np.sum(~((np.isnan(a) & np.isnan(f)) | (a == f))))
        d_tgt = int(np.sum(tgt != tgt_full[:m]))
        rows.append({"corte": str(np.datetime64(int(bars["t"][m]), "ms")), "dif_pivotes": d_sz, "dif_posicion": d_tgt})
    bad = sum(r["dif_pivotes"] > 0 or r["dif_posicion"] > 0 for r in rows)
    return {"cortes": rows if n_cuts == N_CUTS else [], "n_cortes": len(rows), "cortes_con_diferencias": int(bad),
            "limpio": bad == 0}


# ---------------------------------------------------------------- veredicto y reporte

def verdict(res: dict) -> dict:
    v = {}
    for var in CANDIDATES:
        pos_tfs = sum(res[var][tf]["OOS"]["ret_anual"] > 0 for tf in TFS)
        for tf in TFS:
            r = res[var][tf]
            s_oos = r["OOS"]["sharpe"]
            c = {
                "1_is_sharpe_ge_1": r["IS"]["sharpe"] >= 1.0,
                "2_oos_sharpe_ge_05_y_ret_pos": s_oos >= 0.5 and r["OOS"]["ret_anual"] > 0,
                "3_oos_costos_x2_ret_pos": r["OOS_costos_x2"]["ret_anual"] > 0,
                "4_oos_demora_ge_70pct": s_oos > 0 and r["OOS_demora"]["sharpe"] >= 0.7 * s_oos,
                "5_oos_pos_en_2_de_3_tf": pos_tfs >= 2,
            }
            v[f"{var}|{tf}"] = {"condiciones": c, "pasa": all(c.values())}
    return v


def fmt(x, pct=False, nd=2):
    if x is None:
        return "—"
    if pct:
        return f"{x * 100:,.1f} %".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{x:,.{nd}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def write_md(res: dict) -> str:
    L = ["# Anexo I: script \"ZigZag PA Strategy V4.1\" de TradingView sobre SOLUSDT",
         "",
         "Generado por `python3 -m helix.research.zigzag_pa`. Protocolo: `research/PROTOCOLO.md`, anexo I (escrito "
         "y commiteado antes de calcular). Nocional fijo igual al capital en cada operación; comisión taker 0,05 % + "
         "2 pb de slippage por lado y funding real, salvo donde dice \"sin costos\". IS 2020-09-14 → 2023-12-31, "
         "OOS 2024-01-01 → 2026-11-30. Retornos y caídas en % del nocional, sumados sin interés compuesto: "
         "una cifra peor que −100 % quiere decir que la cuenta se habría vaciado antes.",
         "", "## Veredicto", ""]
    passed = [k for k, v in res["veredicto"].items() if v["pasa"]]
    L.append(f"**{len(passed)} de {len(res['veredicto'])} candidatas pasan.** " +
             ("Pasan: " + ", ".join(passed) + "." if passed else "No hay bot que construir con este script."))
    L += ["", "| Candidata | 1 IS Sharpe ≥ 1 | 2 OOS Sharpe ≥ 0,5 y > 0 | 3 costos × 2 | 4 demora | 5 2 de 3 TF | Pasa |",
          "|---|---|---|---|---|---|---|"]
    for k, v in res["veredicto"].items():
        c = list(v["condiciones"].values())
        L.append(f"| {k} | " + " | ".join("sí" if x else "no" for x in c) + f" | **{'sí' if v['pasa'] else 'no'}** |")
    L += ["", "## Resultados", "",
          "| Variante | Gráfico | Período | Ops | Ops/día | Winrate | Bruto pb | Neto pb | PF | Sharpe | Ret. anual | Caída máx. | Acierta color de la hora |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for var in VARIANTS:
        for tf in TFS:
            for per in (["IS", "OOS", "IS_sin_costos", "OOS_sin_costos"] if var == "TV" else ["IS", "OOS"]):
                r = res[var][tf][per]
                L.append(f"| {var} | {tf} | {per.replace('_', ' ')} | {r['operaciones']} | {fmt(r['ops_por_dia'])} | "
                         f"{fmt(r['winrate'], True)} | {fmt(r['bruto_pb'])} | {fmt(r['neto_pb'])} | {fmt(r['pf'])} | "
                         f"{fmt(r['sharpe'])} | {fmt(r['ret_anual'], True)} | {fmt(r['dd_max'], True)} | "
                         f"{fmt(r.get('acierta_color_hora'), True)} |")
    L += ["", "Robustez de las candidatas (OOS):", "",
          "| Candidata | Sharpe OOS | Sharpe con costos × 2 | Ret. anual con costos × 2 | Sharpe con demora de una vela |",
          "|---|---|---|---|---|"]
    for var in CANDIDATES:
        for tf in TFS:
            r = res[var][tf]
            L.append(f"| {var}|{tf} | {fmt(r['OOS']['sharpe'])} | {fmt(r['OOS_costos_x2']['sharpe'])} | "
                     f"{fmt(r['OOS_costos_x2']['ret_anual'], True)} | {fmt(r['OOS_demora']['sharpe'])} |")
    L += ["", "Tres casos, retorno anual OOS sobre el nocional (edge completo / bruto × 0,65 / edge cero = solo costos):", ""]
    for var in CANDIDATES:
        for tf in TFS:
            tc = res[var][tf]["OOS"]["tres_casos_ret_anual"]
            L.append(f"- {var}|{tf}: {fmt(tc['edge_completo'], True)} / {fmt(tc['bruto_x065'], True)} / "
                     f"{fmt(tc['edge_cero'], True)}")
    L += ["", "## Lo que mostraría TradingView", "",
          "Variante `TV` sin costos, con 10.000 SOL fijos por operación como el script, en dólares por año "
          "(capital declarado: $100.000):", ""]
    for tf in TFS:
        L.append(f"- {tf}: " + ", ".join(f"{y}: ${fmt(v, nd=0)}" for y, v in res["TV"][tf]["dolares_tv"].items()))
    L += ["", "## Controles", "",
          "R1, sin futuro (señales con los datos cortados en 5 fechas al azar contra la serie completa; "
          "tiene que dar limpio en `REAL` y `CHART` y fallar en `TV`):", ""]
    for var in VARIANTS:
        for tf in TFS:
            ctl = res["control_R1"][var][tf]
            difs = ", ".join(f"{r['dif_pivotes']}/{r['dif_posicion']}" for r in ctl["cortes"])
            L.append(f"- {var}|{tf}: {'limpio' if ctl['limpio'] else 'usa datos del futuro'} "
                     f"(diferencias pivotes/posición por corte: {difs})")
    L += ["", f"R1 ronda 2 (agregada después de ver que con 5 cortes `TV|15m` salió limpio; no cambia el veredicto): "
          f"{R2_CUTS} cortes al azar en {R2_TF}.", ""]
    for var in VARIANTS:
        ctl = res["control_R1_ronda2"][var]
        L.append(f"- {var}|{R2_TF}: {ctl['cortes_con_diferencias']} de {ctl['n_cortes']} cortes con diferencias "
                 f"({'limpio' if ctl['limpio'] else 'usa datos del futuro'})")
    L += ["", "R2 está en la columna \"Acierta color de la hora\": la fracción de operaciones que van en el sentido "
          "del color con que cierra la hora en que se entra.", ""]
    return "\n".join(L) + "\n"


def main(argv=None) -> int:
    t0 = time.time()
    funding = load_funding()
    res = {"protocolo": "research/PROTOCOLO.md, anexo I", "costos": {"fee": FEE, "slip": SLIP},
           "parametros": {"ew": EW, "tp": TP, "sl": SL}}
    ctl = {}
    for tf in TFS:
        bars = load_tf(tf)
        H, _, _ = hourly(bars)
        print(f"{tf}: {len(bars['t']):,} velas", flush=True)
        for var in VARIANTS:
            res.setdefault(var, {})[tf] = r = {}
            _, _, out = run(bars, var, funding)
            r["IS"], r["OOS"] = stats(bars, out, "IS", H), stats(bars, out, "OOS", H)
            if var == "TV":
                _, _, out0 = run(bars, var, funding, cost_mult=0.0, with_funding=False)
                r["IS_sin_costos"], r["OOS_sin_costos"] = stats(bars, out0, "IS", H), stats(bars, out0, "OOS", H)
                r["dolares_tv"] = tv_dollars(bars, out0)
            else:
                _, _, out2 = run(bars, var, funding, cost_mult=2.0)
                _, _, outd = run(bars, var, funding, delay=1)
                r["OOS_costos_x2"], r["OOS_demora"] = stats(bars, out2, "OOS"), stats(bars, outd, "OOS")
            ctl.setdefault(var, {})[tf] = no_future_control(bars, var)
            print(f"  {var}: IS Sharpe {r['IS']['sharpe']}, OOS Sharpe {r['OOS']['sharpe']}, "
                  f"R1 {'limpio' if ctl[var][tf]['limpio'] else 'futuro'}  {time.time() - t0:.0f}s", flush=True)
    res["control_R1"] = ctl
    b15 = load_tf(R2_TF)
    res["control_R1_ronda2"] = {var: no_future_control(b15, var, R2_CUTS) for var in VARIANTS}
    res["veredicto"] = verdict(res)
    OUT_JSON.write_text(json.dumps(res, indent=1, ensure_ascii=False))
    OUT_MD.write_text(write_md(res))
    print(f"listo en {time.time() - t0:.0f}s -> {OUT_JSON.name}, {OUT_MD.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
