"""IS only: what market state coincides with the strategy's bad 60-day windows; low-frequency correlation of modules."""
import sys, numpy as np, pandas as pd
P = pd.read_pickle("/tmp/claude-0/s/213661026531/scratchpad/scout2/is_daily.pkl"); daily, M = P["daily"], P["M"]
cal = daily.index.values
D = np.load("../data/nqdb.npz"); date = D["date"]; om = D["om"]; o,h,l,c = D["o"],D["h"],D["l"],D["c"]
sel = (date >= cal[0]-10000) & (date < 20240101)
df = pd.DataFrame(dict(date=date[sel], om=om[sel], o=o[sel], h=h[sel], l=l[sel], c=c[sel]))
rth = df[(df.om >= 570) & (df.om < 960)]
g = rth.groupby("date")
dd = pd.DataFrame(dict(ro=g.o.first(), rc=g.c.last(), rh=g.h.max(), rl=g.l.min(), n=g.size()))
dd = dd[dd.n > 300]
dd["rng"] = (dd.rh-dd.rl)/dd.ro; dd["ret"] = np.log(dd.rc/dd.ro); dd["eff"] = (dd.rc-dd.ro).abs()/(dd.rh-dd.rl)
# 30-min returns within RTH, autocorrelation per day (sum of products) and first-hour vs rest (intraday momentum)
rth = rth.copy(); rth["b"] = (rth.om-570)//30
b = rth.groupby(["date","b"]).c.last().unstack()
r30 = np.log(b).diff(axis=1)
fh = np.log(rth[rth.om<630].groupby("date").c.last()/dd.ro)
rest = np.log(dd.rc/rth[rth.om<630].groupby("date").c.last())
dd["fh"]=fh; dd["rest"]=rest
ac = (r30.iloc[:,1:-1].values*r30.iloc[:,2:].values)
dd["ac30"] = pd.Series(np.nansum(ac,axis=1), index=r30.index)
# overnight return 18:00 -> 09:29 (previous session close to RTH open)
dd["on"] = np.log(dd.ro/dd.rc.shift(1))
dd = dd.reindex(cal)
for k in ("ret","on"): dd[k]=dd[k].fillna(0)
W=60
roll = pd.DataFrame(dict(core=daily.rolling(W).sum(),
    clock=M[["MOM1030","MOM11","MOM13","VOLB","CPI09"]].sum(axis=1).rolling(W).sum(),
    rest=M.drop(columns=["MOM1030","MOM11","MOM13","VOLB","CPI09"]).sum(axis=1).rolling(W).sum(),
    nqret=dd.ret.rolling(W).sum()+dd.on.rolling(W).sum(), rng=dd.rng.rolling(W, min_periods=40).mean(), eff=dd.eff.rolling(W, min_periods=40).mean(),
    ac30=dd.ac30.rolling(W, min_periods=40).mean(), mom=(np.sign(dd.fh)*dd.rest).rolling(W, min_periods=40).mean(), on=dd.on.rolling(W).sum(), rthret=dd.ret.rolling(W).sum())).dropna()
print(roll.corr().round(2)[["core","clock","rest"]])
neg = roll.core < 0
print("means in negative windows vs others"); print(pd.DataFrame(dict(neg=roll[neg].mean(), other=roll[~neg].mean())).round(4))
# non-overlapping 60d blocks correlation of clock vs rest
blk = np.arange(len(daily))//60
B = pd.DataFrame(dict(clock=M[["MOM1030","MOM11","MOM13","VOLB","CPI09"]].sum(axis=1).values, rest=M.drop(columns=["MOM1030","MOM11","MOM13","VOLB","CPI09"]).sum(axis=1).values)).groupby(blk).sum()
print("non-overlap 60d blocks corr clock/rest", B.corr().iloc[0,1].round(2), "n", len(B))
print(B.round(0).T)
# daily vs 60d correlation among modules (mean off-diagonal)
C1 = M.corr().values; C60 = M.rolling(60).sum().dropna().corr().values
iu = np.triu_indices_from(C1,1); print("mean pairwise corr daily", C1[iu].mean().round(3), " 60d-rolling", C60[iu].mean().round(3))
mods = ["MOM1030","MOM11","MOM13","VOLB","CPI09","ORB60","ORB90","MSEQ","CRT11","LON","REV06"]
print(M[mods].rolling(60).sum().dropna().corr().round(2))
# trailing 60 vs next 60 core
s = daily.rolling(60).sum(); nxt = s.shift(-60); z = pd.DataFrame(dict(a=s,b=nxt)).dropna(); print("trail60 vs next60 corr", z.corr().iloc[0,1].round(2))
print("rows after dropna", len(roll), roll.index.min(), roll.index.max())
print(dd.isna().sum())
