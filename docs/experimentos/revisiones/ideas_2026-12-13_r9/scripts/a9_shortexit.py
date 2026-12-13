"""IS only, quick scout: time exit for the clock-momentum cluster by direction. A trade still open N minutes after entry is
closed at that bar's close (-1 tick); trades that ended before keep their real result (decision uses only 'still open at N').
Entry approximated by the entry bar open +-1 tick (as research/timestop.py does). Per contract (w ignored in u)."""
import sys, numpy as np, pandas as pd
sys.path.insert(0, "."); sys.path.insert(0, "..")
from nt_compare import research_set
X, _ = research_set("ultra_d4"); X = X[X.date < 20240101].copy()
D = np.load("../data/nqdb.npz"); date = D["date"]; sm = (D["om"] - 1080) % 1440; o, c = D["o"], D["c"]
idx = pd.DataFrame(dict(date=date, sm=sm, i=np.arange(len(date))))
idx = idx[(idx.date >= 20201001) & (idx.date < 20240101)]
pos = {(d, m): i for d, m, i in zip(idx.date.values, idx.sm.values, idx.i.values)}
CL = ["MOM1030", "MOM11", "MOM13", "VOLB", "CPI09"]
T = X[X["mod"].isin(CL)].copy()
rows = []
for r in T.itertuples():
    i0 = pos.get((r.date, r.tin)); 
    if i0 is None: continue
    e = o[i0] + 0.25 * r.d; rec = dict(mod=r.mod, d=r.d, u=r.u, w=r.w, dur=r.tout - r.tin)
    for N in (15, 30, 60, 90):
        if r.tout - r.tin > N:
            j = pos.get((r.date, r.tin + N))
            rec[f"u{N}"] = r.d * (c[j] - 0.25 * r.d - e) * 2 - 1.9 if j is not None else r.u
        else: rec[f"u{N}"] = r.u
    rows.append(rec)
R = pd.DataFrame(rows); print("trades", len(R), "of", len(T))
for side, g in R.groupby("d"):
    print("side", int(side), "n", len(g), "median dur", g.dur.median(), "| net real", round((g.u*g.w).sum()), " ".join(f"N{N}: {round((g[f'u{N}']*g.w).sum())}" for N in (15, 30, 60, 90)))
for m, g in R[R.d < 0].groupby("mod"):
    print("  short", m, len(g), "real", round((g.u*g.w).sum()), " ".join(f"N{N}: {round((g[f'u{N}']*g.w).sum())}" for N in (15, 30, 60, 90)))
