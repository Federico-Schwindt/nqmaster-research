"""Bootstrap conditions (a, b, d-boot, e, f-boot) of B1 and B2 with other seeds (1000 T2 paths per seed and edge level, engine conventions).
Run from research/mine: python3 -B r9_seeds.py -> r9_seeds.json"""
import os, sys, json, time, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.getcwd())
import r1_conditions as R
P = R.P


def main():
    t0 = time.time(); days, M = P.build_mix(); days = np.asarray(days); ii = np.nonzero((days >= R.T1_END) & (days < 20261001))[0]
    W = R.World(days, M); out = {}
    for seed in (1, 2, 3):
        rng = np.random.default_rng(seed); C = {}
        for hc in R.HCS:
            paths = [R.my_boot_idx(ii[0], ii[-1] + 1, R.L, rng) for _ in range(R.NB)]; C[hc] = R.cell(W, hc, ["D", "B1", "B2"], paths=paths)
        rec = {}
        for arm in ("B1", "B2"):
            a = R.pair(C[0.0][arm], C[0.0]["D"]); b = R.pair(C[0.35][arm], C[0.35]["D"])
            d1 = 100 * (C[0.0][arm]["n60"].mean() - C[0.0]["D"]["n60"].mean()); d2 = 100 * (C[0.35][arm]["n60"].mean() - C[0.35]["D"]["n60"].mean())
            e = float(np.percentile(C[0.35][arm]["tot"], 10) - np.percentile(C[0.35]["D"]["tot"], 10)); f = float(np.median(C[1.0][arm]["tot"]) - np.median(C[1.0]["D"]["tot"]))
            pa = 75.0 if arm == "B1" else 60.0
            rec[arm] = dict(a=a, b=b, d_full=d1, d_m35=d2, e=e, f_boot=f, ok_a=bool(a["media"] > 0 and a["p_mejor"] >= pa),
                            ok_b=bool(b["media"] > 0 and b["p_mejor"] >= 60) if arm == "B1" else bool(b["media"] >= 0), ok_d=bool(d1 <= 1 and d2 <= 1), ok_e=bool(e >= -200), ok_f=bool(f >= -200))
        out[f"seed{seed}"] = rec
        print(seed, {arm: dict(a=(round(r["a"]["media"]), r["a"]["p_mejor"]), b=(round(r["b"]["media"]), r["b"]["p_mejor"]), d=(round(r["d_full"], 2), round(r["d_m35"], 2)), e=round(r["e"]), f=round(r["f_boot"]),
                                ok=[r[k] for k in ("ok_a", "ok_b", "ok_d", "ok_e", "ok_f")]) for arm, r in rec.items()}, f"{time.time()-t0:.0f}s", flush=True)
    json.dump(out, open(os.path.join(HERE, "r9_seeds.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
