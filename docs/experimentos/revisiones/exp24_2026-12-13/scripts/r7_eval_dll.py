"""Why do the eval DLL conventions matter? MFFU Rapid EOD 50K DLL eval (mix x8, 1 contract) on every start day of T1 / T2.
- day statistics: share of days whose minute LOW touches -1000, whose minute CLOSE reaches -1000, and days that touch and end above -1000
  (after the engine haircut, which is subtracted from every minute of the day)
- eval outcome per start day (no bootstrap): P(pass), P(bust), P(open), mean evals per pass, under eval modes 0..3 of r3_dll_conv
- funded stage: share of funded days (mix (0,4), 1 contract) whose minute low touches -1000
Run from research/mine: python3 -B r7_eval_dll.py -> r7_eval_dll.json"""
import os, sys, json, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.getcwd())
import r1_conditions as R
import r3_dll_conv as V
P = R.P


def main():
    days, M = P.build_mix(); days = np.asarray(days); n = len(days); idx = np.arange(n, dtype=np.int64)
    PER = {"T1": np.nonzero(days < R.T1_END)[0], "T2": np.nonzero((days >= R.T1_END) & (days < 20261001))[0]}
    W = R.World(days, M); out = {}
    for hc in R.HCS:
        LO, CL, FIN = M[(0, 8)]; h = W.h(hc, (0, 8)); lo = LO - h[:, None]; cl = CL - h[:, None]
        tl = (lo <= -1000).any(1); tc = (cl <= -1000).any(1); rec = tl & ~tc
        LOf, CLf, FINf = M[(0, 4)]; hf = W.h(hc, (0, 4)); tlf = ((LOf - hf[:, None]) <= -1000).any(1); tcf = ((CLf - hf[:, None]) <= -1000).any(1)
        A = W.kind(hc, "M_dll", 120.0)
        for per, ii in PER.items():
            r = dict(haircut_x8=float(h[ii].mean()), eval_day_low_touch=100 * float(tl[ii].mean()), eval_day_close_reach=100 * float(tc[ii].mean()),
                     eval_touch_but_close_above=100 * float(rec[ii].mean()), funded_day_low_touch=100 * float(tlf[ii].mean()), funded_day_close_reach=100 * float(tcf[ii].mean()))
            for mode in range(4):
                res = []; dd = []
                for s in ii[ii + 120 < n]:
                    q, j = V.race_v(LO, CL, A["Hh"], idx, int(s), int(s) + 120, A["ep"], mode); res.append(q); dd.append(j - s)
                res = np.array(res); r[f"mode{mode}"] = dict(P_pass=100 * float((res == 1).mean()), P_bust=100 * float((res == -1).mean()), P_open120=100 * float((res == 0).mean()))
            out[f"hc{hc} {per}"] = r
            print(hc, per, json.dumps(r), flush=True)
    json.dump(out, open(os.path.join(HERE, "r7_eval_dll.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
