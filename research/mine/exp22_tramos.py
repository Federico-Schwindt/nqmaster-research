"""exp22_tramos.py (2026-12-13): cuentas escalonadas en el plan de campaña (5 Lucid Flex 150K + 3 MFFU Rapid EOD 50K).

Regla pre-registrada: docs/PLAN_2026-12-13_exp22.md (escrita antes de calcular ninguna variante). Motor: objective.py y prop_wf.py
importados sin tocarlos; las mismas operaciones y los mismos caminos del experimento 02. Lo único que cambia es que cada Lucid 150K del
plan puede tener otro tamaño de fondeada y otro umbral de retiro.

  plan_boot   el plan sobre los caminos bootstrap del 02 (rng 4242, 1.000 caminos de 252 + 25 días, mismo orden de sorteo)
  plan_cont   el plan sobre la historia contigua (arranques reales cada 5 días), como objective.contiguous()
  control R   la base de este script = objective_baseline.json (plan, bootstrap y contiguo, 12 celdas) con diferencia <= 1e-6
  control S   objective.selftest() con 0 diferencias

Run (desde research/mine): python3 exp22_tramos.py          -> exp22_tramos.json + docs/experimentos/22_cuentas_escalonadas.md
                           python3 exp22_tramos.py --md     (rearma el informe desde el JSON)
"""
import os, sys, json, time, itertools, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import objective as O
import prop_wf as P

JS = os.path.join(HERE, "exp22_tramos.json"); MD = os.path.join(HERE, "..", "..", "docs", "experimentos", "22_cuentas_escalonadas.md")
NB = 1000; H = O.H; L = H + 25; LO_W, HI_W = 20, H; TOL = 1e-6
BASE_K = (3, 3, 3, 3, 3); BASE_X = (6000.0,) * 5
F1 = (2, 3, 3, 3, 4); F2 = (2, 2, 3, 4, 4); X1 = (4600.0, 5000.0, 6000.0, 7000.0, 8000.0)
VARIANTS = {"Base": (BASE_K, BASE_X), "F1": (F1, BASE_X), "F2": (F2, BASE_X), "X1": (BASE_K, X1), "F1+X1": (F1, X1), "F2+X1": (F2, X1)}
NCHG = {"F1": 1, "F2": 1, "X1": 1, "F1+X1": 2, "F2+X1": 2}
MFFU = ("MFFU 1x8", 3)
HCN = {0.0: "completo", 0.35: "menos_35", 1.0: "cero"}

# reglas de diciembre (condición 6): consistencia 40 %, 3 días, corte 0,9 x 0,4 x 9.000, Flex 150K sin límite diario a $379
P.FIRMS["LucidFlex150K_dic"] = dict(P.FIRMS["LucidFlex150K"], cons=0.4, mind=3, G=0.9 * 0.4 * 9000.0, fee=379.0)


def seat_name(k, X, rules):
    """Registra (una vez) el asiento Lucid con k contratos de fondeada y umbral X; misma eval, colchón y mezcla que la base del 02."""
    firm, fc, fl = ("LucidFlex150K", 215.0, 285.0) if rules == "02" else ("LucidFlex150K_dic", 379.0, 379.0)
    nm = f"L150 6c/{k}c X{X:g} [{rules}]"
    if nm not in O.SEATS:
        O.SEATS[nm] = (firm, (0, 6, 6, 0, 0, 0, 0), (0, 4), (int(k), 1687, 0, float(X), 0), fc, fl)
    return nm


def seat_list(ks, xs, rules="02"):
    """Las 8 cuentas del plan con su día de arranque: Lucid s arranca el día 5*s, MFFU s también (como objective.PLAN)."""
    out = [(seat_name(k, x, rules), 5 * s, True) for s, (k, x) in enumerate(zip(ks, xs))]
    return out + [(MFFU[0], 5 * s, False) for s in range(MFFU[1])]


