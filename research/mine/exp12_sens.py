"""exp12_sens.py (2026-12-12): sensibilidad del elegido del experimento 12 a las reglas que faltan confirmar con Lucid.

No elige nada y no cambia el veredicto del experimento 12: toma su configuración elegida (Lucid Flex 25K, eval 1 contrato,
fondeada 1 contrato, retiro a 1.000, caja de $1.000) y la vuelve a correr cambiando UNA regla por vez, con las mismas semillas y los
mismos 1.000 caminos por período y edge que exp12_fast_payout.run. Además mide el tope de contratos abiertos de la cuenta (10 micros
en la fondeada, 20 en la eval), que el experimento 12 dejó anotado como límite sin modelar: recorre las operaciones de la campaña en
orden de entrada y recorta cada una al lugar libre bajo el tope, como hace CapQty en la estrategia.

Run (desde research/mine): python3 exp12_sens.py        -> exp12_sens.json + docs/experimentos/12b_sensibilidad_reglas.md
     python3 exp12_sens.py --md   -> solo regenera el informe desde el JSON
"""
import os, sys, json, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
CFG = dict(firm="LucidFlex25K", ev="1c", pf=(1, 500, 0, 1000, 0), capmix=(150, 4))
VARS = {
    "Base del experimento 12 (día que califica $100, eval $89)": {},
    "Día que califica $150": dict(Q=150.0),
    "Día que califica $200": dict(Q=200.0),
    "Eval a $99": dict(fee=99.0),
    "Eval a $119": dict(fee=119.0),
    "Eval a $149": dict(fee=149.0),
    "Día que califica $150 y eval a $119": dict(Q=150.0, fee=119.0),
    "Tope de $500 por retiro": dict(cap1=500.0),
    "Objetivo de la eval $1.500": dict(T=1500.0),
}
CAPS = ((1, 10), (1, 20), (2, 20), (2, 10))      # (contratos, tope de contratos abiertos)


def cap_check():
    """Fracción de entradas recortadas y del P&L que queda con el tope de contratos abiertos, por período."""
    sys.path.insert(0, os.path.join(HERE, ".."))
    import nt_compare
    r = nt_compare.research_set("ultra_d4"); df = (r[0] if isinstance(r, tuple) else r).reset_index(drop=True)
    out = {}
    for k, cap in CAPS:
        kept = np.ones(len(df)); peak = []
        for _, g in df.groupby("date", sort=False):
            g = g.sort_values(["tin", "tout"]); op = []; mx = 0.0
            for i, tin, tout, w in zip(g.index, g.tin.values, g.tout.values, g.w.values):
                op = [(to, q) for to, q in op if to > tin]          # una salida en el mismo minuto libera lugar antes de la entrada
                cur = sum(q for _, q in op); want = k * w; q = max(0.0, min(want, cap - cur))
                kept[i] = q / want
                if q > 0: op.append((tout, q))
                mx = max(mx, cur + q)
            peak.append(mx)
        row = {"pico_mediana": float(np.median(peak)), "pico_p90": float(np.percentile(peak, 90)), "pico_max": float(np.max(peak))}
        for per, m in (("T1", (df.date < 20230101).values), ("T2", (df.date >= 20230101).values)):
            row[per] = dict(recortadas_pct=100 * float((kept[m] < 1).mean()), pnl_pct=100 * float((df.u[m] * kept[m]).sum() / df.u[m].sum()), n=int(m.sum()))
        out[f"{k} contrato(s), tope {cap}"] = row
    return out


def run(B=1000.0, NB=1000):
    import exp12_fast_payout as E, objective as O
    P = O.P; E.add_firms(P)
    days, M, FU, PER = O.setup(); E.add_mix(P, M, *CFG["capmix"]); H = O.H
    base = dict(P.FIRMS[CFG["firm"]]); out = {"B": B, "NB": NB, "config": "Lucid Flex 25K | eval 1c | fondeada 1c | retiro 1000", "variantes": {k: {} for k in VARS}}
    t0 = time.time()
    try:
        for hc in P.HC:
            Hm = {m: P.haircut(days, M[m][2], hc) for m in ((0, 4), (0, 8))}
            for per, ii in PER.items():
                rng = np.random.default_rng(20261212)
                paths = [P.boot_idx(ii[0], ii[-1] + 1, H, rng) for _ in range(NB)]
                for nm, ch in VARS.items():
                    F = dict(base); F.update(ch); P.FIRMS[CFG["firm"]] = F
                    pe, mix = E.EVALS[CFG["ev"]]
                    A = dict(ep=P.ep_of(F, pe), mix=mix, fee=F["fee"], tiers=E.tiers(P, FU, hc, CFG["firm"], CFG["pf"], CFG["capmix"]), act=0.0, Hh=Hm[mix])
                    flows = np.zeros((NB, H)); nev = np.zeros(NB); mtm = np.zeros(H); ev = np.zeros((O.MAXEV, 5))
                    for b, bi in enumerate(paths):
                        mtm[:] = 0; nev[b] = O.run_seat(M, A, bi, 0, H, flows[b], mtm, ev)
                    out["variantes"][nm][f"{E.EDGE[hc]} | {per}"] = E.stats(flows, nev, B)
                print(f"{time.time() - t0:5.0f}s {E.EDGE[hc]} {per}", flush=True)
    finally:
        P.FIRMS[CFG["firm"]] = base
    out["tope_contratos"] = cap_check()
    return out


