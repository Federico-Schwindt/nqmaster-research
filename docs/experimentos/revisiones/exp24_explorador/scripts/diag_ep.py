import os, sys, numpy as np
sys.path.insert(0, "/home/user/nqmaster-research/research/mine")
import objective as O
P = O.P
days, M, FU, PER = O.setup(); n = len(days); idx = np.arange(n, dtype=np.int64)
fin4 = M[(0,4)][2]; fin8 = M[(0,8)][2]
mon = (days // 100).astype(int)
print("monthly P&L per base contract (mix 0,4), 2022-07..2025-06:")
for m in sorted(set(mon)):
    if 202207 <= m <= 202506:
        s = fin4[mon == m].sum(); print(f"{m}: {s:7.0f}", end=" | " if (m % 100) % 4 else "\n")
print()
# rolling 60-day sum distribution in T1 vs T2
c = np.concatenate([[0], np.cumsum(fin4)]); r60 = c[60:] - c[:-60]
t1 = days[:len(r60)] < 20230101
print("rolling 60d P&L/contract: T1 p10 %.0f p25 %.0f med %.0f | T2 p10 %.0f p25 %.0f med %.0f" % (np.percentile(r60[t1],10), np.percentile(r60[t1],25), np.median(r60[t1]), np.percentile(r60[~t1],10), np.percentile(r60[~t1],25), np.median(r60[~t1])))
print("frac 60d windows with P&L<0: T1 %.1f%% T2 %.1f%%" % (100*(r60[t1]<0).mean(), 100*(r60[~t1]<0).mean()))
print("frac 60d windows with P&L< 2000/contract (3c funded -> <6000): T1 %.1f%% T2 %.1f%%" % (100*(r60[t1]<2000).mean(), 100*(r60[~t1]<2000).mean()))
# One path through the episode: start 2023-05-01
s0 = int(np.searchsorted(days, 20230501)); hc = 0.0
Hm = {m: P.haircut(days, M[m][2], hc) for m in ((0, 4), (0, 8))}
A = O.seat_args(FU, hc, "L150 6c/3c", Hm)
f = np.zeros(n); mm = np.zeros(n); ev = np.zeros((O.MAXEV, 5)); k = O.run_seat(M, A, idx, s0, 252, f, mm, ev)
print("\nL150 seat from 2023-05-01: evals (start, result, end, funded-bust day, payouts)")
for e in ev[:k]:
    print(f"  {int(days[int(e[0])])} res {int(e[1]):2d} end {int(days[min(n-1,int(e[2]))])} fbust {int(days[int(e[3])]) if e[3]>=0 else -1} pays {int(e[4])}")
pd_ = np.nonzero(f > 0)[0]; print("  payout days:", [int(days[d]) for d in pd_])
