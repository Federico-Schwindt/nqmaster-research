"""IS-only (dates < 2024-01-01) diagnosis of the strategy's 60-day P&L. ultra_d4 on real NQ (Databento), per base contract."""
import sys, numpy as np, pandas as pd
sys.path.insert(0, "."); sys.path.insert(0, "..")
from nt_compare import research_set
X, _ = research_set("ultra_d4")
X = X[X.date < 20240101].copy(); X["p"] = X.u * X.w
D = np.load("../data/nqdb.npz")
date = D["date"]; om = D["om"]; o, h, l, c = D["o"], D["h"], D["l"], D["c"]
cal = np.unique(date); cal = cal[(cal >= X.date.min()) & (cal < 20240101)]
daily = X.groupby("date").p.sum().reindex(cal, fill_value=0.0)
print("days", len(cal), "mean/day", round(daily.mean(),1), "sd", round(daily.std(),1), "daily Sharpe ann", round(daily.mean()/daily.std()*np.sqrt(252),2))
for W in (21, 42, 60, 63, 126):
    r = daily.rolling(W).sum().dropna()
    vr = r.var() / (W * daily.var())
    print(f"W={W}: neg share {100*(r<0).mean():.1f}%  VR {vr:.2f}  mean {r.mean():.0f} sd {r.std():.0f} iid-implied neg {100*__import__('scipy.stats',fromlist=['norm']).norm.cdf(-W*daily.mean()/(np.sqrt(W)*daily.std())):.1f}%")
# shuffle control for VR60
rng = np.random.default_rng(0); vals = daily.values; vrs=[]
for _ in range(500):
    s = pd.Series(rng.permutation(vals)); r = s.rolling(60).sum().dropna(); vrs.append(r.var()/(60*s.var()))
print("VR60 shuffled p95", np.percentile(vrs,95).round(2))
# per-year
yr = (daily.index // 10000)
print(daily.groupby(yr).agg(["mean","std","count"]).round(1))
# demeaned by year VR
dm = daily - daily.groupby(yr).transform("mean"); r = dm.rolling(60).sum().dropna(); print("VR60 year-demeaned", round(r.var()/(60*dm.var()),2))
# module decomposition of 60d sums
M = X.pivot_table(index="date", columns="mod", values="p", aggfunc="sum").reindex(cal, fill_value=0).fillna(0)
R = M.rolling(60).sum().dropna(); tot = R.sum(axis=1)
cov = R.apply(lambda s: np.cov(s, tot)[0,1]) / tot.var()
mean_share = R.mean()/tot.mean()
neg = tot < 0
out = pd.DataFrame(dict(mean_share=mean_share, var_share=cov, mean_in_negwin=R[neg].mean(), mean_all=R.mean()))
print(out.sort_values("var_share", ascending=False).round(3))
print("neg windows", neg.sum(), "of", len(tot))
# where are negative windows (end dates)
ends = tot.index[neg]; print("negative-window end dates (first/last of runs):")
runs=[]; prev=None
idx = {d:i for i,d in enumerate(tot.index)}
for d in ends:
    if prev is None or idx[d]-idx[prev] > 1: runs.append([d,d])
    else: runs[-1][1]=d
    prev=d
for a,b in runs: print(a,b, idx[b]-idx[a]+1)
pd.to_pickle(dict(daily=daily, M=M), "/tmp/claude-0/s/213661026531/scratchpad/scout2/is_daily.pkl")
