"""exp12_fast_payout.py (2026-12-12, experimento 12): qué plaza cobra antes con una caja de $1.000.

Regla pre-registrada: docs/PLAN_2026-12-12_exp12.md (commit 5a0857f, antes de correr la grilla).
Reusa objective.seat_flow (flujo de caja diario por plaza) y prop_wf (carrera de la eval por minuto, fondeada diaria) sin cambiar
reglas. Agrega las dos 25K de Lucid con los números de docs/guia/reglas-prop.md y los 18 planes de 50K del relevamiento
(propfirms_2026-10-21.json) con el modelo genérico de fondeada. La caja limitada es bankroll_seat.with_bankroll.

Run (desde research/mine): python3 exp12_fast_payout.py [B=1000] [NB=1000]  -> exp12_fast_payout.json + docs/experimentos/12_cobro_rapido.md
     python3 exp12_fast_payout.py --md   -> solo regenera el informe desde el JSON
"""
import os, sys, json, time, pickle
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
EDGE = {0.0: "completo", 0.35: "menos_35", 1.0: "cero"}
WINS = (22, 44, 66)
RULE = dict(primaria="p44", ruina_35=25.0, ruina_completo=10.0, empate_preset=2.0)

# plaza: firma, lista de evals (nombre, política, mix), contratos de la fondeada, colchón del tope, G de la fondeada, umbrales de retiro,
# mezcla del tope de riesgo, precio de lista, preset = (eval, k, X)
G1 = {
    "Lucid Flex 25K":  ("LucidFlex25K", ("1c",), (1,), 500, 0, (1000, 1500), (150, 4), 89.0, ("1c", 1, 1500)),
    "Lucid Pro 25K":   ("LucidPro25K", ("1c", "2c"), (1,), 500, 0, (500, 1000), (150, 4), 123.0, ("2c", 1, 1000)),
    "Lucid Flex 50K":  ("LucidFlex50K", ("1x8", "2c", "3c", "4c"), (1, 2), 1000, 0, (2500, 4000), (300, 4), 146.0, ("1x8", 1, 4000)),
    "Lucid Pro 50K":   ("LucidPro50K", ("2c", "3c", "4c"), (1, 2), 1000, 1000, (500, 2000), (300, 4), 192.0, ("4c", 1, 2000)),
    "MFFU Rapid 50K":  ("MFFU50K", ("1x8", "2c", "3c"), (1, 2), 2000, 0, (2600, 4100), (300, 4), 157.0, ("1x8", 1, 4100)),
    "Lucid Flex 150K": ("LucidFlex150K", ("4c", "6c"), (2, 3), 1687, 0, (4600, 6000), (300, 4), 285.0, ("6c", 3, 6000)),
}
EVALS = {"1x8": ((0, 1, 1, 0, 0, 0, 0), (0, 8)), "1c": ((0, 1, 1, 0, 0, 0, 0), (0, 4)), "2c": ((0, 2, 2, 0, 0, 0, 0), (0, 4)),
         "3c": ((0, 3, 3, 0, 0, 0, 0), (0, 4)), "4c": ((0, 4, 4, 0, 0, 0, 0), (0, 4)), "6c": ((0, 6, 6, 0, 0, 0, 0), (0, 4))}


