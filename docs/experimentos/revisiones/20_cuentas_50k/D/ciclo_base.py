"""Hallazgo D (complemento): '50 % de la ganancia' leído como ganancia del CICLO también en la base (Lucid Flex 25K), para comparar
contra la FundedNext 2c con la misma lectura (sens2.py (a), C_sens2.out). Re-implementación independiente (reimpl.py). Correr desde base/research/mine."""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, HERE)
import reimpl as RI
os.chdir(RI.MINE)
days, M = RI.load(); PER = RI.periods(days); LOW, CL, FIN = M[(0, 4)]

def fund_lucid_ciclo(rows, path, s, n, *, D, qual, capw, cushion_cap, ask, maxpay=5):
    (loC, clC), (loF, clF) = rows; bal = 0.0; peak = 0.0; locked = False; cyc = 0.0; q = 0; pays = []
    for d in range(s, n):
        t = path[d]; floor = 100.0 if (locked or peak >= D + 100.0) else peak - D
        capped = (bal - floor) < cushion_cap
        lo = loC[t] if capped else loF[t]; cl = clC[t] if capped else clF[t]
        if bal + lo <= floor: return pays, "bust", d
        bal += cl; peak = max(peak, bal)
        if cl >= qual: q += 1
        if q >= 5 and bal >= ask and bal - cyc > 0:
            w = min(capw, 0.5 * (bal - cyc))
            if w >= 500.0:
                bal -= w; pays.append((d, 0.9 * w)); q = 0; locked = True; cyc = bal
                if len(pays) >= maxpay: return pays, "done", d
    return pays, "open", n

c = RI.CONFIGS["base25"]; fk = c["fund"][1]
for hc, en in ((0.35, "menos_35"), (0.0, "completo")):
    h = RI.haircut(days, FIN, hc)
    for per, ii in PER.items():
        paths = RI.make_paths(ii); ED = RI.EvalData(LOW, CL, h, c["k"], c["G"]); rows = RI.day_rows(M, days, hc, c["capmix"])
        S = [RI.seat(ED, c["ev"], lambda p, s, n: fund_lucid_ciclo(rows, p, s, n, **fk), p) for p in paths]
        for lab, pr in (("$97", 97.0), ("$67,90", 67.90)):
            m = RI.metrics([RI.value(b, p, RI.price_flat(pr)) for b, p, _ in S], [len(b) for b, _, _ in S])
            print(f"base 25K, 50 % del ciclo, {lab:7s} {en:9s} {per}: p44 {m['p44']:.1f} caja {m['P_ruina']:.1f} neto {m['neto_med']:.0f} p10 {m['neto_p10']:.0f} año<0 {m['P_anio_neg']:.1f}", flush=True)
