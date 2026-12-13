"""T1-only: how much of an L150 seat-year is spent in eval (no funded account), in the funded ramp (before 1st payout), and paying."""
import sys, numpy as np
sys.path.insert(0, "/home/user/nqmaster-research/research/mine")
import objective as O
P = O.P
days, M, FU, PER = O.setup(); n = len(days); idx = np.arange(n, dtype=np.int64); H = O.H
for hc in (0.0, 0.35):
    Hm = {m: P.haircut(days, M[m][2], hc) for m in ((0, 4), (0, 8))}
    A = O.seat_args(FU, hc, "L150 6c/3c", Hm)
    ii = PER["T1"]; starts = np.arange(ii[0], ii[-1] + 2 - H, 5)
    ev_days = []; fund_days = []; ramp_days = []; cycles = []
    for s0 in starts:
        f = np.zeros(n); mm = np.zeros(n); ev = np.zeros((O.MAXEV, 5)); k = O.run_seat(M, A, idx, int(s0), H, f, mm, ev)
        E = ev[:k]; end = s0 + H
        evd = sum(min(e[2], end - 1) - e[0] + 1 for e in E)
        pays = np.nonzero(f[s0:end] > 0)[0] + s0
        rd = 0
        for j, e in enumerate(E):
            if e[1] == 1:
                fs = int(e[2]) + 1; fe = int(E[j + 1][0]) if j + 1 < len(E) else end
                p = pays[(pays >= fs) & (pays < fe)]
                rd += (p[0] - fs) if len(p) else (fe - fs)
        ev_days.append(evd); fund_days.append(H - evd); ramp_days.append(rd)
    ev_days = np.array(ev_days); ramp_days = np.array(ramp_days)
    print(f"hc{hc} T1 contiguous L150 seat: eval days {ev_days.mean():.0f}/252 ({100*ev_days.mean()/252:.0f}%), funded-ramp days (no payout yet) {ramp_days.mean():.0f} ({100*ramp_days.mean()/252:.0f}%), funded-paying days {252-ev_days.mean()-ramp_days.mean():.0f}")