def add_firms(P):
    P.FIRMS["LucidFlex25K"] = dict(T=1250.0, D=1000.0, cons=0.5, mind=1, G=560.0, fee=89.0, kmax=1, fund="flex", Q=100.0, cap1=1000.0, npmax=5)
    P.FIRMS["LucidPro25K"] = dict(T=1250.0, D=1000.0, cons=0.0, mind=1, G=0.0, fee=123.0, kmax=2, fund="pro", cap1=1000.0, cap2=1500.0, npmax=5)
    pl = json.load(open(os.path.join(HERE, "propfirms_2026-10-21.json")))["plans_50k"]; out = {}
    for nm, p in pl.items():
        fid = "S:" + nm
        P.FIRMS[fid] = dict(T=float(p["T"]), D=float(p["D"]), cons=float(p["cons"]), mind=max(1, int(p["mind"])), G=0.0 if not p["cons"] else 0.9 * p["cons"] * p["T"],
                            fee=float(p["price"]), act=float(p["act"]), kmax=4, trail=p["trail"], lock=float(p["lock"]), dll=float(p["dll"]), hard=int(p["hard"]),
                            fund="gen", npmax=int(p["funded"]["npmax"]), FF=p["funded"], plan=nm)
        out[nm] = fid
    return out


def add_mix(P, M, cap, m):
    """La mezcla (tope de riesgo cap, multiplicador m) que build_mix no arma: mismas tres líneas que prop_wf.build_mix."""
    if (cap, m) in M: return
    from seats_plan import gold_paths
    days, Pp = pickle.load(open(P.SRC, "rb")); g = gold_paths(days, "Robust")
    a, b, ca, cb = Pp[cap]; cc = ca + m * cb
    LO = a[0] - g[0] + m * b[0] - cc[:, None]; CL = a[1] - g[1] + m * b[1] - cc[:, None]; FIN = a[2] - g[2] + m * b[2] - cc
    M[(cap, m)] = (np.ascontiguousarray(np.minimum(LO, CL)), np.ascontiguousarray(CL), FIN)


def tiers(P, FU, hc, firm, p, capmix):
    """prop_wf.Fund.tiers con la mezcla del tope elegible (las 25K usan $150 por contrato, no $300)."""
    if capmix == (300, 4): return FU.tiers(hc, firm, p)
    F = P.FIRMS[firm]; k, c, G, X, L = p
    rows = [FU.vec(hc, capmix, k, G, L), FU.vec(hc, (0, 4), k, G, L)]
    fi = {"flex": 0, "pro": 1, "mffu": 2}[F["fund"]]
    fp = (fi, float(c), float(X), 1e9, 1, F.get("cap1", 0.0), F.get("cap2", 0.0), F.get("Q", 0.0), F["npmax"], F["D"])
    return np.ascontiguousarray(np.array([r[0] for r in rows])), np.ascontiguousarray(np.array([r[1] for r in rows])), np.array(fp, np.float64)


def stats(flows, nev, B):
    """flows: NB x H de flujo diario sin límite de caja. Devuelve las métricas con caja inicial B."""
    from bankroll_seat import with_bankroll
    NB, H = flows.shape; net = np.zeros(NB); ruin = np.zeros(NB, bool); first = np.full(NB, np.inf); amt = np.full(NB, np.nan)
    for b in range(NB):
        f = flows[b]; net[b], ruin[b], _ = with_bankroll(f, B)
        cash = B + np.cumsum(f); bad = np.nonzero(cash < -1e-9)[0]; lim = int(bad[0]) if len(bad) else H
        pos = np.nonzero(f[:lim] > 0)[0]
        if len(pos): first[b] = pos[0] + 1; amt[b] = f[pos[0]]
    paid = np.isfinite(first)
    r = {f"p{w}": 100 * float((first <= w).mean()) for w in WINS}
    r.update(P_cobra_12m=100 * float(paid.mean()), dias_med=float(np.median(first[paid])) if paid.any() else None,
             primer_cobro_med=float(np.nanmedian(amt)) if paid.any() else None, P_ruina=100 * float(ruin.mean()),
             neto_med=float(np.median(net)), neto_p10=float(np.percentile(net, 10)), neto_media=float(net.mean()),
             P_anio_neg=100 * float((net < 0).mean()), evals_anio=float(np.mean(nev)))
    return r


