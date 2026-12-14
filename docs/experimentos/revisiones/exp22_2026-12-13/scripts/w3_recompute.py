# Independent re-assembly of the plan (own seat params, own M2 via convolution, sync from flow<0 days), compared to exp22_tramos.json.
import sys, os, json, itertools, numpy as np
sys.path.insert(0, "/home/user/nqmaster-research/research/mine"); os.chdir("/home/user/nqmaster-research/research/mine")
import objective as O, prop_wf as P
J = json.load(open("exp22_tramos.json"))
days, M, FU, PER = O.setup(); n = len(days); H = 252; L = 277; NB = 1000
VAR = {v: (tuple(d["contratos"]), tuple(d["retiro"])) for v, d in J["variantes"].items()}
F = P.FIRMS["LucidFlex150K"]; FM = P.FIRMS["MFFU50K"]
HCN = {0.0: "completo", 0.35: "menos_35", 1.0: "cero"}
def lucid(hc, Hm, k, X):
    FL, FC, fp = FU.tiers(hc, "LucidFlex150K", (k, 1687, 0, X, 0))
    return dict(ep=P.ep_of(F, (0, 6, 6, 0, 0, 0, 0)), mix=(0, 4), fee=215.0, tiers=(FL, FC, fp), act=0.0, Hh=Hm[(0, 4)])
def mffu(hc, Hm):
    return dict(ep=P.ep_of(FM, (0, 1, 1, 0, 0, 0, 0)), mix=(0, 8), fee=157.0, tiers=FU.tiers(hc, "MFFU50K", (1, 2000, 0, 4100, 0)), act=0.0, Hh=Hm[(0, 8)])
def neg60(f):
    w = np.convolve(f[20:252], np.ones(60), "valid"); return 100 * float((w < -1e-9).mean())
def plan(hc, Hm, ks, xs, bi, s0, nn):
    flow = np.zeros(L); tot = 0.0; buys = []
    seats = [(lucid(hc, Hm, ks[s], xs[s]), 5 * s, True) for s in range(5)] + [(mffu(hc, Hm), 5 * s, False) for s in range(3)]
    for A, off, luc in seats:
        f = np.zeros(nn); mm = np.zeros(nn); ev = np.zeros((O.MAXEV, 5)); O.run_seat(M, A, bi, s0 + off, H, f, mm, ev)
        flow += f[s0:s0 + L]; tot += f.sum() / 12
        if luc: buys.append(set((np.nonzero(f < 0)[0] - s0).tolist()))
    w = [{d for d in b if 20 <= d < 252} for b in buys]
    sync = np.mean([bool(w[i] & w[j]) for i, j in itertools.combinations(range(5), 2)])
    return flow, tot, sync
worst = {}; res = {"boot": {}, "cont": {}}
rng = np.random.default_rng(4242)
for hc in P.HC:
    Hm = {m: P.haircut(days, M[m][2], hc) for m in ((0, 4), (0, 8))}
    for per, ii in PER.items():
        paths = [P.boot_idx(ii[0], ii[-1] + 1, L, rng) for _ in range(NB)]
        starts = np.arange(ii[0], ii[-1] + 2 - L, 5); idx = np.arange(n, dtype=np.int64)
        for v, (ks, xs) in VAR.items():
            for src, it in (("boot", [(bi, 0, L) for bi in paths]), ("cont", [(idx, int(s), n) for s in starts])):
                fl, to, sy = zip(*[plan(hc, Hm, ks, xs, *a) for a in it]); to = np.array(to)
                m2 = np.array([neg60(f) for f in fl])
                r = dict(med_mes=float(np.median(to)), p10_mes=float(np.percentile(to, 10)), neg60=float(m2.mean()), sync_pares=100 * float(np.mean(sy)))
                res[src].setdefault(v, {})[f"{HCN[hc]} | {per}"] = dict(r, cam=m2.tolist())
                ref = J[src][v][f"{HCN[hc]} | {per}"]
                for k in r: worst[(src, k)] = max(worst.get((src, k), 0), abs(r[k] - ref[k]))
        print("done", hc, per, flush=True)
print("max |mine - json| by (src, metric):", worst)
# pairwise share and improvements for F2 vs Base, T2
for e in ("completo", "menos_35"):
    b = np.array(res["boot"]["Base"][f"{e} | T2"]["cam"]); c = np.array(res["boot"]["F2"][f"{e} | T2"]["cam"])
    print(e, "boot share no peor", 100 * np.mean(c <= b + 1e-12), "share estrictamente mejor", 100 * np.mean(c < b - 1e-12), "empates", 100 * np.mean(np.abs(c - b) < 1e-12))
    print(e, "cont dM2 (todas las variantes, T2):", {v: round(res["cont"]["Base"][f"{e} | T2"]["neg60"] - res["cont"][v][f"{e} | T2"]["neg60"], 2) for v in VAR})
json.dump({s: {v: {k: {kk: vv for kk, vv in r.items() if kk != "cam"} for k, r in d.items()} for v, d in res[s].items()} for s in res}, open("/tmp/claude-0/s/213661026531/scratchpad/rev22/w3_out.json", "w"))
