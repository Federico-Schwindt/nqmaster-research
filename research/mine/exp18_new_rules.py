"""exp18_new_rules.py (2026-12-12, experimento 18): qué cuenta cobra antes con las reglas de hoy (caja de $1.000).

Regla pre-registrada: docs/PLAN_2026-12-12_exp18.md (commit 93957a2, antes de calcular). Reglas y precios: propfirms_2026-12-12.md.
Motor: prop_wf.race (eval por minuto) y la fondeada diaria de objective.fund_flow, sin cambios de regla. Dos agregados:
  fund18  = objective.fund_flow sin mtm y con tope por número de retiro (fp[22] = n1 retiros con cap1, después cap2);
  seat18  = objective.seat_flow que separa el cobro de retiros (pay) de las compras por tipo (cnt: 0 primera compra, 1 compra nueva
            después de una fondeada, 2 reset después de quebrar la eval, 3 cuota mensual cada `period` días hábiles con la eval abierta).
El flujo de una lista de precios es pay - sum(precio[t] * cnt[t]): el mismo camino se valora con otra lista sin volver a simular.

Run (desde research/mine): python3 exp18_new_rules.py [--jobs N]   -> exp18_new_rules.json + docs/experimentos/18_reglas_nuevas.md
     python3 exp18_new_rules.py --selftest | --md
"""
import os, sys, json, time
import numpy as np
from numba import njit

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from prop_wf import race

EDGE = {0.0: "completo", 0.35: "menos_35", 1.0: "cero"}
RULE = dict(primaria="p44", ruina_35=25.0, ruina_completo=10.0, empate_lucid=2.0, neto_T2_min=0.90)
MIX = (0, 4); B0 = 1000.0; SEED = 20261212; MONTH = 21
EV = {"1c": (0, 1, 1, 0, 0, 0, 0), "2c": (0, 2, 2, 0, 0, 0, 0), "3c": (0, 3, 3, 0, 0, 0, 0), "4c": (0, 4, 4, 0, 0, 0, 0)}
PUBLISHED = {"p44": (45.9, 44.7), "P_ruina": (6.8, 15.7), "neto_med": (4750.0, 3796.0)}       # experimento 12, edge -35 %, T1 / T2
BASE = "Lucid Flex 25K (c) $97 sin límite, 40 % | eval 1c | corte 560"
REF = "Referencia: Flex 25K reglas viejas ($89, 50 %, 1 día) | eval 1c | corte 560"


