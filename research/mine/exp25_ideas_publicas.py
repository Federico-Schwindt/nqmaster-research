"""Experimento 25 (plan: docs/PLAN_2026-12-13_exp25.md, commiteado antes de calcular).

C1  ORB de 5 minutos de Zarattini y Aziz (2023), reglas exactas: color de 09:30-09:34, entrada 09:35, stop en el extremo opuesto, objetivo 10 R o cierre.
C2  Semanas pares del ciclo FOMC (Cieslak, Morse y Vissing-Jorgensen 2019) como filtro: sin cortos en semanas 0, 2, 4 y 6.
C3  Compra nocturna después de un día RTH bajista (Boyarchenko, Larsen y Whelan 2023): 18:00 -> 02:59 ET, sin stop.

Detalles de implementación fijados antes de ver resultados (solo cobertura de datos):
  - C3 entra en la apertura de la primera vela de la sesión siguiente si esa vela es anterior a las 19:00 ET (en el CFD la sesión
    abre entre 18:00 y 18:07 en el 15 % de los días). Sale al cierre de la última vela de esa sesión con hora <= 02:59.
  - Las semanas FOMC se cuentan en días con sesión RTH de nqdb.npz (y días hábiles lunes a viernes después de su última fecha).
  - En el portafolio (regla 3) el módulo no opera los días FOMC, igual que NQMaster (ultra_d4 tiene 1 operación en día FOMC de 7.573).
  - C2 reconstruye el portafolio desde las operaciones previas al conflict_filter: sacar un corto puede liberar un largo que antes
    quedaba bloqueado, como pasaría en NinjaTrader.
Uso (desde research/mine):  python3 exp25_ideas_publicas.py
Escribe exp25_ideas_publicas.json. Informe a mano: docs/experimentos/25_ideas_publicas.md."""
import os, sys, json, pickle, numpy as np, pandas as pd
from numba import njit
sys.path.insert(0, "."); sys.path.insert(0, "..")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
TICK = 0.25
NORM = 0.00345                        # costo normalizado del protocolo: 0,345 % del ATR diario por operación
T1 = (20201015, 20231231); T2 = (20240101, 20261231)
PER = {"IS": ("nq_1m.npz", 20200102, 20231231), "C24": ("nq_1m.npz", 20240101, 20260925), "REAL": ("mnq_fut.npz", 20240102, 20260928),
       "REG": ("nqdb.npz", 20100607, 20191231)}


# ---------------------------------------------------------------- datos

class Bars:
    """Velas de 1 minuto con lo mínimo: o h l c om dayid date, índices de sesión y ATR de ict.day_levels."""
    def __init__(self, name):
        from core import load
        z = load(name); self.name = name
        self.pv = 5.0 if self.name.startswith(("es_", "mes")) else 2.0; self.comm = 1.9
        self.o, self.h, self.l, self.c = [np.ascontiguousarray(z[k], dtype=np.float64) for k in "ohlc"]
        self.om = np.ascontiguousarray(z["om"], dtype=np.int64); self.day = np.ascontiguousarray(z["dayid"], dtype=np.int64)
        self.date = np.ascontiguousarray(z["date"], dtype=np.int64); self.sm = (self.om - 1080) % 1440
        self.n = len(self.c); self.nd = int(self.day.max()) + 1
        idx = np.arange(self.n)
        self.ds = np.full(self.nd, -1, np.int64); self.de = np.full(self.nd, -1, np.int64)
        f = pd.Series(idx).groupby(self.day).first(); l = pd.Series(idx).groupby(self.day).last()
        self.ds[f.index] = f.values; self.de[l.index] = l.values
        self.daydate = np.zeros(self.nd, np.int64); self.daydate[l.index] = self.date[l.values]
        self.raw = z
        self._atr = None

    @property
    def atr(self):
        if self._atr is None:
            from ict import day_levels
            self._atr = day_levels(self.raw)[1].astype(np.float64)
        return self._atr


# ---------------------------------------------------------------- señales (solo usan velas hasta la vela de la señal)