def candidates(P, plans):
    C = []
    for name, (firm, evs, ks, c, G, Xs, capmix, fee, preset) in G1.items():
        for e in evs:
            for k in ks:
                for X in Xs:
                    C.append(dict(id=f"{name} | eval {e} | fondeada {k}c | retiro {X}", grupo=1, plaza=name, firm=firm, ev=e, pf=(k, c, G, X, 0), capmix=capmix, fee=fee,
                                  preset=(e, k, X) == preset))
    for nm, fid in plans.items():
        for e in ("2c", "3c", "4c"):
            C.append(dict(id=f"{nm} | eval {e} | fondeada 1c | retiro apenas se puede", grupo=2, plaza=nm, firm=fid, ev=e, pf=(1, 0, 0, 0, 0), capmix=(300, 4), fee=P.FIRMS[fid]["fee"], preset=False))
    return C


def run(B=1000.0, NB=1000):
    import objective as O
    P = O.P; plans = add_firms(P)
    days, M, FU, PER = O.setup(); add_mix(P, M, 150, 4); H = O.H
    C = candidates(P, plans); out = {"B": B, "NB": NB, "regla": RULE, "candidatos": {c["id"]: dict(grupo=c["grupo"], plaza=c["plaza"], preset=c["preset"], fee=c["fee"], act=float(P.FIRMS[c["firm"]].get("act", 0.0)), r={}) for c in C}}
    t0 = time.time()
    for hc in P.HC:
        Hm = {m: P.haircut(days, M[m][2], hc) for m in ((0, 4), (0, 8))}
        for per, ii in PER.items():
            rng = np.random.default_rng(20261212)
            paths = [P.boot_idx(ii[0], ii[-1] + 1, H, rng) for _ in range(NB)]
            for c in C:
                F = P.FIRMS[c["firm"]]; pe, mix = EVALS[c["ev"]]
                A = dict(ep=P.ep_of(F, pe), mix=mix, fee=c["fee"], tiers=tiers(P, FU, hc, c["firm"], c["pf"], c["capmix"]), act=float(F.get("act", 0.0)), Hh=Hm[mix])
                flows = np.zeros((NB, H)); nev = np.zeros(NB); mtm = np.zeros(H); ev = np.zeros((O.MAXEV, 5))
                for b, bi in enumerate(paths):
                    mtm[:] = 0; nev[b] = O.run_seat(M, A, bi, 0, H, flows[b], mtm, ev)
                out["candidatos"][c["id"]]["r"][f"{EDGE[hc]} | {per}"] = stats(flows, nev, B)
            print(f"{time.time() - t0:5.0f}s {EDGE[hc]} {per}", flush=True)
    out["veredicto"] = verdict(out)
    return out


def ok(c, per):
    a, b = c["r"][f"menos_35 | {per}"], c["r"][f"completo | {per}"]
    return a["P_ruina"] <= RULE["ruina_35"] and b["P_ruina"] <= RULE["ruina_completo"] and a["neto_med"] > 0


def verdict(out):
    V = {}
    for g in (1, 2):
        cs = {k: c for k, c in out["candidatos"].items() if c["grupo"] == g}
        pri = lambda k, per: cs[k]["r"][f"menos_35 | {per}"][RULE["primaria"]]
        elig = [k for k in cs if ok(cs[k], "T1")]
        if not elig: V[f"grupo{g}"] = dict(elegido=None, motivo="ningún candidato cumple las restricciones en T1"); continue
        rank = sorted(elig, key=lambda k: -pri(k, "T1")); best = rank[0]; pick = best
        if g == 1 and not cs[best]["preset"]:
            near = [k for k in rank if cs[k]["preset"] and pri(best, "T1") - pri(k, "T1") <= RULE["empate_preset"]]
            if near: pick = near[0]
        base = [k for k, c in out["candidatos"].items() if c["plaza"] == "Lucid Flex 50K" and c["preset"]][0]
        base_t2 = out["candidatos"][base]["r"]["menos_35 | T2"][RULE["primaria"]]
        conf = ok(cs[pick], "T2") and pri(pick, "T2") > base_t2
        V[f"grupo{g}"] = dict(mejor_T1=best, elegido=pick, primaria_T1=pri(pick, "T1"), primaria_T2=pri(pick, "T2"), cumple_T2=bool(ok(cs[pick], "T2")), base=base, base_T1=out["candidatos"][base]["r"]["menos_35 | T1"][RULE["primaria"]],
                                base_T2=base_t2, confirma=bool(conf), elegibles_T1=len(elig), candidatos=len(cs), ranking_T1=rank[:8])
    return V


