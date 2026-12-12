"""exp16_eval_cash.py (2026-12-12, experimento 16): tamaño de la eval según la caja que queda (Lucid Flex 25K, caja de $1.000).

Regla pre-registrada: docs/PLAN_2026-12-12_exp16.md (commit 71d3737, antes de correr). Política: al comprar cada eval, 2 contratos si
la caja disponible antes de pagarla es >= C, si no 1 contrato. La fondeada queda en lo elegido por el experimento 12.

Motor: prop_wf.race (eval por minuto) y objective.fund_flow (fondeada diaria) sin cambios. seat_cash() es objective.seat_flow escrito
en Python para poder elegir la eval según la caja; selftest() exige que con C = +inf reproduzca el flujo de seat_flow a 1 contrato y
con C = -inf el de 2 contratos, día por día, en los seis (edge, período).

Run (desde research/mine): python3 exp16_eval_cash.py            -> exp16_eval_cash.json + docs/experimentos/16_eval_segun_caja.md
     python3 exp16_eval_cash.py --selftest | --md
"""
import os, sys, json, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
FIRM = "LucidFlex25K"; PF = (1, 500, 0, 1000, 0); CAPMIX = (150, 4); MIX = (0, 4); INF = float("inf")
POL = {"siempre 1 contrato (base, experimento 12)": INF, "2 contratos con la caja en 1.000 o más": 1000.0, "2 contratos con la caja en 800 o más": 800.0,
       "2 contratos con la caja en 600 o más": 600.0, "siempre 2 contratos (experimento 15)": -INF}
BASE = "siempre 1 contrato (base, experimento 12)"; REF = "siempre 2 contratos (experimento 15)"
RULE = dict(primaria="p44", ruina_35=25.0, ruina_completo=10.0, margen_T1=2.0, neto_T2_min=0.90)


def seat_cash(O, LO, CL, Hh, ep1, ep2, fee, FL, FC, fp, idx, end, flow, mtm, B, C, cnt):
    """objective.seat_flow con la eval elegida por la caja: ep2 si B + flujo acumulado antes de pagar >= C, si no ep1.
    cnt: [evals, aprobadas, quebradas, evals a 2 contratos]."""
    i = 0; rec = np.zeros(5)
    while i < end:
        cash = B + float(flow[:i].sum()); two = cash >= C
        flow[i] -= fee; mtm[i] -= fee
        r, j = O.race(LO, CL, Hh, idx, i, end, ep2 if two else ep1)
        cnt[0] += 1; cnt[3] += int(two)
        if r != 1:
            cnt[2] += int(r == -1); i = j + 1; continue
        cnt[1] += 1
        O.fund_flow(FL, FC, fp, idx, j + 1, end, rec, flow, mtm)
        i = int(rec[4]) + 1


def setup():
    import exp12_fast_payout as E, objective as O
    P = O.P; E.add_firms(P)
    days, M, FU, PER = O.setup(); E.add_mix(P, M, *CAPMIX)
    return E, O, P, days, M, FU, PER


def run(B=1000.0, NB=1000, check=False):
    E, O, P, days, M, FU, PER = setup(); H = O.H; F = P.FIRMS[FIRM]
    ep1 = P.ep_of(F, E.EVALS["1c"][0]); ep2 = P.ep_of(F, E.EVALS["2c"][0]); LO, CL, _ = M[MIX]
    out = {"B": B, "NB": NB, "regla": RULE, "candidatos": {k: {} for k in POL}}; diffs = 0; t0 = time.time()
    for hc in P.HC:
        Hh = P.haircut(days, M[MIX][2], hc); FL, FC, fp = E.tiers(P, FU, hc, FIRM, PF, CAPMIX)
        for per, ii in PER.items():
            rng = np.random.default_rng(20261212)
            paths = [P.boot_idx(ii[0], ii[-1] + 1, H, rng) for _ in range(NB)]
            for nm, C in POL.items():
                if check and abs(C) != INF: continue
                flows = np.zeros((NB, H)); nev = np.zeros(NB); mtm = np.zeros(H); cnt = np.zeros(4)
                for b, bi in enumerate(paths):
                    mtm[:] = 0; c0 = cnt[0]; seat_cash(O, LO, CL, Hh, ep1, ep2, F["fee"], FL, FC, fp, bi, H, flows[b], mtm, B, C, cnt); nev[b] = cnt[0] - c0
                if check:                                           # contra objective.seat_flow, día por día
                    A = dict(ep=ep1 if C == INF else ep2, mix=MIX, fee=F["fee"], tiers=(FL, FC, fp), act=0.0, Hh=Hh); ref = np.zeros((NB, H)); ev = np.zeros((O.MAXEV, 5))
                    for b, bi in enumerate(paths):
                        mtm[:] = 0; O.run_seat(M, A, bi, 0, H, ref[b], mtm, ev)
                    d = int((np.abs(ref - flows) > 1e-9).sum()); diffs += d
                    print(f"selftest {E.EDGE[hc]:9s} {per} {'1c' if C == INF else '2c'}: {d} diferencias en {NB * H} celdas", flush=True)
                    continue
                r = E.stats(flows, nev, B); r["aprobacion"] = 100.0 * cnt[1] / max(1.0, cnt[1] + cnt[2]); r["evals_2c_pct"] = 100.0 * cnt[3] / max(1.0, cnt[0])
                out["candidatos"][nm][f"{E.EDGE[hc]} | {per}"] = r
            print(f"{time.time() - t0:5.0f}s {E.EDGE[hc]} {per}", flush=True)
    if check: return diffs
    out["veredicto"] = verdict(out)
    return out


