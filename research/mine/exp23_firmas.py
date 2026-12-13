"""exp23_firmas.py (2026-12-13): módulos distintos por firma a 1× en el plan de campaña (5 Lucid Flex 150K + 3 MFFU Rapid EOD 50K).

Regla pre-registrada: docs/PLAN_2026-12-13_exp23.md (escrita antes de calcular ningún brazo). Motor: objective.py y prop_wf.py importados
sin tocarlos. Los caminos de cada conjunto de módulos (U, Q, C) los arma exp23_paths.py con el código de acct_2027.build() filtrando los
módulos antes de conflict_filter; acá se convierten en la mezcla de la campaña exactamente como prop_wf.build_mix().

  A0 = Lucid U / MFFU U (base)   A1 = U / Q   A2 = Q / C   A3 = U / C
  control R0  build_mix de este script sobre acct2027_paths.pkl = prop_wf_mix.pkl (diferencia 0)
  control R2  A0 de este script = objective_baseline.json (plan, bootstrap y contiguo, 12 celdas) con diferencia <= 1e-6
  control S   objective.selftest() con 0 diferencias
  (R1 y R3, la reconstrucción y la partición, salen de exp23_paths.py y se leen de su salida)

Run (desde research/mine): python3 exp23_firmas.py        -> exp23_firmas.json + docs/experimentos/23_modulos_por_firma.md
                           python3 exp23_firmas.py --md   (rearma el informe desde el JSON)
"""
import os, sys, json, time, pickle, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import objective as O
import prop_wf as P

JS = os.path.join(HERE, "exp23_firmas.json"); MD = os.path.join(HERE, "..", "..", "docs", "experimentos", "23_modulos_por_firma.md")
SUBDIR = os.path.join(HERE, "..", "tmp", "scratch_exp23")
NB = 1000; H = O.H; L = H + 25; LO_W, HI_W = 20, H; TOL = 1e-6
ARMS = {"A0": ("U", "U"), "A1": ("U", "Q"), "A2": ("Q", "C"), "A3": ("U", "C")}
ORDER = ("A1", "A3", "A2")                     # desempate: el que cambia menos
HCN = {0.0: "completo", 0.35: "menos_35", 1.0: "cero"}
MIXES = ((0, 4), (0, 8), (300, 4))
LUC, MFF = "L150 6c/3c", "MFFU 1x8"

# reglas de diciembre (condición 5): consistencia 40 %, 3 días, corte 0,9 x 0,4 x 9.000, Flex 150K sin límite diario a $379 (como el 22)
P.FIRMS["LucidFlex150K_dic"] = dict(P.FIRMS["LucidFlex150K"], cons=0.4, mind=3, G=0.9 * 0.4 * 9000.0, fee=379.0)
O.SEATS["L150 6c/3c [dic]"] = ("LucidFlex150K_dic", (0, 6, 6, 0, 0, 0, 0), (0, 4), (3, 1687, 0, 6000.0, 0), 379.0, 379.0)


def subset_paths(name):
    return pickle.load(open(os.path.join(SUBDIR, f"acct2027_paths_{name}.pkl"), "rb"))


def mix_of(days, Pc, g, extra=0.0):
    """prop_wf.build_mix() sobre otros caminos; extra = ticks por lado de más (4 = estrés), restados como el tick extra de prop_wf."""
    M = {}
    for cap, m in MIXES:
        a, b, ca, cb = Pc[cap]; cc = (1.0 + extra) * (ca + m * cb)
        LO = a[0] - g[0] + m * b[0] - cc[:, None]; CL = a[1] - g[1] + m * b[1] - cc[:, None]; FIN = a[2] - g[2] + m * b[2] - cc
        M[(cap, m)] = (np.ascontiguousarray(np.minimum(LO, CL)), np.ascontiguousarray(CL), FIN)
    return M


