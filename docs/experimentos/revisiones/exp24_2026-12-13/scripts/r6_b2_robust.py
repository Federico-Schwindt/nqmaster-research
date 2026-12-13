"""B2 robustness. Gain = (5 Lucid seats of B2) - (5 Lucid seats of D); the MFFU seats are identical in both and cancel.
1. Condition (c) at H = 252 with the contiguous start grid shifted by 0..4 days (T2), full edge and -35 %.
2. Horizon: the same paired gain per month with 504-day seats (contiguous T2 and bootstrap T2, 1000 paths, rng 4242-like order not needed).
3. Horizon accounting at H = 252: eval fees per seat with no in-horizon return (eval still open at the horizon, or passed but its funded
   account never started before the horizon), D vs B2.
Run from research/mine: python3 -B r6_b2_robust.py -> r6_b2_robust.json"""
import os, sys, json, time, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.getcwd())
import r1_conditions as R
P = R.P; O = R.O


def lucid_gain(W, hc, idx, s0, Hh_, n):
    A_std = W.kind(hc, "L_dic", 379.0); A_pre = W.kind(hc, "L_pre", 379.0); LO, CL, _ = W.M[(0, 4)]; FL, FC, fp = A_std["tiers"]
    tot = {"D": 0.0, "B2": 0.0}; dead = {"D": 0, "B2": 0}
    for s in range(5):
        a = s0 + 5 * s; end = a + Hh_
        f = np.zeros(n); mm = np.zeros(n); ev = np.zeros((O.MAXEV, 5))
        k = O.seat_flow(LO, CL, A_std["Hh"], A_std["ep"], 379.0, FL, FC, fp, idx, a, end, f, mm, ev, 0.0); tot["D"] += f.sum()
        E = ev[:k]; dead["D"] += int((E[:, 1] == 0).sum()) + int(((E[:, 1] == 1) & (E[:, 2] >= end - 1)).sum())
        g = np.zeros(n); log = []
        R.seat_b2(W, A_pre, idx, a, end, g, 4, log); tot["B2"] += g.sum()
        ev_ = [x for x in log if x[0] == "eval"]; fu = [x for x in log if x[0] == "fund"]
        npass = sum(1 for x in ev_ if x[2] == 1); dead["B2"] += sum(1 for x in ev_ if x[2] == 0) + (npass - len(fu))
    return tot, dead


def main():
    t0 = time.time(); days, M = P.build_mix(); days = np.asarray(days); n = len(days); idx = np.arange(n, dtype=np.int64)
    PER = {"T1": np.nonzero(days < R.T1_END)[0], "T2": np.nonzero((days >= R.T1_END) & (days < 20261001))[0]}
    W = R.World(days, M); out = {"phase": {}, "horizon504": {}, "dead_fees_252": {}}
    ii = PER["T2"]
    for hc in (0.0, 0.35):
        for ph in range(5):
            st = np.arange(ii[0] + ph, ii[-1] + 2 - R.L, 5); g = []
            for s0 in st:
                t, _ = lucid_gain(W, hc, idx, int(s0), R.H, n); g.append((t["B2"] - t["D"]) / 12.0)
            g = np.array(g); out["phase"][f"{R.HN[hc]} phase{ph}"] = dict(mean=float(g.mean()), p_better=100 * float((g > 1e-9).mean()), p_worse=100 * float((g < -1e-9).mean()), n=len(g))
        print("phase", hc, {k: round(v["mean"]) for k, v in out["phase"].items() if k.startswith(R.HN[hc])}, f"{time.time()-t0:.0f}s", flush=True)
        # dead fees at H=252, phase 0, contiguous
        st = np.arange(ii[0], ii[-1] + 2 - R.L, 5); dd = {"D": 0, "B2": 0}
        for s0 in st:
            _, d = lucid_gain(W, hc, idx, int(s0), R.H, n); dd["D"] += d["D"]; dd["B2"] += d["B2"]
        out["dead_fees_252"][f"cont {R.HN[hc]}"] = {k: dict(evals_per_plan=v / len(st), usd_per_month=379.0 * v / len(st) / 12.0) for k, v in dd.items()}
        # 504-day horizon
        H2 = 504; L2 = H2 + 25; st = np.arange(ii[0], ii[-1] + 2 - L2, 5); g = []
        for s0 in st:
            t, _ = lucid_gain(W, hc, idx, int(s0), H2, n); g.append((t["B2"] - t["D"]) / 24.0)
        g = np.array(g); out["horizon504"][f"cont {R.HN[hc]}"] = dict(mean=float(g.mean()), p_better=100 * float((g > 1e-9).mean()), p_worse=100 * float((g < -1e-9).mean()), n=len(g))
        rng = np.random.default_rng(4243); g = []
        for b in range(1000):
            bi = R.my_boot_idx(ii[0], ii[-1] + 1, L2, rng); t, _ = lucid_gain(W, hc, bi, 0, H2, L2); g.append((t["B2"] - t["D"]) / 24.0)
        g = np.array(g); out["horizon504"][f"boot {R.HN[hc]}"] = dict(mean=float(g.mean()), p_better=100 * float((g > 1e-9).mean()), p_worse=100 * float((g < -1e-9).mean()), n=len(g))
        print(hc, out["dead_fees_252"], out["horizon504"], f"{time.time()-t0:.0f}s", flush=True)
    json.dump(out, open(os.path.join(HERE, "r6_b2_robust.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
