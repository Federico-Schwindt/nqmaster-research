"""Scout power check on T1 ONLY (T2 untouched): eval k in {6,7,8} with funded 3c; funded 4c with eval 6c. Plan = 5 L150 + 3 MFFU."""
import sys, numpy as np, copy
sys.path.insert(0, "/home/user/nqmaster-research/research/mine")
import objective as O
P = O.P
days, M, FU, PER = O.setup(); n = len(days); idx = np.arange(n, dtype=np.int64)
H = O.H; L = H + 25; lo, hi = 20, H; NB = 1000
BASE = O.SEATS["L150 6c/3c"]
VARS = {"e6f3 (base)": (6, 3), "e7f3": (7, 3), "e8f3": (8, 3), "e6f4": (6, 4), "e7f4": (7, 4)}
def seats_for(ke, kf):
    S = dict(O.SEATS); b = list(BASE); b[1] = (0, ke, ke, 0, 0, 0, 0); b[3] = (kf, 1687, 0, 6000, 0); S["L150 6c/3c"] = tuple(b); return S
def plan_cell(S, hc, Hm, paths_or_starts, contiguous):
    res = []; flows = []; evs = []
    for x in paths_or_starts:
        tot = 0.0; fl = np.zeros(L); E = []
        for name, cnt in O.PLAN:
            O.SEATS = S; A = O.seat_args(FU, hc, name, Hm)
            for s in range(cnt):
                if contiguous:
                    f = np.zeros(n); mm = np.zeros(n); ev = np.zeros((O.MAXEV, 5)); k = O.run_seat(M, A, idx, int(x) + 5 * s, H, f, mm, ev); fl += f[x:x + L]; tot += f.sum() / 12.0
                else:
                    f = np.zeros(L); mm = np.zeros(L); ev = np.zeros((O.MAXEV, 5)); k = O.run_seat(M, A, x, 5 * s, H, f, mm, ev); fl += f; tot += f.sum() / 12.0
                if name.startswith("L150"): E.append(ev[:k])
        res.append(tot); flows.append(fl); evs.append(np.concatenate(E))
    tot = np.array(res); FL = np.array(flows)
    n60 = np.mean([O.neg_windows(f, lo, hi)[0] for f in FL]) * 100
    Eall = np.concatenate(evs); lost = (Eall[:, 1] == -1).sum() / len(res) / 12.0
    fb = (Eall[:, 3] >= 0).sum() / len(res) / 12.0
    return np.median(tot), np.percentile(tot, 10), n60, lost, fb
rng = np.random.default_rng(4242)
PATHS = {}
for hc in P.HC:
    for per, ii in PER.items():
        PATHS[(hc, per)] = [P.boot_idx(ii[0], ii[-1] + 1, L, rng) for _ in range(NB)]
orig = dict(O.SEATS)
for hc in (0.0, 0.35, 1.0):
    Hm = {m: P.haircut(days, M[m][2], hc) for m in ((0, 4), (0, 8))}
    ii = PER["T1"]; starts = np.arange(ii[0], ii[-1] + 2 - L, 5)
    for nm, (ke, kf) in VARS.items():
        S = seats_for(ke, kf)
        b = plan_cell(S, hc, Hm, PATHS[(hc, "T1")], False)
        c = plan_cell(S, hc, Hm, starts, True)
        print(f"hc{hc} T1 {nm:12s} BOOT med {b[0]:7.0f} p10 {b[1]:7.0f} M2 {b[2]:5.1f} L150 evlost/mo {b[3]:.2f} fbust/mo {b[4]:.2f} || CONTIG med {c[0]:7.0f} p10 {c[1]:7.0f} M2 {c[2]:5.1f} evlost {c[3]:.2f} fbust {c[4]:.2f}", flush=True)
    O.SEATS = orig
