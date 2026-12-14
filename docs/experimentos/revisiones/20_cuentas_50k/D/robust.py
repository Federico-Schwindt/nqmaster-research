"""Hallazgo D: robustez de 'FundedNext Flex 50K | eval 2c | corte 900 | pide apenas puede' contra la base, desde los eventos de la
re-implementación independiente (reimpl_events.npz: compras (día, tipo) y cobros (día, $) por camino; reproduce el JSON con dif. 0).
Solo cambia el precio de cada compra y la escala de cada cobro (no re-simula): precio, reparto, cargo de 3,5 %, piso blando.
Compara contra la base a $97 y con el código de 30 % ($67,90). Tres edges, los dos períodos."""
import os, numpy as np
H = 252; NB = 1000; B0 = 1000.0
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EV = np.load(os.path.join(HERE, "reimpl_events.npz"))

def ev(name, key):
    return EV[f"{name}|{key}|pay"], EV[f"{name}|{key}|buy"]

def promo(n, kind): return 74.99 if n < 2 else (82.99 if kind == 2 else 84.99)
def nopromo(n, kind): return 82.99 if kind == 2 else 84.99
def flat(p): return lambda n, kind: p

def run(PAY, BUY, price, scale=1.0):
    first = np.full(NB, np.inf); net = np.zeros(NB); ruin = np.zeros(NB, bool); nbuy = np.zeros(NB)
    for b in range(NB):
        flow = scale * PAY[b].astype(float)
        bd = np.nonzero(BUY[b])[0]
        for n, d in enumerate(bd): flow[d] -= price(n, int(BUY[b, d]) - 1)
        cash = B0
        for d in np.nonzero(flow)[0]:
            f = flow[d]
            if cash + f < -1e-9: ruin[b] = True; break
            cash += f
            if f < 0: nbuy[b] += 1
            if f > 0 and not np.isfinite(first[b]): first[b] = d + 1
        net[b] = cash - B0
    return dict(p44=100 * (first <= 44).mean(), caja=100 * ruin.mean(), neto=np.median(net), p10=np.percentile(net, 10), anio=100 * (net < 0).mean(), compras=nbuy.mean()), net

VAR = [("FN 2c publicado ($74,99 x2; 84,99/82,99; 95 %)", "fn2c", promo, 1.0),
       ("FN 2c sin promo ($84,99 / reset 82,99)", "fn2c", nopromo, 1.0),
       ("FN 2c a $141,99 en todas", "fn2c", flat(141.99), 1.0),
       ("FN 2c cargo 3,5 % al cobrar", "fn2c", promo, 0.965),
       ("FN 2c reparto 80 %", "fn2c", promo, 0.80 / 0.95),
       ("FN 2c sin promo + cargo 3,5 %", "fn2c", nopromo, 0.965),
       ("FN 2c sin promo + cargo 3,5 % + reparto 80 %", "fn2c", nopromo, 0.965 * 0.80 / 0.95),
       ("FN 2c piso blando (descartado el 13-dic)", "fn2c_blanda", promo, 1.0)]
Q = ("p44", "caja", "neto", "p10", "anio")
better = dict(p44=lambda a, b: a > b, caja=lambda a, b: a < b, neto=lambda a, b: a > b, p10=lambda a, b: a > b, anio=lambda a, b: a < b)
summary = {}
for edge in ("menos_35", "completo", "cero"):
    for per in ("T1", "T2"):
        key = f"{edge} | {per}"; print(f"\n===== {key}")
        bP, bB = ev("base25+ganancia_ciclo", key)
        B97, n97 = run(bP, bB, flat(97.0)); B68, n68 = run(bP, bB, flat(67.90))
        f = lambda m: f"p44 {m['p44']:5.1f} | caja {m['caja']:5.1f} | neto med {m['neto']:6.0f} | p10 {m['p10']:6.0f} | año<0 {m['anio']:5.1f} | compras {m['compras']:5.1f}"
        print(f"{'BASE $97':48s} {f(B97)}"); print(f"{'BASE cupón $67,90':48s} {f(B68)}")
        for lab, nm, pr, sc in VAR:
            P, B = ev(nm, key); m, net = run(P, B, pr, sc)
            d97 = "".join("+" if better[q](m[q], B97[q]) else ("=" if abs(m[q] - B97[q]) < 1e-9 else "-") for q in Q)
            d68 = "".join("+" if better[q](m[q], B68[q]) else ("=" if abs(m[q] - B68[q]) < 1e-9 else "-") for q in Q)
            print(f"{lab:48s} {f(m)} | vs $97 [{d97}] vs $67,90 [{d68}] | P(neto>base97) {100 * (net > n97).mean():4.1f} %")
            summary.setdefault(lab, {})[key] = (d97, d68)
print("\nLeyenda de los flags: orden p44, caja agotada, neto mediano, neto p10, año en pérdida; + mejor que la base, - peor, = igual.")
print("\nRESUMEN −35 % (T1 / T2): flags contra la base a $97 y con cupón")
for lab in summary: print(f"  {lab:48s} $97: {summary[lab]['menos_35 | T1'][0]} / {summary[lab]['menos_35 | T2'][0]}   $67,90: {summary[lab]['menos_35 | T1'][1]} / {summary[lab]['menos_35 | T2'][1]}")