# ------------------------------------------------------------------------------------------------------------------- motor
@njit(cache=True)
def fund18(FL, FC, fp, idx, s, n, rec, pay):
    """objective.fund_flow sin mtm. Firma 4: el tope es cap1 en los primeros n1 = fp[22] retiros y cap2 después (n1 = 1 es el original).
    rec: 0 primer retiro (offset, -1), 1 caja, 2 quiebre (offset, -1), 3 retiros, 4 última posición. pay[d] += cobro del día d."""
    firm = int(fp[0]); c1 = fp[1]; X = fp[2]; S = fp[3]; K = int(fp[4]); cap1 = fp[5]; cap2 = fp[6]; Q = fp[7]; npmax = int(fp[8]); D = fp[9]
    lock = 100.0; lop = 0.0; B = 0.0; frac = 1.0; minreq = 500.0; minprof = 0.0; pc = 0.0; nq = 0.0; qthr = 0.0; md = 0.0; split = 0.9; n1 = 1
    if firm == 4:
        lock = fp[10]; lop = fp[11]; B = fp[12]; frac = fp[13]; minreq = fp[14]; minprof = fp[15]; pc = fp[16]; nq = fp[17]; qthr = fp[18]; md = fp[19]; split = fp[20]
        n1 = int(fp[22])
    bal = 0.0; pk = 0.0; cash = 0.0; m = 0; cyc0 = 0.0; best = -1e9; nd = 0; qd = 0; locked = False; d = s
    rec[0] = -1.0; rec[2] = -1.0
    while d < n:
        t = idx[d]
        thr = lock if (locked or pk >= D + lock) else pk - D
        cu = bal - thr
        if firm == 3:
            k = 1 + int(cu / S)
            if k > K: k = K
            g = 0 if (k == 1 and cu < c1) else k
        else: g = 0 if cu < c1 else 1
        if bal + FL[g, t] <= thr:
            rec[1] = cash; rec[2] = d - s; rec[3] = m; rec[4] = d; return
        c = FC[g, t]; bal += c; nd += 1
        if bal > pk: pk = bal
        amt = 0.0
        if firm == 0:
            if c >= Q: qd += 1
            if qd >= 5 and bal - cyc0 > 0 and bal >= X:
                a = min(cap1, 0.5 * bal)
                if a >= 500.0: amt = a; qd = 0; locked = True
        elif firm == 1:
            if c > best: best = c
            prof = bal - cyc0; cap = cap1 if m == 0 else cap2; a = min(cap, bal - (D + 100.0))
            if nd >= 3 and prof >= 500.0 and a >= max(500.0, min(X, cap)) and best <= 0.4 * prof:
                amt = a; best = -1e9; nd = 0
        elif firm == 4:
            if c > best: best = c
            if c >= qthr and qthr > 0: qd += 1
            prof = bal - cyc0; cap = cap1 if m < n1 else cap2; a = min(cap, min(bal - B, frac * bal))
            if (a >= max(minreq, min(X, cap)) and prof >= minprof and (pc <= 0.0 or best <= pc * prof) and qd >= nq and nd >= md):
                amt = a; best = -1e9; nd = 0; qd = 0
                if lop > 0: locked = True
        else:
            if bal - X >= 500.0: amt = bal - X
        if amt > 0.0:
            bal -= amt; p = (split if firm == 4 else 0.9) * amt; cash += p; pay[d] += p; m += 1; cyc0 = bal
            if rec[0] < 0: rec[0] = d - s
            if npmax > 0 and m >= npmax:
                rec[1] = cash; rec[3] = m; rec[4] = d; return
        d += 1
    rec[1] = cash; rec[3] = m; rec[4] = n


@njit(cache=True)
def seat18(LO, CL, Hh, ep, FL, FC, fp, idx, s0, end, pay, cnt, period):
    """objective.seat_flow con el cobro (pay) separado de las compras por tipo (cnt[tipo, día]). Devuelve el número de evals.
    Cuota mensual: cada `period` días hábiles desde la compra que abrió la suscripción, mientras la eval sigue abierta; un reset no
    cambia la fecha de cobro y el día de un reset no paga además la cuota."""
    i = s0; k = 0; rec = np.zeros(5); kind = 0; sub0 = s0
    while i < end:
        cnt[kind, i] += 1.0
        if kind != 2: sub0 = i
        r, j = race(LO, CL, Hh, idx, i, end, ep)
        last = j if j < end else end - 1
        if period > 0:
            q = sub0 + period
            while q <= last:
                if q > i: cnt[3, q] += 1.0
                q += period
        k += 1
        if r != 1:
            i = j + 1; kind = 2; continue
        fund18(FL, FC, fp, idx, j + 1, end, rec, pay)
        i = int(rec[4]) + 1; kind = 1
    return k


# -------------------------------------------------------------------------------------------------------------- candidatos
def _ev(T, D, cons, mind, G, dll=0.0, lock=100.0):
    return dict(T=float(T), D=float(D), cons=float(cons), mind=int(mind), G=float(G), dll=float(dll), hard=0, lock=float(lock))


def _gen(**kw):
    d = dict(kind="gen", lock=100.0, lock_on_pay=0.0, B=0.0, n1=1, frac=1.0, minreq=500.0, minprof=0.0, pc=0.0, nq=0.0, qthr=0.0, md=0.0, npmax=0, split=0.9, dll=0.0)
    d.update(kw); return d


