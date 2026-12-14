"""Review of exp 23, step 5: the C analogue of the declared difference (not measured in the experiment).
C' = ICT + LON + ON07 rebuilt ALONE with cand16.py's pipeline (UltraR parameters, min-stop, pruned context rules, conflict filter inside
the three, no agreement since MOM1030/MOM13 are absent), MinATR 150, + the four six-year modules, then exp23_paths' steps.
Sanity first: the same pipeline must reproduce cand16_trades.pkl['UltraWR'] exactly.
Then A2' (Lucid Q / MFFU C'), A3' (Lucid U / MFFU C'), A2'' (Lucid Q' / MFFU C') on the T1 bootstrap: restriction (a).
Read-only on the repo. Output: r5_cprime.out"""
import os, sys, json, pickle, time, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rev_lib as R
O = R.O; P = R.P
OUT = os.path.dirname(os.path.abspath(__file__)); lines = []
def say(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); lines.append(s)

import robust2_build as RB
import cand16
from cand16 import trades, with_minstop
from wrq_port import ULTRA, conflict_filter
from wrq_combo import BE, ORBt
from wrq_lib import getD
from robust2_life import full_paths
from six_life import new_trades
from acct_2027 import DURABLE
Ent = RB.setup(); D = getD(RB.NAME); HERE = R.HERE
full = pickle.load(open(os.path.join(HERE, "filt_sel.pkl"), "rb"))
pruned = [(r, k) for r, k in full if (r["mod"], r["feat"]) not in (("ORB90", "vw"), ("ORB60", "atr"))]
UR = {k: v for k, v in ULTRA.items() if k not in ("ENG10", "LATEFH")}
over = {**BE, **ORBt}
TR = pickle.load(open(os.path.join(HERE, "cand16_trades.pkl"), "rb"))
k = ["date", "mod", "tin", "d"]


def build(mods, agr):
    o = with_minstop(over, mods); X = trades(mods, o, tuple(a for a in agr if a in mods), True, "DB", pruned); return X[X.atr >= 150]


t0 = time.time()
WR = build({m: v for m, v in UR.items() if m not in ("ON07", "LON", "ICT")}, ("MOM1030", "MOM13"))
ref = TR["UltraWR"][0]
M = ref[k + ["u", "w"]].merge(WR[k + ["u", "w"]], on=k, how="outer", indicator=True); b = M[M._merge == "both"]
say(f"sanity UltraWR rebuilt vs cand16_trades.pkl: {len(WR)} vs {len(ref)}, only pickle {int((M._merge == 'left_only').sum())}, only rebuilt {int((M._merge == 'right_only').sum())}, "
    f"u differs {int((np.abs(b.u_x - b.u_y) > 1e-6).sum())}, w differs {int((np.abs(b.w_x - b.w_y) > 1e-9).sum())}  ({time.time() - t0:.0f} s)")

C3 = build({m: UR[m] for m in ("ICT", "LON", "ON07")}, ())
URC = TR["UltraR"][0]; URC = URC[URC["mod"].isin(["ICT", "LON", "ON07"])]
M = URC[k + ["u", "w"]].merge(C3[k + ["u", "w"]], on=k, how="outer", indicator=True); b = M[M._merge == "both"]
say(f"ICT/LON/ON07 alone {len(C3)} vs inside UltraR {len(URC)} (all dates): only in UltraR {int((M._merge == 'left_only').sum())}, only alone {int((M._merge == 'right_only').sum())}, "
    f"w differs {int((np.abs(b.w_x - b.w_y) > 1e-9).sum())}")
say("   only alone by module:", M[M._merge == "right_only"]["mod"].value_counts().to_dict(), "| only in UltraR:", M[M._merge == "left_only"]["mod"].value_counts().to_dict())

