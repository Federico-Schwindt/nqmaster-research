"""Review of exp 23, step 4: the declared difference (Q filtered vs Q recomputed with NinjaTrader's confluence rules), quantified.
Q' = cand16 'UltraWR' (= UltraR - ON07 - LON - ICT with conflict filter, agreement, confluence A/B and context rules recomputed by
cand16.py) + CPI09 exactly as sniper_life.build() adds it, then the same steps as exp23_paths.build_subset (campaign days, conflict_filter,
SkipShortSessions, caps 0/150/300, gold added so that exp23_firmas.mix_of removes it).
Then every T2 acceptance condition (1-6) and the T1 restrictions for A1' = Lucid U / MFFU Q', against A0, on the experiment's paths.
Read-only on the repo; Q' trades are written to this folder. Output: r4_qprime.out / r4_qprime.json"""
import os, sys, json, pickle, time, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rev_lib as R
O = R.O; P = R.P; E = R.E
OUT = os.path.dirname(os.path.abspath(__file__)); lines = []
def say(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); lines.append(s)

import robust2_build as RB
from robust2_life import full_paths
from wrq_lib import getD
from wrq_port import conflict_filter
assert os.path.abspath(RB.SP).endswith("research/tmp/scratch")
Ent = RB.setup(); D = getD(RB.NAME)
days, PU = pickle.load(open(os.path.join(R.SUB, "acct2027_paths_U.pkl"), "rb")); days = np.asarray(days); del PU
HERE = R.HERE


def sniper_build(setname):
    """sniper_life.build() with another cand16 set."""
    X = pickle.load(open(os.path.join(HERE, "cand16_trades.pkl"), "rb"))[setname][0]
    C = pickle.load(open(os.path.join(HERE, "ultraq_trades.pkl"), "rb"))["UltraQ"][0]; C = C[C["mod"] == "CPI09"].copy()
    key = pd.Series(np.arange(len(D.o)), index=pd.MultiIndex.from_arrays([D.date, D.sm])); key = key[~key.index.duplicated()]
    C["fi"] = [key.get((a, b), -1) for a, b in zip(C.date, C.tin)]; C["xi"] = [key.get((a, b), -1) for a, b in zip(C.date, C.tout)]
    C = C[(C.fi >= 0) & (C.xi >= 0)].copy(); C["e"] = D.o[C.fi.to_numpy()]
    C["risk"] = 0.35 * D.atr[D.day[C.fi.to_numpy()]] * D.pv
    X = RB.attach(X, Ent)
    cols = ["date", "mod", "tin", "tout", "d", "u", "fi", "xi", "w", "e", "risk"]
    return pd.concat([X[cols], C[cols]], ignore_index=True).dropna(subset=["e"]).sort_values(["date", "tin"]).reset_index(drop=True)


# sanity: sniper_build('UltraR') must equal sniper_life.build (the U input)
from sniper_life import build as sbuild
T_ref = sbuild(Ent, D); T_r = sniper_build("UltraR")
say("sanity sniper_build('UltraR') == sniper_life.build:", T_ref.equals(T_r), len(T_ref), len(T_r))

rth = (D.om >= 570) & (D.om < 960); last = pd.Series(D.om[rth]).groupby(D.day[rth]).max().reindex(range(D.nd)).fillna(0).to_numpy()
short = set(D.daydate[np.where(last < 959)[0]].tolist())
T = sniper_build("UltraWR"); T = T[T.date.isin(days)]
X = conflict_filter(T.sort_values(["date", "tin"]).reset_index(drop=True)); X = X[~X.date.isin(short)]
XQ = pickle.load(open(os.path.join(R.SUB, "acct2027_trades_Q.pkl"), "rb"))
k = ["date", "mod", "tin", "d"]
M = XQ[k + ["w", "u"]].merge(X[k + ["w", "u"]], on=k, how="outer", suffixes=("_q", "_qp"), indicator=True)
both = M[M._merge == "both"]
say(f"Q (filtered, experiment) {len(XQ)} trades vs Q' (recomputed) {len(X)}: only in Q {int((M._merge == 'left_only').sum())}, only in Q' {int((M._merge == 'right_only').sum())}, "
    f"same trade other lot w {int((np.abs(both.w_q - both.w_qp) > 1e-9).sum())}, other u {int((np.abs(both.u_q - both.u_qp) > 1e-6).sum())}")
say("   only in Q' by module:", M[M._merge == "right_only"]["mod"].value_counts().to_dict())
say("   only in Q by module:", M[M._merge == "left_only"]["mod"].value_counts().to_dict())
say(f"   sum u*w per trade-day: Q {float((XQ.u * XQ.w).sum()):.0f}  Q' {float((X.u * X.w).sum()):.0f}")
pickle.dump(X.reset_index(drop=True), open(os.path.join(OUT, "qprime_trades.pkl"), "wb"))

g = R.gold_paths(days, "Robust"); S = X["mod"].isin(["MOM1030", "CPI09"]); PQp = {}
for cap in (0, 150, 300):
    R0 = X[~S]; S1 = X[S].assign(w=1.0)
    if cap: R0 = R0[R0.risk <= cap]; S1 = S1[S1.risk / S1.w.clip(lower=1) <= cap]
    a = full_paths(R0, days); a = (a[0] + g[0], a[1] + g[1], a[2] + g[2])
    PQp[cap] = (a, full_paths(S1, days), R0.w.groupby(R0.date).sum().reindex(days, fill_value=0).to_numpy(), S1.w.groupby(S1.date).sum().reindex(days, fill_value=0).to_numpy())