def _n(v, d=0):
    return "—" if v is None else f"{v:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def write_md(out, path):
    L = []; A = L.append; V = out["veredicto"]; C = out["candidatos"]
    pair = lambda c, e, k, d=0: f"{_n(c['r'][f'{e} | T1'][k], d)} / {_n(c['r'][f'{e} | T2'][k], d)}"
    A("# Experimento 12: qué plaza cobra antes con una caja de $1.000 — 2026-12-12\n")
    A(f"Regla pre-registrada: `docs/PLAN_2026-12-12_exp12.md`. Script: `research/mine/exp12_fast_payout.py`. Una plaza, una eval a la vez, caja inicial ${_n(out['B'])}, "
      f"precio de lista, 252 días hábiles, {out['NB']} caminos por período y edge. Cada celda es arranques 2020-22 / 2023-26.\n")
    v = V["grupo1"]
    A("## Veredicto\n")
    if v.get("elegido") is None: A(f"**Sin cambio:** {v['motivo']}.\n")
    else:
        A(f"- **Elegido en T1 (plazas con preset):** {v['elegido']}. Primer cobro en 44 días hábiles o menos con −35 %: {_n(v['primaria_T1'], 1)} % en T1 y {_n(v['primaria_T2'], 1)} % en T2.")
        A(f"- **Base (preset Lucid50K):** {_n(v['base_T1'], 1)} % / {_n(v['base_T2'], 1)} %.")
        A(f"- **Confirmación en T2:** {'confirma' if v['confirma'] else 'NO confirma'} (restricciones en T2: {'cumple' if v['cumple_T2'] else 'no cumple'}). "
          f"{v['elegibles_T1']} de {v['candidatos']} candidatos cumplen las restricciones en T1.")
        if v["mejor_T1"] != v["elegido"]: A(f"- El mejor de T1 era {v['mejor_T1']}; queda el preset por la regla de empate (≤ {RULE['empate_preset']:.0f} puntos).")
    v2 = V["grupo2"]
    if v2.get("elegido"): A(f"- **Relevamiento (condicional, sin confirmar con la firma):** {v2['elegido']}: {_n(v2['primaria_T1'], 1)} % / {_n(v2['primaria_T2'], 1)} %; {'confirma' if v2['confirma'] else 'no confirma'} en T2.")
    A("")
    head = ("| Configuración | Precio | Cobro ≤ 22 d | Cobro ≤ 44 d | Cobro ≤ 66 d | Día del 1.er cobro (mediana) | 1.er cobro $ | Sin caja | Neto 12 m (mediana) | Neto 12 m (p10) | Año en pérdida |\n"
            "|---|---|---|---|---|---|---|---|---|---|---|")
    row = lambda k, c, e: (f"| {k}{' **(preset)**' if c['preset'] else ''} | {_n(c['fee'])}{(' + ' + _n(c['act'])) if c['act'] else ''} | {pair(c, e, 'p22')} % | {pair(c, e, 'p44')} % | {pair(c, e, 'p66')} % | "
                           f"{pair(c, e, 'dias_med')} | {pair(c, e, 'primer_cobro_med')} | {pair(c, e, 'P_ruina')} % | {pair(c, e, 'neto_med')} | {pair(c, e, 'neto_p10')} | {pair(c, e, 'P_anio_neg')} % |")
    for g, title in ((1, "Plazas con preset en NQMaster.cs"), (2, "Planes del relevamiento (condicionales)")):
        cs = {k: c for k, c in C.items() if c["grupo"] == g}
        order = sorted(cs, key=lambda k: -cs[k]["r"]["menos_35 | T1"]["p44"])
        for e, et in (("menos_35", "edge −35 % (caso de planificación)"), ("completo", "edge completo"), ("cero", "edge cero")):
            if g == 2 and e != "menos_35": continue
            A(f"## {title}: {et}\n"); A(head)
            for k in (order if g == 1 else order[:20]): A(row(k, cs[k], e))
            A("")
            if g == 1 and e == "menos_35":
                A("Ordenado por la métrica primaria en T1. \"Sin caja\" = la caja de $1.000 no alcanzó para la eval siguiente dentro de los 12 meses.\n")
    v = V["grupo1"]
    if v.get("elegido"):
        A("## Elegido contra la base, los tres casos\n")
        A("| Caso | Plaza | Cobro ≤ 44 d | Día del 1.er cobro (mediana) | Cobra dentro de 12 m | Sin caja | Neto 12 m (mediana) | Neto 12 m (p10) | Evals por año |\n|---|---|---|---|---|---|---|---|---|")
        for e, et in (("completo", "Edge completo"), ("menos_35", "Edge −35 %"), ("cero", "Edge cero")):
            for k, kn in ((v["elegido"], "elegido"), (v["base"], "base")):
                c = C[k]
                A(f"| {et} | {kn}: {k} | {pair(c, e, 'p44')} % | {pair(c, e, 'dias_med')} | {pair(c, e, 'P_cobra_12m')} % | {pair(c, e, 'P_ruina')} % | {pair(c, e, 'neto_med')} | {pair(c, e, 'neto_p10')} | {pair(c, e, 'evals_anio', 1)} |")
        A("")
        A("El día mediano del primer cobro se calcula solo sobre los caminos que cobran; con edge cero la mayoría no cobra nunca (columna \"Cobra dentro de 12 m\").\n")
    A("## Desvíos respecto del plan\n")
    A("- El plan decía fondeada de 1 y 2 contratos para todas las plazas chicas. En las dos 25K se corrió solo 1 contrato: con 2 el tope de 10 micros de la firma "
      "(que el simulador no modela) se violaría seguido. La fondeada de 25K a 2 contratos queda sin medir.\n")
    A("## Límites\n")
    A("- Simulación, no resultados reales. La estrategia se diseñó conociendo 2020-26: T2 no es fuera de muestra para el edge, solo para esta elección.")
    A("- Reglas de los presets verificadas por web en octubre de 2026; las del relevamiento vienen de resúmenes de terceros. Confirmar precio y reglas antes de pagar.")
    A("- El tope de 10 micros de la 25K fondeada no está modelado: las 25K quedan levemente optimistas.")
    A("- No incluye el VPS ni costos mensuales de plataforma, que salen de la misma caja.")
    A("- Un retiro temprano deja menos colchón: mirar el neto a 12 meses y el p10 al lado de la rapidez.\n")
    open(path, "w").write("\n".join(L))


if __name__ == "__main__":
    JS = os.path.join(HERE, "exp12_fast_payout.json")
    if "--md" in sys.argv: out = json.load(open(JS))        # solo regenera el informe desde el JSON guardado
    else:
        B = float(sys.argv[1]) if len(sys.argv) > 1 else 1000.0; NB = int(sys.argv[2]) if len(sys.argv) > 2 else 1000
        out = run(B, NB)
        json.dump(out, open(JS, "w"), indent=1)
    write_md(out, os.path.join(HERE, "..", "..", "docs", "experimentos", "12_cobro_rapido.md"))
    for g, v in out["veredicto"].items(): print(g, json.dumps(v, ensure_ascii=False)[:900])