def control_R0(days, g):
    """El build_mix de este script sobre el caché de la campaña tiene que dar el prop_wf_mix.pkl en uso, al bit."""
    d0, P0 = pickle.load(open(P.SRC, "rb")); d1, M1 = P.build_mix(); M = mix_of(np.asarray(d0), P0, g); mx = 0.0
    for k in MIXES:
        for x, y in zip(M[k], M1[k]): mx = max(mx, float(np.max(np.abs(x - y))))
    return dict(max_dif=mx, dias_iguales=bool(np.array_equal(np.asarray(d0), d1)), ok=bool(mx == 0.0 and np.array_equal(np.asarray(d0), d1)))


class World:
    """Mezclas y vectores de fondeada por conjunto (U, Q, C), con o sin estrés de costos."""
    def __init__(s, days, g, extra=0.0):
        s.days = days; s.M = {}; s.FU = {}
        for nm in ("U", "Q", "C"):
            d, Pc = subset_paths(nm)
            assert np.array_equal(np.asarray(d), days), nm
            s.M[nm] = mix_of(days, Pc, g, extra); s.FU[nm] = P.Fund(days, s.M[nm])
    def hm(s, nm, hc):
        return {m: P.haircut(s.days, s.M[nm][m][2], hc) for m in ((0, 4), (0, 8))}


def seats_of(arm, luc=LUC):
    lu, mf = ARMS[arm]
    return [(luc, 5 * s, True, lu) for s in range(5)] + [(MFF, 5 * s, False, mf) for s in range(3)]


def run_plan(W, hc, HM, seats, bi, s0, n):
    """Un camino del plan: flujo y mtm de las 8 cuentas en [s0, s0 + L), neto/12, eventos y flujo por firma (Lucid, MFFU)."""
    flow = np.zeros(L); mtm = np.zeros(L); fl = np.zeros(L); fm = np.zeros(L); tot = 0.0; ev_all = []
    for name, off, lucid, sub in seats:
        A = O.seat_args(W.FU[sub], hc, name, HM[sub]); f = np.zeros(n); mm = np.zeros(n); ev = np.zeros((O.MAXEV, 5))
        k = O.run_seat(W.M[sub], A, bi, s0 + off, H, f, mm, ev)
        w = f[s0:s0 + L]; flow += w; mtm += mm[s0:s0 + L]; tot += f.sum() / 12.0; ev_all.append(ev[:k].copy())
        if lucid: fl += w
        else: fm += w
    return flow, mtm, tot, np.concatenate(ev_all), fl, fm


def firm_corr(fl, fm):
    """Correlación de la caja de 21 días entre el bloque Lucid y el de MFFU dentro de la ventana [20, 252) (11 bloques)."""
    nb = (HI_W - LO_W) // 21
    a = fl[LO_W:LO_W + 21 * nb].reshape(nb, 21).sum(1); b = fm[LO_W:LO_W + 21 * nb].reshape(nb, 21).sum(1)
    if a.std() == 0 or b.std() == 0: return np.nan
    return float(np.corrcoef(a, b)[0, 1])


def summarize(flows, mtms, tots, evs, corrs):
    nev = [len(e) for e in evs]; evp = [np.vstack([e, np.zeros((1, 5))]) for e in evs]
    r = dict(med_mes=float(np.median(tots)), p10_mes=float(np.percentile(tots, 10)), p90_mes=float(np.percentile(tots, 90)), P_anio_neg=100 * float((tots < 0).mean()))
    rw = O.metrics(flows, mtms, evp, nev, LO_W, HI_W)
    for k in ("neg60", "neg60_mtm", "evals_anio", "evals_perdidas_mes", "cuentas_perdidas_mes", "retiros_anio", "aprobacion", "dias_aprobar"):
        r[k] = rw[k]
    r["neg60_camino"] = [100 * O.neg_windows(f, LO_W, HI_W)[0] for f in flows]
    c = np.array(corrs, float); r["corr_firmas"] = float(np.nanmedian(c)) if np.isfinite(c).any() else None
    r["corr_validos"] = int(np.isfinite(c).sum()); r["n_caminos"] = int(len(flows))
    return r


