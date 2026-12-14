"""Contiguous conditions (c, d, f, g) of B1 and B2 with the T2 start grid shifted by 0..4 days (engine conventions, plan as in exp24).
Run from research/mine: python3 -B r8_phases.py -> r8_phases.json"""
import os, sys, json, time, pickle, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.getcwd())
import r1_conditions as R
P = R.P


def main():
    t0 = time.time(); days, M = P.build_mix(); days = np.asarray(days)
    PER = {"T2": np.nonzero((days >= R.T1_END) & (days < 20261001))[0]}; ii = PER["T2"]
    W = R.World(days, M)
    from seats_plan import gold_paths
    d0, P0 = pickle.load(open(P.SRC, "rb")); d0 = np.asarray(d0); g = gold_paths(d0, "Robust"); MS = {}
    for cap, m in ((0, 4), (0, 8), (300, 4)):
        a, b, ca, cb = P0[cap]; cc = 5.0 * (ca + m * cb)
        LO = a[0] - g[0] + m * b[0] - cc[:, None]; CL = a[1] - g[1] + m * b[1] - cc[:, None]; FIN = a[2] - g[2] + m * b[2] - cc
        MS[(cap, m)] = (np.ascontiguousarray(np.minimum(LO, CL)), np.ascontiguousarray(CL), FIN)
    WS = R.World(d0, MS); out = {}
    for ph in range(5):
        st = np.arange(ii[0] + ph, ii[-1] + 2 - R.L, 5); C = {hc: R.cell(W, hc, ["D", "B1", "B2"], starts=st) for hc in R.HCS}; S = R.cell(WS, 0.0, ["D", "B1", "B2"], starts=st)
        rec = {}
        for arm in ("B1", "B2"):
            c1 = R.pair(C[0.0][arm], C[0.0]["D"])["media"]; c2 = R.pair(C[0.35][arm], C[0.35]["D"])["media"]
            d1 = 100 * (C[0.0][arm]["n60"].mean() - C[0.0]["D"]["n60"].mean()); d2 = 100 * (C[0.35][arm]["n60"].mean() - C[0.35]["D"]["n60"].mean())
            f = float(np.median(C[1.0][arm]["tot"]) - np.median(C[1.0]["D"]["tot"]))
            gs = R.pair(S[arm], S["D"])["media"]; gm = 100 * (S[arm]["n60"].mean() - S["D"]["n60"].mean())
            rec[arm] = dict(c_full=c1, c_m35=c2, d_full=d1, d_m35=d2, f_cont=f, g_gain=gs, g_dM2=gm,
                            ok_c=bool(c1 > 0 and c2 >= 0), ok_d=bool(d1 <= 2 and d2 <= 2), ok_f=bool(f >= -200), ok_g=bool(gs > 0 and gm <= 2))
        out[f"phase{ph}"] = rec
        print(ph, {a: {k: (round(v, 2) if isinstance(v, float) else v) for k, v in r.items()} for a, r in rec.items()}, f"{time.time()-t0:.0f}s", flush=True)
    json.dump(out, open(os.path.join(HERE, "r8_phases.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