def candidates():
    C = []

    def add(name, grupo, plaza, ev, evk, fund, pf, capmix, prices):
        C.append(dict(id=name, grupo=grupo, plaza=plaza, ev=ev, evk=evk, fund=fund, pf=pf, capmix=capmix, prices=prices))

    one = lambda p: (p, p, p, 0.0)
    # Lucid Flex 25K: objetivo 1.250, drawdown 1.000 EOD que se traba en +100; fondeada 5 días >= $100, min(1.000, 50 %), 5 retiros
    LUCID = {"(a) $76 con límite 600, 40 %": (76.0, 600.0, 0.4, 3, (450.0, 375.0, 560.0)), "(b) $83 con límite 600, 50 %": (83.0, 600.0, 0.5, 2, (562.5, 468.75)),
             "(c) $97 sin límite, 40 %": (97.0, 0.0, 0.4, 3, (450.0, 375.0, 560.0)), "(d) $104 sin límite, 50 %": (104.0, 0.0, 0.5, 2, (562.5, 468.75))}
    for v, (fee, dll, cons, mind, Gs) in LUCID.items():
        for G in Gs:
            for e in ("1c", "2c"):
                add(f"Lucid Flex 25K {v} | eval {e} | corte {G:g}", "lucid", f"Lucid Flex 25K {v}", _ev(1250, 1000, cons, mind, G, dll), e,
                    dict(kind="flex", Q=100.0, cap1=1000.0, npmax=5, D=1000.0, dll=dll), (1, 500, 0, 1000, 0), (150, 4),
                    dict(principal=one(fee), cupon=one(round(0.7 * fee, 2))))
    add(REF, "ref", "Referencia", _ev(1250, 1000, 0.5, 1, 560.0), "1c", dict(kind="flex", Q=100.0, cap1=1000.0, npmax=5, D=1000.0, dll=0.0),
        (1, 500, 0, 1000, 0), (150, 4), dict(principal=one(89.0)))
    # FundedNext Rapid Pro 25K + límite diario 500: objetivo 1.500, drawdown 1.000 EOD; fondeada ciclo >= 3 días, ganancia >= 500, 40 %, topes 600 x3 / 850 x2
    FN = _gen(D=1000.0, cap1=600.0, cap2=850.0, n1=3, minreq=250.0, minprof=500.0, pc=0.4, md=3.0, npmax=5, dll=500.0)
    FNP = dict(principal=(44.99, 54.99, 52.99, 0.0), adversa=(79.99, 99.99, 99.99, 0.0))
    for e in ("1c", "2c"):
        for X in (0, 600):
            for Gf in (0, 250):
                pol = f"eval {e} | fondeada pide {'apenas puede' if X == 0 else 'con el tope'}, corte {Gf}"
                add(f"FundedNext Rapid Pro 25K | {pol}", "fnext", "FundedNext Rapid Pro 25K", _ev(1500, 1000, 0.0, 1, 0.0, 500.0), e, FN, (1, 500, Gf, X, 0), (150, 4), FNP)
                for G in (540.0, 450.0):
                    add(f"FundedNext Rapid Pro 25K (eval con consistencia 40 %, corte {G:g}) | {pol}", "fnext_adv", "FundedNext Rapid Pro 25K (lectura adversa)",
                        _ev(1500, 1000, 0.4, 1, G, 500.0), e, FN, (1, 500, Gf, X, 0), (150, 4), FNP)
    # MFFU Rapid EOD 25K + límite diario 500: objetivo 1.500, 30 %, 4 días; fondeada: se retira lo que pase de X cuando sobra >= 500
    for e in ("1c", "2c"):
        for G in (405.0, 337.5):
            for X in (1100, 1600):
                add(f"MFFU Rapid EOD 25K | eval {e} | corte {G:g} | deja {X}", "mffu", "MFFU Rapid EOD 25K", _ev(1500, 1000, 0.3, 4, G, 500.0), e,
                    dict(kind="mffu", npmax=0, D=1000.0, dll=500.0), (1, 500, 0, X, 0), (150, 4), dict(principal=one(145.0), cupon=(72.5, 87.0, 87.0, 0.0)))
    # MFFU Builder 25K: objetivo 1.500, sin consistencia, 1 día; fondeada colchón 1.100, ciclo >= 250, 2 días >= 100, 50 %, 250-1.000, 80 %, 5 retiros
    BU = _gen(D=1000.0, B=1100.0, cap1=1000.0, cap2=1000.0, minreq=250.0, minprof=250.0, pc=0.5, nq=2.0, qthr=100.0, npmax=5, split=0.8, dll=600.0)
    for e in ("1c", "2c"):
        for X in (0, 1000):
            for Gf in (0, 250):
                add(f"MFFU Builder 25K | eval {e} | fondeada pide {'apenas puede' if X == 0 else 'con el tope'}, corte {Gf}", "mffu", "MFFU Builder 25K",
                    _ev(1500, 1000, 0.0, 1, 0.0, 600.0), e, BU, (1, 500, Gf, X, 0), (150, 4), dict(principal=one(105.0), cupon=(52.5, 63.0, 63.0, 0.0)))
    # FTMO Futures Growth 50K (mapeo inferido): cuota mensual 119, reset 109; objetivo 3.000, drawdown 2.000 EOD que se traba en el saldo inicial, 40 %
    FT = _gen(D=2000.0, lock=0.0, cap1=2500.0, cap2=2500.0, frac=0.5, minreq=20.0, minprof=1.0, nq=4.0, qthr=150.0, md=4.0, npmax=0, dll=1000.0)
    for e in ("2c", "3c", "4c"):
        for G in (1080.0, 900.0):
            for X in (0, 500, 1000):
                add(f"FTMO Growth 50K | eval {e} | corte {G:g} | fondeada pide {'apenas puede' if X == 0 else 'con ' + str(X)}", "ftmo", "FTMO Futures Growth 50K",
                    _ev(3000, 2000, 0.4, 1, G, 0.0, 0.0), e, FT, (1, 1000, 0, X, 0), (300, 4), dict(principal=(119.0, 119.0, 109.0, 119.0)))
    return C


