"""Review of exp 23, step 2: independent re-implementation of the arm runner (wiring, offsets, firm params, pairing, corr).
Uses only objective.py / prop_wf.py primitives (seat_args, run_seat, metrics, haircut, Fund, boot_idx) and exp23_firmas.mix_of
(checked in r1). Written from objective.baseline()/contiguous() plan loops, with a per-firm subset map instead of one mix.
Compares every arm x edge x period cell (median, p10, M2, corr, n valid) with exp23_firmas.json, then runs a deliberately
SWAPPED A1 (Lucid Q / MFFU U) to show that the wiring is observable in the numbers.
Run from research/mine with python3 -B (read-only). Output: r2_wiring.out / r2_wiring.json in this folder."""
import os, sys, json, pickle, time, numpy as np
HERE = "/home/user/nqmaster-research/research/mine"; sys.path.insert(0, HERE); os.chdir(HERE)
OUT = os.path.dirname(os.path.abspath(__file__))
import objective as O
import prop_wf as P
import exp23_firmas as E            # only for mix_of and the JSON to compare against
from seats_plan import gold_paths

H = O.H; L = H + 25; NB = 1000; LO, HI = 20, H
SUB = os.path.join(HERE, "..", "tmp", "scratch_exp23")
J = json.load(open(os.path.join(HERE, "exp23_firmas.json")))

days, Mbase, FUbase, PER = O.setup()
g = gold_paths(days, "Robust")
MM = {}; FU = {}
for nm in ("U", "Q", "C"):
    d, Pc = pickle.load(open(os.path.join(SUB, f"acct2027_paths_{nm}.pkl"), "rb"))
    assert np.array_equal(np.asarray(d), days)
    MM[nm] = E.mix_of(days, Pc, g); FU[nm] = P.Fund(days, MM[nm]); del Pc

print("seat definitions used:")
for nm in ("L150 6c/3c", "MFFU 1x8"):
    firm = O.SEATS[nm][0]; print("  ", nm, O.SEATS[nm], firm, P.FIRMS[firm])

# PLAN as in objective.PLAN: name, count; offsets 5*s restarting at 0 for each firm (objective.baseline loop)
ARMS = {"A0": {"L150 6c/3c": "U", "MFFU 1x8": "U"}, "A1": {"L150 6c/3c": "U", "MFFU 1x8": "Q"},
        "A2": {"L150 6c/3c": "Q", "MFFU 1x8": "C"}, "A3": {"L150 6c/3c": "U", "MFFU 1x8": "C"},
        "A1swap": {"L150 6c/3c": "Q", "MFFU 1x8": "U"}}
HCN = {0.0: "completo", 0.35: "menos_35", 1.0: "cero"}


def corr11(a, b):
    nb = (HI - LO) // 21
    x = a[LO:LO + 21 * nb].reshape(nb, 21).sum(1); y = b[LO:LO + 21 * nb].reshape(nb, 21).sum(1)
    if x.std() == 0 or y.std() == 0: return np.nan
    return float(np.corrcoef(x, y)[0, 1])


def one_path(arm, hc, Hm, bi, s0, n):
    flow = np.zeros(L); mtm = np.zeros(L); tot = 0.0; per_firm = {}; ev_all = []
    for name, cnt in O.PLAN:
        sub = ARMS[arm][name]; A = O.seat_args(FU[sub], hc, name, Hm[sub]); ff = np.zeros(L)
        for s in range(cnt):
            f = np.zeros(n); mm = np.zeros(n); ev = np.zeros((O.MAXEV, 5))
            k = O.run_seat(MM[sub], A, bi, s0 + 5 * s, H, f, mm, ev)
            flow += f[s0:s0 + L]; mtm += mm[s0:s0 + L]; tot += f.sum() / 12.0; ff += f[s0:s0 + L]; ev_all.append(ev[:k].copy())
        per_firm[name] = ff
    return flow, mtm, tot, np.concatenate(ev_all), per_firm


def summ(flows, mtms, tots, evs, cors):
    nev = [len(e) for e in evs]; evp = [np.vstack([e, np.zeros((1, 5))]) for e in evs]
    r = dict(med_mes=float(np.median(tots)), p10_mes=float(np.percentile(tots, 10)))
    rw = O.metrics(flows, mtms, evp, nev, LO, HI); r["neg60"] = rw["neg60"]
    c = np.array(cors); r["corr"] = float(np.nanmedian(c)) if np.isfinite(c).any() else None; r["nvalid"] = int(np.isfinite(c).sum())
    r["path_m2"] = [100 * O.neg_windows(f, LO, HI)[0] for f in flows]
    return r


