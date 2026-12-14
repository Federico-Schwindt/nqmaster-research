"""B1 decomposition: capacity (5 vs 3 seats) vs product (DLL vs no DLL) vs fee ($120 vs $165), per-seat economics, T2 (and T1 for info).
Same bootstrap paths / contiguous starts as the plan. Run from research/mine: python3 -B r2_decomp.py -> r2_decomp.json"""
import os, sys, json, time, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.getcwd())
import r1_conditions as R
P = R.P; O = R.O

CONFX = {"D": [("L_dic", 379.0, 5), ("M", 165.0, 3)], "B1": [("L_dic", 379.0, 5), ("M_dll", 120.0, 5)],
         "3dll@120": [("L_dic", 379.0, 5), ("M_dll", 120.0, 3)], "3dll@165": [("L_dic", 379.0, 5), ("M_dll", 165.0, 3)],
         "5nodll@165": [("L_dic", 379.0, 5), ("M", 165.0, 5)], "5nodll@120": [("L_dic", 379.0, 5), ("M", 120.0, 5)],
         "3nodll@165+2dll@120": [("L_dic", 379.0, 5), ("M", 165.0, 3), ("M_dll_off15", 120.0, 2)]}


def plan(W, hc, conf, idx, s0, n):
    flow = np.zeros(R.L); tot = 0.0; seats = []
    for name, fee, cnt in CONFX[conf]:
        off = 15 if name.endswith("_off15") else 0; A = W.kind(hc, name.replace("_off15", ""), fee)
        for s in range(cnt):
            f = R.run_seat(W, A, idx, s0 + off + 5 * s, n); flow += f[s0:s0 + R.L]; tot += f.sum() / 12.0; seats.append(f.sum() / 12.0)
    return flow, tot, seats


def main():
    t0 = time.time(); days, M = P.build_mix(); days = np.asarray(days)
    PER = {"T1": np.nonzero(days < R.T1_END)[0], "T2": np.nonzero((days >= R.T1_END) & (days < 20261001))[0]}
    W = R.World(days, M); BP = R.boot_paths(PER); n = len(days); out = {}
    for per in ("T2", "T1"):
        for hc in R.HCS:
            ii = PER[per]; starts = np.arange(ii[0], ii[-1] + 2 - R.L, 5)
            for src, xs in (("boot", BP[(hc, per)]), ("cont", starts)):
                res = {c: dict(tot=[], n60=[], seats=[]) for c in CONFX}
                for x in xs:
                    for c in CONFX:
                        if src == "boot": fl, t, se = plan(W, hc, c, x, 0, R.L)
                        else: fl, t, se = plan(W, hc, c, np.arange(n, dtype=np.int64), int(x), n)
                        res[c]["tot"].append(t); res[c]["n60"].append(R.neg60(fl)); res[c]["seats"].append(se)
                cell = {}
                for c in CONFX:
                    t = np.array(res[c]["tot"]); d = np.array(res["D"]["tot"]); S = np.array(res[c]["seats"])
                    g = t - d
                    cell[c] = dict(med=float(np.median(t)), M2=100 * float(np.mean(res[c]["n60"])), gain_mean=float(g.mean()), gain_p_better=100 * float((g > 1e-9).mean()),
                                   mffu_seat_mean=[float(v) for v in S[:, 5:].mean(0)], lucid_seat_mean=float(S[:, :5].mean()))
                out[f"{per} {src} {R.HN[hc]}"] = cell
                print(per, src, R.HN[hc], {c: (round(v["gain_mean"]), round(v["gain_p_better"], 1), [round(q) for q in v["mffu_seat_mean"]]) for c, v in cell.items()}, f"{time.time()-t0:.0f}s", flush=True)
    json.dump(out, open(os.path.join(HERE, "r2_decomp.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