def tiers18(FU, hc, c, n1=None):
    k, cc, G, X, L = c["pf"]; fd = c["fund"]; dll = float(fd.get("dll", 0.0))
    rows = [FU.vec(hc, c["capmix"], k, G, L, dll), FU.vec(hc, MIX, k, G, L, dll)]
    fp = np.zeros(23); fp[22] = 1
    if fd["kind"] == "gen":
        fp[:22] = (4, cc, X, 1e9, 1, fd["cap1"], fd["cap2"], 0, fd["npmax"], fd["D"], fd["lock"], fd["lock_on_pay"], fd["B"], fd["frac"], fd["minreq"],
                   fd["minprof"], fd["pc"], fd["nq"], fd["qthr"], fd["md"], fd["split"], 0.0)
        fp[22] = fd["n1"] if n1 is None else n1
    else:
        fp[:10] = ({"flex": 0, "mffu": 2}[fd["kind"]], cc, X, 1e9, 1, fd.get("cap1", 0.0), fd.get("cap2", 0.0), fd.get("Q", 0.0), fd["npmax"], fd["D"])
    return np.ascontiguousarray(np.array([r[0] for r in rows])), np.ascontiguousarray(np.array([r[1] for r in rows])), fp


def setup():
    import exp12_fast_payout as E, objective as O
    P = O.P
    days, M, FU, PER = O.setup(); E.add_mix(P, M, 150, 4)
    return E, O, P, days, M, FU, PER


def paths_of(P, ii, H, NB):
    rng = np.random.default_rng(SEED)
    return [P.boot_idx(ii[0], ii[-1] + 1, H, rng) for _ in range(NB)]


def flows_of(pay, cnt, price):
    return pay - (price[0] * cnt[:, 0] + price[1] * cnt[:, 1] + price[2] * cnt[:, 2] + price[3] * cnt[:, 3])