def run_plan(M, FU, hc, Hm, seats, bi, s0, n):
    """Un camino del plan: flujo y mtm sumados de las 8 cuentas en [s0, s0 + L), neto/12 y días de compra de cada Lucid."""
    flow = np.zeros(L); mtm = np.zeros(L); tot = 0.0; ev_all = []; buys = []
    for name, off, lucid in seats:
        A = O.seat_args(FU, hc, name, Hm); f = np.zeros(n); mm = np.zeros(n); ev = np.zeros((O.MAXEV, 5))
        k = O.run_seat(M, A, bi, s0 + off, H, f, mm, ev)
        flow += f[s0:s0 + L]; mtm += mm[s0:s0 + L]; tot += f.sum() / 12.0; ev_all.append(ev[:k].copy())
        if lucid: buys.append(set((ev[:k, 0].astype(int) - s0).tolist()))
    return flow, mtm, tot, np.concatenate(ev_all), buys


def sync_pairs(buys):
    """Fracción de pares de cuentas Lucid que compran una eval el mismo día al menos una vez dentro de la ventana [20, 252)."""
    w = [{d for d in b if LO_W <= d < HI_W} for b in buys]; pr = list(itertools.combinations(range(len(w)), 2))
    return float(np.mean([1.0 if (w[i] & w[j]) else 0.0 for i, j in pr]))


def summarize(flows, mtms, tots, evs, syncs):
    nev = [len(e) for e in evs]; evp = [np.vstack([e, np.zeros((1, 5))]) for e in evs]
    r = dict(med_mes=float(np.median(tots)), p10_mes=float(np.percentile(tots, 10)), p90_mes=float(np.percentile(tots, 90)), P_anio_neg=100 * float((tots < 0).mean()))
    rw = O.metrics(flows, mtms, evp, nev, LO_W, HI_W)
    for k in ("neg60", "neg60_mtm", "evals_anio", "evals_perdidas_mes", "cuentas_perdidas_mes", "retiros_anio", "aprobacion", "dias_aprobar"):
        r[k] = rw[k]
    r["neg60_camino"] = [100 * O.neg_windows(f, LO_W, HI_W)[0] for f in flows]
    r["sync_pares"] = 100 * float(np.mean(syncs)); r["n_caminos"] = int(len(flows))
    return r


def plan_boot(days, M, FU, PER, configs):
    """configs: {nombre: seats}. Mismos caminos que objective.baseline() para el plan (rng 4242, hc por fuera, período por dentro)."""
    rng = np.random.default_rng(4242); out = {c: {} for c in configs}
    for hc in P.HC:
        Hm = {m: P.haircut(days, M[m][2], hc) for m in ((0, 4), (0, 8))}
        for per, ii in PER.items():
            paths = [P.boot_idx(ii[0], ii[-1] + 1, L, rng) for _ in range(NB)]
            for c, seats in configs.items():
                flows = np.zeros((NB, L)); mtms = np.zeros((NB, L)); tots = np.zeros(NB); evs = []; syncs = []
                for b, bi in enumerate(paths):
                    flows[b], mtms[b], tots[b], e, buys = run_plan(M, FU, hc, Hm, seats, bi, 0, L); evs.append(e); syncs.append(sync_pairs(buys))
                out[c][f"{HCN[hc]} | {per}"] = summarize(flows, mtms, tots, evs, syncs)
            print(f"  boot {HCN[hc]:8s} {per} listo", flush=True)
    return out


def plan_cont(days, M, FU, PER, configs):
    n = len(days); idx = np.arange(n, dtype=np.int64); out = {c: {} for c in configs}
    for hc in P.HC:
        Hm = {m: P.haircut(days, M[m][2], hc) for m in ((0, 4), (0, 8))}
        for per, ii in PER.items():
            starts = np.arange(ii[0], ii[-1] + 2 - L, 5)
            for c, seats in configs.items():
                flows = np.zeros((len(starts), L)); mtms = np.zeros((len(starts), L)); tots = np.zeros(len(starts)); evs = []; syncs = []
                for b, s0 in enumerate(starts):
                    flows[b], mtms[b], tots[b], e, buys = run_plan(M, FU, hc, Hm, seats, idx, int(s0), n); evs.append(e); syncs.append(sync_pairs(buys))
                out[c][f"{HCN[hc]} | {per}"] = summarize(flows, mtms, tots, evs, syncs)
    return out