def plan_boot(W, PER, configs):
    """Mismos caminos que objective.baseline() para el plan: rng 4242, hc por fuera, período por dentro, 1.000 caminos de 252 + 25 días."""
    rng = np.random.default_rng(4242); out = {c: {} for c in configs}
    for hc in P.HC:
        HM = {nm: W.hm(nm, hc) for nm in ("U", "Q", "C")}
        for per, ii in PER.items():
            paths = [P.boot_idx(ii[0], ii[-1] + 1, L, rng) for _ in range(NB)]
            for c, seats in configs.items():
                flows = np.zeros((NB, L)); mtms = np.zeros((NB, L)); tots = np.zeros(NB); evs = []; corrs = []
                for b, bi in enumerate(paths):
                    flows[b], mtms[b], tots[b], e, fl, fm = run_plan(W, hc, HM, seats, bi, 0, L); evs.append(e); corrs.append(firm_corr(fl, fm))
                out[c][f"{HCN[hc]} | {per}"] = summarize(flows, mtms, tots, evs, corrs)
            print(f"  boot {HCN[hc]:8s} {per} listo", flush=True)
    return out


def plan_cont(W, PER, configs):
    n = len(W.days); idx = np.arange(n, dtype=np.int64); out = {c: {} for c in configs}
    for hc in P.HC:
        HM = {nm: W.hm(nm, hc) for nm in ("U", "Q", "C")}
        for per, ii in PER.items():
            starts = np.arange(ii[0], ii[-1] + 2 - L, 5)
            for c, seats in configs.items():
                flows = np.zeros((len(starts), L)); mtms = np.zeros((len(starts), L)); tots = np.zeros(len(starts)); evs = []; corrs = []
                for b, s0 in enumerate(starts):
                    flows[b], mtms[b], tots[b], e, fl, fm = run_plan(W, hc, HM, seats, idx, int(s0), n); evs.append(e); corrs.append(firm_corr(fl, fm))
                out[c][f"{HCN[hc]} | {per}"] = summarize(flows, mtms, tots, evs, corrs)
    return out


def control_R2(boot, cont):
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
    b = boot["A0"]; ok = {v: restrictions(boot[v], b, "T1") for v in ORDER}; q = [v for v in ORDER if ok[v]["ok"]]
    if not q: return None, ok
    best = min(m2avg(boot[v], "T1") for v in q)
    return next(v for v in ORDER if v in q and m2avg(boot[v], "T1") <= best + 0.5), ok


def verdict(boot, cont, dic_cont, st_cont, pick):
    b, bc = boot["A0"], cont["A0"]; c, cc = boot[pick], cont[pick]; V = {}; E = ("completo", "menos_35")
    d1 = {e: bc[f"{e} | T2"]["neg60"] - cc[f"{e} | T2"]["neg60"] for e in E}
    V["1"] = dict(mejora_contiguo=d1, ok=bool(all(v >= 3.0 for v in d1.values())))
    d2 = {e: b[f"{e} | T2"]["neg60"] - c[f"{e} | T2"]["neg60"] for e in E}
    share = {e: 100 * float(np.mean(np.array(c[f"{e} | T2"]["neg60_camino"]) <= np.array(b[f"{e} | T2"]["neg60_camino"]) + 1e-12)) for e in E}
    strict = {e: 100 * float(np.mean(np.array(c[f"{e} | T2"]["neg60_camino"]) < np.array(b[f"{e} | T2"]["neg60_camino"]) - 1e-12)) for e in E}   # informativo (revisión del 22), no es condición
    V["2"] = dict(mejora_bootstrap=d2, caminos_no_peores=share, caminos_estrictamente_mejores=strict, ok=bool(all(v >= 1.0 for v in d2.values()) and all(v >= 60.0 for v in share.values())))
    V["3"] = dict(restricciones_T2=restrictions(c, b, "T2")); V["3"]["ok"] = V["3"]["restricciones_T2"]["ok"]
    cb_, cc_ = b["completo | T2"]["corr_firmas"], c["completo | T2"]["corr_firmas"]
    V["4"] = dict(corr_base=cb_, corr_cand=cc_, ok=bool(cb_ is not None and cc_ is not None and cb_ - cc_ >= 0.20))
    d5 = {e: dic_cont["A0"][f"{e} | T2"]["neg60"] - dic_cont[pick][f"{e} | T2"]["neg60"] for e in E}
    V["5"] = dict(mejora_contiguo_reglas_dic=d5, ok=bool(all(v >= 1.5 for v in d5.values())))
    d6 = st_cont["A0"]["completo | T2"]["neg60"] - st_cont[pick]["completo | T2"]["neg60"]
    V["6"] = dict(mejora_contiguo_estres=d6, ok=bool(d6 >= 1.5))
    V["acepta"] = bool(all(V[k]["ok"] for k in "123456"))
    return V


