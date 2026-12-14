"""exp18b_no_dll.py (2026-12-12, experimento 18b): las cuentas sin límite diario que el experimento 18 no midió (caja de $1.000).

Regla pre-registrada: docs/PLAN_2026-12-12_exp18b.md (commit ba24285, antes de calcular). Motor: el del experimento 18, importado sin
tocarlo (exp18_new_rules: fund18, seat18, tiers18, sim, paths_of, flows_of, _ev, _gen) y las métricas de exp12_fast_payout.stats.
Mismos caminos y misma semilla, así cada cifra queda pareada con las del 18.

Compiten: FundedNext Rapid Pro 25K y MFFU Rapid EOD 25K SIN límite diario (dll = 0 en la eval y en la fondeada, precios propios), con
la grilla del 18 valor por valor. Base: Lucid Flex 25K (c) $97, eval 1 contrato, corte 450 (preset Lucid25K de hoy).
Solo informativo: FTMO Growth 50K (eval 2c, corte 1080) con cinco lecturas adversas de sus reglas, de a una y todas juntas.

Autotests: R (las hermanas con límite diario, la base y FTMO L0 reproducen exp18_new_rules.json por este camino de código),
A (seat18 + fund18 = objective.seat_flow sobre todas las configuraciones), P (dos predicciones de FTMO escritas en el plan),
S (las cuentas nuevas no llevan límite diario y sus vectores de fondeada difieren de los de la hermana solo en los días que lo tocan).

Run (desde research/mine): python3 exp18b_no_dll.py [--jobs 2]  -> exp18b_no_dll.json + docs/experimentos/18b_sin_limite_diario.md
     python3 exp18b_no_dll.py --selftest [--jobs 2] | --md
"""
import os, sys, json, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import exp18_new_rules as X
from exp18_new_rules import _ev, _gen, EDGE, RULE, MIX, B0, R, ok, confirms

BASE = "Lucid Flex 25K (c) $97 sin límite, 40 % | eval 1c | corte 450"
FN18 = "FundedNext Rapid Pro 25K | eval 2c | fondeada pide apenas puede, corte 250"      # la elegida de T1 en el experimento 18
J18 = os.path.join(HERE, "exp18_new_rules.json")
MAXJOBS = 2; TOL = 1e-9; NBOOT = 2000; SEED_MC = 182
COMP = ("fnext_sin", "mffu_sin")
# lecturas adversas de FTMO: clave -> (descripción, parámetros que cambian)
READ = {"L0": ("tal cual el experimento 18", {}),
        "L1": ("mínimo 3 días en la eval", dict(mind=3)),
        "L2": ("día que califica ≥ $200", dict(qthr=200.0)),
        "L3": ("retiro mínimo $500", dict(minreq=500.0)),
        "L4": ("ciclo de retiro de 5 días", dict(md=5.0)),
        "L5": ("el drawdown se traba después de un retiro", dict(lock_on_pay=1.0)),
        "L6": ("las cinco juntas", dict(mind=3, qthr=200.0, minreq=500.0, md=5.0, lock_on_pay=1.0))}
CHECK_READ = ("L0", "L1", "L3")


# -------------------------------------------------------------------------------------------------------------- candidatos
def _one(p):
    return (p, p, p, 0.0)


def lucid_base():
    return [dict(id=BASE, grupo="base", plaza="Lucid Flex 25K (c) $97 sin límite, 40 %", ev=_ev(1250, 1000, 0.4, 3, 450.0, 0.0), evk="1c",
                 fund=dict(kind="flex", Q=100.0, cap1=1000.0, npmax=5, D=1000.0, dll=0.0), pf=(1, 500, 0, 1000, 0), capmix=(150, 4),
                 prices=dict(principal=_one(97.0), cupon=_one(round(0.7 * 97.0, 2))), en18=BASE)]


def fnext(dll):
    """FundedNext Rapid Pro 25K. dll = 500: la hermana del experimento 18 (mismo id). dll = 0: la cuenta nueva y sus gemelas adversas."""
    sin = dll <= 0; nom = "FundedNext Rapid Pro 25K" + (" sin límite diario" if sin else ""); out = []
    FN = _gen(D=1000.0, cap1=600.0, cap2=850.0, n1=3, minreq=250.0, minprof=500.0, pc=0.4, md=3.0, npmax=5, dll=float(dll))
    if sin: PR = dict(principal=(64.99, 74.99, 72.99, 0.0), adversa=(79.99, 99.99, 99.99, 0.0), base_ayuda=_one(125.99), precio_con_limite=(44.99, 54.99, 52.99, 0.0))
    else: PR = dict(principal=(44.99, 54.99, 52.99, 0.0), adversa=(79.99, 99.99, 99.99, 0.0))
    for e in ("1c", "2c"):
        for Xp in (0, 600):
            for Gf in (0, 250):
                pol = f"eval {e} | fondeada pide {'apenas puede' if Xp == 0 else 'con el tope'}, corte {Gf}"; tw = f"FundedNext Rapid Pro 25K | {pol}"
                out.append(dict(id=f"{nom} | {pol}", grupo="fnext_sin" if sin else "fnext_dll", plaza=nom, ev=_ev(1500, 1000, 0.0, 1, 0.0, dll), evk=e, fund=FN,
                                pf=(1, 500, Gf, Xp, 0), capmix=(150, 4), prices=PR, hermana=tw if sin else None, en18=None if sin else tw))
                if not sin: continue
                for G in (540.0, 450.0):
                    out.append(dict(id=f"{nom} (eval con consistencia 40 %, corte {G:g}) | {pol}", grupo="fnext_sin_adv", plaza=nom + " (lectura adversa)",
                                    ev=_ev(1500, 1000, 0.4, 1, G, dll), evk=e, fund=FN, pf=(1, 500, Gf, Xp, 0), capmix=(150, 4), prices=PR))
    return out


def mffu(dll):
    """MFFU Rapid EOD 25K. dll = 500: la hermana del experimento 18 (mismo id). dll = 0: la cuenta nueva ($162 de lista)."""
    sin = dll <= 0; nom = "MFFU Rapid EOD 25K" + (" sin límite diario" if sin else ""); out = []
    if sin: PR = dict(principal=_one(162.0), cupon=(81.0, 97.2, 97.2, 0.0), precio_con_limite=_one(145.0))
    else: PR = dict(principal=_one(145.0), cupon=(72.5, 87.0, 87.0, 0.0))
    for e in ("1c", "2c"):
        for G in (405.0, 337.5):
            for Xp in (1100, 1600):
                pol = f"eval {e} | corte {G:g} | deja {Xp}"; tw = f"MFFU Rapid EOD 25K | {pol}"
                out.append(dict(id=f"{nom} | {pol}", grupo="mffu_sin" if sin else "mffu_dll", plaza=nom, ev=_ev(1500, 1000, 0.3, 4, G, dll), evk=e,
                                fund=dict(kind="mffu", npmax=0, D=1000.0, dll=float(dll)), pf=(1, 500, 0, Xp, 0), capmix=(150, 4), prices=PR,
                                hermana=tw if sin else None, en18=None if sin else tw))
    return out


def ftmo_id(read, Xp):
    pol = f"fondeada pide {'apenas puede' if Xp == 0 else 'con ' + str(Xp)}"
    return f"FTMO Growth 50K{'' if read == 'L0' else ' [' + read + ']'} | eval 2c | corte 1080 | {pol}"


def ftmo(read):
    """FTMO Growth 50K, eval 2c, corte 1080, las tres políticas de fondeada del 18. L0 lleva el id del experimento 18."""
    kw = READ[read][1]; out = []
    FT = _gen(D=2000.0, lock=0.0, cap1=2500.0, cap2=2500.0, frac=0.5, minreq=20.0, minprof=1.0, nq=4.0, qthr=150.0, md=4.0, npmax=0, dll=1000.0)
    FT.update({k: v for k, v in kw.items() if k != "mind"})
    for Xp in (0, 500, 1000):
        out.append(dict(id=ftmo_id(read, Xp), grupo="ftmo", plaza="FTMO Futures Growth 50K", lectura=read, X=Xp, ev=_ev(3000, 2000, 0.4, kw.get("mind", 1), 1080.0, 0.0, 0.0),
                        evk="2c", fund=FT, pf=(1, 1000, 0, Xp, 0), capmix=(300, 4), prices=dict(principal=(119.0, 119.0, 109.0, 119.0)),
                        en18=ftmo_id("L0", Xp) if read == "L0" else None))
    return out