def control_R(boot, cont):
    J = json.load(open(os.path.join(HERE, "objective_baseline.json"))); mx = 0.0; cells = 0
    for src, mine in (("plan", boot), ("plan_contiguo", cont)):
        for hc in P.HC:
            for per in ("T1", "T2"):
                ref = J[src][f"5 L150 + 3 MFFU | hc{hc} | {per} | coupon"]; got = mine[f"{HCN[hc]} | {per}"]; cells += 1
                for k in ("med_mes", "p10_mes", "neg60"): mx = max(mx, abs(ref[k] - got[k]))
    return dict(celdas=cells, metricas=3 * cells, max_dif=mx, ok=bool(mx <= TOL and cells == 12))


def restrictions(c, b, per):
    a = c[f"menos_35 | {per}"]["med_mes"] >= 0.95 * b[f"menos_35 | {per}"]["med_mes"]
    bb = c[f"completo | {per}"]["p10_mes"] >= 1600.0
    z = b[f"cero | {per}"]["med_mes"]; cc = c[f"cero | {per}"]["med_mes"] >= z - 0.05 * abs(z)
    return dict(a=bool(a), b=bool(bb), c=bool(cc), ok=bool(a and bb and cc))


def m2avg(r, per):
    return 0.5 * (r[f"completo | {per}"]["neg60"] + r[f"menos_35 | {per}"]["neg60"])


def select(boot):
    b = boot["Base"]; ok = {v: restrictions(boot[v], b, "T1") for v in NCHG}; q = [v for v in NCHG if ok[v]["ok"]]
    if not q: return None, ok
    best = min(m2avg(boot[v], "T1") for v in q); near = [v for v in q if m2avg(boot[v], "T1") <= best + 0.5]
    mc = min(NCHG[v] for v in near); near = [v for v in near if NCHG[v] == mc]
    pick = min(near, key=lambda v: m2avg(boot[v], "T1"))
    if pick.startswith("F2") and pick.replace("F2", "F1") in near: pick = pick.replace("F2", "F1")
    return pick, ok


def verdict(boot, cont, rev_cont, dic_cont, pick):
    b, bc = boot["Base"], cont["Base"]; c, cc = boot[pick], cont[pick]; V = {}
    d1 = {e: bc[f"{e} | T2"]["neg60"] - cc[f"{e} | T2"]["neg60"] for e in ("completo", "menos_35")}
    V["1"] = dict(mejora_contiguo=d1, ok=bool(all(v >= 3.0 for v in d1.values())))
    d2 = {e: b[f"{e} | T2"]["neg60"] - c[f"{e} | T2"]["neg60"] for e in ("completo", "menos_35")}
    share = {e: 100 * float(np.mean(np.array(c[f"{e} | T2"]["neg60_camino"]) <= np.array(b[f"{e} | T2"]["neg60_camino"]) + 1e-12)) for e in ("completo", "menos_35")}
    V["2"] = dict(mejora_bootstrap=d2, caminos_no_peores=share, ok=bool(all(v >= 1.0 for v in d2.values()) and all(v >= 60.0 for v in share.values())))
    V["3"] = dict(restricciones_T2=restrictions(c, b, "T2")); V["3"]["ok"] = V["3"]["restricciones_T2"]["ok"]
    V["4"] = dict(sync_base=b["completo | T2"]["sync_pares"], sync_cand=c["completo | T2"]["sync_pares"]); V["4"]["ok"] = bool(V["4"]["sync_cand"] < V["4"]["sync_base"])
    d5 = {e: bc[f"{e} | T2"]["neg60"] - rev_cont[f"{e} | T2"]["neg60"] for e in ("completo", "menos_35")}
    V["5"] = dict(mejora_contiguo_orden_inverso=d5, ok=bool(all(v > 0 for v in d5.values())))
    d6 = {e: dic_cont["Base"][f"{e} | T2"]["neg60"] - dic_cont[pick][f"{e} | T2"]["neg60"] for e in ("completo", "menos_35")}
    V["6"] = dict(mejora_contiguo_reglas_dic=d6, ok=bool(all(v >= 1.5 for v in d6.values())))
    V["acepta"] = bool(all(V[k]["ok"] for k in "123456"))
    return V


