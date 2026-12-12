"""exp19_own_capital.py (2026-12-12, experimento 19): cuenta propia de $1.000 (1 MNQ por entrada) contra la plaza prop del experimento 12.

Regla pre-registrada: docs/PLAN_2026-12-12_exp19_capital_propio.md (commit 67e6655, antes de calcular).

Datos: la lista de trades de campaña se reconstruye con los pasos de acct_2027.build() (sin tocar nada) y se pasa por
robust2_life.full_paths con todos los pesos en 1 -> caminos por minuto de la cuenta propia (peor punto y cierre de cada minuto) y
contratos abiertos por minuto. Control: con los pesos de campaña reproduce las mezclas en caché de prop_wf.
Plaza prop: prop_wf.race (eval por minuto) y objective.fund_flow (fondeada diaria) sin cambios, con la configuración elegida en el
experimento 12 (Lucid Flex 25K, eval 1c, fondeada 1c, retiro a 1.000, $89).
Motor: route() recorre los 252 días de un camino con la cuenta propia (chequeo de margen minuto a minuto), la plaza prop y el
bolsillo. route_ref() es la referencia de fuerza bruta escrita aparte para el autotest.

Run (desde research/mine): python3 exp19_own_capital.py            -> exp19_own_capital.json + docs/experimentos/19_capital_propio.md
     python3 exp19_own_capital.py --selftest | --md
"""
import os, sys, json, time, pickle
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
EDGE = {0.0: "completo", 0.35: "menos_35", 1.0: "cero"}
WINS = (22, 44, 66)
FIRM = "LucidFlex25K"; PF = (1, 500, 0, 1000, 0); CAPMIX = (150, 4); MIX = (0, 4); EVAL = "1c"
P0_ID = "Lucid Flex 25K | eval 1c | fondeada 1c | retiro 1000"          # clave del experimento 12 en exp12_fast_payout.json
EPS = 1e-9; MES = 21; PASO = 500.0; INF = float("inf")
RULE = dict(primaria="p44", ruina_35=25.0, ruina_completo=10.0, margen_pts=2.0, neto_min=0.90, neto_mas=1.10, ruina_extra=2.0)
SIMPLE = ["O1", "O2", "H3", "H1", "H2"]                                  # orden de simplicidad del plan (punto 3 de la regla)

# ruta: capital inicial en la cuenta propia, bolsillo inicial, base, bolsillo para (re)abrir, monto de la (re)apertura, prop, eval con ganancias de la cuenta, mezcla
ROUTES = {
    "P0": dict(nombre="Plaza prop (experimento 12)", own=0.0, bol=1000.0, base=1000.0, reab=INF, monto=0.0, prop=1, deown=0, mix="plano"),
    "O1": dict(nombre="Cuenta propia, retiro temprano (base 1.000)", own=1000.0, bol=0.0, base=1000.0, reab=1000.0, monto=1000.0, prop=0, deown=0, mix="plano"),
    "O2": dict(nombre="Cuenta propia, colchón primero (base 2.000)", own=1000.0, bol=0.0, base=2000.0, reab=1000.0, monto=1000.0, prop=0, deown=0, mix="plano"),
    "H1": dict(nombre="Propia primero, evals con ganancias", own=1000.0, bol=0.0, base=1000.0, reab=1000.0, monto=1000.0, prop=1, deown=1, mix="plano"),
    "H2": dict(nombre="Repartir 500 / 500", own=500.0, bol=500.0, base=500.0, reab=1000.0, monto=500.0, prop=1, deown=0, mix="plano"),
    "H3": dict(nombre="Prop primero, cuenta propia con cobros", own=0.0, bol=1000.0, base=1000.0, reab=2000.0, monto=1000.0, prop=1, deown=0, mix="plano"),
    "O1c": dict(nombre="Informativo: O1 con Contracts = 1 tal como está codificado", own=1000.0, bol=0.0, base=1000.0, reab=1000.0, monto=1000.0, prop=0, deown=0, mix="codificado"),
}
CANDS = ["O1", "O2", "H1", "H2", "H3"]
# lectura: margen por MNQ, umbral estricto (0 = contratos abiertos del minuto), costo fijo mensual, costo por retiro, costo del depósito, sin tick extra, historia contigua
READINGS = {
    "principal":          dict(nombre="Principal: margen $100, datos $12 por mes", margen=100.0, estricto=0, fijo=12.0, retiro=0.0, deposito=0.0, costo_b=0, contiguo=0),
    "margen_50":          dict(nombre="Margen $50", margen=50.0, estricto=0, fijo=12.0, retiro=0.0, deposito=0.0, costo_b=0, contiguo=0),
    "estricto_100":       dict(nombre="Umbral estricto, margen $100 (adversa)", margen=100.0, estricto=1, fijo=12.0, retiro=0.0, deposito=0.0, costo_b=0, contiguo=0),
    "estricto_50":        dict(nombre="Umbral estricto, margen $50", margen=50.0, estricto=1, fijo=12.0, retiro=0.0, deposito=0.0, costo_b=0, contiguo=0),
    "fijos_0":            dict(nombre="Costos fijos $0", margen=100.0, estricto=0, fijo=0.0, retiro=0.0, deposito=0.0, costo_b=0, contiguo=0),
    "fijos_50":           dict(nombre="Costos fijos $50 por mes (adversa)", margen=100.0, estricto=0, fijo=50.0, retiro=0.0, deposito=0.0, costo_b=0, contiguo=0),
    "retiro_30_dep_40":   dict(nombre="Retiro $30 y depósito $40 (adversa)", margen=100.0, estricto=0, fijo=12.0, retiro=30.0, deposito=40.0, costo_b=0, contiguo=0),
    "costo_b":            dict(nombre="Costos B: sin el tick extra, las dos rutas", margen=100.0, estricto=0, fijo=12.0, retiro=0.0, deposito=0.0, costo_b=1, contiguo=0),
    "contiguo":           dict(nombre="Historia contigua, sin bootstrap", margen=100.0, estricto=0, fijo=12.0, retiro=0.0, deposito=0.0, costo_b=0, contiguo=1),
}
ADVERSAS = ["estricto_100", "fijos_50", "retiro_30_dep_40"]
BMIN = 50.0; LIQ = 25.0


# ------------------------------------------------------------------ motor
def make_route(race, fund_flow):
    """Devuelve el motor compilado. race = prop_wf.race, fund_flow = objective.fund_flow (núcleos del experimento 12, sin cambios)."""
    from numba import njit

    @njit
    def route(idx, H, WORST, NOPEN, NEED0, FIN, hown, LO, CL, Hh, ep, FL, FC, fp, par, cob, pay, mtm, rec, out):
        """Un camino. par: 0 capital en la cuenta propia, 1 bolsillo, 2 base, 3 bolsillo para (re)abrir, 4 monto de la (re)apertura, 5 prop,
        6 eval con ganancias de la cuenta, 7 precio de la eval, 8 costo fijo mensual, 9 costo por retiro, 10 costo del depósito, 11 cargo de
        liquidación, 12 margen por contrato, 13 mínimo sobre el margen, 14 contratos del umbral estricto (0 = los abiertos en el minuto).
        cob[d] = plata que llega al bolsillo el día d (retiros de la cuenta propia y payouts). out: 0 neto, 1 día de ruina de la ruta (-1),
        2 paradas por margen, 3 suma de los restos, 4 día de la primera parada (-1), 5 evals, 6 aprobadas, 7 cuentas propias abiertas,
        8 patrimonio final de la cuenta propia, 9 bolsillo final."""
        bol = par[1]; base = par[2]; reab = par[3]; monto = par[4]; prop = par[5] > 0; deown = par[6] > 0; fee = par[7]
        fijo = par[8]; wfee = par[9]; dep = par[10]; liq = par[11]; margen = par[12]; bmin = par[13]; estr = par[14]
        E = 0.0; viva = False; abiertas = 0; dia0 = 0
        if par[0] > 0: E = par[0] - dep; viva = True; abiertas = 1
        libre = 0; nev = 0; npas = 0; npar = 0; restos = 0.0; primera = -1; ruina = -1; nm = WORST.shape[1]
        for d in range(H): cob[d] = 0.0; pay[d] = 0.0
        d = 0
        while d < H:
            t = idx[d]
            # --- antes de abrir: (re)apertura, costo fijo, eval
            if (not viva) and bol >= reab:
                bol -= monto; E = monto - dep; viva = True; abiertas += 1; dia0 = d
            if viva and (d - dia0) % MES == 0: E -= fijo
            if prop and libre <= d:
                pago = False
                if bol >= fee - EPS: bol -= fee; pago = True
                elif deown and viva and E >= base + fee: E -= fee; pago = True
                if pago:
                    nev += 1
                    r, j = race(LO, CL, Hh, idx, d, H, ep)
                    if r == 1:
                        npas += 1
                        fund_flow(FL, FC, fp, idx, j + 1, H, rec, pay, mtm)
                        libre = int(rec[4]) + 1
                    elif r == -1: libre = j + 1
                    else: libre = H + 1
                elif not viva:
                    ruina = d; break                      # sin cuenta propia y sin plata para la eval que toca
            # --- durante el día: margen minuto a minuto (NEED0 solo evita recorrer los días holgados)
            if viva:
                h = hown[t]; jj = -1
                if E < NEED0[t] + h + 1e-6:
                    for j in range(nm):
                        n = NOPEN[t, j]
                        if n > 0:
                            c = estr if estr > 0 else float(n)
                            if E + WORST[t, j] - h < margen * c + bmin - EPS:
                                jj = j; break
                if jj >= 0:
                    resto = E + WORST[t, jj] - h - liq
                    bol += resto; viva = False; E = 0.0; npar += 1; restos += resto
                    if primera < 0: primera = d
                    if (not prop) and bol < reab:
                        ruina = d; break                  # cuenta propia sola: se detuvo y el bolsillo no alcanza para volver a fondearla
                else:
                    E += FIN[t] - h
            # --- cierre: payouts del día y retiros
            if pay[d] > 0.0: bol += pay[d]; cob[d] += pay[d]
            if viva:
                while E >= base + PASO:
                    E -= PASO; bol += PASO - wfee; cob[d] += PASO - wfee
            d += 1
        out[0] = bol + (E if viva else 0.0) - par[0] - par[1]; out[1] = ruina; out[2] = npar; out[3] = restos; out[4] = primera
        out[5] = nev; out[6] = npas; out[7] = abiertas; out[8] = E if viva else 0.0; out[9] = bol

    return route


