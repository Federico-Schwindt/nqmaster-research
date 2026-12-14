"""exp21_fnflex_adverse.py (2026-12-13, experimento 21): FundedNext Flex 50K con la eval a 1 contrato, prueba de dominancia con lecturas adversas.

Regla pre-registrada: docs/PLAN_2026-12-13_exp21.md (commit 875d905, antes de calcular). Reglas en fuente primaria: propfirms_fundednext_2026-12-13.md.
Motor: el del experimento 20 (exp20_50k, que importa el del 18), importado sin tocarlo. Mismos 1.000 caminos de 252 días hábiles por período y por
edge (semilla 20261212): cada cifra queda pareada con las del 18 y del 20. Caja inicial $1.000, una plaza, una eval a la vez.

Candidata (fija): FundedNext Flex 50K · eval 1c · corte 900 · fondeada 1c · pide apenas puede. Informativas: eval 1c · pide con 750; eval 2c · corte 900.
Base: Lucid Flex 25K (c) $97 sin límite, 40 %, eval 1c, corte 450, a su precio principal y con sus reglas principales (sin lecturas adversas).

Lecturas de la candidata:
  principal  la del 20 ($74,99 las 2 primeras compras, $84,99 la nueva, $82,99 el reset; reparto 95 %)
  A1         precio de lista $141,99 en todas las compras (la "adversa" del 20)
  A2         cargo de 3,5 % sobre cada cobro: reparto 0,95 x 0,965 (en el motor: fund18 con split = 0,91675)
  A3         pedir el retiro cuesta un día sin operar (en la referencia día por día ref_gen21 = ref_gen del 20 extendida; seat_ref = seat18 día por día)
  A4         A1 + A2 + A3 (la que decide)
Controles (antes de leer ningún resultado nuevo):
  R  la base reproduce exp20_50k.json en las seis celdas y todas las métricas (tolerancia 1e-9)
  P  la candidata y las dos informativas: principal y A1 reproducen exp20_50k.json
  G  la referencia día por día sin el día sin operar = el motor: retiros (día y monto), día de quiebre y día final de cada fondeada, en todos los caminos;
     y la plaza completa (cobros, compras por tipo, evals) igual a seat18
  H  A2: cada cobro = 0,965 x el de la principal, mismos días (motor); A4 = 0,965 x A3 (referencia)
  D  A3: ningún día siguiente a un pedido tiene resultado distinto de 0 ni cuenta como día que califica; conteo de días anulados
Informativas (no deciden): operaciones de una y dos barras por módulo como fracción de la ganancia, hora de la última salida, evals por año.

Run (desde research/mine): python3 exp21_fnflex_adverse.py [--jobs 2]   -> exp21_fnflex_adverse.json + docs/experimentos/21_fundednext_flex_1c.md
     python3 exp21_fnflex_adverse.py --selftest [--jobs 2]             -> solo controles (no escribe nada; exit 0 si pasan todos)
     python3 exp21_fnflex_adverse.py --md                              -> rearma el informe desde el JSON
"""
import os, sys, json, time, copy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import exp20_50k as T
import exp18_new_rules as X
from exp18_new_rules import EDGE, MIX, B0

BASE = T.BASE
CAND = "FundedNext Flex 50K ($74,99) | eval 1c | corte 900 | pide apenas puede"
INF = ("FundedNext Flex 50K ($74,99) | eval 1c | corte 900 | pide con 750", "FundedNext Flex 50K ($74,99) | eval 2c | corte 900 | pide apenas puede")
FN = (CAND,) + INF
READS = ("principal", "A1", "A2", "A3", "A4")
CARGO = 0.965; SPLIT_A2 = 0.95 * CARGO
JS = os.path.join(HERE, "exp21_fnflex_adverse.json"); MD = os.path.join(HERE, "..", "..", "docs", "experimentos", "21_fundednext_flex_1c.md")
J20 = T.JS
MAXJOBS = 2; TOL = 1e-9; NBOOT = 5000; SEED_MC = 20261213
PLAN = "docs/PLAN_2026-12-13_exp21.md (commit 875d905)"
DURABLE = [{"fam": "CLOCK_ANCHOR", "j": 1527}, {"fam": "RVOL_DRIVE", "j": 4226}, {"fam": "OR_FAIL", "j": 142}, {"fam": "PIVOT_FADE", "j": 365}]   # = acct_2027.DURABLE
LECTURAS = {"principal": "la del experimento 20: $74,99 las 2 primeras compras, después $84,99 la nueva y $82,99 el reset; reparto 95 %",
            "A1": "precio de lista $141,99 en todas las compras (la lectura «adversa» del 20)",
            "A2": "cargo de 3,5 % sobre cada cobro: reparto efectivo 0,95 × 0,965 = 0,91675",
            "A3": "pedir el retiro cuesta un día sin operar: con el saldo del día d, la cuenta no opera el día d + 1 (resultado 0, no califica)",
            "A4": "conjunta A1 + A2 + A3 (la que decide)"}


# ------------------------------------------------------------------------------------------------------------ configuraciones
def configs():
    """La base y las tres FundedNext Flex 50K, tomadas tal cual de exp20_50k (mismas fichas, mismos precios)."""
    C = {c["id"]: c for c in T.base() + T.fnflex50(1.0)}
    return {k: C[k] for k in (BASE,) + FN}


def price_of(c, rd):
    """(lista de precios, orden) de cada lectura. principal, A2, A3: los precios principales con las dos primeras compras a $74,99; A1, A4: la lista."""
    if rd in ("A1", "A4"): return c["prices"]["adversa"], None
    return c["prices"]["principal"], c.get("orden", {}).get("principal")


# ------------------------------------------------------------------------------------------- referencia día por día extendida
def ref_gen21(FL, FC, idx, s, n, *, D, traba_en, traba_al_cobrar, colchon, tope1, tope2, n1, fraccion, minimo, ganancia_ciclo, consistencia, dias_califican,
              dia_califica, dias_ciclo, max_retiros, colchon_tope, pide_con, dia_sin_operar, traza=None):
    """exp20_50k.ref_gen (fondeada genérica, día por día, parámetros por nombre) con el día sin operar de A3.
    Diferencias con ref_gen: devuelve el monto BRUTO de cada retiro (el reparto se aplica afuera, igual que fund18: cobro = split × monto), FL y FC se
    indexan [fila][t] (listas o arrays), y con dia_sin_operar = True: cuando al cierre del día d se cumple la condición de retiro, el retiro se calcula con
    el saldo de d y la cuenta no opera el día d + 1 (resultado 0, no se mira el quiebre porque no hay posición, no cuenta como día que califica ni como
    día operado del ciclo). Si el retiro es el último (max_retiros) la cuenta termina en d, como en el motor; qué hace la plaza el día d + 1 lo decide seat_ref.
    traza (lista, opcional): por día de la fondeada (día, resultado, califica, anulado, días que califican del ciclo al cierre, saldo al cierre, resultado
    que habría dado el mercado ese día con la fila de riesgo que tocaba)."""
    saldo = 0.0; pico = 0.0; trabado = False; base_ciclo = 0.0; mejor = -np.inf; dias = 0; cal = 0; ret = []; anular = False
    for d in range(s, n):
        t = idx[d]; piso = traba_en if (trabado or pico >= D + traba_en) else pico - D
        fila = 0 if saldo - piso < colchon_tope else 1
        if anular:
            anular = False
            if traza is not None: traza.append((d, 0.0, False, True, cal, saldo, FC[fila][t]))
            continue
        if saldo + FL[fila][t] <= piso: return ret, d, d
        g = FC[fila][t]; saldo += g; dias += 1; pico = max(pico, saldo); mejor = max(mejor, g)
        q = dia_califica > 0 and g >= dia_califica
        if q: cal += 1
        gan = saldo - base_ciclo; tope = tope1 if len(ret) < n1 else tope2
        monto = min(tope, saldo - colchon, fraccion * saldo)
        if (monto >= max(minimo, min(pide_con, tope)) and gan >= ganancia_ciclo and (consistencia <= 0 or mejor <= consistencia * gan)
                and cal >= dias_califican and dias >= dias_ciclo):
            saldo -= monto; ret.append((d, monto)); base_ciclo = saldo; mejor = -np.inf; dias = 0; cal = 0
            if traba_al_cobrar: trabado = True
            if traza is not None: traza.append((d, g, q, False, cal, saldo, g))
            if max_retiros > 0 and len(ret) >= max_retiros: return ret, -1, d
            if dia_sin_operar: anular = True
            continue
        if traza is not None: traza.append((d, g, q, False, cal, saldo, g))
    return ret, -1, n