def strip(r):
    return {k: v for k, v in r.items() if k != "neg60_camino"}


def run():
    t0 = time.time(); nb = O.selftest(50); S = dict(objective_selftest_diferencias=int(nb), ok=bool(nb == 0))
    days, M, FU, PER = O.setup()
    cfg = {v: seat_list(ks, xs) for v, (ks, xs) in VARIANTS.items()}
    print("bootstrap...", flush=True); boot = plan_boot(days, M, FU, PER, cfg)
    print("contiguo...", flush=True); cont = plan_cont(days, M, FU, PER, cfg)
    R = control_R(boot["Base"], cont["Base"]); print("control R", R, "| control S", S, flush=True)
    pick, okT1 = select(boot)
    rev_cont = dic_cont = None; V = None
    if pick is not None:
        ks, xs = VARIANTS[pick]
        rev_cont = plan_cont(days, M, FU, PER, {"rev": seat_list(ks[::-1], xs[::-1])})["rev"]
        dic_cont = plan_cont(days, M, FU, PER, {"Base": seat_list(BASE_K, BASE_X, "dic"), pick: seat_list(ks, xs, "dic")})
        V = verdict(boot, cont, rev_cont, dic_cont, pick)
    out = dict(plan="docs/PLAN_2026-12-13_exp22.md", NB=NB, variantes={v: dict(contratos=list(ks), retiro=list(xs)) for v, (ks, xs) in VARIANTS.items()},
               controles=dict(R=R, S=S), restricciones_T1=okT1, elegida=pick,
               m2_promedio_T1={v: m2avg(boot[v], "T1") for v in VARIANTS},
               boot={v: {k: strip(r) for k, r in d.items()} for v, d in boot.items()}, cont={v: {k: strip(r) for k, r in d.items()} for v, d in cont.items()},
               orden_inverso=None if rev_cont is None else {k: strip(r) for k, r in rev_cont.items()},
               reglas_dic=None if dic_cont is None else {v: {k: strip(r) for k, r in d.items()} for v, d in dic_cont.items()},
               veredicto=V, segundos=round(time.time() - t0, 1))
    if not (R["ok"] and S["ok"]): out["veredicto"] = dict(acepta=False, nota="controles R/S fallan: no se lee ninguna variante")
    return out


def n(x, d=0):
    s = f"{x:,.{d}f}"; return s.replace(",", "X").replace(".", ",").replace("X", ".")