def sim(P, M, FU, hc, Hh, c, paths, H, n1=None):
    LO, CL, _ = M[MIX]; ep = P.ep_of(c["ev"], EV[c["evk"]]); FL, FC, fp = tiers18(FU, hc, c, n1)
    period = MONTH if c["prices"]["principal"][3] > 0 else 0
    NB = len(paths); pay = np.zeros((NB, H)); cnt = np.zeros((NB, 4, H)); nev = np.zeros(NB)
    for b, bi in enumerate(paths): nev[b] = seat18(LO, CL, Hh, ep, FL, FC, fp, bi, 0, H, pay[b], cnt[b], period)
    return pay, cnt, nev, (ep, FL, FC, fp)


def cell(arg):
    """Un (edge, período): todas las configuraciones sobre los mismos caminos."""
    hc, per, NB = arg
    E, O, P, days, M, FU, PER = setup(); H = O.H
    Hh = P.haircut(days, M[MIX][2], hc); paths = paths_of(P, PER[per], H, NB); out = {}
    for c in candidates():
        pay, cnt, nev, _ = sim(P, M, FU, hc, Hh, c, paths, H)
        r = {}
        for rd, price in c["prices"].items():
            r[rd] = E.stats(flows_of(pay, cnt, price), nev, B0)
            r[rd]["cuotas_anio"] = float(cnt[:, 3].sum(axis=1).mean())
        out[c["id"]] = r
    return hc, per, out


def run(NB=1000, jobs=1):
    t0 = time.time(); st = selftest()
    if not (st["A"]["ok"] and st["B"]["ok"]):
        return dict(NB=NB, regla=RULE, selftest=st, veredicto=dict(texto="sin veredicto: fallan los autotests"))
    cells = [(hc, per, NB) for hc in EDGE for per in ("T1", "T2")]
    if jobs > 1:
        import multiprocessing as mp
        with mp.get_context("spawn").Pool(jobs) as pool: res = pool.map(cell, cells)
    else: res = [cell(a) for a in cells]
    C = candidates()
    out = dict(B=B0, NB=NB, regla=RULE, selftest=st,
               candidatos={c["id"]: dict(grupo=c["grupo"], plaza=c["plaza"], evk=c["evk"], pf=list(c["pf"]), precios=c["prices"], ev=c["ev"], r={}) for c in C})
    for hc, per, o in res:
        for cid, r in o.items():
            for rd, v in r.items(): out["candidatos"][cid]["r"].setdefault(rd, {})[f"{EDGE[hc]} | {per}"] = v
    out["veredicto"] = verdict(out); out["diagnostico_dll"] = dll_diag(); out["segundos"] = round(time.time() - t0, 1)
    return out


def dll_diag():
    """Descriptivo, no decide nada: a 1 contrato, cuántos días tocan el límite diario y cómo habrían terminado sin él."""
    E, O, P, days, M, FU, PER = setup(); LO, CL, FIN = M[MIX]; out = {}
    for hc in P.HC[:2]:
        Hh = P.haircut(days, FIN, hc)
        for per, ii in PER.items():
            cl = CL[ii] - Hh[ii][:, None]; fin = FIN[ii] - Hh[ii]
            for L in (500.0, 600.0):
                hit = (cl <= -L).any(axis=1); cut = np.array([cl[d, np.argmax(cl[d] <= -L)] for d in np.nonzero(hit)[0]])
                out[f"{EDGE[hc]} | {per} | {L:.0f}"] = dict(dias_pct=100 * float(hit.mean()), cierre_sin=float(fin[hit].mean()), cierre_con=float(cut.mean()),
                                                           media_dia=float(fin.mean()), costo_dia=float((fin[hit] - cut).sum() / len(ii)))
    return out


