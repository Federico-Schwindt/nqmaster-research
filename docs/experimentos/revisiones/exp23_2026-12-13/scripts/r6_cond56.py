"""Review of exp 23, step 6: conditions 5 (December rules) and 6 (+4 ticks) recomputed with the independent runner for A0 and A1,
compared with exp23_firmas.json (reglas_dic / estres); unit check of the stress cost (D.pv, D.comm, SLIP).
Read-only. Output: r6_cond56.out"""
import os, sys, json, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rev_lib as R
O = R.O; P = R.P
OUT = os.path.dirname(os.path.abspath(__file__)); lines = []
def say(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); lines.append(s)
J = json.load(open(os.path.join(R.HERE, "exp23_firmas.json")))
from wrq_lib import getD, SLIP
import robust2_build as RB
D = getD(RB.NAME); say(f"units: D.pv {D.pv}  D.comm {D.comm}  SLIP {SLIP} -> 1 tick per side = {0.25 * D.pv:.2f} $, round trip extra tick in prop_wf cc = 1.00 $ per lot unit")
say("dic seat:", O.SEATS["L150 6c/3c [dic]"], P.FIRMS["LucidFlex150K_dic"])
cx = R.Ctx(subsets=("U", "Q"))
DIC = "L150 6c/3c [dic]"; plan = ((DIC, 5), (R.MFF, 3))
r5 = R.run(cx, {"A0": {DIC: "U", R.MFF: "U"}, "A1": {DIC: "U", R.MFF: "Q"}}, boot=False, plan=plan)
mx = 0.0
for a in ("A0", "A1"):
    for k, r in r5["cont"][a].items():
        ref = J["reglas_dic"][a][k]; mx = max(mx, abs(r["neg60"] - ref["neg60"]), abs(r["med_mes"] - ref["med_mes"]), abs(r["p10_mes"] - ref["p10_mes"]))
say(f"cond 5 cells (A0, A1, 3 edges x 2 periods) vs JSON reglas_dic: max diff {mx:.2e}")
say("cond 5 improvement T2:", {e: r5['cont']['A0'][f'{e} | T2']['neg60'] - r5['cont']['A1'][f'{e} | T2']['neg60'] for e in ('completo', 'menos_35')})
cxs = R.Ctx(subsets=("U", "Q"), extra=4.0)
r6 = R.run(cxs, {"A0": {R.LUC: "U", R.MFF: "U"}, "A1": {R.LUC: "U", R.MFF: "Q"}}, boot=False)
mx = 0.0
for a in ("A0", "A1"):
    for k, r in r6["cont"][a].items():
        ref = J["estres"][a][k]; mx = max(mx, abs(r["neg60"] - ref["neg60"]), abs(r["med_mes"] - ref["med_mes"]), abs(r["p10_mes"] - ref["p10_mes"]))
say(f"cond 6 cells vs JSON estres: max diff {mx:.2e}")
say("cond 6 improvement T2 full edge:", r6['cont']['A0']['completo | T2']['neg60'] - r6['cont']['A1']['completo | T2']['neg60'])
# size of the stress: mean daily extra cost, U mix (0,4), vs mean FIN
f0 = cx.MM["U"][(0, 4)][2]; f4 = cxs.MM["U"][(0, 4)][2]
say(f"U mix (0,4) mean FIN per day: base {f0.mean():.2f}, +4 ticks {f4.mean():.2f} (cost {f0.mean() - f4.mean():.2f} $/day per lot unit)")
open(os.path.join(OUT, "r6_cond56.out"), "w").write("\n".join(lines) + "\n")