def candidates(which="all"):
    """check: solo lo que tiene cifra publicada o predicha (autotests R y P). all: además las cuentas nuevas y todas las lecturas de FTMO."""
    C = lucid_base() + fnext(500.0) + mffu(500.0)
    if which == "check":
        for rd in CHECK_READ: C += ftmo(rd)
        return C
    C += fnext(0.0) + mffu(0.0)
    for rd in READ: C += ftmo(rd)
    return C


# -------------------------------------------------------------------------------------------------------------------- celdas
_S = None


def _setup():
    """exp18_new_rules.setup() una vez por proceso (carga los caminos; el caché de vectores diarios de Fund se reusa entre celdas)."""
    global _S
    if _S is None: _S = X.setup()
    return _S


def per_path(flows, pay, B):
    """Por camino, con la caja limitada: día del primer cobro (inf si no cobra antes de quedarse sin caja), neto a 12 meses, cobrado y
    gastado en evals. Misma lógica que exp12_fast_payout.stats (el neto es el de bankroll_seat.with_bankroll)."""
    from bankroll_seat import with_bankroll
    NB, H = flows.shape; first = np.full(NB, np.inf); net = np.zeros(NB); paid = np.zeros(NB); spent = np.zeros(NB)
    for b in range(NB):
        f = flows[b]; net[b], _, _ = with_bankroll(f, B)
        cash = B + np.cumsum(f); bad = np.nonzero(cash < -1e-9)[0]; lim = int(bad[0]) if len(bad) else H
        pos = np.nonzero(f[:lim] > 0)[0]
        if len(pos): first[b] = pos[0] + 1
        paid[b] = pay[b, :lim].sum(); spent[b] = paid[b] - f[:lim].sum()
    return first, net, paid, spent


def cell(arg):
    """Un (edge, período): todas las configuraciones sobre los mismos caminos del experimento 18."""
    hc, per, NB, which = arg
    E, O, P, days, M, FU, PER = _setup(); H = O.H
    Hh = P.haircut(days, M[MIX][2], hc); paths = X.paths_of(P, PER[per], H, NB); out = {}; pp = {}
    for c in candidates(which):
        pay, cnt, nev, _ = X.sim(P, M, FU, hc, Hh, c, paths, H)
        r = {}
        for rd, price in c["prices"].items():
            fl = X.flows_of(pay, cnt, price); r[rd] = E.stats(fl, nev, B0); r[rd]["cuotas_anio"] = float(cnt[:, 3].sum(axis=1).mean())
            if rd == "principal" and c["grupo"] in COMP + ("base",):
                first, net, paid, spent = per_path(fl, pay, B0); pp[c["id"]] = (first, net)
                assert abs(100 * float((first <= 44).mean()) - r[rd]["p44"]) < TOL and abs(float(np.median(net)) - r[rd]["neto_med"]) < TOL
                assert abs(float((paid - spent).mean()) - r[rd]["neto_media"]) < 1e-6
                r[rd]["cobrado_media"] = float(paid.mean()); r[rd]["gastado_media"] = float(spent.mean())
        out[c["id"]] = r
    return hc, per, out, pp


def cell_test(arg):
    """Autotests A y S de un (edge, período)."""
    hc, per, NBA = arg
    E, O, P, days, M, FU, PER = _setup(); H = O.H; LO, CL, _ = M[MIX]
    Hh = P.haircut(days, M[MIX][2], hc); paths = X.paths_of(P, PER[per], H, NBA); C = candidates("all")
    A = dict(configuraciones=len(C), comparaciones=0, max_dif=0.0)
    for c in C:
        pay, cnt, nev, (ep, FL, FC, fp) = X.sim(P, M, FU, hc, Hh, c, paths, H, n1=1)
        ref = np.zeros((NBA, H)); mtm = np.zeros(H); evb = np.zeros((O.MAXEV, 5)); fee = 100.0
        for b, bi in enumerate(paths):
            mtm[:] = 0; O.seat_flow(LO, CL, Hh, ep, fee, FL, FC, fp, bi, 0, H, ref[b], mtm, evb, 0.0)
        mine = pay - fee * cnt[:, :3].sum(axis=1)
        A["comparaciones"] += NBA; A["max_dif"] = max(A["max_dif"], float(np.abs(mine - ref).max()))
    S = dict(evals_nuevas=0, evals_nuevas_con_L=0, hermanas=0, hermanas_sin_L=0, dias=0, dias_tocan=0, dif_fuera=0, dif_dentro=0)
    if per == "T1":                                             # los vectores diarios no dependen del período
        byid = {c["id"]: c for c in C}
        for c in C:
            if c["grupo"] not in COMP + ("fnext_sin_adv",): continue
            S["evals_nuevas"] += 1; S["evals_nuevas_con_L"] += int(P.ep_of(c["ev"], X.EV[c["evk"]])[5] != 0.0 or c["fund"]["dll"] != 0.0)
            if not c.get("hermana"): continue
            tw = byid[c["hermana"]]; dll = tw["fund"]["dll"]; S["hermanas"] += 1
            S["hermanas_sin_L"] += int(P.ep_of(tw["ev"], X.EV[tw["evk"]])[5] != dll or dll <= 0)
            FL0, FC0, _ = X.tiers18(FU, hc, c); FL1, FC1, _ = X.tiers18(FU, hc, tw)
            hit = FL0 <= -dll; dif = (FL0 != FL1) | (FC0 != FC1)
            S["dias"] += int(FL0.size); S["dias_tocan"] += int(hit.sum()); S["dif_fuera"] += int(dif[~hit].sum()); S["dif_dentro"] += int(dif[hit].sum())
    return hc, per, A, S


def pmap(pool, fn, args):
    return pool.map(fn, args, chunksize=1) if pool is not None else [fn(a) for a in args]


def assemble(res, which):
    C = {c["id"]: dict(grupo=c["grupo"], plaza=c["plaza"], evk=c["evk"], pf=list(c["pf"]), precios={k: list(v) for k, v in c["prices"].items()}, ev=c["ev"], fund=c["fund"],
                       lectura=c.get("lectura"), X=c.get("X"), hermana=c.get("hermana"), en18=c.get("en18"), r={}) for c in candidates(which)}
    PP = {}
    for hc, per, o, pp in res:
        PP[(hc, per)] = pp
        for cid, r in o.items():
            for rd, v in r.items(): C[cid]["r"].setdefault(rd, {})[f"{EDGE[hc]} | {per}"] = v
    return C, PP


# ----------------------------------------------------------------------------------------------------------------- autotests
def _maxdif(a, b):
    """Diferencia máxima entre dos bloques de métricas {celda: {métrica: valor}}; inf si falta algo o un None no coincide."""
    mx = 0.0; n = 0
    for ck, st in a.items():
        if ck not in b: return float("inf"), n
        for key, v in st.items():
            w = b[ck].get(key, "falta"); n += 1
            if v is None or w is None: d = 0.0 if v is w else float("inf")
            elif isinstance(w, str): d = float("inf")
            else: d = abs(v - w)
            mx = max(mx, d)
    return mx, n


def check_R(C):
    """Las configuraciones con cifra publicada reproducen exp18_new_rules.json en todas las celdas, métricas y lecturas de precio."""
    J = json.load(open(J18))["candidatos"]; ids = [k for k, c in C.items() if c.get("en18")]; n = 0; mx = 0.0; peor = None
    for k in ids:
        for rd, cells in J[C[k]["en18"]]["r"].items():
            d, m = _maxdif(cells, C[k]["r"].get(rd, {})); n += m
            if d > mx: mx = d; peor = k
    tit = {}
    for k in (BASE, FN18):
        a = lambda key, d: [round(R(C[k], "menos_35", per)[key], d) for per in ("T1", "T2")]
        b = lambda key, d: [round(J[k]["r"]["principal"][f"menos_35 | {per}"][key], d) for per in ("T1", "T2")]
        tit[k] = dict(obtenido=dict(p44=a("p44", 1), P_ruina=a("P_ruina", 1), neto_med=a("neto_med", 0)), publicado=dict(p44=b("p44", 1), P_ruina=b("P_ruina", 1), neto_med=b("neto_med", 0)))
    return dict(configuraciones=len(ids), comparaciones=n, max_dif=mx, peor=peor, titulares=tit, ok=bool(mx <= TOL and BASE in ids and FN18 in ids))


