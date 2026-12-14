"""exp14_ladder.py (2026-12-12, experimento 14): escalera de cuentas con una caja de $1.000.

Regla pre-registrada: docs/PLAN_2026-12-12_exp13_14.md (commit b03b4d1, antes de correr).
Motor y caminos del experimento 12 (objective.seat_flow sobre los caminos de campaña, 1.000 bootstrap de 252 días hábiles en
bloques de 21, misma semilla). Todas las plazas de una política corren sobre el MISMO camino de mercado: operan las mismas señales.

Política (Nmax, K, tipo de la plaza adicional): la plaza base (la elegida en el experimento 12) arranca el día 0. Al cierre de cada
día, si hay menos de Nmax plazas vivas y la caja es >= (vivas + 1) * K, al día siguiente se abre una plaza más (una por día).
Una plaza que tiene que comprar una eval y no tiene caja se detiene. Ruina = ninguna plaza viva y la caja no alcanza para la eval base.
Detalle de implementación (no escrito en el plan): si no queda ninguna plaza viva y la caja alcanza para la eval base, la plaza base
vuelve a arrancar al día siguiente. Con Nmax = 1 no ocurre nunca y la política reproduce el experimento 12 (selftest).

Run (desde research/mine): python3 exp14_ladder.py [B=1000] [NB=1000]  -> exp14_ladder.json + docs/experimentos/14_escalera_cuentas.md
     python3 exp14_ladder.py selftest   -> exige 0 diferencias contra exp12_fast_payout.json en la plaza base
     python3 exp14_ladder.py --md       -> solo regenera el informe desde el JSON
"""
import os, sys, json, time
import numpy as np
from numba import njit

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
EDGE = {0.0: "completo", 0.35: "menos_35", 1.0: "cero"}
BASE_ID = "Lucid Flex 25K | eval 1c | fondeada 1c | retiro 1000"
RULE = dict(primaria="neto_med", ruina_35=25.0, ruina_completo=10.0, p44_tol=2.0, empate=0.05, confirma=0.10)
GRID = [("base", 1, 0.0)] + [("25K", n, float(k)) for n in (2, 3, 5) for k in (250, 500, 1000, 1500, 2000)] + \
       [("150K", n, float(k)) for n in (2, 3, 5) for k in (1000, 1500, 2000)]
MAXS = 96


def pid(p):
    t, n, k = p
    return "base: una plaza (experimento 12)" if t == "base" else f"hasta {n} plazas | adicionales Lucid Flex {t} | abrir con {int(k)} por plaza"


def kernel_factory():
    import objective as O
    seat_flow = O.seat_flow

    @njit(cache=False)
    def ladder(H, B, K, Nmax, idx, LOa, CLa, Hha, epa, feea, FLa, FCa, fpa, acta, LOb, CLb, Hhb, epb, feeb, FLb, FCb, fpb, actb, flows, isfee, mtm, ev):
        """Devuelve (neto, ruina, día del primer cobro o -1, plazas vivas al final, evals compradas, máximo de plazas vivas)."""
        flows[:, :] = 0.0; isfee[:, :] = False
        alive = np.zeros(flows.shape[0], np.bool_); fee_of = np.zeros(flows.shape[0])
        ns = 0; cash = B; ruin = False; first = -1; nev = 0; pending = 0; na = 0; mx = 0
        for d in range(H):
            if pending >= 0 and ns < flows.shape[0]:
                mtm[:] = 0.0
                if pending == 0:
                    k = seat_flow(LOa, CLa, Hha, epa, feea, FLa, FCa, fpa, idx, d, H, flows[ns], mtm, ev, acta); fee_of[ns] = feea
                else:
                    k = seat_flow(LOb, CLb, Hhb, epb, feeb, FLb, FCb, fpb, idx, d, H, flows[ns], mtm, ev, actb); fee_of[ns] = feeb
                for e in range(min(k, ev.shape[0])):
                    isfee[ns, int(ev[e, 0])] = True
                alive[ns] = True; ns += 1
            pending = -1; na = 0
            for s in range(ns):
                if not alive[s]: continue
                if isfee[s, d]:
                    if cash < fee_of[s] - 1e-9:
                        alive[s] = False; continue
                    nev += 1
                f = flows[s, d]; cash += f
                if f > 0 and first < 0: first = d + 1
                na += 1
            if na > mx: mx = na
            if na == 0:
                if cash < feea - 1e-9:
                    ruin = True; break
                pending = 0
            elif na < Nmax and cash >= (na + 1) * K and cash >= feeb:
                pending = 1
        return cash - B, ruin, first, na, nev, mx
    return ladder