@njit(cache=True)
def c1_signals(o, h, l, c, om, ds, de):
    """Por sesión: (sesión, i_señal = vela 09:34, d, stop). La vela 09:35 tiene que ser la siguiente."""
    nd = len(ds); out = np.zeros((nd, 4)); k = 0
    for s in range(nd):
        a = ds[s]; b = de[s]
        if a < 0: continue
        i0 = -1
        for i in range(a, b + 1):
            if om[i] == 570:
                i0 = i; break
        if i0 < 0 or i0 + 4 > b: continue
        ok = True
        for j in range(5):
            if om[i0 + j] != 570 + j: ok = False
        if not ok: continue
        op = o[i0]; cl = c[i0 + 4]
        hi = h[i0]; lo = l[i0]
        for j in range(1, 5):
            hi = max(hi, h[i0 + j]); lo = min(lo, l[i0 + j])
        if cl > op: d = 1; st = lo
        elif cl < op: d = -1; st = hi
        else: continue
        out[k, 0] = s; out[k, 1] = i0 + 4; out[k, 2] = d; out[k, 3] = st; k += 1
    return out[:k]


@njit(cache=True)
def c3_signals(o, c, om, ds, de):
    """Por sesión: (sesión, i_señal = última vela RTH <= 15:59) si cierre < apertura de 09:30."""
    nd = len(ds); out = np.zeros((nd, 2)); k = 0
    for s in range(nd):
        a = ds[s]; b = de[s]
        if a < 0: continue
        i0 = -1; i1 = -1
        for i in range(a, b + 1):
            if om[i] == 570 and i0 < 0: i0 = i
            if om[i] >= 570 and om[i] <= 959: i1 = i
        if i0 < 0 or i1 < 0: continue
        if c[i1] < o[i0]:
            out[k, 0] = s; out[k, 1] = i1; k += 1
    return out[:k]


# ---------------------------------------------------------------- máquinas de estados (numba)

@njit(cache=True)
def c1_run(o, h, l, c, om, ds, de, sig, slip, R_mult):
    """Una operación por sesión. Columnas: sesión, i_entrada, i_salida, d, entrada, salida, puntos netos de slip, puntos brutos, motivo."""
    out = np.zeros((len(sig), 9)); k = 0
    for q in range(len(sig)):
        s = int(sig[q, 0]); i = int(sig[q, 1]); d = int(sig[q, 2]); st = sig[q, 3]
        e = i + 1
        if e > de[s] or om[e] != 575: continue
        ent0 = o[e]; R = d * (ent0 - st)
        if R <= 0: continue
        tg = ent0 + d * R_mult * R
        x = -1; px0 = 0.0; why = 0
        last = -1
        for j in range(e, de[s] + 1):
            if om[j] > 959: break
            last = j
            if d == 1:
                if j > e and o[j] <= st: x = j; px0 = o[j]; why = 1; break
                if l[j] <= st: x = j; px0 = st; why = 1; break
                if j > e and o[j] >= tg: x = j; px0 = o[j]; why = 2; break
                if h[j] >= tg: x = j; px0 = tg; why = 2; break
            else:
                if j > e and o[j] >= st: x = j; px0 = o[j]; why = 1; break
                if h[j] >= st: x = j; px0 = st; why = 1; break
                if j > e and o[j] <= tg: x = j; px0 = o[j]; why = 2; break
                if l[j] <= tg: x = j; px0 = tg; why = 2; break
        if x < 0:
            if last < 0: continue
            x = last; px0 = c[last]; why = 3
        out[k, 0] = s; out[k, 1] = e; out[k, 2] = x; out[k, 3] = d
        out[k, 4] = ent0 + d * slip; out[k, 5] = px0 - d * slip
        out[k, 6] = d * ((px0 - d * slip) - (ent0 + d * slip)); out[k, 7] = d * (px0 - ent0); out[k, 8] = why; k += 1
    return out[:k]