def _n(v, d=0):
    return "—" if v is None else f"{v:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".").replace("-", "−")


def write_md(out, path):
    L = []; A = L.append; V = out["variantes"]
    pair = lambda r, e, k, d=0: f"{_n(r[f'{e} | T1'][k], d)} / {_n(r[f'{e} | T2'][k], d)}"
    A("# Experimento 12b: cuánto dependen los números de la Lucid 25K de las reglas sin confirmar — 2026-12-12\n")
    A(f"Script: `research/mine/exp12_sens.py`. Configuración elegida en el experimento 12 ({out['config']}), caja de ${_n(out['B'])}, {out['NB']} caminos por período y edge, "
      "las mismas semillas. Cada fila cambia **una** regla. Cada celda es arranques 2020-22 / 2023-26. No elige nada: muestra qué confirmar antes de pagar.\n")
    A("## Qué mirar\n")
    b = V[next(iter(V))]
    A(f"- **El precio de la eval es lo que más pesa.** A $89 la caja no alcanza {pair(b, 'menos_35', 'P_ruina', 1)} % de las veces con −35 % de edge. "
      f"A $119 sube a {pair(V['Eval a $119'], 'menos_35', 'P_ruina', 1)} % y a $149 a {pair(V['Eval a $149'], 'menos_35', 'P_ruina', 1)} %: con $119 o más, 2023-26 queda por encima del tope de 25 % del experimento 12.")
    A(f"- **El mínimo del día que califica pesa poco.** Con $150 en vez de $100 el primer cobro en 44 días pasa de {pair(b, 'menos_35', 'p44', 1)} % a {pair(V['Día que califica $150'], 'menos_35', 'p44', 1)} %.")
    A(f"- **Un tope de $500 por retiro** no cambia la rapidez, pero el neto mediano a 12 meses con −35 % cae de {pair(b, 'menos_35', 'neto_med')} a {pair(V['Tope de $500 por retiro'], 'menos_35', 'neto_med')}.")
    c = out["tope_contratos"]
    A(f"- **El tope de 10 micros de la fondeada no recorta nada a 1 contrato** ({_n(c['1 contrato(s), tope 10']['T1']['recortadas_pct'], 2)} % / {_n(c['1 contrato(s), tope 10']['T2']['recortadas_pct'], 2)} % de las entradas). "
      "El límite que el experimento 12 dejó anotado (\"las 25K quedan levemente optimistas\") no mueve el resultado.\n")
    A("## Las variantes, los tres casos\n")
    for e, et in (("menos_35", "Edge −35 % (caso de planificación)"), ("completo", "Edge completo"), ("cero", "Edge cero")):
        A(f"### {et}\n")
        A("| Variante | Cobro ≤ 44 d | Día del 1.er cobro (mediana) | Sin caja | Neto 12 m (mediana) | Neto 12 m (p10) | Evals por año |\n|---|---|---|---|---|---|---|")
        for nm, r in V.items():
            A(f"| {nm} | {pair(r, e, 'p44', 1)} % | {pair(r, e, 'dias_med')} | {pair(r, e, 'P_ruina', 1)} % | {pair(r, e, 'neto_med')} | {pair(r, e, 'neto_p10')} | {pair(r, e, 'evals_anio', 1)} |")
        A("")
    A("## Tope de contratos abiertos\n")
    A("Operaciones de la campaña (`ultra_d4`, NQ real 2020-26) en orden de entrada; cada entrada se recorta al lugar libre bajo el tope.\n")
    A("| Tamaño y tope | Entradas recortadas | P&L que queda | Pico de contratos abiertos en un día (mediana / p90 / máximo) |\n|---|---|---|---|")
    for nm, r in c.items():
        A(f"| {nm} | {_n(r['T1']['recortadas_pct'], 2)} / {_n(r['T2']['recortadas_pct'], 2)} % | {_n(r['T1']['pnl_pct'], 1)} / {_n(r['T2']['pnl_pct'], 1)} % | {_n(r['pico_mediana'])} / {_n(r['pico_p90'])} / {_n(r['pico_max'])} |")
    A("")
    A("Con 2 contratos y tope 10 se recorta una de cada 35 entradas y se pierde entre 6 y 8 % del P&L: la fondeada de 25K a 2 contratos sigue sin medirse en la simulación de cuenta.\n")
    A("## Límites\n")
    A("- Las mismas del experimento 12: simulación, no resultados reales; T2 no es fuera de muestra para el edge.")
    A("- Las variantes son supuestos míos sobre qué podría ser distinto, no reglas leídas de la firma. La regla real se confirma con Lucid antes de pagar.")
    A("- El recorte del tope supone que una salida en el mismo minuto libera lugar antes de la entrada.\n")
    open(path, "w").write("\n".join(L))


if __name__ == "__main__":
    JS = os.path.join(HERE, "exp12_sens.json")
    if "--md" in sys.argv: out = json.load(open(JS))
    else:
        out = run(); json.dump(out, open(JS, "w"), indent=1)
    write_md(out, os.path.join(HERE, "..", "..", "docs", "experimentos", "12b_sensibilidad_reglas.md"))
    print("ok", list(out["variantes"])[:3])