def strip(r):
    return {k: v for k, v in r.items() if k != "neg60_camino"}


def run():
    from seats_plan import gold_paths
    t0 = time.time(); nb = O.selftest(50); S = dict(objective_selftest_diferencias=int(nb), ok=bool(nb == 0))
    days, _, _, PER = O.setup(); g = gold_paths(days, "Robust")
    R0 = control_R0(days, g); print("control R0", R0, "| control S", S, flush=True)
    W = World(days, g)
    cfg = {a: seats_of(a) for a in ARMS}
    print("bootstrap...", flush=True); boot = plan_boot(W, PER, cfg)
    print("contiguo...", flush=True); cont = plan_cont(W, PER, cfg)
    R2 = control_R2(boot["A0"], cont["A0"]); print("control R2", R2, flush=True)
    pick, okT1 = select(boot); V = dic_cont = st_cont = None
    if pick is not None:
        dic_cont = plan_cont(W, PER, {a: seats_of(a, "L150 6c/3c [dic]") for a in ("A0", pick)})
        Ws = World(days, g, extra=4.0); st_cont = plan_cont(Ws, PER, {a: seats_of(a) for a in ("A0", pick)})
        V = verdict(boot, cont, dic_cont, st_cont, pick)
    R13 = None
    p13 = os.path.join(HERE, "exp23_paths.json")
    if os.path.exists(p13): R13 = json.load(open(p13))
    out = dict(plan="docs/PLAN_2026-12-13_exp23.md", NB=NB, brazos={a: dict(lucid=l, mffu=m) for a, (l, m) in ARMS.items()},
               controles=dict(R0=R0, R2=R2, S=S, R1_R3=R13), restricciones_T1=okT1, elegido=pick,
               m2_promedio_T1={a: m2avg(boot[a], "T1") for a in ARMS},
               boot={a: {k: strip(r) for k, r in d.items()} for a, d in boot.items()}, cont={a: {k: strip(r) for k, r in d.items()} for a, d in cont.items()},
               reglas_dic=None if dic_cont is None else {a: {k: strip(r) for k, r in d.items()} for a, d in dic_cont.items()},
               estres=None if st_cont is None else {a: {k: strip(r) for k, r in d.items()} for a, d in st_cont.items()},
               veredicto=V, segundos=round(time.time() - t0, 1))
    ok13 = bool(R13 and R13.get("R1", {}).get("ok") and R13.get("R3", {}).get("ok"))
    if not (R0["ok"] and R2["ok"] and S["ok"] and ok13):
        out["veredicto"] = dict(acepta=False, nota="algún control (R0, R1, R2, R3, S) falla: no se lee ningún brazo")
    return out


def n(x, d=0):
    s = f"{x:,.{d}f}"; return s.replace(",", "X").replace(".", ",").replace("X", ".")