@njit(cache=True)
def c3_run(o, c, om, sm, ds, de, sig, slip):
    """Largo desde la primera vela de la sesión siguiente (antes de las 19:00) hasta el cierre de la última vela <= 02:59."""
    out = np.zeros((len(sig), 9)); k = 0
    nd = len(ds)
    for q in range(len(sig)):
        s = int(sig[q, 0]); t = s + 1
        if t >= nd or ds[t] < 0: continue
        e = ds[t]
        if sm[e] >= 60: continue
        x = -1
        for j in range(e, de[t] + 1):
            if sm[j] > 539: break
            x = j
        if x < 0: continue
        out[k, 0] = t; out[k, 1] = e; out[k, 2] = x; out[k, 3] = 1
        out[k, 4] = o[e] + slip; out[k, 5] = c[x] - slip
        out[k, 6] = (c[x] - slip) - (o[e] + slip); out[k, 7] = c[x] - o[e]; out[k, 8] = 3; k += 1
    return out[:k]


def trades(B, cand, slip=TICK):
    if cand == "C1":
        sig = c1_signals(B.o, B.h, B.l, B.c, B.om, B.ds, B.de)
        A = c1_run(B.o, B.h, B.l, B.c, B.om, B.ds, B.de, sig, slip, 10.0)
    else:
        sig = c3_signals(B.o, B.c, B.om, B.ds, B.de)
        A = c3_run(B.o, B.c, B.om, B.sm, B.ds, B.de, sig, slip)
    fi = A[:, 1].astype(np.int64); xi = A[:, 2].astype(np.int64); s = A[:, 0].astype(np.int64)
    df = pd.DataFrame(dict(sess=s, date=B.daydate[s], fi=fi, xi=xi, d=A[:, 3].astype(int), ent=A[:, 4], ext=A[:, 5],
                           pts=A[:, 6], gross=A[:, 7], why=A[:, 8].astype(int)))
    df["usd"] = df.pts * B.pv - B.comm
    df["tin"] = B.sm[fi]; df["tout"] = B.sm[xi] + 1
    return df


# ---------------------------------------------------------------- versión independiente en Python puro (control)

def py_trade(B, cand, s, slip=TICK):
    """Recalcula la operación de la sesión s (C1) o de la señal en la sesión s (C3) recorriendo velas con listas de Python."""
    a, b = int(B.ds[s]), int(B.de[s])
    rows = [(i, B.om[i], B.o[i], B.h[i], B.l[i], B.c[i]) for i in range(a, b + 1)]
    bym = {r[1]: r for r in rows}
    if cand == "C1":
        if any(m not in bym for m in range(570, 576)): return None
        if [bym[m][0] for m in range(570, 576)] != list(range(bym[570][0], bym[570][0] + 6)): return None
        first = [bym[m] for m in range(570, 575)]
        op, cl = first[0][2], first[-1][5]
        hi, lo = max(r[3] for r in first), min(r[4] for r in first)
        if cl == op: return None
        d = 1 if cl > op else -1; st = lo if d == 1 else hi
        e = bym[575]; ent = e[2]; R = d * (ent - st)
        if R <= 0: return None
        tg = ent + d * 10 * R
        seq = [r for r in rows if r[0] >= e[0] and r[1] <= 959]
        for r in seq:
            i, m, oo, hh, ll, cc = r
            first_bar = i == e[0]
            adverse_open = (oo <= st) if d == 1 else (oo >= st)
            touch_stop = (ll <= st) if d == 1 else (hh >= st)
            fav_open = (oo >= tg) if d == 1 else (oo <= tg)
            touch_tg = (hh >= tg) if d == 1 else (ll <= tg)
            if not first_bar and adverse_open: return (e[0], i, d, d * ((oo - d * slip) - (ent + d * slip)))
            if touch_stop: return (e[0], i, d, d * ((st - d * slip) - (ent + d * slip)))
            if not first_bar and fav_open: return (e[0], i, d, d * ((oo - d * slip) - (ent + d * slip)))
            if touch_tg: return (e[0], i, d, d * ((tg - d * slip) - (ent + d * slip)))
        r = seq[-1]
        return (e[0], r[0], d, d * ((r[5] - d * slip) - (ent + d * slip)))
    if 570 not in bym: return None
    rth = [r for r in rows if 570 <= r[1] <= 959]
    if not (rth[-1][5] < bym[570][2]): return None
    t = s + 1
    if t >= B.nd or B.ds[t] < 0: return None
    e = int(B.ds[t])
    if B.sm[e] >= 60: return None
    nxt = [(i, B.sm[i]) for i in range(e, int(B.de[t]) + 1)]
    # el recorte tiene que ser un prefijo: la primera vela con sm > 539 corta la búsqueda
    cut = next((k for k, (i, m) in enumerate(nxt) if m > 539), len(nxt))
    xs = [i for i, m in nxt[:cut]]
    if not xs: return None
    x = xs[-1]
    return (e, x, 1, (B.c[x] - slip) - (B.o[e] + slip))