def check_P(C):
    """Predicciones del plan: L1 = L0 en las tres políticas; L3 con 'apenas puede' = L0 'con 500'; L3 no cambia 'con 500' ni 'con 1000'."""
    pares = [(ftmo_id("L1", Xp), ftmo_id("L0", Xp)) for Xp in (0, 500, 1000)] + [(ftmo_id("L3", 0), ftmo_id("L0", 500)), (ftmo_id("L3", 500), ftmo_id("L0", 500)),
                                                                              (ftmo_id("L3", 1000), ftmo_id("L0", 1000))]
    o = dict(pares=len(pares), comparaciones=0, max_dif_L1=0.0, max_dif_L3=0.0)
    for a, b in pares:
        d, m = _maxdif(C[a]["r"]["principal"], C[b]["r"]["principal"]); o["comparaciones"] += m
        key = "max_dif_L1" if "[L1]" in a else "max_dif_L3"; o[key] = max(o[key], d)
    o["ok"] = bool(o["max_dif_L1"] <= TOL and o["max_dif_L3"] <= TOL)
    return o


def selftest(pool=None, NBA=300, NB=1000):
    t0 = time.time(); cells = [(hc, per) for hc in EDGE for per in ("T1", "T2")]
    rt = pmap(pool, cell_test, [(hc, per, NBA) for hc, per in cells])
    A = dict(configuraciones=rt[0][2]["configuraciones"], comparaciones=sum(r[2]["comparaciones"] for r in rt), max_dif=max(r[2]["max_dif"] for r in rt))
    A["ok"] = bool(A["max_dif"] < TOL)
    S = {k: sum(r[3][k] for r in rt) for k in rt[0][3]}
    S["ok"] = bool(S["evals_nuevas"] > 0 and S["evals_nuevas_con_L"] == 0 and S["hermanas"] > 0 and S["hermanas_sin_L"] == 0 and S["dif_fuera"] == 0 and S["dif_dentro"] > 0)
    C, _ = assemble(pmap(pool, cell, [(hc, per, NB, "check") for hc, per in cells]), "check")
    return dict(R=check_R(C), A=A, P=check_P(C), S=S, segundos=round(time.time() - t0, 1))


# ----------------------------------------------------------------------------------------------------------------- veredicto
def verdict(C):
    """La regla del experimento 18 sobre {base} + las 16 configuraciones nuevas (plan, puntos 1 a 6)."""
    base = C[BASE]; pri = lambda k, per="T1", rd="principal": R(C[k], "menos_35", per, rd)["p44"]
    comp = [k for k, c in C.items() if c["grupo"] in COMP]; elig = [k for k in comp if ok(C[k], "T1")]
    V = dict(base=BASE, candidatos=len(comp), elegibles_T1=len(elig), elegibles_T1_que_cumplen_T2=sum(ok(C[k], "T2") for k in elig), base_T1=pri(BASE), base_T2=pri(BASE, "T2"),
             base_elegible_T1=ok(base, "T1"), base_cumple_T2=ok(base, "T2"), neto_base_T2=R(base, "menos_35", "T2")["neto_med"],
             umbral_neto_T2=RULE["neto_T2_min"] * R(base, "menos_35", "T2")["neto_med"], elegido=BASE,
             ranking_T1=[(k, round(pri(k), 1), ok(C[k], "T1")) for k in sorted(comp, key=lambda k: (-pri(k), k))],
             por_configuracion={k: dict(cumple_T1=ok(C[k], "T1"), cumple_T2=ok(C[k], "T2"), **confirms(C[k], base)) for k in comp})
    if not elig:
        V.update(texto="sin cambio", motivo="ninguna configuración nueva cumple las restricciones en T1"); return V
    rank = sorted(elig, key=lambda k: (-pri(k), k)); best = rank[0]
    V.update(mejor_nueva_T1=best, mejor_nueva_T1_primaria=pri(best), mejor_nueva_T2_primaria=pri(best, "T2"),
             mejor_por_plaza_T1={pl: max((k for k in elig if C[k]["plaza"] == pl), key=pri) for pl in sorted({C[k]["plaza"] for k in elig})})
    if pri(best) <= pri(BASE):
        V.update(texto="sin cambio", motivo="la base es la mejor de T1: ninguna configuración nueva elegible la supera en la métrica primaria"); return V
    if pri(best) - pri(BASE) <= RULE["empate_lucid"]:
        V.update(texto="sin cambio", motivo="la mejor nueva de T1 no supera a la base por más de 2,0 puntos (empate a favor de Lucid)"); return V
    V["elegido"] = best; cf = confirms(C[best], base); V["confirmacion_T2"] = cf
    if not cf["confirma"]:
        V.update(texto="sin cambio", motivo="la elegida de T1 no confirma en T2"); return V
    if C[best]["grupo"] == "fnext_sin":                         # robustez: gemela adversa al precio del sitio web contra la base con cupón
        tw = [k for k, c in C.items() if c["grupo"] == "fnext_sin_adv" and c["evk"] == C[best]["evk"] and c["pf"] == C[best]["pf"]]
        twin = max(tw, key=lambda k: (pri(k, "T1", "adversa"), k)); rob = confirms(C[twin], base, "adversa", "cupon"); rob["gemela"] = twin
    else:
        rob = confirms(C[best], base, "principal", "cupon"); rob["gemela"] = best
    V["robustez_T2"] = rob
    V.update(texto="cambio confirmado" if rob["confirma"] else "cambio condicional al precio",
             motivo="confirma en T2 con la lectura principal" + (" y con la adversa" if rob["confirma"] else "; con la lectura adversa no"))
    return V


def ftmo_table(C):
    """Informativo: por lectura y política, restricciones y comparación con la base en T1 / T2."""
    base = C[BASE]; T = {}
    for k, c in C.items():
        if c["grupo"] != "ftmo": continue
        row = dict(lectura=c["lectura"], X=c["X"])
        for per in ("T1", "T2"):
            a, b = R(c, "menos_35", per), R(base, "menos_35", per)
            row[per] = dict(cumple=ok(c, per), primaria=a["p44"], supera=bool(a["p44"] > b["p44"]), neto=a["neto_med"], neto_ok=bool(a["neto_med"] >= RULE["neto_T2_min"] * b["neto_med"]))
        row["cumple_T1_T2"] = bool(row["T1"]["cumple"] and row["T2"]["cumple"]); row["supera_T1_T2"] = bool(row["T1"]["supera"] and row["T2"]["supera"])
        row["neto_ok_T1_T2"] = bool(row["T1"]["neto_ok"] and row["T2"]["neto_ok"]); row["todo"] = bool(row["cumple_T1_T2"] and row["supera_T1_T2"] and row["neto_ok_T1_T2"])
        T[k] = row
    return T


def paired(PP):
    """Informativo: error de Monte Carlo de las diferencias pareadas contra la base con -35 % (mismos caminos). Remuestrea caminos, no mercados."""
    rng = np.random.default_rng(SEED_MC); out = {}
    for per in ("T1", "T2"):
        pp = PP[(0.35, per)]; fb, nb = pp[BASE]; NB = len(fb); ib = (fb <= 44).astype(float); idx = rng.integers(0, NB, (NBOOT, NB))
        pb = ib[idx].mean(axis=1); mb = np.median(nb[idx], axis=1)
        for k, (f, nt) in pp.items():
            if k == BASE: continue
            ic = (f <= 44).astype(float); d = ic - ib; bp = 100 * (ic[idx].mean(axis=1) - pb); mc = np.median(nt[idx], axis=1)
            out.setdefault(k, {})[per] = dict(dif_primaria=100 * float(d.mean()), ee=100 * float(d.std(ddof=1) / np.sqrt(NB)), ic95=[float(np.percentile(bp, 2.5)), float(np.percentile(bp, 97.5))],
                                              P_primaria_mayor=float((bp > 0).mean()), P_neto_ok=float((mc >= RULE["neto_T2_min"] * mb).mean()))
    return out


