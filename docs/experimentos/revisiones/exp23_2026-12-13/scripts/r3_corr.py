"""Review of exp 23, step 3: condition 4 (Lucid-MFFU monthly cash correlation) and the None / low valid counts of A2/A3.
- why corr is None (contiguous T1, full edge) for A2/A3: MFFU on C, seat-level outcomes
- robustness of the A0 -> A1 drop to the correlation definition (per-path median as pre-registered, mean, pooled, demeaned pooled)
Read-only. Output: r3_corr.out"""
import os, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rev_lib as R
O = R.O; P = R.P
OUT = os.path.dirname(os.path.abspath(__file__)); lines = []
def say(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); lines.append(s)

cx = R.Ctx()
ARMS = {"A0": {R.LUC: "U", R.MFF: "U"}, "A1": {R.LUC: "U", R.MFF: "Q"}, "A2": {R.LUC: "Q", R.MFF: "C"}, "A3": {R.LUC: "U", R.MFF: "C"}}
res, PF = R.run(cx, ARMS, hcs=(0.0,), keep_pf=True)

# 1) MFFU seat outcomes per subset, contiguous, full edge (one seat per start, offset 0, horizon 252)
Hm = cx.hm(0.0); n = len(cx.days); idx = np.arange(n, dtype=np.int64)
for per, ii in cx.PER.items():
    starts = np.arange(ii[0], ii[-1] + 2 - R.L, 5)
    for sub in ("U", "Q", "C"):
        A = O.seat_args(cx.FU[sub], 0.0, R.MFF, Hm[sub]); npass = nbust = nopen = npay = 0; nev = 0; nzero = 0
        for s0 in starts:
            f = np.zeros(n); mm = np.zeros(n); ev = np.zeros((O.MAXEV, 5)); k = O.run_seat(cx.MM[sub], A, idx, int(s0), R.H, f, mm, ev)
            E = ev[:k]; nev += k; npass += int((E[:, 1] == 1).sum()); nbust += int((E[:, 1] == -1).sum()); nopen += int((E[:, 1] == 0).sum()); npay += int(E[:, 4].sum())
            w = f[s0 + R.LO:s0 + R.HI]; nzero += int(np.all(w == 0))
        say(f"MFFU seat on {sub} contiguous {per} full edge: starts {len(starts)}, evals {nev}, passed {npass}, busted {nbust}, open at end {nopen}, payouts {npay}, "
            f"seats with zero cash in days 20-252: {nzero}")

# 2) why None: MFFU block flows constant in the window
for src in ("cont", "boot"):
    for a in ARMS:
        for per in ("T1", "T2"):
            pf = PF[(src, a, "completo", per)]
            mz = sum(1 for l, m in pf if np.all(m[R.LO:R.HI] == 0)); lz = sum(1 for l, m in pf if np.all(l[R.LO:R.HI] == 0))
            say(f"{src} {a} completo {per}: paths {len(pf)}, MFFU cash all zero in [20,252): {mz}, Lucid all zero: {lz}, corr {res[src][a][f'completo | {per}']['corr']}, valid {res[src][a][f'completo | {per}']['nvalid']}")

# 3) alternative correlation definitions, boot and cont, full edge
def blocks(x):
    nb = (R.HI - R.LO) // 21; return x[R.LO:R.LO + 21 * nb].reshape(nb, 21).sum(1)
for src in ("boot", "cont"):
    for per in ("T1", "T2"):
        row = []
        for a in ARMS:
            pf = PF[(src, a, "completo", per)]
            X = np.array([blocks(l) for l, m in pf]); Y = np.array([blocks(m) for l, m in pf])
            c = np.array([R.corr11(l, m) for l, m in pf])
            med = np.nanmedian(c) if np.isfinite(c).any() else np.nan; mean = np.nanmean(c) if np.isfinite(c).any() else np.nan
            pooled = np.corrcoef(X.ravel(), Y.ravel())[0, 1]
            Xd = X - X.mean(1, keepdims=True); Yd = Y - Y.mean(1, keepdims=True); dem = np.corrcoef(Xd.ravel(), Yd.ravel())[0, 1]
            cz = np.where(np.isfinite(c), c, 0.0); medz = np.median(cz)
            row.append(f"{a}: median {med:+.3f} mean {mean:+.3f} median(NaN->0) {medz:+.3f} pooled {pooled:+.3f} pooled-demeaned {dem:+.3f}")
        say(f"{src} completo {per} | " + " | ".join(row))
open(os.path.join(OUT, "r3_corr.out"), "w").write("\n".join(lines) + "\n")
