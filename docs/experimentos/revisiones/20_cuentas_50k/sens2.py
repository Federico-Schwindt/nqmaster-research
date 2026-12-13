"""Preguntas 2, 3 y 5, complementos: (a) lectura alternativa de '50 % of profit' (del ciclo, no del saldo); (b) peso de cada día en los caminos de bloques de 21 días
y edge efectivo después del recorte; (c) la lista de trades contra los caminos en los días comunes; (d) cuándo se toca el tope de riesgo y la traba del piso.
Correr desde base/research/mine."""
import os, sys, json, pickle
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import reimpl as RI
os.chdir(RI.MINE)
days, M = RI.load(); PER = RI.periods(days); LOW, CL, FIN = M[(0, 4)]; H = RI.H; NB = RI.NB

def fund_fn_ciclo(rows, path, s, n, D=1500.0, lock=100.0, cushion_cap=750.0):
    """Como reimpl.fund_fn (lectura dura) pero el retiro es min(1.500, 50 % de la GANANCIA DEL CICLO) en vez de 50 % del saldo."""
    (loC, clC), (loF, clF) = rows; bal = 0.0; peak = 0.0; locked = False; cyc = 0.0; q = 0; pays = []
    for d in range(s, n):
        t = path[d]; floor = lock if (locked or peak >= D + lock) else peak - D; capped = (bal - floor) < cushion_cap
        lo = loC[t] if capped else loF[t]; cl = clC[t] if capped else clF[t]
        if bal + lo <= floor: return pays, "bust", d
        bal += cl; peak = max(peak, bal)
        if cl >= 200.0: q += 1
        w = min(1500.0, 0.5 * (bal - cyc))
        if q >= 5 and bal - cyc >= 500.0 and w >= 250.0:
            bal -= w; pays.append((d, 0.95 * w)); cyc = bal; q = 0; locked = True
            if len(pays) >= 5: return pays, "done", d
    return pays, "open", n

print("(a) FundedNext Flex 2c corte 900 pide apenas puede: '50 % de la ganancia' leído como ganancia del CICLO (el modelo usa el saldo)")
pub = json.load(open(RI.REPO + "/research/mine/exp20_50k.json"))["candidatos"]; cfg = RI.CONFIGS["fn2c"]; B = "Lucid Flex 25K (c) $97 sin límite, 40 % | eval 1c | corte 450"
for hc, en in ((0.0, "completo"), (0.35, "menos_35")):
    h = RI.haircut(days, FIN, hc)
    for per, ii in PER.items():
        paths = RI.make_paths(ii); ED = RI.EvalData(LOW, CL, h, 2, 900.0); rows = RI.day_rows(M, days, hc, (300, 4)); key = f"{en} | {per}"
        S = [RI.seat(ED, cfg["ev"], lambda p, s, n: fund_fn_ciclo(rows, p, s, n), p) for p in paths]
        m = RI.metrics([RI.value(b, p, RI.price_fn_flex) for b, p, _ in S], [len(b) for b, _, _ in S]); r = pub[cfg["id"]]["r"]["principal"][key]; rb = pub[B]["r"]["principal"][key]
        print(f"  {key:14s} ciclo: p44 {m['p44']:.1f} caja {m['P_ruina']:.1f} neto {m['neto_med']:.0f} p10 {m['neto_p10']:.0f} | modelo (saldo): p44 {r['p44']:.1f} caja {r['P_ruina']:.1f} neto {r['neto_med']:.0f} | base: p44 {rb['p44']:.1f} caja {rb['P_ruina']:.1f} neto {rb['neto_med']:.0f}")

print("\n(b) peso de cada día en los caminos (bloques de 21 días con inicio uniforme en [lo, hi-21)) y edge efectivo")
for per, ii in PER.items():
    lo, hi = int(ii[0]), int(ii[-1]) + 1; w = np.zeros(len(days))
    for s in range(lo, hi - 21): w[s:s + 21] += 1
    w /= w.sum(); a = days < 20230101 if per == "T1" else days >= 20230101
    mu_pop = FIN[a].mean(); mu_w = float((w * FIN).sum()); emp = np.mean([FIN[p].mean() for p in RI.make_paths(ii)])
    print(f"  {per}: media diaria de la mezcla (0,4) en el período del recorte {mu_pop:.2f} ({int(a.sum())} días); media ponderada por la probabilidad de entrar en un camino {mu_w:.2f}; media en los 1.000 caminos {emp:.2f}; "
          f"edge efectivo con −35 %: {100 * (mu_w - 0.35 * mu_pop) / mu_w:.1f} % del edge de los caminos; con 'edge cero': {mu_w - mu_pop:+.2f} $/día (debería ser 0); "
          f"días con peso < 21/21: {int(((w > 0) & (w < w.max() - 1e-12)).sum())}; días del período del recorte fuera de los caminos: {int((a & (w == 0)).sum())}")

print("\n(c) lista de trades ultra_d4 contra FIN de los caminos, solo días >= 2020-10-15")
sys.path.insert(0, os.path.join(os.getcwd(), ".."))
import nt_compare
r = nt_compare.research_set("ultra_d4"); df = (r[0] if isinstance(r, tuple) else r)
dd = (df.u * df.w).groupby(df.date).sum().reindex(days, fill_value=0.0).to_numpy(); m = days >= 20201015
print(f"  correlación diaria {np.corrcoef(dd[m], FIN[m])[0, 1]:.4f}; suma lista {dd[m].sum():.0f} vs FIN {FIN[m].sum():.0f}; días de los caminos antes del 2020-10-15: {int((~m).sum())} (FIN != 0 en {int((FIN[~m] != 0).sum())})")
