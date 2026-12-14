"""Reviewer runner for exp24 (independent of exp24_diciembre.py: only engine primitives are reused).

Engine primitives reused: prop_wf.race, prop_wf.dayvec, objective.seat_flow, objective.fund_flow, prop_wf.build_mix (data),
seats_plan.gold_paths (data). Everything else (firm parameter vectors, funded tiers, bootstrap paths, B2 seat, plan assembly,
metrics, conditions a-g) is written here from the plan text (docs/PLAN_2026-12-13_exp24.md).

Run from research/mine:  python3 -B r1_conditions.py   -> r1_conditions.json next to this script
"""
import os, sys, json, time, pickle, numpy as np
OUTDIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.getcwd())
import prop_wf as P
import objective as O

T1_END = 20230101
H = 252; L = H + 25; NB = 1000; HCS = (0.0, 0.35, 1.0); HN = {0.0: "completo", 0.35: "menos_35", 1.0: "cero"}


def haircut(days, fin, hc):
    t1 = days < T1_END; h = np.zeros(len(days)); h[t1] = hc * fin[t1].mean(); h[~t1] = hc * fin[~t1].mean(); return h


def ep(T, D, cons, mind, G, Lstop, k):
    # T, D, cons, mind, G, L, ptype, kA, kB, C, dL, goal, intra, lock, hardL
    return np.array([T, D, cons, mind, G, Lstop, 0, k, k, 0, 0, 0, 0.0, 100.0, 0.0], np.float64)


EP = {"L_oct": ep(9000., 4500., 0.5, 1, 4050., 0., 6), "L_dic": ep(9000., 4500., 0.4, 3, 0.9 * 0.4 * 9000., 0., 6),
      "M": ep(3000., 2000., 0.3, 4, 800., 0., 1), "M_dll": ep(3000., 2000., 0.3, 4, 800., 1000., 1)}
FP_L = np.array([0, 1687., 6000., 1e9, 1, 3000., 0., 250., 5, 4500.], np.float64)
FP_M = np.array([2, 2000., 4100., 1e9, 1, 0., 0., 0., 0, 2000.], np.float64)


class World:
    def __init__(s, days, M):
        s.days = days; s.M = M; s.cache = {}
    def h(s, hc, mix):
        return haircut(s.days, s.M[mix][2], hc)
    def dv(s, hc, mix, k, Lstop):
        key = (hc, mix, k, Lstop)
        if key not in s.cache:
            LO, CL, FIN = s.M[mix]; lo = np.zeros(len(s.days)); cl = np.zeros(len(s.days))
            P.dayvec(LO, CL, FIN, s.h(hc, mix), float(k), 0.0, float(Lstop), lo, cl); s.cache[key] = (lo, cl)
        return s.cache[key]
    def tiers(s, hc, k, Lstop, fp):
        r0 = s.dv(hc, (300, 4), k, Lstop); r1 = s.dv(hc, (0, 4), k, Lstop)
        return np.ascontiguousarray(np.array([r0[0], r1[0]])), np.ascontiguousarray(np.array([r0[1], r1[1]])), fp
    def kind(s, hc, name, fee):
        """returns (mix, Hh, ep, fee, tiers, mode)"""
        if name in ("L_oct", "L_dic", "L_pre"):
            e = EP["L_oct"] if name == "L_oct" else EP["L_dic"]
            return dict(mix=(0, 4), Hh=s.h(hc, (0, 4)), ep=e, fee=fee, tiers=s.tiers(hc, 3, 0.0, FP_L), mode="pre" if name == "L_pre" else "std")
        if name == "M":
            return dict(mix=(0, 8), Hh=s.h(hc, (0, 8)), ep=EP["M"], fee=fee, tiers=s.tiers(hc, 1, 0.0, FP_M), mode="std")
        if name == "M_dll":
            return dict(mix=(0, 8), Hh=s.h(hc, (0, 8)), ep=EP["M_dll"], fee=fee, tiers=s.tiers(hc, 1, 1000.0, FP_M), mode="std")
        raise KeyError(name)