def route_ref(race, fund_flow, idx, H, WORST, NOPEN, FIN, hown, LO, CL, Hh, ep, FL, FC, fp, par, vector=False):
    """Referencia de fuerza bruta, escrita desde el texto del plan: recorre cada día minuto por minuto (sin NEED0).
    vector=True usa numpy dentro del día (para los caminos reales); False es el bucle de Python puro."""
    cap, bolsillo, base, reab, monto, prop, deown, fee, fijo, wfee, dep, liq, margen, bmin, estr = [float(x) for x in par]
    cuenta = None; abiertas = 0
    if cap > 0: cuenta = dict(pat=cap - dep, dia=0); abiertas = 1
    cobros = np.zeros(H); pagos = np.zeros(H); mtm = np.zeros(H); rec = np.zeros(5)
    libre = 0; evals = 0; aprob = 0; paradas = 0; restos = 0.0; primera = -1; ruina = -1; nm = WORST.shape[1]
    for d in range(H):
        t = int(idx[d])
        if cuenta is None and bolsillo >= reab:
            bolsillo -= monto; cuenta = dict(pat=monto - dep, dia=d); abiertas += 1
        if cuenta is not None and (d - cuenta["dia"]) % MES == 0: cuenta["pat"] -= fijo
        if prop > 0 and libre <= d:
            compra = False
            if bolsillo >= fee - EPS: bolsillo -= fee; compra = True
            elif deown > 0 and cuenta is not None and cuenta["pat"] >= base + fee: cuenta["pat"] -= fee; compra = True
            if compra:
                evals += 1; r, j = race(LO, CL, Hh, idx, d, H, ep)
                if r == 1:
                    aprob += 1; fund_flow(FL, FC, fp, idx, j + 1, H, rec, pagos, mtm); libre = int(rec[4]) + 1
                elif r == -1: libre = j + 1
                else: libre = H + 1
            elif cuenta is None:
                ruina = d; break
        if cuenta is not None:
            peor = None
            if vector:
                con = np.where(estr > 0, estr, NOPEN[t].astype(np.float64))
                mal = (NOPEN[t] > 0) & (cuenta["pat"] + WORST[t] - hown[t] < margen * con + bmin - EPS)
                if mal.any(): peor = cuenta["pat"] + WORST[t, int(np.argmax(mal))] - hown[t]
            else:
                for j in range(nm):
                    if NOPEN[t, j] <= 0: continue
                    contratos = estr if estr > 0 else float(NOPEN[t, j])
                    patrimonio = cuenta["pat"] + WORST[t, j] - hown[t]
                    if patrimonio < margen * contratos + bmin - EPS: peor = patrimonio; break
            if peor is not None:
                resto = peor - liq; bolsillo += resto; cuenta = None; paradas += 1; restos += resto
                if primera < 0: primera = d
                if prop <= 0 and bolsillo < reab:
                    ruina = d; break
            else:
                cuenta["pat"] += FIN[t] - hown[t]
        if pagos[d] > 0: bolsillo += pagos[d]; cobros[d] += pagos[d]
        if cuenta is not None:
            while cuenta["pat"] >= base + PASO:
                cuenta["pat"] -= PASO; bolsillo += PASO - wfee; cobros[d] += PASO - wfee
    fin = cuenta["pat"] if cuenta is not None else 0.0
    return np.array([bolsillo + fin - cap - par[1], ruina, paradas, restos, primera, evals, aprob, abiertas, fin, bolsillo]), cobros


def need0(WORST, NOPEN, margen, bmin, estr):
    """Patrimonio mínimo al abrir el día para no tocar el margen en ningún minuto (sin recorte de edge); -inf si no hay posición."""
    con = np.full(NOPEN.shape, float(estr)) if estr > 0 else NOPEN.astype(np.float64)
    x = np.where(NOPEN > 0, margen * con + bmin - WORST, -np.inf)
    return x.max(1)


def par_of(q, rd, fee, nmax):
    """q: definición de la ruta (una entrada de ROUTES); rd: lectura (una entrada de READINGS)."""
    estr = float(nmax[q["mix"]]) if rd["estricto"] else 0.0
    return np.array([q["own"], q["bol"], q["base"], q["reab"], q["monto"], q["prop"], q["deown"], fee, rd["fijo"], rd["retiro"], rd["deposito"], LIQ, rd["margen"], rd.get("bmin", BMIN), estr], np.float64)


# ------------------------------------------------------------------ datos
def rebuild_trades(days):
    """La lista de trades de campaña, con los pasos de acct_2027.build() (que solo devuelve los caminos ya sumados)."""
    import pandas as pd
    import robust2_build as RB
    from wrq_lib import getD
    from sniper_life import build as sbuild
    from wrq_port import conflict_filter
    from six_life import new_trades
    import acct_2027 as AC
    E = RB.setup(); D = getD(RB.NAME)
    T = sbuild(E, D); T = T[T.date.isin(days)]
    NW = new_trades(D, AC.DURABLE); NW = NW[NW.date.isin(days)]
    NW = NW.assign(tin=D.sm[NW.fi.to_numpy().astype(int)], tout=D.sm[NW.xi.to_numpy().astype(int)] + 1)
    X = conflict_filter(pd.concat([T, NW], ignore_index=True).sort_values(["date", "tin"]).reset_index(drop=True))
    rth = (D.om >= 570) & (D.om < 960); last = pd.Series(D.om[rth]).groupby(D.day[rth]).max().reindex(range(D.nd)).fillna(0).to_numpy()
    X = X[~X.date.isin(set(D.daydate[np.where(last < 959)[0]].tolist()))]
    return X.reset_index(drop=True), D


def own_arrays(X, D, days, w):
    """Caminos por minuto con pesos w: peor punto del minuto, cierre del día, contratos abiertos por minuto y contratos-entrada por día.
    Mismas tres líneas que prop_wf.build_mix (el tick extra de la campaña, cc, se resta desde el primer minuto)."""
    from robust2_life import full_paths
    Xw = X.assign(w=w); low, close, fin = full_paths(Xw, days)
    cc = Xw.w.groupby(Xw.date).sum().reindex(days, fill_value=0).to_numpy().astype(np.float64)
    LO = low - cc[:, None]; CL = close - cc[:, None]; FIN = fin - cc
    pos = {d: i for i, d in enumerate(days)}; N = np.zeros((len(days), 1440), np.int16)
    fi = X.fi.to_numpy().astype(int); xi = X.xi.to_numpy().astype(int)
    for f, x, d, ww in zip(fi, xi, X.date.to_numpy(), np.asarray(w)):
        r = pos.get(d)
        if r is not None: N[r, D.sm[f]:D.sm[x] + 1] += int(ww)       # abierto desde la barra de entrada hasta la de salida inclusive
    return dict(WORST=np.ascontiguousarray(np.minimum(LO, CL)), CL=CL, FIN=FIN, N=N, cc=cc)


def setup():
    import exp12_fast_payout as E12, objective as O
    P = O.P; E12.add_firms(P)
    days, M, FU, PER = O.setup(); E12.add_mix(P, M, *CAPMIX)
    X, D = rebuild_trades(days)
    S = X["mod"].isin(["MOM1030", "CPI09"]).to_numpy()
    own = {"plano": own_arrays(X, D, days, np.ones(len(X))), "codificado": own_arrays(X, D, days, np.where(S, 4.0, X.w.to_numpy()))}
    W = dict(E12=E12, O=O, P=P, days=days, M=M, FU=FU, PER=PER, X=X, own=own, route=make_route(P.race, O.fund_flow))
    W["nmax"] = {k: int(v["N"].max()) for k, v in own.items()}
    W["dif_mezcla"] = float(max(np.abs(own["codificado"]["WORST"] - M[MIX][0]).max(), np.abs(own["codificado"]["CL"] - M[MIX][1]).max(), np.abs(own["codificado"]["FIN"] - M[MIX][2]).max()))
    return W


def world_b(W):
    """Lectura B: sin el tick extra de la campaña (se le devuelve cc a cada mezcla), para las dos rutas."""
    P = W["P"]; days, Pp = pickle.load(open(P.SRC, "rb")); M2 = {}
    for cap, m in (MIX, CAPMIX):
        _, _, ca, cb = Pp[cap]; cc = (ca + m * cb).astype(np.float64); a = W["M"][(cap, m)]
        M2[(cap, m)] = (np.ascontiguousarray(a[0] + cc[:, None]), np.ascontiguousarray(a[1] + cc[:, None]), a[2] + cc)
    own = {k: dict(WORST=np.ascontiguousarray(v["WORST"] + v["cc"][:, None]), FIN=v["FIN"] + v["cc"], N=v["N"], cc=v["cc"]) for k, v in W["own"].items()}
    return M2, P.Fund(days, M2), own


def path_list(W, per, NB, contiguo):
    P = W["P"]; H = W["O"].H; ii = W["PER"][per]
    if contiguo: return [np.arange(s, s + H, dtype=np.int64) for s in np.arange(ii[0], ii[-1] + 2 - H, 5)]
    rng = np.random.default_rng(20261212)                      # los mismos caminos del experimento 12
    return [P.boot_idx(ii[0], ii[-1] + 1, H, rng) for _ in range(NB)]


# ------------------------------------------------------------------ corrida
def stats(R, H, base_net=None):
    """R: dict de vectores por camino (first, e2, amt, net, ruin, npar, restos, nev, abiertas)."""
    first = R["first"]; e2 = R["e2"]; net = R["net"]; paid = np.isfinite(first); p2 = np.isfinite(e2); st = R["npar"] > 0
    r = {f"p{w}": 100 * float((first <= w).mean()) for w in WINS}
    r.update(P_cobra_12m=100 * float(paid.mean()), dias_med=float(np.median(first[paid])) if paid.any() else None,
             primer_cobro_med=float(np.nanmedian(R["amt"])) if paid.any() else None,
             p44_1000=100 * float((e2 <= 44).mean()), P_1000_12m=100 * float(p2.mean()), dias_med_1000=float(np.median(e2[p2])) if p2.any() else None,
             P_ruina=100 * float(R["ruin"].mean()), P_parada=100 * float(st.mean()), paradas_anio=float(R["npar"].mean()),
             resto_medio=float(R["restos"].sum() / R["npar"].sum()) if R["npar"].sum() else None,
             dia_parada_med=float(np.median(R["primera"][st]) + 1) if st.any() else None,
             P_mitad=100 * float((net <= -500.0).mean()), P_anio_neg=100 * float((net < 0).mean()),
             neto_med=float(np.median(net)), neto_p10=float(np.percentile(net, 10)), neto_media=float(net.mean()), neto_p90=float(np.percentile(net, 90)),
             neto_min=float(net.min()), neto_ruina_media=float(net[R["ruin"]].mean()) if R["ruin"].any() else None,
             evals_anio=float(R["nev"].mean()), cuentas_propias=float(R["abiertas"].mean()), P_abre=100 * float((R["abiertas"] > 0).mean()), n=int(len(net)))
    if base_net is not None:
        dlt = net - base_net; r.update(P_gana=100 * float((dlt > 0).mean()), P_pierde=100 * float((dlt < 0).mean()), dif_med=float(np.median(dlt)))
    return r


