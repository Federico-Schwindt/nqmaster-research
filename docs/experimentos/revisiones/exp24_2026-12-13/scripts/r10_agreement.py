"""Scout claim: plan negative 60-day windows agree 89-93 % with 'strategy alone earns < x in the same 60 days'. Compare with the trivial
'never negative' predictor and report kappa. October plan (objective.PLAN), contiguous starts every 5 days, windows on days 20..252.
Run from research/mine: python3 -B r10_agreement.py -> r10_agreement.json"""
import os, sys, json, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.getcwd())
import r1_conditions as R
P = R.P


def main():
    days, M = P.build_mix(); days = np.asarray(days); n = len(days); idx = np.arange(n, dtype=np.int64)
    PER = {"T1": np.nonzero(days < R.T1_END)[0], "T2": np.nonzero((days >= R.T1_END) & (days < 20261001))[0]}
    W = R.World(days, M); out = {}
    for hc in (0.0, 0.35):
        pnl = M[(0, 4)][2] - R.haircut(days, M[(0, 4)][2], hc); cp = np.concatenate([[0.0], np.cumsum(pnl)])
        for per, ii in PER.items():
            st = np.arange(ii[0], ii[-1] + 2 - R.L, 5); NEG = []; SYS = []
            for s0 in st:
                fl, _ = R.plan(W, hc, "O", idx, int(s0), n); x = fl[20:252]; c = np.concatenate([[0.0], np.cumsum(x)]); w = c[60:] - c[:-60]
                NEG += list(w < 0); a = s0 + 20 + np.arange(len(w)); SYS += list(cp[a + 60] - cp[a])
            NEG = np.array(NEG); SYS = np.array(SYS); base = 1 - NEG.mean()
            best = max(((x, float(((SYS < x) == NEG).mean())) for x in range(-2000, 5001, 250)), key=lambda t: t[1])
            pred = SYS < best[0]; po = best[1]; pe = pred.mean() * NEG.mean() + (1 - pred.mean()) * (1 - NEG.mean()); kappa = (po - pe) / (1 - pe)
            out[f"hc{hc} {per}"] = dict(M2=100 * float(NEG.mean()), best_threshold=best[0], agreement=100 * po, trivial_never_negative=100 * float(base), kappa=float(kappa),
                                        P_plan_neg_given_sys_lt0=100 * float(NEG[SYS < 0].mean()) if (SYS < 0).any() else None, P_sys_lt_thr_given_plan_neg=100 * float(pred[NEG].mean()))
            print(hc, per, out[f"hc{hc} {per}"], flush=True)
    json.dump(out, open(os.path.join(HERE, "r10_agreement.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