def seat_b2(W, A, idx, s0, end, flow, trig=4, log=None):
    """B2 seat written from the plan text: evals in series; after the trig-th payout of the live funded account, buy the next eval the
    next day; a passed eval's funded account starts the day after the previous funded account ends (one live funded per seat)."""
    LO, CL, _ = W.M[A["mix"]]; FL, FC, fp = A["tiers"]; i = s0; prev_end = -1; rec = np.zeros(5); nf = 0
    while i < end:
        flow[i] -= A["fee"]
        r, j = P.race(LO, CL, A["Hh"], idx, i, end, A["ep"])
        if log is not None: log.append(("eval", i, int(r), int(min(j, end - 1))))
        if r != 1:
            i = j + 1; continue
        fs = max(j + 1, prev_end + 1)
        if fs >= end: break
        f = np.zeros(len(flow)); mm = np.zeros(len(flow))
        O.fund_flow(FL, FC, fp, idx, fs, end, rec, f, mm)
        e = int(rec[4]); assert fs > prev_end; prev_end = min(e, end - 1); nf += 1
        assert np.all(f >= 0)
        flow += f; pays = np.nonzero(f > 0)[0]
        if log is not None: log.append(("fund", fs, prev_end, len(pays), int(rec[2] >= 0)))
        if len(pays) >= trig and pays[trig - 1] < e: i = pays[trig - 1] + 1
        else: i = e + 1


def run_seat(W, A, idx, s0, n):
    f = np.zeros(n)
    if A["mode"] == "pre":
        seat_b2(W, A, idx, s0, s0 + H, f)
    else:
        LO, CL, _ = W.M[A["mix"]]; FL, FC, fp = A["tiers"]; mm = np.zeros(n); ev = np.zeros((O.MAXEV, 5))
        O.seat_flow(LO, CL, A["Hh"], A["ep"], A["fee"], FL, FC, fp, idx, s0, s0 + H, f, mm, ev, 0.0)
    return f


CONF = {"D": [("L_dic", 379.0, 5), ("M", 165.0, 3)], "B1": [("L_dic", 379.0, 5), ("M_dll", 120.0, 5)], "B2": [("L_pre", 379.0, 5), ("M", 165.0, 3)],
        "O": [("L_oct", 215.0, 5), ("M", 157.0, 3)]}


def plan(W, hc, conf, idx, s0, n):
    flow = np.zeros(L); tot = 0.0
    for name, fee, cnt in CONF[conf]:
        A = W.kind(hc, name, fee)
        for s in range(cnt):
            f = run_seat(W, A, idx, s0 + 5 * s, n); flow += f[s0:s0 + L]; tot += f.sum() / 12.0
    return flow, tot


def neg60(flow):
    x = flow[20:252]; c = np.concatenate([[0.0], np.cumsum(x)]); w = c[60:] - c[:-60]; return float((w < 0).mean())


