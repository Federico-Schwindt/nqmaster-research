"""Pregunta 5 (robustez de la pista FundedNext Flex 50K eval 2c corte 900 pide apenas puede) y parte de la 2 (qué pasa después del quinto retiro).
Usa solo la re-implementación independiente (reimpl.py), que reproduce el JSON con diferencia 0. Correr desde base/research/mine."""
import os, sys, json
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import reimpl as RI
os.chdir(RI.MINE)
days, M = RI.load(); PER = RI.periods(days); LOW, CL, FIN = M[(0, 4)]; H = RI.H; NB = RI.NB
EVN = np.load(os.path.join(HERE, "reimpl_events.npz"))

def flat(p): return lambda n, kind, post5=False: p
def pub(n, kind, post5=False): return 74.99 if n < 2 else (82.99 if kind == 2 else 84.99)
def nopromo(n, kind, post5=False): return 82.99 if kind == 2 else 84.99
def post5_141(n, kind, post5=False): return 141.99 if post5 else pub(n, kind)
def reset_siempre_8299():
    st = {"new": 0}
    def f(n, kind, post5=False):
        if n == 0: st["new"] = 0
        if kind == 2: return 82.99
        st["new"] += 1; return 74.99 if st["new"] <= 2 else 84.99
    return f

def value(buys, pays, price, scale=1.0, stop_post5=False, post5_days=()):
    flow = np.zeros(H); stop = H
    for n, (d, kind) in enumerate(buys):
        p5 = d in post5_days
        if p5 and stop_post5: stop = d; break
        flow[d] -= price(n, kind, p5)
    for d, v in pays:
        if d < stop: flow[d] += scale * v
    cash = RI.B0; first = np.inf; spent = 0.0; nbuy = 0
    for d in range(H):
        f = flow[d]
        if f == 0.0: continue
        if cash + f < -1e-9: return first, cash - RI.B0, True, spent, nbuy
        cash += f
        if f < 0: spent -= f; nbuy += 1
        if f > 0 and not np.isfinite(first): first = d + 1.0
    return first, cash - RI.B0, False, spent, nbuy

def met(V):
    first = np.array([v[0] for v in V]); net = np.array([v[1] for v in V]); ruin = np.array([v[2] for v in V]); spent = np.array([v[3] for v in V]); nb = np.array([v[4] for v in V])
    return dict(p44=100 * float((first <= 44).mean()), ruina=100 * float(ruin.mean()), neto_med=float(np.median(net)), neto_p10=float(np.percentile(net, 10)), neto_p25=float(np.percentile(net, 25)),
                anio_neg=100 * float((net < 0).mean()), compras_pagadas=float(nb.mean()), gasto_medio=float(spent.mean()), gasto_p90=float(np.percentile(spent, 90))), net, ruin, first

def from_events(name, key):
    PAY = EVN[f"{name}|{key}|pay"]; BUY = EVN[f"{name}|{key}|buy"]; out = []
    for b in range(NB):
        bd = np.nonzero(BUY[b])[0]; pd_ = np.nonzero(PAY[b])[0]
        out.append(([(int(d), int(BUY[b, d]) - 1) for d in bd], [(int(d), float(PAY[b, d])) for d in pd_], None))
    return out

OUT = {}
fmt = lambda m: f"p44 {m['p44']:5.1f} | caja agotada {m['ruina']:5.1f} | neto med {m['neto_med']:7.0f} | p10 {m['neto_p10']:6.0f} | p25 {m['neto_p25']:6.0f} | año<0 {m['anio_neg']:5.1f} | compras pagadas {m['compras_pagadas']:5.2f} | gasto medio {m['gasto_medio']:5.0f} (p90 {m['gasto_p90']:5.0f})"
for hc, en in RI.EDGES.items():
    h = RI.haircut(days, FIN, hc)
    for per, ii in PER.items():
        key = f"{en} | {per}"; paths = RI.make_paths(ii); print(f"\n===== {key}")
        cfg = RI.CONFIGS["fn2c"]; ED = RI.EvalData(LOW, CL, h, 2, 900.0); rows = RI.day_rows(M, days, hc, (300, 4))
        S = {"dura": [RI.seat(ED, cfg["ev"], lambda p, s, n: RI.fund_fn(rows, p, s, n, lock_on_pay=True, ask=0.0), p) for p in paths],
             "blanda": [RI.seat(ED, cfg["ev"], lambda p, s, n: RI.fund_fn(rows, p, s, n, lock_on_pay=False, ask=0.0), p) for p in paths]}
        base = from_events("base25+ganancia_ciclo", key)
        R = {}
        R["BASE Lucid 25K $97"] = met([value(b, p, flat(97.0)) for b, p, _ in base])
        R["BASE con cupón $67,90"] = met([value(b, p, flat(67.90)) for b, p, _ in base])
        def run(lab, floor, price, scale=1.0, stop=False):
            V = []
            for b, p, A in S[floor]:
                p5 = {a[1] + 1 for a in A if a[2] == "done"}
                V.append(value(b, p, price() if price is reset_siempre_8299 else price, scale, stop, p5))
            R[lab] = met(V)
        run("FN 2c publicado ($74,99 x2; 84,99/82,99; 95 %; piso duro)", "dura", pub)
        run("FN 2c sin promo de las 2 primeras (84,99/82,99)", "dura", nopromo)
        run("FN 2c reset siempre 82,99 (74,99 solo 2 compras nuevas)", "dura", reset_siempre_8299)
        run("FN 2c a $97 en todas (el precio de la base)", "dura", flat(97.0))
        run("FN 2c a $141,99 en todas", "dura", flat(141.99))
        run("FN 2c reparto 80 %", "dura", pub, 0.80 / 0.95)
        run("FN 2c reparto 80 % y sin promo", "dura", nopromo, 0.80 / 0.95)
        run("FN 2c piso blando", "blanda", pub)
        run("FN 2c: después del 5.º retiro la compra cuesta $141,99", "dura", post5_141)
        run("FN 2c: después del 5.º retiro no hay más cuentas", "dura", pub, 1.0, True)
        accts = [a for _, _, A in S["dura"] for a in A]
        n5 = sum(a[2] == "done" for a in accts); p5paths = sum(any(a[2] == "done" for a in A) for _, _, A in S["dura"])
        print(f"cuentas fondeadas por camino {len(accts) / NB:.2f}; terminan en el 5.º retiro {n5 / NB:.3f} por camino ({100 * p5paths / NB:.1f} % de los caminos tienen al menos una); "
              f"quiebran {sum(a[2] == 'bust' for a in accts) / NB:.2f}; retiros por camino {sum(a[3] for a in accts) / NB:.2f}")
        b0 = R["BASE Lucid 25K $97"]
        for lab, (m, net, ruin, first) in R.items():
            dom = ""
            if not lab.startswith("BASE"):
                bm = b0[0]; flags = dict(p44=m["p44"] > bm["p44"], caja=m["ruina"] < bm["ruina"], neto=m["neto_med"] > bm["neto_med"], p10=m["neto_p10"] >= bm["neto_p10"], anio=m["anio_neg"] < bm["anio_neg"])
                dom = " || mejor que la base en: " + " ".join(k if v else f"[{k} NO]" for k, v in flags.items()) + f" || P(neto FN > neto base, pareado) {100 * float((net > b0[1]).mean()):.1f} %"
            print(f"{lab:62s} {fmt(m)}{dom}")
            OUT.setdefault(lab, {})[key] = m
json.dump(OUT, open(os.path.join(HERE, "sens_out.json"), "w"), indent=1, ensure_ascii=False)
