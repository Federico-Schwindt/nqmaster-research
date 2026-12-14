"""IS only (sessions < 2024-01-01). Beta sleeve: long 1 MNQ from the 18:00 session open (bar open) to the 15:55 bar close
(no stop, flat 15:55-18:00), costs $1.90 + 1 tick/side (campaign: 2 ticks/side). Paired block bootstrap of the change in
the 60-day negative share; min-variance k; drawdown; daily correlation; how much of the core's P&L is short trades."""
import sys, numpy as np, pandas as pd
sys.path.insert(0, "."); sys.path.insert(0, "..")
from nt_compare import research_set
X, _ = research_set("ultra_d4"); X = X[X.date < 20240101].copy(); X["p"] = X.u * X.w
P = pd.read_pickle("/tmp/claude-0/s/213661026531/scratchpad/scout2/is_daily.pkl"); daily = P["daily"]; cal = daily.index.values
D = np.load("../data/nqdb.npz"); date = D["date"]; om = D["om"]; o, c = D["o"], D["c"]; sm = (om - 1080) % 1440
sel = (date >= cal[0]) & (date <= cal[-1]); df = pd.DataFrame(dict(date=date[sel], sm=sm[sel], o=o[sel], c=c[sel]))
S = lambda hhmm: ((hhmm // 100) * 60 + hhmm % 100 - 1080) % 1440
def sleeve(A, B, ticks=1):
    a = df[df.sm >= S(A)].groupby("date").o.first(); b = df[df.sm < S(B)].groupby("date").c.last()
    x = pd.concat([a, b], axis=1, keys=["e", "x"]).dropna(); return ((x.x - x.e) * 2 - 1.9 - 2 * ticks * 0.5).reindex(cal, fill_value=0.0)
s1 = sleeve(1800, 1555, 1); s2 = sleeve(1800, 1555, 2)
c60 = daily.rolling(60).sum(); b60 = s1.rolling(60).sum(); z = pd.concat([c60, b60], axis=1).dropna()
kstar = -np.cov(z.iloc[:, 0], z.iloc[:, 1])[0, 1] / z.iloc[:, 1].var()
print(f"daily corr core/sleeve {np.corrcoef(daily, s1)[0,1]:+.3f}; corr60 {z.corr().iloc[0,1]:+.2f}; min-var k for 60d sums = {kstar:.2f}")
def stats(s):
    r = s.rolling(60).sum().dropna(); eq = s.cumsum(); return dict(neg60=round(100*(r<0).mean(),1), p60_1000=round(100*(r<1000).mean(),1), mean=round(s.mean(),1),
        sd=round(s.std(),0), sh=round(s.mean()/s.std()*252**.5,2), maxdd=round((eq.cummax()-eq).max()), worst_day=round(s.min()), worst60=round(r.min()))
print("core            ", stats(daily))
for k in (0.25, 0.5, round(kstar, 2), 1.0):
    print(f"core+{k} sleeve (1t)", stats(daily + k * s1)); print(f"core+{k} sleeve (2t)", stats(daily + k * s2))
# paired circular block bootstrap of delta neg60 (k=0.5), blocks of 63 and 126 days, path length = IS length
rng = np.random.default_rng(7); n = len(cal); a = daily.values; b = s1.values
def negshare(v): r = pd.Series(v).rolling(60).sum().dropna(); return 100 * (r < 0).mean()
for L in (63, 126):
    d = []
    for _ in range(2000):
        starts = rng.integers(0, n, size=int(np.ceil(n / L))); idx = np.concatenate([(s + np.arange(L)) % n for s in starts])[:n]
        d.append(negshare(a[idx] + 0.5 * b[idx]) - negshare(a[idx]))
    d = np.array(d); print(f"block {L}: delta neg60 (k=0.5) median {np.median(d):+.1f} pts, 90% CI [{np.percentile(d,5):+.1f}, {np.percentile(d,95):+.1f}], P(<0) {100*(d<0).mean():.0f}%")
sh = X[X.d < 0]; print(f"core short trades: {len(sh)} of {len(X)}, P&L {sh.p.sum():.0f} of {X.p.sum():.0f}")
# which negative windows the sleeve fixes (k=0.5)
c60 = daily.rolling(60).sum(); t60 = (daily + 0.5 * s1).rolling(60).sum(); b60 = s1.rolling(60).sum()
W = pd.DataFrame(dict(core=c60, sleeve=0.5 * b60, tot=t60)).dropna()
W["month"] = W.index // 100
neg = W[W.core < 0]; print(neg.groupby("month").agg(days=("core", "size"), core=("core", "mean"), sleeve=("sleeve", "mean"), still_neg=("tot", lambda x: (x < 0).sum())).round(0))
new = W[(W.core >= 0) & (W.tot < 0)]; print("windows made negative by the sleeve:", len(new), new.groupby("month").size().to_dict())