days, _P = pickle.load(open(os.path.join(R.SUB, "acct2027_paths_U.pkl"), "rb")); days = np.asarray(days); del _P
X3 = RB.attach(C3, Ent)
cols = ["date", "mod", "tin", "tout", "d", "u", "fi", "xi", "w", "e", "risk"]
X3 = X3[cols].dropna(subset=["e"]); X3 = X3[X3.date.isin(days)]
NW = new_trades(D, DURABLE); NW = NW[NW.date.isin(days)]
NW = NW.assign(tin=D.sm[NW.fi.to_numpy().astype(int)], tout=D.sm[NW.xi.to_numpy().astype(int)] + 1)
ALL = pd.concat([X3, NW[cols]], ignore_index=True).sort_values(["date", "tin"]).reset_index(drop=True)
rth = (D.om >= 570) & (D.om < 960); last = pd.Series(D.om[rth]).groupby(D.day[rth]).max().reindex(range(D.nd)).fillna(0).to_numpy()
short = set(D.daydate[np.where(last < 959)[0]].tolist())
X = conflict_filter(ALL); X = X[~X.date.isin(short)]
XC = pickle.load(open(os.path.join(R.SUB, "acct2027_trades_C.pkl"), "rb"))
M = XC[k + ["u", "w"]].merge(X[k + ["u", "w"]], on=k, how="outer", indicator=True)
say(f"C (experiment) {len(XC)} vs C' {len(X)}: only C {int((M._merge == 'left_only').sum())}, only C' {int((M._merge == 'right_only').sum())}; "
    f"sum u*w C {float((XC.u * XC.w).sum()):.0f} C' {float((X.u * X.w).sum()):.0f}")
g = R.gold_paths(days, "Robust"); S = X["mod"].isin(["MOM1030", "CPI09"]); PC = {}
for cap in (0, 150, 300):
    R0 = X[~S]; S1 = X[S].assign(w=1.0)
    if cap: R0 = R0[R0.risk <= cap]; S1 = S1[S1.risk / S1.w.clip(lower=1) <= cap]
    a = full_paths(R0, days); a = (a[0] + g[0], a[1] + g[1], a[2] + g[2])
    PC[cap] = (a, full_paths(S1, days), R0.w.groupby(R0.date).sum().reindex(days, fill_value=0).to_numpy(), S1.w.groupby(S1.date).sum().reindex(days, fill_value=0).to_numpy())
extra = {"Cp": PC}
qp = os.path.join(OUT, "qprime_trades.pkl")
if os.path.exists(qp):
    XQ = pickle.load(open(qp, "rb")); S = XQ["mod"].isin(["MOM1030", "CPI09"]); PQ = {}
    for cap in (0, 150, 300):
        R0 = XQ[~S]; S1 = XQ[S].assign(w=1.0)
        if cap: R0 = R0[R0.risk <= cap]; S1 = S1[S1.risk / S1.w.clip(lower=1) <= cap]
        a = full_paths(R0, days); a = (a[0] + g[0], a[1] + g[1], a[2] + g[2])
        PQ[cap] = (a, full_paths(S1, days), R0.w.groupby(R0.date).sum().reindex(days, fill_value=0).to_numpy(), S1.w.groupby(S1.date).sum().reindex(days, fill_value=0).to_numpy())
    extra["Qp"] = PQ
cx = R.Ctx(subsets=("U", "Q", "C"), extra_paths=extra)
t1 = cx.days < P.T1_END
for nm in ("C", "Cp"):
    f = cx.MM[nm][(0, 4)][2]; say(f"mean FIN mix (0,4) {nm}: T1-part {f[t1].mean():.2f} rest {f[~t1].mean():.2f}")
ARMS = {"A0": {R.LUC: "U", R.MFF: "U"}, "A2": {R.LUC: "Q", R.MFF: "C"}, "A3": {R.LUC: "U", R.MFF: "C"},
        "A2p": {R.LUC: "Q", R.MFF: "Cp"}, "A3p": {R.LUC: "U", R.MFF: "Cp"}}
if "Qp" in extra: ARMS["A2pp"] = {R.LUC: "Qp", R.MFF: "Cp"}
res = R.run(cx, ARMS, pers=("T1",), cont=False)
b = res["boot"]["A0"]
for a in ARMS:
    c = res["boot"][a]
    say(f"{a:5s} T1 boot: med -35% {c['menos_35 | T1']['med_mes']:7.0f} = {100 * c['menos_35 | T1']['med_mes'] / b['menos_35 | T1']['med_mes']:5.1f} % of A0 (need 95) | "
        f"p10 full {c['completo | T1']['p10_mes']:6.0f} | med zero {c['cero | T1']['med_mes']:6.0f} (A0 {b['cero | T1']['med_mes']:6.0f}) | "
        f"M2 avg {0.5 * (c['completo | T1']['neg60'] + c['menos_35 | T1']['neg60']):5.2f}")
open(os.path.join(OUT, "r5_cprime.out"), "w").write("\n".join(lines) + "\n")