def fund_args(c):
    fd = c["fund"]; k, cc, G, Xp, L = c["pf"]
    return dict(D=fd["D"], traba_en=fd["lock"], traba_al_cobrar=fd["lock_on_pay"] > 0, colchon=fd["B"], tope1=fd["cap1"], tope2=fd["cap2"], n1=fd["n1"],
                fraccion=fd["frac"], minimo=fd["minreq"], ganancia_ciclo=fd["minprof"], consistencia=fd["pc"], dias_califican=fd["nq"], dia_califica=fd["qthr"],
                dias_ciclo=fd["md"], max_retiros=fd["npmax"], colchon_tope=cc, pide_con=Xp)


def seat_ref(c, LO, CL, Hh, ep, FLl, FCl, idx, il, H, skip):
    """exp18_new_rules.seat18 recorrido en Python, con ref_gen21 como fondeada (la eval es prop_wf.race, el motor validado por el control E del 20).
    Compra (tipo 0 primera, 1 nueva después de una fondeada, 2 reset después de quebrar la eval) el día que empieza cada eval; si aprueba el día j, la
    fondeada arranca en j + 1 y la próxima eval al día siguiente de la última posición de la fondeada. Con skip (A3) y el quinto retiro el día d, la plaza
    queda quieta el día d + 1 (el pedido se hace ese día) y la eval nueva arranca en d + 2 (la lectura más cara; el plan no lo dice).
    idx: el camino como array (para race); il: el mismo camino como lista (para la referencia).
    Devuelve (retiros [(día, monto bruto)], compras [(día, tipo)], evals, fondeadas [(inicio, retiros, quiebre, última, traza)], días de plaza quieta)."""
    from prop_wf import race
    fa = fund_args(c); npmax = c["fund"]["npmax"]
    i = 0; nev = 0; kind = 0; pays = []; buys = []; funded = []; idle = []
    while i < H:
        buys.append((i, kind)); r, j = race(LO, CL, Hh, idx, i, H, ep); nev += 1
        if r != 1:
            i = j + 1; kind = 2; continue
        s = j + 1; tr = [] if skip else None
        ret, q, ult = ref_gen21(FLl, FCl, il, s, H, dia_sin_operar=skip, traza=tr, **fa)
        funded.append((s, ret, q, ult, tr)); pays.extend(ret)
        i = ult + 1; kind = 1
        if skip and q < 0 and ult < H and npmax > 0 and len(ret) >= npmax:
            if i < H: idle.append(i)
            i += 1
    return pays, buys, nev, funded, idle


# ------------------------------------------------------------------------------------------------------------------ controles
def new_ctl():
    return dict(G=dict(fondeadas=0, retiros=0, quiebres=0, terminadas_en_el_quinto=0, difs=0, max_dif_monto=0.0, caminos=0, difs_plaza=0, max_dif_plaza=0.0, evals=0),
                H=dict(cobros_A2=0, max_dif_A2=0.0, dias_distintos_A2=0, compras_distintas_A2=0, evals_distintas_A2=0, cobros_A4=0, max_dif_A4=0.0, dias_distintos_A4=0),
                D=dict(fondeadas=0, retiros=0, dias_siguientes_revisados=0, dias_anulados=0, violaciones=0, anulados_sin_pedido=0, plaza_quieta_tras_el_quinto=0,
                       compras_en_dia_quieto=0, cobros_en_dia_anulado=0, pedidos_en_el_ultimo_dia=0, mercado_distinto_de_0=0, habrian_calificado=0, perdidas_evitadas=0),
                M=dict(comparaciones=0, max_dif=0.0))


def add_ctl(a, b):
    for k, v in b.items():
        for q, w in v.items(): a[k][q] = max(a[k][q], w) if q.startswith("max_") else a[k][q] + w
    return a


def check_G(c, funded, FL, FC, fp, idx, H, g):
    """Cada fondeada de la referencia sin el día sin operar contra fund18 desde el mismo día: retiros (día y monto), quiebre, última posición, cantidad."""
    rec = np.zeros(5); split = c["fund"]["split"]; npmax = c["fund"]["npmax"]
    for s, ret, q, ult, _ in funded:
        p = np.zeros(H); X.fund18(FL, FC, fp, idx, s, H, rec, p); pr = np.zeros(H)
        for d, m in ret: pr[d] += split * m
        md = float(np.abs(p - pr).max()) if H else 0.0
        bad = md > TOL or int(rec[4]) != ult or (int(rec[2]) + s if rec[2] >= 0 else -1) != q or int(rec[3]) != len(ret)
        g["fondeadas"] += 1; g["retiros"] += len(ret); g["quiebres"] += int(q >= 0); g["terminadas_en_el_quinto"] += int(q < 0 and len(ret) >= npmax)
        g["difs"] += int(bad); g["max_dif_monto"] = max(g["max_dif_monto"], md)


def check_D(c, funded, idle, buys, pays, H, dd):
    """A3: el día siguiente a cada pedido no opera (resultado 0, saldo igual, no califica, días que califican del ciclo en 0); tras el quinto retiro la plaza
    queda quieta (sin compra). Ningún día anulado sin pedido el día anterior; ningún cobro en un día anulado."""
    npmax = c["fund"]["npmax"]; qthr = c["fund"]["qthr"]; buyd = {d for d, _ in buys}; payd = {d for d, _ in pays}; idles = set(idle)
    for s, ret, q, ult, tr in funded:
        dd["fondeadas"] += 1; dd["retiros"] += len(ret); byd = {e[0]: e for e in tr}; rd = {d for d, _ in ret}
        skipped = [e for e in tr if e[3]]; dd["dias_anulados"] += len(skipped)
        dd["anulados_sin_pedido"] += sum(1 for e in skipped if (e[0] - 1) not in rd)
        dd["cobros_en_dia_anulado"] += sum(1 for e in skipped if e[0] in payd)
        dd["compras_en_dia_quieto"] += sum(1 for e in skipped if e[0] in buyd)
        for m, (d, _) in enumerate(ret):
            if d + 1 >= H: dd["pedidos_en_el_ultimo_dia"] += 1; continue
            if npmax > 0 and m + 1 >= npmax:
                dd["plaza_quieta_tras_el_quinto"] += 1; dd["violaciones"] += int((d + 1) not in idles or (d + 1) in buyd); continue
            e = byd.get(d + 1); e0 = byd.get(d); dd["dias_siguientes_revisados"] += 1
            ok = e is not None and e0 is not None and e[3] and e[1] == 0.0 and not e[2] and e[4] == 0 and e[5] == e0[5]
            dd["violaciones"] += int(not ok)
            if e is not None:
                dd["mercado_distinto_de_0"] += int(e[6] != 0.0); dd["habrian_calificado"] += int(qthr > 0 and e[6] >= qthr); dd["perdidas_evitadas"] += int(e[6] < 0.0)
    dd["compras_en_dia_quieto"] += sum(1 for d in idle if d in buyd); dd["cobros_en_dia_anulado"] += sum(1 for d in idle if d in payd)


def summarize(E, pay, cnt, nev, price, orden, m):
    """Métricas como en el 20 (exp12_fast_payout.stats + cuotas_anio = 0) y, por camino, (primer cobro, neto, caja agotada, día en que se agota)."""
    fl = T.flows20(pay, cnt, price, orden); st = E.stats(fl, nev, B0); first, amt, net, ruin, lim = T.per_path(fl, B0)
    m["comparaciones"] += 1; m["max_dif"] = max(m["max_dif"], T.dif(st, T.agg(first, amt, net, ruin, nev)))
    st["cuotas_anio"] = 0.0
    return st, (first.astype(np.float32), net, ruin), lim


