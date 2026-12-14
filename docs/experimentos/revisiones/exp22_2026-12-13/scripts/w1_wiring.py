# Wiring check: each Lucid seat s gets contracts[s], X[s]; everything else identical to the 02 base seat.
import sys, os, numpy as np
sys.path.insert(0, "/home/user/nqmaster-research/research/mine"); os.chdir("/home/user/nqmaster-research/research/mine")
import exp22_tramos as E, objective as O, prop_wf as P
days, M, FU, PER = O.setup()
bad = 0
for rules in ("02", "dic"):
    for v, (ks, xs) in list(E.VARIANTS.items()) + [("rev_F2", (E.F2[::-1], E.BASE_X))]:
        seats = E.seat_list(ks, xs, rules)
        assert len(seats) == 8
        for hc in P.HC:
            Hm = {m: P.haircut(days, M[m][2], hc) for m in ((0, 4), (0, 8))}
            ref = O.seat_args(FU, hc, "L150 6c/3c", Hm)
            for s, (nm, off, luc) in enumerate(seats):
                A = O.seat_args(FU, hc, nm, Hm)
                if not luc:
                    R = O.seat_args(FU, hc, "MFFU 1x8", Hm)
                    ok = off == 5 * (s - 5) and all(np.array_equal(a, b) for a, b in zip(A["tiers"], R["tiers"])) and np.array_equal(A["ep"], R["ep"]) and A["fee"] == R["fee"] and A["mix"] == R["mix"]
                    if not ok: bad += 1; print("MFFU BAD", v, rules, s)
                    continue
                k, X = ks[s], xs[s]
                FL, FC, fp = A["tiers"]; rFL, rFC, rfp = ref["tiers"]
                exp_fp = rfp.copy(); exp_fp[2] = X
                eFL = np.array([FU.vec(hc, (300, 4), k, 0, 0)[0], FU.vec(hc, (0, 4), k, 0, 0)[0]])
                eFC = np.array([FU.vec(hc, (300, 4), k, 0, 0)[1], FU.vec(hc, (0, 4), k, 0, 0)[1]])
                # k scaling sanity: FC(k) == k/3 * FC(3) on the uncapped row (haircut scales with k too)
                lin = np.allclose(eFC[1], k / 3.0 * rFC[1])
                ep = A["ep"]; rep = ref["ep"].copy()
                if rules == "dic": rep[2] = 0.4; rep[3] = 3; rep[4] = 0.9 * 0.4 * 9000.0
                fee_ok = (A["fee"], A["fee_list"]) == ((215.0, 285.0) if rules == "02" else (379.0, 379.0))
                ok = off == 5 * s and np.array_equal(fp, exp_fp) and np.array_equal(FL, eFL) and np.array_equal(FC, eFC) and np.array_equal(ep, rep) and fee_ok and A["act"] == 0.0 and A["mix"] == (0, 4) and np.array_equal(A["Hh"], ref["Hh"]) and lin
                if not ok: bad += 1; print("LUCID BAD", v, rules, hc, s, k, X, fp, exp_fp, ep, rep, A["fee"], lin)
print("fp base:", O.seat_args(FU, 0.0, "L150 6c/3c", {m: P.haircut(days, M[m][2], 0.0) for m in ((0, 4), (0, 8))})["tiers"][2])
print("ep base:", O.seat_args(FU, 0.0, "L150 6c/3c", {m: P.haircut(days, M[m][2], 0.0) for m in ((0, 4), (0, 8))})["ep"])
print("ep dic :", O.seat_args(FU, 0.0, E.seat_name(3, 6000.0, "dic"), {m: P.haircut(days, M[m][2], 0.0) for m in ((0, 4), (0, 8))})["ep"])
print("FIRMS dic vs base diff keys:", {k: (P.FIRMS['LucidFlex150K'][k], P.FIRMS['LucidFlex150K_dic'][k]) for k in P.FIRMS['LucidFlex150K'] if P.FIRMS['LucidFlex150K'][k] != P.FIRMS['LucidFlex150K_dic'][k]})
print("seat order F2:", [(n, o) for n, o, l in E.seat_list(E.F2, E.BASE_X)])
print("seat order rev F2:", [(n, o) for n, o, l in E.seat_list(E.F2[::-1], E.BASE_X[::-1])])
print("WIRING BAD =", bad)