def run_cell(W, rd, hc, per, paths, routes, Mx=None, FUx=None, ownx=None, keep=False, defs=None):
    """Todas las rutas sobre los mismos caminos de un (lectura, edge, período). defs: definiciones de ruta (por defecto ROUTES)."""
    E12, O, P = W["E12"], W["O"], W["P"]; days = W["days"]; H = O.H; M = Mx or W["M"]; FU = FUx or W["FU"]; own = ownx or W["own"]; defs = defs or ROUTES
    F = P.FIRMS[FIRM]; ep = P.ep_of(F, E12.EVALS[EVAL][0]); LO, CL, FINp = M[MIX]; Hh = P.haircut(days, FINp, hc)
    FL, FC, fp = E12.tiers(P, FU, hc, FIRM, PF, CAPMIX); NB = len(paths); res = {}; raw = {}
    cob = np.zeros(H); pay = np.zeros(H); mtm = np.zeros(H); rec = np.zeros(5); out = np.zeros(10)
    pre = {}
    for k, v in own.items():
        nd0 = need0(v["WORST"], v["N"], rd["margen"], rd.get("bmin", BMIN), W["nmax"][k] if rd["estricto"] else 0)
        pre[k] = (v["WORST"], v["N"], nd0, v["FIN"], P.haircut(days, v["FIN"], hc))
    for rt in routes:
        par = par_of(defs[rt], rd, F["fee"], W["nmax"]); WO, NO, ND, FO, ho = pre[defs[rt]["mix"]]
        R = dict(first=np.full(NB, np.inf), e2=np.full(NB, np.inf), amt=np.full(NB, np.nan), net=np.zeros(NB), ruin=np.zeros(NB, bool), npar=np.zeros(NB),
                 restos=np.zeros(NB), primera=np.full(NB, -1.0), nev=np.zeros(NB), abiertas=np.zeros(NB))
        for b, bi in enumerate(paths):
            mtm[:] = 0; W["route"](bi, H, WO, NO, ND, FO, ho, LO, CL, Hh, ep, FL, FC, fp, par, cob, pay, mtm, rec, out)
            pos = np.nonzero(cob > 0)[0]
            if len(pos):
                R["first"][b] = pos[0] + 1; R["amt"][b] = cob[pos[0]]
                c = np.cumsum(cob); q = np.nonzero(c >= 1000.0 - EPS)[0]
                if len(q): R["e2"][b] = q[0] + 1
            R["net"][b] = out[0]; R["ruin"][b] = out[1] >= 0; R["npar"][b] = out[2]; R["restos"][b] = out[3]; R["primera"][b] = out[4]; R["nev"][b] = out[5]; R["abiertas"][b] = out[7]
        raw[rt] = R
    for rt in routes: res[rt] = stats(raw[rt], H, raw["P0"]["net"] if (rt != "P0" and "P0" in raw) else None)
    return (res, raw) if keep else res


def run_reading(W, name, NB=1000, routes=None, log=True, rd=None, defs=None):
    rd = rd or READINGS[name]; P = W["P"]; routes = routes or list(defs or ROUTES); t0 = time.time()
    Mx = FUx = ownx = None
    if rd["costo_b"]: Mx, FUx, ownx = world_b(W)
    out = {rt: {} for rt in routes}
    for hc in P.HC:
        for per in W["PER"]:
            paths = path_list(W, per, NB, rd["contiguo"])
            r = run_cell(W, rd, hc, per, paths, routes, Mx, FUx, ownx, defs=defs)
            for rt in routes: out[rt][f"{EDGE[hc]} | {per}"] = r[rt]
            if log: print(f"{time.time() - t0:5.0f}s {name} {EDGE[hc]} {per} ({len(paths)} caminos)", flush=True)
    return out


# ------------------------------------------------------------------ regla pre-registrada
def elig(c, per):
    a, b = c[f"menos_35 | {per}"], c[f"completo | {per}"]
    return bool(a["P_ruina"] <= RULE["ruina_35"] and b["P_ruina"] <= RULE["ruina_completo"] and a["neto_med"] > 0)


def vias(c, p0, per):
    a, z = c[f"menos_35 | {per}"], p0[f"menos_35 | {per}"]; k = RULE["primaria"]
    antes = bool(a[k] - z[k] > RULE["margen_pts"] and a["neto_med"] >= RULE["neto_min"] * z["neto_med"])
    mas = bool(a["neto_med"] >= RULE["neto_mas"] * z["neto_med"] and a[k] >= z[k] - RULE["margen_pts"] and a["P_ruina"] <= z["P_ruina"] + RULE["ruina_extra"])
    return dict(cobra_antes=antes, deja_mas=mas)


def verdict(Rr):
    p0 = Rr["P0"]; k = RULE["primaria"]; pri = lambda c, per: Rr[c][f"menos_35 | {per}"][k]
    det = {}
    for c in CANDS:
        v1, v2 = vias(Rr[c], p0, "T1"), vias(Rr[c], p0, "T2")
        det[c] = dict(elegible_T1=elig(Rr[c], "T1"), elegible_T2=elig(Rr[c], "T2"), vias_T1=v1, vias_T2=v2, primaria_T1=pri(c, "T1"), primaria_T2=pri(c, "T2"))
        det[c]["pasa_T1"] = bool(det[c]["elegible_T1"] and (v1["cobra_antes"] or v1["deja_mas"]))
        det[c]["confirma_T2"] = bool(det[c]["elegible_T2"] and ((v1["cobra_antes"] and v2["cobra_antes"]) or (v1["deja_mas"] and v2["deja_mas"])))
    v = dict(base_T1=pri("P0", "T1"), base_T2=pri("P0", "T2"), detalle=det, elegido=None, confirma=False, veredicto="sin cambio")
    ok = [c for c in CANDS if det[c]["pasa_T1"]]
    if not ok:
        v["motivo"] = "ningún candidato es elegible y mejora a la plaza prop en T1"
    else:
        best = max(pri(c, "T1") for c in ok); cerca = [c for c in SIMPLE if c in ok and best - pri(c, "T1") <= RULE["margen_pts"]]
        pick = cerca[0]; v["elegido"] = pick; v["mejor_T1"] = max(ok, key=lambda c: pri(c, "T1")); v["pasan_T1"] = ok; v["confirma"] = det[pick]["confirma_T2"]
        if v["confirma"]: v["veredicto"] = "capital propio" if pick in ("O1", "O2") else "complementario"
        else: v["motivo"] = f"el elegido en T1 ({pick}) no confirma en T2"
    sol = {}
    for c in ("O1", "O2"):                                  # la cuenta propia sola contra la plaza prop, caso -35 %
        g = {}
        for per in ("T1", "T2"):
            a, z = Rr[c][f"menos_35 | {per}"], p0[f"menos_35 | {per}"]
            g[per] = dict(cobra_antes=bool(a[k] > z[k]), deja_mas=bool(a["neto_med"] > z["neto_med"]), menos_ruina=bool(a["P_ruina"] < z["P_ruina"]))
        n = sum(sum(x.values()) for x in g.values())
        sol[c] = dict(detalle=g, lectura="mejor en todo" if n == 6 else ("peor en todo" if n == 0 else "mejor en una cosa y peor en otra"))
    v["cuenta_propia_sola"] = sol
    return v


def robustez(V):
    """Punto 6 de la regla: un cambio en la lectura principal que no se sostiene en alguna lectura adversa queda condicional."""
    main = V["principal"]; r = dict(veredicto_principal=main["veredicto"], elegido=main["elegido"], adversas={k: dict(veredicto=V[k]["veredicto"], elegido=V[k]["elegido"]) for k in ADVERSAS if k in V})
    if main["veredicto"] == "sin cambio": r["final"] = "sin cambio"
    else:
        cae = [k for k in ADVERSAS if k in V and not (V[k]["veredicto"] == main["veredicto"] and V[k]["elegido"] == main["elegido"])]
        r["final"] = main["veredicto"] + (" (condicional)" if cae else " (firme)"); r["no_se_sostiene_en"] = cae
    return r


def structure(W):
    X = W["X"]; days = W["days"]; t1 = days < W["P"].T1_END; o = {}
    for k, v in W["own"].items():
        dm = v["N"].max(1); f = v["FIN"]
        dd = lambda x: float((np.maximum.accumulate(np.cumsum(x)) - np.cumsum(x)).max())
        o[k] = dict(max_abiertos=int(v["N"].max()), dias_por_maximo={int(a): int(b) for a, b in zip(*np.unique(dm, return_counts=True))},
                    media_dia_T1=float(f[t1].mean()), media_dia_T2=float(f[~t1].mean()), desvio_dia_T1=float(f[t1].std()), desvio_dia_T2=float(f[~t1].std()),
                    peor_dia=float(f.min()), peor_minuto_intradia=float(v["WORST"].min()), drawdown_max_T1=dd(f[t1]), drawdown_max_T2=dd(f[~t1]),
                    contratos_entrada_dia=float(v["cc"].mean()))
    return dict(trades=int(len(X)), dias=int(len(days)), desde=int(days[0]), hasta=int(days[-1]), mezclas=o, dif_mezcla_cache=W["dif_mezcla"])


def check_exp12(Rp0, tol=1e-6):
    """Las cifras publicadas del experimento 12 para la plaza elegida, celda por celda."""
    pub = json.load(open(os.path.join(HERE, "exp12_fast_payout.json")))["candidatos"][P0_ID]["r"]; bad = []; n = 0
    for cell, r in pub.items():
        for q in ("p22", "p44", "p66", "P_cobra_12m", "dias_med", "primer_cobro_med", "P_ruina", "neto_med", "neto_p10", "neto_media", "P_anio_neg"):
            n += 1
            if abs(Rp0[cell][q] - r[q]) > tol: bad.append((cell, q, Rp0[cell][q], r[q]))
    return dict(cifras=n, diferencias=len(bad), detalle=bad[:10], p44_menos_35=[Rp0["menos_35 | T1"]["p44"], Rp0["menos_35 | T2"]["p44"]])


# Fuera del pre-registro (descriptivo, no entra en la regla). Cota favorable: la cuenta solo se detiene cuando el patrimonio en el peor
# punto del minuto es negativo (sin margen ni mínimo). Barrido de capital: la cuenta propia sola con más capital inicial (base = capital).
COTA = dict(nombre="Cota favorable: sin margen, la cuenta se detiene solo con patrimonio negativo", margen=0.0, bmin=0.0, estricto=0, fijo=12.0, retiro=0.0, deposito=0.0, costo_b=0, contiguo=0)
CAPITALES = (1000, 2000, 3000, 5000, 10000, 20000)


def extras(W, NB):
    cota = run_reading(W, "cota_sin_margen", NB, rd=COTA)
    defs = {f"K{k}": dict(nombre=f"Cuenta propia sola con ${k}", own=float(k), bol=0.0, base=float(k), reab=float(k), monto=float(k), prop=0, deown=0, mix="plano") for k in CAPITALES}
    return dict(nota="descriptivo, calculado después de ver los resultados; no entra en la regla", cota_sin_margen=cota, cota_regla_informativa=verdict(cota),
                capital=run_reading(W, "capital", NB, rd=READINGS["principal"], defs=defs))


