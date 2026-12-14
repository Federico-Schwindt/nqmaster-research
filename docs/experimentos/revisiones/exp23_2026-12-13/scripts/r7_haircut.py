"""Review of exp 23, step 7: sensitivity of restriction (a) (A2, A3) and of condition 1-2 (A1) to the haircut basis. NOT pre-registered.
  OWN  (experiment): each subset loses hc x ITS OWN mean daily P&L per mix and period (prop_wf.haircut on its mix).
  FULL           : each subset loses hc x U's mean (the full set's edge per contract is what decays).
  LOTS           : each subset loses hc x U's mean x (subset lot units per day / U lot units per day): decay proportional to activity.
Applied to the eval mixes and to the funded tiers (Fund.H pre-filled). A0 is identical under the three.
Read-only. Output: r7_haircut.out"""
import os, sys, pickle, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rev_lib as R
O = R.O; P = R.P
OUT = os.path.dirname(os.path.abspath(__file__)); lines = []
def say(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); lines.append(s)

cx = R.Ctx()
days = cx.days; t1 = days < P.T1_END
lots = {}
for nm in ("U", "Q", "C"):
    _, Pc = pickle.load(open(os.path.join(R.SUB, f"acct2027_paths_{nm}.pkl"), "rb"))
    for cap, m in R.E.MIXES: lots[(nm, (cap, m))] = Pc[cap][2] + m * Pc[cap][3]
    del Pc
MIXES = R.E.MIXES


def hvec(nm, mix, hc, mode):
    fin_u = cx.MM["U"][mix][2]; fin = cx.MM[nm][mix][2]; h = np.zeros(len(days))
    for msk in (t1, ~t1):
        if mode == "OWN": h[msk] = hc * fin[msk].mean()
        elif mode == "FULL": h[msk] = hc * fin_u[msk].mean()
        else: h[msk] = hc * fin_u[msk].mean() * lots[(nm, mix)][msk].mean() / lots[("U", mix)][msk].mean()
    return h


for nm in ("Q", "C"):
    for mix in MIXES:
        say(f"{nm} mix {mix} hc=0.35 per-day haircut T1-part / rest: OWN {hvec(nm, mix, 0.35, 'OWN')[t1][0]:.2f}/{hvec(nm, mix, 0.35, 'OWN')[~t1][0]:.2f} "
            f"FULL {hvec(nm, mix, 0.35, 'FULL')[t1][0]:.2f}/{hvec(nm, mix, 0.35, 'FULL')[~t1][0]:.2f} LOTS {hvec(nm, mix, 0.35, 'LOTS')[t1][0]:.2f}/{hvec(nm, mix, 0.35, 'LOTS')[~t1][0]:.2f}")

ARMS = {"A0": {R.LUC: "U", R.MFF: "U"}, "A1": {R.LUC: "U", R.MFF: "Q"}, "A2": {R.LUC: "Q", R.MFF: "C"}, "A3": {R.LUC: "U", R.MFF: "C"}}
for mode in ("OWN", "FULL", "LOTS"):
    for nm in ("U", "Q", "C"):
        F = P.Fund(days, cx.MM[nm])
        for hc in P.HC:
            for mix in ((300, 4), (0, 4)): F.H[(hc, mix)] = hvec(nm, mix, hc, mode)
        cx.FU[nm] = F
    hmf = lambda hc: {nm: {m: hvec(nm, m, hc, mode) for m in ((0, 4), (0, 8))} for nm in ("U", "Q", "C")}
    res = R.run(cx, ARMS, hcs=(0.35,), hmf=hmf)
    b, bc = res["boot"]["A0"], res["cont"]["A0"]
    for a in ("A1", "A2", "A3"):
        c, cc = res["boot"][a], res["cont"][a]
        say(f"[{mode}] {a}: T1 boot med -35% {c['menos_35 | T1']['med_mes']:6.0f} = {100 * c['menos_35 | T1']['med_mes'] / b['menos_35 | T1']['med_mes']:5.1f} % of A0 "
            f"| T2 -35% M2 boot {c['menos_35 | T2']['neg60']:5.2f} (A0 {b['menos_35 | T2']['neg60']:5.2f}) cont {cc['menos_35 | T2']['neg60']:5.2f} (A0 {bc['menos_35 | T2']['neg60']:5.2f}) "
            f"-> cond-1 improvement at -35% {bc['menos_35 | T2']['neg60'] - cc['menos_35 | T2']['neg60']:+.2f}")
open(os.path.join(OUT, "r7_haircut.out"), "w").write("\n".join(lines) + "\n")