def seat_types(P, O, FU, M, hc, Hm):
    import exp12_fast_payout as E
    out = {}
    firm, evs, ks, c, G, Xs, capmix, fee, preset = E.G1["Lucid Flex 25K"]
    pe, mix = E.EVALS["1c"]; F = P.FIRMS[firm]
    out["25K"] = dict(ep=P.ep_of(F, pe), mix=mix, fee=fee, tiers=E.tiers(P, FU, hc, firm, (1, c, G, 1000, 0), capmix), act=float(F.get("act", 0.0)), Hh=Hm[mix])
    F = P.FIRMS["LucidFlex150K"]; pe, mix = (0, 6, 6, 0, 0, 0, 0), (0, 4)
    out["150K"] = dict(ep=P.ep_of(F, pe), mix=mix, fee=285.0, tiers=FU.tiers(hc, "LucidFlex150K", (3, 1687, 0, 6000, 0)), act=float(F.get("act", 0.0)), Hh=Hm[mix])
    return out


def summarize(R, B):
    net, ruin, first, na, nev, mx = (np.array(x) for x in zip(*R))
    paid = first > 0
    return dict(neto_med=float(np.median(net)), neto_p10=float(np.percentile(net, 10)), neto_p90=float(np.percentile(net, 90)), neto_media=float(net.mean()),
                P_ruina=100 * float(ruin.mean()), P_anio_neg=100 * float((net < 0).mean()), p22=100 * float((paid & (first <= 22)).mean()),
                p44=100 * float((paid & (first <= 44)).mean()), p66=100 * float((paid & (first <= 66)).mean()), P_cobra_12m=100 * float(paid.mean()),
                dias_med=float(np.median(first[paid])) if paid.any() else None, plazas_fin_med=float(np.median(na)), plazas_max_med=float(np.median(mx)),
                evals_anio=float(nev.mean()))


def run(B=1000.0, NB=1000, grid=GRID):
    import objective as O, exp12_fast_payout as E
    P = O.P; E.add_firms(P)
    days, M, FU, PER = O.setup(); E.add_mix(P, M, 150, 4); H = O.H
    ladder = kernel_factory()
    out = {"B": B, "NB": NB, "regla": RULE, "politicas": {pid(p): dict(tipo=p[0], nmax=p[1], K=p[2], r={}) for p in grid}}
    flows = np.zeros((MAXS, H)); isfee = np.zeros((MAXS, H), np.bool_); mtm = np.zeros(H); ev = np.zeros((O.MAXEV, 5)); t0 = time.time()
    for hc in P.HC:
        Hm = {m: P.haircut(days, M[m][2], hc) for m in ((0, 4), (0, 8))}
        T = seat_types(P, O, FU, M, hc, Hm)
        for per, ii in PER.items():
            rng = np.random.default_rng(20261212)                     # mismos caminos que el experimento 12
            paths = [P.boot_idx(ii[0], ii[-1] + 1, H, rng) for _ in range(NB)]
            for p in grid:
                t, nmax, K = p; a = T["25K"]; b = T["150K" if t == "150K" else "25K"]
                La, Ca, _ = M[a["mix"]]; Lb, Cb, _ = M[b["mix"]]
                R = [ladder(H, B, K if t != "base" else 1e18, nmax, bi, La, Ca, a["Hh"], a["ep"], a["fee"], a["tiers"][0], a["tiers"][1], a["tiers"][2], a["act"],
                            Lb, Cb, b["Hh"], b["ep"], b["fee"], b["tiers"][0], b["tiers"][1], b["tiers"][2], b["act"], flows, isfee, mtm, ev) for bi in paths]
                out["politicas"][pid(p)]["r"][f"{EDGE[hc]} | {per}"] = summarize(R, B)
            print(f"{time.time() - t0:5.0f}s {EDGE[hc]} {per}", flush=True)
    out["veredicto"] = verdict(out)
    return out