def _fund_log(FL, FC, fp, idx, s, n, log, pay):
    """Copia en Python de la rama genérica (firma 4) de exp18_new_rules.fund18 que además anota cada retiro y cómo termina la cuenta.
    Devuelve la última posición, como rec[4]. diag_fnext comprueba que cobra lo mismo que fund18, día por día."""
    c1 = fp[1]; Xq = fp[2]; cap1 = fp[5]; cap2 = fp[6]; npmax = int(fp[8]); D = fp[9]; lock = fp[10]; lop = fp[11]; Bf = fp[12]; frac = fp[13]
    minreq = fp[14]; minprof = fp[15]; pc = fp[16]; nq = fp[17]; qthr = fp[18]; md = fp[19]; split = fp[20]; n1 = int(fp[22])
    bal = 0.0; pk = 0.0; m = 0; cyc0 = 0.0; best = -1e9; nd = 0; qd = 0; locked = False; d = s; last = -1
    while d < n:
        t = idx[d]; thr = lock if (locked or pk >= D + lock) else pk - D; g = 0 if bal - thr < c1 else 1
        if bal + FL[g, t] <= thr:
            log.append(("quiebre", m, d - last if m else -1)); return d
        c = FC[g, t]; bal += c; nd += 1
        if bal > pk: pk = bal
        if c > best: best = c
        if c >= qthr and qthr > 0: qd += 1
        prof = bal - cyc0; cap = cap1 if m < n1 else cap2; a = min(cap, min(bal - Bf, frac * bal))
        if a >= max(minreq, min(Xq, cap)) and prof >= minprof and (pc <= 0.0 or best <= pc * prof) and qd >= nq and nd >= md:
            best = -1e9; nd = 0; qd = 0; bal -= a; pay[d] += split * a; m += 1; cyc0 = bal; last = d
            if lop > 0: locked = True
            log.append(("retiro", m, bal - (lock if (locked or pk >= D + lock) else pk - D)))
            if npmax > 0 and m >= npmax:
                log.append(("quinto", m, -1)); return d
        d += 1
    log.append(("abierta", m, -1)); return n


def diag_fnext(cid, NB=1000):
    """Descriptivo, no decide nada: qué pasa en la fondeada de una configuración de FundedNext con -35 % de edge (colchón que queda
    después de cada retiro, cuántos retiros da cada cuenta, cuántas llegan al quinto)."""
    E, O, P, days, M, FU, PER = _setup(); H = O.H; LO, CL, FIN = M[MIX]; c = {q["id"]: q for q in candidates("all")}[cid]; out = {}
    hc = 0.35; Hh = P.haircut(days, FIN, hc); ep = P.ep_of(c["ev"], X.EV[c["evk"]]); FL, FC, fp = X.tiers18(FU, hc, c)
    for per in ("T1", "T2"):
        paths = X.paths_of(P, PER[per], H, NB); pay0 = X.sim(P, M, FU, hc, Hh, c, paths, H)[0]; pay = np.zeros((NB, H)); log = []
        for b, bi in enumerate(paths):
            i = 0
            while i < H:
                r, j = X.race(LO, CL, Hh, bi, i, H, ep)
                if r != 1: i = j + 1; continue
                i = _fund_log(FL, FC, fp, bi, j + 1, H, log, pay[b]) + 1
        ends = [x for x in log if x[0] != "retiro"]; cu = np.array([x[2] for x in log if x[0] == "retiro"]); paid = [x for x in ends if x[1] > 0]
        bq = np.array([x[2] for x in ends if x[0] == "quiebre" and x[1] > 0])
        out[per] = dict(max_dif_contra_fund18=float(np.abs(pay - pay0).max()), fondeadas_por_camino=len(ends) / NB, pct_cobran=100 * len(paid) / len(ends),
                        retiros_por_cuenta_que_cobra=float(len(cu) / max(1, len(paid))), pct_llegan_al_quinto=100 * sum(x[0] == "quinto" for x in ends) / len(ends),
                        colchon_tras_retiro_med=float(np.median(cu)), colchon_tras_retiro_p10=float(np.percentile(cu, 10)),
                        pct_quiebran_tras_cobrar=100 * len(bq) / max(1, len(paid)), pct_de_esos_en_5_dias=100 * float((bq <= 5).mean()) if len(bq) else None)
    out["ok"] = bool(max(out[p]["max_dif_contra_fund18"] for p in ("T1", "T2")) < TOL)
    return out


def run(NB=1000, jobs=2):
    t0 = time.time(); jobs = max(1, min(int(jobs), MAXJOBS)); pool = None
    if jobs > 1:
        import multiprocessing as mp
        pool = mp.get_context("spawn").Pool(jobs)
    try:
        st = selftest(pool)
        if not (st["R"]["ok"] and st["A"]["ok"]):
            return dict(B=B0, NB=NB, regla=RULE, selftest=st, veredicto=dict(texto="sin veredicto: fallan los autotests"))
        res = pmap(pool, cell, [(hc, per, NB, "all") for hc in EDGE for per in ("T1", "T2")])
    finally:
        if pool is not None: pool.close(); pool.join()
    C, PP = assemble(res, "all")
    st["R_corrida_completa"] = check_R(C); st["P_corrida_completa"] = check_P(C)
    out = dict(B=B0, NB=NB, regla=RULE, base=BASE, lecturas_ftmo={k: dict(texto=v[0], parametros=v[1]) for k, v in READ.items()}, selftest=st, candidatos=C)
    if not st["R_corrida_completa"]["ok"]:
        out["veredicto"] = dict(texto="sin veredicto: fallan los autotests"); return out
    out["veredicto"] = verdict(C); out["pareado"] = paired(PP)
    out["ftmo"] = ftmo_table(C) if (st["P"]["ok"] and st["P_corrida_completa"]["ok"]) else None
    best = out["veredicto"].get("mejor_nueva_T1")
    if best and C[best]["grupo"] == "fnext_sin": out["diagnostico_fondeada"] = dict(configuracion=best, **diag_fnext(best, NB))
    out["segundos"] = round(time.time() - t0, 1)
    return out


