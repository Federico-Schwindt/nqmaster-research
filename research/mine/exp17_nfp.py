"""exp17_nfp.py (2026-12-12, experimento 17): ¿hay un módulo de día de NFP (fade del movimiento posterior al dato de empleo)?

Regla pre-registrada: docs/PLAN_2026-12-12_exp17_nfp.md (commit 452fab4, antes de calcular). Una sola celda de la grilla de
macro.py, elegida mecánicamente con IS (CFD 2020-23), y probada sin tocar en C24, REAL y, por primera vez, en NQ real 2010-19.

Motor: gen() es la copia de macro.py (macro.py no tiene guard y no se importa) + core.run_events. Señal al cierre de la última barra
anterior a 08:30 + W; entrada a mercado en la apertura de la barra siguiente + 1 tick; stop k x ATR y objetivo R x k x ATR desde el
cierre de la señal; salida por tiempo al cierre de la barra de la hora X. $2 por punto (1 MNQ equivalente), $1,90 + 1 tick por lado;
estrés = 1 + 4 ticks por lado; 2010-19 además con costo normalizado (0,345 % del ATR por operación, el del protocolo).

Calendario: fechas oficiales del informe Employment Situation (archivo de comunicados del BLS, cruzado con la lista de fechas del
release 50 de ALFRED; bajadas el 2026-12-12). La lista de news.py (la de macro.csv) queda como control de reproducción.

Autotests (sin ellos no hay veredicto):
  A. reproduce la fila de macro.csv de la celda elegida con la lista de news.py;
  B. lookahead: la señal y el ATR recalculados con los datos cortados en la barra de señal son idénticos, y gen() no cambia la señal
     cuando se envenenan todas las barras posteriores;
  C. una máquina de estados independiente, barra por barra, da las mismas operaciones que run_events.

Run (desde research/mine): python3 exp17_nfp.py     -> exp17_nfp.json + docs/experimentos/17_nfp.md
     python3 exp17_nfp.py --select   (solo la selección)     python3 exp17_nfp.py --md   (solo re-escribe el informe desde el json)
"""
import os, sys, json, math, time, datetime as dt
import numpy as np, pandas as pd
from numba import njit

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, ROOT)
REPO = os.path.dirname(ROOT)
OUT_JSON = os.path.join(HERE, "exp17_nfp.json"); OUT_MD = os.path.join(REPO, "docs", "experimentos", "17_nfp.md")

GRID = dict(W=(5, 15, 30), x=(0.0, 0.1), k=(0.15, 0.3), R=(1.0, 2.0, 99.0), X=(929, 1000, 1100, 1555))
PARAMS = ("W", "x", "k", "R", "X")
NORM = 0.00345                      # costo normalizado del protocolo: 0,345 % del ATR por operación
SLIP, STRESS = 0.25, 1.25           # 1 tick por lado; estrés = 1 + 4 ticks por lado
RULE = dict(n_is_min=25, top=0.10, pf_c24=1.2, pf_real=1.2, pf_stress=1.0, pf_regimen=1.1)

# Fechas oficiales del Employment Situation: archivo de comunicados del BLS (bls.gov/bls/news-release/empsit.htm, nombre de archivo
# empsit_MMDDAAAA), 2010-02 -> 2026-12. Octubre de 2025 no se publicó (cierre del gobierno). Todas a las 08:30 ET.
NFP_BLS = """
20100205 20100305 20100402 20100507 20100604 20100702 20100806 20100903 20101008 20101105 20101203 20110107 20110204 20110304
20110401 20110506 20110603 20110708 20110805 20110902 20111007 20111104 20111202 20120106 20120203 20120309 20120406 20120504
20120601 20120706 20120803 20120907 20121005 20121102 20121207 20130104 20130201 20130308 20130405 20130503 20130607 20130705
20130802 20130906 20131022 20131108 20131206 20140110 20140207 20140307 20140404 20140502 20140606 20140703 20140801 20140905
20141003 20141107 20141205 20150109 20150206 20150306 20150403 20150508 20150605 20150702 20150807 20150904 20151002 20151106
20151204 20160108 20160205 20160304 20160401 20160506 20160603 20160708 20160805 20160902 20161007 20161104 20161202 20170106
20170203 20170310 20170407 20170505 20170602 20170707 20170804 20170901 20171006 20171103 20171208 20180105 20180202 20180309
20180406 20180504 20180601 20180706 20180803 20180907 20181005 20181102 20181207 20190104 20190201 20190308 20190405 20190503
20190607 20190705 20190802 20190906 20191004 20191101 20191206 20200110 20200207 20200306 20200403 20200508 20200605 20200702
20200807 20200904 20201002 20201106 20201204 20210108 20210205 20210305 20210402 20210507 20210604 20210702 20210806 20210903
20211008 20211105 20211203 20220107 20220204 20220304 20220401 20220506 20220603 20220708 20220805 20220902 20221007 20221104
20221202 20230106 20230203 20230310 20230407 20230505 20230602 20230707 20230804 20230901 20231006 20231103 20231208 20240105
20240202 20240308 20240405 20240503 20240607 20240705 20240802 20240906 20241004 20241101 20241206 20250110 20250207 20250307
20250404 20250502 20250606 20250703 20250801 20250905 20251120 20251216 20260109 20260211 20260306 20260403 20260508 20260605
20260702 20260807 20260904 20261002 20261106 20261204""".split()
# Lista de fechas del release 50 (Employment Situation) de ALFRED: las mismas 202 fechas y 6 más. 2010-01-08 es un dato real anterior
# al archivo del BLS (y a los datos); las otras 5 no son viernes ni comunicados de las 08:30 (actualizaciones de la base).
ALFRED_EXTRA = {20100108: "dato real, anterior al archivo del BLS y a los datos", 20121212: "miércoles, no es un comunicado",
                20130506: "lunes, no es un comunicado", 20200511: "lunes, no es un comunicado",
                20240110: "miércoles, no es un comunicado", 20240821: "miércoles, no es un comunicado"}
OFFICIAL = sorted(int(x) for x in NFP_BLS)

PER = {"IS": ("nq_1m.npz", 20200101, 20240101), "C24": ("nq_1m.npz", 20240101, 99999999), "REAL": ("mnq_fut.npz", 20240201, 99999999),
       "DB1014": ("nqdb.npz", 20100101, 20150101), "DB1519": ("nqdb.npz", 20150101, 20200101),
       "DB2023": ("nqdb.npz", 20200101, 20240101), "DB2426": ("nqdb.npz", 20240101, 99999999), "HD1519": ("nqhd_long.npz", 20150201, 20200101)}
PNAME = {"IS": "IS · CFD 2020-23", "C24": "C24 · CFD 2024-26", "REAL": "REAL · MNQ 2024-26", "DB1014": "NQ real 2010-14",
         "DB1519": "NQ real 2015-19", "DB2023": "NQ real 2020-23", "DB2426": "NQ real 2024-26", "HD1519": "CFD 2015-19"}
MAIN = ("IS", "C24", "REAL", "DB1014", "DB1519")


# ------------------------------------------------------------------------------------------------------------ selección (solo IS)
def select():
    """Regla del plan. Lee de macro.csv SOLO los parámetros, IS_n e IS_pf."""
    M = pd.read_csv(os.path.join(HERE, "macro.csv"), usecols=["ev", "W", "x", "fade", "k", "R", "X", "IS_n", "IS_pf"])
    U = M[(M.ev == "NFP") & (M.fade == 1) & (M.IS_n >= RULE["n_is_min"]) & M.IS_pf.notna()].copy()
    U["row"] = U.index
    if len(U) == 0: return None
    ng = math.ceil(RULE["top"] * len(U))
    G = U.sort_values(["IS_pf", "IS_n", "row"], ascending=[False, False, True]).head(ng)
    med = {}; U["dist"] = 0.0
    for p in PARAMS:
        pos = {v: i for i, v in enumerate(GRID[p])}
        med[p] = float(np.median(G[p].map(pos)))
        U["dist"] += (U[p].map(pos) - med[p]).abs()
    U["inG"] = U.row.isin(G.row)
    O = U.sort_values(["dist", "inG", "IS_n", "IS_pf", "row"], ascending=[True, False, False, False, True])
    ch = O.iloc[0]
    cell = dict(W=int(ch.W), x=float(ch.x), k=float(ch.k), R=float(ch.R), X=int(ch.X))
    rec = lambda r: dict(W=int(r.W), x=float(r.x), k=float(r.k), R=float(r.R), X=int(r.X), IS_n=int(r.IS_n), IS_pf=float(r.IS_pf))
    return dict(cell=cell, row=int(ch.row), n_universe=int(len(U)), n_group=int(ng), median_pos=med,
                median_val={p: [GRID[p][int(math.floor(med[p]))], GRID[p][int(math.ceil(med[p]))]] for p in PARAMS},
                chosen=dict(rec(ch), dist=float(ch.dist), inG=bool(ch.inG), rank_is_pf=int((U.IS_pf > ch.IS_pf).sum()) + 1),
                group=[rec(r) for r in G.itertuples()], group_pf_min=float(G.IS_pf.min()), universe_pf_median=float(U.IS_pf.median()),
                runner_up=[dict(rec(r), dist=float(r.dist), inG=bool(r.inG)) for r in O.iloc[1:4].itertuples()],
                n_tied=int((O.dist == ch.dist).sum()))