# ---------------------------------------------------------------- estadísticas

def pf(u):
    u = np.asarray(u, float); l = -u[u < 0].sum()
    return float(u[u > 0].sum() / l) if l > 0 else float("nan")

def summary(df, col="usd"):
    u = df[col].to_numpy()
    return dict(n=int(len(u)), pf=round(pf(u), 3), wr=round(float(100 * (u > 0).mean()), 1) if len(u) else None,
                net=round(float(u.sum()), 1), avg=round(float(u.mean()), 2) if len(u) else None)

def per_slice(df, lo, hi): return df[(df.date >= lo) & (df.date <= hi)]

def standalone(cand, cache):
    res = {}
    for per, (f, lo, hi) in PER.items():
        B = cache[f]
        if per == "REG":
            df = per_slice(trades(B, cand, slip=0.0), lo, hi).copy()
            A = B.atr[df.sess.to_numpy()]
            ok = A > 0
            df = df[ok].copy(); df["norm"] = (df.gross - NORM * A[ok]) / A[ok] * 100
            res[per] = summary(df, "norm")
        else:
            res[per] = summary(per_slice(trades(B, cand), lo, hi))
            res[per + "_stress"] = summary(per_slice(trades(B, cand, slip=TICK + 4 * TICK), lo, hi))
    return res


# ---------------------------------------------------------------- portafolio (regla 3)

@njit(cache=True)
def conflict_keep(date, tin, tout, d, alive):
    """Igual que wrq_port.conflict_filter sobre filas ordenadas por (date, tin) estable; alive = filas candidatas."""
    n = len(date); keep = np.zeros(n, np.bool_)
    i = 0
    while i < n:
        j = i
        while j < n and date[j] == date[i]: j += 1
        kt = np.zeros(j - i); kd = np.zeros(j - i, np.int64); m = 0
        for r in range(i, j):
            if not alive[r]: continue
            bad = False
            for q in range(m):
                if kt[q] > tin[r] and kd[q] == -d[r]: bad = True; break
            if bad: continue
            kt[m] = tout[r]; kd[m] = d[r]; m += 1; keep[r] = True
        i = j
    return keep

def raw_set(name):
    """Operaciones de research_set(name) antes del conflict_filter, en el mismo orden."""
    if name == "ultra_d4":
        X = pickle.load(open("six_ultra6_trades.pkl", "rb"))["Ultra6"][["date", "mod", "tin", "tout", "d", "u", "w"]].copy()
        X = X[~X["mod"].isin(["CA04V", "GD03", "ENG26", "LATEFH"])]
    else:
        X = pickle.load(open("six_ultra6_trades_mnq.pkl", "rb"))["Ultra6"][["date", "mod", "tin", "tout", "d", "u", "w"]].copy()
    return X.sort_values(["date", "tin"]).reset_index(drop=True)

def keep_of(X, alive=None):
    a = np.ones(len(X), np.bool_) if alive is None else np.asarray(alive, np.bool_)
    return conflict_keep(X.date.to_numpy(np.int64), X.tin.to_numpy(np.float64), X.tout.to_numpy(np.float64), X.d.to_numpy(np.int64), a)