# ------------------------------------------------------------------------------------------------------------------- informe
def write_md(out, path):
    from exp18_report import n, price, nm, cap
    C = out["candidatos"]; V = out["veredicto"]; S = out["selftest"]; PA = out.get("pareado", {}); L = []; A = L.append
    r = lambda k, e, per, rd="principal": C[k]["r"][rd][f"{e} | {per}"]
    pair = lambda k, e, key, d=0, rd="principal": f"{n(r(k, e, 'T1', rd)[key], d)} / {n(r(k, e, 'T2', rd)[key], d)}"
    sn = lambda a, b=None: ("sí" if a else "no") if b is None else f"{'sí' if a else 'no'} / {'sí' if b else 'no'}"
    per_txt = lambda t: t.replace("T1", "2020-22").replace("T2", "2023-26")
    ED = (("completo", "Edge completo"), ("menos_35", "Edge −35 %"), ("cero", "Edge cero"))
    comp = [k for k, c in C.items() if c["grupo"] in COMP]; order = sorted(comp, key=lambda k: (-r(k, "menos_35", "T1")["p44"], k))
    pc = V["por_configuracion"]; best = V.get("mejor_nueva_T1")
    tag = lambda k: " **(base)**" if k == BASE else (" **(mejor nueva de 2020-22)**" if k == best else "")
    A("# Experimento 18b: las cuentas sin límite diario que el 18 no midió — 2026-12-12\n")
    A(f"Regla pre-registrada: `docs/PLAN_2026-12-12_exp18b.md` (commit ba24285, antes de calcular). Script: `research/mine/exp18b_no_dll.py` → `research/mine/exp18b_no_dll.json`; "
      f"importa el motor del experimento 18 sin tocarlo. Reglas y precios: `research/mine/propfirms_2026-12-12.md`. Una plaza, una eval a la vez, caja inicial ${n(out['B'])}, "
      f"252 días hábiles, {out['NB']} caminos por período y por edge, los mismos del experimento 18 (cifras pareadas). Cada celda es arranques 2020-22 / 2023-26. "
      "**El precio de MFFU sale de terceros; el de FundedNext, de su centro de ayuda (su sitio web muestra otro); las cifras de FTMO se mapearon por inferencia al correr esto.** El mismo día se confirmaron en páginas públicas de ftmo.com (`research/mine/propfirms_ftmo_2026-12-12.md`). "
      "Es una simulación: no promete ingresos.\n")
    A("**Qué clase de prueba es.** El experimento 18 ya mostró los dos períodos de las hermanas con límite diario, así que 2023-26 no es terreno nuevo: 18b llena un hueco "
      "con la misma regla, la misma grilla y los mismos caminos. No se agregó ninguna configuración después de mirar 2023-26.\n")
    # ---------------------------------------------------------------- veredicto
    A("## Veredicto\n")
    A(f"**{cap(V['texto'])}.** {cap(per_txt(V.get('motivo', '')))}.\n")
    A(f"- Configuraciones nuevas que compiten: {V['candidatos']} (8 de FundedNext Rapid Pro 25K sin límite diario y 8 de MFFU Rapid EOD 25K sin límite diario); cumplen las tres "
      f"restricciones en 2020-22: {V['elegibles_T1']}; de esas, las cumplen también en 2023-26: {V['elegibles_T1_que_cumplen_T2']}.")
    A(f"- **Base** (preset `Lucid25K` de hoy): {nm(V['base'])}. Primer cobro en 44 días o menos con −35 % de edge: {n(V['base_T1'], 1)} % / {n(V['base_T2'], 1)} %. "
      f"Restricciones: {'cumple' if V['base_elegible_T1'] else 'NO cumple'} en 2020-22 y {'cumple' if V['base_cumple_T2'] else 'NO cumple'} en 2023-26.")
    if best:
        A(f"- **Mejor nueva de 2020-22:** {nm(best)}: {n(V['mejor_nueva_T1_primaria'], 1)} % contra {n(V['base_T1'], 1)} % de la base "
          f"({n(V['mejor_nueva_T1_primaria'] - V['base_T1'], 1)} puntos; el empate a favor de Lucid llega hasta 2,0).")
    cf = V.get("confirmacion_T2")
    if cf:
        A(f"- **Confirmación en 2023-26:** restricciones {'cumple' if cf['restricciones'] else 'NO cumple'}; primaria {n(cf['primaria'], 1)} % contra {n(cf['primaria_base'], 1)} % de la base "
          f"({'gana' if cf['gana_primaria'] else 'no gana'}); neto mediano a 12 meses con −35 % {n(cf['neto'])} contra {n(cf['neto_base'])} de la base, piso {n(V['umbral_neto_T2'])} "
          f"({'dentro' if cf['neto_ok'] else 'fuera'} del margen de 10 %). **{'Confirma' if cf['confirma'] else 'No confirma'}.**")
    rb = V.get("robustez_T2")
    if rb:
        A(f"- **Lectura adversa** (la elegida a su precio más caro y con su regla más dura, la base con cupón): {nm(rb['gemela'])} → restricciones "
          f"{'cumple' if rb['restricciones'] else 'NO cumple'}; primaria {n(rb['primaria'], 1)} % contra {n(rb['primaria_base'], 1)} %; neto {n(rb['neto'])} contra {n(rb['neto_base'])}. "
          f"**{'Se sostiene' if rb['confirma'] else 'No se sostiene'}.**")
    nconf = [k for k in comp if pc[k]["cumple_T1"] and pc[k]["confirma"]]
    A(f"- Fuera de la regla (que solo lleva a 2023-26 a la mejor de 2020-22): de las {V['candidatos']} configuraciones nuevas, {len(nconf)} cumplirían a la vez las restricciones de 2020-22 "
      "y la prueba completa de 2023-26 (restricciones, primaria mayor que la de la base y neto ≥ 90 % del de la base).")
    mf = [k for k in comp if C[k]["grupo"] == "mffu_sin"]
    if mf and not any(pc[k]["cumple_T1"] for k in mf):
        lo = min(mf, key=lambda k: r(k, "menos_35", "T1")["P_ruina"])
        A(f"- **MFFU Rapid EOD 25K sin límite diario:** ninguna de sus 8 configuraciones cumple las restricciones en 2020-22. La que menos caja agota con −35 % ({nm(lo)}) lo hace en el "
          f"{pair(lo, 'menos_35', 'P_ruina', 1)} % de los caminos (tope 25 %), y su cobro en 44 días ({pair(lo, 'menos_35', 'p44', 1)} %) queda debajo del de la base.")
    A("- `NQMaster.cs` y el preset `Lucid25K` no se tocan con ningún veredicto de este experimento.\n")
    # ---------------------------------------------------------------- lectura
    if best:
        A("## Lectura: cobra antes y deja menos\n")
        A("La mejor nueva de 2020-22 contra la base, los tres casos. \"Cobrado\" y \"gastado en evals\" son medias por camino con la caja de $1.000 (su diferencia es el neto medio).\n")
        A("| Caso | Cuenta | Cobro ≤ 44 d | Día del 1.er cobro (mediana) | Caja agotada | Neto 12 m (mediana) | Neto 12 m (p10) | Neto 12 m (media) | Cobrado (media) | Gastado en evals (media) | Evals por año |\n"
          "|---|---|---|---|---|---|---|---|---|---|---|")
        for e, et in ED:
            for k, kn in ((best, "FundedNext sin límite"), (BASE, "base")):
                A(f"| {et} | {kn} | {pair(k, e, 'p44', 1)} % | {pair(k, e, 'dias_med')} | {pair(k, e, 'P_ruina', 1)} % | {pair(k, e, 'neto_med')} | {pair(k, e, 'neto_p10')} | {pair(k, e, 'neto_media')} | "
                  f"{pair(k, e, 'cobrado_media')} | {pair(k, e, 'gastado_media')} | {pair(k, e, 'evals_anio', 1)} |")
        A("")
        a, b = r(best, "menos_35", "T2"), r(BASE, "menos_35", "T2")
        A(f"- Con −35 % en 2023-26 la FundedNext cobra antes (día mediano {n(a['dias_med'])} contra {n(b['dias_med'])}), pero en el año cobra ${n(a['cobrado_media'])} de media contra ${n(b['cobrado_media'])} "
          f"de la base, compra {n(a['evals_anio'], 1)} evals contra {n(b['evals_anio'], 1)} y gasta en ellas ${n(a['gastado_media'])} contra ${n(b['gastado_media'])}. "
          "Es el mismo canje de plata por tiempo que frenó a la eval de 2 contratos en los experimentos 15 y 16 y a la hermana con límite diario en el 18.")
        tw = C[best].get("hermana")
        if tw:
            A(f"- Sacar el límite diario sí sirve: al mismo precio, el cobro en 44 días pasa de {pair(tw, 'menos_35', 'p44', 1)} % a {pair(best, 'menos_35', 'p44', 1, 'precio_con_limite')} % y el neto "
              f"mediano de {pair(tw, 'menos_35', 'neto_med')} a {pair(best, 'menos_35', 'neto_med', 0, 'precio_con_limite')}. Los $20 más por eval lo bajan a {pair(best, 'menos_35', 'neto_med')}: "
              f"ni al precio de la hermana alcanzaría el piso de {n(V['umbral_neto_T2'])} en 2023-26." if r(best, "menos_35", "T2", "precio_con_limite")["neto_med"] < V["umbral_neto_T2"] else
              f"- Sacar el límite diario sí sirve: al mismo precio, el cobro en 44 días pasa de {pair(tw, 'menos_35', 'p44', 1)} % a {pair(best, 'menos_35', 'p44', 1, 'precio_con_limite')} % y el neto "
              f"mediano de {pair(tw, 'menos_35', 'neto_med')} a {pair(best, 'menos_35', 'neto_med', 0, 'precio_con_limite')}; los $20 más por eval lo bajan a {pair(best, 'menos_35', 'neto_med')}.")
        DF = out.get("diagnostico_fondeada")
        if DF:
            d1, d2 = DF["T1"], DF["T2"]; two = lambda key, d=0: f"{n(d1[key], d)} / {n(d2[key], d)}"
            A(f"- Por qué deja menos (descriptivo, −35 % de edge; la copia en Python de la fondeada cobra lo mismo que el motor, diferencia máxima {max(d1['max_dif_contra_fund18'], d2['max_dif_contra_fund18']):.2g}): "
              f"la política del motor pide siempre el máximo permitido ($600 en los tres primeros retiros), y eso deja la cuenta con un colchón mediano de ${two('colchon_tras_retiro_med')} contra un drawdown de $1.000. "
              f"El {two('pct_quiebran_tras_cobrar')} % de las cuentas que cobran quiebra después ({two('pct_de_esos_en_5_dias')} % de esas dentro de los 5 días hábiles del último retiro), cada cuenta que cobra da "
              f"{two('retiros_por_cuenta_que_cobra', 2)} retiros y solo el {two('pct_llegan_al_quinto', 1)} % de las fondeadas llega al quinto.")
        sib = best.replace("pide apenas puede", "pide con el tope") if "pide apenas puede" in best else best.replace("pide con el tope", "pide apenas puede")
        if sib in C and sib != best:
            dmax = max(abs(r(best, e, per)[q] - r(sib, e, per)[q]) for e, _ in ED for per in ("T1", "T2") for q in ("p44", "P_ruina", "neto_med"))
            A(f"- \"Pide apenas puede\" y \"espera el tope\" dan la misma cuenta (diferencia máxima {dmax:.2g} en cobro, caja agotada y neto entre las dos, en los tres edges): la regla del 40 % sobre el mejor día "
              "retrasa el pedido hasta que el saldo ya llega al tope de $600. La grilla heredada del 18 tiene, en los hechos, una sola política de retiro para FundedNext.")
        A("")
    # ---------------------------------------------------------------- autotests
    A("## Autotests\n")
    R1, R2 = S["R"], S.get("R_corrida_completa", S["R"])
    A(f"- **R, reproducción del experimento 18 por el camino de código de 18b:** {R1['configuraciones']} configuraciones (la base, las 8 FundedNext y las 8 MFFU Rapid con límite diario "
      f"y las 3 FTMO sin cambios), {n(R1['comparaciones'])} cifras comparadas contra `exp18_new_rules.json` (todas las celdas, métricas y lecturas de precio): diferencia máxima "
      f"{R1['max_dif']:.2g} → {'pasa' if R1['ok'] else 'FALLA'}. En la corrida completa, otra vez: {R2['max_dif']:.2g} → {'pasa' if R2['ok'] else 'FALLA'}.")
    for k, t in R1["titulares"].items():
        o, p = t["obtenido"], t["publicado"]
        A(f"  - {nm(k)}, edge −35 %: cobro en 44 días {n(o['p44'][0], 1)} / {n(o['p44'][1], 1)} % (publicado {n(p['p44'][0], 1)} / {n(p['p44'][1], 1)}), caja agotada "
          f"{n(o['P_ruina'][0], 1)} / {n(o['P_ruina'][1], 1)} % ({n(p['P_ruina'][0], 1)} / {n(p['P_ruina'][1], 1)}), neto mediano {n(o['neto_med'][0])} / {n(o['neto_med'][1])} "
          f"({n(p['neto_med'][0])} / {n(p['neto_med'][1])}).")
    A(f"- **A, el motor reproduce `objective.seat_flow` día por día:** {S['A']['configuraciones']} configuraciones (todas las de este experimento, incluidas las lecturas de FTMO), "
      f"{n(S['A']['comparaciones'])} caminos comparados, diferencia máxima {S['A']['max_dif']:.2g} → {'pasa' if S['A']['ok'] else 'FALLA'}.")
    P1, P2 = S["P"], S.get("P_corrida_completa", S["P"])
    A(f"- **P, las dos predicciones de FTMO escritas en el plan:** mínimo de 3 días = sin mínimo (diferencia máxima {P1['max_dif_L1']:.2g}); retiro mínimo de $500 con \"pide apenas puede\" = "
      f"la fila \"pide con 500\" del 18, y no cambia las otras dos políticas (diferencia máxima {P1['max_dif_L3']:.2g}); {n(P1['comparaciones'])} cifras → {'pasa' if P1['ok'] and P2['ok'] else 'FALLA'}.")
    s = S["S"]
    A(f"- **S, sin límite diario de verdad:** {s['evals_nuevas']} revisiones de configuraciones nuevas (32 por edge), {s['evals_nuevas_con_L']} con algún corte de pérdida; contra la hermana con límite, "
      f"{n(s['dias'])} días-vector comparados: {n(s['dias_tocan'])} tocan el límite y {n(s['dif_dentro'])} de esos difieren; fuera de esos días, {s['dif_fuera']} diferencias → {'pasa' if s['ok'] else 'FALLA'}.\n")
    # ---------------------------------------------------------------- los tres casos
    head = ("| Configuración | Precio | Cobro ≤ 22 d | Cobro ≤ 44 d | Cobro ≤ 66 d | Día del 1.er cobro (mediana) | 1.er cobro $ | Caja agotada | Neto 12 m (mediana) | Neto 12 m (p10) | Evals por año |\n"
            "|---|---|---|---|---|---|---|---|---|---|---|")
    row = lambda k, e, rd="principal": (f"| {nm(k)}{tag(k)} | {price(C[k]['precios'][rd])} | {pair(k, e, 'p22', 1, rd)} % | {pair(k, e, 'p44', 1, rd)} % | {pair(k, e, 'p66', 1, rd)} % | "
                                        f"{pair(k, e, 'dias_med', 0, rd)} | {pair(k, e, 'primer_cobro_med', 0, rd)} | {pair(k, e, 'P_ruina', 1, rd)} % | {pair(k, e, 'neto_med', 0, rd)} | "
                                        f"{pair(k, e, 'neto_p10', 0, rd)} | {pair(k, e, 'evals_anio', 1, rd)} |")
    A("## Los tres casos: la base y las 16 configuraciones nuevas\n")
    A("Ordenadas por la métrica primaria (cobro en 44 días o menos con −35 %) en 2020-22. El día mediano del primer cobro se calcula solo sobre los caminos que cobran. "
      "Precio principal de cada cuenta.\n")
    for e, et in ED:
        A(f"### {et}\n"); A(head); A(row(BASE, e))
        for k in order: A(row(k, e))
        A("")
    # ---------------------------------------------------------------- la regla, configuración por configuración
    A("## La regla, configuración por configuración (edge −35 % salvo donde dice)\n")
    A(f"\"Cumple\" = las tres restricciones del plan en ese período. La prueba de 2023-26 pide además primaria mayor que la de la base ({n(V['base_T2'], 1)} %) y neto mediano "
      f"≥ {n(V['umbral_neto_T2'])} (90 % del de la base). La regla solo lleva a 2023-26 a la mejor de 2020-22; las demás columnas de 2023-26 se muestran para que se vea todo.\n")
    A("| # | Configuración | Cobro ≤ 44 d | Diferencia con la base (puntos, ± error de Monte Carlo) | Caja agotada (−35 %) | Caja agotada (completo) | Neto 12 m (mediana) | Cumple 2020-22 / 2023-26 | Pasaría la prueba de 2023-26 |\n"
      "|---|---|---|---|---|---|---|---|---|")
    A(f"| — | {nm(BASE)} **(base)** | {pair(BASE, 'menos_35', 'p44', 1)} % | — | {pair(BASE, 'menos_35', 'P_ruina', 1)} % | {pair(BASE, 'completo', 'P_ruina', 1)} % | {pair(BASE, 'menos_35', 'neto_med')} | "
      f"{sn(V['base_elegible_T1'], V['base_cumple_T2'])} | — |")
    for i, k in enumerate(order, 1):
        d = PA.get(k, {}); dt = " / ".join(f"{n(d[p]['dif_primaria'], 1)} ± {n(d[p]['ee'], 1)}" for p in ("T1", "T2")) if d else "—"
        A(f"| {i} | {nm(k)} | {pair(k, 'menos_35', 'p44', 1)} % | {dt} | {pair(k, 'menos_35', 'P_ruina', 1)} % | {pair(k, 'completo', 'P_ruina', 1)} % | {pair(k, 'menos_35', 'neto_med')} | "
          f"{sn(pc[k]['cumple_T1'], pc[k]['cumple_T2'])} | {sn(pc[k]['confirma'])} |")
    A("")
    A(f"El error de Monte Carlo es el desvío de la diferencia pareada sobre los {out['NB']} caminos: mide el ruido del sorteo de caminos, no la incertidumbre del mercado ni la del edge.\n")
    if best and PA.get(best):
        d = PA[best]["T2"]
        A(f"Para la mejor nueva de 2020-22, remuestreando los caminos {NBOOT} veces en 2023-26: su primaria supera a la de la base en el {n(100 * d['P_primaria_mayor'], 1)} % "
          f"de los remuestreos y su neto mediano alcanza el 90 % del de la base en el {n(100 * d['P_neto_ok'], 1)} %. El \"no confirma\" no depende del sorteo de caminos.\n")
    # ---------------------------------------------------------------- otras lecturas de precio
    RD = {"cupon": "con cupón", "adversa": "precio del sitio web", "base_ayuda": "precio base del centro de ayuda (sin promoción)"}
    A("## Otras lecturas de precio (edge −35 %)\n")
    A("Sin valor de decisión (el punto 5 del plan no llegó a usarse). Cupón: Lucid −30 %; MFFU con el código CLUB (50 % la primera, 40 % las demás y el reset). FundedNext: el precio de su sitio web "
      "(no dice si incluye el límite diario) y el precio \"base\" de su centro de ayuda, $125,99, tomado igual para compra nueva y reset porque el reset sin promoción no está publicado. "
      "Se muestran la base y, de cada cuenta nueva, la de mayor primaria en 2020-22 con la eval a 1 y a 2 contratos; el resto está en el JSON.\n")
    A("| Configuración | Lectura | Precio | Cobro ≤ 44 d | Caja agotada (−35 %) | Caja agotada (completo) | Neto 12 m (mediana) | Neto 12 m (p10) |\n|---|---|---|---|---|---|---|---|")
    shown = [BASE]
    for pl in sorted({C[k]["plaza"] for k in comp}):
        for e in ("2c", "1c"): shown += [k for k in order if C[k]["plaza"] == pl and C[k]["evk"] == e][:1]
    for k in shown:
        for rd in C[k]["r"]:
            if rd in ("principal", "precio_con_limite"): continue
            A(f"| {nm(k)} | {RD[rd]} | {price(C[k]['precios'][rd])} | {pair(k, 'menos_35', 'p44', 1, rd)} % | {pair(k, 'menos_35', 'P_ruina', 1, rd)} % | {pair(k, 'completo', 'P_ruina', 1, rd)} % | "
              f"{pair(k, 'menos_35', 'neto_med', 0, rd)} | {pair(k, 'menos_35', 'neto_p10', 0, rd)} |")
    A("")
    if best and C[best]["grupo"] == "fnext_sin":
        adv = [k for k, c in C.items() if c["grupo"] == "fnext_sin_adv" and c["evk"] == C[best]["evk"] and c["pf"] == C[best]["pf"]]
        A("Gemelas adversas de la mejor nueva de 2020-22 (consistencia de 40 % en la eval y precio del sitio web, $79,99 la primera y $99,99 las demás), edge −35 %:\n")
        A("| Configuración | Cobro ≤ 44 d | Caja agotada (−35 %) | Caja agotada (completo) | Neto 12 m (mediana) |\n|---|---|---|---|---|")
        for k in sorted(adv, key=lambda k: -r(k, "menos_35", "T1", "adversa")["p44"]):
            A(f"| {nm(k)} | {pair(k, 'menos_35', 'p44', 1, 'adversa')} % | {pair(k, 'menos_35', 'P_ruina', 1, 'adversa')} % | {pair(k, 'completo', 'P_ruina', 1, 'adversa')} % | {pair(k, 'menos_35', 'neto_med', 0, 'adversa')} |")
        A("")
    # ---------------------------------------------------------------- contra la hermana con límite diario
    A("## Cuánto mueve sacar el límite diario: cada cuenta contra su hermana del experimento 18 (edge −35 %)\n")
    A("Mismos caminos. \"Solo la regla\" valora la cuenta sin límite al precio de la hermana con límite (un precio que no existe: sirve para separar el efecto de la regla del efecto del precio). "
      "\"Con su precio\" es la cuenta que se puede comprar. Descriptivo: no decide nada.\n")
    A("| Configuración (sin límite diario) | Cobro ≤ 44 d: con límite → solo la regla → con su precio | Caja agotada: con límite → solo la regla → con su precio | Neto 12 m (mediana): con límite → solo la regla → con su precio |\n|---|---|---|---|")
    tri = lambda k, key, d: " → ".join((pair(C[k]["hermana"], "menos_35", key, d), pair(k, "menos_35", key, d, "precio_con_limite"), pair(k, "menos_35", key, d)))
    for k in order: A(f"| {nm(k)} | {tri(k, 'p44', 1)} % | {tri(k, 'P_ruina', 1)} % | {tri(k, 'neto_med', 0)} |")
    A("")
    # ---------------------------------------------------------------- FTMO
    FT = out.get("ftmo")
    A("## FTMO Futures Growth 50K: sensibilidad a las lecturas adversas de sus reglas (solo informativo)\n")
    if not FT: A("No se publica: falló el autotest P.\n")
    else:
        LT = out["lecturas_ftmo"]; polt = {0: "pide apenas puede", 500: "pide con 500", 1000: "pide con 1000"}
        A("Eval a 2 contratos con corte 1.080, $119 por mes con la eval abierta y reset $109. Cada lectura cambia un solo supuesto del experimento 18; L6 las junta. "
          f"\"Supera\" = primaria mayor que la de la base ({n(V['base_T1'], 1)} / {n(V['base_T2'], 1)} %). \"Neto\" = neto mediano con −35 % ≥ 90 % del de la base. "
          "**FTMO no puede ser elegida:** el plan la dejó como informativa y, aunque sus cifras se confirmaron después de correr esto, tiene reglas que el modelo no cubre (al final de la sección).\n")
        A("| Lectura | Fondeada | Cobro ≤ 44 d (−35 %) | Día del 1.er cobro | Caja agotada (−35 %) | Caja agotada (completo) | Neto 12 m −35 % | Neto 12 m completo | Neto 12 m cero | Cumple 2020-22 / 2023-26 | Supera a la base | Neto ≥ 90 % de la base |\n"
          "|---|---|---|---|---|---|---|---|---|---|---|---|")
        for k, t in FT.items():
            A(f"| {t['lectura']}: {LT[t['lectura']]['texto']} | {polt[t['X']]} | {pair(k, 'menos_35', 'p44', 1)} % | {pair(k, 'menos_35', 'dias_med')} | {pair(k, 'menos_35', 'P_ruina', 1)} % | "
              f"{pair(k, 'completo', 'P_ruina', 1)} % | {pair(k, 'menos_35', 'neto_med')} | {pair(k, 'completo', 'neto_med')} | {pair(k, 'cero', 'neto_med')} | "
              f"{sn(t['T1']['cumple'], t['T2']['cumple'])} | {sn(t['T1']['supera'], t['T2']['supera'])} | {sn(t['T1']['neto_ok'], t['T2']['neto_ok'])} |")
        A("")
        A("Resumen por lectura (políticas de fondeada que cumplen las restricciones y superan a la base en los dos períodos):\n")
        for rd in LT:
            okp = [polt[t["X"]] for t in FT.values() if t["lectura"] == rd and t["cumple_T1_T2"] and t["supera_T1_T2"]]
            cm = [polt[t["X"]] for t in FT.values() if t["lectura"] == rd and t["cumple_T1_T2"]]
            A(f"- **{rd}, {LT[rd]['texto']}:** cumplen las restricciones en los dos períodos: {', '.join(cm) if cm else 'ninguna'}; además superan a la base en los dos: {', '.join(okp) if okp else 'ninguna'}.")
        A("")
        g = lambda rd, Xp: FT[ftmo_id(rd, Xp)]; full = lambda t: t["cumple_T1_T2"] and t["supera_T1_T2"]
        A("**Conclusión.**\n")
        for Xp in (0, 500, 1000):
            good = [rd for rd in LT if full(g(rd, Xp))]; bad = [rd for rd in LT if not full(g(rd, Xp))]
            why = []
            for rd in bad:
                t = g(rd, Xp); w = []
                if not t["cumple_T1_T2"]:
                    k = ftmo_id(rd, Xp); w.append(f"caja agotada con −35 % {pair(k, 'menos_35', 'P_ruina', 1)} %, con edge completo {pair(k, 'completo', 'P_ruina', 1)} %" )
                if not t["supera_T1_T2"]: w.append(f"primaria {n(t['T1']['primaria'], 1)} / {n(t['T2']['primaria'], 1)} %")
                why.append(f"{rd} ({'; '.join(w)})")
            neto = all(g(rd, Xp)["neto_ok_T1_T2"] for rd in LT)
            A(f"- **Fondeada \"{polt[Xp]}\":** cumple las restricciones y supera a la base en los dos períodos con {', '.join(good) if good else 'ninguna lectura'}"
              + (f"; no con {', '.join(why)}" if why else "") + f". Neto mediano con −35 % ≥ 90 % del de la base en todas las lecturas: {sn(neto)}.")
        if not full(g("L5", 0)) and full(g("L6", 0)):
            A("- La lectura más dura para \"pide apenas puede\" es L5 sola, no las cinco juntas: si el drawdown se traba al cobrar, pedir retiros chicos deja la cuenta sin margen; "
              "con el retiro mínimo de $500 (L3, incluido en L6) la cuenta espera a tener más saldo y sobrevive más.")
        A("- L1 y L3 no agregan información (son las dos predicciones del plan). L4 casi no mueve nada: juntar 4 días que califican ya lleva 5 días o más en casi todos los ciclos.")
        A("- **Verificación posterior (2026-12-12, `research/mine/propfirms_ftmo_2026-12-12.md`).** Las páginas públicas de ftmo.com, rotuladas por producto y tamaño, confirman la lectura L0 en lo que estas lecturas ponían en duda: "
          "sin mínimo de días fuera del que impone la consistencia (L1), día que califica desde $150 (L2), retiro mínimo de $20 (L3) y un límite de pérdida que no se mueve al cobrar (L5). El largo del ciclo de retiro (L4) no está publicado.")
        A("- Lo que esta tabla **no** cubre, y por qué FTMO sigue sin poder elegirse: la lista de prácticas prohibidas incluye operar la evaluación de manera materialmente distinta a la fondeada "
          "(acá la eval va a 2 contratos y la fondeada a 1); FTMO puede pasar la cuenta a real cuando quiera (arranca con ganancia 0 y pide juntar 2.000 antes del primer retiro); "
          "la fondeada arranca después de una revisión de 1 a 3 días hábiles; y \"la mitad del pedido tiene que ser ganancia nueva del ciclo\". "
          "Antes de darle valor hay que preguntar por escrito al soporte si el tamaño distinto en la eval está permitido.\n")
    # ---------------------------------------------------------------- qué no está modelado
    A("## Qué no está modelado\n")
    A("- **Precios.** El de MFFU ($162) sale de páginas de terceros. FundedNext muestra $64,99 / $74,99 en su centro de ayuda, otro precio en su sitio web y un precio \"base\" de $125,99: "
      "confirmar en el checkout antes de pagar. El precio del reset de MFFU no está publicado (se tomó igual al de una compra nueva).")
    A("- **FundedNext:** el monitor de operaciones de menos de 10 segundos; qué pasa con el drawdown después de un retiro (se asume que no se traba al cobrar; sí se traba en +100 cuando el pico llega a +1.100); "
      "la consistencia de la eval (ninguna según el centro de ayuda, 40 % según el sitio web: las gemelas adversas la incluyen). La política de retiro es una sola: pedir el máximo apenas se puede.")
    A("- **MFFU Rapid EOD:** la prohibición de operar ±2 minutos alrededor de noticias Tier 1 en la fondeada.")
    A("- **FTMO:** el mapeo de cifras por tamaño; \"la mitad del pedido tiene que ser ganancia nueva del ciclo\"; el ciclo de retiro se cuenta en días operados, no en días corridos; "
      "el patrón prohibido de concentración en noticias.")
    A("- **El límite diario de las hermanas del 18** se modela distinto en las dos fases: en la eval corta el día cuando un minuto *cierra* debajo del límite; en la fondeada, cuando el *mínimo* del minuto lo toca, "
      "y anota ese mínimo. Las cuentas nuevas no llevan límite y no les afecta; sí afecta a la columna \"con límite\" de la tabla de hermanas.")
    A("- El mínimo de días de la eval se modela como días de espera sin riesgo. No se modela el tope de micros de cada cuenta.")
    A("- No se corrió la historia contigua (sin bootstrap): los niveles absolutos del bootstrap de bloques de 21 días son optimistas; la comparación es pareada sobre los mismos caminos.")
    A("- No incluye VPS ni datos de mercado. La estrategia se diseñó conociendo 2020-26: 2023-26 no es fuera de muestra para el edge, y en 18b tampoco lo es del todo para la elección.\n")
    # ---------------------------------------------------------------- desvíos y lo que queda abierto
    A("## Desvíos respecto del plan\n")
    A("- El autotest R se corrió sobre más de lo pedido: además de la base, una FundedNext con límite y las tres FTMO, las otras 15 hermanas con límite diario (hacían falta para la tabla de hermanas).")
    A("- Agregados descriptivos que el plan no nombraba y que no deciden nada: la lectura \"solo la regla\" (cuenta sin límite al precio de la hermana; escrita antes de correr), y el reparto cobrado / gastado "
      "y el diagnóstico de la fondeada de la mejor nueva de 2020-22 (escritos después de ver los resultados, para explicar el neto).")
    A("- Ninguna configuración, grilla, regla ni período distinto de los del plan.\n")
    A("## Qué queda abierto\n")
    A("- El veredicto es \"sin cambio\" **con la grilla del experimento 18**. Esa grilla solo prueba, para FundedNext, pedir el máximo apenas se puede; no prueba pedir menos ni dejar colchón "
      "(el motor ya tiene los parámetros: `B` y `frac`). Este experimento no demuestra que ninguna política de retiro de FundedNext pueda pasar la prueba del neto: eso necesita su propio plan, "
      "escrito antes, y sabiendo que 2023-26 ya está visto.")
    A("- FTMO Growth 50K sigue siendo la cuenta con mejores cifras de las medidas y sigue sin poder elegirse: sus cifras ya están confirmadas, pero falta la respuesta escrita del soporte sobre operar la eval a más tamaño que la fondeada, y el modelo no tiene el pase obligatorio a cuenta real.\n")
    open(path, "w", encoding="utf-8").write("\n".join(L))


if __name__ == "__main__":
    JS = os.path.join(HERE, "exp18b_no_dll.json"); MD = os.path.join(HERE, "..", "..", "docs", "experimentos", "18b_sin_limite_diario.md")
    jobs = int(sys.argv[sys.argv.index("--jobs") + 1]) if "--jobs" in sys.argv else 2
    if "--selftest" in sys.argv:
        import multiprocessing as mp
        jobs = max(1, min(jobs, MAXJOBS)); pool = mp.get_context("spawn").Pool(jobs) if jobs > 1 else None
        try: print(json.dumps(selftest(pool), indent=1, ensure_ascii=False))
        finally:
            if pool is not None: pool.close(); pool.join()
        sys.exit(0)
    if "--md" in sys.argv: out = json.load(open(JS))
    else:
        out = run(1000, jobs); json.dump(out, open(JS, "w"), indent=1, ensure_ascii=False)
    print(json.dumps(out["selftest"], ensure_ascii=False)); print(json.dumps({k: v for k, v in out["veredicto"].items() if k != "por_configuracion"}, indent=1, ensure_ascii=False)[:6000])
    if "candidatos" in out and "ranking_T1" in out["veredicto"]:
        write_md(out, MD); print("escrito", MD)