def diag_paradas(W, NB=1000):
    """Descriptivo: el minuto de la primera parada de O1 en la lectura principal (bucle de Python aparte del motor)."""
    P = W["P"]; H = W["O"].H; days = W["days"]; v = W["own"]["plano"]; WO, N, FIN, CL = v["WORST"], v["N"], v["FIN"], v["CL"]
    rd = READINGS["principal"]; q = ROUTES["O1"]; o = {}
    for hc in P.HC:
        ho = P.haircut(days, FIN, hc)
        for per in W["PER"]:
            rows = []
            for bi in path_list(W, per, NB, 0):
                E = q["own"]; d0 = 0
                for d in range(H):
                    t = bi[d]
                    if (d - d0) % MES == 0: E -= rd["fijo"]
                    mal = (N[t] > 0) & (E + WO[t] - ho[t] < rd["margen"] * N[t] + BMIN - EPS)
                    if mal.any():
                        j = int(np.argmax(mal)); prev = int(N[t, j - 1]) if j > 0 else 0; eq = E + WO[t, j] - ho[t]
                        rech = int(N[t, j]) > prev and (prev == 0 or eq >= rd["margen"] * prev + BMIN - EPS)     # entrada nueva: con los contratos del minuto anterior no se disparaba
                        rows.append((E, eq, CL[t, j] - WO[t, j], FIN[t] - WO[t, j], N[t, j], rech, d + 1)); break
                    E += FIN[t] - ho[t]
                    while E >= q["base"] + PASO: E -= PASO
            R = np.array(rows, np.float64)
            if not len(R): o[f"{EDGE[hc]} | {per}"] = dict(paradas=0, caminos=NB); continue
            o[f"{EDGE[hc]} | {per}"] = dict(paradas=int(len(R)), caminos=NB, patrimonio_al_abrir_med=float(np.median(R[:, 0])), patrimonio_parada_med=float(np.median(R[:, 1])),
                                           patrimonio_parada_p10=float(np.percentile(R[:, 1], 10)), patrimonio_parada_min=float(R[:, 1].min()), P_deuda=100 * float((R[:, 1] - LIQ < 0).mean()),
                                           cierre_minuto_menos_peor_media=float(R[:, 2].mean()), cierre_dia_menos_peor_media=float(R[:, 3].mean()), cierre_dia_menos_peor_med=float(np.median(R[:, 3])),
                                           contratos={int(a): 100 * float(b) / len(R) for a, b in zip(*np.unique(R[:, 4], return_counts=True))},
                                           P_entrada_sin_margen=100 * float(R[:, 5].mean()), dia_med=float(np.median(R[:, 6])))
    return o


def mc_error(W, NB, names=("principal", "estricto_100", "estricto_50", "fijos_50", "retiro_30_dep_40"), nrep=4000):
    """Descriptivo: error de Monte Carlo de la comparación que decide (mediana del neto de H3 contra la de P0, −35 %), remuestreando los caminos de a pares."""
    o = {}; rng = np.random.default_rng(1919)
    for name in names:
        rd = READINGS[name]; o[name] = {}
        for per in W["PER"]:
            _, raw = run_cell(W, rd, 0.35, per, path_list(W, per, NB, 0), ["P0", "H3"], keep=True)
            a, b = raw["H3"]["net"], raw["P0"]["net"]; ii = rng.integers(0, len(a), (nrep, len(a))); ma = np.median(a[ii], 1); mb = np.median(b[ii], 1); q = ma / mb
            o[name][per] = dict(razon=float(np.median(a) / np.median(b)), razon_p5=float(np.percentile(q, 5)), razon_p95=float(np.percentile(q, 95)), P_razon_110=100 * float((q >= RULE["neto_mas"]).mean()),
                                P_razon_100=100 * float((q >= 1.0).mean()), ee_mediana_H3=float(ma.std()), ee_mediana_P0=float(mb.std()), dif_medianas=float(np.median(a) - np.median(b)), ee_dif=float((ma - mb).std()))
    return o


def run(NB=1000):
    W = setup(); out = dict(NB=NB, regla=RULE, rutas={k: v["nombre"] for k, v in ROUTES.items()}, lecturas_def=READINGS, supuestos=dict(minimo_sobre_margen=BMIN, cargo_liquidacion=LIQ, mes_dias=MES, paso_retiro=PASO),
                            estructura=structure(W), lecturas={}, veredictos={})
    print("estructura", json.dumps(out["estructura"], ensure_ascii=False)[:600], flush=True)
    if W["dif_mezcla"] > 1e-6: raise SystemExit(f"la lista reconstruida no reproduce la mezcla en caché (dif {W['dif_mezcla']}): no hay experimento")
    out["autotest"] = st = selftest(W=W)
    if st["total"]: raise SystemExit("el autotest tiene diferencias: no hay experimento")
    main = run_reading(W, "principal", NB); out["lecturas"]["principal"] = main
    out["control_exp12"] = c12 = check_exp12(main["P0"]); print("control exp 12:", json.dumps(c12, ensure_ascii=False), flush=True)
    if c12["diferencias"]:
        out["veredictos"] = {"final": "no se reproducen las cifras del experimento 12: sin comparación"}; return out
    out["veredictos"]["principal"] = verdict(main)
    for name in READINGS:
        if name == "principal": continue
        out["lecturas"][name] = r = run_reading(W, name, NB); out["veredictos"][name] = verdict(r)
    out["robustez"] = robustez(out["veredictos"])
    out["paradas_O1"] = diag_paradas(W, NB)
    out["error_mc"] = mc_error(W, NB)
    out["fuera_de_registro"] = extras(W, NB)
    return out


# ------------------------------------------------------------------ autotest
def selftest(NCASE=4000, NREAL=25, W=None):
    rng = np.random.default_rng(19); bad = 0; tot = 0; t0 = time.time()
    W = W or setup(); O = W["O"]; P = W["P"]; route = W["route"]
    # A. entradas al azar: motor contra la referencia de fuerza bruta (bucle de Python minuto a minuto), todas las rutas y lecturas
    cnt = dict(paradas=0, ruinas=0, cobros=0, evals=0, reaperturas=0)
    for case in range(NCASE):
        nd = 40; nm = 30; H = int(rng.integers(30, 64)); idx = rng.integers(0, nd, H).astype(np.int64)
        N = np.zeros((nd, nm), np.int16)
        for t in range(nd):
            for _ in range(int(rng.integers(0, 5))):
                a = int(rng.integers(0, nm - 1)); b = int(rng.integers(a + 1, nm + 1)); N[t, a:b] += int(rng.integers(1, 3))
        sc = float(rng.choice([15.0, 40.0, 90.0])); stp = rng.normal(2.0, sc, (nd, nm)) * (N > 0); CLo = np.cumsum(stp, 1)
        WORST = np.ascontiguousarray(np.minimum(CLo, CLo - np.abs(rng.normal(0, sc, (nd, nm))) * (N > 0))); FIN = CLo[:, -1].copy()
        hown = np.full(nd, float(rng.choice([0.0, 3.0, 9.0])))
        # plaza prop sintética: objetivo 600, drawdown 500, consistencia 50 %; fondeada Flex con retiro a 1.000 (mínimo de 500 por retiro)
        pstep = rng.normal(8.0, 60.0, (nd, nm)); CLp = np.cumsum(pstep, 1); LOp = np.ascontiguousarray(np.minimum(CLp, CLp - np.abs(rng.normal(0, 40.0, (nd, nm))))); CLp = np.ascontiguousarray(CLp)
        Hh = np.zeros(nd); ep = np.array([600.0, 500.0, 0.5, 1, 270.0, 0.0, 0, 1, 1, 0, 0, 0, 0.0, 100.0, 0.0])
        FL = np.ascontiguousarray(np.array([LOp.min(1), LOp.min(1)])); FC = np.ascontiguousarray(np.array([CLp[:, -1], CLp[:, -1]]))
        fp = np.array([0, 100.0, 1000.0, 1e9, 1, 1000.0, 0.0, 50.0, int(rng.integers(1, 4)), 500.0], np.float64)
        rt = list(ROUTES)[case % len(ROUTES)]; q = ROUTES[rt]; estr = float(N.max()) if rng.random() < 0.3 else 0.0
        par = np.array([q["own"], q["bol"], q["base"], q["reab"], q["monto"], q["prop"], q["deown"], float(rng.choice([45.0, 89.0, 150.0])), float(rng.choice([0.0, 12.0, 50.0])),
                        float(rng.choice([0.0, 30.0])), float(rng.choice([0.0, 40.0])), LIQ, float(rng.choice([50.0, 100.0])), BMIN, estr])
        nd0 = need0(WORST, N, par[12], par[13], estr)
        cob = np.zeros(H); pay = np.zeros(H); mtm = np.zeros(H); rec = np.zeros(5); out = np.zeros(10)
        route(idx, H, WORST, N, nd0, FIN, hown, LOp, CLp, Hh, ep, FL, FC, fp, par, cob, pay, mtm, rec, out)
        ro, rc = route_ref(P.race, O.fund_flow, idx, H, WORST, N, FIN, hown, LOp, CLp, Hh, ep, FL, FC, fp, par)
        tot += 1; cnt["paradas"] += int(out[2]); cnt["ruinas"] += int(out[1] >= 0); cnt["cobros"] += int((cob > 0).sum()); cnt["evals"] += int(out[5]); cnt["reaperturas"] += int(max(0, out[7] - (1 if q["own"] > 0 else 0)))
        if np.abs(out - ro).max() > 1e-7 or np.abs(cob - rc).max() > 1e-7:
            bad += 1
            if bad <= 5: print("DIF A", case, rt, out.round(4).tolist(), ro.round(4).tolist())
    print(f"A. {tot} casos al azar, {bad} diferencias contra la fuerza bruta (ocurrieron: {cnt}) [{time.time() - t0:.0f}s]", flush=True)
    # B. caminos reales
    H = O.H; E12 = W["E12"]; F = P.FIRMS[FIRM]; days = W["days"]
    print(f"C. lista reconstruida contra la mezcla en caché: diferencia máxima {W['dif_mezcla']:.2e}", flush=True); badc = int(W["dif_mezcla"] > 1e-6)
    from bankroll_seat import with_bankroll
    b1 = 0; b2 = 0; n1 = 0; n2 = 0
    for hc in P.HC:
        ep = P.ep_of(F, E12.EVALS[EVAL][0]); LO, CL, FINp = W["M"][MIX]; Hh = P.haircut(days, FINp, hc); FL, FC, fp = E12.tiers(P, W["FU"], hc, FIRM, PF, CAPMIX)
        A = dict(ep=ep, mix=MIX, fee=F["fee"], tiers=(FL, FC, fp), act=float(F.get("act", 0.0)), Hh=Hh)
        for per in W["PER"]:
            paths = path_list(W, per, 300, 0)
            for name in ("principal", "estricto_50", "retiro_30_dep_40"):
                rd = READINGS[name]; pre = {}
                for k, v in W["own"].items():
                    pre[k] = (v["WORST"], v["N"], need0(v["WORST"], v["N"], rd["margen"], BMIN, W["nmax"][k] if rd["estricto"] else 0), v["FIN"], P.haircut(days, v["FIN"], hc))
                cob = np.zeros(H); pay = np.zeros(H); mtm = np.zeros(H); rec = np.zeros(5); out = np.zeros(10)
                for b, bi in enumerate(paths):
                    if name == "principal":                 # B1: con la cuenta propia apagada, el flujo diario de objective.seat_flow con la caja del experimento 12
                        WO, NO, ND, FO, ho = pre["plano"]; par = par_of(ROUTES["P0"], rd, F["fee"], W["nmax"])
                        route(bi, H, WO, NO, ND, FO, ho, LO, CL, Hh, ep, FL, FC, fp, par, cob, pay, mtm, rec, out)
                        f = np.zeros(H); mm = np.zeros(H); ev = np.zeros((O.MAXEV, 5)); O.run_seat(W["M"], A, bi, 0, H, f, mm, ev)
                        net, ruin, _ = with_bankroll(f, 1000.0); cash = 1000.0 + np.cumsum(f); q = np.nonzero(cash < -1e-9)[0]; lim = int(q[0]) if len(q) else H
                        ref = np.where(f > 0, f, 0.0); ref[lim:] = 0.0; n1 += 1
                        if abs(out[0] - net) > 1e-7 or bool(out[1] >= 0) != bool(ruin) or np.abs(cob - ref).max() > 1e-7 or (ruin and int(out[1]) != lim):
                            b1 += 1
                            if b1 <= 5: print("DIF B1", hc, per, b, out[:2], net, ruin, lim)
                    if b < NREAL:                           # B2: todas las rutas contra la referencia que recorre los 1.440 minutos de cada día
                        for rt in ROUTES:
                            WO, NO, ND, FO, ho = pre[ROUTES[rt]["mix"]]; par = par_of(ROUTES[rt], rd, F["fee"], W["nmax"])
                            route(bi, H, WO, NO, ND, FO, ho, LO, CL, Hh, ep, FL, FC, fp, par, cob, pay, mtm, rec, out)
                            ro, rc = route_ref(P.race, O.fund_flow, bi, H, WO, NO, FO, ho, LO, CL, Hh, ep, FL, FC, fp, par, vector=True); n2 += 1
                            if np.abs(out - ro).max() > 1e-6 or np.abs(cob - rc).max() > 1e-6:
                                b2 += 1
                                if b2 <= 5: print("DIF B2", hc, per, name, rt, b, out.round(3).tolist(), ro.round(3).tolist())
            print(f"   {EDGE[hc]} {per} [{time.time() - t0:.0f}s]", flush=True)
    print(f"B1. cuenta propia apagada contra objective.seat_flow + caja del experimento 12: {n1} caminos, {b1} diferencias", flush=True)
    print(f"B2. motor contra la referencia minuto a minuto sobre caminos reales: {n2} rutas-camino, {b2} diferencias", flush=True)
    # D. cifras publicadas del experimento 12
    c12 = check_exp12(run_reading(W, "principal", 1000, routes=["P0"], log=False)["P0"])
    print(f"D. experimento 12 publicado: {c12['cifras']} cifras, {c12['diferencias']} diferencias; P(primer cobro <= 44 d) con -35 %: {c12['p44_menos_35'][0]:.1f} / {c12['p44_menos_35'][1]:.1f}", flush=True)
    total = bad + badc + b1 + b2 + c12["diferencias"]; print(f"autotest: {total} diferencias en total", flush=True)
    return dict(total=int(total), A_casos=tot, A_diferencias=bad, A_ocurrencias=cnt, B1_caminos=n1, B1_diferencias=b1, B2_rutas_camino=n2, B2_diferencias=b2,
                C_dif_mezcla=W["dif_mezcla"], D_cifras=c12["cifras"], D_diferencias=c12["diferencias"], D_p44_menos_35=c12["p44_menos_35"])


