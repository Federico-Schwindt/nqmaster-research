"""IS only: beta sleeve (long 18:00 open -> 15:55 close, 1 MNQ, $1.90 + 1 tick/side) unconditional vs gated by a daily trend
known before the session (prior complete RTH close > SMA-N of prior complete RTH closes; N = 20 (house filter) and 200)."""
import sys, numpy as np, pandas as pd
P = pd.read_pickle("/tmp/claude-0/s/213661026531/scratchpad/scout2/is_daily.pkl"); daily = P["daily"]; cal = daily.index.values
D = np.load("../data/nqdb.npz"); date = D["date"]; om = D["om"]; o, c = D["o"], D["c"]; sm = (om - 1080) % 1440
sel = (date >= 20190101) & (date <= cal[-1]); df = pd.DataFrame(dict(date=date[sel], om=om[sel], sm=sm[sel], o=o[sel], c=c[sel]))
S = lambda hhmm: ((hhmm // 100) * 60 + hhmm % 100 - 1080) % 1440
a = df[df.sm >= S(1800)].groupby("date").o.first(); b = df[df.sm < S(1555)].groupby("date").c.last()
x = pd.concat([a, b], axis=1, keys=["e", "x"]).dropna(); sl = (x.x - x.e) * 2 - 1.9 - 1.0
rth = df[(df.om >= 570) & (df.om < 960)].groupby("date").agg(rc=("c", "last"), last=("om", "last"))
rc = rth.rc.where(rth["last"] >= 959).dropna()           # complete RTH closes
def gate(N):
    sma = rc.rolling(N, min_periods=int(0.75 * N)).mean()
    up = (rc > sma).shift(1)                             # known before the next session starts
    return up.reindex(sl.index).ffill().fillna(False).astype(bool)
def neg(s): r = s.rolling(60).sum().dropna(); return 100 * (r < 0).mean()
print(f"core: neg60 {neg(daily):.1f}% mean {daily.mean():.1f}")
for lab, g in [("none", pd.Series(True, index=sl.index)), ("SMA20", gate(20)), ("SMA200", gate(200))]:
    s = (sl * g).reindex(cal, fill_value=0.0)
    r = pd.concat([s.rolling(60).sum(), daily.rolling(60).sum()], axis=1).dropna().corr().iloc[0, 1]
    out = f"{lab:6s}: active {100*g.reindex(cal).fillna(False).mean():.0f}% days, sleeve mean/day {s.mean():+.2f}, corr60 {r:+.2f} | "
    for k in (0.5, 1.0):
        t = daily + k * s; out += f"k={k}: neg60 {neg(t):.1f}% mean {t.mean():.1f} sd {t.std():.0f}; "
    print(out, "| by year", s.groupby(cal // 10000).sum().round(0).to_dict())
