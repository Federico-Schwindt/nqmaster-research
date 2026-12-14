# (a) independent contiguous recompute of the reversed-order control and the December-rules runs; (b) report regenerated from JSON vs committed.
import sys, os, json, numpy as np, subprocess
sys.path.insert(0, "/home/user/nqmaster-research/research/mine"); os.chdir("/home/user/nqmaster-research/research/mine")
import objective as O, prop_wf as P
J = json.load(open("exp22_tramos.json"))
days, M, FU, PER = O.setup(); n = len(days); H = 252; L = 277; idx = np.arange(n, dtype=np.int64)
Fd = dict(P.FIRMS["LucidFlex150K"]); Fd.update(cons=0.4, mind=3, G=3240.0)   # exact 3240, independent of the script's dict
FM = P.FIRMS["MFFU50K"]; HCN = {0.0: "completo", 0.35: "menos_35", 1.0: "cero"}
def run(hc, Hm, ks, xs, s0, dic):
    flow = np.zeros(L); tot = 0.0
    for s in range(8):
        if s < 5:
            A = dict(ep=P.ep_of(Fd if dic else P.FIRMS["LucidFlex150K"], (0, 6, 6, 0, 0, 0, 0)), mix=(0, 4), fee=379.0 if dic else 215.0,
                     tiers=FU.tiers(hc, "LucidFlex150K", (ks[s], 1687, 0, xs[s], 0)), act=0.0, Hh=Hm[(0, 4)]); off = 5 * s
        else:
            A = dict(ep=P.ep_of(FM, (0, 1, 1, 0, 0, 0, 0)), mix=(0, 8), fee=157.0, tiers=FU.tiers(hc, "MFFU50K", (1, 2000, 0, 4100, 0)), act=0.0, Hh=Hm[(0, 8)]); off = 5 * (s - 5)
        f = np.zeros(n); mm = np.zeros(n); ev = np.zeros((O.MAXEV, 5)); O.run_seat(M, A, idx, s0 + off, H, f, mm, ev); flow += f[s0:s0 + L]; tot += f.sum() / 12
    return flow, tot
def m2(fl): return 100 * float(np.mean([(np.convolve(f[20:252], np.ones(60), "valid") < -1e-9).mean() for f in fl]))
F2 = (2, 2, 3, 4, 4); B = (3,) * 5; X = (6000.0,) * 5; worst = 0.0
for hc in P.HC:
    Hm = {m: P.haircut(days, M[m][2], hc) for m in ((0, 4), (0, 8))}
    for per, ii in PER.items():
        st = np.arange(ii[0], ii[-1] + 2 - L, 5); key = f"{HCN[hc]} | {per}"
        for lab, ks, dic, ref in (("rev", F2[::-1], False, J["orden_inverso"][key]), ("dicBase", B, True, J["reglas_dic"]["Base"][key]), ("dicF2", F2, True, J["reglas_dic"]["F2"][key])):
            fl, to = zip(*[run(hc, Hm, ks, X, int(s), dic) for s in st]); to = np.array(to)
            d = max(abs(m2(fl) - ref["neg60"]), abs(np.median(to) - ref["med_mes"]), abs(np.percentile(to, 10) - ref["p10_mes"])); worst = max(worst, d)
            if d > 1e-6: print("DIFF", lab, key, m2(fl), ref["neg60"], np.median(to), ref["med_mes"])
print("rev/dic independent recompute, max diff:", worst)
# (b) regenerate report from JSON into scratch and diff
import exp22_tramos as E
E.MD = "/tmp/claude-0/s/213661026531/scratchpad/rev22/regen.md"; E.write_md(J)
print(subprocess.run(["diff", E.MD, "/home/user/nqmaster-research/docs/experimentos/22_cuentas_escalonadas.md"], capture_output=True, text=True).stdout or "report == regen from JSON")