# -------------------------------------------------------------------------------------------------------------------- celdas
def cell(arg):
    """Un (edge, período). mode 'check': solo lo que piden los controles (R y P con métricas ya vistas; G, H y D con conteos), sin métricas nuevas.
    mode 'run': además las métricas de A2, A3 y A4."""
    hc, per, NB, mode = arg
    E, O, P, days, M, FU, PER = T._setup(); H = O.H; LO, CL, _ = M[MIX]
    Hh = P.haircut(days, M[MIX][2], hc); paths = X.paths_of(P, PER[per], H, NB); C = configs()
    ctl = new_ctl(); out = {}; pp = {}; ex = {}
    c = C[BASE]; pay, cnt, nev, _ = X.sim(P, M, FU, hc, Hh, c, paths, H)
    st, q, _ = summarize(E, pay, cnt, nev, *price_of(c, "principal"), ctl["M"]); out[BASE] = {"principal": st}; pp[BASE] = {"principal": q}
    for k in FN:
        c = C[k]; r = {}; qq = {}; xx = {}
        pay0, cnt0, nev0, (ep, FL, FC, fp) = X.sim(P, M, FU, hc, Hh, c, paths, H)
        for rd in ("principal", "A1"):
            r[rd], qq[rd], _ = summarize(E, pay0, cnt0, nev0, *price_of(c, rd), ctl["M"])
        # A2 en el motor: el mismo candidato con reparto 0,95 x 0,965
        c2 = copy.deepcopy(c); c2["fund"]["split"] = SPLIT_A2; pay2, cnt2, nev2, _ = X.sim(P, M, FU, hc, Hh, c2, paths, H)
        h = ctl["H"]; h["cobros_A2"] += int((pay0 > 0).sum()); h["max_dif_A2"] = max(h["max_dif_A2"], float(np.abs(pay2 - CARGO * pay0).max()))
        h["dias_distintos_A2"] += int(((pay2 > 0) != (pay0 > 0)).sum()); h["compras_distintas_A2"] += int((cnt2 != cnt0).sum()); h["evals_distintas_A2"] += int((nev2 != nev0).sum())
        # referencia día por día: sin el día sin operar (G) y con él (A3, A4; D)
        FLl = [FL[0].tolist(), FL[1].tolist()]; FCl = [FC[0].tolist(), FC[1].tolist()]; split = c["fund"]["split"]
        payR = np.zeros((NB, H)); cntR = np.zeros((NB, 4, H)); nevR = np.zeros(NB)
        pay3 = np.zeros((NB, H)); pay4 = np.zeros((NB, H)); cnt3 = np.zeros((NB, 4, H)); nev3 = np.zeros(NB); anul = np.zeros(NB); quieta = np.zeros(NB)
        for b, bi in enumerate(paths):
            il = bi.tolist()
            pays, buys, nv, funded, idle = seat_ref(c, LO, CL, Hh, ep, FLl, FCl, bi, il, H, False)
            for d, m in pays: payR[b, d] += split * m
            for d, kd in buys: cntR[b, kd, d] += 1.0
            nevR[b] = nv; check_G(c, funded, FL, FC, fp, bi, H, ctl["G"])
            pays, buys, nv, funded, idle = seat_ref(c, LO, CL, Hh, ep, FLl, FCl, bi, il, H, True)
            for d, m in pays: pay3[b, d] += split * m; pay4[b, d] += SPLIT_A2 * m
            for d, kd in buys: cnt3[b, kd, d] += 1.0
            nev3[b] = nv; d0 = dict(ctl["D"]); check_D(c, funded, idle, buys, pays, H, ctl["D"])
            anul[b] = ctl["D"]["dias_anulados"] - d0["dias_anulados"]; quieta[b] = len(idle)
        g = ctl["G"]; g["caminos"] += NB; g["evals"] += int(nevR.sum()); md = float(np.abs(payR - pay0).max())
        g["max_dif_plaza"] = max(g["max_dif_plaza"], md); g["difs_plaza"] += int(md > TOL) + int((cntR != cnt0).sum()) + int((nevR != nev0).sum())
        h["cobros_A4"] += int((pay3 > 0).sum()); h["max_dif_A4"] = max(h["max_dif_A4"], float(np.abs(pay4 - CARGO * pay3).max())); h["dias_distintos_A4"] += int(((pay4 > 0) != (pay3 > 0)).sum())
        if mode == "run":
            r["A2"], qq["A2"], _ = summarize(E, pay2, cnt2, nev2, *price_of(c, "A2"), ctl["M"])
            for rd, py in (("A3", pay3), ("A4", pay4)):
                r[rd], qq[rd], lim = summarize(E, py, cnt3, nev3, *price_of(c, rd), ctl["M"])
                live = np.arange(H)[None, :] < lim[:, None]
                xx[rd] = dict(dias_anulados_media=float(anul.mean()), dias_de_plaza_quieta_media=float(quieta.mean()),
                              evals_hasta_quedarse_sin_caja=float((cnt3[:, :3].sum(axis=1) * live).sum(axis=1).mean()))
            lim0 = {rd: T.per_path(T.flows20(pay0, cnt0, *price_of(c, rd)), B0)[4] for rd in ("principal", "A1")}
            for rd in ("principal", "A1"):
                live = np.arange(H)[None, :] < lim0[rd][:, None]; xx[rd] = dict(evals_hasta_quedarse_sin_caja=float((cnt0[:, :3].sum(axis=1) * live).sum(axis=1).mean()))
            _, _, _, _, lim2 = T.per_path(T.flows20(pay2, cnt2, *price_of(c, "A2")), B0); live = np.arange(H)[None, :] < lim2[:, None]
            xx["A2"] = dict(evals_hasta_quedarse_sin_caja=float((cnt2[:, :3].sum(axis=1) * live).sum(axis=1).mean()))
        out[k] = r; pp[k] = qq; ex[k] = xx
    return hc, per, out, pp, ctl, ex


def compute(NB, jobs, mode):
    cells = [(hc, per, NB, mode) for hc in EDGE for per in ("T1", "T2")]; jobs = max(1, min(int(jobs), MAXJOBS))
    if jobs > 1:
        import multiprocessing as mp
        with mp.get_context("spawn").Pool(jobs) as pool: res = pool.map(cell, cells, chunksize=1)
    else: res = [cell(a) for a in cells]
    C = configs(); ctl = new_ctl(); PP = {}
    cand = {k: dict(rol="base" if k == BASE else ("candidata" if k == CAND else "informativa"), plaza=c["plaza"], evk=c["evk"], pf=list(c["pf"]), capmix=list(c["capmix"]),
                    ev=c["ev"], fund=c["fund"], precios={q: list(v) for q, v in c["prices"].items()}, orden=c.get("orden"), r={}, extra={}) for k, c in C.items()}
    for hc, per, o, pp, cl, ex in res:
        add_ctl(ctl, cl); key = f"{EDGE[hc]} | {per}"; PP[key] = pp
        for k, r in o.items():
            for rd, v in r.items(): cand[k]["r"].setdefault(rd, {})[key] = v
        for k, r in ex.items():
            for rd, v in r.items(): cand[k]["extra"].setdefault(rd, {})[key] = v
    return cand, ctl, PP


def controls(cand, ctl):
    """R y P contra exp20_50k.json; G, H, D (y M, informativo) desde los conteos de las celdas."""
    j20 = json.load(open(J20))["candidatos"]; S = {}
    Rr = dict(celdas=0, metricas=0, max_dif=0.0)
    for key, ref in j20[BASE]["r"]["principal"].items():
        Rr["celdas"] += 1; Rr["metricas"] += len(ref); Rr["max_dif"] = max(Rr["max_dif"], T.dif(ref, cand[BASE]["r"]["principal"][key]))
    S["R"] = dict(Rr, ok=bool(Rr["max_dif"] <= TOL and Rr["celdas"] == 6))
    Pp = dict(celdas=0, metricas=0, max_dif=0.0, por_config={})
    for k in FN:
        m = 0.0
        for rd, rj in (("principal", "principal"), ("A1", "adversa")):
            for key, ref in j20[k]["r"][rj].items():
                Pp["celdas"] += 1; Pp["metricas"] += len(ref); m = max(m, T.dif(ref, cand[k]["r"][rd][key]))
        Pp["por_config"][k] = m; Pp["max_dif"] = max(Pp["max_dif"], m)
    S["P"] = dict(Pp, ok=bool(Pp["max_dif"] <= TOL and Pp["celdas"] == 36))
    G = dict(ctl["G"]); G["ok"] = bool(G["difs"] == 0 and G["difs_plaza"] == 0 and G["max_dif_monto"] <= TOL and G["max_dif_plaza"] <= TOL and G["fondeadas"] > 0 and G["caminos"] == 18000)
    Hc = dict(ctl["H"]); Hc["ok"] = bool(Hc["max_dif_A2"] <= TOL and Hc["dias_distintos_A2"] == 0 and Hc["compras_distintas_A2"] == 0 and Hc["evals_distintas_A2"] == 0
                                         and Hc["max_dif_A4"] <= TOL and Hc["dias_distintos_A4"] == 0 and Hc["cobros_A2"] > 0 and Hc["cobros_A4"] > 0)
    Dd = dict(ctl["D"]); Dd["ok"] = bool(Dd["violaciones"] == 0 and Dd["anulados_sin_pedido"] == 0 and Dd["compras_en_dia_quieto"] == 0 and Dd["cobros_en_dia_anulado"] == 0
                                         and Dd["dias_anulados"] == Dd["dias_siguientes_revisados"] and Dd["dias_anulados"] > 0)
    Mm = dict(ctl["M"]); Mm["ok"] = bool(Mm["max_dif"] < 1e-6)
    S.update(G=G, H=Hc, D=Dd, M=Mm); S["todos_ok"] = all(S[k]["ok"] for k in "RPGHD")
    return S


