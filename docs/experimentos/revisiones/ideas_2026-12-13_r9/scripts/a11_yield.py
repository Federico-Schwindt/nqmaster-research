"""IS only: implementable variant of the beta sleeve for NinjaTrader's single net position: the sleeve (1 MNQ long,
18:00 open -> 15:55 close) steps aside while any core module is short (closed at the short's entry bar open, re-opened at the
open of the bar after the last short exits), paying $1.90 + 1 tick/side on every extra round trip. Bar-by-bar on nqdb."""
import sys, numpy as np, pandas as pd
sys.path.insert(0, "."); sys.path.insert(0, "..")
from nt_compare import research_set
X, _ = research_set("ultra_d4"); X = X[X.date < 20240101]
P = pd.read_pickle("/tmp/claude-0/s/213661026531/scratchpad/scout2/is_daily.pkl"); daily = P["daily"]; cal = daily.index.values
D = np.load("../data/nqdb.npz"); date = D["date"]; sm = (D["om"] - 1080) % 1440; o, c = D["o"], D["c"]
lo, hi = np.searchsorted(date, cal[0]), np.searchsorted(date, cal[-1], side="right")
date, sm, o, c = date[lo:hi], sm[lo:hi], o[lo:hi], c[lo:hi]
E, Xb = 0, 1315                                   # session minutes: 18:00 -> 0, 15:55 -> 1315 (exit at close of the bar before 15:55)
shorts = X[X.d < 0].groupby("date")[["tin", "tout"]].apply(lambda g: list(zip(g.tin, g.tout))).to_dict()
starts = np.flatnonzero(np.r_[True, date[1:] != date[:-1]]); ends = np.r_[starts[1:], len(date)]
res = {}
for a, b in zip(starts, ends):
    d = date[a]; m = sm[a:b]; busy = np.zeros(1440, bool)
    for tin, tout in shorts.get(d, []): busy[tin:tout] = True        # short open from bar tin to bar tout-1
    pnl, pos, ept = 0.0, False, 0.0
    for q in range(a, b):
        t = sm[q]
        if t >= Xb: break
        want = not busy[t]
        if want and not pos: pos, ept = True, o[q] + 0.25; pnl -= 1.9
        elif not want and pos: pos = False; pnl += (o[q] - 0.25 - ept) * 2
    if pos:
        q = a + np.searchsorted(m, Xb) - 1; pnl += (c[q] - 0.25 - ept) * 2
    res[d] = pnl
s = pd.Series(res).reindex(cal, fill_value=0.0)
def neg(v): r = v.rolling(60).sum().dropna(); return 100 * (r < 0).mean()
r = pd.concat([s.rolling(60).sum(), daily.rolling(60).sum()], axis=1).dropna().corr().iloc[0, 1]
print(f"yielding sleeve: mean/day {s.mean():+.2f} sd {s.std():.0f} corr60 {r:+.2f}")
for k in (0.5, 1.0):
    t = daily + k * s; print(f"  k={k}: neg60 {neg(t):.1f}% (core {neg(daily):.1f}) mean {t.mean():.1f} sd {t.std():.0f}")
print("by year", s.groupby(cal // 10000).sum().round(0).to_dict())