def pstats(X, days):
    x = (X.u * X.w).groupby(X.date).sum().reindex(days).fillna(0.0).to_numpy()
    mon = pd.Series(x, index=days).groupby(days // 100).sum(); eq = np.cumsum(x)
    return dict(sharpe=round(float(x.mean() / x.std() * np.sqrt(252)), 3), maxdd=round(float((np.maximum.accumulate(eq) - eq).max()), 1),
                worst_month=round(float(mon.min()), 1), net=round(float(x.sum()), 1))

def rule3_ok(b, n):
    return bool(n["sharpe"] > b["sharpe"] and n["maxdd"] <= 1.05 * b["maxdd"] and n["worst_month"] >= b["worst_month"] - 0.05 * abs(b["worst_month"]))

def trade_days(B, lo, hi, fomc):
    dd = np.array(sorted(set(B.daydate[B.ds >= 0][[np.any((B.om[B.ds[s]:B.de[s] + 1] >= 570) & (B.om[B.ds[s]:B.de[s] + 1] <= 959)) for s in np.where(B.ds >= 0)[0]]])))
    return dd[(dd >= lo) & (dd <= hi) & ~np.isin(dd, fomc)]


# ---------------------------------------------------------------- C2: semanas del ciclo FOMC

def fomc_week(dates, fomc, cal):
    """Semana del ciclo FOMC de cada fecha (Cieslak et al.): 0 = t-1..t+3, k = t+5k-1..t+5k+3, -1 = t-6..t-2, >6 -> 7.
    cal = días hábiles ordenados (posiciones); fomc = fechas de anuncio."""
    pos = {d: i for i, d in enumerate(cal)}
    fp = np.array(sorted(pos[f] for f in fomc if f in pos))
    out = {}
    for d in dates:
        if d not in pos: out[d] = None; continue
        p = pos[d]
        j = np.searchsorted(fp, p, side="left")             # próxima reunión con t >= p
        nxt = fp[j] if j < len(fp) else None
        # t-1 y t son la semana 0 de esa reunión; t-6..t-2, la semana -1
        if nxt is not None and nxt - p <= 1:
            out[d] = 0; continue
        if nxt is not None and 2 <= nxt - p <= 6:
            out[d] = -1; continue
        i_prev = np.searchsorted(fp, p, side="right") - 1
        if i_prev < 0: out[d] = None; continue
        off = p - fp[i_prev]
        w = (off + 1) // 5
        out[d] = 7 if w > 6 else int(w)
    return out

def c2_eval(X, days, fomc_dates, cal, null_n=1000, seed=2025):
    """X = operaciones previas al conflict_filter del período, ordenadas por (date, tin)."""
    k0 = keep_of(X); base = X[k0]
    wk = fomc_week(sorted(set(X.date)), fomc_dates, cal)
    even = X.date.map(lambda d: wk.get(d) in (0, 2, 4, 6)).to_numpy()
    drop = even & (X.d.to_numpy() < 0)
    k1 = keep_of(X, ~drop); filt = X[k1]
    b, f = pstats(base, days), pstats(filt, days)
    removed = X[k0 & drop]; added = X[k1 & ~k0]
    res = dict(base=b, filt=f, rule3=rule3_ok(b, f), n_drop_raw=int(drop.sum()), n_removed=int(len(removed)),
               removed_sum=round(float((removed.u * removed.w).sum()), 1), n_added=int(len(added)), added_sum=round(float((added.u * added.w).sum()), 1))
    if null_n:
        rng = np.random.default_rng(seed); shorts = np.where(X.d.to_numpy() < 0)[0]; nd = int(drop.sum())
        gains = np.zeros(null_n)
        for r in range(null_n):
            al = np.ones(len(X), np.bool_); al[rng.choice(shorts, nd, replace=False)] = False
            gains[r] = pstats(X[keep_of(X, al)], days)["sharpe"] - b["sharpe"]
        obs = f["sharpe"] - b["sharpe"]
        res["null"] = dict(obs_gain=round(obs, 3), p90=round(float(np.percentile(gains, 90)), 3), pctile=round(float(100 * (gains < obs).mean()), 1),
                           mean=round(float(gains.mean()), 3))
    return res, wk


# ---------------------------------------------------------------- controles

def no_future(cand, B, rng, n=100):
    """Las señales con los datos cortados justo después de la vela de la señal son las mismas que con la serie completa."""
    if cand == "C1": sig = c1_signals(B.o, B.h, B.l, B.c, B.om, B.ds, B.de)
    else: sig = c3_signals(B.o, B.c, B.om, B.ds, B.de)
    pick = rng.choice(len(sig), min(n, len(sig)), replace=False); bad = 0
    for q in pick:
        s, i = int(sig[q, 0]), int(sig[q, 1]); u = i + 1
        o, h, l, c, om = B.o[:u], B.h[:u], B.l[:u], B.c[:u], B.om[:u]
        ds = B.ds.copy(); de = np.minimum(B.de, i); ds[s + 1:] = -1; de[s + 1:] = -1
        if cand == "C1":
            t = c1_signals(o, h, l, c, om, ds[:s + 1], de[:s + 1]); row = t[t[:, 0] == s]
            if len(row) != 1 or row[0, 2] != sig[q, 2] or row[0, 3] != sig[q, 3] or row[0, 1] != i: bad += 1
        else:
            t = c3_signals(o, c, om, ds[:s + 1], de[:s + 1]); row = t[t[:, 0] == s]
            if len(row) != 1 or row[0, 1] != i: bad += 1
    return dict(checked=int(len(pick)), mismatches=int(bad))

def twin(cand, B, df, rng, n=200):
    """Máquina independiente en Python puro sobre sesiones al azar (con y sin operación)."""
    sess = np.where(B.ds >= 0)[0]; pick = rng.choice(sess, min(n, len(sess)), replace=False)
    bad = 0; both = 0
    for s in pick:
        p = py_trade(B, cand, int(s))
        if cand == "C1": row = df[df.sess == s]
        else: row = df[df.sess == s + 1]
        if p is None and len(row) == 0: continue
        if p is None or len(row) != 1: bad += 1; continue
        r = row.iloc[0]; both += 1
        if (int(r.fi), int(r.xi), int(r.d)) != (p[0], p[1], p[2]) or abs(r.pts - p[3]) > 1e-9: bad += 1
    return dict(sessions=int(len(pick)), with_trade=int(both), mismatches=int(bad))


# ---------------------------------------------------------------- informe

def fmt_pf(x): return "—" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x:.2f}".replace(".", ",")
def fmt_n(x): return f"{x:,.0f}".replace(",", ".")
def fmt_s(x): return f"{x:.2f}".replace(".", ",")