cx = R.Ctx(subsets=("U", "Q"), extra_paths={"Qp": PQp})
t1 = cx.days < P.T1_END
for nm in ("Q", "Qp"):
    f = cx.MM[nm][(0, 8)][2]; say(f"mean FIN mix (0,8) {nm}: T1-part {f[t1].mean():.2f} rest {f[~t1].mean():.2f}")
ARMS = {"A0": {R.LUC: "U", R.MFF: "U"}, "A1": {R.LUC: "U", R.MFF: "Q"}, "A1p": {R.LUC: "U", R.MFF: "Qp"}}
res = R.run(cx, ARMS)

# exp23 check: A0 / A1 cells must equal the JSON
J = json.load(open(os.path.join(HERE, "exp23_firmas.json"))); mx = 0.0
for src in ("boot", "cont"):
    for a in ("A0", "A1"):
        for kk, r in res[src][a].items(): mx = max(mx, abs(r["neg60"] - J[src][a][kk]["neg60"]), abs(r["med_mes"] - J[src][a][kk]["med_mes"]))
say(f"A0/A1 reproduce exp23_firmas.json: max diff {mx:.2e}")


def restr(c, b, per):
    a = c[f"menos_35 | {per}"]["med_mes"] >= 0.95 * b[f"menos_35 | {per}"]["med_mes"]; bb = c[f"completo | {per}"]["p10_mes"] >= 1600.0
    z = b[f"cero | {per}"]["med_mes"]; cc = c[f"cero | {per}"]["med_mes"] >= z - 0.05 * abs(z); return dict(a=bool(a), b=bool(bb), c=bool(cc))


for cand in ("A1", "A1p"):
    b, c, bc, cc = res["boot"]["A0"], res["boot"][cand], res["cont"]["A0"], res["cont"][cand]
    say(f"\n== {cand} vs A0")
    say(f"T1 restrictions {restr(c, b, 'T1')}  | T1 bootstrap M2 avg {0.5 * (c['completo | T1']['neg60'] + c['menos_35 | T1']['neg60']):.2f} (A0 {0.5 * (b['completo | T1']['neg60'] + b['menos_35 | T1']['neg60']):.2f})")
    for e in ("completo", "menos_35", "cero"):
        say(f"  {e:9s} boot T2 med {c[f'{e} | T2']['med_mes']:8.0f} (A0 {b[f'{e} | T2']['med_mes']:8.0f}) M2 {c[f'{e} | T2']['neg60']:6.2f} (A0 {b[f'{e} | T2']['neg60']:6.2f}) | "
            f"cont T2 med {cc[f'{e} | T2']['med_mes']:8.0f} M2 {cc[f'{e} | T2']['neg60']:6.2f} (A0 {bc[f'{e} | T2']['neg60']:6.2f})")
    c1 = {e: bc[f"{e} | T2"]["neg60"] - cc[f"{e} | T2"]["neg60"] for e in ("completo", "menos_35")}
    c2 = {e: b[f"{e} | T2"]["neg60"] - c[f"{e} | T2"]["neg60"] for e in ("completo", "menos_35")}
    sh = {e: 100 * float(np.mean(np.array(c[f"{e} | T2"]["path_m2"]) <= np.array(b[f"{e} | T2"]["path_m2"]) + 1e-12)) for e in ("completo", "menos_35")}
    say(f"  cond 1 contiguous M2 improvement (>= 3.0): {c1}")
    say(f"  cond 2 bootstrap M2 improvement (>= 1.0): {c2}, paths not worse {sh}")
    say(f"  cond 3 T2 restrictions {restr(c, b, 'T2')}")
    say(f"  cond 4 corr A0 {b['completo | T2']['corr']:.3f} -> {c['completo | T2']['corr']:.3f} (drop {b['completo | T2']['corr'] - c['completo | T2']['corr']:.3f}, need 0.20)")

# conditions 5 (December rules) and 6 (+4 ticks) for A1p, contiguous T2
res5 = R.run(cx, {"A0": {"L150 6c/3c [dic]": "U", R.MFF: "U"}, "A1p": {"L150 6c/3c [dic]": "U", R.MFF: "Qp"}}, pers=("T2",), boot=False,
             plan=(("L150 6c/3c [dic]", 5), (R.MFF, 3)))
d5 = {e: res5["cont"]["A0"][f"{e} | T2"]["neg60"] - res5["cont"]["A1p"][f"{e} | T2"]["neg60"] for e in ("completo", "menos_35")}
say(f"  cond 5 (A1p) December rules contiguous M2 improvement (>= 1.5): {d5}")
cxs = R.Ctx(subsets=("U",), extra=4.0, extra_paths={"Qp": PQp})
res6 = R.run(cxs, {"A0": {R.LUC: "U", R.MFF: "U"}, "A1p": {R.LUC: "U", R.MFF: "Qp"}}, hcs=(0.0,), pers=("T2",), boot=False)
say(f"  cond 6 (A1p) +4 ticks contiguous M2 improvement full edge (>= 1.5): {res6['cont']['A0']['completo | T2']['neg60'] - res6['cont']['A1p']['completo | T2']['neg60']:.3f}"
    f"  (A0 stressed M2 {res6['cont']['A0']['completo | T2']['neg60']:.2f}, JSON A0 stressed {J['estres']['A0']['completo | T2']['neg60']:.2f})")
open(os.path.join(OUT, "r4_qprime.out"), "w").write("\n".join(lines) + "\n")
json.dump({src: {a: {k: {kk: vv for kk, vv in r.items() if kk != "path_m2"} for k, r in d.items()} for a, d in res[src].items()} for src in res},
          open(os.path.join(OUT, "r4_qprime.json"), "w"), indent=1)