LECTURA = (                                    # escrita después de leer el resultado y corregida tras la revisión adversarial, sin tocar las cifras
    "El brazo elegido en T1 (A1: Lucid con los 23 módulos y MFFU sin los siete de C) casi no cambia el plan. Q conserva el 79 % "
    "de las operaciones de U, la correlación mensual Lucid–MFFU baja de 0,57 a 0,52 (hacía falta bajar 0,20) y el M2 contiguo en T2 "
    "mejora 0,4 puntos con edge completo y empeora 0,7 con −35 %. El 85,6 % y el 88,5 % de caminos «no peores» de la condición 2 son "
    "casi todos empates: los estrictamente mejores son 5,5 % y 11,6 %.\n\n"
    "A2 y A3 no prueban el mecanismo. Con el conjunto C las MFFU casi no operan: C rinde unos $12,6 por día y contrato, contra $96 de Q. "
    "En la historia contigua de 2020-22 aprueban 28 de 84 evals, no pierden ninguna, no cobran nada y en 56 la eval sigue abierta al "
    "final; entre los días 20 y 252 su caja es cero en todos los caminos, por eso la correlación sale «—». En el bootstrap la caja de "
    "MFFU es cero en 751 de 1.000 caminos de T1, y la correlación de −0,05 es la mediana de los 247 restantes. Con −35 % la mediana del "
    "plan cae a 71 % (A2) y 76 % (A3) de A0: fallan la restricción (a) y no se leen en T2.\n\n"
    "Lectura: A1 baja poco la correlación y no baja las rachas. A2 y A3 la «rompen» porque las MFFU dejan de producir, no porque dos "
    "firmas productivas se separen. Este experimento no mide si dos conjuntos con edge parecido y poco correlacionados bajarían las "
    "rachas: C es lo que UltraQ dejó afuera por débil y con los módulos de hoy no hay un segundo conjunto con edge parecido. Quedan "
    "descartados estos tres repartos; otros no se midieron. La revisión probó además, sin pre-registro, el reparto inverso (Lucid Q, "
    "MFFU U): también falla en T2 (M2 contiguo 23,6 contra 22,4 % con edge completo y 35,5 contra 27,5 % con −35 %).\n\n"
    "La diferencia declarada en el plan (Q filtrado en vez de recalculado por NinjaTrader) se midió en la revisión: con Q recalculado "
    "(271 operaciones solo en el recálculo, 17 solo en Q y 35 con otro lote) A1 da +0,4 / −0,7 en la condición 1, −0,5 / −0,1 en la 2, "
    "0,05 en la 4, −0,2 / −1,2 en la 5 y +0,1 en la 6. El veredicto no cambia."
)

REVISION = (
    "Revisión adversarial hecha por un agente con scripts propios (archivada en `docs/experimentos/revisiones/exp23_2026-12-13/`). "
    "Recalculó las 48 celdas (4 brazos × 3 edges × 2 períodos × bootstrap y contiguo) con un motor propio armado con las primitivas "
    "del 02: diferencia 0. Verificó el cableado de las cuentas (un A1 invertido a propósito da otras cifras), el oro sumado y restado "
    "una vez, el emparejamiento de los caminos y la restricción (a) con tres bases de recorte distintas (en todas A2 y A3 quedan entre "
    "64 y 76 %). Hallazgo medio: la lectura de A2 y A3 (corregida arriba). Hallazgos bajos: (1) el plan dice 89 y 137 arranques "
    "contiguos; el código usa la ventana de 277 días del plan y da 84 y 132, igual que el experimento 02 (89 y 137 son los de una "
    "cuenta de 252 días); (2) el control S corrió `selftest(50)`; la revisión lo repitió con 200 (2.400 cuentas): 0 diferencias; "
    "(3) las tablas no decían sobre cuántos caminos sale la correlación: ahora lo dicen."
)