def ok(c, base, per):
    a, b = c["r"][f"menos_35 | {per}"], c["r"][f"completo | {per}"]
    return (a["P_ruina"] <= RULE["ruina_35"] and b["P_ruina"] <= RULE["ruina_completo"]
            and a["p44"] >= base["r"][f"menos_35 | {per}"]["p44"] - RULE["p44_tol"])


def verdict(out):
    C = out["politicas"]; bk = pid(GRID[0]); base = C[bk]
    pri = lambda k, per: C[k]["r"][f"menos_35 | {per}"]["neto_med"]
    elig = [k for k in C if ok(C[k], base, "T1")]
    rank = sorted(elig, key=lambda k: -pri(k, "T1")); best = rank[0]; pick = best
    near = [k for k in rank if C[k]["nmax"] < C[best]["nmax"] and pri(k, "T1") >= pri(best, "T1") * (1 - RULE["empate"])]
    if near: pick = sorted(near, key=lambda k: (C[k]["nmax"], -pri(k, "T1")))[0]
    conf = pick != bk and ok(C[pick], base, "T2") and pri(pick, "T2") >= pri(bk, "T2") * (1 + RULE["confirma"])
    return dict(base=bk, mejor_T1=best, elegida=pick, primaria_T1=pri(pick, "T1"), primaria_T2=pri(pick, "T2"), base_T1=pri(bk, "T1"), base_T2=pri(bk, "T2"),
                cumple_T2=bool(ok(C[pick], base, "T2")), confirma=bool(conf), elegibles_T1=len(elig), politicas=len(C), ranking_T1=rank[:8])


def _n(v, d=0):
    return "—" if v is None else f"{v:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def write_md(out, path):
    L = []; A = L.append; V = out["veredicto"]; C = out["politicas"]
    pair = lambda c, e, k, d=0: f"{_n(c['r'][f'{e} | T1'][k], d)} / {_n(c['r'][f'{e} | T2'][k], d)}"
    A("# Experimento 14: escalera de cuentas con una caja de $1.000 — 2026-12-12\n")
    A(f"Regla pre-registrada: `docs/PLAN_2026-12-12_exp13_14.md` (commit `b03b4d1`). Script: `research/mine/exp14_ladder.py`. Caja inicial ${_n(out['B'])}, precio de lista, "
      f"252 días hábiles, {out['NB']} caminos por período y edge, todas las plazas de una política sobre el mismo camino. Cada celda es arranques 2020-22 / 2023-26.\n")
    A("## Veredicto\n")
    if V["elegida"] == V["base"]:
        A("**Sin cambio:** ninguna escalera supera a la plaza única en T1 cumpliendo las restricciones.\n")
    else:
        A(f"- **Elegida en T1:** {V['elegida']}. Neto mediano a 12 meses con −35 %: ${_n(V['primaria_T1'])} en T1 y ${_n(V['primaria_T2'])} en T2.")
        A(f"- **Base (una plaza, experimento 12):** ${_n(V['base_T1'])} / ${_n(V['base_T2'])}.")
        A(f"- **Confirmación en T2:** {'confirma' if V['confirma'] else 'NO confirma'} (restricciones en T2: {'cumple' if V['cumple_T2'] else 'no cumple'}; "
          f"exige superar a la base en al menos {int(100 * RULE['confirma'])} %). {V['elegibles_T1']} de {V['politicas']} políticas cumplen las restricciones en T1.")
        if V["mejor_T1"] != V["elegida"]: A(f"- La mejor de T1 era {V['mejor_T1']}; queda la de menos plazas por la regla de empate (≤ {int(100 * RULE['empate'])} %).")
    A("")
    head = ("| Política | Neto 12 m (mediana) | Neto 12 m (p10) | Sin caja | Año en pérdida | Cobro ≤ 44 d | Plazas vivas al final | Evals por año |\n|---|---|---|---|---|---|---|---|")
    row = lambda k, c, e: (f"| {k} | {pair(c, e, 'neto_med')} | {pair(c, e, 'neto_p10')} | {pair(c, e, 'P_ruina', 1)} % | {pair(c, e, 'P_anio_neg', 1)} % | {pair(c, e, 'p44', 1)} % | "
                           f"{pair(c, e, 'plazas_fin_med')} | {pair(c, e, 'evals_anio', 1)} |")
    order = sorted(C, key=lambda k: -C[k]["r"]["menos_35 | T1"]["neto_med"])
    for e, et in (("menos_35", "edge −35 % (caso de planificación)"), ("completo", "edge completo"), ("cero", "edge cero")):
        A(f"## Todas las políticas: {et}\n"); A(head)
        for k in order: A(row(k, C[k], e))
        A("")
    A("Ordenadas por la métrica primaria en T1. \"Sin caja\" = no queda ninguna plaza viva y la caja no alcanza para una eval de $89.\n")
    if V["elegida"] != V["base"]:
        A("## Elegida contra la base, los tres casos\n")
        A("| Caso | Política | Neto 12 m (mediana) | Neto 12 m (p10) | Neto 12 m (p90) | Sin caja | Año en pérdida | Cobro ≤ 44 d | Día del 1.er cobro |\n|---|---|---|---|---|---|---|---|---|")
        for e, et in (("completo", "Edge completo"), ("menos_35", "Edge −35 %"), ("cero", "Edge cero")):
            for k, kn in ((V["elegida"], "elegida"), (V["base"], "base")):
                c = C[k]
                A(f"| {et} | {kn} | {pair(c, e, 'neto_med')} | {pair(c, e, 'neto_p10')} | {pair(c, e, 'neto_p90')} | {pair(c, e, 'P_ruina', 1)} % | {pair(c, e, 'P_anio_neg', 1)} % | "
                  f"{pair(c, e, 'p44', 1)} % | {pair(c, e, 'dias_med')} |")
        A("")
    A("## Detalle de implementación no escrito en el plan\n")
    A("- Si no queda ninguna plaza viva y la caja alcanza para la eval base, la plaza base vuelve a arrancar al día siguiente. Con una sola plaza no ocurre nunca.")
    A("- Las plazas adicionales se abren de a una por día. Con `K` chico y $1.000 arrancan dos o tres plazas en días seguidos.\n")
    A("## Límites\n")
    A("- Simulación, no resultados reales. La estrategia se diseñó conociendo 2020-26: T2 no es fuera de muestra para el edge, solo para esta elección.")
    A("- Varias cuentas sobre el mismo camino ganan y pierden juntas: la escalera multiplica el resultado, no lo diversifica. Con edge cero la pérdida máxima es la caja.")
    A("- No modela el tope de 10 micros de la 25K fondeada, el VPS, costos mensuales de plataforma ni un cambio de reglas de la firma.")
    A("- Confirmar con Lucid que permite varias cuentas con la misma estrategia automática (límite conocido: 5 fondeadas y 10 cuentas por hogar).\n")
    open(path, "w").write("\n".join(L))


