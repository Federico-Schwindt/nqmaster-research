"""Check of the scout's headline diagnostics (docs/experimentos/revisiones/exp24_explorador/informe.md, M2 section).
1. Strategy alone (per base contract = (0,4) mix FIN, minus the objective haircut): share of 60-day windows with negative P&L,
   (A) sampled like the scout (plan contiguous starts every 5 days, windows on days 20..252 of each start), (B) every 60-day window
   fully inside the period, (C) every window whose START is in the period (may run past T1 end; only for T1 information).
2. Contiguous T1 M2 of the October plan with the Lucid eval at 6 / 7 / 8 contracts (funded 3), full edge.
3. How noisy is contiguous M2: same plan, start grid shifted by 0..4 days; and a moving-block bootstrap over starts.
Run from research/mine: python3 -B r4_scout_diag.py -> r4_scout_diag.json"""
import os, sys, json, time, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.getcwd())
import r1_conditions as R
P = R.P; O = R.O


def main():
    t0 = time.time(); days, M = P.build_mix(); days = np.asarray(days); n = len(days); idx = np.arange(n, dtype=np.int64)
    PER = {"T1": np.nonzero(days < R.T1_END)[0], "T2": np.nonzero((days >= R.T1_END) & (days < 20261001))[0]}
    out = {"strategy_alone": {}, "eval_size_T1_cont_full": {}, "grid_phase": {}, "block_boot": {}}
    for hc in (0.0, 0.35):
        pnl = M[(0, 4)][2] - R.haircut(days, M[(0, 4)][2], hc); cp = np.concatenate([[0.0], np.cumsum(pnl)])
        for per, ii in PER.items():
            starts = np.arange(ii[0], ii[-1] + 2 - R.L, 5); A = []
            for s0 in starts:
                a = s0 + 20 + np.arange(252 - 20 - 60 + 1); A += list(cp[a + 60] - cp[a] < 0)
            a = np.arange(ii[0], ii[-1] + 2 - 60); B = cp[a + 60] - cp[a] < 0
            a2 = np.arange(ii[0], min(ii[-1] + 1, n - 60)); C = cp[a2 + 60] - cp[a2] < 0
            out["strategy_alone"][f"hc{hc} {per}"] = dict(scout_sampling=100 * float(np.mean(A)), all_windows_inside=100 * float(B.mean()), windows_starting_inside=100 * float(C.mean()),
                                                         mean_daily=float(pnl[ii].mean()))
    print(json.dumps(out["strategy_alone"], indent=1), flush=True)
    W = R.World(days, M)

    def lucid_k(hc, k):
        e = R.ep(9000., 4500., 0.5, 1, 4050., 0., k)
        return dict(mix=(0, 4), Hh=W.h(hc, (0, 4)), ep=e, fee=215.0, tiers=W.tiers(hc, 3, 0.0, R.FP_L), mode="std")

    def plan_cont(hc, k, starts):
        AL = lucid_k(hc, k); AM = W.kind(hc, "M", 157.0); n60 = []; tots = []
        for s0 in starts:
            fl = np.zeros(R.L); tot = 0.0
            for A, cnt in ((AL, 5), (AM, 3)):
                for s in range(cnt):
                    f = R.run_seat(W, A, idx, int(s0) + 5 * s, n); fl += f[s0:s0 + R.L]; tot += f.sum() / 12
            n60.append(R.neg60(fl)); tots.append(tot)
        return np.array(n60), np.array(tots)

    ii = PER["T1"]; st = np.arange(ii[0], ii[-1] + 2 - R.L, 5)
    for k in (6, 7, 8):
        a, t = plan_cont(0.0, k, st); out["eval_size_T1_cont_full"][f"eval {k}c"] = dict(M2=100 * float(a.mean()), med=float(np.median(t)), n=len(st))
    print(out["eval_size_T1_cont_full"], flush=True)
    for per in ("T1", "T2"):
        ii = PER[per]; vals = []; per_start = None
        for ph in range(5):
            st = np.arange(ii[0] + ph, ii[-1] + 2 - R.L, 5); a, _ = plan_cont(0.0, 6, st); vals.append(100 * float(a.mean()))
            if ph == 0: per_start = a
        out["grid_phase"][f"{per} October plan full edge"] = vals
        # moving-block bootstrap over the per-start M2 values (blocks of 12 starts = 60 trading days)
        rng = np.random.default_rng(1); nb = len(per_start); bl = 12; bs = []
        for _ in range(2000):
            s = rng.integers(0, nb - bl + 1, nb // bl + 1); x = np.concatenate([per_start[q:q + bl] for q in s])[:nb]; bs.append(100 * x.mean())
        out["block_boot"][f"{per} October plan full edge"] = dict(M2=100 * float(per_start.mean()), sd=float(np.std(bs)), p05=float(np.percentile(bs, 5)), p95=float(np.percentile(bs, 95)), n_starts=nb)
    print(out["grid_phase"], out["block_boot"], flush=True)
    out["seconds"] = round(time.time() - t0, 1)
    json.dump(out, open(os.path.join(HERE, "r4_scout_diag.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