# -------------------------------------------------------------------------------------------------------------- autotests
def selftest(NBA=300, NBB=1000):
    """A: seat18 + fund18 (n1 = 1, sin cuota) = objective.seat_flow, día por día, todas las configuraciones.  B: la referencia reproduce
    el experimento 12.  C: las cuotas mensuales coinciden con un recorrido independiente del calendario.  D: los topes por número de
    retiro (n1 = 3) se respetan y con cap1 = cap2 el parámetro no cambia nada."""
    E, O, P, days, M, FU, PER = setup(); H = O.H; LO, CL, _ = M[MIX]; C = candidates(); t0 = time.time()
    A = dict(comparaciones=0, max_dif=0.0); Cc = dict(caminos=0, difs=0); Dd = dict(retiros=0, violaciones=0, max_dif_caps_iguales=0.0)
    Bres = {}
    for hc in P.HC:
        Hh = P.haircut(days, M[MIX][2], hc)
        for per in ("T1", "T2"):
            paths = paths_of(P, PER[per], H, NBA)
            for c in C:
                pay, cnt, nev, (ep, FL, FC, fp) = sim(P, M, FU, hc, Hh, c, paths, H, n1=1)
                ref = np.zeros((NBA, H)); mtm = np.zeros(H); evb = np.zeros((O.MAXEV, 5)); fee = 100.0
                for b, bi in enumerate(paths):
                    mtm[:] = 0; O.seat_flow(LO, CL, Hh, ep, fee, FL, FC, fp, bi, 0, H, ref[b], mtm, evb, 0.0)
                mine = pay - fee * cnt[:, :3].sum(axis=1)
                A["comparaciones"] += NBA; A["max_dif"] = max(A["max_dif"], float(np.abs(mine - ref).max()))
                if c["grupo"] == "ftmo":                      # C: cuotas con la eval abierta, contadas día por día
                    for b, bi in enumerate(paths[:60]):
                        Cc["caminos"] += 1; Cc["difs"] += int(not np.array_equal(cnt[b, 3], monthly_ref(LO, CL, Hh, ep, FL, FC, fp, bi, H)))
                if c["fund"].get("n1", 1) > 1:                # D: topes por número de retiro
                    fp3 = fp.copy(); fp3[22] = c["fund"]["n1"]; rec = np.zeros(5)
                    for b, bi in enumerate(paths[:100]):
                        p3 = np.zeros(H); fund18(FL, FC, fp3, bi, 0, H, rec, p3); am = p3[p3 > 0] / c["fund"]["split"]
                        Dd["retiros"] += len(am)
                        Dd["violaciones"] += int((am[:c["fund"]["n1"]] > c["fund"]["cap1"] + 1e-9).sum() + (am[c["fund"]["n1"]:] > c["fund"]["cap2"] + 1e-9).sum())
                        fq = fp.copy(); fq[6] = fq[5]; fr = fq.copy(); fr[22] = 3; pa = np.zeros(H); pb = np.zeros(H)
                        fund18(FL, FC, fq, bi, 0, H, rec, pa); fund18(FL, FC, fr, bi, 0, H, rec, pb)
                        Dd["max_dif_caps_iguales"] = max(Dd["max_dif_caps_iguales"], float(np.abs(pa - pb).max()))
            if hc == 0.35:                                    # B: la referencia con 1.000 caminos
                cr = [c for c in C if c["id"] == REF][0]; pb_ = paths_of(P, PER[per], H, NBB)
                pay, cnt, nev, _ = sim(P, M, FU, hc, Hh, cr, pb_, H)
                Bres[per] = E.stats(flows_of(pay, cnt, cr["prices"]["principal"]), nev, B0)
    A["ok"] = bool(A["max_dif"] < 1e-9)
    Bd = {k: [round(Bres["T1"][k], 1 if k != "neto_med" else 0), round(Bres["T2"][k], 1 if k != "neto_med" else 0)] for k in PUBLISHED}
    Bok = all(abs(Bd[k][i] - PUBLISHED[k][i]) < (0.051 if k != "neto_med" else 0.51) for k in PUBLISHED for i in (0, 1))
    return dict(A=A, B=dict(obtenido=Bd, publicado={k: list(v) for k, v in PUBLISHED.items()}, ok=bool(Bok)), C=dict(Cc, ok=Cc["difs"] == 0),
                D=dict(Dd, ok=Dd["violaciones"] == 0 and Dd["max_dif_caps_iguales"] < 1e-9), segundos=round(time.time() - t0, 1))