# ------------------------------------------------------------------ informe
def _n(v, d=0):
    if v is None: return "—"
    if round(v, d) == 0: v = 0.0
    return f"{v:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".").replace("-", "−")


CASOS = [("completo", "Edge completo"), ("menos_35", "Edge −35 %"), ("cero", "Edge cero")]
ORDEN = ["P0", "O1", "O2", "H1", "H2", "H3", "O1c"]
CORTO = {"P0": "P0 · plaza prop (experimento 12)", "O1": "O1 · cuenta propia, base 1.000", "O2": "O2 · cuenta propia, base 2.000", "H1": "H1 · propia primero, evals con ganancias",
         "H2": "H2 · repartir 500 / 500", "H3": "H3 · prop primero, propia con cobros", "O1c": "O1c · informativo: `Contracts = 1` codificado"}


def write_md(out, path):
    L = []; A = L.append
    A("# Experimento 19: cuenta propia de $1.000 contra la plaza prop — 2026-12-12\n")
    if "principal" not in out.get("veredictos", {}):
        A("No se reprodujeron las cifras publicadas del experimento 12: no hay comparación. Detalle en `control_exp12` del JSON.")
        open(path, "w", encoding="utf-8").write("\n".join(L) + "\n"); return
    Lc = out["lecturas"]; R = Lc["principal"]; Vs = out["veredictos"]; V = Vs["principal"]; rb = out["robustez"]; NB = out["NB"]; st = out["autotest"]; c12 = out["control_exp12"]
    X = out["fuera_de_registro"]; es = out["estructura"]; mz = es["mezclas"]; rule = out["regla"]; PD = out["paradas_O1"]

    def g(rt, edge, per, k, Rr=None): return (Rr or R)[rt][f"{edge} | {per}"][k]
    def two(rt, edge, k, d=0, Rr=None, suf=""): return f"{_n(g(rt, edge, 'T1', k, Rr), d)} / {_n(g(rt, edge, 'T2', k, Rr), d)}{suf}"
    def pct(rt, edge, k, Rr=None): return two(rt, edge, k, 1, Rr, " %")
    def h3_solo(v): return bool(v["detalle"]["H3"]["pasa_T1"] and v["detalle"]["H3"]["confirma_T2"])
    si = lambda b: "sí" if b else "no"

    A(f"Regla pre-registrada: `docs/PLAN_2026-12-12_exp19_capital_propio.md` (commit `67e6655`, antes de calcular). Script: `research/mine/exp19_own_capital.py`. Salida: "
      f"`research/mine/exp19_own_capital.json`. Caja inicial $1.000, 252 días hábiles, {_n(NB)} caminos por período y por edge, los mismos del experimento 12; todas las rutas corren "
      "sobre el mismo camino. Cada celda es arranques 2020-22 / 2023-26 (T1 / T2). Montos en USD. Siempre los tres casos: edge completo, −35 % y cero. Nada de esto promete ingresos.\n")

    # ------------------------------------------------------------ veredicto
    A("## Veredicto\n")
    A(f"**Por la regla pre-registrada: {rb['final']}.** En la práctica no cambia nada hoy: los primeros $1.000 siguen yendo a la plaza prop y el runbook no se toca.\n")
    A(f"- **La cuenta propia sola no es elegible.** Con $1.000 y 1 MNQ por entrada (O1), con −35 % de edge la ruta se queda sin plata en el {pct('O1', 'menos_35', 'P_ruina')} de los caminos "
      f"a 12 meses (tope de la regla: {_n(rule['ruina_35'])} %; plaza prop: {pct('P0', 'menos_35', 'P_ruina')}) y la mediana del neto es {two('O1', 'menos_35', 'neto_med')} contra "
      f"{two('P0', 'menos_35', 'neto_med')}. Con el edge completo quiebra el {pct('O1', 'completo', 'P_ruina')} (tope: {_n(rule['ruina_completo'])} %; plaza prop: {pct('P0', 'completo', 'P_ruina')}). "
      f"Con edge cero quiebra el {pct('O1', 'cero', 'P_ruina')} contra {pct('P0', 'cero', 'P_ruina')}. La variante que junta colchón antes de retirar (O2) es "
      f"{V['cuenta_propia_sola']['O2']['lectura']} con −35 %.")
    A(f"- **Lo único que hace mejor es cobrar antes.** P(retirar los primeros $500 en 44 días hábiles o menos) con −35 %: {pct('O1', 'menos_35', 'p44')} contra {pct('P0', 'menos_35', 'p44')}; "
      f"entre los que cobran, el día mediano del primer retiro es {two('O1', 'menos_35', 'dias_med')} contra {two('P0', 'menos_35', 'dias_med')}. Con el edge completo la diferencia es chica "
      f"({pct('O1', 'completo', 'p44')} contra {pct('P0', 'completo', 'p44')}) y con edge cero es donde más se nota ({pct('O1', 'cero', 'p44')} contra {pct('P0', 'cero', 'p44')}): la cuenta "
      "propia cobra rápido porque no tiene que pasar una evaluación, no porque gane más. Ese retiro no saca la plata del riesgo: los $1.000 siguen en la cuenta, que se detiene por margen al "
      + ("menos una vez en todos los caminos, también con el edge completo" if min(g("O1", e, p, "P_parada") for e in ("menos_35", "completo") for p in ("T1", "T2")) > 99.95
         else f"menos una vez en el {pct('O1', 'menos_35', 'P_parada')} de los caminos (con el edge completo, {pct('O1', 'completo', 'P_parada')})")
      + f" ({two('O1', 'menos_35', 'paradas_anio', 1)} paradas por año con −35 %; en cada una quedan en promedio ${two('O1', 'menos_35', 'resto_medio')} de los $1.000).")
    A(f"- **El único candidato que pasa la regla es el híbrido H3:** empezar con la plaza prop y, cuando el bolsillo llega a $2.000, abrir la cuenta propia con $1.000 de los cobros. Hasta el "
      f"primer cobro es idéntico a la plaza prop (misma P(primer cobro ≤ 44 d)). Con −35 %: neto mediano {two('H3', 'menos_35', 'neto_med')} contra {two('P0', 'menos_35', 'neto_med')}; "
      f"P(ruina) {pct('H3', 'menos_35', 'P_ruina')} contra {pct('P0', 'menos_35', 'P_ruina')}. Pasa en T1 por la vía «deja más» y confirma en T2 por la misma vía.")
    adv = []
    for k in ADVERSAS:
        ok = Vs[k]["veredicto"] == V["veredicto"] and Vs[k]["elegido"] == V["elegido"]
        adv.append(f"{READINGS[k]['nombre'].replace(' (adversa)', '').lower()}: H3 deja {two('H3', 'menos_35', 'neto_med', Rr=Lc[k])} contra {two('P0', 'menos_35', 'neto_med', Rr=Lc[k])} "
                   f"(el +10 % que pide la regla es {_n(rule['neto_mas'] * g('P0', 'menos_35', 'T1', 'neto_med', Lc[k]))} / {_n(rule['neto_mas'] * g('P0', 'menos_35', 'T2', 'neto_med', Lc[k]))}) → "
                   f"{'se sostiene' if ok else 'no se sostiene'}")
    advt = "; ".join(adv); advt = advt[:1].upper() + advt[1:]
    A(f"- **Es condicional (punto 6 de la regla):** el cambio no se sostiene en {len(rb.get('no_se_sostiene_en', []))} de las {len(ADVERSAS)} lecturas adversas. " + advt + ". "
      "Con el umbral estricto (margen para los 7 contratos que el set puede llegar a tener, $750 siempre que hay posición) H3 deja menos que la plaza sola en T2. Por la regla, el runbook no se "
      "toca hasta confirmar con el bróker cómo calcula el margen y cuánto cuestan depósitos y retiros.")
    sens = [k for k in READINGS if k != "principal"]; nsc = sum(Vs[k]["veredicto"] == "sin cambio" for k in sens); nh3 = sum(h3_solo(Vs[k]) for k in READINGS)
    h2 = [READINGS[k]["nombre"].lower() for k in sens if Vs[k]["elegido"] == "H2"]
    A(f"- **El resultado es frágil a la elección en T1.** En {nsc} de las {len(sens)} lecturas de sensibilidad la regla da «sin cambio»"
      + (f"; en {len(h2)} de ellas ({' y '.join(h2)}, las dos favorables a la cuenta propia) porque en T1 elige a H2 por cobrar antes, y H2 no confirma" if h2 else "")
      + f". H3 mirado solo pasa T1 y confirma T2 en {nh3} de las {len(READINGS)} lecturas. En la lectura principal H2 queda afuera en T1 por la mediana del neto "
      f"({_n(g('H2', 'menos_35', 'T1', 'neto_med'))} contra el mínimo de {_n(rule['neto_min'] * g('P0', 'menos_35', 'T1', 'neto_med'))})"
      + ("; con $12 menos de costo fijo por mes habría sido el elegido y el veredicto habría sido «sin cambio»." if Vs["fijos_0"]["elegido"] == "H2" and Vs["fijos_0"]["veredicto"] == "sin cambio" else "."))
    A(f"- **Qué compra H3: más exposición al mismo edge, pagada con cobros.** No diversifica (la cuenta propia y la prop operan los mismos trades el mismo día). Gana si el edge existe y pierde "
      f"si no. Con edge cero la media del neto es {two('H3', 'cero', 'neto_media')} contra {two('P0', 'cero', 'neto_media')} y la ruina {pct('H3', 'cero', 'P_ruina')} contra "
      f"{pct('P0', 'cero', 'P_ruina')}. Con −35 % sube P(año en pérdida) a {pct('H3', 'menos_35', 'P_anio_neg')} contra {pct('P0', 'menos_35', 'P_anio_neg')} y el p10 del neto queda en "
      f"{two('H3', 'menos_35', 'neto_p10')} contra {two('P0', 'menos_35', 'neto_p10')}. La cuenta propia que abre se detiene por margen {two('H3', 'menos_35', 'paradas_anio', 1)} veces por año "
      "en promedio. La vía «deja más» que escribí mira la mediana y la P(ruina), no esa cola: es una debilidad de la regla.")
    A(f"- **Prender la estrategia tal cual (`Contracts = 1` codificado, hasta {mz['codificado']['max_abiertos']} MNQ abiertos) en una cuenta de $1.000 es peor** (informativo): con −35 % quiebra "
      f"el {pct('O1c', 'menos_35', 'P_ruina')} y con el edge completo el {pct('O1c', 'completo', 'P_ruina')}.\n")
    A("Los tres casos, lectura principal (T1 / T2):\n")
    A("| | Edge completo | Edge −35 % | Edge cero |"); A("|---|---|---|---|")
    for lab, k, d, suf in (("P(primer cobro ≤ 44 d)", "p44", 1, " %"), ("P(ruina de la ruta a 12 meses)", "P_ruina", 1, " %"), ("Neto a 12 meses, mediana", "neto_med", 0, ""),
                           ("Neto a 12 meses, p10", "neto_p10", 0, ""), ("Neto a 12 meses, media", "neto_media", 0, "")):
        for rt, nm in (("P0", "plaza prop"), ("O1", "cuenta propia sola (O1)"), ("H3", "híbrido H3")):
            A(f"| {lab}, {nm} | " + " | ".join(two(rt, e, k, d, suf=suf) for e, _ in CASOS) + " |")
    A("")

    # ------------------------------------------------------------ tablas por caso
    A("## Las rutas, caso por caso (lectura principal)\n")
    A("Lectura principal: margen intradía $100 por MNQ, datos de mercado $12 por mes, retiros sin costo. «Cobro» es plata que llega al bolsillo: un retiro de $500 de la cuenta propia o un "
      "payout de la prop. «Ruina de la ruta»: no puede seguir con su propia plata (definición abajo). «Alguna parada»: la cuenta propia se detuvo por margen al menos una vez.\n")
    for e, en in CASOS:
        A(f"### {en}\n")
        A("| Ruta | Primer cobro ≤ 44 d | Día mediano del primer cobro | $1.000 cobrados ≤ 44 d | Día mediano de los $1.000 | Ruina de la ruta a 12 m | Alguna parada por margen | Neto 12 m (mediana) | Neto 12 m (p10) | Año en pérdida |")
        A("|---|---|---|---|---|---|---|---|---|---|")
        for rt in ORDEN:
            A(f"| {CORTO[rt]} | {pct(rt, e, 'p44')} | {two(rt, e, 'dias_med')} | {pct(rt, e, 'p44_1000')} | {two(rt, e, 'dias_med_1000')} | {pct(rt, e, 'P_ruina')} | "
              f"{pct(rt, e, 'P_parada') if rt != 'P0' else '—'} | {two(rt, e, 'neto_med')} | {two(rt, e, 'neto_p10')} | {pct(rt, e, 'P_anio_neg')} |")
        A("")
        A("| Ruta | Cobro ≤ 22 d | Cobro ≤ 66 d | Cobra en 12 m | Neto (media) | Neto (p90) | Pierde $500 o más | Paradas por año | Resto medio en la parada | Evals por año | Cuentas propias abiertas | Le gana a P0 | Pierde contra P0 | Diferencia mediana contra P0 |")
        A("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
        for rt in ORDEN:
            own = rt != "P0"
            A(f"| {CORTO[rt]} | {pct(rt, e, 'p22')} | {pct(rt, e, 'p66')} | {pct(rt, e, 'P_cobra_12m')} | {two(rt, e, 'neto_media')} | {two(rt, e, 'neto_p90')} | {pct(rt, e, 'P_mitad')} | "
              f"{two(rt, e, 'paradas_anio', 1) if own else '—'} | {two(rt, e, 'resto_medio') if own else '—'} | {two(rt, e, 'evals_anio', 1)} | {two(rt, e, 'cuentas_propias', 1) if own else '—'} | "
              f"{pct(rt, e, 'P_gana') if own else '—'} | {pct(rt, e, 'P_pierde') if own else '—'} | {two(rt, e, 'dif_med') if own else '—'} |")
        A("")
    A("«Le gana a P0» y «pierde contra P0» comparan el neto a 12 meses camino por camino (lo que falta para 100 % son empates). El peor neto de un camino de O1 es "
      f"{_n(min(g('O1', e, p, 'neto_min') for e, _ in CASOS for p in ('T1', 'T2')))}: la cuenta puede quedar debiéndole al bróker.\n")

    # ------------------------------------------------------------ regla
    A("## La regla, punto por punto (lectura principal, −35 %)\n")
    A(f"Base P0: P(primer cobro ≤ 44 d) {pct('P0', 'menos_35', 'p44')}, neto mediano {two('P0', 'menos_35', 'neto_med')}, P(ruina) {pct('P0', 'menos_35', 'P_ruina')}.\n")
    A("| Candidato | P(ruina) −35 % | P(ruina) edge completo | Neto mediano −35 % | P(primer cobro ≤ 44 d) −35 % | Elegible T1 / T2 | «Cobra antes» T1 / T2 | «Deja más» T1 / T2 | Pasa T1 | Confirma T2 |")
    A("|---|---|---|---|---|---|---|---|---|---|")
    for c in CANDS:
        d = V["detalle"][c]
        A(f"| {CORTO[c]} | {pct(c, 'menos_35', 'P_ruina')} | {pct(c, 'completo', 'P_ruina')} | {two(c, 'menos_35', 'neto_med')} | {pct(c, 'menos_35', 'p44')} | {si(d['elegible_T1'])} / {si(d['elegible_T2'])} | "
          f"{si(d['vias_T1']['cobra_antes'])} / {si(d['vias_T2']['cobra_antes'])} | {si(d['vias_T1']['deja_mas'])} / {si(d['vias_T2']['deja_mas'])} | {si(d['pasa_T1'])} | {si(d['confirma_T2'])} |")
    A("")
    A(f"Elegido en T1: {V['elegido'] or 'ninguno'}" + (f" (pasan T1: {', '.join(V['pasan_T1'])})" if V.get("pasan_T1") else "") + f". Confirma en T2: {si(V['confirma'])}. Veredicto de la lectura principal: "
      f"**{V['veredicto']}**. La cuenta propia sola contra la plaza prop, con −35 %: O1 es {V['cuenta_propia_sola']['O1']['lectura']} (cobra antes, deja menos y quiebra más); O2 es "
      f"{V['cuenta_propia_sola']['O2']['lectura']}.\n")
    A("H1 cobra antes que nadie pero no es elegible por la ruina; H2 es elegible en T1 y no mejora por ninguna de las dos vías (su cuenta de $500 se detiene a los pocos días de cada "
      f"apertura: {two('H2', 'menos_35', 'paradas_anio', 1)} paradas por año con {two('H2', 'menos_35', 'cuentas_propias', 1)} cuentas abiertas).\n")

    # ------------------------------------------------------------ sensibilidad
    A("## Lecturas de sensibilidad (−35 %)\n")
    A("| Lectura | O1: P(ruina) | O1: P(primer cobro ≤ 44 d) | O1: neto mediano | P0: neto mediano | H3: neto mediano | H3: P(ruina) | P0: P(ruina) | Regla en esa lectura | H3 solo: pasa T1 y confirma T2 |")
    A("|---|---|---|---|---|---|---|---|---|---|")
    for k in READINGS:
        Rk = Lc[k]; v = Vs[k]
        A(f"| {READINGS[k]['nombre']} | {pct('O1', 'menos_35', 'P_ruina', Rk)} | {pct('O1', 'menos_35', 'p44', Rk)} | {two('O1', 'menos_35', 'neto_med', Rr=Rk)} | {two('P0', 'menos_35', 'neto_med', Rr=Rk)} | "
          f"{two('H3', 'menos_35', 'neto_med', Rr=Rk)} | {pct('H3', 'menos_35', 'P_ruina', Rk)} | {pct('P0', 'menos_35', 'P_ruina', Rk)} | {v['veredicto']}" + (f" (elige {v['elegido']})" if v["elegido"] else "") + f" | {si(h3_solo(v))} |")
    A("")
    lo = min(g("O1", "menos_35", p, "P_ruina", Lc[k]) for k in READINGS for p in ("T1", "T2")); hi = max(g("O1", "menos_35", p, "P_ruina", Lc[k]) for k in READINGS for p in ("T1", "T2"))
    A(f"La conclusión sobre la cuenta propia sola no depende de la lectura: con −35 % la ruina de O1 va de {_n(lo, 1)} % a {_n(hi, 1)} % en todas, siempre muy por encima del tope de "
      f"{_n(rule['ruina_35'])} %. La del híbrido sí depende: con el umbral estricto de $100 H3 no pasa T1 y en T2 deja menos que la plaza sola. La historia contigua "
      f"({g('P0', 'menos_35', 'T1', 'n', Lc['contiguo'])} y {g('P0', 'menos_35', 'T2', 'n', Lc['contiguo'])} ventanas, muy solapadas) no confirma a H3 porque en T2 ni la propia plaza prop cumple el "
      f"tope de ruina ({_n(g('P0', 'menos_35', 'T2', 'P_ruina', Lc['contiguo']), 1)} %). En la lectura con umbral estricto de $100 la regla elige a H1 en T1 porque su cuenta propia se detiene "
      f"casi enseguida, deja unos ${_n(1000 + g('O1', 'menos_35', 'T1', 'neto_med', Lc['estricto_100']))} en el bolsillo y la ruta sigue como una plaza prop con menos caja; no confirma.\n")

    EM = out["error_mc"]
    A("**Error de Monte Carlo de la comparación que decide** (mediana del neto de H3 dividida por la de P0, −35 %; la regla pide ≥ 1,10). Remuestreo de los mismos caminos de a pares; "
      "mide el ruido de simular 1.000 caminos, no la incertidumbre sobre el edge.\n")
    A("| Lectura | Razón T1 (intervalo de 90 %) | Remuestreos con razón ≥ 1,10, T1 | Razón T2 (intervalo de 90 %) | Remuestreos con razón ≥ 1,10, T2 | Remuestreos con razón ≥ 1,00, T2 |"); A("|---|---|---|---|---|---|")
    for k, v in EM.items():
        A(f"| {READINGS[k]['nombre']} | " + " | ".join(f"{_n(v[p]['razon'], 2)} ({_n(v[p]['razon_p5'], 2)} a {_n(v[p]['razon_p95'], 2)}) | {_n(v[p]['P_razon_110'])} %" for p in ("T1", "T2")) + f" | {_n(v['T2']['P_razon_100'])} % |")
    A("")
    A(f"En la lectura principal el error estándar de la mediana de H3 es ${_n(EM['principal']['T1']['ee_mediana_H3'])} / ${_n(EM['principal']['T2']['ee_mediana_H3'])} y el de la diferencia de "
      f"medianas ${_n(EM['principal']['T1']['ee_dif'])} / ${_n(EM['principal']['T2']['ee_dif'])}. Donde la razón de T2 queda cerca de 1,10 (umbral estricto de $50, retiros con costo), que "
      "confirme o no es ruido de simulación; con el umbral estricto de $100 no lo es.\n")

    # ------------------------------------------------------------ paradas
    A("## Qué pasa en una parada (O1, lectura principal, primera parada de cada camino)\n")
    A("| Caso | Caminos con parada | Día mediano | Patrimonio al abrir ese día (mediana) | Patrimonio en la parada (mediana / p10 / mínimo) | Paradas con 1 / 2 / 3 / 4 o más contratos | Coinciden con una entrada nueva | Cierre del minuto − peor punto (media) | Cierre del día − peor punto (media / mediana) |")
    A("|---|---|---|---|---|---|---|---|---|")
    for e, en in CASOS:
        for per in ("T1", "T2"):
            p = PD[f"{e} | {per}"]
            if not p.get("paradas"): continue
            cs = {int(a): b for a, b in p["contratos"].items()}; c4 = sum(b for a, b in cs.items() if a >= 4)
            A(f"| {en}, {per} | {_n(100 * p['paradas'] / p['caminos'], 1)} % | {_n(p['dia_med'])} | {_n(p['patrimonio_al_abrir_med'])} | {_n(p['patrimonio_parada_med'])} / {_n(p['patrimonio_parada_p10'])} / {_n(p['patrimonio_parada_min'])} | "
              f"{_n(cs.get(1, 0))} / {_n(cs.get(2, 0))} / {_n(cs.get(3, 0))} / {_n(c4)} % | {_n(p['P_entrada_sin_margen'], 1)} % | {_n(p['cierre_minuto_menos_peor_media'])} | {_n(p['cierre_dia_menos_peor_media'])} / {_n(p['cierre_dia_menos_peor_med'])} |")
    A("")
    pe = [PD[f"{e} | {p}"]["P_entrada_sin_margen"] for e, _ in CASOS for p in ("T1", "T2")]; cdm = [PD[f"{e} | {p}"]["cierre_dia_menos_peor_media"] for e, _ in CASOS for p in ("T1", "T2")]
    cmm = [PD[f"{e} | {p}"]["cierre_minuto_menos_peor_media"] for e, _ in CASOS for p in ("T1", "T2")]
    pa = [PD[f"{e} | {p}"]["patrimonio_al_abrir_med"] for e, _ in CASOS for p in ("T1", "T2")]; pp = [PD[f"{e} | {p}"]["patrimonio_parada_med"] for e, _ in CASOS for p in ("T1", "T2")]
    A(f"La cuenta llega al día de la parada ya con cerca de la mitad del capital perdido (mediana ${_n(min(pa))}-{_n(max(pa))}) y se detiene con ${_n(min(pp))}-{_n(max(pp))}. Entre el "
      f"{_n(min(pe))} % y el {_n(max(pe))} % de las paradas coinciden con una "
      "entrada nueva que, con los contratos del minuto anterior, no habría disparado el chequeo: ahí un bróker real rechazaría la orden en lugar de liquidar, y la cuenta seguiría viva con "
      f"poco margen. El modelo la detiene igual. Valuar al peor precio del minuto cuesta ${_n(min(cmm))}-{_n(max(cmm))} por parada contra el cierre de ese minuto; contra el cierre del día, la "
      f"parada deja ${_n(min(cdm))}-{_n(max(cdm))} en promedio sobre la mesa (los trades que se cortan en su peor momento suelen recuperar). El plan decía que el error por tratar una orden "
      "rechazada como liquidación era de «pocas decenas de dólares por parada»: está subestimado. La cota de abajo acota cuánto importa.\n")

    # ------------------------------------------------------------ fuera de registro
    A("## Fuera del pre-registro (descriptivo, no entra en la regla)\n")
    A("Calculado después de ver los resultados, para no afirmar sin experimento que el problema es el capital y no la regla de margen. No se usa para elegir nada.\n")
    Ck = X["cota_sin_margen"]
    A("**Cota favorable: sin ninguna regla de margen.** La cuenta solo se detiene cuando el patrimonio en el peor punto del minuto es negativo. Ningún bróker es más permisivo que esto.\n")
    A("| Ruta | Ruina: edge completo | Ruina: −35 % | Ruina: cero | Neto mediano: edge completo | Neto mediano: −35 % | Neto mediano: cero | Primer cobro ≤ 44 d: −35 % |"); A("|---|---|---|---|---|---|---|---|")
    for rt in ORDEN:
        A(f"| {CORTO[rt]} | {pct(rt, 'completo', 'P_ruina', Ck)} | {pct(rt, 'menos_35', 'P_ruina', Ck)} | {pct(rt, 'cero', 'P_ruina', Ck)} | {two(rt, 'completo', 'neto_med', Rr=Ck)} | {two(rt, 'menos_35', 'neto_med', Rr=Ck)} | "
          f"{two(rt, 'cero', 'neto_med', Rr=Ck)} | {pct(rt, 'menos_35', 'p44', Ck)} |")
    A("")
    A(f"Aun así, con −35 % O1 quiebra el {pct('O1', 'menos_35', 'P_ruina', Ck)} y con el edge completo el {pct('O1', 'completo', 'P_ruina', Ck)}: el problema es que $1.000 no aguantan la "
      f"varianza de 5 trades por día a 1 MNQ (desvío diario de ${_n(mz['plano']['desvio_dia_T1'])} / ${_n(mz['plano']['desvio_dia_T2'])}, drawdown máximo de la historia "
      f"${_n(mz['plano']['drawdown_max_T1'])} / ${_n(mz['plano']['drawdown_max_T2'])}), no la regla de margen. El híbrido sí depende de ella: con −35 % el neto mediano de H3 va de "
      f"{two('H3', 'menos_35', 'neto_med', Rr=Lc['estricto_100'])} con el umbral estricto de $100 a {two('H3', 'menos_35', 'neto_med', Rr=Ck)} sin margen, contra {two('P0', 'menos_35', 'neto_med')} "
      "de la plaza sola. La regla de margen del bróker decide si H3 deja más o menos que la plaza sola.\n")
    Kp = X["capital"]
    A("**Cuenta propia sola con más capital** (misma lectura principal; base = capital inicial, retira cada $500 de ganancia; ruina = se detuvo y el bolsillo no alcanza para volver a fondearla "
      "con el mismo capital; el neto es en dólares, no en porcentaje del capital). No es la pregunta del experimento (la caja es $1.000) ni se compara contra lo que haría esa misma plata en "
      "plazas prop.\n")
    A("| Capital inicial | Ruina: edge completo | Ruina: −35 % | Ruina: cero | Alguna parada: −35 % | Neto mediano: edge completo | Neto mediano: −35 % | Neto mediano: cero | Neto p10: −35 % |"); A("|---|---|---|---|---|---|---|---|---|")
    okk = None
    for k in CAPITALES:
        rt = f"K{k}"
        A(f"| ${_n(k)} | {pct(rt, 'completo', 'P_ruina', Kp)} | {pct(rt, 'menos_35', 'P_ruina', Kp)} | {pct(rt, 'cero', 'P_ruina', Kp)} | {pct(rt, 'menos_35', 'P_parada', Kp)} | {two(rt, 'completo', 'neto_med', Rr=Kp)} | "
          f"{two(rt, 'menos_35', 'neto_med', Rr=Kp)} | {two(rt, 'cero', 'neto_med', Rr=Kp)} | {two(rt, 'menos_35', 'neto_p10', Rr=Kp)} |")
        if okk is None and all(g(rt, "menos_35", p, "P_ruina", Kp) <= rule["ruina_35"] and g(rt, "completo", p, "P_ruina", Kp) <= rule["ruina_completo"] for p in ("T1", "T2")): okk = k
    A("")
    A((f"El primer capital de la lista que cumple los topes de ruina de la regla en los dos períodos (≤ {_n(rule['ruina_35'])} % con −35 % y ≤ {_n(rule['ruina_completo'])} % con el edge completo) es "
       f"${_n(okk)}." if okk else "Ningún capital de la lista cumple los topes de ruina de la regla en los dos períodos.")
      + " Es una lista de seis valores, no una búsqueda: no dice cuál es el mínimo. La historia del repo estimaba $15-20k por contrato base para el tamaño codificado.\n")
    A("**Contexto, no recalculado acá:** el experimento 14 probó usar los cobros para abrir una segunda plaza prop con el mismo disparador que H3 (caja ≥ $2.000; política «hasta 2 plazas, "
      "adicionales Lucid Flex 25K, abrir con 1.000 por plaza»). Cifras publicadas con −35 %: neto mediano 7.206 / 4.856, sin caja 7,1 / 16,7 %, año en pérdida 10,6 / 22,9 %; edge completo "
      f"15.175 / 11.509; edge cero −979 / −979 con 68,2 / 77,2 % sin caja. H3 da {two('H3', 'menos_35', 'neto_med')} con ruina {pct('H3', 'menos_35', 'P_ruina')} y año en pérdida "
      f"{pct('H3', 'menos_35', 'P_anio_neg')}. Son del mismo orden; ese experimento no confirmó su política elegida y esta comparación no estaba pre-registrada.\n")

    # ------------------------------------------------------------ definiciones
    A("## Definiciones del plan (resumen)\n")
    fch = lambda x: f"{str(x)[:4]}-{str(x)[4:6]}-{str(x)[6:]}"
    A(f"- **Tamaño:** 1 MNQ en cada entrada de cada módulo (pesos en 1; el código lo llama `noBoost`). {_n(es['trades'])} trades en {_n(es['dias'])} días ({fch(es['desde'])} a {fch(es['hasta'])}), "
      f"{_n(mz['plano']['contratos_entrada_dia'], 2)} por día; como máximo {mz['plano']['max_abiertos']} MNQ abiertos a la vez. Resultado diario de esa mezcla antes de recortes: media "
      f"${_n(mz['plano']['media_dia_T1'], 1)} / ${_n(mz['plano']['media_dia_T2'], 1)}, desvío ${_n(mz['plano']['desvio_dia_T1'])} / ${_n(mz['plano']['desvio_dia_T2'])}; peor día "
      f"−${_n(-mz['plano']['peor_dia'])}, peor punto intradía −${_n(-mz['plano']['peor_minuto_intradia'])}.")
    A("- **Costos por trade:** los de los caminos de campaña, iguales para las dos rutas: $1,90 ida y vuelta por contrato + 1 tick por lado + el tick extra por lado de la campaña. La comisión "
      "real de un micro en el bróker consultado ($1,88 ida y vuelta en el plan gratuito) no es más baja. Lectura B: sin el tick extra, las dos rutas.")
    A("- **Costos fijos:** $12 por mes de datos de mercado (paquete CME nivel 1, no profesional), cobrados el día que se abre la cuenta y cada 21 días hábiles. Sensibilidad: $0 y $50. Retiros "
      "y depósitos sin costo; sensibilidad: $30 por retiro y $40 por depósito.")
    A("- **Margen:** $100 intradía por MNQ (tabla del bróker al 2026-08-31; otro bróker minorista publica lo mismo). Segunda lectura: $50. El set está plano a las 15:55 ET: nunca usa el "
      "margen de mantenimiento ($4.225).")
    A("- **Ruina de la cuenta (parada por margen):** en cada minuto con contratos abiertos, si el patrimonio en el peor punto del minuto es menor que margen × contratos abiertos + $50, la cuenta "
      "se detiene: se cierra todo a ese peor precio, se cobran $25 de liquidación y el resto va al bolsillo (puede ser negativo). Lectura estricta: el umbral es margen × 7 + $50 siempre.")
    A("- **Retiro:** al cierre de cada día, mientras el patrimonio sea ≥ base + $500 se retiran $500. Base $1.000 (O1): la cuenta conserva siempre el capital inicial. Si la cuenta se detiene y "
      "el bolsillo llega a $1.000, se vuelve a abrir con $1.000 al día siguiente.")
    A("- **Ruina de la ruta** (la de la regla): cuenta propia sola, la cuenta se detuvo y el bolsillo no llega a $1.000; plaza prop, la caja no alcanza para la eval que toca; híbridos, no hay "
      "cuenta propia viva ni eval o fondeada activa y el bolsillo no alcanza para una eval.")
    A("- **Neto a 12 meses:** bolsillo + patrimonio de la cuenta propia al día 252 − 1.000. El saldo de una fondeada no cuenta, como en el experimento 12.")
    A("- **Regla:** elegible (ruina ≤ 25 % con −35 % y ≤ 10 % con edge completo; mediana del neto > 0 con −35 %); mejora a P0 en T1 por «cobra antes» (más de 2 puntos de P(primer cobro ≤ 44 d) "
      "sin bajar la mediana del neto más de 10 %) o por «deja más» (mediana ≥ +10 %, sin perder más de 2 puntos de cobro ni sumar más de 2 de ruina); se elige el de mayor P(primer cobro ≤ 44 d) "
      "y confirma en T2 por la misma vía; un cambio que no se sostiene en una lectura adversa queda condicional.\n")

    # ------------------------------------------------------------ controles
    A("## Controles\n")
    A(f"- **Experimento 12 reproducido:** {c12['cifras']} cifras publicadas de la plaza elegida (6 celdas × 11 métricas), {c12['diferencias']} diferencias. P(primer cobro ≤ 44 d) con −35 %: "
      f"{_n(c12['p44_menos_35'][0], 1)} % / {_n(c12['p44_menos_35'][1], 1)} % (publicado: 45,9 % / 44,7 %).")
    A(f"- **Autotest (`--selftest`, también corre antes de cada corrida): {st['total']} diferencias.** A) {_n(st['A_casos'])} casos al azar, todas las rutas y lecturas, motor contra una referencia de "
      f"fuerza bruta escrita aparte que recorre minuto por minuto: {st['A_diferencias']} diferencias (en esos casos hubo {_n(st['A_ocurrencias']['paradas'])} paradas, "
      f"{_n(st['A_ocurrencias']['ruinas'])} ruinas, {_n(st['A_ocurrencias']['reaperturas'])} reaperturas, {_n(st['A_ocurrencias']['evals'])} evals y {_n(st['A_ocurrencias']['cobros'])} días con cobro). "
      f"B1) con la cuenta propia apagada, el motor contra `objective.run_seat` + la caja de `bankroll_seat` del experimento 12 en {_n(st['B1_caminos'])} caminos reales: {st['B1_diferencias']} "
      f"diferencias. B2) todas las rutas contra la referencia que recorre los 1.440 minutos de cada día, en {_n(st['B2_rutas_camino'])} rutas-camino reales y tres lecturas: {st['B2_diferencias']} "
      f"diferencias. C) la lista de trades reconstruida reproduce la mezcla de campaña en caché: diferencia máxima {f"{st['C_dif_mezcla']:.1e}".replace(".", ",")}.")
    A("- Lo que el autotest no prueba: que la regla de parada sea la del bróker (motor y referencia implementan el mismo texto del plan) ni la paridad con NinjaTrader.\n")

    # ------------------------------------------------------------ no modelado
    A("## Lo que no se modeló y las dudas\n")
    A("- **El bróker.** Margen, costos y cargos salen de páginas públicas, no de una cuenta abierta. El bróker puede subir el margen sin aviso y lo lleva a 4× para entradas nuevas desde 15 "
      "minutos antes de noticias clave (el set entra en día de CPI). Solo lo acota la lectura estricta, y en esa lectura el híbrido no se sostiene.")
    A("- **Orden rechazada contra liquidación.** El modelo detiene la cuenta en los dos casos y nunca saltea un trade. Es duro con la cuenta propia (tabla de paradas); la cota sin margen "
      "muestra que no cambia la conclusión sobre la cuenta sola, pero el neto del híbrido sí se mueve con la regla de margen.")
    A("- **Precio de la liquidación:** el peor del minuto, con todas las posiciones valuadas en su peor precio del mismo minuto. Es conservador.")
    A("- **El «cobro» no es lo mismo en las dos rutas.** Un payout de la prop llega con $89 en riesgo; un retiro de $500 de la cuenta propia deja $1.000 expuestos. Comparar P(primer cobro) "
      "favorece a la cuenta propia; por eso la regla también mira ruina y neto.")
    A("- **Retiro el mismo día.** El retiro se acredita al cierre del día en que se cumple la condición; una transferencia real tarda días. Con el primer retiro en el día 4 mediano, no cambia "
      "la lectura de 44 días.")
    A("- **El tamaño plano no existe hoy en `NQMaster.cs`** fuera del modo prop: `Contracts = 1` manda 4 MNQ en MOM1030 y CPI09 y 2 en las confluencias. H3 pide además dos cuentas operando a "
      "la vez con tamaños distintos. Nada de eso está hecho ni probado.")
    A("- **La base es la plaza del experimento 12** ($89, consistencia 50 %). Lucid cambió precio y reglas (experimento 18: 2 a 4 puntos menos de cobro en 44 días y $400-500 menos de neto "
      "mediano con −35 %). No alcanza para acercar la cuenta propia sola; el híbrido habría que recalcularlo con la base nueva.")
    A("- **Costos de la prop:** los caminos le cobran $1,90 por MNQ y la historia del repo anota $1,00 en Lucid: la prop queda apenas castigada.")
    A("- **El recorte de edge y el tick extra del día se cargan desde el primer minuto** (convención de `prop_wf.race`). Para el chequeo de margen es unas decenas de dólares en contra de la "
      "cuenta propia en los casos −35 % y cero.")
    A("- **Bootstrap en bloques de 21 días:** rompe la dependencia más larga. La historia contigua va en la tabla de sensibilidad; son pocas ventanas y se solapan.")
    A(f"- **{_n(NB)} caminos:** una probabilidad cerca de 45 % tiene ±1,6 puntos de error; las diferencias de la cuenta propia sola (decenas de puntos) no están en duda, las de 2 puntos sí. "
      "T2 no es fuera de muestra para el edge de la estrategia, solo para esta elección.")
    A("- **Fuera del modelo:** deslizamiento mayor que el de los caminos, cortes de conexión, errores de operación, cargo por inactividad, impuestos, cambio de moneda, VPS.")
    A("- **Paridad:** el set es el de investigación sobre NQ (94-98 % contra NinjaTrader).\n")

    A("## Desvíos respecto del plan\n")
    A("- El plan enumera «costo fijo, reapertura, eval» antes de abrir; el código reabre primero y cobra el costo fijo ese mismo día, que es lo que el plan define en «costos fijos». No hay "
      "diferencia de resultado.")
    A("- El control «con la prop apagada reproduce la cuenta propia sola» no es una función aparte: O1 y O2 se comparan contra la referencia de fuerza bruta en las partes A y B2 del autotest.")
    A("- Se agregaron la tabla de paradas y la sección «fuera del pre-registro». Ninguna entra en la regla.")
    A("- El plan subestimó el efecto de tratar una orden rechazada como liquidación (ver «Qué pasa en una parada»).\n")

    A("## Qué cambia\n")
    A("Nada en `NQMaster.cs`, el runbook ni `docs/ESTADO.md` en este experimento. Para decidir: (1) los primeros $1.000 van a la plaza prop; (2) una cuenta propia de $1.000 con este set "
      f"se queda sin plata en el {pct('O1', 'menos_35', 'P_ruina')} de los años en el caso de planificación (−35 %) y en el {pct('O1', 'completo', 'P_ruina')} con el edge completo: no es una "
      "alternativa; (3) usar cobros para abrir una cuenta propia (H3) queda como idea condicional: antes de "
      "considerarla hay que saber con el bróker elegido si el margen se exige por contrato abierto o por el máximo del set, cuánto cuestan depósitos y retiros, y recalcular con la plaza del "
      "experimento 18. No se afirma que no exista una forma mejor de usar capital propio: solo se midieron estos cinco candidatos con $1.000.")
    open(path, "w", encoding="utf-8").write("\n".join(L) + "\n")


if __name__ == "__main__":
    JS = os.path.join(HERE, "exp19_own_capital.json"); MD = os.path.join(HERE, "..", "..", "docs", "experimentos", "19_capital_propio.md")
    if "--selftest" in sys.argv: sys.exit(1 if selftest()["total"] else 0)
    if "--md" in sys.argv: out = json.load(open(JS))
    else:
        out = run(int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 1000)
        json.dump(out, open(JS, "w"), indent=1, ensure_ascii=False, default=float)
    write_md(out, MD)
    print(json.dumps(out.get("robustez", out["veredictos"]), ensure_ascii=False))
