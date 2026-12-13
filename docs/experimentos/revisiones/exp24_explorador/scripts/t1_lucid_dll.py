"""Scout power check, T1 ONLY: Lucid Flex 150K DLL variant ($2,700 soft, list $323 vs $379)."""
import sys, numpy as np
sys.path.insert(0, "/home/user/nqmaster-research/research/mine")
import objective as O
P = O.P
days, M, FU, PER = O.setup(); n = len(days); idx = np.arange(n, dtype=np.int64); H = O.H; L = H + 25; lo, hi = 20, H; NB = 1000
FM = dict(P.FIRMS["MFFU50K"]); FM["dll"] = 1000.0; FM["hard"] = 0; P.FIRMS["MFFU50K_DLL"] = FM
def args(hc, Hm, kind, fee):
    if kind == "L150":
        A = dict(O.seat_args(FU, hc, "L150 6c/3c", Hm)); A["fee"] = fee; return A
    if kind == "LDLL":
        A = dict(O.seat_args(FU, hc, "L150 6c/3c", Hm)); A["fee"] = fee
        F2 = dict(P.FIRMS["LucidFlex150K"]); F2["dll"] = 2700.0; F2["hard"] = 0; A["ep"] = P.ep_of(F2, (0, 6, 6, 0, 0, 0, 0))
        _, _, fp0 = FU.tiers(hc, "LucidFlex150K", (3, 1687, 0, 6000, 0))
        r0 = FU.vec(hc, (300, 4), 3, 0, 0, 2700.0); r1 = FU.vec(hc, (0, 4), 3, 0, 0, 2700.0)
        A["tiers"] = (np.ascontiguousarray(np.array([r0[0], r1[0]])), np.ascontiguousarray(np.array([r0[1], r1[1]])), fp0); return A
    if kind == "MFFU":
        A = O.seat_args(FU, hc, "MFFU 1x8", Hm); A = dict(A); A["fee"] = fee; return A
    F = P.FIRMS["MFFU50K_DLL"]; ep = P.ep_of(F, (0, 1, 1, 0, 0, 0, 0))
    r0 = FU.vec(hc, (300, 4), 1, 0, 0, 1000.0); r1 = FU.vec(hc, (0, 4), 1, 0, 0, 1000.0)
    FL = np.ascontiguousarray(np.array([r0[0], r1[0]])); FC = np.ascontiguousarray(np.array([r0[1], r1[1]]))
    fp = np.array((2, 2000.0, 4100.0, 1e9, 1, 0, 0, 0, 0, 2000.0), np.float64)
    return dict(ep=ep, mix=(0, 8), fee=fee, tiers=(FL, FC, fp), act=0.0, Hh=Hm[(0, 8)])
VARS0 = {"base 3 MFFU $157": [("L150", 5, 215), ("MFFU", 3, 157)], "3 MFFU noDLL $165": [("L150", 5, 215), ("MFFU", 3, 165)],
        "3 MFFU DLL $120": [("L150", 5, 215), ("MDLL", 3, 120)], "5 MFFU DLL $120": [("L150", 5, 215), ("MDLL", 5, 120)]}
def plan(hc, Hm, x, cont, comp):
    tot = 0.0; fl = np.zeros(L); k = 0
    for kind, cnt, fee in comp:
        A = args(hc, Hm, kind, fee)
        for s in range(cnt):
            ev = np.zeros((O.MAXEV, 5))
            if cont:
                f = np.zeros(n); mm = np.zeros(n); O.run_seat(M, A, idx, int(x) + 5 * s, H, f, mm, ev); fl += f[x:x + L]; tot += f.sum() / 12
            else:
                f = np.zeros(L); mm = np.zeros(L); O.run_seat(M, A, x, 5 * s, H, f, mm, ev); fl += f; tot += f.sum() / 12
    return tot, fl
VARS = {"base L$215": [("L150", 5, 215), ("MFFU", 3, 157)], "L DLL2700 $215": [("LDLL", 5, 215), ("MFFU", 3, 157)], "L DLL2700 $183": [("LDLL", 5, 183), ("MFFU", 3, 157)]}
rng = np.random.default_rng(4242); PATHS = {}
for hc in P.HC:
    for per, ii in PER.items(): PATHS[(hc, per)] = [P.boot_idx(ii[0], ii[-1] + 1, L, rng) for _ in range(NB)]
for hc in (0.0, 0.35, 1.0):
    Hm = {m: P.haircut(days, M[m][2], hc) for m in ((0, 4), (0, 8))}
    ii = PER["T1"]; starts = np.arange(ii[0], ii[-1] + 2 - L, 5)
    for nm, comp in VARS.items():
        o = {}
        for lab, xs, cont in (("B", PATHS[(hc, "T1")], False), ("C", starts, True)):
            R = [plan(hc, Hm, x, cont, comp) for x in xs]; T = np.array([r[0] for r in R])
            o[lab] = (np.median(T), np.percentile(T, 10), 100 * np.mean([O.neg_windows(r[1], lo, hi)[0] for r in R]))
        print(f"hc{hc} T1 {nm:18s} BOOT med {o['B'][0]:7.0f} p10 {o['B'][1]:7.0f} M2 {o['B'][2]:5.1f} || CONTIG med {o['C'][0]:7.0f} p10 {o['C'][1]:7.0f} M2 {o['C'][2]:5.1f}", flush=True)
