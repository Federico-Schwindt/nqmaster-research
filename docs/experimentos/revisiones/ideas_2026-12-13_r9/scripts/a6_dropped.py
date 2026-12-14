"""IS only: the six-year modules dropped from ultra_d4 (CA04V, GD03, ENG26, LATEFH) and VW13b as low-frequency diversifiers.
Adds each back, re-runs the conflict filter (first trade wins), compares 60-day negative share and mean."""
import sys, pickle, numpy as np, pandas as pd
sys.path.insert(0, "."); sys.path.insert(0, "..")
from wrq_port import conflict_filter
from nt_compare import research_set
U = pickle.load(open("six_ultra6_trades.pkl", "rb"))["Ultra6"][["date", "mod", "tin", "tout", "d", "u", "w"]].copy()
P = pd.read_pickle("/tmp/claude-0/s/213661026531/scratchpad/scout2/is_daily.pkl"); daily0 = P["daily"]; cal = daily0.index
def build(keep_extra):
    X = U[~U["mod"].isin([m for m in ["CA04V", "GD03", "ENG26", "LATEFH"] if m not in keep_extra])]
    X = conflict_filter(X.sort_values(["date", "tin"]).reset_index(drop=True))
    X = X[X.date < 20240101]
    return X, (X.u * X.w).groupby(X.date).sum().reindex(cal, fill_value=0.0)
def neg(s, W=60, thr=0.0): r = s.rolling(W).sum().dropna(); return 100 * (r < thr).mean()
X0, d0 = build([]); print("rebuilt base == cached:", np.allclose(d0.values, daily0.values), f"neg60 {neg(d0):.1f}% mean {d0.mean():.1f} Sh {d0.mean()/d0.std()*252**.5:.2f}")
clock = X0[X0["mod"].isin(["MOM1030","MOM11","MOM13","VOLB","CPI09"])]; cl = (clock.u*clock.w).groupby(clock.date).sum().reindex(cal, fill_value=0.0)
for m in ["CA04V", "GD03", "ENG26", "LATEFH"]:
    X1, d1 = build([m]); s = X1[X1["mod"] == m]; sm = (s.u*s.w).groupby(s.date).sum().reindex(cal, fill_value=0.0)
    c1 = pd.concat([sm.rolling(60).sum(), d0.rolling(60).sum(), cl.rolling(60).sum()], axis=1).dropna().corr()
    print(f"+{m}: n {len(s)} net {s.u.sum():.0f}  corr60 core {c1.iloc[0,1]:+.2f} clock {c1.iloc[0,2]:+.2f} | neg60 {neg(d1):.1f}% mean {d1.mean():.1f} Sh {d1.mean()/d1.std()*252**.5:.2f} P60<1000 {neg(d1,thr=1000):.1f} (base {neg(d0,thr=1000):.1f})")
X1, d1 = build(["CA04V", "GD03", "ENG26", "LATEFH"]); print(f"+all four: neg60 {neg(d1):.1f}% mean {d1.mean():.1f} Sh {d1.mean()/d1.std()*252**.5:.2f}")