def selftest(NB=1000):
    """La política base tiene que dar los mismos números que el experimento 12 para la plaza elegida."""
    ref = json.load(open(os.path.join(HERE, "exp12_fast_payout.json")))["candidatos"][BASE_ID]["r"]
    out = run(1000.0, NB, grid=GRID[:1]); r = out["politicas"][pid(GRID[0])]["r"]; bad = 0
    for k, a in r.items():
        # evals_anio no se compara: el experimento 12 cuenta las evals de la plaza sin límite de caja y acá solo las realmente compradas
        for m in ("neto_med", "neto_p10", "P_ruina", "p22", "p44", "p66", "P_cobra_12m", "dias_med", "P_anio_neg"):
            x, y = a[m], ref[k][m]
            if abs((x or 0) - (y or 0)) > 1e-6: bad += 1; print("DIFERENCIA", k, m, x, y)
    print("selftest:", "0 diferencias" if not bad else f"{bad} diferencias", "contra exp12_fast_payout.json")
    return bad


if __name__ == "__main__":
    JS = os.path.join(HERE, "exp14_ladder.json")
    if "selftest" in sys.argv: sys.exit(1 if selftest() else 0)
    if "--md" in sys.argv: out = json.load(open(JS))
    else:
        B = float(sys.argv[1]) if len(sys.argv) > 1 else 1000.0; NB = int(sys.argv[2]) if len(sys.argv) > 2 else 1000
        out = run(B, NB)
        json.dump(out, open(JS, "w"), indent=1)
    write_md(out, os.path.join(HERE, "..", "..", "docs", "experimentos", "14_escalera_cuentas.md"))
    print(json.dumps(out["veredicto"], ensure_ascii=False, indent=1)[:1500])
