"""B1 under other soft-DLL conventions (eval / funded), all seven conditions recomputed against D.
eval modes: 0 engine (minute CLOSE <= -1000 stops, records that close) | 1 minute LOW touches -1000, records exactly -1000 |
            2 minute LOW touches, records that low | 3 no DLL in the eval
fund modes: 0 engine (minute LOW touches, records the low) | 1 LOW touches, records exactly -1000 | 2 minute CLOSE <= -1000, records the close |
            3 no DLL in the funded account
Run from research/mine: python3 -B r3_dll_conv.py -> r3_dll_conv.json"""
import os, sys, json, time, pickle, numpy as np
from numba import njit
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.getcwd())
import r1_conditions as R
P = R.P; O = R.O
fund_flow = O.fund_flow


@njit(cache=True)
def race_v(LO, CL, Hh, idx, s, n, ep, mode):
    T = ep[0]; D = ep[1]; cons = ep[2]; mind = int(ep[3]); G = ep[4]; L = ep[5]; kA = ep[7]
    if mode == 3: L = 0.0
    eq = 0.0; pk = 0.0; best = -1e9; d = s; nm = LO.shape[1]
    while d < n:
        t = idx[d]; thr = 100.0 if pk >= D + 100.0 else pk - D; k = kA
        h = Hh[t]; last = 0.0
        for j in range(nm):
            lo = k * (LO[t, j] - h)
            if mode == 1 and L > 0.0 and lo <= -L:
                if eq - L <= thr: return -1, d
                last = -L; break
            if eq + lo <= thr: return -1, d
            if mode == 2 and L > 0.0 and lo <= -L:
                last = lo; break
            c = k * (CL[t, j] - h); tot = eq + c
            if tot >= T and (cons <= 0.0 or max(best, c) <= cons * tot):
                e = s + int(mind) - 1
                return 1, (d if d > e else e)
            last = c
            if mode == 0 and L > 0.0 and c <= -L: break
            if G > 0.0 and c >= G: break
        eq += last
        if last > best: best = last
        if eq > pk: pk = eq
        d += 1
    return 0, n


@njit(cache=True)
def dayvec_v(LO, CL, FIN, Hh, L, mode, lo_out, cl_out):
    for t in range(LO.shape[0]):
        h = Hh[t]; mn = 1e18; cl = FIN[t] - h
        for j in range(LO.shape[1]):
            lo = LO[t, j] - h
            if mode == 1 and L > 0.0 and lo <= -L:
                if -L < mn: mn = -L
                cl = -L; break
            if lo < mn: mn = lo
            if mode == 0 and L > 0.0 and lo <= -L:
                cl = lo; break
            c = CL[t, j] - h
            if mode == 2 and L > 0.0 and c <= -L:
                cl = c; break
        lo_out[t] = min(mn, cl); cl_out[t] = cl


@njit(cache=True)
def seat_v(LO, CL, Hh, ep, fee, FL, FC, fp, idx, s0, end, flow, mtm, mode):
    i = s0; rec = np.zeros(5)
    while i < end:
        flow[i] -= fee; mtm[i] -= fee
        r, j = race_v(LO, CL, Hh, idx, i, end, ep, mode)
        if r != 1:
            i = j + 1; continue
        fund_flow(FL, FC, fp, idx, j + 1, end, rec, flow, mtm)
        i = int(rec[4]) + 1


def tiers_v(W, hc, fmode):
    rows = []
    for mix in ((300, 4), (0, 4)):
        LO, CL, FIN = W.M[mix]; lo = np.zeros(len(W.days)); cl = np.zeros(len(W.days))
        dayvec_v(LO, CL, FIN, W.h(hc, mix), 0.0 if fmode == 3 else 1000.0, fmode, lo, cl); rows.append((lo, cl))
    return np.ascontiguousarray(np.array([r[0] for r in rows])), np.ascontiguousarray(np.array([r[1] for r in rows])), R.FP_M


COMBOS = [(0, 0), (1, 1), (2, 0), (0, 2), (3, 0), (0, 3), (3, 3)]
if os.environ.get("R3_COMBOS"): COMBOS = [tuple(int(q) for q in c) for c in os.environ["R3_COMBOS"].split(",")]
R3_OUT = os.environ.get("R3_OUT", "r3_dll_conv.json")


def run(W, hc, combo, idx, s0, n, TV):
    em, fm = combo; A = W.kind(hc, "M_dll", 120.0); LO, CL, _ = W.M[(0, 8)]; FL, FC, fp = TV[(hc, fm)]
    flow = np.zeros(R.L); tot = 0.0
    for s in range(5):
        f = np.zeros(n); mm = np.zeros(n); seat_v(LO, CL, A["Hh"], A["ep"], 120.0, FL, FC, fp, idx, s0 + 5 * s, s0 + 5 * s + R.H, f, mm, em)
        flow += f[s0:s0 + R.L]; tot += f.sum() / 12.0
    return flow, tot


def base(W, hc, idx, s0, n):
    out = {}
    for nm, (name, fee, cnt) in {"L": ("L_dic", 379.0, 5), "M": ("M", 165.0, 3)}.items():
        A = W.kind(hc, name, fee); flow = np.zeros(R.L); tot = 0.0
        for s in range(cnt):
            f = R.run_seat(W, A, idx, s0 + 5 * s, n); flow += f[s0:s0 + R.L]; tot += f.sum() / 12.0
        out[nm] = (flow, tot)
    return out