def my_boot_idx(lo, hi, n, rng):
    st = rng.integers(lo, hi - 21, n // 21 + 2); return np.concatenate([np.arange(s, s + 21) for s in st])[:n].astype(np.int64)


def boot_paths(PER):
    rng = np.random.default_rng(4242); out = {}
    for hc in HCS:
        for per in ("T1", "T2"):
            ii = PER[per]; out[(hc, per)] = [my_boot_idx(ii[0], ii[-1] + 1, L, rng) for _ in range(NB)]
    return out


def cell(W, hc, confs, paths=None, starts=None):
    n = len(W.days); R = {c: dict(tot=[], n60=[]) for c in confs}
    src = paths if paths is not None else starts
    for x in src:
        for c in confs:
            if paths is not None: fl, t = plan(W, hc, c, x, 0, L)
            else: fl, t = plan(W, hc, c, np.arange(n, dtype=np.int64), int(x), n)
            R[c]["tot"].append(t); R[c]["n60"].append(neg60(fl))
    for c in confs:
        R[c] = dict(tot=np.array(R[c]["tot"]), n60=np.array(R[c]["n60"]))
    return R


def summ(r):
    t = r["tot"]; return dict(med=float(np.median(t)), p10=float(np.percentile(t, 10)), M2=100 * float(r["n60"].mean()), mean=float(t.mean()))


def pair(a, b):
    g = a["tot"] - b["tot"]; return dict(media=float(g.mean()), p_mejor=100 * float((g > 1e-9).mean()), p_peor=100 * float((g < -1e-9).mean()))


def main():
    t0 = time.time()
    days, M = P.build_mix(); days = np.asarray(days)
    PER = {"T1": np.nonzero(days < T1_END)[0], "T2": np.nonzero((days >= T1_END) & (days < 20261001))[0]}
    W = World(days, M); out = {"checks": {}}
    # --- check my hand-built ep / tiers against the engine (only as a cross-check of my own constants)
    FU = P.Fund(days, M)
    P.FIRMS["LucidFlex150K_dicR"] = dict(P.FIRMS["LucidFlex150K"], cons=0.4, mind=3, G=0.9 * 0.4 * 9000.0, fee=379.0)
    out["checks"]["ep_L_dic_vs_engine"] = float(np.abs(P.ep_of(P.FIRMS["LucidFlex150K_dicR"], (0, 6, 6, 0, 0, 0, 0)) - EP["L_dic"]).max())
    out["checks"]["ep_L_oct_vs_engine"] = float(np.abs(P.ep_of(P.FIRMS["LucidFlex150K"], (0, 6, 6, 0, 0, 0, 0)) - EP["L_oct"]).max())
    out["checks"]["ep_M_vs_engine"] = float(np.abs(P.ep_of(P.FIRMS["MFFU50K"], (0, 1, 1, 0, 0, 0, 0)) - EP["M"]).max())
    out["checks"]["ep_Mdll_vs_engine"] = float(np.abs(P.ep_of(dict(P.FIRMS["MFFU50K"], dll=1000.0, hard=0), (0, 1, 1, 0, 0, 0, 0)) - EP["M_dll"]).max())
    for hc in HCS:
        for nm, (firm, pf, k, fp) in {"L": ("LucidFlex150K", (3, 1687, 0, 6000.0, 0), 3, FP_L), "M": ("MFFU50K", (1, 2000, 0, 4100, 0), 1, FP_M)}.items():
            a = FU.tiers(hc, firm, pf); b = W.tiers(hc, k, 0.0, fp)
            out["checks"][f"tiers_{nm}_hc{hc}"] = max(float(np.abs(x - y).max()) for x, y in zip(a, b))
        a = (np.array([FU.vec(hc, (300, 4), 1, 0, 0, 1000.0)[0], FU.vec(hc, (0, 4), 1, 0, 0, 1000.0)[0]]),)
        b = W.tiers(hc, 1, 1000.0, FP_M)
        out["checks"][f"tiers_Mdll_FL_hc{hc}"] = float(np.abs(a[0] - b[0]).max())
    print(out["checks"], flush=True)
    # --- bootstrap paths: equal to prop_wf.boot_idx with rng 4242 in objective.baseline order?
    BP = boot_paths(PER)
    rng = np.random.default_rng(4242); same = True
    for hc in HCS:
        for per in ("T1", "T2"):
            ii = PER[per]
            for b in range(NB):
                q = P.boot_idx(ii[0], ii[-1] + 1, L, rng); same = same and np.array_equal(q, BP[(hc, per)][b])
    out["checks"]["boot_paths_equal_engine_boot_idx"] = bool(same)
    confs = ["D", "B1", "B2"]
    BOOT = {}; CONT = {}
    for hc in HCS:
        BOOT[hc] = cell(W, hc, confs, paths=BP[(hc, "T2")]); print(f"boot hc{hc} done {time.time()-t0:.0f}s", flush=True)
        ii = PER["T2"]; starts = np.arange(ii[0], ii[-1] + 2 - L, 5)
        CONT[hc] = cell(W, hc, confs, starts=starts); print(f"cont hc{hc} done {time.time()-t0:.0f}s ({len(starts)} starts)", flush=True)
    # --- stress world: +4 ticks per side = 5x the engine's per-side cost cc
    from seats_plan import gold_paths
    d0, P0 = pickle.load(open(P.SRC, "rb")); d0 = np.asarray(d0); g = gold_paths(d0, "Robust"); MS = {}
    for cap, m in ((0, 4), (0, 8), (300, 4)):
        a, b, ca, cb = P0[cap]; cc = 5.0 * (ca + m * cb)
        LO = a[0] - g[0] + m * b[0] - cc[:, None]; CL = a[1] - g[1] + m * b[1] - cc[:, None]; FIN = a[2] - g[2] + m * b[2] - cc
        MS[(cap, m)] = (np.ascontiguousarray(np.minimum(LO, CL)), np.ascontiguousarray(CL), FIN)
    # sanity: same construction with 1x cc must equal build_mix
    mx = 0.0
    for cap, m in ((0, 4), (0, 8), (300, 4)):
        a, b, ca, cb = P0[cap]; cc = (ca + m * cb); FIN = a[2] - g[2] + m * b[2] - cc; mx = max(mx, float(np.abs(FIN - M[(cap, m)][2]).max()))
    out["checks"]["stress_construction_1x_equals_build_mix_FIN"] = mx
    out["checks"]["stress_mean_daily_cost_extra_(0,4)_T2"] = float((4.0 * (P0[0][2] + 4 * P0[0][3]))[PER["T2"]].mean())
    WS = World(d0, MS); ii = PER["T2"]; starts = np.arange(ii[0], ii[-1] + 2 - L, 5)
    ST = cell(WS, 0.0, confs, starts=starts); print(f"stress done {time.time()-t0:.0f}s", flush=True)
    # --- tables and conditions
    out["boot"] = {f"{c} | {HN[hc]}": summ(BOOT[hc][c]) for hc in HCS for c in confs}
    out["cont"] = {f"{c} | {HN[hc]}": summ(CONT[hc][c]) for hc in HCS for c in confs}
    out["stress"] = {f"{c} | completo": summ(ST[c]) for c in confs}
    V = {}
    for arm in ("B1", "B2"):
        v = {}; pa = 75.0 if arm == "B1" else 60.0
        g_ = pair(BOOT[0.0][arm], BOOT[0.0]["D"]); v["a"] = dict(g=g_, ok=g_["media"] > 0 and g_["p_mejor"] >= pa)
        g_ = pair(BOOT[0.35][arm], BOOT[0.35]["D"]); v["b"] = dict(g=g_, ok=(g_["media"] > 0 and g_["p_mejor"] >= 60.0) if arm == "B1" else g_["media"] >= 0)
        g1 = pair(CONT[0.0][arm], CONT[0.0]["D"]); g2 = pair(CONT[0.35][arm], CONT[0.35]["D"]); v["c"] = dict(completo=g1, menos_35=g2, ok=g1["media"] > 0 and g2["media"] >= 0)
        dm = {}
        for src, X in (("boot", BOOT), ("cont", CONT)):
            for hc in (0.0, 0.35):
                dm[f"{src} {HN[hc]}"] = 100 * (X[hc][arm]["n60"].mean() - X[hc]["D"]["n60"].mean())
        v["d"] = dict(dm=dm, ok=all(x <= (1.0 if k.startswith("boot") else 2.0) for k, x in dm.items()))
        dp = float(np.percentile(BOOT[0.35][arm]["tot"], 10) - np.percentile(BOOT[0.35]["D"]["tot"], 10)); v["e"] = dict(dp10=dp, ok=dp >= -200)
        dz = {src: float(np.median(X[1.0][arm]["tot"]) - np.median(X[1.0]["D"]["tot"])) for src, X in (("boot", BOOT), ("cont", CONT))}
        v["f"] = dict(dz=dz, ok=all(x >= -200 for x in dz.values()))
        gs = pair(ST[arm], ST["D"]); dms = 100 * (ST[arm]["n60"].mean() - ST["D"]["n60"].mean()); v["g"] = dict(g=gs, dM2=dms, ok=gs["media"] > 0 and dms <= 2.0)
        v["acepta"] = all(v[k]["ok"] for k in "abcdefg"); V[arm] = v
    out["verdict"] = V
    # --- compare with the published JSON
    J = json.load(open(os.path.join(os.getcwd(), "exp24_diciembre.json"))); JV = J["veredicto"]; diffs = {}
    for arm in ("B1", "B2"):
        v = V[arm]; jv = JV[arm]
        diffs[f"{arm} a media"] = v["a"]["g"]["media"] - jv["a"]["ganancia"]["media"]; diffs[f"{arm} a p"] = v["a"]["g"]["p_mejor"] - jv["a"]["ganancia"]["p_mejor"]
        diffs[f"{arm} b media"] = v["b"]["g"]["media"] - jv["b"]["ganancia"]["media"]; diffs[f"{arm} b p"] = v["b"]["g"]["p_mejor"] - jv["b"]["ganancia"]["p_mejor"]
        diffs[f"{arm} c completo"] = v["c"]["completo"]["media"] - jv["c"]["completo"]["media"]; diffs[f"{arm} c menos35"] = v["c"]["menos_35"]["media"] - jv["c"]["menos_35"]["media"]
        for k in v["d"]["dm"]: diffs[f"{arm} d {k}"] = v["d"]["dm"][k] - jv["d"]["empeora_M2"][k]
        diffs[f"{arm} e"] = v["e"]["dp10"] - jv["e"]["cambio_p10"]
        for k in ("boot", "cont"): diffs[f"{arm} f {k}"] = v["f"]["dz"][k] - jv["f"]["cambio_mediana_cero"][k]
        diffs[f"{arm} g media"] = v["g"]["g"]["media"] - jv["g"]["ganancia"]["media"]; diffs[f"{arm} g M2"] = v["g"]["dM2"] - jv["g"]["empeora_M2"]
        diffs[f"{arm} acepta (mine, json)"] = [bool(v["acepta"]), bool(jv["acepta"])]
    tab = {}
    for c in confs:
        for hc in HCS:
            for src, X, js in (("boot", out["boot"], J["boot"]), ("cont", out["cont"], J["cont"])):
                m = X[f"{c} | {HN[hc]}"]; r = js[c][f"{HN[hc]} | T2"]
                tab[f"{src} {c} {HN[hc]}"] = [m["med"] - r["med_mes"], m["p10"] - r["p10_mes"], m["M2"] - r["neg60"]]
        m = out["stress"][f"{c} | completo"]; r = J["estres"][c]["completo | T2"]; tab[f"stress {c} completo"] = [m["med"] - r["med_mes"], m["p10"] - r["p10_mes"], m["M2"] - r["neg60"]]
    out["diff_vs_json_conditions"] = diffs; out["diff_vs_json_tables (med,p10,M2)"] = tab
    out["max_abs_diff_tables"] = max(abs(x) for v in tab.values() for x in v)
    out["max_abs_diff_conditions"] = max(abs(x) for k, x in diffs.items() if not isinstance(x, list))
    out["seconds"] = round(time.time() - t0, 1)
    np.savez_compressed(os.path.join(OUTDIR, "r1_paths_tot.npz"), **{f"{src}_{c}_{hc}": X[hc][c]["tot"] for src, X in (("boot", BOOT), ("cont", CONT)) for c in confs for hc in HCS},
                        **{f"stress_{c}": ST[c]["tot"] for c in confs}, **{f"n60boot_{c}_{hc}": BOOT[hc][c]["n60"] for c in confs for hc in HCS},
                        **{f"n60cont_{c}_{hc}": CONT[hc][c]["n60"] for c in confs for hc in HCS})
    json.dump(out, open(os.path.join(OUTDIR, "r1_conditions.json"), "w"), indent=1, default=lambda o: bool(o) if isinstance(o, np.bool_) else float(o))
    print(json.dumps({k: out[k] for k in ("checks", "max_abs_diff_tables", "max_abs_diff_conditions", "seconds")}, indent=1, default=float))
    for arm in V: print(arm, {k: V[arm][k]["ok"] for k in "abcdefg"}, "acepta", V[arm]["acepta"])


if __name__ == "__main__":
    main()