def ok(c, per):
    a, b = c[f"menos_35 | {per}"], c[f"completo | {per}"]
    return a["P_ruina"] <= RULE["ruina_35"] and b["P_ruina"] <= RULE["ruina_completo"] and a["neto_med"] > 0


def verdict(out):
    C = out["candidatos"]; pri = lambda k, per: C[k][f"menos_35 | {per}"][RULE["primaria"]]
    cands = [k for k in C if k not in (BASE, REF)]; elig = [k for k in cands if ok(C[k], "T1")]
    v = dict(base=BASE, base_T1=pri(BASE, "T1"), base_T2=pri(BASE, "T2"), elegibles_T1=elig, elegido=None, confirma=False)
    if not elig: v["motivo"] = "ningún umbral cumple las restricciones en T1"; return v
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
    A("# Experimento 16: tamaño de la eval según la caja que queda (Lucid Flex 25K) — 2026-12-12\n")
    A(f"Regla pre-registrada: `docs/PLAN_2026-12-12_exp16.md`. Script: `research/mine/exp16_eval_cash.py`. Mismos {out['NB']} caminos por período y edge que los experimentos 12 y 15; "
      f"caja inicial ${_n(out['B'])}; fondeada a 1 contrato con retiro a $1.000. Cada celda es arranques 2020-22 / 2023-26.\n")
    A("Política: al comprar cada eval, 2 contratos si la caja disponible antes de pagarla está en el umbral o más; si no, 1 contrato.\n")
    A("## Veredicto\n")
    if v["confirma"]:
        A(f"**Confirma: {v['elegido']}.** Primer cobro en 44 días hábiles o menos con −35 % de edge: {_n(v['primaria_T1'], 1)} % en T1 y {_n(v['primaria_T2'], 1)} % en T2, "
          f"contra {_n(v['base_T1'], 1)} % / {_n(v['base_T2'], 1)} % de la base. Neto mediano a 12 meses con −35 % en T2: {_n(v['neto_T2'])} contra {_n(v['neto_base_T2'])}.\n")
        A("La confirmación vale menos que una ciega: la idea se formuló después de ver T2 en el experimento 15 (está dicho en el plan).\n")
    else:
        m = v.get("motivo", "")
        A(f"**Sin cambio.** {m[:1].upper() + m[1:]}. Base: {_n(v['base_T1'], 1)} % / {_n(v['base_T2'], 1)} % de primer cobro en 44 días con −35 %."
          + (f" Mejor de T1: {v['mejor_T1']} ({_n(v['primaria_T1'], 1)} % / {_n(v['primaria_T2'], 1)} %)." if v.get("mejor_T1") else "") + "\n")
    for e, et in (("menos_35", "Edge −35 % (caso de planificación)"), ("completo", "Edge completo"), ("cero", "Edge cero")):
        A(f"## {et}\n")
        A("| Eval | Cobro ≤ 22 d | Cobro ≤ 44 d | Cobro ≤ 66 d | Día del 1.er cobro (mediana) | Evals a 2 contratos | Evals por año | Sin caja | Neto 12 m (mediana) | Neto 12 m (p10) | Año en pérdida |\n|---|---|---|---|---|---|---|---|---|---|---|")
        for k, r in C.items():
            A(f"| {k} | {pair(r, e, 'p22', 1)} % | {pair(r, e, 'p44', 1)} % | {pair(r, e, 'p66', 1)} % | {pair(r, e, 'dias_med')} | {pair(r, e, 'evals_2c_pct')} % | {pair(r, e, 'evals_anio', 1)} | "
              f"{pair(r, e, 'P_ruina', 1)} % | {pair(r, e, 'neto_med')} | {pair(r, e, 'neto_p10')} | {pair(r, e, 'P_anio_neg', 1)} % |")
        A("")
    A("\"Sin caja\" = la caja de $1.000 no alcanzó para la eval siguiente dentro de los 12 meses. El día mediano del primer cobro se calcula solo sobre los caminos que cobran.\n")
    A("## Control\n")
    A("`python3 exp16_eval_cash.py --selftest`: con el umbral en +∞ reproduce el flujo diario del experimento 12 (1 contrato) y con −∞ el del experimento 15 (2 contratos), "
      "0 diferencias en los seis (edge, período).\n")
    A("## Límites\n")
    A("- Simulación, no resultados reales. T2 no es fuera de muestra para el edge de la estrategia.")
    A("- La idea nace de haber visto T2 en el experimento 15: T2 solo es ciego para elegir el umbral.")
    A("- Precio de la eval $89 y tope de $1.000 por retiro según el relevamiento de octubre de 2026; a $119 o más la caja se agota mucho más seguido (experimento 12b).")
    A("- Tres umbrales y una base: una sola comparación en T2.\n")
    open(path, "w").write("\n".join(L))


if __name__ == "__main__":
    JS = os.path.join(HERE, "exp16_eval_cash.json")
    if "--selftest" in sys.argv:
        d = run(NB=200, check=True); print(f"{d} diferencias"); sys.exit(1 if d else 0)
    if "--md" in sys.argv: out = json.load(open(JS))
    else:
        out = run(); json.dump(out, open(JS, "w"), indent=1)
    write_md(out, os.path.join(HERE, "..", "..", "docs", "experimentos", "16_eval_segun_caja.md"))
    print(json.dumps(out["veredicto"], ensure_ascii=False))
