"""Condition (f) of B1 (zero-edge median change, bootstrap and contiguous T2) under DLL conventions and start-grid phases.
Also the paired mean / median of paired differences, and D / B1 quantiles around the median.
Run from research/mine: python3 -B r5_f_detail.py -> r5_f_detail.json"""
import os, sys, json, time, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.getcwd())
import r1_conditions as R
import r3_dll_conv as V
P = R.P

COMB = [(0, 0), (1, 1), (1, 0), (0, 1), (2, 0), (0, 2), (3, 0)]


def main():
    t0 = time.time(); days, M = P.build_mix(); days = np.asarray(days); n = len(days)
    PER = {"T1": np.nonzero(days < R.T1_END)[0], "T2": np.nonzero((days >= R.T1_END) & (days < 20261001))[0]}
    W = R.World(days, M); BP = R.boot_paths(PER); TV = {(hc, fm): V.tiers_v(W, hc, fm) for hc in R.HCS for fm in range(4)}
    out = {}
    V.COMBOS[:] = COMB
    ii = PER["T2"]
    for label, xs, boot in [("boot", BP[(1.0, "T2")], True)] + [(f"cont phase{ph}", np.arange(ii[0] + ph, ii[-1] + 2 - R.L, 5), False) for ph in range(5)]:
        C = V.cells(W, [1.0], xs, boot, TV)[1.0]; d = C["D"]["tot"]; rec = {"D_med": float(np.median(d)), "D_q45_55": [float(np.percentile(d, 45)), float(np.percentile(d, 55))], "n": len(d)}
        for c in COMB:
            b = C[c]["tot"]; g = b - d
            rec[f"eval{c[0]}_fund{c[1]}"] = dict(f_diff_of_medians=float(np.median(b) - np.median(d)), paired_mean=float(g.mean()), median_of_paired=float(np.median(g)),
                                                 B1_med=float(np.median(b)), B1_q45_55=[float(np.percentile(b, 45)), float(np.percentile(b, 55))])
        out[label] = rec
        print(label, {k: (round(v["f_diff_of_medians"]), round(v["paired_mean"]), round(v["median_of_paired"])) for k, v in rec.items() if k.startswith("eval")}, f"D med {rec['D_med']:.0f}", f"{time.time()-t0:.0f}s", flush=True)
    json.dump(out, open(os.path.join(HERE, "r5_f_detail.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