def monthly_ref(LO, CL, Hh, ep, FL, FC, fp, idx, H):
    """Cuotas mensuales contadas día por día: un día paga cuota si la eval está abierta, es múltiplo de 21 días desde la compra que
    abrió la suscripción, no es ese día de compra y no es un día de reset."""
    state = np.zeros(H, np.int64); sub = np.full(H, -1, np.int64); buy = np.zeros(H, np.int64); i = 0; kind = 0; sub0 = 0; rec = np.zeros(5); pay = np.zeros(H)
    while i < H:
        if kind != 2: sub0 = i
        buy[i] = 1 + kind
        r, j = race(LO, CL, Hh, idx, i, H, ep); last = min(j, H - 1)
        state[i:last + 1] = 1; sub[i:last + 1] = sub0
        if r != 1: i = j + 1; kind = 2; continue
        fund18(FL, FC, fp, idx, j + 1, H, rec, pay); i = int(rec[4]) + 1; kind = 1
    out = np.zeros(H)
    for d in range(H):
        if state[d] == 1 and buy[d] == 0 and d > sub[d] and (d - sub[d]) % MONTH == 0: out[d] = 1.0
    return out


# --------------------------------------------------------------------------------------------------------------- veredicto
def R(c, edge, per, rd="principal"):
    return c["r"][rd][f"{edge} | {per}"]


def ok(c, per, rd="principal"):
    a, b = R(c, "menos_35", per, rd), R(c, "completo", per, rd)
    return bool(a["P_ruina"] <= RULE["ruina_35"] and b["P_ruina"] <= RULE["ruina_completo"] and a["neto_med"] > 0)


def confirms(c, base, rd="principal", rdb="principal"):
    a, b = R(c, "menos_35", "T2", rd), R(base, "menos_35", "T2", rdb)
    return dict(restricciones=ok(c, "T2", rd), primaria=a["p44"], primaria_base=b["p44"], neto=a["neto_med"], neto_base=b["neto_med"],
                gana_primaria=bool(a["p44"] > b["p44"]), neto_ok=bool(a["neto_med"] >= RULE["neto_T2_min"] * b["neto_med"]),
                confirma=bool(ok(c, "T2", rd) and a["p44"] > b["p44"] and a["neto_med"] >= RULE["neto_T2_min"] * b["neto_med"]))