# --------------------------------------------------------------------------------------------- ruido de Monte Carlo y regla
def pair(a, b, ix):
    """Diferencia pareada configuración - base sobre los mismos caminos; intervalo de 90 % por remuestreo de los caminos (ix: NBOOT x NB)."""
    q = lambda v: [float(np.percentile(v, 5)), float(np.percentile(v, 95))]
    ra, rb = a[2].astype(float), b[2].astype(float); na, nb = a[1], b[1]; ya, yb = (na < 0).astype(float), (nb < 0).astype(float)
    fa, fb = (a[0] <= 44).astype(float), (b[0] <= 44).astype(float)
    return dict(d_ruina=100 * float(ra.mean() - rb.mean()), d_ruina_ic90=q(100 * (ra[ix].mean(axis=1) - rb[ix].mean(axis=1))),
                d_neto=float(np.median(na) - np.median(nb)), d_neto_ic90=q(np.median(na[ix], axis=1) - np.median(nb[ix], axis=1)),
                d_anio_neg=100 * float(ya.mean() - yb.mean()), d_anio_neg_ic90=q(100 * (ya[ix].mean(axis=1) - yb[ix].mean(axis=1))),
                d_p44=100 * float(fa.mean() - fb.mean()), d_p44_ic90=q(100 * (fa[ix].mean(axis=1) - fb[ix].mean(axis=1))))


def mc_all(PP):
    """Para cada celda (edge, período), en orden fijo, un juego de NBOOT remuestreos; el mismo para todas las configuraciones y lecturas de esa celda."""
    rng = np.random.default_rng(SEED_MC); out = {k: {} for k in FN}
    for hc in EDGE:
        for per in ("T1", "T2"):
            key = f"{EDGE[hc]} | {per}"; b = PP[key][BASE]["principal"]; ix = rng.integers(0, len(b[1]), (NBOOT, len(b[1])))
            for k in FN:
                for rd in READS: out[k].setdefault(rd, {})[key] = pair(PP[key][k][rd], b, ix)
    return out


def incluye_cero(v):
    return bool(v[0] <= 0.0 <= v[1])


def rule(C, MC, k, rd):
    """Las cuatro condiciones del plan, punto por punto, para la configuración k con la lectura rd contra la base (lectura principal)."""
    b = C[BASE]["r"]["principal"]; a = C[k]["r"][rd]; out = {}; fallas = []
    for per in ("T1", "T2"):
        A = lambda e, m: a[f"{e} | {per}"][m]; B = lambda e, m: b[f"{e} | {per}"][m]; I = lambda e, m: MC[k][rd][f"{e} | {per}"][m]
        it = lambda e, m, dm, le: dict(candidata=A(e, m), base=B(e, m), dif=MC[k][rd][f"{e} | {per}"][dm], ic90=I(e, dm + "_ic90"),
                                     cumple=bool(A(e, m) <= B(e, m)) if le else bool(A(e, m) >= B(e, m)))
        c1 = dict(menos_35=it("menos_35", "P_ruina", "d_ruina", True), completo=it("completo", "P_ruina", "d_ruina", True))
        c2 = dict(menos_35=it("menos_35", "neto_med", "d_neto", False), completo=it("completo", "neto_med", "d_neto", False))
        c3 = dict(menos_35=it("menos_35", "P_anio_neg", "d_anio_neg", True)); c4 = dict(cero=it("cero", "neto_med", "d_neto", False))
        d = {"1": c1, "2": c2, "3": c3, "4": c4}
        for n_, c in d.items():
            c["cumple"] = all(v["cumple"] for v in c.values() if isinstance(v, dict))
            if not c["cumple"]: fallas.append([per, n_])
        d["cumple_las_cuatro"] = all(d[n_]["cumple"] for n_ in "1234"); out[per] = d
    t2 = out["T2"]
    reserva = incluye_cero(t2["1"]["menos_35"]["ic90"]) or incluye_cero(t2["2"]["menos_35"]["ic90"])
    out.update(fallas=fallas, cumple=not fallas, reserva_T2=bool(reserva))
    return out


NOMBRE_COND = {"1": "caja agotada ≤ la de la base (con −35 % y con edge completo)", "2": "neto mediano a 12 meses ≥ el de la base (con −35 % y con edge completo)",
               "3": "P(año en pérdida) con −35 % ≤ la de la base", "4": "con edge cero, neto mediano a 12 meses ≥ el de la base"}
PERN = {"T1": "2020-22", "T2": "2023-26"}


def verdict(C, MC):
    R = rule(C, MC, CAND, "A4"); V = dict(lectura="A4", candidata=CAND, base=BASE, regla=R)
    if R["cumple"]:
        V["texto"] = "alternativa robusta confirmada con lecturas adversas (condicional)" + (", con reserva" if R["reserva_T2"] else "")
        V["motivo"] = "con la lectura conjunta A4 cumple las cuatro condiciones en 2020-22 y en 2023-26" + (
            "; en 2023-26 el intervalo de 90 % de la caja agotada o del neto con −35 % incluye el cero" if R["reserva_T2"] else
            "; en 2023-26 los intervalos de 90 % de la caja agotada y del neto con −35 % no incluyen el cero")
    else:
        V["texto"] = "pista que no se sostiene con lecturas adversas"
        V["motivo"] = "con la lectura conjunta A4 falla: " + "; ".join(f"condición {n_} ({NOMBRE_COND[n_]}) en {PERN[per]}" for per, n_ in R["fallas"])
    # lo mismo con las otras lecturas y con las informativas (no decide)
    V["otras"] = {k: {rd: rule(C, MC, k, rd) for rd in READS} for k in FN}
    return V


# ------------------------------------------------------------------------------------------------- mediciones informativas
def trade_list(days):
    """La lista de operaciones de la simulación, armada como acct_2027.build (sin escribir el cache): Ultra (sniper_life.build) + los cuatro módulos durables,
    filtro de conflictos, sin las sesiones cortas. Se valida contra el P&L diario de la mezcla que usa el motor."""
    import pandas as pd
    import robust2_build as RB
    from wrq_lib import getD
    from sniper_life import build as sbuild
    from wrq_port import conflict_filter
    from six_life import new_trades
    E = RB.setup(); D = getD(RB.NAME)
    Tt = sbuild(E, D); Tt = Tt[Tt.date.isin(days)]
    NW = new_trades(D, DURABLE); NW = NW[NW.date.isin(days)]
    NW = NW.assign(tin=D.sm[NW.fi.to_numpy().astype(int)], tout=D.sm[NW.xi.to_numpy().astype(int)] + 1)
    Xt = conflict_filter(pd.concat([Tt, NW], ignore_index=True).sort_values(["date", "tin"]).reset_index(drop=True))
    rth = (D.om >= 570) & (D.om < 960); last = pd.Series(D.om[rth]).groupby(D.day[rth]).max().reindex(range(D.nd)).fillna(0).to_numpy()
    Xt = Xt[~Xt.date.isin(set(D.daydate[np.where(last < 959)[0]].tolist()))]
    return Xt.reset_index(drop=True), D


def hhmm(m):
    return f"{int(m) // 60:02d}:{int(m) % 60:02d}"


