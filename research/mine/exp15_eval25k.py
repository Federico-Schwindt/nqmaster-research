"""exp15_eval25k.py (2026-12-12, experimento 15): tamaño de la eval en la Lucid Flex 25K con una caja de $1.000.

Regla pre-registrada: docs/PLAN_2026-12-12_exp15.md (commit 2212131, antes de correr). Mismo motor, mismas reglas, misma semilla y
mismos caminos que exp12_fast_payout.run; la fondeada queda en lo elegido por el experimento 12 y cambia solo la eval.

Run (desde research/mine): python3 exp15_eval25k.py        -> exp15_eval25k.json + docs/experimentos/15_eval_flex25k.md
     python3 exp15_eval25k.py --md   -> solo regenera el informe desde el JSON
"""
import os, sys, json, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
FIRM = "LucidFlex25K"; PF = (1, 500, 0, 1000, 0); CAPMIX = (150, 4)
CANDS = {"eval 1 contrato (base, experimento 12)": "1c", "eval 2 contratos": "2c", "eval 1 contrato con lotes de winrate alto x8": "1x8"}
BASE = "eval 1 contrato (base, experimento 12)"
RULE = dict(primaria="p44", ruina_35=25.0, ruina_completo=10.0, margen_T1=2.0, neto_T2_min=0.90)


def run(B=1000.0, NB=1000):
    import exp12_fast_payout as E, objective as O
    P = O.P; E.add_firms(P)
    days, M, FU, PER = O.setup(); E.add_mix(P, M, *CAPMIX); H = O.H; F = P.FIRMS[FIRM]
    out = {"B": B, "NB": NB, "regla": RULE, "candidatos": {k: {} for k in CANDS}}; t0 = time.time()
    for hc in P.HC:
        Hm = {m: P.haircut(days, M[m][2], hc) for m in ((0, 4), (0, 8))}
        for per, ii in PER.items():
            rng = np.random.default_rng(20261212)
            paths = [P.boot_idx(ii[0], ii[-1] + 1, H, rng) for _ in range(NB)]
            for nm, e in CANDS.items():
                pe, mix = E.EVALS[e]
                A = dict(ep=P.ep_of(F, pe), mix=mix, fee=F["fee"], tiers=E.tiers(P, FU, hc, FIRM, PF, CAPMIX), act=0.0, Hh=Hm[mix])
                flows = np.zeros((NB, H)); nev = np.zeros(NB); mtm = np.zeros(H); ev = np.zeros((O.MAXEV, 5)); ap = 0; br = 0
                for b, bi in enumerate(paths):
                    mtm[:] = 0; n = O.run_seat(M, A, bi, 0, H, flows[b], mtm, ev); nev[b] = n
                    ap += int((ev[:n, 1] == 1).sum()); br += int((ev[:n, 1] == -1).sum())
                r = E.stats(flows, nev, B); r["aprobacion"] = 100.0 * ap / max(1, ap + br)
                out["candidatos"][nm][f"{E.EDGE[hc]} | {per}"] = r
            print(f"{time.time() - t0:5.0f}s {E.EDGE[hc]} {per}", flush=True)
    out["veredicto"] = verdict(out)
    return out


def ok(c, per):
    a, b = c[f"menos_35 | {per}"], c[f"completo | {per}"]
    return a["P_ruina"] <= RULE["ruina_35"] and b["P_ruina"] <= RULE["ruina_completo"] and a["neto_med"] > 0


def verdict(out):
    C = out["candidatos"]; pri = lambda k, per: C[k][f"menos_35 | {per}"][RULE["primaria"]]
    elig = [k for k in C if k != BASE and ok(C[k], "T1")]
    v = dict(base=BASE, base_T1=pri(BASE, "T1"), base_T2=pri(BASE, "T2"), elegibles_T1=elig, elegido=None, confirma=False)
    if not elig: v["motivo"] = "ningún candidato cumple las restricciones en T1"; return v
    best = max(elig, key=lambda k: pri(k, "T1")); v.update(mejor_T1=best, primaria_T1=pri(best, "T1"), primaria_T2=pri(best, "T2"))
    if pri(best, "T1") - pri(BASE, "T1") <= RULE["margen_T1"]:
        v["motivo"] = f"el mejor de T1 no supera a la base por más de {RULE['margen_T1']:.0f} puntos"; return v
    v["elegido"] = best
    n1, n0 = C[best]["menos_35 | T2"]["neto_med"], C[BASE]["menos_35 | T2"]["neto_med"]
    v.update(cumple_T2=bool(ok(C[best], "T2")), supera_T2=bool(pri(best, "T2") > pri(BASE, "T2")), neto_T2=n1, neto_base_T2=n0, neto_ok=bool(n1 >= RULE["neto_T2_min"] * n0))
    v["confirma"] = bool(v["cumple_T2"] and v["supera_T2"] and v["neto_ok"])
    if not v["confirma"]:
        v["motivo"] = "; ".join(m for m, bad in (("no cumple las restricciones en T2", not v["cumple_T2"]), ("no supera a la base en T2", not v["supera_T2"]),
                                                ("el neto mediano de T2 baja más de 10 %", not v["neto_ok"])) if bad)
    return v