def write_md(o):
    A = []; a = A.append; V = o["veredicto"] or {}; pick = o["elegido"]; C = o["controles"]
    sn = lambda v: "sí" if v else "no"
    a("# Experimento 23: módulos distintos por firma a 1× en el plan de campaña — 2026-12-13\n")
    a("Regla pre-registrada: `docs/PLAN_2026-12-13_exp23.md`. Scripts: `research/mine/exp23_paths.py` (caminos por conjunto de módulos) y "
      "`research/mine/exp23_firmas.py` → `research/mine/exp23_firmas.json`. Motor: `objective.py` y `prop_wf.py` sin tocar. Plan: 5 Lucid Flex 150K + "
      "3 MFFU Rapid EOD 50K, arranques cada 5 días, tamaños de hoy. Conjuntos: **U** = los 23 módulos; **C** = CAM3, ICT, LON, ON07, ORFAIL, RV11, "
      "SO04; **Q** = U menos C. Cada celda es T1 / T2 (arranques 2020-22 / 2023-26). Es una simulación: no promete ingresos.\n")
    R13 = C.get("R1_R3") or {}
    a(f"**Controles:** R0 (mezcla de este script = `prop_wf_mix.pkl`): diferencia {C['R0']['max_dif']:.2g}, {'pasa' if C['R0']['ok'] else 'FALLA'}. "
      f"R1 (U reconstruido = `acct2027_paths.pkl`): {'pasa' if R13.get('R1', {}).get('ok') else 'FALLA o falta'}. "
      f"R2 (A0 = `objective_baseline.json`, {C['R2']['celdas']} celdas): diferencia {C['R2']['max_dif']:.2g}, {'pasa' if C['R2']['ok'] else 'FALLA'}. "
      f"R3 (Q y C disjuntos): {'pasa' if R13.get('R3', {}).get('ok') else 'FALLA o falta'}. "
      f"S (`objective.selftest`): {C['S']['objective_selftest_diferencias']} diferencias.\n")
    a("## Veredicto\n")
    if pick is None: a("**Sin cambio:** ningún brazo cumple las restricciones en T1.\n")
    elif "nota" in V: a(f"**No se lee:** {V['nota']}.\n")
    else:
        lu, mf = ARMS[pick]
        a(f"Elegido en T1: **{pick}** (Lucid {lu}, MFFU {mf}). " + ("**Cambio: módulos por firma** (falta paridad y confirmación escrita de las firmas)."
          if V.get("acepta") else "**Sin cambio.** Falla: " + ", ".join(f"condición {k}" for k in "123456" if not V[k]["ok"]) + ".") + "\n")
        f2 = lambda d: " / ".join(f"{n(v, 1)}" for v in d.values())
        a("| Condición (T2) | Detalle | Cumple |\n|---|---|---|")
        a(f"| 1. M2 contiguo mejora ≥ 3,0 puntos (completo / −35 %) | {f2(V['1']['mejora_contiguo'])} | {sn(V['1']['ok'])} |")
        a(f"| 2. M2 bootstrap mejora ≥ 1,0 y ≥ 60 % de caminos no peores | {f2(V['2']['mejora_bootstrap'])} · {f2(V['2']['caminos_no_peores'])} % (estrictamente mejores: {f2(V['2'].get('caminos_estrictamente_mejores', {}))} %) | {sn(V['2']['ok'])} |")
        r3 = V["3"]["restricciones_T2"]; a(f"| 3. Restricciones en T2 (ingreso −35 % ≥ 95 %, p10 ≥ 1.600, edge cero) | a {sn(r3['a'])} · b {sn(r3['b'])} · c {sn(r3['c'])} | {sn(V['3']['ok'])} |")
        cb_, cc_ = V["4"]["corr_base"], V["4"]["corr_cand"]
        a(f"| 4. Mecanismo: correlación de la caja mensual Lucid–MFFU baja ≥ 0,20 | A0 {n(cb_, 2) if cb_ is not None else '—'} → {n(cc_, 2) if cc_ is not None else '—'} | {sn(V['4']['ok'])} |")
        a(f"| 5. Reglas de diciembre: mejora de M2 contiguo ≥ 1,5 | {f2(V['5']['mejora_contiguo_reglas_dic'])} | {sn(V['5']['ok'])} |")
        a(f"| 6. +4 ticks por lado: mejora de M2 contiguo ≥ 1,5 (completo) | {n(V['6']['mejora_contiguo_estres'], 1)} | {sn(V['6']['ok'])} |\n")
    if LECTURA: a("## Lectura\n"); a(LECTURA + "\n")
    if REVISION: a("## Revisión adversarial\n"); a(REVISION + "\n")
    a("## Elección en T1 (bootstrap)\n")
    a("| Brazo | Lucid | MFFU | M2 promedio (completo y −35 %) | Restricciones a · b · c |\n|---|---|---|---|---|")
    for v, (lu, mf) in ARMS.items():
        rs = o["restricciones_T1"].get(v); rr = "—" if rs is None else " · ".join(sn(rs[k]) for k in "abc")
        a(f"| {v} | {lu} | {mf} | {n(o['m2_promedio_T1'][v], 1)} % | {rr} |")
    a("")
    cols = "| Brazo | Edge | Mediana $/mes | p10 $/mes | M2 % | P(año en pérdida) % | Evals perdidas/mes | Correlación Lucid–MFFU |\n|---|---|---|---|---|---|---|---|"
    for src, tit in (("boot", "Bootstrap (1.000 caminos)"), ("cont", "Historia contigua (arranques reales cada 5 días)")):
        a(f"## Tres casos del plan: {tit}\n"); a(cols)
        for v in ARMS:
            for e, en in (("completo", "completo"), ("menos_35", "−35 %"), ("cero", "cero")):
                r1, r2 = o[src][v][f"{e} | T1"], o[src][v][f"{e} | T2"]
                cr = lambda r: (n(r["corr_firmas"], 2) if r["corr_firmas"] is not None else "—") + ("" if r["corr_validos"] == r["n_caminos"] else f" ({r['corr_validos']} de {r['n_caminos']})")
                a(f"| {v} | {en} | {n(r1['med_mes'])} / {n(r2['med_mes'])} | {n(r1['p10_mes'])} / {n(r2['p10_mes'])} | {n(r1['neg60'], 1)} / {n(r2['neg60'], 1)} | "
                  f"{n(r1['P_anio_neg'], 1)} / {n(r2['P_anio_neg'], 1)} | {n(r1['evals_perdidas_mes'], 2)} / {n(r2['evals_perdidas_mes'], 2)} | {cr(r1)} / {cr(r2)} |")
        a("")
        if src == "boot": a("La correlación es la mediana sobre los caminos en que las dos firmas mueven caja entre los días 20 y 252; entre paréntesis, cuántos caminos son cuando no son todos. «—»: en ningún camino la caja de MFFU se mueve.\n")
    for key, tit in (("reglas_dic", "Reglas de diciembre (condición 5, historia contigua)"), ("estres", "+4 ticks por lado (condición 6, historia contigua)")):
        if o.get(key):
            a(f"## {tit}\n"); a("| Brazo | Edge | Mediana $/mes | p10 $/mes | M2 % |\n|---|---|---|---|---|")
            for v, d in o[key].items():
                for e, en in (("completo", "completo"), ("menos_35", "−35 %"), ("cero", "cero")):
                    r1, r2 = d[f"{e} | T1"], d[f"{e} | T2"]
                    a(f"| {v} | {en} | {n(r1['med_mes'])} / {n(r2['med_mes'])} | {n(r1['p10_mes'])} / {n(r2['p10_mes'])} | {n(r1['neg60'], 1)} / {n(r2['neg60'], 1)} |")
            a("")
    a("## Cómo repetirlo\n")
    a("```bash\ncd research/mine\npython3 exp23_paths.py         # caminos de U, Q y C (caché en research/tmp/scratch_exp23) + controles R1 y R3\n"
      "python3 exp23_firmas.py        # JSON + este informe\npython3 exp23_firmas.py --md   # rearma el informe desde el JSON\n```\n")
    a(f"Corrida de campaña: {o['segundos']:.0f} s.")
    open(MD, "w").write("\n".join(A) + "\n")


if __name__ == "__main__":
    if "--md" in sys.argv:
        write_md(json.load(open(JS)))
    else:
        o = run(); json.dump(o, open(JS, "w"), indent=1, ensure_ascii=False); write_md(o)
        print(json.dumps({k: o[k] for k in ("controles", "elegido", "veredicto")}, indent=1, ensure_ascii=False))
