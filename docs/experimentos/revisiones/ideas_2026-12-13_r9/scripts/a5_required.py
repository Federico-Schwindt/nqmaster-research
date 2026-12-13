"""IS only. (1) How much uniform per-trade improvement (USD per contract-trade) the core needs to reach a given 60-day
negative share; (2) same for a cost cut (equivalent); (3) what share of trades/lot volume is in each module."""
import sys, numpy as np, pandas as pd
sys.path.insert(0, "."); sys.path.insert(0, "..")
from nt_compare import research_set
X, _ = research_set("ultra_d4"); X = X[X.date < 20240101].copy(); X["p"] = X.u * X.w
P = pd.read_pickle("/tmp/claude-0/s/213661026531/scratchpad/scout2/is_daily.pkl"); daily = P["daily"]; cal = daily.index
lots = X.groupby("date").w.sum().reindex(cal, fill_value=0.0)
ntr = X.groupby("date").size().reindex(cal, fill_value=0)
def neg(s, W=60, thr=0.0): r = s.rolling(W).sum().dropna(); return 100 * (r < thr).mean()
print("contract-trades per day", round(lots.mean(), 2), "trades/day", round(ntr.mean(), 2), "net per contract-trade", round(X.p.sum() / X.w.sum(), 2))
for d in (-3.0, -1.0, 0.0, 1.0, 2.0, 3.0, 5.0, 8.0):
    s = daily + d * lots
    print(f"delta {d:+.1f} $/contract-trade ({100*d/(X.p.sum()/X.w.sum()):+.0f}% of net): neg60 {neg(s):.1f}%  P(60d<1000) {neg(s,thr=1000):.1f}%  P(60d<1500) {neg(s,thr=1500):.1f}%  mean/day {s.mean():.1f}")
# multiplicative edge scaling (what -35% edge looks like on this IS path) - scale mean only: subtract 35% of mean per contract-trade
m = X.p.sum() / X.w.sum(); s = daily - 0.35 * m * lots; print(f"-35% edge (uniform per contract-trade): neg60 {neg(s):.1f}%")