def _n(v, d=0):
    return "—" if v is None else f"{v:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".").replace("-", "−")


def write_md(out, path):
    L = []; A = L.append; C = out["candidatos"]; v = out["veredicto"]
    pair = lambda r, e, k, d=0: f"{_n(r[f'{e} | T1'][k], d)} / {_n(r[f'{e} | T2'][k], d)}"
    A("# Experimento 15: tamaño de la eval en la Lucid Flex 25K con una caja de $1.000 — 2026-12-12\n")
    A(f"Regla pre-registrada: `docs/PLAN_2026-12-12_exp15.md`. Script: `research/mine/exp15_eval25k.py`. Mismo motor y mismos {out['NB']} caminos por período y edge que el experimento 12; "
      f"caja inicial ${_n(out['B'])}; fondeada a 1 contrato con retiro a $1.000. Cada celda es arranques 2020-22 / 2023-26.\n")
    A("## Veredicto\n")
    if v["confirma"]:
        A(f"**Confirma: {v['elegido']}.** Primer cobro en 44 días hábiles o menos con −35 % de edge: {_n(v['primaria_T1'], 1)} % en T1 y {_n(v['primaria_T2'], 1)} % en T2, "
          f"contra {_n(v['base_T1'], 1)} % / {_n(v['base_T2'], 1)} % de la base.\n")
    else:
        m = v.get('motivo', ''); A(f"**Sin cambio.** {m[:1].upper() + m[1:]}. Base: {_n(v['base_T1'], 1)} % / {_n(v['base_T2'], 1)} % de primer cobro en 44 días con −35 %."
          + (f" Mejor de T1: {v['mejor_T1']} ({_n(v['primaria_T1'], 1)} % / {_n(v['primaria_T2'], 1)} %)." if v.get("mejor_T1") else "") + "\n")
    for e, et in (("menos_35", "Edge −35 % (caso de planificación)"), ("completo", "Edge completo"), ("cero", "Edge cero")):
        A(f"## {et}\n")
        A("| Eval | Cobro ≤ 22 d | Cobro ≤ 44 d | Cobro ≤ 66 d | Día del 1.er cobro (mediana) | Evals aprobadas | Evals por año | Sin caja | Neto 12 m (mediana) | Neto 12 m (p10) | Año en pérdida |\n|---|---|---|---|---|---|---|---|---|---|---|")
        for k, r in C.items():
            A(f"| {k} | {pair(r, e, 'p22', 1)} % | {pair(r, e, 'p44', 1)} % | {pair(r, e, 'p66', 1)} % | {pair(r, e, 'dias_med')} | {pair(r, e, 'aprobacion', 1)} % | {pair(r, e, 'evals_anio', 1)} | "
              f"{pair(r, e, 'P_ruina', 1)} % | {pair(r, e, 'neto_med')} | {pair(r, e, 'neto_p10')} | {pair(r, e, 'P_anio_neg', 1)} % |")
        A("")
    A("\"Sin caja\" = la caja de $1.000 no alcanzó para la eval siguiente dentro de los 12 meses. El día mediano del primer cobro se calcula solo sobre los caminos que cobran.\n")
    A("## Límites\n")
    A("- Simulación, no resultados reales. T2 no es fuera de muestra para el edge de la estrategia, solo para esta elección.")
    A("- Precio de la eval $89 y tope de $1.000 por retiro según el relevamiento de octubre de 2026; ver `docs/experimentos/12b_sensibilidad_reglas.md`.")
    A("- Dos candidatos y una base: la confirmación en T2 es una sola comparación.\n")
    open(path, "w").write("\n".join(L))


if __name__ == "__main__":
    JS = os.path.join(HERE, "exp15_eval25k.json")
    if "--md" in sys.argv: out = json.load(open(JS))
    else:
        out = run(); json.dump(out, open(JS, "w"), indent=1)
    write_md(out, os.path.join(HERE, "..", "..", "docs", "experimentos", "15_eval_flex25k.md"))
    print(json.dumps(out["veredicto"], ensure_ascii=False))
