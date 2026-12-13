"""Review of exp 23, step 1: inputs.
- R1 recheck: acct2027_paths_U.pkl == research/tmp/scratch/acct2027_paths.pkl (every array, every cap)
- R0 recheck: exp23_firmas.mix_of(U) == prop_wf_mix.pkl
- gold: for U, Q, C the mix FIN equals the per-day trade sum from the subset's own trade table with no gold left
  (FIN = sum w*u (non MOM1030/CPI09) + m * sum u (MOM1030/CPI09) - (sum w + m * count))
- module membership of Q / C trade tables
- haircut inputs: period means of FIN per subset and mix; Q + C vs U
Run from research/mine with python3 -B (read-only)."""
import os, sys, pickle, numpy as np
HERE = "/home/user/nqmaster-research/research/mine"; sys.path.insert(0, HERE); os.chdir(HERE)
import exp23_firmas as E
import prop_wf as P
from seats_plan import gold_paths

SUB = os.path.join(HERE, "..", "tmp", "scratch_exp23")
d0, P0 = pickle.load(open(P.SRC, "rb"))
dU, PU = pickle.load(open(os.path.join(SUB, "acct2027_paths_U.pkl"), "rb"))
print("R1 recheck: days equal", np.array_equal(np.asarray(d0), np.asarray(dU)), "caps", sorted(P0), sorted(PU))
mx = 0.0
for cap in P0:
    a0, b0, ca0, cb0 = P0[cap]; a1, b1, ca1, cb1 = PU[cap]
    for x, y in list(zip(a0, a1)) + list(zip(b0, b1)) + [(ca0, ca1), (cb0, cb1)]:
        mx = max(mx, float(np.max(np.abs(np.asarray(x) - np.asarray(y)))))
print("R1 recheck: max abs diff over all arrays", mx)
del P0

days = np.asarray(dU); g = gold_paths(days, "Robust")
dm, Mref = P.build_mix()
MU = E.mix_of(days, PU, g)
mx = max(float(np.max(np.abs(x - y))) for k in E.MIXES for x, y in zip(MU[k], Mref[k]))
print("R0 recheck (U rebuilt -> mix) vs prop_wf_mix.pkl: max abs diff", mx, "| days equal", np.array_equal(dm, days))
del Mref, PU

pos = {d: i for i, d in enumerate(days)}
t1 = days < P.T1_END
means = {}
for nm in ("U", "Q", "C"):
    d, Pc = pickle.load(open(os.path.join(SUB, f"acct2027_paths_{nm}.pkl"), "rb"))
    M = E.mix_of(days, Pc, g)
    X = pickle.load(open(os.path.join(SUB, f"acct2027_trades_{nm}.pkl"), "rb"))
    S = X["mod"].isin(["MOM1030", "CPI09"])
    R0 = X[~S]; S1 = X[S]
    wu = (R0.w * R0.u).groupby(R0.date).sum().reindex(days, fill_value=0).to_numpy()
    su = S1.u.groupby(S1.date).sum().reindex(days, fill_value=0).to_numpy()
    sw = R0.w.groupby(R0.date).sum().reindex(days, fill_value=0).to_numpy()
    sn = S1.groupby(S1.date).size().reindex(days, fill_value=0).to_numpy()
    for m in (4, 8):
        exp = wu + m * su - (sw + m * sn)
        print(f"[{nm}] mix (0,{m}) FIN vs trade sum (gold must be gone): max abs diff {np.max(np.abs(M[(0, m)][2] - exp)):.3e}")
    # cap 300 rebuild of the low path's cost column
    print(f"[{nm}] trades {len(X)}  modules: {sorted(X['mod'].unique())}")
    # haircut means (what P.haircut uses)
    for mix in ((0, 4), (0, 8), (300, 4)):
        fin = M[mix][2]; means[(nm, mix)] = (fin[t1].mean(), fin[~t1].mean())
        print(f"[{nm}] mix {mix} mean FIN T1-part {fin[t1].mean():8.2f}  rest {fin[~t1].mean():8.2f}")
    # gold: intraday low path minus own trades low path (only for U compare). Check that LO <= CL and day-end CL == FIN
    LO, CL, FIN = M[(0, 4)]
    print(f"[{nm}] CL[:, -1] == FIN: {np.max(np.abs(CL[:, -1] - FIN)):.2e} | LO<=CL everywhere: {bool((LO <= CL + 1e-9).all())}")
    del M, Pc
for mix in ((0, 4), (0, 8), (300, 4)):
    u = means[("U", mix)]; q = means[("Q", mix)]; c = means[("C", mix)]
    print(f"mix {mix}: U {u[0]:.2f}/{u[1]:.2f}  Q+C {q[0] + c[0]:.2f}/{q[1] + c[1]:.2f}  (Q {q[0]:.2f}/{q[1]:.2f}, C {c[0]:.2f}/{c[1]:.2f})")
# gold magnitude, to show what would happen if it were NOT subtracted
print("gold FIN mean T1-part / rest:", g[2][t1].mean(), g[2][~t1].mean(), "| days with gold != 0:", int((np.abs(g[2]) > 0).sum()))