res = {"boot": {a: {} for a in ARMS}, "cont": {a: {} for a in ARMS}}
t0 = time.time()
rng = np.random.default_rng(4242)
for hc in P.HC:
    Hm = {nm: {m: P.haircut(days, MM[nm][m][2], hc) for m in ((0, 4), (0, 8))} for nm in MM}
    for per, ii in PER.items():
        paths = [P.boot_idx(ii[0], ii[-1] + 1, L, rng) for _ in range(NB)]
        for arm in ARMS:
            F = np.zeros((NB, L)); MT = np.zeros((NB, L)); T = np.zeros(NB); EV = []; CO = []
            for b, bi in enumerate(paths):
                F[b], MT[b], T[b], e, pf = one_path(arm, hc, Hm, bi, 0, L); EV.append(e); CO.append(corr11(pf["L150 6c/3c"], pf["MFFU 1x8"]))
            res["boot"][arm][f"{HCN[hc]} | {per}"] = summ(F, MT, T, EV, CO)
        # contiguous
        n = len(days); idx = np.arange(n, dtype=np.int64); starts = np.arange(ii[0], ii[-1] + 2 - L, 5)
        for arm in ARMS:
            F = np.zeros((len(starts), L)); MT = np.zeros((len(starts), L)); T = np.zeros(len(starts)); EV = []; CO = []
            for b, s0 in enumerate(starts):
                F[b], MT[b], T[b], e, pf = one_path(arm, hc, Hm, idx, int(s0), n); EV.append(e); CO.append(corr11(pf["L150 6c/3c"], pf["MFFU 1x8"]))
            res["cont"][arm][f"{HCN[hc]} | {per}"] = summ(F, MT, T, EV, CO)
        print(f"{time.time() - t0:6.0f}s hc {hc} {per} done", flush=True)

lines = []
mx = 0.0; mxc = 0.0
for src in ("boot", "cont"):
    for arm in ("A0", "A1", "A2", "A3"):
        for k, r in res[src][arm].items():
            ref = J[src][arm][k]
            d = max(abs(r["med_mes"] - ref["med_mes"]), abs(r["p10_mes"] - ref["p10_mes"]), abs(r["neg60"] - ref["neg60"]))
            mx = max(mx, d)
            if (r["corr"] is None) != (ref["corr_firmas"] is None): mxc = float("inf")
            elif r["corr"] is not None: mxc = max(mxc, abs(r["corr"] - ref["corr_firmas"]))
            if r["nvalid"] != ref["corr_validos"]: mxc = float("inf")
lines.append(f"independent runner vs exp23_firmas.json, 48 cells: max |diff| med/p10/M2 = {mx:.3e}; corr max |diff| = {mxc:.3e} (inf = None/valid-count mismatch)")
for src in ("boot", "cont"):
    for k in ("completo | T1", "completo | T2", "menos_35 | T1", "menos_35 | T2"):
        a1, sw = res[src]["A1"][k], res[src]["A1swap"][k]
        lines.append(f"{src:4s} {k:14s} A1 (L U / M Q): med {a1['med_mes']:8.0f} M2 {a1['neg60']:6.2f} corr {a1['corr']} | SWAP (L Q / M U): med {sw['med_mes']:8.0f} M2 {sw['neg60']:6.2f} corr {sw['corr']}")
# pairing: A0 vs A1 path M2 under identical paths (per-path differences are meaningful only if paired)
for k in ("completo | T2", "menos_35 | T2"):
    a0 = np.array(res["boot"]["A0"][k]["path_m2"]); a1 = np.array(res["boot"]["A1"][k]["path_m2"])
    lines.append(f"pairing {k}: corr(path M2 A0, A1) = {np.corrcoef(a0, a1)[0, 1]:.3f}; share A1<=A0 {100 * np.mean(a1 <= a0 + 1e-12):.1f} %; strictly better {100 * np.mean(a1 < a0 - 1e-12):.1f} %; strictly worse {100 * np.mean(a1 > a0 + 1e-12):.1f} %")
for s in lines: print(s)
open(os.path.join(OUT, "r2_wiring.out"), "w").write("\n".join(lines) + "\n")
json.dump({src: {a: {k: {kk: vv for kk, vv in r.items() if kk != "path_m2"} for k, r in d.items()} for a, d in res[src].items()} for src in res},
          open(os.path.join(OUT, "r2_wiring.json"), "w"), indent=1)