def write_md(o):
    A = []; a = A.append; V = o["veredicto"] or {}; pick = o["elegida"]
    a("# Experimento 22: cuentas escalonadas en el plan de Lucid 150K — 2026-12-13\n")
    a("Regla pre-registrada: `docs/PLAN_2026-12-13_exp22.md`. Script: `research/mine/exp22_tramos.py` → `research/mine/exp22_tramos.json`. Motor: `objective.py` y `prop_wf.py` sin tocar; mismas operaciones y mismos caminos que el experimento 02. Plan: 5 Lucid Flex 150K + 3 MFFU Rapid EOD 50K, arranques cada 5 días. Cada celda es T1 / T2 (arranques 2020-22 / 2023-26). Es una simulación: no promete ingresos.\n")
    R, S = o["controles"]["R"], o["controles"]["S"]
    a(f"**Controles:** R (la base de este script contra `objective_baseline.json`, {R['celdas']} celdas, {R['metricas']} métricas): diferencia máxima {R['max_dif']:.2g}, {'pasa' if R['ok'] else 'FALLA'}. S (`objective.selftest`): {S['objective_selftest_diferencias']} diferencias, {'pasa' if S['ok'] else 'FALLA'}.\n")
    a("## Veredicto\n")
    if pick is None: a("**Sin cambio:** ninguna variante cumple las restricciones en T1.\n")
    else:
        a(f"Elegida en T1: **{pick}** (contratos {o['variantes'][pick]['contratos']}, retiro {[int(x) for x in o['variantes'][pick]['retiro']]}). "
          + ("**Cambio: cuentas escalonadas.**" if V.get("acepta") else "**Sin cambio.** Falla: " + ", ".join(f"condición {k}" for k in "123456" if not V[k]["ok"]) + ".") + "\n")
        a("| Condición (T2) | Detalle | Cumple |\n|---|---|---|")
        f2 = lambda d: " / ".join(f"{n(v, 1)}" for v in d.values())
        a(f"| 1. M2 contiguo mejora ≥ 3,0 puntos (completo / −35 %) | {f2(V['1']['mejora_contiguo'])} | {'sí' if V['1']['ok'] else 'no'} |")
        a(f"| 2. M2 bootstrap mejora ≥ 1,0 y ≥ 60 % de caminos no peores | {f2(V['2']['mejora_bootstrap'])} · {f2(V['2']['caminos_no_peores'])} % | {'sí' if V['2']['ok'] else 'no'} |")
        r3 = V["3"]["restricciones_T2"]; a(f"| 3. Restricciones en T2 (ingreso −35 % ≥ 95 %, p10 ≥ 1.600, edge cero) | a {'sí' if r3['a'] else 'no'} · b {'sí' if r3['b'] else 'no'} · c {'sí' if r3['c'] else 'no'} | {'sí' if V['3']['ok'] else 'no'} |")
        a(f"| 4. Mecanismo: pares de Lucid que compran el mismo día | base {n(V['4']['sync_base'], 1)} % → {n(V['4']['sync_cand'], 1)} % | {'sí' if V['4']['ok'] else 'no'} |")
        a(f"| 5. Orden inverso de cuentas: mejora de M2 contiguo > 0 | {f2(V['5']['mejora_contiguo_orden_inverso'])} | {'sí' if V['5']['ok'] else 'no'} |")
        a(f"| 6. Reglas de diciembre: mejora de M2 contiguo ≥ 1,5 | {f2(V['6']['mejora_contiguo_reglas_dic'])} | {'sí' if V['6']['ok'] else 'no'} |\n")
    if pick is not None and not V.get("acepta"):
        b, c = o["boot"], o["cont"]
        d = lambda src, v, e, t, k: src[v][f"{e} | {t}"][k]
        a("## Lectura\n")
        a(f"Escalonar los contratos sí hace lo que buscaba en el remuestreo: los pares de Lucid que compran el mismo día bajan "
          f"({n(V['4']['sync_base'], 1)} % → {n(V['4']['sync_cand'], 1)} % en T2) y el M2 bootstrap mejora alrededor de un punto. Pero en la historia "
          f"contigua, que es lo que de verdad pasó, el M2 casi no se mueve ({n(d(c, 'Base', 'completo', 'T2', 'neg60'), 1)} % → "
          f"{n(d(c, pick, 'completo', 'T2', 'neg60'), 1)} % con el edge completo; {n(d(c, 'Base', 'menos_35', 'T2', 'neg60'), 1)} % → "
          f"{n(d(c, pick, 'menos_35', 'T2', 'neg60'), 1)} % con −35 %), y con edge cero se pierde más en T2 (mediana "
          f"{n(d(b, 'Base', 'cero', 'T2', 'med_mes'))} → {n(d(b, pick, 'cero', 'T2', 'med_mes'))} $/mes en el bootstrap). Con −35 % la mejora contigua es negativa "
          "en las tres lecturas (principal, orden inverso y reglas de diciembre). Lectura (no medida aparte): las rachas negativas del plan vienen de semanas malas que golpean a "
          "todas las cuentas a la vez, y repartir el tamaño entre cuentas no las separa. Se queda la base.\n")
    a("## Elección en T1 (bootstrap)\n")
    a("| Variante | Contratos | Retiro | M2 promedio (completo y −35 %) | Restricciones a · b · c |\n|---|---|---|---|---|")
    for v in VARIANTS:
        rs = o["restricciones_T1"].get(v); rr = "—" if rs is None else " · ".join("sí" if rs[k] else "no" for k in "abc")
        a(f"| {v} | {o['variantes'][v]['contratos']} | {[int(x) for x in o['variantes'][v]['retiro']]} | {n(o['m2_promedio_T1'][v], 1)} % | {rr} |")
    a("")
    for src, tit in (("boot", "Bootstrap (1.000 caminos)"), ("cont", "Historia contigua (arranques reales cada 5 días)")):
        a(f"## Tres casos del plan: {tit}\n")
        a("| Variante | Edge | Mediana $/mes | p10 $/mes | M2 % | P(año en pérdida) % | Evals perdidas/mes | Pares que compran el mismo día % |\n|---|---|---|---|---|---|---|---|")
        for v in VARIANTS:
            for e, en in (("completo", "completo"), ("menos_35", "−35 %"), ("cero", "cero")):
                r1, r2 = o[src][v][f"{e} | T1"], o[src][v][f"{e} | T2"]
                a(f"| {v} | {en} | {n(r1['med_mes'])} / {n(r2['med_mes'])} | {n(r1['p10_mes'])} / {n(r2['p10_mes'])} | {n(r1['neg60'], 1)} / {n(r2['neg60'], 1)} | {n(r1['P_anio_neg'], 1)} / {n(r2['P_anio_neg'], 1)} | {n(r1['evals_perdidas_mes'], 2)} / {n(r2['evals_perdidas_mes'], 2)} | {n(r1['sync_pares'], 1)} / {n(r2['sync_pares'], 1)} |")
        a("")
    if o.get("reglas_dic"):
        a("## Reglas de diciembre (condición 6, historia contigua)\n")
        a("Consistencia 40 %, 3 días mínimos, corte del día 3.240, $379 por eval; igual en la base y en la elegida.\n")
        a("| Variante | Edge | Mediana $/mes | p10 $/mes | M2 % |\n|---|---|---|---|---|")
        for v, d in o["reglas_dic"].items():
            for e, en in (("completo", "completo"), ("menos_35", "−35 %"), ("cero", "cero")):
                r1, r2 = d[f"{e} | T1"], d[f"{e} | T2"]
                a(f"| {v} | {en} | {n(r1['med_mes'])} / {n(r2['med_mes'])} | {n(r1['p10_mes'])} / {n(r2['p10_mes'])} | {n(r1['neg60'], 1)} / {n(r2['neg60'], 1)} |")
        a("")
    a("## Cómo repetirlo\n\n```bash\ncd research/mine\npython3 exp22_tramos.py        # JSON + este informe\npython3 exp22_tramos.py --md   # rearma el informe desde el JSON\n```\n")
    a(f"Corrida completa: {n(o['segundos'])} s.")
    open(MD, "w", encoding="utf-8").write("\n".join(A) + "\n")


if __name__ == "__main__":
    if "--md" in sys.argv: o = json.load(open(JS))
    else:
        o = run(); json.dump(o, open(JS, "w"), indent=1, ensure_ascii=False)
    write_md(o); print(json.dumps(dict(controles=o["controles"], elegida=o["elegida"], veredicto=o["veredicto"]), indent=1, ensure_ascii=False)[:3000])