# ------------------------------------------------------------------------------------------------------------------------ motor
@njit(cache=True)
def gen(c, sm, ds, de, atr, isday, t0, W, x, fade, k, R, X, delay):
    """Copia de macro.py gen(). delay = 0 es idéntico; delay > 0 manda la orden `delay` barras después de la señal (sensibilidad)."""
    out = np.zeros((len(ds), 8)); n = 0
    for d in range(len(ds)):
        if not isday[d] or ds[d] < 0 or atr[d] <= 0: continue
        a = -1; b = -1; ex = -1
        for q in range(ds[d], de[d] + 1):
            if a < 0 and sm[q] >= t0: a = q
            if b < 0 and sm[q] >= t0 + W: b = q
            if sm[q] < X: ex = q
        if a < 1 or b < 0 or ex <= b + delay: continue
        mv = c[b - 1] - c[a - 1]
        if abs(mv) < x * atr[d] or mv == 0: continue
        s = 1 if mv > 0 else -1
        if fade: s = -s
        px = c[b - 1]; A = atr[d]
        out[n, 0] = b - 1 + delay; out[n, 1] = s; out[n, 2] = 0; out[n, 3] = px; out[n, 4] = px - s * k * A; out[n, 5] = px + s * R * k * A
        out[n, 6] = b - 1; out[n, 7] = ex - (b - 1 + delay); n += 1
    return out[:n]


def signals(D, days, cell, delay=0, wshift=0):
    from core import S
    isday = np.isin(D.daydate, np.fromiter(days, dtype=np.int64, count=len(days)))
    return gen(D.c, D.sm, D.ds, D.de, D.atr.astype(np.float64), isday, S(830), int(cell["W"] + wshift), float(cell["x"]), 1,
               float(cell["k"]), float(cell["R"]), S(cell["X"]), int(delay))


def trades(D, ev, slip=SLIP, norm=None):
    from core import ev_from_lists, run_events
    df = run_events(D, ev_from_lists(ev.tolist()), flat=955, maxday=1, slip=slip, norm_cost=norm)
    return df


def st(u):
    u = np.asarray(u, float); n = len(u)
    if n == 0: return dict(n=0, wr=None, pf=None, net=0.0, avg=None, t=None)
    loss = -u[u <= 0].sum(); win = u[u > 0].sum()
    sd = u.std(ddof=1) if n > 1 else 0.0
    return dict(n=n, wr=round(100 * float((u > 0).mean()), 1), pf=(round(float(win / loss), 3) if loss > 0 else None),
                net=round(float(u.sum()), 1), avg=round(float(u.mean()), 2), t=(round(float(u.mean() / (sd / math.sqrt(n))), 2) if sd > 0 else None))


def by_period(df, lab):
    name, lo, hi = PER[lab]
    return df[(df.date >= lo) & (df.date < hi)]


def cell_stats(DD, days, cell, delay=0, wshift=0, labs=tuple(PER)):
    """n, WR, PF, neto, promedio por período con costo normal, estrés y (nqdb) costo normalizado."""
    out = {}; cache = {}
    for lab in labs:
        name = PER[lab][0]
        if name not in cache:
            D = DD[name]; ev = signals(D, days, cell, delay, wshift)
            cache[name] = (trades(D, ev, SLIP), trades(D, ev, STRESS), trades(D, ev, 0.0, NORM) if name.startswith(("nqdb", "nqhd")) else None)
        a, s, nm = cache[name]
        r = st(by_period(a, lab).usd); r["stress"] = st(by_period(s, lab).usd)
        if nm is not None: r["norm"] = st(by_period(nm, lab).usd)
        out[lab] = r
    return out