def verdict_c13(st, port):
    c1 = all(st[p]["pf"] >= 1.2 and st[p]["n"] >= 50 for p in ("IS", "C24", "REAL"))
    c2 = all(st[p + "_stress"]["pf"] >= 1.1 for p in ("IS", "C24", "REAL"))
    c3 = st["REG"]["pf"] >= 1.1
    c4 = port["T1"]["ok"] and port["T2"]["ok"]
    return dict(pf_3sets=c1, stress=c2, regime=c3, rule3=c4, passes=bool(c1 and c2 and c3 and c4))

def verdict_c2(r):
    a = r["ultra_d4_T1"]["rule3"] and r["ultra_d4_T2"]["rule3"] and r["ultra_d4_mnq"]["rule3"]
    b = r["ultra_d4_T1"]["removed_sum"] < 0 and r["ultra_d4_T2"]["removed_sum"] < 0
    c = all(r[k]["null"]["obs_gain"] > r[k]["null"]["p90"] for k in ("ultra_d4_T1", "ultra_d4_T2"))
    return dict(rule3=bool(a), removed_negative=bool(b), null=bool(c), passes=bool(a and b and c))


if __name__ == "__main__":
    from news import NEWS
    FOMC = sorted(NEWS["FOMC"])
    cache = {f: Bars(f) for f in ("nq_1m.npz", "mnq_fut.npz", "nqdb.npz")}
    out = {"plan": "docs/PLAN_2026-12-13_exp25.md"}
    rng = np.random.default_rng(2025)
    DB = cache["nqdb.npz"]
    daysT = {"T1": trade_days(DB, *T1, FOMC), "T2": trade_days(DB, *T2, FOMC)}
    # ---- C1 y C3
    ud4 = raw_set("ultra_d4")
    for cand in ("C1", "C3"):
        st = standalone(cand, cache)
        # por año (descriptivo) y motivo de salida
        allt = {f: trades(cache[f], cand) for f in cache}
        st["by_year"] = {}
        for per in ("IS", "C24", "REAL"):
            sl = per_slice(allt[PER[per][0]], *PER[per][1:])
            st["by_year"][per] = {str(y): summary(g) for y, g in sl.groupby(sl.date // 10000)}
        st["exit_reason"] = {per: per_slice(allt[PER[per][0]], *PER[per][1:]).why.value_counts().to_dict() for per in ("IS", "C24", "REAL")}
        # portafolio: módulo sobre nqdb, sin días FOMC, peso 1
        M = allt["nqdb.npz"]; M = M[~M.date.isin(FOMC)]
        M = pd.DataFrame(dict(date=M.date, mod=cand, tin=M.tin, tout=M.tout, d=M.d, u=M.usd, w=1.0))
        port = {}
        for T, (lo, hi) in (("T1", T1), ("T2", T2)):
            base = ud4[(ud4.date >= lo) & (ud4.date <= hi)]
            add = M[(M.date >= lo) & (M.date <= hi)]
            Xb = base.reset_index(drop=True); Xn = pd.concat([base, add], ignore_index=True).sort_values(["date", "tin"]).reset_index(drop=True)
            b = pstats(Xb[keep_of(Xb)], daysT[T]); kn = keep_of(Xn); n = pstats(Xn[kn], daysT[T])
            mk = Xn[kn]; mk = mk[mk["mod"] == cand]
            port[T] = dict(base=b, new=n, ok=rule3_ok(b, n), module_kept=int(len(mk)), module_sum=round(float(mk.u.sum()), 1))
        st["portfolio"] = port
        st["controls"] = {f: dict(no_future=no_future(cand, cache[f], rng), twin=twin(cand, cache[f], allt[f], rng)) for f in cache}
        st["verdict"] = verdict_c13(st, port)
        out[cand] = st
        print(cand, json.dumps({k: st[k] for k in ("IS", "C24", "REAL", "REG", "verdict")}, ensure_ascii=False))
    # ---- C2
    cal = sorted(set(DB.daydate[DB.ds >= 0]))
    cal = [d for d in cal if d > 0]
    extra = pd.bdate_range(pd.Timestamp(str(cal[-1])) + pd.Timedelta(days=1), "2027-03-31")
    cal = cal + [int(x.strftime("%Y%m%d")) for x in extra]
    c2 = {}
    for key, name, (lo, hi), F in (("ultra_d4_T1", "ultra_d4", T1, "nqdb.npz"), ("ultra_d4_T2", "ultra_d4", T2, "nqdb.npz"),
                                    ("ultra_d4_mnq", "ultra_d4_mnq", (20240111, 20260925), "mnq_fut.npz")):
        days = trade_days(cache[F], lo, hi, FOMC)
        X = raw_set(name)
        X = X[(X.date >= lo) & (X.date <= hi)].reset_index(drop=True)
        r, _ = c2_eval(X, days, FOMC, cal)
        c2[key] = r
        print(key, json.dumps(r, ensure_ascii=False))
    # retorno diario medio de NQ (RTH, cierre a cierre de la sesión) por paridad de semana: descriptivo
    desc = {}
    for lab, (lo, hi) in (("2020-23", (20200101, 20231231)), ("2024-26", (20240101, 20261231)), ("2010-19", (20100607, 20191231))):
        s = np.where(DB.ds >= 0)[0]
        cl = pd.Series(DB.c[DB.de[s]], index=DB.daydate[s]); r = cl.pct_change().dropna() * 100
        r = r[(r.index >= lo) & (r.index <= hi)]
        wk = fomc_week(list(r.index), FOMC, cal)
        par = pd.Series([("par" if wk[d] in (0, 2, 4, 6) else ("impar" if wk[d] is not None else "?")) for d in r.index], index=r.index)
        g = r.groupby(par.values)
        desc[lab] = {k: dict(n=int(len(v)), mean_pct=round(float(v.mean()), 3)) for k, v in g}
    c2["descriptive_daily_return"] = desc
    c2["verdict"] = verdict_c2(c2)
    out["C2"] = c2
    json.dump(out, open("exp25_ideas_publicas.json", "w"), indent=1, ensure_ascii=False, default=lambda o: o.item() if hasattr(o, "item") else str(o))
    print("C2 verdict", c2["verdict"])
