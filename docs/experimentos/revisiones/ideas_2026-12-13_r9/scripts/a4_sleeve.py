"""IS only (sessions dated < 2024-01-01): long overnight sleeve (fixed clock entry/exit, no stop) as a low-frequency hedge.
Real NQ (nqdb), $ per MNQ, cost $1.90 + 1 tick per side (and +1 tick/side variant). Conflicts with the core's overnight
modules are ignored here (approximation)."""
import sys, numpy as np, pandas as pd
sys.path.insert(0, ".")
P = pd.read_pickle("/tmp/claude-0/s/213661026531/scratchpad/scout2/is_daily.pkl"); daily, M = P["daily"], P["M"]
cal = daily.index.values
D = np.load("../data/nqdb.npz"); date = D["date"]; om = D["om"]; o, c = D["o"], D["c"]
sm = (om - 1080) % 1440
sel = (date >= cal[0]) & (date <= cal[-1])
df = pd.DataFrame(dict(date=date[sel], sm=sm[sel], o=o[sel], c=c[sel]))
def S(hhmm): return ((hhmm//100)*60 + hhmm%100 - 1080) % 1440
def sleeve(A, B, ticks=1):
    a = df[df.sm >= S(A)].groupby("date").o.first()
    b = df[df.sm < S(B)].groupby("date").c.last()
    x = pd.concat([a, b], axis=1, keys=["e", "x"]).dropna()
    return ((x.x - x.e) * 2 - 1.9 - 2 * ticks * 0.5).reindex(cal, fill_value=0.0)
def neg(s, W=60): r = s.rolling(W).sum().dropna(); return 100 * (r < 0).mean()
base = neg(daily); print(f"core: neg60 {base:.1f}%  mean/day {daily.mean():.1f} Sharpe {daily.mean()/daily.std()*252**.5:.2f}")
for A, B in [(1800, 929), (1800, 700), (1800, 300), (100, 400), (2000, 400)]:
    for t in (1, 2):
        s = sleeve(A, B, t); r60 = s.rolling(60).sum(); c60 = daily.rolling(60).sum()
        rho = pd.concat([r60, c60], axis=1).dropna().corr().iloc[0, 1]
        line = f"{A:04d}->{B:04d} tick/side {t}: sleeve mean/day {s.mean():6.2f} sd {s.std():5.0f}  corr60 w/ core {rho:+.2f} | "
        for k in (0.5, 1.0):
            tot = daily + k * s
            line += f"k={k}: neg60 {neg(tot):.1f}% Sh {tot.mean()/tot.std()*252**.5:.2f} mean {tot.mean():.1f}; "
        print(line)
# by year
s = sleeve(1800, 700, 1); print((s.groupby(cal // 10000).sum()).round(0))
print("--- beta sleeves (IS) ---")
for A, B in [(930, 1555), (1800, 1555), (1001, 1555)]:
    s = sleeve(A, B, 1); r60 = s.rolling(60).sum(); c60 = daily.rolling(60).sum()
    rho = pd.concat([r60, c60], axis=1).dropna().corr().iloc[0, 1]
    line = f"{A:04d}->{B:04d}: mean/day {s.mean():6.2f} sd {s.std():5.0f} corr60 {rho:+.2f} | "
    for k in (0.25, 0.5):
        tot = daily + k * s; line += f"k={k}: neg60 {neg(tot):.1f}% Sh {tot.mean()/tot.std()*252**.5:.2f} mean {tot.mean():.1f} sd {tot.std():.0f}; "
    print(line); print("   by year", s.groupby(cal // 10000).sum().round(0).to_dict())