def verdict(out):
    C = out["candidatos"]; pri = lambda k, per="T1", rd="principal": R(C[k], "menos_35", per, rd)["p44"]; base = C[BASE]
    comp = [k for k, c in C.items() if c["grupo"] in ("lucid", "fnext", "mffu")]
    elig = [k for k in comp if ok(C[k], "T1")]
    V = dict(base=BASE, candidatos=len(comp), elegibles_T1=len(elig), base_T1=pri(BASE), base_T2=pri(BASE, "T2"), base_elegible_T1=ok(base, "T1"), base_cumple_T2=ok(base, "T2"))
    if not elig:
        V.update(texto="sin cambio", motivo="ninguna configuración cumple las restricciones en T1"); return V
    rank = sorted(elig, key=lambda k: (-pri(k), k)); best = rank[0]; pick = best
    luc = [k for k in rank if C[k]["grupo"] == "lucid"]
    if C[best]["grupo"] != "lucid" and luc and pri(best) - pri(luc[0]) <= RULE["empate_lucid"]: pick = luc[0]
    V.update(mejor_T1=best, mejor_T1_primaria=pri(best), mejor_lucid_T1=luc[0] if luc else None, mejor_lucid_T1_primaria=pri(luc[0]) if luc else None,
             elegido=pick, primaria_T1=pri(pick), primaria_T2=pri(pick, "T2"), ranking_T1=[(k, round(pri(k), 1)) for k in rank[:12]],
             mejor_por_plaza_T1={pl: max((k for k in elig if C[k]["plaza"] == pl), key=pri) for pl in sorted({C[k]["plaza"] for k in elig})})
    if pick == BASE:
        V.update(texto="sin cambio", motivo="la base ya es la elegida de T1")
    else:
        cf = confirms(C[pick], base); V["confirmacion_T2"] = cf
        if not cf["confirma"]: V.update(texto="sin cambio", motivo="la elegida de T1 no confirma en T2")
        else:
            # robustez: la elegida a su precio más caro y con su regla más dura; la base a su precio más barato (cupón)
            if C[pick]["grupo"] == "fnext":
                tw = [k for k, c in C.items() if c["grupo"] == "fnext_adv" and c["evk"] == C[pick]["evk"] and c["pf"] == C[pick]["pf"]]
                twin = max(tw, key=lambda k: (pri(k, "T1", "adversa"), k)); rob = confirms(C[twin], base, "adversa", "cupon"); rob["gemela"] = twin
            else:
                rob = confirms(C[pick], base, "principal", "cupon"); rob["gemela"] = pick
            V["robustez_T2"] = rob
            V.update(texto="cambio confirmado" if rob["confirma"] else "cambio condicional al precio",
                     motivo="confirma en T2 con la lectura principal" + (" y con la adversa" if rob["confirma"] else "; con la lectura adversa no"))
    # dentro de Lucid: corte de ganancia de la variante (c) a 1 contrato, y variante (a) contra la base
    cs = {k: c for k, c in C.items() if c["plaza"].startswith("Lucid Flex 25K (c)") and c["evk"] == "1c"}
    ce = [k for k in cs if ok(cs[k], "T1")]
    if ce:
        g = max(ce, key=lambda k: (pri(k), k)); gt2 = pri(g, "T2")
        V["lucid_corte"] = dict(mejor_T1=g, primaria_T1=pri(g), primaria_T2=gt2, base_T1=pri(BASE), base_T2=pri(BASE, "T2"), cumple_T2=ok(C[g], "T2"),
                                cambia=bool(g != BASE and ok(C[g], "T2") and gt2 >= pri(BASE, "T2")), tabla={k: [round(pri(k), 1), round(pri(k, "T2"), 1)] for k in cs})
    else: V["lucid_corte"] = dict(mejor_T1=None, cambia=False, tabla={k: [round(pri(k), 1), round(pri(k, "T2"), 1)] for k in cs})
    av = [k for k, c in C.items() if c["plaza"].startswith("Lucid Flex 25K (a)") and ok(c, "T1")]
    if av:
        a = max(av, key=lambda k: (pri(k), k)); V["lucid_a_contra_c"] = dict(mejor_T1=a, primaria_T1=pri(a), **confirms(C[a], base))
    ft = [k for k, c in C.items() if c["grupo"] == "ftmo" and ok(c, "T1")]
    if ft:
        f = max(ft, key=lambda k: (pri(k), k)); V["ftmo_condicional"] = dict(mejor_T1=f, primaria_T1=pri(f), **confirms(C[f], base))
    else: V["ftmo_condicional"] = dict(mejor_T1=None, motivo="ninguna configuración de FTMO cumple las restricciones en T1")
    return V


if __name__ == "__main__":
    JS = os.path.join(HERE, "exp18_new_rules.json"); MD = os.path.join(HERE, "..", "..", "docs", "experimentos", "18_reglas_nuevas.md")
    if "--selftest" in sys.argv:
        print(json.dumps(selftest(), indent=1, ensure_ascii=False)); sys.exit(0)
    if "--md" in sys.argv: out = json.load(open(JS))
    else:
        jobs = int(sys.argv[sys.argv.index("--jobs") + 1]) if "--jobs" in sys.argv else 1
        out = run(1000, jobs); json.dump(out, open(JS, "w"), indent=1, ensure_ascii=False)
    print(json.dumps(out["selftest"], ensure_ascii=False)); print(json.dumps(out["veredicto"], indent=1, ensure_ascii=False)[:6000])
    if os.path.exists(os.path.join(HERE, "exp18_report.py")) and "texto" in out["veredicto"] and "candidatos" in out:
        import exp18_report; exp18_report.write_md(out, MD); print("escrito", MD)