def informativas(C):
    """1) por módulo, fracción de la ganancia de operaciones de una barra de 1 minuto y de hasta dos barras; 2) hora de la última salida y cuántas pasan de
    16:10 ET; 3) evals por año de la candidata con cada edge y lectura. Pesos de la mezcla del motor (MOM1030 y CPI09 a 4 lotes, el resto con su peso),
    1 contrato, P&L neto de costos (incluido el tick extra), edge completo."""
    E, O, P, days, M, FU, PER = T._setup(); days = np.asarray(days)
    Xt, D = trade_list(days)
    S = Xt["mod"].isin(["MOM1030", "CPI09"]).to_numpy(); w = np.where(S, 4.0, Xt.w.to_numpy()); pnl = w * (Xt.u.to_numpy() - 1.0)
    pos = {d: i for i, d in enumerate(days)}; r = Xt.date.map(pos).to_numpy(); fin = np.zeros(len(days)); np.add.at(fin, r, pnl)
    repro = dict(operaciones=int(len(Xt)), dias=int(len(days)), max_dif_pnl_diario=float(np.abs(fin - M[MIX][2]).max()), ok=bool(np.abs(fin - M[MIX][2]).max() < 1e-6))
    bars = (Xt.xi - Xt.fi).to_numpy(); om_x = D.om[Xt.xi.to_numpy()]; om_i = D.om[Xt.fi.to_numpy()]; dt = Xt.date.to_numpy(); mods = Xt["mod"].to_numpy()
    pers = {"T1": dt < 20230101, "T2": (dt >= 20230101) & (dt < 20261001), "todo": np.ones(len(dt), bool)}
    cortas = {}
    for pn, pm in pers.items():
        tab = {}
        for mod in sorted(set(mods)) + ["todos"]:
            mm = pm & ((mods == mod) if mod != "todos" else True); win = mm & (pnl > 0)
            gw = float(pnl[win].sum()); net = float(pnl[mm].sum()); u1 = float(pnl[win & (bars == 0)].sum()); u2 = float(pnl[win & (bars <= 1)].sum())
            tab[mod] = dict(operaciones=int(mm.sum()), de_una_barra=int((mm & (bars == 0)).sum()), de_hasta_dos_barras=int((mm & (bars <= 1)).sum()),
                            ganancia_ganadoras=gw, ganancia_neta=net, ganancia_una_barra=u1, ganancia_hasta_dos_barras=u2,
                            frac_una_barra=100 * u1 / gw if gw > 0 else None, frac_hasta_dos_barras=100 * u2 / gw if gw > 0 else None,
                            frac_una_barra_sobre_neta=100 * u1 / net if net > 0 else None, frac_hasta_dos_barras_sobre_neta=100 * u2 / net if net > 0 else None)
        cortas[pn] = tab
    cierre = {}
    for pn, pm in pers.items():
        cierre[pn] = dict(operaciones=int(pm.sum()), ultima_salida=hhmm(om_x[pm].max()), primera_entrada=hhmm(om_i[pm].min()), ultima_entrada=hhmm(om_i[pm].max()),
                          salidas_despues_de_1610=int((om_x[pm] > 970).sum()), salidas_desde_1610=int((om_x[pm] >= 970).sum()), salidas_desde_1600=int((om_x[pm] >= 960).sum()),
                          ultima_salida_por_modulo={mod: hhmm(om_x[pm & (mods == mod)].max()) for mod in sorted(set(mods[pm]))})
    ev = {rd: {key: dict(evals_anio=C[CAND]["r"][rd][key]["evals_anio"], evals_hasta_quedarse_sin_caja=C[CAND]["extra"][rd][key]["evals_hasta_quedarse_sin_caja"])
               for key in C[CAND]["r"][rd]} for rd in READS}
    return dict(lista=repro, cortas=cortas, cierre=cierre, evals_candidata=ev,
                notas="pesos de la mezcla del motor (MOM1030 y CPI09 a 4 lotes), 1 contrato, P&L neto de costos (incluido el tick extra), edge completo; "
                      "barras = xi - fi en barras de 1 minuto (0 = entra y sale en la misma barra); hora = minuto ET de la barra de salida")


def run(NB=1000, jobs=2):
    t0 = time.time(); cand, ctl, PP = compute(NB, jobs, "run"); S = controls(cand, ctl)
    out = dict(plan=PLAN, B=B0, NB=NB, semilla_caminos=X.SEED, semilla_mc=SEED_MC, NBOOT=NBOOT, lecturas=LECTURAS, candidata=CAND, informativas_cfg=list(INF), base=BASE,
               controles=S, candidatos=cand)
    if not S["todos_ok"]:
        out["veredicto"] = dict(texto="sin veredicto: fallan los controles"); out["segundos"] = round(time.time() - t0, 1); return out
    MC = mc_all(PP); out["mc"] = MC; out["veredicto"] = verdict(cand, MC); out["informativas"] = informativas(cand)
    out["segundos"] = round(time.time() - t0, 1)
    return out


