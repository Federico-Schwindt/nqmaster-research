"""IS only: P&L by direction and module group inside the core's negative 60-day windows (window-average contribution)."""
import sys, numpy as np, pandas as pd
sys.path.insert(0, "."); sys.path.insert(0, "..")
from nt_compare import research_set
X, _ = research_set("ultra_d4"); X = X[X.date < 20240101].copy(); X["p"] = X.u * X.w
P = pd.read_pickle("/tmp/claude-0/s/213661026531/scratchpad/scout2/is_daily.pkl"); daily = P["daily"]; cal = daily.index
CL = ["MOM1030", "MOM11", "MOM13", "VOLB", "CPI09"]
X["grp"] = np.where(X["mod"].isin(CL), "clock", "rest") + np.where(X.d > 0, "_long", "_short")
G = X.pivot_table(index="date", columns="grp", values="p", aggfunc="sum").reindex(cal, fill_value=0).fillna(0)
R = G.rolling(60).sum().dropna(); neg = daily.rolling(60).sum().dropna() < 0
print(pd.DataFrame(dict(neg_windows=R[neg.values].mean(), other=R[~neg.values].mean(), trades=X.groupby("grp").size())).round(0))