# --------------------------------------------------------------------------------------------------------- control del calendario
def spike_table(D, dates, ctrl_excl):
    """Por fecha: rango de la barra de 08:30 ET / ATR, dividido por la mediana del mismo minuto en días de control del mismo año;
    y el minuto de mayor rango entre 07:00 y 10:30 ET."""
    m = D.om == 510
    r = pd.Series((D.h[m] - D.l[m]) / np.maximum(D.atr[D.day[m]], 1e-9), index=D.date[m]); r = r[~r.index.duplicated()]
    isc = ~r.index.isin(list(ctrl_excl)); yr = r.index // 10000
    base = r[isc].groupby(yr[isc]).median()
    w = (D.om >= 420) & (D.om < 630)
    g = pd.DataFrame(dict(date=D.date[w], om=D.om[w], rg=(D.h - D.l)[w]))
    g = g[g.date.isin(dates)]
    amax = g.loc[g.groupby("date").rg.idxmax()].set_index("date").om if len(g) else pd.Series(dtype=float)
    have = set(D.daydate[D.daydate > 0].tolist())
    rows = []
    for d in dates:
        if d not in have: continue
        rows.append(dict(date=int(d), ratio=(round(float(r[d] / base.get(d // 10000, np.nan)), 2) if d in r.index else None),
                         peak_om=(int(amax[d]) if d in amax.index else None)))
    return rows


def is_dst(d):
    from zoneinfo import ZoneInfo
    t = dt.datetime(d // 10000, d // 100 % 100, d % 100, 8, 30, tzinfo=ZoneInfo("America/New_York"))
    return t.utcoffset() == dt.timedelta(hours=-4)


# ------------------------------------------------------------------------------------------------------------------- autotests
def machine(D, d, cell, slip):
    """Máquina de estados independiente, barra por barra, para una sesión. En cada barra solo usa barras anteriores y la apertura de
    la barra actual para decidir; después gestiona la posición con el rango de la barra. Devuelve (fi, xi, s, puntos) o None."""
    from core import S, TICK
    o, h, l, c, sm, om = D.o, D.h, D.l, D.c, D.sm, D.om
    A = float(D.atr[d]); t0 = S(830); tW = t0 + cell["W"]; tX = S(cell["X"])
    if D.ds[d] < 0 or A <= 0: return None
    state = 0; ref = 0.0; pos = 0; fi = -1; ent = sl = tp = 0.0
    for q in range(D.ds[d], D.de[d] + 1):
        if state == 0 and sm[q] >= t0:                       # primera barra del dato: referencia = último cierre anterior
            if q < 1: return None
            ref = c[q - 1]; state = 1
        if state == 1 and sm[q] >= tW:                       # primera barra desde 08:30 + W: señal con el último cierre, entrada en esta apertura
            state = 2; px = c[q - 1]; mv = px - ref
            if abs(mv) < cell["x"] * A or mv == 0: return None
            s = -1 if mv > 0 else 1
            sl = px - s * cell["k"] * A; tp = px + s * cell["R"] * cell["k"] * A
            if om[q] >= 955 and om[q] < 1080: return None
            ent = o[q] + s * slip
            if (s == 1 and (ent <= sl or ent >= tp)) or (s == -1 and (ent >= sl or ent <= tp)): return None
            pos = s; fi = q
        if pos != 0:
            ex = None
            if pos == 1:
                if q > fi and o[q] <= sl: ex = o[q] - slip
                elif l[q] <= sl: ex = sl - slip
                elif q > fi and h[q] >= tp + TICK: ex = max(o[q], tp)
            else:
                if q > fi and o[q] >= sl: ex = o[q] + slip
                elif h[q] >= sl: ex = sl + slip
                elif q > fi and l[q] <= tp - TICK: ex = min(o[q], tp)
            if ex is None and (sm[q] >= tX or q == D.de[d] or (om[q] >= 955 and om[q] < 1080)): ex = c[q] - pos * slip
            if ex is not None: return fi, q, pos, pos * (ex - ent)
    return None


def selftest_machine(DD, cell):
    """C. La máquina independiente contra run_events, en los cuatro archivos y con los tres niveles de slippage."""
    res = {}; total = 0; diffs = 0
    for name, D in DD.items():
        ev = signals(D, OFFICIAL, cell)
        days = np.nonzero(np.isin(D.daydate, OFFICIAL))[0]
        for slip in (SLIP, STRESS, 0.0):
            df = trades(D, ev, slip)
            eng = {int(D.day[f]): (int(f), int(x), int(s), float((u + D.comm) / D.pv)) for f, x, s, u in zip(df.fi, df.xi, df.d, df.usd)}
            mac = {}
            for d in days:
                r = machine(D, int(d), cell, slip)
                if r is not None: mac[int(d)] = r
            bad = []
            for d in sorted(set(eng) | set(mac)):
                a, b = eng.get(d), mac.get(d)
                if a is None or b is None or a[:3] != b[:3] or abs(a[3] - b[3]) > 1e-9: bad.append((int(D.daydate[d]), a, b))
            total += len(set(eng) | set(mac)); diffs += len(bad)
            res[f"{name}|slip{slip}"] = dict(engine=len(eng), machine=len(mac), diffs=len(bad), examples=[str(x) for x in bad[:5]])
    return dict(trades_compared=total, diffs=diffs, detail=res)


def selftest_lookahead(DD, cell, rng):
    """B. Para cada señal: (1) ATR recalculado con ict.day_levels sobre los datos cortados en la barra de señal; (2) señal recalculada
    por una función aparte que solo recibe los datos cortados; (3) gen() con todas las barras posteriores envenenadas."""
    from core import S
    from ict import day_levels
    t0 = S(830); res = {}; total = 0; diffs = 0
    for name, D in DD.items():
        ev = signals(D, OFFICIAL, cell); bad = []; n = 0
        raw = dict(om=D.om, dayid=D.day, h=D.h, l=D.l, c=D.c)
        for e in ev:
            si = int(e[0]); d = int(D.day[si]); n += 1
            # (1) + (2): solo datos hasta la barra de señal inclusive
            T = {k: v[:si + 1] for k, v in raw.items()}
            atr_t = float(day_levels(T)[1][d])
            c_t = D.c[:si + 1]; sm_t = D.sm[:si + 1]; day_t = D.day[:si + 1]
            q = si
            while q > 0 and day_t[q - 1] == d and sm_t[q - 1] >= t0: q -= 1          # q = primera barra de la sesión con sm >= 08:30
            ok_first = day_t[q] == d and sm_t[q] >= t0 and sm_t[si] < t0 + cell["W"]
            mv = c_t[si] - c_t[q - 1]; s = -1 if mv > 0 else 1; px = c_t[si]
            sig_t = (s, px, px - s * cell["k"] * atr_t, px + s * cell["R"] * cell["k"] * atr_t)
            same = ok_first and atr_t == float(D.atr[d]) and abs(mv) >= cell["x"] * atr_t and mv != 0 and \
                sig_t == (int(e[1]), float(e[3]), float(e[4]), float(e[5]))
            # (3) veneno: todo lo posterior a la barra de señal (hasta 3.000 barras) cambia; la señal de gen() no
            hi = min(D.n, si + 3001); keep = D.c[si + 1:hi].copy()
            D.c[si + 1:hi] = keep + rng.normal(0, 500, hi - si - 1)
            try:
                one = np.zeros(D.nd, np.bool_); one[d] = True
                e2 = gen(D.c, D.sm, D.ds, D.de, D.atr.astype(np.float64), one, t0, int(cell["W"]), float(cell["x"]), 1, float(cell["k"]),
                         float(cell["R"]), S(cell["X"]), 0)
            finally:
                D.c[si + 1:hi] = keep
            same3 = len(e2) == 1 and np.array_equal(e2[0], e)
            if not (same and same3): bad.append((int(D.daydate[d]), bool(same), bool(same3)))
        total += n; diffs += len(bad)
        res[name] = dict(signals=n, diffs=len(bad), examples=[str(x) for x in bad[:5]])
    return dict(signals_checked=total, diffs=diffs, detail=res)


def selftest_repro(DD, cell):
    """A. La fila de macro.csv de la celda elegida, con la lista de news.py (la que usó macro.py)."""
    from news import NEWS
    M = pd.read_csv(os.path.join(HERE, "macro.csv"))
    r = M[(M.ev == "NFP") & (M.fade == 1) & (M.W == cell["W"]) & (M.x == cell["x"]) & (M.k == cell["k"]) & (M.R == cell["R"]) & (M.X == cell["X"])].iloc[0]
    days = sorted(NEWS["NFP"]); out = {}; ok = True
    for lab in ("IS", "C24", "REAL"):
        D = DD[PER[lab][0]]; u = by_period(trades(D, signals(D, days, cell)), lab).usd.to_numpy()
        pf = round(float(u[u > 0].sum() / -u[u <= 0].sum()), 3); avg = round(float(u.mean()), 1)
        out[lab] = dict(n=int(len(u)), pf=pf, avg=avg, csv_n=int(r[lab + "_n"]), csv_pf=float(r[lab + "_pf"]), csv_avg=float(r[lab + "_avg"]))
        ok &= len(u) == int(r[lab + "_n"]) and abs(pf - float(r[lab + "_pf"])) < 1e-9 and abs(avg - float(r[lab + "_avg"])) < 1e-9
    out["ok"] = bool(ok)
    return out


# --------------------------------------------------------------------------------------------------------------------- corrida
def macro_context():
    """Dónde están en macro.csv las celdas que ya se habían visto pasar los tres períodos. Lee C24 y REAL de macro.csv: no interviene
    en la selección (select() no lee esas columnas) ni en el veredicto; son cifras que ya se habían mirado antes del experimento."""
    M = pd.read_csv(os.path.join(HERE, "macro.csv")); g = M[(M.ev == "NFP") & (M.fade == 1)]
    ok = (g.IS_pf >= 1.2) & (g.C24_pf >= 1.2) & (g.REAL_pf >= 1.2)
    med = g.groupby("W")[["IS_pf", "C24_pf", "REAL_pf"]].median()
    f = g[(g.W == 30) & (g.X == 929)]
    return dict(n_cells=int(len(g)), n_all_three=int(ok.sum()), all_three_by_W={str(int(k)): int(v) for k, v in g[ok].groupby("W").size().items()},
                median_pf_by_W={str(int(w)): [float(round(x, 2)) for x in med.loc[w]] for w in med.index},
                w30_x929=dict(n=int(len(f)), is_pf_median=float(round(f.IS_pf.median(), 2)), is_pf_max=float(f.IS_pf.max()), is_pf_min=float(f.IS_pf.min()),
                              best_rank_is=int((g.IS_pf > f.IS_pf.max()).sum()) + 1, n_all_three=int((ok & (g.W == 30) & (g.X == 929)).sum()),
                              n_is_ge_12=int((f.IS_pf >= 1.2).sum())))


def neighbours(cell):
    out = []
    for p in PARAMS:
        i = GRID[p].index(cell[p])
        for j in (i - 1, i + 1):
            if 0 <= j < len(GRID[p]): out.append(dict(cell, **{p: GRID[p][j]}))
    return out


def day_audit(D, cell, lo, hi):
    """Qué pasó con cada fecha oficial dentro de [lo, hi): operada, sin datos, sin señal, y barras faltantes cerca del dato."""
    from core import S
    t0 = S(830); W = cell["W"]; rows = []
    ev = signals(D, OFFICIAL, cell); tr = trades(D, ev)
    sig_days = {int(D.day[int(e[0])]) for e in ev}; tr_days = {int(D.day[f]) for f in tr.fi}
    idx = {int(dd): i for i, dd in enumerate(D.daydate) if dd > 0}
    for d8 in OFFICIAL:
        if not (lo <= d8 < hi): continue
        if d8 not in idx: rows.append(dict(date=d8, status="sin datos ese día")); continue
        d = idx[d8]; q = np.arange(D.ds[d], D.de[d] + 1); sm = D.sm[q]
        need = [t0 - 1, t0, t0 + W - 1, t0 + W]; miss = [int((m + 1080) % 1440) for m in need if m not in set(sm.tolist())]
        nwin = int(((sm >= t0) & (sm < S(cell["X"]))).sum()); expw = S(cell["X"]) - t0
        last = int(D.om[q[-1]])
        status = "operada" if d in tr_days else ("señal sin entrada válida" if d in sig_days else ("ATR sin calentar" if D.atr[d] <= 0 else "sin señal (movimiento menor al mínimo o sin barras)"))
        rows.append(dict(date=d8, status=status, missing_om=miss, bars_window=nwin, bars_expected=int(expw), last_bar_om=last,
                         short_session=bool(last < 955)))
    return rows


def run():
    from core import Data
    from news import NEWS
    from news_hist import CPI_ALL
    t_start = time.time(); R = dict(rule=RULE, norm=NORM, slip=SLIP, stress_slip=STRESS)
    sel = select(); R["selection"] = sel
    if sel is None:
        R["verdict"] = "descartado"; R["why"] = "universo vacío"; return R
    cell = sel["cell"]; print("celda elegida:", cell, "| IS", sel["chosen"], flush=True)
    DD = {name: Data(name) for name in ("nq_1m.npz", "mnq_fut.npz", "nqdb.npz", "nqhd_long.npz")}
    print("datos cargados %.0f s" % (time.time() - t_start), flush=True)
    R["data"] = {n: dict(first=int(D.date.min()), last=int(D.date.max()), bars=int(D.n)) for n, D in DD.items()}

    # ---- calendario
    ff = set()
    for y in range(2010, 2027):
        for m in range(1, 13):
            d = dt.date(y, m, 1)
            while d.weekday() != 4: d += dt.timedelta(days=1)
            ff.add(int(d.strftime("%Y%m%d")))
    news_nfp = set(NEWS["NFP"]); off = set(OFFICIAL)
    cal = dict(n_official=len(OFFICIAL), source="BLS (archivo de comunicados) cruzado con ALFRED release 50", alfred_extra={str(k): v for k, v in ALFRED_EXTRA.items()},
               first_friday_wrong_2010_19=sorted(d for d in off - ff if 20100601 <= d < 20200101),
               n_official_2010_19=sum(20100601 <= d < 20200101 for d in OFFICIAL),
               news_py_false=sorted(d for d in news_nfp - off if d <= 20260930), news_py_missing=sorted(d for d in off - news_nfp if 20200101 <= d <= 20260930))
    excl = off | set(CPI_ALL); sp = {}
    for name in ("nqdb.npz", "nq_1m.npz", "mnq_fut.npz", "nqhd_long.npz"):
        rows = spike_table(DD[name], OFFICIAL, excl); T = pd.DataFrame(rows)
        T["dst"] = [is_dst(int(d)) for d in T.date]
        blk = {}
        for lab, m in (("2010-14", T.date < 20150101), ("2015-19", (T.date >= 20150101) & (T.date < 20200101)), ("2020-23", (T.date >= 20200101) & (T.date < 20240101)),
                       ("2024-26", T.date >= 20240101), ("verano", T.dst), ("invierno", ~T.dst), ("todo", T.date > 0)):
            g = T[m & T.ratio.notna()]
            if len(g): blk[lab] = dict(n=int(len(g)), hit=round(float((g.ratio >= 2).mean()), 3), median_ratio=round(float(g.ratio.median()), 1),
                                       peak_at_0830=round(float((g.peak_om == 510).mean()), 3), peak_0830_0831=round(float(g.peak_om.isin([510, 511]).mean()), 3))
        sp[name] = dict(blocks=blk, low=[r for r in rows if r["ratio"] is not None and r["ratio"] < 2], no_bar=[r["date"] for r in rows if r["ratio"] is None])
    # la misma medida sobre la lista de news.py (2020-26) y sobre el primer viernes (2010-19), para ver cuánto empeoran
    alt = {}
    for lab, name, lst in (("news_py_2020_26", "nqdb.npz", sorted(d for d in news_nfp if d <= 20260930)), ("primer_viernes_2010_19", "nqdb.npz", sorted(d for d in ff if 20100601 <= d < 20200101)),
                           ("oficial_2010_19", "nqdb.npz", [d for d in OFFICIAL if 20100601 <= d < 20200101]), ("oficial_2020_26", "nqdb.npz", [d for d in OFFICIAL if 20200101 <= d <= 20260930])):
        rr = [r["ratio"] for r in spike_table(DD[name], lst, excl) if r["ratio"] is not None]
        alt[lab] = dict(n=len(rr), hit=round(float(np.mean(np.array(rr) >= 2)), 3), median_ratio=round(float(np.median(rr)), 1))
    cal["spike"] = sp; cal["spike_alt"] = alt; R["calendar"] = cal
    print("calendario ok %.0f s" % (time.time() - t_start), flush=True)

    # ---- autotests
    T = dict(repro=selftest_repro(DD, cell)); print("A repro:", T["repro"], flush=True)
    T["machine"] = selftest_machine(DD, cell); print("C máquina:", T["machine"]["trades_compared"], "operaciones,", T["machine"]["diffs"], "diferencias", flush=True)
    T["lookahead"] = selftest_lookahead(DD, cell, np.random.default_rng(20261212))
    print("B lookahead:", T["lookahead"]["signals_checked"], "señales,", T["lookahead"]["diffs"], "diferencias  %.0f s" % (time.time() - t_start), flush=True)
    R["selftest"] = T; tests_ok = T["machine"]["diffs"] == 0 and T["lookahead"]["diffs"] == 0

    # ---- la celda elegida
    main = cell_stats(DD, OFFICIAL, cell); R["main"] = main
    R["main_news_py"] = cell_stats(DD, sorted(news_nfp), cell, labs=("IS", "C24", "REAL", "DB2023", "DB2426"))
    R["neighbours"] = [dict(cell=nb, stats=cell_stats(DD, OFFICIAL, nb, labs=MAIN)) for nb in neighbours(cell)]
    # corrimientos que dejarían la señal en el dato o antes (W + s <= 0) no existen: no se corren
    R["entry_shift"] = {str(s): cell_stats(DD, OFFICIAL, cell, wshift=s, labs=MAIN) for s in (-10, -5, -2, -1, 1, 2, 5, 10) if cell["W"] + s > 0}
    R["entry_delay"] = {str(s): cell_stats(DD, OFFICIAL, cell, delay=s, labs=MAIN) for s in (1, 2, 5)}

    # ---- controles: la misma celda donde no hay NFP
    ctl = {}
    for name in ("nq_1m.npz", "mnq_fut.npz", "nqdb.npz"):
        D = DD[name]; alld = [int(x) for x in D.daydate if x > 0]
        fri = [d for d in alld if dt.date(d // 10000, d // 100 % 100, d % 100).weekday() == 4 and d not in off]
        non = [d for d in alld if d not in off]
        for tag, lst in (("viernes_sin_nfp", fri), ("dias_sin_nfp", non)):
            s = cell_stats({name: D}, lst, cell, labs=[l for l in PER if PER[l][0] == name])
            ctl.setdefault(tag, {}).update(s)
    R["control"] = ctl

    # ---- por año, concentración, auditoría de días (nqdb = futuros reales, toda la historia)
    D = DD["nqdb.npz"]; ev = signals(D, OFFICIAL, cell)
    a = trades(D, ev, SLIP); nm = trades(D, ev, 0.0, NORM); s5 = trades(D, ev, STRESS)
    yr = {}
    for y in range(2010, 2027):
        m = a.date // 10000 == y
        yr[str(y)] = dict(usd=st(a.usd[m]), norm=st(nm.usd[m]), stress=st(s5.usd[m]))
    R["by_year"] = yr
    conc = {}
    for lab in PER:
        Dx = DD[PER[lab][0]]; evx = signals(Dx, OFFICIAL, cell)
        for kind, df in (("usd", by_period(trades(Dx, evx, SLIP), lab)), ("norm", by_period(trades(Dx, evx, 0.0, NORM), lab))):
            if kind == "norm" and not lab.startswith("DB"): continue
            u = df.usd.to_numpy()
            if len(u) < 4: continue
            o = np.argsort(-u); top = df.iloc[o[:3]]
            conc[f"{lab}|{kind}"] = dict(net=round(float(u.sum()), 1), top3=round(float(u[o[:3]].sum()), 1), top3_dates=[int(x) for x in top.date],
                                         pf_without_top3=st(np.delete(u, o[:3]))["pf"], net_without_top3=round(float(np.delete(u, o[:3]).sum()), 1),
                                         worst=round(float(u.min()), 1), best=round(float(u.max()), 1),
                                         longs=int((df.d > 0).sum()), shorts=int((df.d < 0).sum()),
                                         pf_long=st(u[df.d.to_numpy() > 0])["pf"], pf_short=st(u[df.d.to_numpy() < 0])["pf"])
    R["concentration"] = conc
    f0 = int(a.fi.iloc[0]); R["first_trade"] = dict(date=int(a.date.iloc[0]), sessions_before=int(D.day[f0] - D.day[0]))
    R["audit"] = {lab: day_audit(DD[PER[lab][0]], cell, PER[lab][1], PER[lab][2]) for lab in MAIN}
    # reparto verano / invierno de las operaciones (nqdb)
    dst = np.array([is_dst(int(x)) for x in a.date])
    R["dst_split"] = {k: dict(usd_2010_19=st(a.usd[m & (a.date < 20200101)]), norm_2010_19=st(nm.usd[m & (nm.date < 20200101)]), usd_2020_26=st(a.usd[m & (a.date >= 20200101)]))
                      for k, m in (("verano", dst), ("invierno", ~dst))}
    # salida de cada operación (stop / objetivo / tiempo) en nqdb
    A = pd.DataFrame(ev, columns=["si", "s", "t", "px", "sl", "tp", "exp", "hold"]); A["fi"] = A.si.astype(int) + 1
    J = a.merge(A, on="fi", how="left"); pts = (J.usd + D.comm) / D.pv
    held = J.xi - J.fi
    R["exit_mix"] = dict(bars_held_median=float(held.median()), time_exit_share=round(float((held >= J.hold).mean()), 3),
                         risk_pts_median=round(float(J.risk.median()), 2), atr_median_2010_14=round(float(np.median(D.atr[D.day[J.fi[J.date < 20150101]]])), 1),
                         atr_median_2024_26=round(float(np.median(D.atr[D.day[J.fi[J.date >= 20240101]]])), 1))

    # ---- veredicto mecánico
    c24, real, a14, a19 = main["C24"], main["REAL"], main["DB1014"], main["DB1519"]
    ge = lambda v, th: v is not None and v >= th
    c1 = ge(c24["pf"], RULE["pf_c24"]) and c24["net"] > 0 and ge(real["pf"], RULE["pf_real"]) and real["net"] > 0
    c2 = ge(c24["stress"]["pf"], RULE["pf_stress"]) and ge(real["stress"]["pf"], RULE["pf_stress"])
    c3 = all(ge(x["norm"]["pf"], RULE["pf_regimen"]) and x["norm"]["net"] > 0 for x in (a14, a19))
    c3_usd = all(ge(x["pf"], RULE["pf_regimen"]) and x["net"] > 0 for x in (a14, a19))
    nb_bad = {lab: sum(1 for nb in R["neighbours"] if not ge(nb["stats"][lab]["pf"], 1.0)) for lab in ("C24", "REAL")}
    verdict = "candidato a módulo" if (c1 and c2 and c3) else ("edge de régimen post-2020, no entra" if (c1 and c2 and not c3) else "descartado")
    if not tests_ok: verdict = "sin veredicto (falló un autotest)"
    R["verdict"] = dict(text=verdict, c1_c24_real=bool(c1), c2_stress=bool(c2), c3_2010_19_norm=bool(c3), c3_2010_19_usd_literal=bool(c3_usd),
                        neighbours_below_1=nb_bad, n_neighbours=len(R["neighbours"]), tests_ok=bool(tests_ok), repro_ok=bool(T["repro"]["ok"]))
    R["macro_context"] = macro_context()
    R["seconds"] = round(time.time() - t_start, 1)
    return R


# --------------------------------------------------------------------------------------------------------------------- informe
def es(v, nd=2, sign=False):
    if v is None or (isinstance(v, float) and (math.isnan(v) or math.isinf(v))): return "—"
    s = f"{v:+,.{nd}f}" if sign else f"{v:,.{nd}f}"
    return s.replace(",", "§").replace(".", ",").replace("§", ".").replace("-", "−")


def cellname(c):
    return f"W {c['W']} · x {es(c['x'], 1)} · k {es(c['k'], 2)} · R {'sin objetivo' if c['R'] >= 99 else es(c['R'], 0)} · X {str(c['X']).zfill(4)[:2]}:{str(c['X']).zfill(4)[2:]}"


def d8s(d): return f"{d // 10000}-{d // 100 % 100:02d}-{d % 100:02d}"


def row_usd(name, r):
    s = r["stress"]
    return f"| {name} | {r['n']} | {es(r['wr'], 1)} % | {es(r['pf'])} | {es(r['net'], 0, True)} | {es(r['avg'], 1, True)} | {es(r['t'], 2, True)} | {es(s['pf'])} | {es(s['net'], 0, True)} |"


def write_md(R):
    sel = R["selection"]; cell = sel["cell"]; M = R["main"]; V = R["verdict"]; T = R["selftest"]; C = R["calendar"]
    L = []; A = L.append
    A("# Experimento 17: ¿hay un módulo de día de NFP? — 2026-12-12\n")
    A("Regla pre-registrada: `docs/PLAN_2026-12-12_exp17_nfp.md` (commit 452fab4, antes de calcular). Script: `research/mine/exp17_nfp.py` "
      "→ `research/mine/exp17_nfp.json`. Cifras por **1 MNQ equivalente** ($2 por punto), $1,90 de comisión + 1 tick por lado; "
      "estrés = 1 + 4 ticks por lado. No hay cifras de cuentas en este experimento.\n")
    A("## Veredicto\n")
    A(f"**{V['text'][0].upper() + V['text'][1:]}.**\n")
    A("| Condición pre-registrada | Resultado |\n|---|---|")
    A(f"| 1. C24 y REAL: PF ≥ 1,2 y neto > 0 | {'cumple' if V['c1_c24_real'] else 'NO cumple'} (C24 PF {es(M['C24']['pf'])}, neto {es(M['C24']['net'], 0, True)}; REAL PF {es(M['REAL']['pf'])}, neto {es(M['REAL']['net'], 0, True)}) |")
    A(f"| 2. Estrés (1 + 4 ticks por lado): PF ≥ 1,0 en C24 y REAL | {'cumple' if V['c2_stress'] else 'NO cumple'} (C24 {es(M['C24']['stress']['pf'])}, REAL {es(M['REAL']['stress']['pf'])}) |")
    A(f"| 3. NQ real 2010-14 y 2015-19, costo normalizado: PF ≥ 1,1 y neto > 0 en cada mitad | {'cumple' if V['c3_2010_19_norm'] else 'NO cumple'} (2010-14 PF {es(M['DB1014']['norm']['pf'])}; 2015-19 PF {es(M['DB1519']['norm']['pf'])}) |")
    A(f"| Lectura literal de la 3 en USD ($1,90 + 1 tick por lado) | {'cumple' if V['c3_2010_19_usd_literal'] else 'NO cumple'} (2010-14 PF {es(M['DB1014']['pf'])}; 2015-19 PF {es(M['DB1519']['pf'])}) |")
    A(f"| Autotests (lookahead y máquina independiente) | {'0 diferencias' if V['tests_ok'] else 'FALLAN'} |\n")
    A(notes(R, "veredicto"))
    A("## Celda elegida y cómo la eligió la regla\n")
    A(f"Sobre `macro.csv`, solo con `IS_n` e `IS_pf`: universo de {sel['n_universe']} celdas de fade de NFP con n_IS ≥ 25; grupo del 10 % superior = "
      f"{sel['n_group']} celdas (PF de IS entre {es(sel['group_pf_min'])} y {es(max(g['IS_pf'] for g in sel['group']))}; mediana del universo {es(sel['universe_pf_median'])}).\n")
    A("| Parámetro | Valores de la grilla | Mediana de posición en el grupo | Celda elegida |\n|---|---|---|---|")
    desc = dict(W="minutos desde las 08:30 hasta la señal", x="movimiento mínimo (× ATR)", k="stop (× ATR)", R="objetivo (× stop; 99 = sin objetivo)", X="salida por tiempo (hora ET)")
    for p in PARAMS:
        A(f"| {p}: {desc[p]} | {', '.join(str(v) for v in GRID[p])} | {es(sel['median_pos'][p], 1)} | **{cell[p]}** |")
    ch = sel["chosen"]
    A(f"\n**Celda: {cellname(cell)}** (fila {sel['row']} de `macro.csv`). Distancia L1 al vector de medianas {es(ch['dist'], 1)}; "
      f"{'está' if ch['inG'] else 'no está'} dentro del grupo; puesto {ch['rank_is_pf']} de {sel['n_universe']} por PF de IS (n {ch['IS_n']}, PF {es(ch['IS_pf'])}); "
      f"{sel['n_tied']} celda(s) a la misma distancia (desempate del plan).\n")
    A("En palabras: en un día de NFP, mirar el movimiento del NQ desde el cierre de las 08:29 hasta el cierre de la barra anterior a "
      f"08:30 + {cell['W']} min; si el movimiento es de al menos {es(cell['x'], 1)} × ATR, entrar **en contra** en la apertura de la barra siguiente; "
      f"stop a {es(cell['k'], 2)} × ATR del cierre de la señal, {'sin objetivo' if cell['R'] >= 99 else 'objetivo a ' + es(cell['R'], 0) + ' × el stop'}, "
      f"y salida por tiempo al cierre de la barra de las {str(cell['X']).zfill(4)[:2]}:{str(cell['X']).zfill(4)[2:]} ET.\n")
    A("Grupo del 10 % superior (solo IS):\n")
    A("| W | x | k | R | X | n IS | PF IS |\n|---|---|---|---|---|---|---|")
    for g in sel["group"]: A(f"| {g['W']} | {es(g['x'], 1)} | {es(g['k'], 2)} | {es(g['R'], 0)} | {g['X']} | {g['IS_n']} | {es(g['IS_pf'])} |")
    A("")
    A("## Resultado de la celda elegida (calendario oficial)\n")
    A("| Período | n | Aciertos | PF | Neto USD | Promedio USD | t | PF estrés | Neto estrés |\n|---|---|---|---|---|---|---|---|---|")
    for lab in MAIN: A(row_usd(PNAME[lab] + (" (elige)" if lab == "IS" else ""), M[lab]))
    A("")
    A("Las dos mitades de 2010-19 con el **costo normalizado** del protocolo (0,345 % del ATR por operación; unidades = % del ATR diario), que es la lectura que decide la condición 3:\n")
    A("| Período | n | Aciertos | PF normalizado | Neto (% ATR) | Promedio (% ATR) | t |\n|---|---|---|---|---|---|---|")
    for lab in ("DB1014", "DB1519", "DB2023", "DB2426"):
        r = M[lab]["norm"]; A(f"| {PNAME[lab]} | {r['n']} | {es(r['wr'], 1)} % | {es(r['pf'])} | {es(r['net'], 1, True)} | {es(r['avg'], 2, True)} | {es(r['t'], 2, True)} |")
    A("")
    A("Informativo (sin valor de decisión):\n")
    A("| Período | n | Aciertos | PF | Neto USD | Promedio USD | t | PF estrés | Neto estrés |\n|---|---|---|---|---|---|---|---|---|")
    for lab in ("DB2023", "DB2426", "HD1519"): A(row_usd(PNAME[lab], M[lab]))
    for lab in ("IS", "C24", "REAL"): A(row_usd(PNAME[lab] + " · lista de `news.py`", R["main_news_py"][lab]))
    A("")
    A(notes(R, "resultado"))
    A("## Vecinos inmediatos (un parámetro, un paso de grilla)\n")
    A("PF con costo normal; para 2010-14 y 2015-19, PF en USD / PF normalizado.\n")
    A("| Celda | IS n · PF | C24 n · PF | REAL n · PF | 2010-14 n · PF USD / norm. | 2015-19 n · PF USD / norm. |\n|---|---|---|---|---|---|")
    f2 = lambda s, lab: f"{s[lab]['n']} · {es(s[lab]['pf'])}" + (f" / {es(s[lab]['norm']['pf'])}" if "norm" in s[lab] else "")
    A(f"| **{cellname(cell)} (elegida)** | " + " | ".join(f2(M, lab) for lab in MAIN) + " |")
    for nb in R["neighbours"]:
        diff = [p for p in PARAMS if nb["cell"][p] != cell[p]][0]
        A(f"| {diff} = {nb['cell'][diff]} | " + " | ".join(f2(nb["stats"], lab) for lab in MAIN) + " |")
    A(f"\nVecinos con PF < 1,0: {V['neighbours_below_1']['C24']} de {V['n_neighbours']} en C24, {V['neighbours_below_1']['REAL']} de {V['n_neighbours']} en REAL.\n")
    A("## Sensibilidad al minuto de entrada\n")
    A("Señal y entrada corridas juntas (W ± minutos), todo lo demás igual. PF con costo normal (2010-19: USD / normalizado).\n")
    A("| Corrimiento | Entrada ET | IS | C24 | REAL | 2010-14 | 2015-19 |\n|---|---|---|---|---|---|---|")
    def hhmm(mn): t = 510 + mn; return f"{t // 60:02d}:{t % 60:02d}"
    for s in (-10, -5, -2, -1, 0, 1, 2, 5, 10):
        if s != 0 and str(s) not in R["entry_shift"]:
            A(f"| {es(s, 0, True)} min | {hhmm(cell['W'] + s)} | no aplica: la entrada caería en el dato o antes | | | | |"); continue
        S_ = M if s == 0 else R["entry_shift"][str(s)]
        A(f"| {'**0 (elegida)**' if s == 0 else es(s, 0, True) + ' min'} | {hhmm(cell['W'] + s)} | " + " | ".join(f2(S_, lab) for lab in MAIN) + " |")
    A("\nMisma señal, orden demorada N barras (latencia):\n")
    A("| Demora | IS | C24 | REAL | 2010-14 | 2015-19 |\n|---|---|---|---|---|---|")
    for s in (1, 2, 5): A(f"| +{s} barra(s) | " + " | ".join(f2(R['entry_delay'][str(s)], lab) for lab in MAIN) + " |")
    A("")
    A("## Control: la misma celda donde no hay NFP\n")
    A("| Días | IS n · PF | C24 n · PF | REAL n · PF | 2010-14 n · PF USD / norm. | 2015-19 n · PF USD / norm. |\n|---|---|---|---|---|---|")
    for tag, nm in (("viernes_sin_nfp", "Viernes sin NFP"), ("dias_sin_nfp", "Todos los días sin NFP")):
        A(f"| {nm} | " + " | ".join(f2(R["control"][tag], lab) for lab in MAIN) + " |")
    A("")
    A("## Por año (NQ real, `nqdb.npz`)\n")
    A("| Año | n | Aciertos | PF USD | Neto USD | Neto estrés | Neto normalizado (% ATR) |\n|---|---|---|---|---|---|---|")
    for y, r in R["by_year"].items():
        if r["usd"]["n"]: A(f"| {y} | {r['usd']['n']} | {es(r['usd']['wr'], 0)} % | {es(r['usd']['pf'])} | {es(r['usd']['net'], 0, True)} | {es(r['stress']['net'], 0, True)} | {es(r['norm']['net'], 1, True)} |")
    A("")
    A("## Concentración\n")
    A("| Período | Neto | Los 3 mejores días | Neto sin ellos | PF sin ellos | Mejor / peor operación | Largos / cortos | PF largos / cortos |\n|---|---|---|---|---|---|---|---|")
    for key, r in R["concentration"].items():
        lab, kind = key.split("|")
        if lab not in MAIN or (kind == "norm" and lab not in ("DB1014", "DB1519")): continue
        nd = 0 if kind == "usd" else 1
        A(f"| {PNAME[lab]}{' (normalizado, % ATR)' if kind == 'norm' else ''} | {es(r['net'], nd, True)} | {es(r['top3'], nd, True)} ({', '.join(d8s(d) for d in r['top3_dates'])}) | "
          f"{es(r['net_without_top3'], nd, True)} | {es(r['pf_without_top3'])} | {es(r['best'], nd, True)} / {es(r['worst'], nd, True)} | {r['longs']} / {r['shorts']} | {es(r['pf_long'])} / {es(r['pf_short'])} |")
    A("")
    A("## Calendario\n")
    A(f"- **Fuente: fechas oficiales.** Archivo de comunicados *Employment Situation* del BLS (202 fechas, 2010-02 → 2026-12), cruzado con la lista de fechas del release 50 de ALFRED: "
      f"las 202 coinciden una por una. ALFRED trae 6 fechas más: 2010-01-08 (dato real, anterior al archivo y a los datos) y 5 que no son viernes ni comunicados "
      f"({', '.join(d8s(int(k)) for k in C['alfred_extra'] if int(k) != 20100108)}), que no se usan. Octubre de 2025 no se publicó. No hizo falta el plan B (primer viernes).")
    A(f"- El primer viernes del mes habría estado mal en {len(C['first_friday_wrong_2010_19'])} de {C['n_official_2010_19']} meses de 2010-06 → 2019-12 "
      f"({', '.join(d8s(d) for d in C['first_friday_wrong_2010_19'])}). Es la lista aproximada que usó `news_hist.NFP_1019`.")
    A(f"- La lista de `news.py` (la de `macro.csv`) en 2020-01 → 2026-09: {len(C['news_py_false'])} fechas que no son NFP ({', '.join(d8s(d) for d in C['news_py_false'])}) "
      f"y {len(C['news_py_missing'])} NFP reales que le faltan ({', '.join(d8s(d) for d in C['news_py_missing'])}).")
    A("- Control contra los datos (rango de la barra de 08:30 ET / ATR, sobre la mediana del mismo minuto en días sin NFP ni CPI del mismo año; acierto = cociente ≥ 2):\n")
    A("| Archivo | Tramo | Fechas con barra | Acierto | Mediana del cociente | Pico del tramo 07:00-10:30 en 08:30 | en 08:30 o 08:31 |\n|---|---|---|---|---|---|---|")
    for name, s in C["spike"].items():
        for lab, b in s["blocks"].items():
            A(f"| `{name}` | {lab} | {b['n']} | {es(100 * b['hit'], 1)} % | {es(b['median_ratio'], 1)} | {es(100 * b['peak_at_0830'], 1)} % | {es(100 * b['peak_0830_0831'], 1)} % |")
    al = C["spike_alt"]
    A(f"\nComparación en `nqdb.npz`: oficial 2010-19 acierto {es(100 * al['oficial_2010_19']['hit'], 1)} % (mediana {es(al['oficial_2010_19']['median_ratio'], 1)}) contra primer viernes "
      f"{es(100 * al['primer_viernes_2010_19']['hit'], 1)} % (mediana {es(al['primer_viernes_2010_19']['median_ratio'], 1)}); oficial 2020-26 {es(100 * al['oficial_2020_26']['hit'], 1)} % contra `news.py` {es(100 * al['news_py_2020_26']['hit'], 1)} %.\n")
    low = C["spike"]["nqdb.npz"]["low"]
    A(f"Fechas oficiales sin pico (cociente < 2) en `nqdb.npz`: {len(low)} — " + (", ".join(f"{d8s(r['date'])} ({es(r['ratio'], 1)})" for r in low) if low else "ninguna") + ". No se sacó ninguna (plan).\n")
    A("## Días con huecos o sesiones cortas\n")
    A("| Período | Fechas oficiales | Operadas | Sin datos ese día | Sin señal (movimiento menor al mínimo) | Barras faltantes entre 08:29 y la entrada | Sesiones cortas |\n|---|---|---|---|---|---|---|")
    for lab in MAIN:
        au = R["audit"][lab]; cnt = lambda key: sum(1 for r in au if r["status"].startswith(key))
        gaps = [r for r in au if r.get("missing_om")]; short = [r for r in au if r.get("short_session")]
        sh = ", ".join(f"{d8s(r['date'])} (última barra {r['last_bar_om'] // 60:02d}:{r['last_bar_om'] % 60:02d}, {'operada' if r['status'] == 'operada' else 'sin señal'})" for r in short) or "ninguna"
        gp = ", ".join(d8s(r["date"]) for r in gaps) or "ninguna"
        A(f"| {PNAME[lab]} | {len(au)} | {cnt('operada')} | {cnt('sin datos')} | {cnt('sin señal')} | {gp} | {sh} |")
    A("")
    em = R["exit_mix"]
    A(f"Las sesiones cortas operadas cierran en la última barra del día. En `nqdb.npz` (toda la historia) el {es(100 * em['time_exit_share'], 0)} % de las operaciones sale por tiempo; "
      f"el resto, por stop u objetivo. ATR mediano de los días operados: {es(em['atr_median_2010_14'], 0)} puntos en 2010-14 y {es(em['atr_median_2024_26'], 0)} en 2024-26.\n")
    ds_ = R["dst_split"]
    A("## Horario de verano\n")
    A("Los datos se convierten a hora de Nueva York con la base de zonas horarias (`America/New_York`); el dato sale siempre 08:30 ET. El pico cae en la barra de 08:30 en verano y en invierno (tabla de arriba). "
      "Resultado de la celda por tramo del año (`nqdb.npz`):\n")
    A("| Tramo | 2010-19 n · PF USD | 2010-19 PF normalizado | 2020-26 n · PF USD |\n|---|---|---|---|")
    for k in ("verano", "invierno"):
        A(f"| {k.capitalize()} | {ds_[k]['usd_2010_19']['n']} · {es(ds_[k]['usd_2010_19']['pf'])} | {es(ds_[k]['norm_2010_19']['pf'])} | {ds_[k]['usd_2020_26']['n']} · {es(ds_[k]['usd_2020_26']['pf'])} |")
    A("")
    A("## Autotests\n")
    rp = T["repro"]
    A(f"- **A. Reproducción de `macro.csv`** (lista de `news.py`): {'idéntica' if rp['ok'] else 'NO idéntica'} — " +
      "; ".join(f"{lab} n {rp[lab]['n']} (csv {rp[lab]['csv_n']}), PF {es(rp[lab]['pf'], 3)} (csv {es(rp[lab]['csv_pf'], 3)}), promedio {es(rp[lab]['avg'], 1)} (csv {es(rp[lab]['csv_avg'], 1)})" for lab in ("IS", "C24", "REAL")) + ".")
    la = T["lookahead"]
    A(f"- **B. Lookahead:** {la['signals_checked']} señales en los cuatro archivos ({', '.join(k + ' ' + str(v['signals']) for k, v in la['detail'].items())}). Para cada una, el ATR recalculado con `ict.day_levels` "
      f"sobre los datos cortados en la barra de señal, la señal recalculada por una función aparte que solo recibe esos datos, y `gen()` con las 3.000 barras posteriores envenenadas: **{la['diffs']} diferencias**.")
    mc = T["machine"]
    A(f"- **C. Máquina de estados independiente** (barra por barra; decide con barras anteriores y la apertura de la actual) contra `core.run_events`, cuatro archivos × tres niveles de slippage: "
      f"{mc['trades_compared']} operaciones comparadas, **{mc['diffs']} diferencias** (barra de entrada, barra de salida, dirección y puntos).\n")
    A(notes(R, "dudas"))
    A(f"Corrida: {es(R['seconds'], 0)} s. Comparaciones múltiples: la celda sale de 144 celdas de fade de NFP dentro de las 936 de `macro.csv`.\n")
    open(OUT_MD, "w").write("\n".join(L))


def notes(R, key):
    """Texto del informe que no es tabla. Escrito después de ver los resultados; las cifras salen del json."""
    M = R["main"]; V = R["verdict"]; C = R["concentration"]; X = R["macro_context"]; Y = R["by_year"]; N = R["main_news_py"]; sel = R["selection"]
    sh = R["entry_shift"]; ctl = R["control"]["dias_sin_nfp"]; w30 = X["w30_x929"]
    if key == "veredicto":
        return (f"Falla la condición 1: el PF de C24 ({es(M['C24']['pf'])}) y el de REAL ({es(M['REAL']['pf'])}) quedan debajo de 1,2. También falla la mitad 2015-19 de la condición 3 "
                f"(PF normalizado {es(M['DB1519']['norm']['pf'])}; en USD {es(M['DB1519']['pf'])}); las dos lecturas de costo dan el mismo resultado, así que esa duda no pesa. "
                "No es \"edge de régimen post-2020\": ese rótulo exigía pasar C24 y REAL. `NQMaster.cs` no cambia.\n\n"
                f"**La regla no eligió la familia que motivó el experimento.** La lectura previa hablaba de \"fade del movimiento 08:30 → 09:00, salida 09:29\" (W 30). "
                f"El 10 % superior de IS es casi todo fade temprano: {sum(1 for g in sel['group'] if g['W'] == 5)} de {sel['n_group']} celdas son W 5 con x 0,1 (entrada 08:35) y la regla cayó en su centro. "
                "La familia de las 09:00 no se probó en 2010-19; ver \"Lo que este experimento no probó\".\n")
    if key == "resultado":
        yy = lambda a, b: sum(Y[str(y)]["usd"]["net"] for y in range(a, b + 1))
        nn = lambda a, b: sum(Y[str(y)]["usd"]["n"] for y in range(a, b + 1))
        return ("Lectura:\n\n"
                f"- El resultado de IS es real pero es de un tramo: en NQ real, 2021-23 suma {es(yy(2021, 2023), 0, True)} USD en {nn(2021, 2023)} operaciones; "
                f"2010-19 suma {es(yy(2010, 2019), 0, True)} USD en {nn(2010, 2019)} operaciones (plano), 2020 da {es(yy(2020, 2020), 0, True)} y 2024 da {es(yy(2024, 2024), 0, True)}. "
                f"Fuera de IS ningún período tiene un t mayor que {es(max(abs(M[l]['t']) for l in ('C24', 'REAL', 'DB1014', 'DB1519')), 2)}.\n"
                f"- Corregir el calendario mejora IS (PF {es(N['IS']['pf'])} con la lista de `news.py` → {es(M['IS']['pf'])} con la oficial) y no mueve C24 ni REAL: "
                "la única fecha falsa de 2024-26 (2025-10-03) no daba señal. O sea, el mal calendario no escondía nada en los períodos de comprobación.\n"
                f"- CFD y futuros reales coinciden donde se superponen (2020-23: PF {es(M['IS']['pf'])} en CFD y {es(M['DB2023']['pf'])} en NQ real; 2015-19: {es(M['HD1519']['pf'])} y {es(M['DB1519']['pf'])}).\n")
    if key == "dudas":
        rng = [sh[k][lab]["pf"] for k in sh for lab in ("C24", "REAL") if sh[k][lab]["n"] >= 15 and sh[k][lab]["pf"] is not None]
        cal = R["calendar"]; spk = cal["spike"]["nqdb.npz"]["blocks"]; ft = R["first_trade"]
        au = [r for lab in MAIN for r in R["audit"][lab]]
        nosig = sum(1 for r in au if r["status"].startswith("sin señal")); ndata = sum(1 for r in au if not r["status"].startswith("sin datos"))
        ngap = sum(1 for r in au if r.get("missing_om")); gf = sorted({r["date"] for r in au if r.get("short_session") and r["last_bar_om"] < 660 and r["status"] == "operada"})
        byw = X["median_pf_by_W"]
        return ("## Lo que este experimento no probó\n\n"
                f"- De las {X['n_cells']} celdas de fade de NFP de `macro.csv`, {X['n_all_three']} tienen PF ≥ 1,2 en los tres períodos (la lectura previa): "
                f"{X['all_three_by_W'].get('5', 0)} con W 5, {X['all_three_by_W'].get('15', 0)} con W 15 y {X['all_three_by_W'].get('30', 0)} con W 30. Son dos familias con perfiles opuestos. "
                f"Mediana del PF en IS / C24 / REAL: W 5 → {' / '.join(es(v) for v in byw['5'])}; W 30 → {' / '.join(es(v) for v in byw['30'])}. "
                "El fade temprano es fuerte en IS y flojo después; el fade de las 09:00 es flojo en IS y fuerte en 2024-26.\n"
                f"- Las {w30['n']} celdas \"W 30, salida 09:29\" tienen en IS un PF mediano de {es(w30['is_pf_median'])} (entre {es(w30['is_pf_min'])} y {es(w30['is_pf_max'])}); "
                f"la mejor queda en el puesto {w30['best_rank_is']} de {X['n_cells']}. Con el protocolo (se elige solo en IS) esa familia no sale elegida: su atractivo viene de C24 y REAL, que ya estaban mirados.\n"
                "- **Esa familia no se corrió sobre 2010-19.** Fue a propósito: mirarla ahora, después de que la celda pre-registrada falló, sería un segundo intento sobre los únicos datos nunca vistos. "
                "Si se quiere probar, va con su propio pre-registro (por ejemplo, la misma regla restringida a W 30, o la única celda W 30 del grupo: x 0, k 0,30, R 1, salida 09:29) "
                "y contando que es el segundo test sobre 2010-19. El antecedente del 14-oct (CPI09 en días de NFP, entrada 09:30, primeros viernes: 2015-19 PF 0,6-0,9) no la favorece.\n\n"
                "## Dudas y límites\n\n"
                f"- **Muestra chica.** {M['C24']['n']} y {M['REAL']['n']} operaciones en C24 y REAL, {M['DB1014']['n']} y {M['DB1519']['n']} en las mitades de 2010-19 (el filtro de movimiento mínimo deja sin señal a {es(100 * nosig / max(ndata, 1), 0)} % de los NFP con datos). "
                "Con esas muestras un PF de 1,0-1,3 no se distingue de cero. C24 y REAL son los mismos días de mercado: una sola comprobación.\n"
                f"- **Concentración.** En C24 el neto ({es(M['C24']['net'], 0, True)}) es menor que lo que aportan los 3 mejores días ({es(C['C24|usd']['top3'], 0, True)}); sin ellos el PF es {es(C['C24|usd']['pf_without_top3'])} "
                f"(REAL: {es(C['REAL|usd']['pf_without_top3'])}). En 2010-14 pasa lo mismo: sin los 3 mejores días el PF normalizado baja de {es(M['DB1014']['norm']['pf'])} a {es(C['DB1014|norm']['pf_without_top3'])}.\n"
                f"- **Filo de navaja en el minuto de entrada.** Entrando entre 08:33 y 08:45 el PF de C24 / REAL va de {es(min(rng))} a {es(max(rng))} sin ningún orden; en IS todos los minutos dan PF ≥ {es(min(sh[k]['IS']['pf'] for k in sh))}. "
                "Es la firma de un efecto que existió en 2021-23 y de ruido en el resto.\n"
                f"- **No es propio del NFP.** La misma celda en los días sin NFP (otros datos de las 08:30 que mueven 0,1 × ATR en 5 minutos) da PF {es(ctl['C24']['pf'])} en C24 y {es(ctl['REAL']['pf'])} en REAL con n ≈ {ctl['C24']['n']}, "
                f"y {es(ctl['IS']['pf'])} en IS: el signo se invierte entre períodos igual que en CPI (el fade temprano de CPI pierde en 2020-23 y gana en 2024-26).\n"
                "- **Fills.** La entrada es una orden a mercado a las 08:35 de un día de NFP. El modelo cobra 1 tick; el estrés (5 ticks por lado) deja el PF de REAL en "
                f"{es(M['REAL']['stress']['pf'])}. En 2010-19 el costo fijo en USD pesa mucho más contra el ATR (ATR mediano {es(R['exit_mix']['atr_median_2010_14'], 0)} puntos): por eso la condición 3 se lee con costo normalizado; la lectura en USD da lo mismo.\n"
                f"- **La elección usó el calendario defectuoso de `news.py`**: en IS, {sum(1 for d in cal['news_py_false'] if d < 20240101)} de sus fechas no eran NFP y le faltaban {sum(1 for d in cal['news_py_missing'] if d < 20240101)} verdaderas. "
                "No se rehízo la grilla con el calendario oficial: habría sido otra elección.\n"
                f"- **Horario de verano:** sin problema. En `nqdb.npz` el pico de las 08:30 aparece en el {es(100 * spk['verano']['hit'], 1)} % de las fechas oficiales de verano y en el {es(100 * spk['invierno']['hit'], 1)} % de las de invierno; con una hora corrida no aparecería.\n"
                f"- **Datos:** {'ninguna fecha oficial tiene' if ngap == 0 else str(ngap) + ' fechas oficiales tienen'} barras faltantes entre 08:29 y la entrada. "
                f"NFP operados en Viernes Santo, con la sesión cortada a las 09:15 y cierre forzado en la última barra: {', '.join(d8s(d) for d in gf) or 'ninguno'}. "
                f"`nqdb.npz` empieza el 2010-06-07: la primera mitad son 4 años y medio, y el ATR lleva {ft['sessions_before']} sesiones de calentamiento en la primera operación ({d8s(ft['date'])}). "
                "Dos fechas oficiales no muestran pico en la barra de 08:30 en futuros: 2015-03-06 (la reacción aparece en las barras de 08:31-08:32) y 2022-04-01 (reacción chica). "
                "Se dejaron en la lista (plan) y ninguna de las dos dio señal.\n"
                "- **No se midió** el efecto en el portafolio (la posición puede seguir abierta hasta las 11:00 y cruzarse con ORB, MOM11 y los demás): no corresponde con un descartado.\n")
    return ""


if __name__ == "__main__":
    if "--select" in sys.argv:
        print(json.dumps(select(), indent=1)); sys.exit(0)
    if "--md" in sys.argv:
        write_md(json.load(open(OUT_JSON))); print("escrito", OUT_MD); sys.exit(0)
    R = run()
    json.dump(R, open(OUT_JSON, "w"), indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o))
    if isinstance(R.get("verdict"), dict):
        write_md(R); print("veredicto:", R["verdict"]["text"], "| escrito", OUT_JSON, "y", OUT_MD)
    else:
        print("veredicto:", R["verdict"], R.get("why"))