# ----------------------------------------------------------------------------------------------------------------- informe
def write_md(out, path):
    from exp18_report import n, nm
    C = out["candidatos"]; V = out["veredicto"]; S = out["controles"]; MC = out["mc"]; IN = out["informativas"]; RG = V["regla"]
    L = []; A = L.append
    r = lambda k, rd, e, per: C[k]["r"][rd][f"{e} | {per}"]
    pr = lambda k, rd, e, m, d=0, suf="": f"{n(r(k, rd, e, 'T1')[m], d)} / {n(r(k, rd, e, 'T2')[m], d)}{suf}"
    sg = lambda v, d=1: ("+" if v > 0 else "") + n(v, d)
    ic = lambda v, d=1: f"[{n(v[0], d)}; {n(v[1], d)}]"
    si = lambda b: "sí" if b else "no"
    nomr = {"principal": "principal", "A1": "A1 (lista $141,99)", "A2": "A2 (cargo 3,5 %)", "A3": "A3 (día sin operar)", "A4": "**A4 (conjunta)**"}
    corto = {CAND: "Candidata (eval 1c · corte 900 · pide apenas puede)", INF[0]: "Informativa: eval 1c · corte 900 · pide con 750",
             INF[1]: "Informativa: eval 2c · corte 900 · pide apenas puede", BASE: "Base: Lucid Flex 25K (c) $97 · eval 1c · corte 450"}

    def precio(k, rd):
        c = C[k]
        if k == BASE: return "$97"
        if rd in ("A1", "A4"): return "$141,99"
        od = c["orden"]["principal"]; pz = c["precios"]["principal"]
        return f"${n(od[1], 2)} ×{od[0]}, después ${n(pz[1], 2)} / reset ${n(pz[2], 2)}"

    A("# Experimento 21: FundedNext Flex 50K con la eval a 1 contrato, con lecturas adversas — 2026-12-13\n")
    A(f"Regla pre-registrada: `{out['plan'].split(' ')[0]}` (commit 875d905, escrita antes de calcular). Script: `research/mine/exp21_fnflex_adverse.py` → "
      f"`research/mine/exp21_fnflex_adverse.json`. Reglas de la firma en fuente primaria: `research/mine/propfirms_fundednext_2026-12-13.md`. Motor: el del experimento 20 "
      f"(`exp20_50k.py`, que importa el del 18), importado sin tocarlo; los mismos {n(out['NB'])} caminos de 252 días hábiles por período y por edge (semilla {out['semilla_caminos']}), "
      f"así que cada cifra queda pareada con las del 18 y del 20. Una plaza, una eval a la vez, caja inicial ${n(out['B'])}, fondeada a 1 contrato, costos de $1,90 por contrato "
      f"+ 1 tick por lado. Cada celda es arranques 2020-22 / 2023-26. Es una simulación: no promete ingresos.\n")
    A("**Pregunta del plan:** con todas las lecturas adversas juntas, ¿la FundedNext Flex 50K a 1 contrato sigue siendo mejor que la base en **robustez** "
      "(caja agotada, neto, año en pérdida) en los dos períodos? No se reabre «cobrar antes»: para eso sigue la Lucid Flex 25K.\n")
    A("**Salvedad fijada en el plan:** la candidata se eligió después de ver las cifras del experimento 20 y no hay período sin ver. Por eso el veredicto máximo es "
      "«alternativa robusta, condicional». Lo único nuevo son las lecturas A2, A3 y la conjunta A4.\n")

    # -------------------------------------------------------------------------------------------------------------- veredicto
    A("## Veredicto\n")
    A(f"**{V['texto'][:1].upper() + V['texto'][1:]}.** {V['motivo'][:1].upper() + V['motivo'][1:]}.\n")
    A("Candidata con la lectura conjunta **A4** (precio de lista $141,99 en todas las compras + cargo de 3,5 % sobre cada cobro + un día sin operar para pedir cada retiro) "
      "contra la base con sus reglas y su precio principales. Deciden las cifras puntuales; al lado va la diferencia pareada (candidata − base, mismos caminos) con su "
      f"intervalo de 90 % ({n(out['NBOOT'])} remuestreos de los {n(out['NB'])} caminos). El intervalo mide el ruido de la simulación, no la incertidumbre de la historia.\n")
    A("| Condición | Período | Candidata A4 | Base | Diferencia [IC 90 %] | Cumple |")
    A("|---|---|---|---|---|---|")
    fila = [("1", "menos_35", "Caja agotada con −35 %", 1, " %"), ("1", "completo", "Caja agotada con edge completo", 1, " %"),
            ("2", "menos_35", "Neto mediano 12 m con −35 %", 0, ""), ("2", "completo", "Neto mediano 12 m con edge completo", 0, ""),
            ("3", "menos_35", "P(año en pérdida) con −35 %", 1, " %"), ("4", "cero", "Neto mediano 12 m con edge cero", 0, "")]
    for c_, e, txt, d, u in fila:
        for per in ("T1", "T2"):
            it = RG[per][c_][e]; uu = " pp" if u else ""
            A(f"| {c_}. {txt} | {PERN[per]} | {n(it['candidata'], d)}{u} | {n(it['base'], d)}{u} | {sg(it['dif'], d)}{uu} {ic(it['ic90'], d)} | {si(it['cumple'])} |")
    A("")
    A(f"- Cumple las cuatro en 2020-22: **{si(RG['T1']['cumple_las_cuatro'])}**; en 2023-26: **{si(RG['T2']['cumple_las_cuatro'])}**.")
    A(f"- «Con reserva» (el intervalo de 2023-26 de la caja agotada o del neto con −35 % incluye el cero): **{si(RG['reserva_T2'])}** "
      f"(caja {ic(RG['T2']['1']['menos_35']['ic90'])} pp; neto {ic(RG['T2']['2']['menos_35']['ic90'], 0)}).")
    A("- «pp» = puntos porcentuales. Con edge cero el neto mediano es la caja que se pierde en evals; la condición 4 pide que la candidata no pierda más que la base.")
    if any(n_ == "4" for _, n_ in RG["fallas"]):
        b0 = C[BASE]["precios"]["principal"][0]; p4 = C[CAND]["precios"]["adversa"][0]; nb_, nc_ = int(out["B"] // b0), int(out["B"] // p4)
        i4 = [RG[per]["4"]["cero"]["ic90"] for per in ("T1", "T2")]
        f4 = [nomr[rd].replace("*", "") for rd in READS if any(not V["otras"][CAND][rd][per]["4"]["cumple"] for per in ("T1", "T2"))]
        k4 = [nomr[rd].replace("*", "") for rd in READS if all(V["otras"][CAND][rd][per]["4"]["cumple"] for per in ("T1", "T2"))]
        A(f"- **Por qué falla la condición 4 (aritmética de la caja, no ruido de la simulación):** con edge cero el camino mediano de las dos cuentas gasta toda la caja en "
          f"evals y se detiene ahí. La base se detiene después de {nb_} compras de ${n(b0)} (${n(nb_ * b0)}) y la candidata con el precio de lista después de {nc_} de "
          f"${n(p4, 2)} (${n(nc_ * p4, 2)}). La diferencia de ${n(nc_ * p4 - nb_ * b0, 2)} es la misma en todos los remuestreos (intervalo {ic(i4[0], 0)} / {ic(i4[1], 0)}): "
          f"sale de cuántas evals enteras entran en ${n(out['B'])} a cada precio. Con la candidata, la condición 4 falla en: {', '.join(f4)}; se cumple en los dos "
          f"períodos con: {', '.join(k4) if k4 else 'ninguna'}. La cifra de A1 con edge cero ya estaba en el JSON del 20 (lectura «adversa», que el plan declara vista), aunque el plan solo citó las de −35 %.")
        z = lambda k, rd, m, d=1: f"{n(r(k, rd, 'cero', 'T1')[m], d)} / {n(r(k, rd, 'cero', 'T2')[m], d)}"
        A(f"- Con edge cero, el resto de las cifras (no deciden): caja agotada {z(CAND, 'A4', 'P_ruina')} % la candidata A4 contra {z(BASE, 'principal', 'P_ruina')} % la base; "
          f"neto medio {z(CAND, 'A4', 'neto_media', 0)} contra {z(BASE, 'principal', 'neto_media', 0)}; P(año en pérdida) {z(CAND, 'A4', 'P_anio_neg')} % contra "
          f"{z(BASE, 'principal', 'P_anio_neg')} %. La regla pre-registrada mira el neto mediano y deciden las cifras puntuales: el veredicto queda como está.")
    A("- **Qué no cambia:** ningún veredicto toca `NQMaster.cs`, los presets ni el runbook. Para «cobrar antes» sigue la Lucid Flex 25K.")
    if not RG["cumple"]:
        A("- **Qué significa:** no se agrega la segunda opción de primera cuenta a `docs/ESTADO.md` ni al vault (el plan lo preveía solo si confirmaba). La FundedNext Flex 50K "
          "a 1 contrato queda como pista que no se sostiene con las lecturas adversas, por la condición y los períodos de arriba.")
    if RG["cumple"]:
        A("- **Qué significa:** la FundedNext Flex 50K a 1 contrato queda como segunda opción de primera cuenta para el objetivo «quemar menos caja», condicional porque "
          "la candidata se eligió después de ver los datos, no hay período sin ver, el precio de promoción no tiene fecha de fin, la regla de «account rolling» no tiene "
          "umbral y no hay preset. Operarla es otro trabajo (preset y pruebas de `PropCycle` con sus reglas, F5, una sesión en Sim y la pregunta escrita a FundedNext "
          "sobre la compra repetida de evals).")
    A("")

    # ---------------------------------------------------------------------------------------------------------- tres casos
    A("## Los tres casos: edge completo, −35 % y cero\n")
    A("Base con su lectura principal; candidata con cada lectura. Cada celda es 2020-22 / 2023-26. «Caja agotada»: la caja de $1.000 llega a cero antes de los 12 meses "
      "(la plaza se detiene ahí). «Neto 12 m»: cobros menos compras en 12 meses, frenando donde la caja se agota. «Evals por año» cuenta las compras que haría la plaza sin "
      "frenar cuando la caja se agota (con edge cero sobrestima lo que se llega a pagar).\n")
    rows = [(BASE, "principal")] + [(CAND, rd) for rd in READS]
    for e, et in (("completo", "Edge completo"), ("menos_35", "Edge −35 % (el caso de planeamiento)"), ("cero", "Edge cero")):
        A(f"### {et}\n")
        A("| Configuración · lectura | Precio | Caja agotada | Neto 12 m (mediana) | Neto 12 m (p10) | Neto 12 m (media) | P(año en pérdida) | Cobro ≤ 44 d | Evals por año |")
        A("|---|---|---|---|---|---|---|---|---|")
        for k, rd in rows:
            A(f"| {corto[k]} · {nomr[rd] if k != BASE else 'principal'} | {precio(k, rd)} | {pr(k, rd, e, 'P_ruina', 1, ' %')} | {pr(k, rd, e, 'neto_med')} | "
              f"{pr(k, rd, e, 'neto_p10')} | {pr(k, rd, e, 'neto_media')} | {pr(k, rd, e, 'P_anio_neg', 1, ' %')} | {pr(k, rd, e, 'p44', 1, ' %')} | {pr(k, rd, e, 'evals_anio', 1)} |")
        A("")

    # --------------------------------------------------------------------------------------------- lo que hace cada lectura
    A("### Qué condición rompe cada lectura (no decide)\n")
    A("La misma regla aplicada a la candidata con cada lectura por separado y a las dos informativas. «sí» = cumple esa condición en ese período.\n")
    A("| Configuración · lectura | 2020-22: 1 · 2 · 3 · 4 | 2023-26: 1 · 2 · 3 · 4 | Cumpliría | IC de 2023-26 incluye el cero |")
    A("|---|---|---|---|---|")
    for k in FN:
        for rd in READS:
            R_ = V["otras"][k][rd]
            A(f"| {corto[k]} · {nomr[rd]} | {' · '.join(si(R_['T1'][c_]['cumple']) for c_ in '1234')} | {' · '.join(si(R_['T2'][c_]['cumple']) for c_ in '1234')} | "
              f"{si(R_['cumple'])} | {si(R_['reserva_T2'])} |")
    A("")

    # ---------------------------------------------------------------------------------------------------------- informativas
    A("## Las dos informativas (no deciden)\n")
    A("Mismas lecturas que la candidata. Cada celda es 2020-22 / 2023-26.\n")
    A("| Configuración · lectura | Caja agotada (completo) | Caja agotada (−35 %) | Neto mediano (completo) | Neto mediano (−35 %) | P(año en pérdida) (−35 %) | Neto mediano (cero) | Cobro ≤ 44 d (−35 %) | Evals por año (−35 %) |")
    A("|---|---|---|---|---|---|---|---|---|")
    for k in (BASE,) + INF:
        for rd in (("principal",) if k == BASE else READS):
            A(f"| {corto[k]} · {nomr[rd] if k != BASE else 'principal'} | {pr(k, rd, 'completo', 'P_ruina', 1, ' %')} | {pr(k, rd, 'menos_35', 'P_ruina', 1, ' %')} | "
              f"{pr(k, rd, 'completo', 'neto_med')} | {pr(k, rd, 'menos_35', 'neto_med')} | {pr(k, rd, 'menos_35', 'P_anio_neg', 1, ' %')} | {pr(k, rd, 'cero', 'neto_med')} | "
              f"{pr(k, rd, 'menos_35', 'p44', 1, ' %')} | {pr(k, rd, 'menos_35', 'evals_anio', 1)} |")
    A("")

    # -------------------------------------------------------------------------------------------------------------- velocidad
    A("## Velocidad (se informa, no decide)\n")
    A("Probabilidad de haber cobrado en 22, 44 y 66 días hábiles; día mediano y monto mediano del primer cobro (solo sobre los caminos que cobran). Cada celda es 2020-22 / 2023-26. "
      "Con A3 el cobro se registra el día *d* en que se cumple la condición (el retiro se calcula con ese saldo); lo que demora es la operación siguiente.\n")
    A("| Edge | Configuración · lectura | Cobro ≤ 22 d | ≤ 44 d | ≤ 66 d | Día mediano | Monto del primer cobro (mediana) |")
    A("|---|---|---|---|---|---|---|")
    en = {"completo": "completo", "menos_35": "−35 %", "cero": "cero"}
    for e in ("completo", "menos_35", "cero"):
        for k, rd in [(BASE, "principal"), (CAND, "principal"), (CAND, "A3"), (CAND, "A4")] + ([(INF[0], "A4"), (INF[1], "A4")] if e == "menos_35" else []):
            A(f"| {en[e]} | {corto[k]} · {nomr[rd] if k != BASE else 'principal'} | {pr(k, rd, e, 'p22', 1, ' %')} | {pr(k, rd, e, 'p44', 1, ' %')} | {pr(k, rd, e, 'p66', 1, ' %')} | "
              f"{pr(k, rd, e, 'dias_med')} | {pr(k, rd, e, 'primer_cobro_med')} |")
    A("")

    # --------------------------------------------------------------------------------------------- mediciones informativas
    A("## Las tres mediciones informativas del plan\n")
    li = IN["lista"]; ct = IN["cortas"]; cz = IN["cierre"]
    A(f"Lista de operaciones que usa la simulación: {n(li['operaciones'])} operaciones en {n(li['dias'])} días (2020-02 a 2026-10), armada como `acct_2027.build`. "
      f"Comprobación: el P&L diario de esa lista con los pesos de la mezcla reproduce el que usa el motor con diferencia máxima {li['max_dif_pnl_diario']:.1e} "
      f"({'coincide' if li['ok'] else 'NO coincide'}). Pesos de la mezcla del motor (MOM1030 y CPI09 a 4 lotes), 1 contrato, P&L neto de costos, edge completo.\n")
    A("### 1. Operaciones cortas (regla de micro-scalping)\n")
    A("FundedNext descuenta la ganancia de las operaciones cerradas en menos de 10 segundos si pasan de 40 % de la ganancia registrada del ciclo (30 % = aviso), "
      "contando solo operaciones ganadoras. Con barras de 1 minuto no se puede medir en segundos: se informa la fracción de la ganancia de las operaciones ganadoras que "
      "viene de operaciones que entran y salen en la misma barra y la de las de hasta 2 barras. Una operación de menos de 10 segundos puede cruzar el cambio de minuto, "
      "así que la cota superior estricta es la de hasta 2 barras. Período completo de la lista; por período está en el JSON.\n")
    A("| Módulo | Operaciones | De 1 barra | De ≤ 2 barras | Ganancia de las ganadoras ($) | % de 1 barra | % de ≤ 2 barras | % de ≤ 2 barras sobre la ganancia neta |")
    A("|---|---|---|---|---|---|---|---|")
    tab = ct["todo"]
    for mod in sorted(tab, key=lambda m: (m == "todos", -(tab[m]["frac_hasta_dos_barras"] or 0), m)):
        v = tab[mod]; f = lambda x: "—" if x is None else n(x, 1) + " %"
        A(f"| {'**todos**' if mod == 'todos' else mod} | {n(v['operaciones'])} | {n(v['de_una_barra'])} | {n(v['de_hasta_dos_barras'])} | {n(v['ganancia_ganadoras'])} | "
          f"{f(v['frac_una_barra'])} | {f(v['frac_hasta_dos_barras'])} | {f(v['frac_hasta_dos_barras_sobre_neta'])} |")
    A("")
    t1, t2 = ct["T1"]["todos"], ct["T2"]["todos"]; f = lambda x: "—" if x is None else n(x, 1) + " %"; tt = tab["todos"]
    if tt["de_una_barra"] > 0 and tt["ganancia_una_barra"] == 0.0:
        A(f"Las {n(tt['de_una_barra'])} operaciones de una barra son todas perdedoras: aportan 0 de la ganancia de las ganadoras.\n")
    A("La firma mide sobre la cuenta entera (todos los módulos juntos), así que la fila que cuenta es «todos»; por módulo se ve de dónde sale. La fuente dice «ganancia "
      "registrada» sin aclarar si es la de las ganadoras o la neta del ciclo: la última columna usa la neta (por eso un módulo puede pasar de 100 %).\n")
    A(f"Por período (todos los módulos): de 1 barra {f(t1['frac_una_barra'])} / {f(t2['frac_una_barra'])}; de ≤ 2 barras {f(t1['frac_hasta_dos_barras'])} / "
      f"{f(t2['frac_hasta_dos_barras'])} de la ganancia de las ganadoras; sobre la ganancia neta {f(t1['frac_hasta_dos_barras_sobre_neta'])} / "
      f"{f(t2['frac_hasta_dos_barras_sobre_neta'])} (2020-22 / 2023-26). La firma mide por ciclo (desde el último retiro), no por período: "
      "un ciclo corto con varias operaciones rápidas ganadoras podría pasar el umbral aunque el promedio no lo pase. No se modela.\n")
    A("### 2. Cierre a las 16:10 ET\n")
    A(f"FundedNext exige estar plano a las 15:10 CT (16:10 ET), con cierre automático y sin posición de un día a otro. Última salida de la lista: **{cz['todo']['ultima_salida']} ET** "
      f"(2020-22: {cz['T1']['ultima_salida']}; 2023-26: {cz['T2']['ultima_salida']}); primera entrada {cz['todo']['primera_entrada']} ET, última entrada {cz['todo']['ultima_entrada']} ET. "
      f"Salidas después de las 16:10 ET: **{n(cz['todo']['salidas_despues_de_1610'])}**; desde las 16:00 ET: {n(cz['todo']['salidas_desde_1600'])}. "
      "Hora = minuto ET de la barra de salida.\n")
    A("### 3. Compras de evals por año de la candidata\n")
    A("Exposición a la regla de «account rolling» (comprar muchas evals para pasar por azar), que la firma no cuantifica. «Sin frenar»: las que compraría la plaza en 252 días "
      "aunque la caja se agote; «hasta quedarse sin caja»: las que llega a pagar. Cada celda es 2020-22 / 2023-26.\n")
    A("| Lectura | Edge completo: sin frenar | hasta quedarse sin caja | −35 %: sin frenar | hasta quedarse sin caja | Cero: sin frenar | hasta quedarse sin caja |")
    A("|---|---|---|---|---|---|---|")
    ev = IN["evals_candidata"]
    for rd in READS:
        cells = []
        for e in ("completo", "menos_35", "cero"):
            a1, a2 = ev[rd][f"{e} | T1"], ev[rd][f"{e} | T2"]
            cells += [f"{n(a1['evals_anio'], 1)} / {n(a2['evals_anio'], 1)}", f"{n(a1['evals_hasta_quedarse_sin_caja'], 1)} / {n(a2['evals_hasta_quedarse_sin_caja'], 1)}"]
        A(f"| {nomr[rd]} | " + " | ".join(cells) + " |")
    b35 = (r(BASE, "principal", "menos_35", "T1")["evals_anio"], r(BASE, "principal", "menos_35", "T2")["evals_anio"])
    A(f"\nLa base compra {n(b35[0], 1)} / {n(b35[1], 1)} evals por año con −35 % (sin frenar).\n")

    # -------------------------------------------------------------------------------------------------------------- controles
    A("## Controles\n")
    A("Corren en `--selftest` (sin escribir el JSON ni el informe; sale con código 0 solo si pasan los cinco) y dentro de la corrida completa; los conteos de abajo son los "
      "de la corrida completa. Se corrieron antes de leer ningún resultado nuevo.\n")
    R_, P_, G_, H_, D_, M_ = S["R"], S["P"], S["G"], S["H"], S["D"], S["M"]
    ok = lambda s: "pasa" if s["ok"] else "**falla**"
    A("| Control | Qué compara | Conteo | Diferencias | Resultado |")
    A("|---|---|---|---|---|")
    A(f"| R | La base por este código contra `exp20_50k.json` (lectura principal) | {R_['celdas']} celdas, {n(R_['metricas'])} métricas | máxima {R_['max_dif']:g} | {ok(R_)} |")
    A(f"| P | Candidata e informativas, lecturas principal y A1, contra `exp20_50k.json` (principal y «adversa») | {P_['celdas']} celdas, {n(P_['metricas'])} métricas | máxima {P_['max_dif']:g} | {ok(P_)} |")
    A(f"| G | Referencia día por día sin el día sin operar contra el motor: cada fondeada contra `fund18` (retiros con día y monto, quiebre, día final) y la plaza completa "
      f"contra `seat18` (cobros, compras por tipo, evals), todos los caminos de las tres configuraciones | {n(G_['fondeadas'])} fondeadas ({n(G_['retiros'])} retiros, "
      f"{n(G_['quiebres'])} quiebres, {n(G_['terminadas_en_el_quinto'])} terminadas en el quinto retiro); {n(G_['caminos'])} caminos, {n(G_['evals'])} evals | "
      f"{G_['difs']} fondeadas distintas, monto máximo {G_['max_dif_monto']:g}; plaza {G_['difs_plaza']} (máxima {G_['max_dif_plaza']:g}) | {ok(G_)} |")
    A(f"| H | A2 (motor con reparto 0,91675) contra 0,965 × la principal; A4 contra 0,965 × A3 (referencia) | {n(H_['cobros_A2'])} cobros A2; {n(H_['cobros_A4'])} cobros A4 | "
      f"máxima {H_['max_dif_A2']:.1e} / {H_['max_dif_A4']:.1e}; días distintos {H_['dias_distintos_A2']} / {H_['dias_distintos_A4']}; compras y evals distintas {H_['compras_distintas_A2']} y {H_['evals_distintas_A2']} | {ok(H_)} |")
    A(f"| D | A3: el día siguiente a cada pedido tiene resultado 0, el saldo no cambia, no califica y el ciclo queda con 0 días que califican; tras el quinto retiro la plaza "
      f"no compra ese día; ningún día anulado sin pedido | {n(D_['retiros'])} pedidos: {n(D_['dias_anulados'])} días anulados, {n(D_['plaza_quieta_tras_el_quinto'])} días de plaza "
      f"quieta tras el quinto, {n(D_['pedidos_en_el_ultimo_dia'])} pedidos el último día del camino | {D_['violaciones']} violaciones, {D_['anulados_sin_pedido']} anulados sin pedido, "
      f"{D_['compras_en_dia_quieto']} compras y {D_['cobros_en_dia_anulado']} cobros en días anulados | {ok(D_)} |")
    A(f"| M (informativo) | Métricas por camino agregadas contra `exp12_fast_payout.stats` | {n(M_['comparaciones'])} comparaciones | máxima {M_['max_dif']:.1e} | {ok(M_)} |")
    A("")
    A(f"De los {n(D_['dias_anulados'])} días anulados, en {n(D_['mercado_distinto_de_0'])} el mercado habría dado un resultado distinto de 0 "
      f"({n(D_['habrian_calificado'])} habrían calificado, ≥ $200; {n(D_['perdidas_evitadas'])} habrían perdido).\n")

    # -------------------------------------------------------------------------------------------------------------- desvíos
    A("## Desvíos del plan\n")
    A("Nada del plan se cambió. Donde el plan no dice cómo, se eligió lo siguiente:\n")
    A("1. **Quinto retiro con A3.** El quinto retiro termina la cuenta el día *d* (como en el motor). El plan no dice qué pasa con la plaza al día siguiente; se tomó la lectura "
      f"más cara: la plaza queda quieta el día *d* + 1 (el pedido se hace ese día) y la eval nueva arranca en *d* + 2 ({n(D_['plaza_quieta_tras_el_quinto'])} casos en la corrida).")
    A(f"2. **Día del cobro con A3.** El retiro se calcula con el saldo de *d* y el cobro se anota el día *d*, como en el motor (la demora del cobro no se modela, como fija el plan). "
      f"Un pedido el último día del camino ({n(D_['pedidos_en_el_ultimo_dia'])} casos) se cobra aunque el día sin operar caería fuera del horizonte.")
    A("3. **El día anulado** tampoco cuenta como día operado del ciclo ni entra en el mejor día del ciclo; en la Flex fondeada no hay mínimo de días operados ni consistencia, "
      "así que no cambia nada. No se mira el quiebre ese día (no hay posición).")
    A("4. **Referencia extendida.** `ref_gen21` es una copia de `exp20_50k.ref_gen` con el día sin operar; devuelve el monto bruto y el reparto se aplica afuera (cobro = reparto × "
      "monto, la misma cuenta que hace `fund18`), para que A3 y A4 salgan de una sola pasada. El control G compara contra el motor, no contra la `ref_gen` original.")
    A(f"5. **Semilla de los remuestreos:** el plan no la fija; se usó {out['semilla_mc']}, con un juego de {n(out['NBOOT'])} remuestreos por celda (edge, período), el mismo para todas las "
      "configuraciones y lecturas de esa celda.")
    A("6. **Operaciones cortas.** El plan llama a la de una barra «cota superior de las de menos de 10 segundos»; en rigor una operación de menos de 10 segundos puede ocupar "
      "dos barras, así que la cota estricta es la de hasta 2 barras. Se informan las dos. Se mide sobre la lista completa y por período, no por ciclo como la firma.")
    A("7. **Control M** (métricas por camino contra `stats`) se agregó como informativo: las diferencias pareadas usan los resultados por camino y la regla usa `stats`.\n")

    # ---------------------------------------------------------------------------------------------------------- no modelado
    A("## Qué no está modelado\n")
    A("- El cargo «de hasta 3,5 %» se toma entero y sobre lo cobrado; la fuente no dice la base ni el valor por medio de pago.")
    A("- De las dos redacciones sobre cuándo se puede pedir el retiro (un día sin operar, o esperar al cierre) se modela la más cara.")
    A("- El programa disciplinario y la regla de «account rolling» (sin umbral publicado): solo se informan las compras de evals por año.")
    A("- La comisión real de MNQ en la firma: se usa $1,90 por contrato + 1 tick por lado, como en todo el proyecto (la firma solo publica un ejemplo de NQ a $2,88 por lado).")
    A("- La demora del cobro (la firma promete 24 horas; la transferencia bancaria queda fuera) y los topes por medio de cobro (USDT hasta $1.000 por retiro; el retiro neto máximo es 1.425).")
    A("- El descuento por micro-scalping por ciclo (se informa la fracción de la ganancia con barras de 1 minuto) y el cierre de las 16:10 ET (la lista no tiene salidas después).")
    A("- La ganancia que queda en la cuenta al concluir tras el quinto retiro no se cobra (como en el motor). El paso a live a los 15 retiros del perfil no se modela.")
    A("- El precio de promoción ($74,99 las dos primeras compras con el cupón FNFLEX) no tiene fecha de fin; si un reset cuenta como una de las dos primeras compras no está "
      "publicado (el modelo cuenta toda compra, como el 20). A1 y A4 usan la lista en todas las compras, también en los resets.")
    A("- Es una simulación con caminos remuestreados de 2020-26: se informan siempre los tres casos (edge completo, −35 % y cero) y no se prometen ingresos.\n")

    A("## Cómo repetirlo\n")
    A("```bash\ncd research/mine\npython3 exp21_fnflex_adverse.py --selftest --jobs 2   # solo los controles R, P, G, H, D (no escribe nada)\n"
      "python3 exp21_fnflex_adverse.py --jobs 2              # corrida completa: JSON + este informe\npython3 exp21_fnflex_adverse.py --md                   # rearma el informe desde el JSON\n```\n")
    A(f"Si falta `research/data/nq_1m.npz`: `bash tools/cloud_setup.sh`. La corrida completa tardó {n(out['segundos'])} s con 2 procesos.\n")
    open(path, "w").write("\n".join(L))


# ------------------------------------------------------------------------------------------------------------------- main
if __name__ == "__main__":
    jobs = int(sys.argv[sys.argv.index("--jobs") + 1]) if "--jobs" in sys.argv else 2
    if "--selftest" in sys.argv:
        t0 = time.time(); cand, ctl, PP = compute(1000, jobs, "check"); S = controls(cand, ctl); S["segundos"] = round(time.time() - t0, 1)
        print(json.dumps(S, indent=1, ensure_ascii=False)); sys.exit(0 if S["todos_ok"] else 1)
    if "--md" in sys.argv: out = json.load(open(JS))
    else:
        out = run(1000, jobs); json.dump(out, open(JS, "w"), indent=1, ensure_ascii=False); out = json.load(open(JS))
    print(json.dumps({k: {q: w for q, w in v.items() if q != "por_config"} if isinstance(v, dict) else v for k, v in out["controles"].items()}, ensure_ascii=False))
    print(json.dumps({k: v for k, v in out["veredicto"].items() if k not in ("otras", "regla")}, indent=1, ensure_ascii=False))
    if "mc" in out:
        write_md(out, MD); print("escrito", os.path.normpath(MD))
