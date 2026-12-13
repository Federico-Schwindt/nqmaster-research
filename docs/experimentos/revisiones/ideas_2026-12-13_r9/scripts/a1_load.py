import sys, numpy as np, pandas as pd
sys.path.insert(0, "."); sys.path.insert(0, "..")
from nt_compare import research_set
X, _ = research_set("ultra_d4")
print(X.shape, X.date.min(), X.date.max())
print(X.head())
print(X["mod"].value_counts())
print(X.w.value_counts().head(20))
IS = X[X.date < 20240101]
print("IS trades", len(IS), IS.date.min(), IS.date.max())
g = IS.assign(p=IS.u*IS.w).groupby("mod").agg(n=("u","size"), net=("p","sum"), w=("w","mean"), wr=("u", lambda s:(s>0).mean()))
g["per_tr"]=g.net/g.n
print(g.sort_values("net"))
