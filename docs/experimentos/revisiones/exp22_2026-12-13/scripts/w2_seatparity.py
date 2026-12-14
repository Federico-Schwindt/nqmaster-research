# Extend objective.selftest to the variant seats (k=2/4, X=4600..8000, dic rules): seat_flow must equal prop_wf.seat.
import sys, os, numpy as np
sys.path.insert(0, "/home/user/nqmaster-research/research/mine"); os.chdir("/home/user/nqmaster-research/research/mine")
import exp22_tramos as E, objective as O, prop_wf as P
days, M, FU, PER = O.setup(); rng = np.random.default_rng(99); bad = tot = 0
names = [E.seat_name(k, x, r) for r in ("02", "dic") for k, x in ((2, 6000.0), (4, 6000.0), (3, 4600.0), (3, 8000.0), (2, 4600.0), (4, 8000.0), (3, 6000.0))]
H = O.H
for hc in P.HC:
    Hm = {m: P.haircut(days, M[m][2], hc) for m in ((0, 4), (0, 8))}
    for per, ii in PER.items():
        for nm in names:
            A = O.seat_args(FU, hc, nm, Hm); LO, CL, _ = M[A["mix"]]; FL, FC, fp = A["tiers"]
            for _ in range(60):
                bi = P.boot_idx(ii[0], ii[-1] + 1, H, rng); o = np.zeros(7)
                P.seat(LO, CL, A["Hh"], A["ep"], A["fee"], FL, FC, fp, bi, 0, H, o, A["act"])
                f = np.zeros(H); mm = np.zeros(H); ev = np.zeros((O.MAXEV, 5)); k = O.run_seat(M, A, bi, 0, H, f, mm, ev); Ev = ev[:k]
                pays = np.nonzero(f > 0)[0]; first = float(pays[0]) if len(pays) else -1.0
                got = (round(f.sum(), 6), k, int((Ev[:, 1] == 1).sum()), int((Ev[:, 3] >= 0).sum()), int(Ev[:, 4].sum()), first)
                exp = (round(o[0], 6), int(o[1]), int(o[2]), int(o[3]), int(o[4]), o[5])
                neg = set(np.nonzero(f < 0)[0].tolist()); starts = set(Ev[:, 0].astype(int).tolist())
                tot += 1
                if got != exp or abs(mm.sum() - f.sum()) > 1e-6 or neg != starts:
                    bad += 1
                    if bad < 5: print("DIFF", nm, hc, per, got, exp, neg == starts)
print(f"variant seat parity: {tot} seats, {bad} diffs")