def cells(W, hcs, xs, boot, TV):
    n = len(W.days); res = {}
    for hc in hcs:
        D = dict(tot=[], n60=[]); B = {c: dict(tot=[], n60=[]) for c in COMBOS}
        for x in xs:
            idx = x if boot else np.arange(n, dtype=np.int64); s0 = 0 if boot else int(x); nn = R.L if boot else n
            b = base(W, hc, idx, s0, nn); fD = b["L"][0] + b["M"][0]; D["tot"].append(b["L"][1] + b["M"][1]); D["n60"].append(R.neg60(fD))
            for c in COMBOS:
                fl, t = run(W, hc, c, idx, s0, nn, TV); B[c]["tot"].append(b["L"][1] + t); B[c]["n60"].append(R.neg60(b["L"][0] + fl))
        res[hc] = {"D": {k: np.array(v) for k, v in D.items()}, **{c: {k: np.array(v) for k, v in B[c].items()} for c in COMBOS}}
    return res


def main():
    t0 = time.time(); days, M = P.build_mix(); days = np.asarray(days)
    PER = {"T1": np.nonzero(days < R.T1_END)[0], "T2": np.nonzero((days >= R.T1_END) & (days < 20261001))[0]}
    W = R.World(days, M); BP = R.boot_paths(PER); TV = {(hc, fm): tiers_v(W, hc, fm) for hc in R.HCS for fm in range(4)}
    # engine-equivalence check: fund mode 0 tiers == engine Fund.vec(dll=1000)
    FU = P.Fund(days, M); chk = max(float(np.abs(TV[(hc, 0)][0][1] - FU.vec(hc, (0, 4), 1, 0, 0, 1000.0)[0]).max()) for hc in R.HCS)
    ii = PER["T2"]; starts = np.arange(ii[0], ii[-1] + 2 - R.L, 5)
    BO = cells(W, R.HCS, BP[(0.0, "T2")], True, TV) if False else None
    BO = {}
    for hc in R.HCS: BO.update(cells(W, [hc], BP[(hc, "T2")], True, TV))
    print("boot done", time.time() - t0, flush=True)
    CO = cells(W, R.HCS, starts, False, TV); print("cont done", time.time() - t0, flush=True)
    from seats_plan import gold_paths
    d0, P0 = pickle.load(open(P.SRC, "rb")); d0 = np.asarray(d0); g = gold_paths(d0, "Robust"); MS = {}
    for cap, m in ((0, 4), (0, 8), (300, 4)):
        a, b, ca, cb = P0[cap]; cc = 5.0 * (ca + m * cb)
        LO = a[0] - g[0] + m * b[0] - cc[:, None]; CL = a[1] - g[1] + m * b[1] - cc[:, None]; FIN = a[2] - g[2] + m * b[2] - cc
        MS[(cap, m)] = (np.ascontiguousarray(np.minimum(LO, CL)), np.ascontiguousarray(CL), FIN)
    WS = R.World(d0, MS); TVS = {(0.0, fm): tiers_v(WS, 0.0, fm) for fm in range(4)}
    ST = cells(WS, [0.0], starts, False, TVS)[0.0]; print("stress done", time.time() - t0, flush=True)
    out = {"check_fund_mode0_equals_engine": chk, "combos": {}}
    for c in COMBOS:
        v = {}
        def pr(X, Y):
            gg = X["tot"] - Y["tot"]; return dict(media=float(gg.mean()), p=100 * float((gg > 1e-9).mean()))
        a = pr(BO[0.0][c], BO[0.0]["D"]); v["a"] = dict(a, ok=a["media"] > 0 and a["p"] >= 75)
        b = pr(BO[0.35][c], BO[0.35]["D"]); v["b"] = dict(b, ok=b["media"] > 0 and b["p"] >= 60)
        c1 = pr(CO[0.0][c], CO[0.0]["D"]); c2 = pr(CO[0.35][c], CO[0.35]["D"]); v["c"] = dict(completo=c1, menos_35=c2, ok=c1["media"] > 0 and c2["media"] >= 0)
        dm = {f"{s} {R.HN[hc]}": 100 * float(X[hc][c]["n60"].mean() - X[hc]["D"]["n60"].mean()) for s, X in (("boot", BO), ("cont", CO)) for hc in (0.0, 0.35)}
        v["d"] = dict(dm=dm, ok=all(x <= (1.0 if k.startswith("boot") else 2.0) for k, x in dm.items()))
        dp = float(np.percentile(BO[0.35][c]["tot"], 10) - np.percentile(BO[0.35]["D"]["tot"], 10)); v["e"] = dict(dp10=dp, ok=dp >= -200)
        dz = {s: float(np.median(X[1.0][c]["tot"]) - np.median(X[1.0]["D"]["tot"])) for s, X in (("boot", BO), ("cont", CO))}; v["f"] = dict(dz=dz, ok=all(x >= -200 for x in dz.values()))
        gs = pr(ST[c], ST["D"]); dms = 100 * float(ST[c]["n60"].mean() - ST["D"]["n60"].mean()); v["g"] = dict(gs, dM2=dms, ok=gs["media"] > 0 and dms <= 2.0)
        v["acepta"] = all(v[k]["ok"] for k in "abcdefg")
        out["combos"][f"eval{c[0]}_fund{c[1]}"] = v
        print(f"eval{c[0]} fund{c[1]}: a {a['media']:.0f}/{a['p']:.1f} b {b['media']:.0f}/{b['p']:.1f} c {c1['media']:.0f}/{c2['media']:.0f} d {[round(x,2) for x in dm.values()]} e {dp:.0f} f {dz['boot']:.0f}/{dz['cont']:.0f} g {gs['media']:.0f}/{dms:.2f} -> acepta {v['acepta']}", flush=True)
    out["seconds"] = round(time.time() - t0, 1)
    json.dump(out, open(os.path.join(HERE, R3_OUT), "w"), indent=1, default=lambda o: bool(o) if isinstance(o, np.bool_) else float(o))


if __name__ == "__main__":
    main()
