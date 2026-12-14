"""exp20_50k.py (2026-12-12, experimento 20): las cuentas de 50K con las reglas de hoy (caja de $1.000).

Regla pre-registrada: docs/PLAN_2026-12-12_exp20.md (commit 37ca4c4, antes de calcular). Reglas y precios: propfirms_2026-12-12.md.
Motor: el del experimento 18, importado sin tocarlo (exp18_new_rules: fund18, seat18, tiers18, sim, paths_of, _ev, _gen; prop_wf.race)
y las métricas de exp12_fast_payout.stats. Mismos caminos y misma semilla: cada cifra queda pareada con las del 18.

Compiten (reglas en fuente primaria): Lucid Flex 50K sin límite diario, MFFU Rapid EOD 50K sin y con límite diario, FundedNext Flex 50K.
Condicionales (les falta una regla o un precio): Lucid Flex 50K con límite diario y con el adicional de 50 %, MFFU Builder 50K,
FundedNext Rapid Pro 50K. Base: Lucid Flex 25K (c) $97, eval 1 contrato, corte 450 (preset Lucid25K de hoy).

Lo nuevo de este archivo (cada cosa con su control):
  flows20    precio según el orden de compra (FundedNext Flex: las dos primeras a $74,99)            -> control O
  per_path   día del primer cobro, neto y caja agotada por camino, para los intervalos pareados      -> control M
  eval_ref   referencia independiente de la eval con el objetivo que crece con el mejor día         -> control E
  ref_*      referencias independientes de la fondeada, día por día, con los parámetros por nombre  -> control F
  mc_pair / stability / per_config   ruido de Monte Carlo de la diferencia pareada y estabilidad de la regla por remuestreo de caminos
  write_md   arma el informe desde el JSON (no calcula nada)
Controles que comparan con lo publicado: R (la base = exp18_new_rules.json), K (tres 50K viejas = exp12_fast_payout.json),
A (seat18 + fund18 = objective.seat_flow), L (límite diario), T (topes por número de retiro).
Solo en --selftest: C (precios de compra de la FundedNext Flex contra una cuenta hecha a mano, revisión del 13-dic; no entra en el JSON).

Run (desde research/mine): python3 exp20_50k.py [--jobs 2]   -> exp20_50k.json + docs/experimentos/20_cuentas_50k.md
     python3 exp20_50k.py --selftest [--jobs 2] | --md
"""
import os, sys, json, time, copy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import exp18_new_rules as X
from exp18_new_rules import _ev, _gen, EDGE, RULE, MIX, B0, R, ok, confirms

BASE = "Lucid Flex 25K (c) $97 sin límite, 40 % | eval 1c | corte 450"
J18 = os.path.join(HERE, "exp18_new_rules.json"); J12 = os.path.join(HERE, "exp12_fast_payout.json")
JS = os.path.join(HERE, "exp20_50k.json"); MD = os.path.join(HERE, "..", "..", "docs", "experimentos", "20_cuentas_50k.md")
MAXJOBS = 2; TOL = 1e-9; TOLM = 1e-6; NBOOT = 5000; NSTAB = 2000; SEED_MC = 2020
NBA = 300; NE = 24; E_STEP = 36; NF = 150; F_STARTS = (0, 50, 150)
COMP = ("lucid50", "mffu50", "mffu50_dll", "fnflex50")
COND = ("c_lucid50_dll", "c_lucid50_50", "c_builder50", "c_fnrp50", "c_fnrp50_dll")
ADV = {"c_builder50": "c_builder50_adv", "c_fnrp50": "c_fnrp50_adv", "c_fnrp50_dll": "c_fnrp50_dll_adv"}
GN = {"lucid50": "Lucid Flex 50K sin límite diario, 40 %", "mffu50": "MFFU Rapid EOD 50K sin límite diario", "mffu50_dll": "MFFU Rapid EOD 50K con límite diario",
      "fnflex50": "FundedNext Flex 50K", "c_lucid50_dll": "Lucid Flex 50K con límite diario, 40 %", "c_lucid50_50": "Lucid Flex 50K sin límite, adicional de 50 %",
      "c_builder50": "MFFU Builder 50K", "c_fnrp50": "FundedNext Rapid Pro 50K sin límite diario", "c_fnrp50_dll": "FundedNext Rapid Pro 50K con límite diario",
      "c_builder50_adv": "MFFU Builder 50K (día que califica ≥ $250)", "c_fnrp50_adv": "FundedNext Rapid Pro 50K sin límite diario (eval con 40 %)",
      "c_fnrp50_dll_adv": "FundedNext Rapid Pro 50K con límite diario (eval con 40 %)", "s_fnflex50_blanda": "FundedNext Flex 50K (el piso no se traba al cobrar)"}
K12 = ("Lucid Flex 50K | eval 2c | fondeada 1c | retiro 2500", "MFFU Rapid 50K | eval 2c | fondeada 1c | retiro 2600",
       "FundedNext Flex 50K | eval 2c | fondeada 1c | retiro apenas se puede")
SIZES = ("1c", "2c", "3c")


# -------------------------------------------------------------------------------------------------------------- candidatos
def _one(p):
    return (float(p), float(p), float(p), 0.0)


def _c(id, grupo, plaza, ev, evk, fund, pf, capmix, prices, **kw):
    d = dict(id=id, grupo=grupo, plaza=plaza, ev=ev, evk=evk, fund=fund, pf=tuple(pf), capmix=capmix, prices=prices); d.update(kw); return d


def base():
    return [_c(BASE, "base", "Lucid Flex 25K (c) $97 sin límite, 40 %", _ev(1250, 1000, 0.4, 3, 450.0, 0.0), "1c",
               dict(kind="flex", Q=100.0, cap1=1000.0, npmax=5, D=1000.0, dll=0.0), (1, 500, 0, 1000, 0), (150, 4), dict(principal=_one(97.0), cupon=_one(round(0.7 * 97.0, 2))))]


def lucid50(dll, cons):
    """Lucid Flex 50K: objetivo 3.000, drawdown 2.000 al cierre (se traba en +100); fondeada 5 días >= $150, min(2.000, 50 %), mínimo $500, 5 retiros."""
    if cons >= 0.5: nom, fee, mind, Gs, grupo = "Lucid Flex 50K sin límite, 50 % (precio estimado $190)", 190.0, 2, (1350.0, 1125.0), "c_lucid50_50"
    elif dll <= 0: nom, fee, mind, Gs, grupo = "Lucid Flex 50K sin límite, 40 % ($177)", 177.0, 3, (1080.0, 900.0), "lucid50"
    else: nom, fee, mind, Gs, grupo = "Lucid Flex 50K con límite 1.200, 40 % ($127)", 127.0, 3, (1080.0, 900.0), "c_lucid50_dll"
    out = []
    for e in SIZES:
        for G in Gs:
            for Xp in (1000, 2500, 4000):
                out.append(_c(f"{nom} | eval {e} | corte {G:g} | pide con {Xp}", grupo, nom, _ev(3000, 2000, cons, mind, G, dll), e,
                              dict(kind="flex", Q=150.0, cap1=2000.0, npmax=5, D=2000.0, dll=float(dll)), (1, 1000, 0, Xp, 0), (300, 4),
                              dict(principal=_one(fee), cupon=_one(round(0.7 * fee, 2)))))
    return out


def mffu50(dll):
    """MFFU Rapid EOD 50K: objetivo 3.000, drawdown 2.000 al cierre, 30 %, 4 días; fondeada: se retira lo que pase de X cuando sobra >= 500."""
    sin = dll <= 0; nom = "MFFU Rapid EOD 50K sin límite ($275)" if sin else "MFFU Rapid EOD 50K con límite 1.000 ($200)"
    PR = dict(principal=_one(275.0), cupon=(137.5, 165.0, 165.0, 0.0)) if sin else dict(principal=_one(200.0), cupon=(100.0, 120.0, 120.0, 0.0)); out = []
    for e in SIZES:
        for G in (810.0, 675.0):
            for Xp in (2100, 2600, 4100):
                out.append(_c(f"{nom} | eval {e} | corte {G:g} | deja {Xp}", "mffu50" if sin else "mffu50_dll", nom, _ev(3000, 2000, 0.3, 4, G, dll), e,
                              dict(kind="mffu", npmax=0, D=2000.0, dll=float(dll)), (1, 1000, 0, Xp, 0), (300, 4), PR))
    return out


def fnflex50(lop):
    """FundedNext Flex 50K: objetivo 2.500, drawdown 1.500 al cierre (se traba en +100), 40 % del objetivo con objetivo que crece; fondeada 5 días
    >= $200 por ciclo, ganancia del ciclo >= $500, min(1.500, 50 %), mínimo $250, 95 %, termina en el quinto retiro. lop = 1: el piso se traba al cobrar."""
    dura = lop > 0; nom = "FundedNext Flex 50K ($74,99)" + ("" if dura else " [piso sin trabar al cobrar]"); out = []
    FF = _gen(D=1500.0, lock=100.0, lock_on_pay=float(lop), B=0.0, cap1=1500.0, cap2=1500.0, n1=1, frac=0.5, minreq=250.0, minprof=500.0, pc=0.0, nq=5.0, qthr=200.0,
              md=0.0, npmax=5, split=0.95, dll=0.0)
    PR = dict(principal=(74.99, 84.99, 82.99, 0.0), adversa=_one(141.99))
    for e in SIZES:
        for G in (900.0, 750.0):
            for Xp, pol in ((0, "pide apenas puede"), (750, "pide con 750"), (1500, "pide con el tope")):
                out.append(_c(f"{nom} | eval {e} | corte {G:g} | {pol}", "fnflex50" if dura else "s_fnflex50_blanda", nom, _ev(2500, 1500, 0.4, 1, G, 0.0), e, FF,
                              (1, 750, 0, Xp, 0), (300, 4), PR, orden=dict(principal=(2, 74.99))))
    return out


def builder50(qthr):
    """MFFU Builder 50K: objetivo 3.000, sin consistencia, 1 día, límite diario 1.000; fondeada colchón 2.100, ciclo >= 500, 2 días que califican,
    mejor día <= 50 %, retiro 500-2.000, 80 %, 5 retiros."""
    adv = qthr > 150; nom = "MFFU Builder 50K ($153)" + (" [día que califica ≥ $250]" if adv else ""); out = []
    BU = _gen(D=2000.0, B=2100.0, cap1=2000.0, cap2=2000.0, minreq=500.0, minprof=500.0, pc=0.5, nq=2.0, qthr=float(qthr), npmax=5, split=0.8, dll=1000.0)
    for e in SIZES:
        for Xp in (0, 2000):
            for Gf in (0, 500):
                out.append(_c(f"{nom} | eval {e} | fondeada pide {'apenas puede' if Xp == 0 else 'con el tope'}, corte {Gf}", "c_builder50_adv" if adv else "c_builder50", nom,
                              _ev(3000, 2000, 0.0, 1, 0.0, 1000.0), e, BU, (1, 1000, Gf, Xp, 0), (300, 4), dict(principal=_one(153.0), cupon=(76.5, 91.8, 91.8, 0.0))))
    return out


def fnrp50(dll, adv):
    """FundedNext Rapid Pro 50K: objetivo 3.000, drawdown 2.000; fondeada ciclo >= 3 días, ganancia >= 500, mejor día <= 40 %, mínimo 250, topes 1.000 x3 / 1.250 x2,
    termina en el quinto retiro. adv: consistencia de 40 % en la eval (lo que dice el sitio web) con corte 1.080."""
    sin = dll <= 0; nom = "FundedNext Rapid Pro 50K " + ("sin límite ($149,99)" if sin else "con límite 1.000 ($109,99)") + (" [eval con consistencia 40 %]" if adv else ""); out = []
    FN = _gen(D=2000.0, cap1=1000.0, cap2=1250.0, n1=3, minreq=250.0, minprof=500.0, pc=0.4, md=3.0, npmax=5, dll=float(dll))
    PR = dict(principal=(149.99, 174.99, 172.99, 0.0), base_ayuda=_one(299.99)) if sin else dict(principal=(109.99, 134.99, 134.99, 0.0))
    ev = _ev(3000, 2000, 0.4, 1, 1080.0, dll) if adv else _ev(3000, 2000, 0.0, 1, 0.0, dll)
    for e in SIZES:
        for Xp in (0, 1000):
            for Gf in (0, 250, 500):
                out.append(_c(f"{nom} | eval {e} | fondeada pide {'apenas puede' if Xp == 0 else 'con el tope'}, corte {Gf}", ("c_fnrp50" if sin else "c_fnrp50_dll") + ("_adv" if adv else ""), nom,
                              ev, e, FN, (1, 1000, Gf, Xp, 0), (300, 4), PR))
    return out


def k12():
    """Tres 50K del experimento 12 con las reglas y los precios de octubre: tienen que reproducir exp12_fast_payout.json."""
    FF = _gen(D=1500.0, lock=100.0, lock_on_pay=1.0, B=0.0, cap1=1500.0, cap2=1500.0, frac=0.5, minreq=250.0, minprof=1.0, pc=0.0, nq=5.0, qthr=200.0, md=0.0, npmax=0, split=0.8, dll=0.0)
    return [_c(K12[0], "k12", "exp12", _ev(3000, 2000, 0.5, 1, 1350.0, 0.0), "2c", dict(kind="flex", Q=150.0, cap1=2000.0, npmax=5, D=2000.0, dll=0.0), (1, 1000, 0, 2500, 0), (300, 4), dict(principal=_one(146.0))),
            _c(K12[1], "k12", "exp12", _ev(3000, 2000, 0.3, 4, 800.0, 0.0), "2c", dict(kind="mffu", npmax=0, D=2000.0, dll=0.0), (1, 2000, 0, 2600, 0), (300, 4), dict(principal=_one(157.0))),
            _c(K12[2], "k12", "exp12", _ev(2500, 1500, 0.4, 1, 0.9 * 0.4 * 2500, 0.0), "2c", FF, (1, 0, 0, 0, 0), (300, 4), dict(principal=_one(71.0)))]


def candidates():
    C = (base() + lucid50(0.0, 0.4) + mffu50(0.0) + mffu50(1000.0) + fnflex50(1.0) + lucid50(1200.0, 0.4) + lucid50(0.0, 0.5) + builder50(150.0) + builder50(250.0)
         + fnrp50(0.0, False) + fnrp50(0.0, True) + fnrp50(1000.0, False) + fnrp50(1000.0, True) + fnflex50(0.0) + k12())
    assert len({c["id"] for c in C}) == len(C)
    return C


# -------------------------------------------------------------------------------------------------------- piezas nuevas
def flows20(pay, cnt, price, orden=None):
    """Flujo diario = cobros - compras. price = (primera, nueva después de una fondeada, reset después de quebrar la eval, -).
    orden = (n, p): las n primeras compras del camino cuestan p, sean del tipo que sean (hay a lo sumo una compra por día)."""
    cost = price[0] * cnt[:, 0] + price[1] * cnt[:, 1] + price[2] * cnt[:, 2]
    if orden:
        buy = cnt[:, :3].sum(axis=1); k = np.cumsum(buy, axis=1)
        cost = np.where((buy > 0) & (k <= orden[0]), orden[1] * buy, cost)
    return pay - cost


def hand_prices():
    """Control C (solo en --selftest; revisión del 13-dic): una compra de cada tipo, con los precios cargados en fnflex50, contra la cuenta a mano.
    Primera, reset, reset y nueva después de una fondeada: 74,99 + 74,99 (las dos primeras, cupón) + 82,99 + 84,99 = 317,96; al precio de lista
    4 × 141,99 = 567,96. Cubre los parámetros de compra, que los controles R, K y O no fijan contra un número escrito fuera del código."""
    c = [x for x in fnflex50(1.0) if x["evk"] == "1c" and x["id"].endswith("pide apenas puede")][0]
    cnt = np.zeros((1, 4, 30)); cnt[0, 0, 0] = 1; cnt[0, 2, 5] = 1; cnt[0, 2, 10] = 1; cnt[0, 1, 20] = 1
    pay = np.zeros((1, 30))
    got = dict(principal=-flows20(pay, cnt, c["prices"]["principal"], c["orden"]["principal"]).sum(), adversa=-flows20(pay, cnt, c["prices"]["adversa"]).sum())
    want = dict(principal=317.96, adversa=567.96)
    return dict(got={k: round(float(v), 2) for k, v in got.items()}, want=want, ok=all(abs(got[k] - want[k]) < 1e-6 for k in want))


def flows_brute(pay, cnt, price, orden):
    """Lo mismo, recorriendo compra por compra (control O)."""
    out = pay.copy(); NB, H = pay.shape
    for b in range(NB):
        n = 0
        for d in range(H):
            for kind in (0, 1, 2):
                q = int(round(cnt[b, kind, d]))
                for _ in range(q):
                    n += 1; out[b, d] -= orden[1] if n <= orden[0] else price[kind]
    return out


def per_path(flows, B):
    """Por camino, con la caja limitada: día del primer cobro (inf si no cobra antes de quedarse sin caja), monto, neto, caja agotada y día
    en que termina. Misma definición que exp12_fast_payout.stats / bankroll_seat.with_bankroll, sin el bucle."""
    NB, H = flows.shape; bad = B + np.cumsum(flows, axis=1) < -1e-9
    ruin = bad.any(axis=1); lim = np.where(ruin, bad.argmax(axis=1), H); live = np.arange(H)[None, :] < lim[:, None]
    net = np.where(live, flows, 0.0).sum(axis=1); pos = (flows > 0) & live; has = pos.any(axis=1); j = pos.argmax(axis=1)
    return np.where(has, j + 1.0, np.inf), np.where(has, flows[np.arange(NB), j], np.nan), net, ruin, lim


def agg(first, amt, net, ruin, nev):
    paid = np.isfinite(first); r = {f"p{w}": 100 * float((first <= w).mean()) for w in (22, 44, 66)}
    r.update(P_cobra_12m=100 * float(paid.mean()), dias_med=float(np.median(first[paid])) if paid.any() else None,
             primer_cobro_med=float(np.nanmedian(amt)) if paid.any() else None, P_ruina=100 * float(ruin.mean()), neto_med=float(np.median(net)),
             neto_p10=float(np.percentile(net, 10)), neto_media=float(net.mean()), P_anio_neg=100 * float((net < 0).mean()), evals_anio=float(np.mean(nev)))
    return r


def dif(a, b):
    """Diferencia máxima entre dos diccionarios de métricas (None contra None = 0; clave ausente o None contra número = inf)."""
    m = 0.0
    for k in set(a) | set(b):
        x, y = a.get(k, "falta"), b.get(k, "falta")
        if x is None and y is None: continue
        if x is None or y is None or x == "falta" or y == "falta": return float("inf")
        m = max(m, abs(float(x) - float(y)))
    return m


def _first(mask):
    return int(np.argmax(mask)) if mask.any() else 10 ** 9


def eval_ref(LO, CL, Hh, idx, s, n, ev, k):
    """Referencia independiente de la eval, escrita desde el texto del plan (un día por vuelta, minutos vectorizados).
    Objetivo que crece: el objetivo del minuto es max(T, mejor día / consistencia), donde el mejor día incluye el que está en curso.
    Orden dentro del minuto: primero el quiebre (mínimo del minuto contra el piso), después la aprobación (cierre del minuto), después los
    cortes del día (límite diario blando y corte de ganancia). Mínimo de días: si aprueba antes, espera sin operar.
    Devuelve (resultado, día, hubo algún minuto con total >= T que no aprobó por el objetivo crecido)."""
    T = ev["T"]; D = ev["D"]; cons = ev["cons"]; mind = ev["mind"]; G = ev["G"]; L = ev["dll"]; lock = ev["lock"]
    saldo = 0.0; pico = 0.0; mejor = -np.inf; crecio = False
    for d in range(s, n):
        t = idx[d]; piso = lock if pico >= D + lock else pico - D
        lo = k * (LO[t] - Hh[t]); c = k * (CL[t] - Hh[t]); tot = saldo + c
        objetivo = np.maximum(T, np.maximum(mejor, c) / cons) if cons > 0 else np.full(len(c), T)
        corta = np.zeros(len(c), bool)
        if L > 0: corta |= c <= -L
        if G > 0: corta |= c >= G
        jq = _first(saldo + lo <= piso); ja = _first(tot >= objetivo); jc = _first(corta); j = min(jq, ja, jc)
        if cons > 0:
            hasta = len(c) if j >= len(c) else j + 1
            crecio = crecio or bool(((tot[:hasta] >= T) & (tot[:hasta] < objetivo[:hasta])).any())
        if jq == j and j < len(c): return -1, d, crecio
        if ja == j and j < len(c): return 1, max(d, s + mind - 1), crecio
        fin = c[jc] if j < len(c) else c[-1]
        saldo += fin; mejor = max(mejor, fin); pico = max(pico, saldo)
    return 0, n, crecio


def ref_flex(FL, FC, idx, s, n, *, D, dia_califica, tope, pide_con, colchon_tope, max_retiros):
    """Lucid Flex fondeada: piso = pico - D al cierre, trabado en +100 cuando el pico llega a D + 100 o al primer retiro. Tope de riesgo (fila 0) con el
    colchón debajo de colchon_tope. Retiro: 5 días >= dia_califica desde el último, saldo por encima del que dejó el último retiro y >= pide_con;
    monto = min(tope, 50 % del saldo), mínimo 500; cobra 90 %; termina en max_retiros. Devuelve ([(día, cobro)], día del quiebre o -1, última posición)."""
    saldo = 0.0; pico = 0.0; trabado = False; cal = 0; piso_ciclo = 0.0; ret = []
    for d in range(s, n):
        t = idx[d]; piso = 100.0 if (trabado or pico >= D + 100.0) else pico - D
        fila = 0 if saldo - piso < colchon_tope else 1
        if saldo + FL[fila, t] <= piso: return ret, d, d
        g = FC[fila, t]; saldo += g; pico = max(pico, saldo)
        if g >= dia_califica: cal += 1
        if cal >= 5 and saldo > piso_ciclo and saldo >= pide_con:
            monto = min(tope, 0.5 * saldo)
            if monto >= 500.0:
                saldo -= monto; ret.append((d, 0.9 * monto)); cal = 0; trabado = True; piso_ciclo = saldo
                if len(ret) >= max_retiros: return ret, -1, d
    return ret, -1, n


def ref_mffu(FL, FC, idx, s, n, *, D, deja, colchon_tope):
    """MFFU Rapid EOD fondeada: piso = pico - D al cierre, trabado en +100. Se retira todo lo que pase de `deja` cuando sobra 500 o más; 90 %; sin fin."""
    saldo = 0.0; pico = 0.0; ret = []
    for d in range(s, n):
        t = idx[d]; piso = 100.0 if pico >= D + 100.0 else pico - D
        fila = 0 if saldo - piso < colchon_tope else 1
        if saldo + FL[fila, t] <= piso: return ret, d, d
        saldo += FC[fila, t]; pico = max(pico, saldo)
        if saldo - deja >= 500.0:
            monto = saldo - deja; saldo -= monto; ret.append((d, 0.9 * monto))
    return ret, -1, n


def ref_gen(FL, FC, idx, s, n, *, D, traba_en, traba_al_cobrar, colchon, tope1, tope2, n1, fraccion, minimo, ganancia_ciclo, consistencia, dias_califican, dia_califica,
            dias_ciclo, max_retiros, reparto, colchon_tope, pide_con):
    """Fondeada genérica (FundedNext Flex y Rapid Pro, MFFU Builder). Por ciclo (desde el último retiro): días operados, días que califican, mejor día y
    ganancia. Monto disponible = min(tope del retiro que toca, saldo - colchón, fracción × saldo). Se pide si el monto llega a max(mínimo, min(pide_con, tope))
    y el ciclo cumple ganancia, consistencia, días que califican y días operados."""
    saldo = 0.0; pico = 0.0; trabado = False; base_ciclo = 0.0; mejor = -np.inf; dias = 0; cal = 0; ret = []
    for d in range(s, n):
        t = idx[d]; piso = traba_en if (trabado or pico >= D + traba_en) else pico - D
        fila = 0 if saldo - piso < colchon_tope else 1
        if saldo + FL[fila, t] <= piso: return ret, d, d
        g = FC[fila, t]; saldo += g; dias += 1; pico = max(pico, saldo); mejor = max(mejor, g)
        if dia_califica > 0 and g >= dia_califica: cal += 1
        gan = saldo - base_ciclo; tope = tope1 if len(ret) < n1 else tope2
        monto = min(tope, saldo - colchon, fraccion * saldo)
        if (monto >= max(minimo, min(pide_con, tope)) and gan >= ganancia_ciclo and (consistencia <= 0 or mejor <= consistencia * gan)
                and cal >= dias_califican and dias >= dias_ciclo):
            saldo -= monto; ret.append((d, reparto * monto)); base_ciclo = saldo; mejor = -np.inf; dias = 0; cal = 0
            if traba_al_cobrar: trabado = True
            if max_retiros > 0 and len(ret) >= max_retiros: return ret, -1, d
    return ret, -1, n


def fund_ref(c, FL, FC, idx, s, n):
    """La referencia que corresponde a la cuenta, con los parámetros tomados por nombre de la ficha del candidato (no del vector fp)."""
    fd = c["fund"]; k, cc, G, Xp, L = c["pf"]
    if fd["kind"] == "flex": return ref_flex(FL, FC, idx, s, n, D=fd["D"], dia_califica=fd["Q"], tope=fd["cap1"], pide_con=Xp, colchon_tope=cc, max_retiros=fd["npmax"])
    if fd["kind"] == "mffu": return ref_mffu(FL, FC, idx, s, n, D=fd["D"], deja=Xp, colchon_tope=cc)
    return ref_gen(FL, FC, idx, s, n, D=fd["D"], traba_en=fd["lock"], traba_al_cobrar=fd["lock_on_pay"] > 0, colchon=fd["B"], tope1=fd["cap1"], tope2=fd["cap2"], n1=fd["n1"],
                   fraccion=fd["frac"], minimo=fd["minreq"], ganancia_ciclo=fd["minprof"], consistencia=fd["pc"], dias_califican=fd["nq"], dia_califica=fd["qthr"],
                   dias_ciclo=fd["md"], max_retiros=fd["npmax"], reparto=fd["split"], colchon_tope=cc, pide_con=Xp)


def breakeven(pay, cnt, hc):
    """Precio único más alto (en dólares enteros) con el que esta celda cumple su restricción: con -35 %, caja agotada <= 25 % y neto mediano > 0;
    con edge completo, caja agotada <= 10 %. 0 = no cumple ni a $1; 1000 = cumple aun a $1.000."""
    buys = cnt[:, :3].sum(axis=1)

    def good(p):
        _, _, net, ruin, _ = per_path(pay - p * buys, B0); pr = 100 * float(ruin.mean())
        return (pr <= RULE["ruina_35"] and float(np.median(net)) > 0) if hc == 0.35 else pr <= RULE["ruina_completo"]
    if not good(1): return 0
    lo, hi = 1, 1000
    if good(hi): return hi
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if good(mid): lo = mid
        else: hi = mid
    return lo


def max_window(cnt, lim, W=21):
    """Por camino: máximo de compras en W días hábiles seguidos, contando solo hasta que la caja se agota."""
    buy = cnt[:, :3].sum(axis=1) * (np.arange(cnt.shape[2])[None, :] < lim[:, None]); c = np.concatenate([np.zeros((len(buy), 1)), np.cumsum(buy, axis=1)], axis=1)
    return (c[:, W:] - c[:, :-W]).max(axis=1)


# -------------------------------------------------------------------------------------------------------------------- celdas
_S = None


def _setup():
    """exp18_new_rules.setup() una vez por proceso."""
    global _S
    if _S is None: _S = X.setup()
    return _S


def new_ctl():
    return dict(A=dict(comparaciones=0, max_dif=0.0), E=dict(evals=0, comparaciones=0, difs=0, aprobadas=0, quebradas=0, abiertas=0, con_objetivo_crecido=0),
                F=dict(fondeadas=0, comparaciones=0, difs=0, retiros=0, quiebres=0, max_dif_monto=0.0), O=dict(caminos=0, compras=0, max_dif=0.0),
                M=dict(comparaciones=0, max_dif=0.0), L=dict(evals_sin_limite=0, evals_L_distinto_de_0=0, pares=0, dias_iguales=0, difs_en_dias_sin_tocar=0, dias_que_tocan=0, dias_distintos_al_tocar=0),
                T=dict(retiros=0, violaciones=0))


def add_ctl(a, b):
    for k, v in b.items():
        for q, w in v.items(): a[k][q] = max(a[k][q], w) if q.startswith("max_") else a[k][q] + w
    return a


def cell(arg):
    """Un (edge, período): todas las configuraciones sobre los mismos caminos del experimento 18, con los controles de esa celda.
    mode 'run': resultados de todo. mode 'check': resultados solo de la base y de las tres 50K viejas (controles R y K); el resto, solo controles."""
    hc, per, NB, mode = arg
    E, O, P, days, M, FU, PER = _setup(); H = O.H; LO, CL, _ = M[MIX]; from prop_wf import race
    Hh = P.haircut(days, M[MIX][2], hc); paths = X.paths_of(P, PER[per], H, NB); C = candidates()
    out = {}; pp = {}; eq = {}; ex = {}; ctl = new_ctl(); seen_e = set(); seen_f = set(); seen_l = set()
    for c in C:
        # A: seat18 + fund18 (n1 = 1) contra objective.seat_flow, día por día
        pa = paths[:NBA]; payA, cntA, nevA, (ep, FL1, FC1, fp1) = X.sim(P, M, FU, hc, Hh, c, pa, H, n1=1)
        ref = np.zeros((len(pa), H)); mtm = np.zeros(H); evb = np.zeros((O.MAXEV, 5))
        for b, bi in enumerate(pa):
            mtm[:] = 0; O.seat_flow(LO, CL, Hh, ep, 100.0, FL1, FC1, fp1, bi, 0, H, ref[b], mtm, evb, 0.0)
        ctl["A"]["comparaciones"] += len(pa); ctl["A"]["max_dif"] = max(ctl["A"]["max_dif"], float(np.abs(payA - 100.0 * cntA[:, :3].sum(axis=1) - ref).max()))
        full = mode == "run" or c["grupo"] in ("base", "k12")
        if full: pay, cnt, nev, _ = X.sim(P, M, FU, hc, Hh, c, paths, H)
        else: pay, cnt, nev = payA, cntA, nevA
        r = {}; q = {}
        for rd, price in c["prices"].items():
            od = c.get("orden", {}).get(rd); fl = flows20(pay, cnt, price, od); st = E.stats(fl, nev, B0); first, amt, net, ruin, lim = per_path(fl, B0)
            ctl["M"]["comparaciones"] += 1; ctl["M"]["max_dif"] = max(ctl["M"]["max_dif"], dif(st, agg(first, amt, net, ruin, nev)))
            st["cuotas_anio"] = 0.0; r[rd] = st; q[rd] = (first.astype(np.float32), net, ruin)
            if od:                                             # O: precio por orden de compra, compra por compra
                nb = min(len(pay), 200); ctl["O"]["caminos"] += nb; ctl["O"]["compras"] += int(cnt[:nb, :3].sum())
                ctl["O"]["max_dif"] = max(ctl["O"]["max_dif"], float(np.abs(fl[:nb] - flows_brute(pay[:nb], cnt[:nb], price, od)).max()))
            if full and rd == "principal" and c["grupo"].startswith(("fnflex", "s_fnflex", "c_fnrp")):
                ex[c["id"]] = dict(P_mas_de_10_compras_en_21d=100 * float((max_window(cnt, lim) > 10).mean()), max_compras_en_21d=float(max_window(cnt, lim).max()))
        if full:
            out[c["id"]] = r; pp[c["id"]] = q
            if hc != 1.0 and c["grupo"] in COMP + COND + ("base",): eq[c["id"]] = breakeven(pay, cnt, hc)
        # E: la eval contra la referencia independiente (una vez por eval distinta)
        ke = (tuple(sorted(c["ev"].items())), c["evk"])
        if ke not in seen_e:
            seen_e.add(ke); ctl["E"]["evals"] += 1; k = float(X.EV[c["evk"]][1])
            for bi in paths[:NE]:
                for s in range(0, H, E_STEP):
                    a = race(LO, CL, Hh, bi, s, H, ep); b = eval_ref(LO, CL, Hh, bi, s, H, c["ev"], k)
                    ctl["E"]["comparaciones"] += 1; ctl["E"]["difs"] += int(a[0] != b[0] or a[1] != b[1])
                    ctl["E"]["aprobadas"] += int(b[0] == 1); ctl["E"]["quebradas"] += int(b[0] == -1); ctl["E"]["abiertas"] += int(b[0] == 0); ctl["E"]["con_objetivo_crecido"] += int(b[2])
        # F: la fondeada contra la referencia independiente (una vez por fondeada distinta), con los topes por número de retiro de la cuenta
        kf = (json.dumps(c["fund"], sort_keys=True), c["pf"], c["capmix"])
        if kf not in seen_f:
            seen_f.add(kf); ctl["F"]["fondeadas"] += 1; FL, FC, fp = X.tiers18(FU, hc, c); rec = np.zeros(5)
            for bi in paths[:NF]:
                for s in F_STARTS:
                    p = np.zeros(H); X.fund18(FL, FC, fp, bi, s, H, rec, p); ret, quiebre, ult = fund_ref(c, FL, FC, bi, s, H)
                    pr = np.zeros(H)
                    for d, v in ret: pr[d] += v
                    md = float(np.abs(p - pr).max()); bad = md > TOL or int(rec[4]) != ult or (int(rec[2]) + s if rec[2] >= 0 else -1) != quiebre or int(rec[3]) != len(ret)
                    ctl["F"]["comparaciones"] += 1; ctl["F"]["difs"] += int(bad); ctl["F"]["retiros"] += len(ret); ctl["F"]["quiebres"] += int(quiebre >= 0)
                    ctl["F"]["max_dif_monto"] = max(ctl["F"]["max_dif_monto"], md)
            if c["fund"].get("n1", 1) > 1:                     # T: topes por número de retiro
                for bi in paths[:NF]:
                    p = np.zeros(H); X.fund18(FL, FC, fp, bi, 0, H, rec, p); am = p[p > 0] / c["fund"]["split"]; n1 = c["fund"]["n1"]
                    ctl["T"]["retiros"] += len(am); ctl["T"]["violaciones"] += int((am[:n1] > c["fund"]["cap1"] + 1e-9).sum() + (am[n1:] > c["fund"]["cap2"] + 1e-9).sum())
            dll = float(c["fund"].get("dll", 0.0))                # L: la fondeada con límite diario contra la misma sin él
            if dll > 0 and c["grupo"] not in ("c_builder50", "c_builder50_adv") and kf not in seen_l:
                seen_l.add(kf); c0 = copy.deepcopy(c); c0["fund"]["dll"] = 0.0; FL0, FC0, _ = X.tiers18(FU, hc, c0); calm = FL0 > -dll
                ctl["L"]["pares"] += 1; ctl["L"]["dias_iguales"] += int(calm.sum()); ctl["L"]["difs_en_dias_sin_tocar"] += int(((FL != FL0) | (FC != FC0))[calm].sum())
                ctl["L"]["dias_que_tocan"] += int((~calm).sum()); ctl["L"]["dias_distintos_al_tocar"] += int(((FL != FL0) | (FC != FC0))[~calm].sum())
        if c["ev"]["dll"] <= 0:
            ctl["L"]["evals_sin_limite"] += 1; ctl["L"]["evals_L_distinto_de_0"] += int(ep[5] != 0.0)
    return hc, per, out, pp, ctl, eq, ex


def compute(NB, jobs, mode):
    cells = [(hc, per, NB, mode) for hc in EDGE for per in ("T1", "T2")]; jobs = max(1, min(int(jobs), MAXJOBS))
    if jobs > 1:
        import multiprocessing as mp
        with mp.get_context("spawn").Pool(jobs) as pool: res = pool.map(cell, cells, chunksize=1)
    else: res = [cell(a) for a in cells]
    C = candidates(); ctl = new_ctl(); PP = {}; EQ = {}; EXT = {}
    cand = {c["id"]: dict(grupo=c["grupo"], plaza=c["plaza"], evk=c["evk"], pf=list(c["pf"]), capmix=list(c["capmix"]), ev=c["ev"], fund=c["fund"],
                          precios={k: list(v) for k, v in c["prices"].items()}, orden=c.get("orden"), r={}) for c in C}
    for hc, per, o, pp, cl, eq, ex in res:
        add_ctl(ctl, cl); key = f"{EDGE[hc]} | {per}"; PP[key] = pp
        for cid, r in o.items():
            for rd, v in r.items(): cand[cid]["r"].setdefault(rd, {})[key] = v
        for cid, v in eq.items(): EQ.setdefault(cid, {})[key] = v
        for cid, v in ex.items(): EXT.setdefault(cid, {})[key] = v
    return cand, ctl, PP, EQ, EXT


def controls(cand, ctl):
    """Cierra los controles: R y K comparan con los JSON publicados; el resto llega contado desde las celdas."""
    j18 = json.load(open(J18))["candidatos"][BASE]["r"]; j12 = json.load(open(J12))["candidatos"]
    Rr = dict(celdas=0, metricas=0, max_dif=0.0)
    for rd in ("principal", "cupon"):
        for key, ref in j18[rd].items():
            Rr["celdas"] += 1; Rr["metricas"] += len(ref); Rr["max_dif"] = max(Rr["max_dif"], dif(ref, cand[BASE]["r"][rd][key]))
    b35 = {per: cand[BASE]["r"]["principal"][f"menos_35 | {per}"] for per in ("T1", "T2")}
    Rr["base_menos_35"] = dict(p44=[b35["T1"]["p44"], b35["T2"]["p44"]], P_ruina=[b35["T1"]["P_ruina"], b35["T2"]["P_ruina"]], neto_med=[b35["T1"]["neto_med"], b35["T2"]["neto_med"]])
    Rr["publicado_menos_35"] = dict(p44=[42.3, 42.3], P_ruina=[10.2, 20.6], neto_med=[4336, 3288])
    Kr = dict(celdas=0, metricas=0, max_dif=0.0, por_cuenta={})
    for k in K12:
        m = 0.0
        for key, ref in j12[k]["r"].items():
            mine = {q: v for q, v in cand[k]["r"]["principal"][key].items() if q != "cuotas_anio"}
            Kr["celdas"] += 1; Kr["metricas"] += len(ref); m = max(m, dif(ref, mine))
        Kr["por_cuenta"][k] = m; Kr["max_dif"] = max(Kr["max_dif"], m)
    S = dict(ctl); S["R"] = dict(Rr, ok=bool(Rr["max_dif"] < TOL and Rr["celdas"] == 12)); S["K"] = dict(Kr, ok=bool(Kr["max_dif"] < TOL and Kr["celdas"] == 18))
    S["A"]["ok"] = bool(S["A"]["max_dif"] < TOL); S["E"]["ok"] = S["E"]["difs"] == 0 and S["E"]["comparaciones"] > 0; S["F"]["ok"] = S["F"]["difs"] == 0 and S["F"]["comparaciones"] > 0
    S["O"]["ok"] = bool(S["O"]["max_dif"] < TOL and S["O"]["compras"] > 0); S["M"]["ok"] = bool(S["M"]["max_dif"] < TOLM)
    S["L"]["ok"] = S["L"]["evals_L_distinto_de_0"] == 0 and S["L"]["difs_en_dias_sin_tocar"] == 0 and S["L"]["pares"] > 0; S["T"]["ok"] = S["T"]["violaciones"] == 0 and S["T"]["retiros"] > 0
    S["criticos_ok"] = all(S[k]["ok"] for k in "RKAEFOM"); S["todos_ok"] = all(S[k]["ok"] for k in "RKAEFOMLT")
    return S


# --------------------------------------------------------------------------------------------------------------- veredicto
def t10(x):
    return int(round(10 * x))


def apply_rule(C, comp, rdc, rdb):
    """Puntos 1 a 4 y 6 del plan. rdc(c): lectura de precio de la candidata; rdb: lectura de precio de la base."""
    b = C[BASE]; pri = lambda k, per="T1": R(C[k], "menos_35", per, rdc(C[k]))["p44"]; pb = {per: R(b, "menos_35", per, rdb)["p44"] for per in ("T1", "T2")}
    elig = [k for k in comp if ok(C[k], "T1", rdc(C[k]))]
    V = dict(candidatos=len(comp), elegibles_T1=len(elig), base_T1=pb["T1"], base_T2=pb["T2"], base_cumple_T1=ok(b, "T1", rdb), base_cumple_T2=ok(b, "T2", rdb), pasa_punto_4=False)
    V["elegibles_por_cuenta"] = {g: sum(C[k]["grupo"] == g for k in elig) for g in sorted({C[k]["grupo"] for k in comp})}
    best_any = {}
    for g in sorted({C[k]["grupo"] for k in comp}):
        ks = [k for k in comp if C[k]["grupo"] == g]; el = [k for k in ks if k in elig]
        best_any[g] = dict(mejor_elegible=sorted(el, key=lambda k: (-pri(k), k))[0] if el else None, mejor_sin_restricciones=sorted(ks, key=lambda k: (-pri(k), k))[0])
    V["por_cuenta"] = best_any
    if not elig:
        V.update(texto="sin cambio", motivo="ninguna configuración cumple las restricciones en T1"); return V
    rank = sorted(elig, key=lambda k: (-pri(k), k)); best = rank[0]
    V.update(mejor_T1=best, mejor_T1_primaria=pri(best), mejor_T1_primaria_T2=pri(best, "T2"), ranking_T1=[(k, round(pri(k), 1)) for k in rank[:12]])
    if t10(pri(best)) - t10(pb["T1"]) <= t10(RULE["empate_lucid"]):
        V.update(texto="sin cambio", motivo="la mejor de T1 no supera a la base por más de 2,0 puntos"); return V
    pick = best; luc = [k for k in rank if C[k]["grupo"] == "lucid50"]
    if C[best]["grupo"] != "lucid50" and luc and t10(pri(best)) - t10(pri(luc[0])) <= t10(RULE["empate_lucid"]) and t10(pri(luc[0])) - t10(pb["T1"]) > t10(RULE["empate_lucid"]): pick = luc[0]
    cf = confirms(C[pick], b, rdc(C[pick]), rdb)
    V.update(elegida=pick, primaria_T1=pri(pick), primaria_T2=pri(pick, "T2"), confirmacion_T2=cf)
    if not cf["confirma"]:
        V.update(texto="sin cambio", motivo="la elegida de T1 no confirma en T2"); return V
    V["pasa_punto_4"] = True; return V


def verdict(C):
    comp = [k for k, c in C.items() if c["grupo"] in COMP]; b = C[BASE]
    V = apply_rule(C, comp, lambda c: "principal", "principal"); V["base"] = BASE
    if V["pasa_punto_4"]:
        pick = V["elegida"]; rd = "adversa" if "adversa" in C[pick]["r"] else "principal"; rob = confirms(C[pick], b, rd, "cupon"); rob["lectura"] = rd; V["robustez_T2"] = rob
        if C[pick]["grupo"] == "fnflex50":
            V.update(texto="cambio condicional", motivo="confirma en T2; FundedNext tiene reglas sin verificar (noticias, hora de cierre, piso después de un retiro) y "
                     + ("se sostiene" if rob["confirma"] else "no se sostiene") + " con su precio sin promoción")
        elif rob["confirma"]: V.update(texto="cambio confirmado", motivo="confirma en T2 y se sostiene a su precio de lista contra la base con cupón")
        else: V.update(texto="cambio condicional al precio", motivo="confirma en T2 pero no se sostiene contra la base con cupón")
    # lectura con cupones (informativa): la misma regla con cada cuenta a su precio con cupón contra la base con cupón
    V["con_cupones"] = apply_rule(C, comp, lambda c: "cupon" if "cupon" in c["r"] else "principal", "cupon")
    # condicionales: la mejor elegible de T1 de cada cuenta y si pasaría la prueba del punto 4
    pri = lambda k, per="T1": R(C[k], "menos_35", per)["p44"]; cond = {}
    for g in COND + tuple(ADV.values()) + ("s_fnflex50_blanda",):
        ks = [k for k, c in C.items() if c["grupo"] == g]; el = [k for k in ks if ok(C[k], "T1")]
        d = dict(configuraciones=len(ks), elegibles_T1=len(el), mejor_sin_restricciones=sorted(ks, key=lambda k: (-pri(k), k))[0])
        if el:
            m = sorted(el, key=lambda k: (-pri(k), k))[0]; d.update(mejor_T1=m, primaria_T1=pri(m), supera_margen_T1=bool(t10(pri(m)) - t10(pri(BASE)) > 20), **confirms(C[m], b))
        cond[g] = d
    V["condicionales"] = cond
    # control de lectura: con edge cero nadie deja neto mediano positivo
    V["edge_cero_neto_positivo"] = [k for k, c in C.items() if c["grupo"] != "k12" and any(R(c, "cero", per)["neto_med"] > 0 for per in ("T1", "T2"))]
    # observación (después de ver los dos períodos): configuraciones que habrían pasado la prueba del punto 4 y además cumplen en T1 y superan el margen
    obs = []
    for k in comp:
        cf = confirms(C[k], b)
        if ok(C[k], "T1") and cf["confirma"] and t10(pri(k)) - t10(pri(BASE)) > 20: obs.append((k, round(pri(k), 1), round(pri(k, "T2"), 1), round(cf["neto"])))
    V["observacion_pasarian"] = sorted(obs, key=lambda x: -x[1])
    return V


# ------------------------------------------------------------------------------------------- ruido de Monte Carlo y estabilidad
def mc_pair(a, b, rng, lim=None):
    """Diferencia pareada candidata - base sobre los mismos caminos, con intervalo de 90 % por remuestreo de caminos. a, b = (primer cobro, neto, caja agotada).
    lim: tope de caja agotada de la regla para ese edge (se informa la fracción de remuestreos que queda dentro)."""
    NB = len(a[0]); ix = rng.integers(0, NB, (NBOOT, NB)); fa = a[0] <= 44; fb = b[0] <= 44
    d = 100 * (fa[ix].mean(axis=1) - fb[ix].mean(axis=1)); dr = 100 * (a[2][ix].mean(axis=1) - b[2][ix].mean(axis=1)); ra = 100 * a[2][ix].mean(axis=1)
    ma = np.median(a[1][ix], axis=1); mb = np.median(b[1][ix], axis=1); q = lambda v: [float(np.percentile(v, 5)), float(np.percentile(v, 95))]
    out = dict(d_p44=100 * float(fa.mean() - fb.mean()), d_p44_ic90=q(d), P_d_p44_mayor_0=float((d > 0).mean()), P_d_p44_mayor_2=float((d > 2.0).mean()),
               d_ruina=100 * float(a[2].mean() - b[2].mean()), d_ruina_ic90=q(dr), neto=float(np.median(a[1])), neto_ic90=q(ma), neto_base=float(np.median(b[1])), neto_base_ic90=q(mb),
               d_neto=float(np.median(a[1]) - np.median(b[1])), d_neto_ic90=q(ma - mb), P_neto_mayor_90_base=float((ma >= RULE["neto_T2_min"] * mb).mean()),
               discordantes=[int((fa & ~fb).sum()), int((~fa & fb).sum())], ruina=100 * float(a[2].mean()), ruina_ic90=q(ra))
    if float(np.median(b[1])) > 0 and (mb > 0).all(): out.update(cociente_neto=float(np.median(a[1]) / np.median(b[1])), cociente_neto_ic90=q(ma / mb))
    if lim is not None: out["P_ruina_dentro_del_tope"] = float((ra <= lim).mean())
    return out


def mc_all(C, V, PP):
    """Intervalos para la mejor de T1, la elegida y la mejor de cada cuenta (elegible si hay; si no, la de mayor primaria), contra la base.
    Al final, las configuraciones de la observación (las que habrían pasado la prueba del punto 4): se agregan al final para no mover los sorteos de las demás."""
    rng = np.random.default_rng(SEED_MC); keys = []
    for k in (V.get("mejor_T1"), V.get("elegida")):
        if k and k not in keys: keys.append(k)
    for g, d in V["por_cuenta"].items():
        for k in (d["mejor_elegible"], d["mejor_sin_restricciones"]):
            if k and k not in keys: keys.append(k)
    for g, d in V["condicionales"].items():
        k = d.get("mejor_T1") or d["mejor_sin_restricciones"]
        if k not in keys: keys.append(k)
    for x in V.get("observacion_pasarian", []):
        if x[0] not in keys: keys.append(x[0])
    out = {}
    for k in keys:
        out[k] = {}
        for e in ("menos_35", "completo"):
            for per in ("T1", "T2"):
                key = f"{e} | {per}"; out[k][key] = mc_pair(PP[key][k]["principal"], PP[key][BASE]["principal"], rng, RULE["ruina_35"] if e == "menos_35" else RULE["ruina_completo"])
    return out


def per_config(C, PP):
    """Lectura agregada después de ver los resultados (no decide): por configuración que compite, con qué frecuencia cumple las restricciones y supera el margen
    en remuestreos de los caminos de T1, y con qué frecuencia pasaría la prueba del punto 4 en remuestreos de los de T2. Los mismos remuestreos para todas."""
    rng = np.random.default_rng(SEED_MC + 2); comp = sorted(k for k, c in C.items() if c["grupo"] in COMP); out = {}
    NB = len(PP["menos_35 | T1"][BASE]["principal"][0]); ix = {per: rng.integers(0, NB, (NSTAB, NB)) for per in ("T1", "T2")}

    def bits(k, per):
        a = PP[f"menos_35 | {per}"][k]["principal"]; f = PP[f"completo | {per}"][k]["principal"]; i = ix[per]
        return 100 * (a[0] <= 44)[i].mean(axis=1), 100 * a[2][i].mean(axis=1), 100 * f[2][i].mean(axis=1), np.median(a[1][i], axis=1)
    B = {per: bits(BASE, per) for per in ("T1", "T2")}
    for k in comp:
        p1, r1, f1, n1 = bits(k, "T1"); p2, r2, f2, n2 = bits(k, "T2")
        el1 = (r1 <= RULE["ruina_35"]) & (f1 <= RULE["ruina_completo"]) & (n1 > 0); el2 = (r2 <= RULE["ruina_35"]) & (f2 <= RULE["ruina_completo"]) & (n2 > 0)
        out[k] = dict(P_cumple_T1=100 * float(el1.mean()), P_cumple_y_supera_margen_T1=100 * float((el1 & (p1 - B["T1"][0] > RULE["empate_lucid"] + 1e-9)).mean()),
                      P_cumple_T2=100 * float(el2.mean()), P_pasa_punto_4_T2=100 * float((el2 & (p2 > B["T2"][0]) & (n2 >= RULE["neto_T2_min"] * B["T2"][3])).mean()))
    return dict(remuestreos=NSTAB, por_config=out)


def stability(C, PP):
    """La regla completa (puntos 1 a 4 y 6) sobre remuestreos de los caminos de T1 y, aparte, de T2. Los caminos son los mismos para los tres edges,
    así que cada remuestreo toma los mismos caminos con -35 % y con edge completo."""
    rng = np.random.default_rng(SEED_MC + 1); comp = sorted(k for k, c in C.items() if c["grupo"] in COMP); ids = [BASE] + comp; grp = [C[k]["grupo"] for k in ids]
    mat = lambda e, per, f: np.array([f(PP[f"{e} | {per}"][k]["principal"]) for k in ids])
    F = {per: mat("menos_35", per, lambda q: q[0] <= 44) for per in ("T1", "T2")}; R35 = {per: mat("menos_35", per, lambda q: q[2]) for per in ("T1", "T2")}
    RF = {per: mat("completo", per, lambda q: q[2]) for per in ("T1", "T2")}; N = {per: mat("menos_35", per, lambda q: q[1]) for per in ("T1", "T2")}
    NB = F["T1"].shape[1]; res = dict(sin_elegibles=0, no_supera_el_margen=0, no_confirma_T2=0, pasa_el_punto_4=0); mejor = {}; eleg = {}; pasa = {}; luc = np.array([g == "lucid50" for g in grp])
    for _ in range(NSTAB):
        i1 = rng.integers(0, NB, NB); i2 = rng.integers(0, NB, NB)
        p = 100 * F["T1"][:, i1].mean(axis=1); el = (100 * R35["T1"][:, i1].mean(axis=1) <= RULE["ruina_35"]) & (100 * RF["T1"][:, i1].mean(axis=1) <= RULE["ruina_completo"]) & (np.median(N["T1"][:, i1], axis=1) > 0)
        el[0] = False
        if not el.any(): res["sin_elegibles"] += 1; continue
        best = int(np.argmax(np.where(el, p, -1.0))); mejor[grp[best]] = mejor.get(grp[best], 0) + 1
        if p[best] - p[0] <= RULE["empate_lucid"] + 1e-9: res["no_supera_el_margen"] += 1; continue
        pick = best
        if not luc[best] and (el & luc).any():
            l = int(np.argmax(np.where(el & luc, p, -1.0)))
            if p[best] - p[l] <= RULE["empate_lucid"] + 1e-9 and p[l] - p[0] > RULE["empate_lucid"] + 1e-9: pick = l
        eleg[grp[pick]] = eleg.get(grp[pick], 0) + 1; two = [0, pick]
        p2 = 100 * F["T2"][two][:, i2].mean(axis=1); r2 = 100 * R35["T2"][pick][i2].mean(); rf2 = 100 * RF["T2"][pick][i2].mean(); n2 = np.median(N["T2"][two][:, i2], axis=1)
        if r2 <= RULE["ruina_35"] and rf2 <= RULE["ruina_completo"] and n2[1] > 0 and p2[1] > p2[0] and n2[1] >= RULE["neto_T2_min"] * n2[0]:
            res["pasa_el_punto_4"] += 1; pasa[grp[pick]] = pasa.get(grp[pick], 0) + 1
        else: res["no_confirma_T2"] += 1
    f = lambda d: {k: 100 * v / NSTAB for k, v in d.items()}
    return dict(remuestreos=NSTAB, resultado_pct=f(res), mejor_T1_por_cuenta_pct=f(mejor), elegida_por_cuenta_pct=f(eleg), pasa_por_cuenta_pct=f(pasa))


def run(NB=1000, jobs=2):
    t0 = time.time(); cand, ctl, PP, EQ, EXT = compute(NB, jobs, "run"); S = controls(cand, ctl)
    out = dict(B=B0, NB=NB, regla=dict(RULE), plan="docs/PLAN_2026-12-12_exp20.md (commit 37ca4c4)", controles=S, candidatos=cand)
    if not S["criticos_ok"]:
        out["veredicto"] = dict(texto="sin veredicto: fallan los controles"); out["segundos"] = round(time.time() - t0, 1); return out
    V = verdict(cand); out["veredicto"] = V
    if V["edge_cero_neto_positivo"]:
        out["veredicto"] = dict(texto="sin veredicto: con edge cero hay cuentas con neto mediano positivo", edge_cero_neto_positivo=V["edge_cero_neto_positivo"]); out["segundos"] = round(time.time() - t0, 1); return out
    out["mc"] = mc_all(cand, V, PP); out["estabilidad"] = stability(cand, PP); out["por_config"] = per_config(cand, PP)
    out["equilibrio"] = {k: dict(por_celda=v, precio_max=min(v.values())) for k, v in EQ.items() if len(v) == 4}
    out["limite_10_por_mes"] = EXT; out["segundos"] = round(time.time() - t0, 1)
    return out


# ----------------------------------------------------------------------------------------------------------------- informe
FALTA = {"c_lucid50_dll": "el monto del límite diario ($1.200) sale de terceros", "c_lucid50_50": "el precio del adicional no está publicado (se estima $190)",
         "c_builder50": "el mínimo del día que califica no está publicado (se usa $150)", "c_builder50_adv": "lectura adversa: día que califica ≥ $250",
         "c_fnrp50": "la consistencia de la eval: ninguna según el centro de ayuda", "c_fnrp50_adv": "lectura adversa: consistencia de 40 % en la eval (sitio web)",
         "c_fnrp50_dll": "la consistencia de la eval (ninguna según el centro de ayuda) y el precio del reset", "c_fnrp50_dll_adv": "lectura adversa: consistencia de 40 % en la eval (sitio web)",
         "s_fnflex50_blanda": "lectura blanda de la que compite: el piso no se traba al cobrar"}


def write_md(out, path):
    from exp18_report import n, nm, cap, price
    C = out["candidatos"]; V = out["veredicto"]; S = out["controles"]; MC = out["mc"]; ST = out["estabilidad"]; PC = out["por_config"]["por_config"]; EQ = out["equilibrio"]; LM = out["limite_10_por_mes"]
    RL = out["regla"]; L = []; A = L.append; b = V["base"]
    r = lambda k, e, per, rd="principal": C[k]["r"][rd][f"{e} | {per}"]
    pair = lambda k, e, key, d=0, rd="principal": f"{n(r(k, e, 'T1', rd)[key], d)} / {n(r(k, e, 'T2', rd)[key], d)}"
    okk = lambda k, per, rd="principal": ok(C[k], per, rd)
    cum = lambda k, rd="principal": f"{'sí' if okk(k, 'T1', rd) else 'no'} / {'sí' if okk(k, 'T2', rd) else 'no'}"
    ic = lambda v, d=1: f"[{n(v[0], d)}; {n(v[1], d)}]"
    sg = lambda v, d=1: ("+" if v > 0 else "") + n(v, d)
    m30 = lambda k: C[k]["evk"] == "3c" and C[k]["grupo"] in ("mffu50", "mffu50_dll", "fnflex50", "s_fnflex50_blanda")
    pick = V.get("elegida"); best = V.get("mejor_T1"); obs = [x[0] for x in V.get("observacion_pasarian", [])]
    tag = lambda k: ((" **(base)**" if k == b else "") + (" **(elegida por la regla)**" if k == pick else "") + (" *(mejor de 2020-22)*" if k == best else "") + (" †" if m30(k) else ""))

    def precio(k, rd="principal"):
        pz = C[k]["precios"][rd]; od = (C[k].get("orden") or {}).get(rd)
        if od: return f"${n(od[1], 2)} las {od[0]} primeras compras; después ${n(pz[1], 2)} la nueva y ${n(pz[2], 2)} el reset"
        return price(pz)

    def porque(k, rd="principal", rdb="principal"):
        a, f, bb = r(k, "menos_35", "T2", rd), r(k, "completo", "T2", rd), r(b, "menos_35", "T2", rdb); m = []
        if a["P_ruina"] > RL["ruina_35"]: m.append(f"caja agotada con −35 % {n(a['P_ruina'], 1)} % (tope {n(RL['ruina_35'])} %)")
        if f["P_ruina"] > RL["ruina_completo"]: m.append(f"caja agotada con edge completo {n(f['P_ruina'], 1)} % (tope {n(RL['ruina_completo'])} %)")
        if a["neto_med"] <= 0: m.append(f"neto mediano {n(a['neto_med'])}")
        if not a["p44"] > bb["p44"]: m.append(f"primaria {n(a['p44'], 1)} % no supera el {n(bb['p44'], 1)} % de la base")
        if a["neto_med"] > 0 and a["neto_med"] < RL["neto_T2_min"] * bb["neto_med"]: m.append(f"neto {n(a['neto_med'])} menor que 0,90 × {n(bb['neto_med'])}")
        return "; ".join(m)

    A("# Experimento 20: las cuentas de 50K con las reglas de hoy — 2026-12-12\n")
    A(f"Regla pre-registrada: `docs/PLAN_2026-12-12_exp20.md` (commit 37ca4c4, antes de calcular). Script: `research/mine/exp20_50k.py` → `research/mine/exp20_50k.json`. "
      f"Reglas y precios: `research/mine/propfirms_2026-12-12.md`. Motor: el del experimento 18, importado sin tocarlo; los mismos {n(out['NB'])} caminos de 252 días hábiles por período y por edge "
      f"(semilla 20261212), así que cada cifra queda pareada con las del 18. Una plaza, una eval a la vez, caja inicial ${n(out['B'])}, fondeada a 1 contrato, costos de $1,90 por contrato + 1 tick por lado. "
      f"Cada celda es arranques 2020-22 / 2023-26. **Los precios de Lucid y el de la MFFU con límite diario salen de terceros.** Es una simulación: no promete ingresos.\n")
    A("**Salvedad fijada en el plan:** el 2023-26 de las hermanas con reglas de octubre ya estaba visto (experimento 12). Este experimento no es una confirmación independiente; "
      "llena un hueco con la regla del 18 y una grilla fijada por convención.\n")
    # ------------------------------------------------------------------------------------------------------------ veredicto
    A("## Veredicto\n")
    A(f"**{cap(V['texto'])}.** Sigue la base: {nm(b)}. Motivo: {V.get('motivo', '').replace('T1', '2020-22').replace('T2', '2023-26')}.\n")
    epc = V["elegibles_por_cuenta"]; tot = {g: sum(c["grupo"] == g for c in C.values()) for g in COMP}
    A(f"- Compiten {V['candidatos']} configuraciones de {len(COMP)} cuentas. Cumplen las restricciones en 2020-22: {V['elegibles_T1']} ("
      + "; ".join(f"{GN[g]}: {epc.get(g, 0)} de {tot[g]}" for g in COMP) + ").")
    A(f"- **Base:** cobro en 44 días o menos con −35 % de edge {n(V['base_T1'], 1)} % / {n(V['base_T2'], 1)} %; restricciones: "
      f"{'cumple' if V['base_cumple_T1'] else 'NO cumple'} en 2020-22 y {'cumple' if V['base_cumple_T2'] else 'NO cumple'} en 2023-26.")
    if best:
        A(f"- **Mejor de 2020-22 (punto 2):** {nm(best)}: {n(V['mejor_T1_primaria'], 1)} %, {sg(V['mejor_T1_primaria'] - V['base_T1'])} puntos sobre la base (el margen es de más de {n(RL['empate_lucid'], 1)}).")
    if pick and pick != best:
        A(f"- **Empate a favor de Lucid (punto 3b):** la mejor Lucid Flex 50K elegible es {nm(pick)}: {n(V['primaria_T1'], 1)} %, a {n(V['mejor_T1_primaria'] - V['primaria_T1'], 1)} puntos de la mejor "
          f"y {sg(V['primaria_T1'] - V['base_T1'])} sobre la base. La regla elige esa Lucid y solo ella pasa a 2023-26.")
    cf = V.get("confirmacion_T2")
    if cf:
        A(f"- **Confirmación en 2023-26 (punto 4):** primaria {n(cf['primaria'], 1)} % contra {n(cf['primaria_base'], 1)} % de la base ({'gana' if cf['gana_primaria'] else 'no gana'}); "
          f"neto mediano a 12 meses con −35 % {n(cf['neto'])} contra {n(cf['neto_base'])} ({'dentro' if cf['neto_ok'] else 'fuera'} del margen de 10 %); "
          f"restricciones: **{'cumple' if cf['restricciones'] else 'NO cumple'}**" + (f" ({porque(pick)})" if not cf["restricciones"] else "") + f". **{'Confirma' if cf['confirma'] else 'No confirma'}.**")
    rb = V.get("robustez_T2")
    if rb:
        A(f"- **Robustez de precios (punto 5):** la elegida a su precio más caro contra la base con cupón: primaria {n(rb['primaria'], 1)} % contra {n(rb['primaria_base'], 1)} %; "
          f"neto {n(rb['neto'])} contra {n(rb['neto_base'])}; restricciones {'cumple' if rb['restricciones'] else 'NO cumple'}. **{'Se sostiene' if rb['confirma'] else 'No se sostiene'}.**")
    if pick and pick in MC:
        m2 = MC[pick]["menos_35 | T2"]; m1 = MC[pick]["menos_35 | T1"]
        A(f"- **Ruido de la simulación** (intervalo de 90 % por remuestreo de los {n(out['NB'])} caminos; no mide la incertidumbre de la historia): la diferencia pareada de la primaria contra la base es "
          f"{sg(m1['d_p44'])} puntos {ic(m1['d_p44_ic90'])} en 2020-22 y {sg(m2['d_p44'])} {ic(m2['d_p44_ic90'])} en 2023-26"
          + (" (el intervalo de 2023-26 incluye el cero)" if m2["d_p44_ic90"][0] <= 0 <= m2["d_p44_ic90"][1] else " (el intervalo de 2023-26 no incluye el cero)")
          + f". Lo que falla es la caja agotada: {n(m2['ruina'], 1)} % {ic(m2['ruina_ic90'])} en 2023-26 con −35 %; queda dentro del tope de {n(RL['ruina_35'])} % en "
          f"{n(100 * m2['P_ruina_dentro_del_tope'], 1)} % de los remuestreos. "
          + ("El fallo no es ruido de la simulación." if m2["P_ruina_dentro_del_tope"] < 0.05 else "El fallo está cerca del tope: con otro sorteo de caminos podría cumplir."))
    rp = ST["resultado_pct"]
    A(f"- **Estabilidad del veredicto** (la regla completa sobre {n(ST['remuestreos'])} remuestreos de los caminos de 2020-22 y, aparte, de 2023-26): sin cambio en "
      f"{n(rp['sin_elegibles'] + rp['no_supera_el_margen'] + rp['no_confirma_T2'], 1)} % (no confirma {n(rp['no_confirma_T2'], 1)} %, no supera el margen {n(rp['no_supera_el_margen'], 1)} %); "
      f"pasa el punto 4 en {n(rp['pasa_el_punto_4'], 1)} %" + (" (" + ", ".join(f"{GN[g]}: {n(v, 1)} %" for g, v in ST["pasa_por_cuenta_pct"].items()) + ")" if ST["pasa_por_cuenta_pct"] else "") + ".")
    cc = V["con_cupones"]
    A(f"- **Con cupones (informativo, no decide):** cada cuenta a su precio con cupón contra la base con cupón → **{cc['texto']}**"
      + (f" ({cc.get('motivo', '').replace('T1', '2020-22').replace('T2', '2023-26')}; la elegida sería {nm(cc['elegida'])}: {n(cc['primaria_T1'], 1)} % / {n(cc['primaria_T2'], 1)} %, {porque(cc['elegida'], 'cupon', 'cupon')})" if cc.get("elegida") else "") + ".")
    A(f"- **Control de lectura con edge cero:** {'ninguna cuenta deja neto mediano positivo' if not V['edge_cero_neto_positivo'] else 'HAY cuentas con neto mediano positivo: ' + ', '.join(V['edge_cero_neto_positivo'])}.")
    A("- **Lo que la regla no decide** (FundedNext Flex 50K habría pasado la prueba; el veredicto depende del punto 3b) está en su sección, con sus salvedades.\n")
    # ------------------------------------------------------------------------------------------------------------ controles
    A("## Controles\n")
    A("Los mismos controles corren en `--selftest` (2 procesos, unos 3 minutos) y dentro de la corrida completa; los conteos de abajo son los de la corrida completa.\n")
    A("| Control | Qué compara | Conteo | Diferencias | Resultado |\n|---|---|---|---|---|")
    ps = lambda x: "pasa" if x else "**FALLA**"
    A(f"| R | La base por el camino de código del 20 contra `exp18_new_rules.json` (dos lecturas de precio) | {S['R']['celdas']} celdas, {S['R']['metricas']} métricas | máxima {S['R']['max_dif']:.2g} | {ps(S['R']['ok'])} |")
    A(f"| K | Tres 50K del experimento 12 contra `exp12_fast_payout.json` (tipos `flex`, `mffu` y genérica) | {S['K']['celdas']} celdas, {S['K']['metricas']} métricas | máxima {S['K']['max_dif']:.2g} | {ps(S['K']['ok'])} |")
    A(f"| A | `seat18` + `fund18` (n1 = 1) contra `objective.seat_flow`, día por día, todas las configuraciones | {n(S['A']['comparaciones'])} caminos | máxima {S['A']['max_dif']:.2g} | {ps(S['A']['ok'])} |")
    A(f"| E | La eval del motor contra una referencia independiente con el objetivo que crece como variable | {S['E']['evals']} evals distintas, {n(S['E']['comparaciones'])} carreras "
      f"({n(S['E']['aprobadas'])} aprobadas, {n(S['E']['quebradas'])} quebradas, {n(S['E']['abiertas'])} abiertas; {n(S['E']['con_objetivo_crecido'])} con el objetivo crecido) | {S['E']['difs']} | {ps(S['E']['ok'])} |")
    A(f"| F | La fondeada del motor contra referencias independientes día por día (Lucid Flex, MFFU, genérica) | {S['F']['fondeadas']} fondeadas, {n(S['F']['comparaciones'])} corridas "
      f"({n(S['F']['retiros'])} retiros, {n(S['F']['quiebres'])} quiebres) | {S['F']['difs']}; monto máximo {S['F']['max_dif_monto']:.2g} | {ps(S['F']['ok'])} |")
    A(f"| O | Precio según el orden de compra contra un recorrido compra por compra | {n(S['O']['caminos'])} caminos, {n(S['O']['compras'])} compras | máxima {S['O']['max_dif']:.2g} | {ps(S['O']['ok'])} |")
    A(f"| M | Resultados por camino agregados contra `exp12_fast_payout.stats` | {n(S['M']['comparaciones'])} comparaciones | máxima {S['M']['max_dif']:.2g} (redondeo de sumas) | {ps(S['M']['ok'])} |")
    A(f"| L | Límite diario: `L = 0` en las evals sin límite; fondeada con límite = sin límite en los días que no lo tocan | {S['L']['evals_sin_limite']} evals sin límite; {S['L']['pares']} pares, "
      f"{n(S['L']['dias_iguales'])} días sin tocar, {n(S['L']['dias_que_tocan'])} que tocan (distintos {n(S['L']['dias_distintos_al_tocar'])}) | {S['L']['evals_L_distinto_de_0']} y {S['L']['difs_en_dias_sin_tocar']} | {ps(S['L']['ok'])} |")
    A(f"| T | Topes por número de retiro (FundedNext Rapid Pro) | {n(S['T']['retiros'])} retiros | {S['T']['violaciones']} fuera de tope | {ps(S['T']['ok'])} |")
    A("")
    A(f"Base con −35 % por este camino de código: cobro en 44 días {n(S['R']['base_menos_35']['p44'][0], 1)} / {n(S['R']['base_menos_35']['p44'][1], 1)} %, caja agotada "
      f"{n(S['R']['base_menos_35']['P_ruina'][0], 1)} / {n(S['R']['base_menos_35']['P_ruina'][1], 1)} %, neto mediano {n(S['R']['base_menos_35']['neto_med'][0])} / {n(S['R']['base_menos_35']['neto_med'][1])} "
      f"(publicado en el 18: 42,3 / 42,3 %, 10,2 / 20,6 %, 4.336 / 3.288). Críticos (R, K, A, E, F, O, M): {'todos pasan' if S['criticos_ok'] else 'FALLAN'}.\n")
    # ------------------------------------------------------------------------------------------------------- tabla principal
    keys = [b]
    for k in (pick, best):
        if k and k not in keys: keys.append(k)
    for k in obs:
        if k not in keys: keys.append(k)
    for g in COMP:
        d = V["por_cuenta"][g]
        for k in (d["mejor_elegible"], d["mejor_sin_restricciones"]):
            if k and k not in keys: keys.append(k)
    A("## Tabla principal: edge −35 % (el caso de planeamiento)\n")
    A("La base, la elegida por la regla, la mejor de 2020-22, las que habrían pasado la prueba del punto 4 y, de cada cuenta, la mejor que cumple y la de mayor primaria sin mirar las restricciones. "
      "«Δ» es la diferencia de la primaria contra la base en puntos. «Cumple» son las tres restricciones (caja agotada ≤ 25 % con −35 % y ≤ 10 % con edge completo; neto mediano > 0). "
      "† = eval a 3 contratos en una cuenta de 30 micros: tocaría el tope en 0,02 % de las entradas (12b).\n")
    A("| Configuración | Precio | Cobro ≤ 44 d | Δ contra la base | Caja agotada (−35 %) | Caja agotada (completo) | Neto 12 m (mediana) | Neto 12 m (p10) | Evals por año | Cumple 2020-22 / 2023-26 |\n|---|---|---|---|---|---|---|---|---|---|")
    for k in keys:
        dd = "—" if k == b else f"{sg(r(k, 'menos_35', 'T1')['p44'] - r(b, 'menos_35', 'T1')['p44'])} / {sg(r(k, 'menos_35', 'T2')['p44'] - r(b, 'menos_35', 'T2')['p44'])}"
        A(f"| {nm(k)}{tag(k)} | {precio(k)} | {pair(k, 'menos_35', 'p44', 1)} % | {dd} | {pair(k, 'menos_35', 'P_ruina', 1)} % | {pair(k, 'completo', 'P_ruina', 1)} % | {pair(k, 'menos_35', 'neto_med')} | "
          f"{pair(k, 'menos_35', 'neto_p10')} | {pair(k, 'menos_35', 'evals_anio', 1)} | {cum(k)} |")
    A("")
    # ------------------------------------------------------------------------------------------------------------ tres casos
    k3 = [k for k in keys if k == b or k in (pick, best) or k in obs or k in [V["por_cuenta"][g]["mejor_elegible"] for g in COMP]]
    A("## Los tres casos: edge completo, −35 % y cero\n")
    A("El día mediano del primer cobro se calcula solo sobre los caminos que cobran. «Evals por año» cuenta las compras que haría la plaza sin frenar cuando la caja se agota: "
      "con edge cero sobrestima lo que se llega a pagar. Con edge cero el neto mediano es la caja perdida en evals.\n")
    for e, et in (("completo", "Edge completo"), ("menos_35", "Edge −35 %"), ("cero", "Edge cero")):
        A(f"### {et}\n")
        A("| Configuración | Cobro ≤ 22 d | Cobro ≤ 44 d | Cobro ≤ 66 d | Día del 1.er cobro (mediana) | 1.er cobro $ | Caja agotada | Neto 12 m (mediana) | Neto 12 m (p10) | Año en pérdida | Evals por año |\n|---|---|---|---|---|---|---|---|---|---|---|")
        for k in k3:
            A(f"| {nm(k)}{tag(k)} | {pair(k, e, 'p22', 1)} % | {pair(k, e, 'p44', 1)} % | {pair(k, e, 'p66', 1)} % | {pair(k, e, 'dias_med')} | {pair(k, e, 'primer_cobro_med')} | {pair(k, e, 'P_ruina', 1)} % | "
              f"{pair(k, e, 'neto_med')} | {pair(k, e, 'neto_p10')} | {pair(k, e, 'P_anio_neg', 1)} % | {pair(k, e, 'evals_anio', 1)} |")
        A("")
    # ------------------------------------------------------------------------------------------------------------ pareada
    A("## Comparación pareada contra la base y error de Monte Carlo\n")
    A(f"Cada configuración corre sobre los mismos caminos que la base. Intervalos de 90 % por remuestreo de los {n(out['NB'])} caminos ({n(NBOOT)} remuestreos). "
      "Miden el ruido de la simulación, no la incertidumbre de la historia ni la del edge. «Discordantes» = caminos donde cobra en 44 días una y no la otra (candidata sí y base no / base sí y candidata no). "
      "«Dentro del tope» = fracción de remuestreos con la caja agotada dentro del tope de la regla para ese edge. El JSON trae además la mejor de cada cuenta sin mirar las restricciones y las condicionales.\n")
    A("| Configuración | Edge | Período | Δ primaria (puntos) | Discordantes | Caja agotada | Dentro del tope | Δ caja agotada (puntos) | Neto mediano / el de la base |\n|---|---|---|---|---|---|---|---|---|")
    for k in [x for x in k3 if x != b and x in MC]:
        for e, et in (("menos_35", "−35 %"), ("completo", "completo")):
            for per, pt in (("T1", "2020-22"), ("T2", "2023-26")):
                m = MC[k][f"{e} | {per}"]; co = f"{n(m['cociente_neto'], 2)} {ic(m['cociente_neto_ic90'], 2)}" if "cociente_neto" in m and m["neto"] > 0 else f"— (neto {n(m['neto'])})"
                A(f"| {nm(k)}{tag(k)} | {et} | {pt} | {sg(m['d_p44'])} {ic(m['d_p44_ic90'])} | {m['discordantes'][0]} / {m['discordantes'][1]} | {n(m['ruina'], 1)} % {ic(m['ruina_ic90'])} | "
                  f"{n(100 * m['P_ruina_dentro_del_tope'], 1)} % | {sg(m['d_ruina'])} {ic(m['d_ruina_ic90'])} | {co} |")
    A("")
    # ---------------------------------------------------------------------------------------------------------- estabilidad
    A("## Estabilidad del veredicto\n")
    A(f"La regla completa (puntos 1 a 4 y 6) aplicada a {n(ST['remuestreos'])} remuestreos de los caminos de 2020-22 y, aparte, de 2023-26 (los mismos caminos para −35 % y edge completo). "
      "Mide cuánto del resultado es el máximo de 72 y cuánto depende del sorteo de caminos.\n")
    A(f"- Resultado: sin elegibles {n(rp['sin_elegibles'], 1)} %; no supera el margen {n(rp['no_supera_el_margen'], 1)} %; la elegida no confirma {n(rp['no_confirma_T2'], 1)} %; pasa el punto 4 {n(rp['pasa_el_punto_4'], 1)} %.")
    A("- Mejor de 2020-22 por cuenta: " + "; ".join(f"{GN[g]} {n(v, 1)} %" for g, v in sorted(ST["mejor_T1_por_cuenta_pct"].items(), key=lambda x: -x[1])) + ".")
    A("- Elegida (después del punto 3b) por cuenta: " + "; ".join(f"{GN[g]} {n(v, 1)} %" for g, v in sorted(ST["elegida_por_cuenta_pct"].items(), key=lambda x: -x[1])) + ".")
    A("- Pasa el punto 4, por cuenta: " + ("; ".join(f"{GN[g]} {n(v, 1)} %" for g, v in ST["pasa_por_cuenta_pct"].items()) if ST["pasa_por_cuenta_pct"] else "ninguna") + ".\n")
    A("Por configuración (lectura agregada después de ver los resultados; no decide): con qué frecuencia cumple las restricciones y supera el margen en remuestreos de 2020-22, "
      "y con qué frecuencia pasaría la prueba del punto 4 en remuestreos de 2023-26.\n")
    A("| Configuración | Cumple en 2020-22 | Cumple y supera el margen en 2020-22 | Cumple en 2023-26 | Pasaría el punto 4 en 2023-26 |\n|---|---|---|---|---|")
    for k in [x for x in keys if x != b and x in PC]:
        q = PC[k]; A(f"| {nm(k)}{tag(k)} | {n(q['P_cumple_T1'], 1)} % | {n(q['P_cumple_y_supera_margen_T1'], 1)} % | {n(q['P_cumple_T2'], 1)} % | {n(q['P_pasa_punto_4_T2'], 1)} % |")
    A("")
    # ------------------------------------------------------------------------------------------------------------- las 72
    comp = [k for k, c in C.items() if c["grupo"] in COMP]; order = sorted(comp, key=lambda k: (-r(k, "menos_35", "T1")["p44"], k))
    A("## Las 72 configuraciones que compiten, edge −35 % (ordenadas por la primaria de 2020-22)\n")
    A("| # | Configuración | Cobro ≤ 44 d | Día del 1.er cobro | Caja agotada (−35 %) | Caja agotada (completo) | Neto 12 m (mediana) | Cumple 2020-22 / 2023-26 |\n|---|---|---|---|---|---|---|---|")
    for i, k in enumerate(order, 1):
        A(f"| {i} | {nm(k)}{tag(k)} | {pair(k, 'menos_35', 'p44', 1)} % | {pair(k, 'menos_35', 'dias_med')} | {pair(k, 'menos_35', 'P_ruina', 1)} % | {pair(k, 'completo', 'P_ruina', 1)} % | {pair(k, 'menos_35', 'neto_med')} | {cum(k)} |")
    A("")
    n2 = sum(okk(k, "T1") and okk(k, "T2") for k in comp)
    A(f"Cumplen las restricciones en los dos períodos {n2} de {len(comp)}: " + "; ".join(f"{GN[g]} {sum(okk(k, 'T1') and okk(k, 'T2') for k in comp if C[k]['grupo'] == g)}" for g in COMP) + ".\n")
    # ------------------------------------------------------------------------------------------------------ condicionales
    A("## Cuentas condicionales (no pueden ser elegidas)\n")
    A("Les falta una regla o un precio en fuente primaria. Misma grilla y mismos caminos. De cada una, la de mayor primaria en 2020-22 entre las que cumplen; "
      "«confirmaría» es la prueba del punto 4 contra la base. Edge −35 % salvo la columna de edge completo.\n")
    A("| Cuenta | Qué falta | Cumplen en 2020-22 | Mejor configuración | Cobro ≤ 44 d | Caja agotada (−35 %) | Caja agotada (completo) | Neto 12 m (mediana) | ¿Confirmaría? |\n|---|---|---|---|---|---|---|---|---|")
    for g in ("c_lucid50_dll", "c_lucid50_50", "c_builder50", "c_builder50_adv", "c_fnrp50", "c_fnrp50_adv", "c_fnrp50_dll", "c_fnrp50_dll_adv"):
        d = V["condicionales"][g]; k = d.get("mejor_T1")
        if not k:
            A(f"| {GN[g]} | {FALTA[g]} | 0 de {d['configuraciones']} | — | — | — | — | — | no (ninguna cumple en 2020-22) |"); continue
        cfm = ("sí" if d["confirma"] else "no: " + porque(k)) if d["supera_margen_T1"] else "no: no supera el margen en 2020-22" + ("" if d["confirma"] else "; " + porque(k))
        A(f"| {GN[g]} | {FALTA[g]} | {d['elegibles_T1']} de {d['configuraciones']} | {nm(k.split(' | ', 1)[1])} | {pair(k, 'menos_35', 'p44', 1)} % | {pair(k, 'menos_35', 'P_ruina', 1)} % | "
          f"{pair(k, 'completo', 'P_ruina', 1)} % | {pair(k, 'menos_35', 'neto_med')} | {cfm} |")
    A("")
    # --------------------------------------------------------------------------------------------------------- sensibilidad
    A("## Lecturas de sensibilidad (informativas)\n")
    A("### Cupones\n")
    A("Lucid −30 % (50K sin límite: $123,90); MFFU con el código CLUB (50 % la primera, 40 % las demás: $137,50 / $165 sin límite, $100 / $120 con él); FundedNext no tiene. "
      "La base lleva su cupón ($67,90). De cada cuenta, la mejor de 2020-22 entre las que cumplen con cupón. Edge −35 %.\n")
    rdc = lambda k: "cupon" if "cupon" in C[k]["r"] else "principal"
    A("| Configuración | Precio | Cobro ≤ 44 d | Caja agotada (−35 %) | Caja agotada (completo) | Neto 12 m (mediana) | Cumple 2020-22 / 2023-26 | ¿Pasaría el punto 4? |\n|---|---|---|---|---|---|---|---|")
    A(f"| {nm(b)} **(base con cupón)** | {precio(b, 'cupon')} | {pair(b, 'menos_35', 'p44', 1, 'cupon')} % | {pair(b, 'menos_35', 'P_ruina', 1, 'cupon')} % | {pair(b, 'completo', 'P_ruina', 1, 'cupon')} % | "
      f"{pair(b, 'menos_35', 'neto_med', 0, 'cupon')} | {cum(b, 'cupon')} | — |")
    ck = []
    for g in COMP:
        k = cc["por_cuenta"][g]["mejor_elegible"]
        if k and k not in ck: ck.append(k)
    for k in (pick,):
        if k and k not in ck: ck.append(k)
    for k in ck:
        rd = rdc(k); cfx = confirms(C[k], C[b], rd, "cupon")
        A(f"| {nm(k)}{' **(elegida con cupones)**' if k == cc.get('elegida') else ''}{' *(elegida por la regla a precio de lista)*' if k == pick and k != cc.get('elegida') else ''}{' †' if m30(k) else ''} | {precio(k, rd)} | {pair(k, 'menos_35', 'p44', 1, rd)} % | {pair(k, 'menos_35', 'P_ruina', 1, rd)} % | "
          f"{pair(k, 'completo', 'P_ruina', 1, rd)} % | {pair(k, 'menos_35', 'neto_med', 0, rd)} | {cum(k, rd)} | {'sí' if cfx['confirma'] else 'no: ' + porque(k, rd, 'cupon')} |")
    A("")
    A(f"Con cupones cumplen en 2020-22 {cc['elegibles_T1']} de {cc['candidatos']}. La regla con cupones da **{cc['texto']}**"
      + (f": la mejor de 2020-22 es {nm(cc['mejor_T1'])} ({n(cc['mejor_T1_primaria'], 1)} %) y {'es la elegida' if cc.get('elegida') == cc['mejor_T1'] else 'la elegida es ' + nm(cc.get('elegida', '—'))}; en 2023-26 {porque(cc['elegida'], rdc(cc['elegida']), 'cupon') or 'confirma'}." if cc.get("elegida") else ".") + "\n")
    A("### FundedNext Flex 50K: el piso después de un retiro y el precio sin promoción\n")
    A("Lectura principal (dura): el piso se traba en +100 al primer retiro. Lectura blanda: no se traba. Precio sin promoción: $141,99 en todas las compras (centro de ayuda). Edge −35 %.\n")
    A("| Configuración | Lectura | Cobro ≤ 44 d | Caja agotada (−35 %) | Caja agotada (completo) | Neto 12 m (mediana) | Cumple 2020-22 / 2023-26 |\n|---|---|---|---|---|---|---|")
    fk = [k for k in keys if C[k]["grupo"] == "fnflex50"]
    for k in fk:
        kb = k.replace("($74,99)", "($74,99) [piso sin trabar al cobrar]")
        for nmb, kk, rd in (("principal", k, "principal"), ("piso sin trabar", kb, "principal"), ("a $141,99", k, "adversa")):
            A(f"| {nm(k.split(' | ', 1)[1])}{' †' if m30(k) else ''} | {nmb} | {pair(kk, 'menos_35', 'p44', 1, rd)} % | {pair(kk, 'menos_35', 'P_ruina', 1, rd)} % | {pair(kk, 'completo', 'P_ruina', 1, rd)} % | "
              f"{pair(kk, 'menos_35', 'neto_med', 0, rd)} | {cum(kk, rd)} |")
    A("")
    fa = [k for k in comp if C[k]["grupo"] == "fnflex50"]
    f2 = [k for k in fa if okk(k, "T1", "adversa") and okk(k, "T2", "adversa")]
    A(f"A $141,99 cumplen las restricciones en 2020-22 {sum(okk(k, 'T1', 'adversa') for k in fa)} de {len(fa)} configuraciones de FundedNext Flex y en los dos períodos {len(f2)}"
      + (f" (eval a {', '.join(sorted({C[k]['evk'] for k in f2}))}; la mejor cobra en 44 días {pair(max(f2, key=lambda k: r(k, 'menos_35', 'T1', 'adversa')['p44']), 'menos_35', 'p44', 1, 'adversa')} %, menos que la base)" if f2 else "") + ". "
      f"Con el piso sin trabar: {V['condicionales']['s_fnflex50_blanda']['elegibles_T1']} de {V['condicionales']['s_fnflex50_blanda']['configuraciones']} en 2020-22.\n")
    A("### Precio de equilibrio\n")
    A("Precio único más alto de la eval (en dólares enteros, el mismo en todas las compras) con el que la configuración todavía cumple: caja agotada ≤ 25 % y neto mediano > 0 con −35 %, "
      "caja agotada ≤ 10 % con edge completo. La columna final es el mínimo de las cuatro celdas.\n")
    A("| Configuración | Precio de hoy | −35 %, 2020-22 | −35 %, 2023-26 | Completo, 2020-22 | Completo, 2023-26 | Precio de equilibrio |\n|---|---|---|---|---|---|---|")
    for k in keys:
        if k not in EQ: continue
        q = EQ[k]["por_celda"]; A(f"| {nm(k)}{tag(k)} | {precio(k)} | ${n(q['menos_35 | T1'])} | ${n(q['menos_35 | T2'])} | ${n(q['completo | T1'])} | ${n(q['completo | T2'])} | **${n(EQ[k]['precio_max'])}** |")
    A("")
    A("### Tope de FundedNext de 10 cuentas emitidas por mes\n")
    A("Fracción de caminos con más de 10 compras en 21 días hábiles seguidos (contando hasta que la caja se agota) y el máximo visto.\n")
    A("| Configuración | Completo | −35 % | Cero | Máximo de compras en 21 días |\n|---|---|---|---|---|")
    for k in fk:
        q = LM.get(k)
        if not q: continue
        f2 = lambda e: f"{n(q[f'{e} | T1']['P_mas_de_10_compras_en_21d'], 1)} / {n(q[f'{e} | T2']['P_mas_de_10_compras_en_21d'], 1)} %"
        A(f"| {nm(k.split(' | ', 1)[1])}{' †' if m30(k) else ''} | {f2('completo')} | {f2('menos_35')} | {f2('cero')} | {n(max(v['max_compras_en_21d'] for v in q.values()))} |")
    A("")
    # ---------------------------------------------------------------------------------------------------------- observación
    A("## Lo que se ve y la regla no decide\n")
    A("**Todo lo de esta sección se leyó después de ver los dos períodos. No pasó por la confirmación pre-registrada y no es un resultado confirmado.** "
      "Además, el 2023-26 de las hermanas con reglas de octubre ya estaba visto antes de escribir el plan.\n")
    i = 1
    if obs:
        ko = obs[0]; lines = []
        for k in obs:
            q = PC.get(k, {}); m2 = MC.get(k, {}).get("menos_35 | T2")
            lines.append(f"{nm(k.split(' | ', 1)[1])}{' †' if m30(k) else ''}: {pair(k, 'menos_35', 'p44', 1)} %, caja agotada {pair(k, 'menos_35', 'P_ruina', 1)} % (completo {pair(k, 'completo', 'P_ruina', 1)} %), "
                         f"neto {pair(k, 'menos_35', 'neto_med')}" + (f", Δ primaria en 2023-26 {sg(m2['d_p44'])} {ic(m2['d_p44_ic90'])}" if m2 else "")
                         + (f", pasaría el punto 4 en {n(q['P_pasa_punto_4_T2'], 1)} % de los remuestreos de 2023-26" if q else ""))
        A(f"{i}. **FundedNext Flex 50K a $74,99 habría pasado la prueba del punto 4 con {len(obs)} configuraciones** (cumplen en 2020-22, superan el margen y pasan la prueba en 2023-26): " + "; ".join(lines) + ". "
          f"La base: {pair(b, 'menos_35', 'p44', 1)} %, caja agotada {pair(b, 'menos_35', 'P_ruina', 1)} %, neto {pair(b, 'menos_35', 'neto_med')}. "
          f"La mejor de 2020-22 era una de ellas ({nm(best)}); el punto 3b la reemplazó por la Lucid Flex 50K, que quedó a {n(V['mejor_T1_primaria'] - V['primaria_T1'], 1)} puntos, y esa Lucid no confirmó. "
          "**El veredicto «sin cambio» depende de esa cláusula, que estaba escrita antes de calcular.** Sin ella, FundedNext Flex habría pasado a 2023-26 y el veredicto máximo habría sido «cambio condicional» "
          "(noticias, hora de cierre y piso después de un retiro sin verificar)"
          + ("" if "adversa" not in C[best]["r"] else (", y la robustez de precios del punto 5 " + ("se habría sostenido" if confirms(C[best], C[b], "adversa", "cupon")["confirma"] else
             f"no se habría sostenido: a $141,99 agota la caja {pair(best, 'menos_35', 'P_ruina', 1, 'adversa')} % con −35 %")))
          + ". No se cambia la regla después de ver el resultado.")
        i += 1
        k2 = [k for k in obs if C[k]["evk"] == "2c"]
        if k2:
            k = k2[0]
            A(f"{i}. **La variante a 2 contratos es la que domina a la base en la tabla, no la de 3.** {nm(k)}: cobra antes ({pair(k, 'menos_35', 'p44', 1)} % contra {pair(b, 'menos_35', 'p44', 1)} %), "
              f"con menos caja agotada ({pair(k, 'menos_35', 'P_ruina', 1)} % contra {pair(b, 'menos_35', 'P_ruina', 1)} %) y más neto mediano ({pair(k, 'menos_35', 'neto_med')} contra {pair(b, 'menos_35', 'neto_med')}), y no toca el tope de 30 micros. "
              + (f"La de 3 contratos queda a {n(RL['ruina_35'] - r(ko, 'menos_35', 'T2')['P_ruina'], 1)} puntos del tope de caja agotada en 2023-26 ({n(r(ko, 'menos_35', 'T2')['P_ruina'], 1)} %"
                 f"; cumple en {n(PC[ko]['P_cumple_T2'], 1)} % de los remuestreos). " if C[ko]["evk"] == "3c" else "") +
              f"Con edge cero las dos pierden la caja como la base (neto mediano {pair(k, 'cero', 'neto_med')}; caja agotada {pair(k, 'cero', 'P_ruina', 1)} % contra {pair(b, 'cero', 'P_ruina', 1)} % de la base).")
            i += 1
            A(f"{i}. **Esa ventaja es del precio de promoción.** A $141,99 la misma configuración da caja agotada {pair(k, 'menos_35', 'P_ruina', 1, 'adversa')} % con −35 % y deja de cumplir; "
              f"su precio de equilibrio es ${n(EQ[k]['precio_max'])} (el de la de 3 contratos, ${n(EQ[ko]['precio_max'])}; hoy paga $74,99 las dos primeras y $84,99 / $82,99 después). "
              f"La base tampoco tiene mucho margen: su precio de equilibrio es ${n(EQ[b]['precio_max'])} y hoy cuesta $97.")
            i += 1
    lk = V["por_cuenta"]["lucid50"]["mejor_elegible"]
    if lk:
        both = [k for k in comp if C[k]["grupo"] == "lucid50" and okk(k, "T1") and okk(k, "T2")]; bb = max(both, key=lambda k: r(k, "menos_35", "T1")["p44"]) if both else None
        A(f"{i}. **Lucid Flex 50K a $177 queda afuera por la caja agotada, no por la velocidad.** {nm(lk)} cobra antes que la base ({pair(lk, 'menos_35', 'p44', 1)} %), pero agota la caja {pair(lk, 'menos_35', 'P_ruina', 1)} % con −35 %; "
          f"su precio de equilibrio es ${n(EQ[lk]['precio_max'])}. "
          + (f"Las {len(both)} configuraciones de Lucid 50K que cumplen en los dos períodos son todas de eval a 1 contrato y la mejor cobra en 44 días {pair(bb, 'menos_35', 'p44', 1)} %, menos que la base. " if bb and all(C[k]['evk'] == '1c' for k in both) else "")
          + f"Con el código de 30 % ($123,90) la misma configuración da {pair(lk, 'menos_35', 'p44', 1, 'cupon')} %, caja agotada {pair(lk, 'menos_35', 'P_ruina', 1, 'cupon')} % y neto {pair(lk, 'menos_35', 'neto_med', 0, 'cupon')} "
          f"contra {pair(b, 'menos_35', 'P_ruina', 1, 'cupon')} % y {pair(b, 'menos_35', 'neto_med', 0, 'cupon')} de la base con cupón: {'pasaría' if confirms(C[lk], C[b], 'cupon', 'cupon')['confirma'] else 'no pasaría'} la prueba del punto 4, "
          "pero la regla con cupones no la elige (elige la de 3 contratos, que no confirma).")
        i += 1
    d1 = [r(k, "menos_35", "T2")["P_ruina"] - r(k, "menos_35", "T1")["P_ruina"] for k in comp]
    A(f"{i}. **La regla elige en el borde de la caja.** En las {len(comp)} configuraciones la caja agotada con −35 % sube de 2020-22 a 2023-26 (mediana {sg(float(np.median(d1)))} puntos; la base {sg(r(b, 'menos_35', 'T2')['P_ruina'] - r(b, 'menos_35', 'T1')['P_ruina'])}). "
      "La de mayor primaria entre las que cumplen en 2020-22 suele estar cerca del tope y lo cruza en 2023-26; pasó con la lectura principal y con la de cupones.")
    i += 1
    mm = [V["por_cuenta"][g]["mejor_elegible"] for g in ("mffu50", "mffu50_dll")]; mu = [V["por_cuenta"][g]["mejor_sin_restricciones"] for g in ("mffu50", "mffu50_dll")]
    A(f"{i}. **MFFU Rapid EOD 50K no compite en velocidad a los precios de hoy.** La mejor que cumple: " + "; ".join(f"{nm(k)}: {pair(k, 'menos_35', 'p44', 1)} %" for k in mm if k)
      + ". Sin mirar las restricciones: " + "; ".join(f"{nm(k)}: {pair(k, 'menos_35', 'p44', 1)} % con caja agotada {pair(k, 'menos_35', 'P_ruina', 1)} %" for k in mu if k) + f". La base da {pair(b, 'menos_35', 'p44', 1)} %.")
    i += 1
    c1, c2, c3, c4 = (V["condicionales"][g] for g in ("c_fnrp50", "c_fnrp50_adv", "c_fnrp50_dll", "c_fnrp50_dll_adv"))
    if all(d.get("mejor_T1") for d in (c1, c2, c3, c4)):
        A(f"{i}. **La cuenta condicional que más cobra es la FundedNext Rapid Pro 50K, y depende de una regla sin verificar.** Sin consistencia en la eval (centro de ayuda): "
          f"{n(c1['primaria_T1'], 1)} / {n(c1['primaria'], 1)} % sin el límite diario ({'confirmaría' if c1['confirma'] else 'no confirmaría: ' + porque(c1['mejor_T1'])}) y "
          f"{n(c3['primaria_T1'], 1)} / {n(c3['primaria'], 1)} % con él ({'confirmaría' if c3['confirma'] else 'no confirmaría: ' + porque(c3['mejor_T1'])}). "
          f"Con 40 % de consistencia en la eval (sitio web): {n(c2['primaria_T1'], 1)} / {n(c2['primaria'], 1)} % ({'confirmaría' if c2['confirma'] else 'no confirmaría: ' + porque(c2['mejor_T1'])}) y "
          f"{n(c4['primaria_T1'], 1)} / {n(c4['primaria'], 1)} % ({'confirmaría' if c4['confirma'] else 'no confirmaría: ' + porque(c4['mejor_T1'])}). "
          "Saber cuál de las dos lecturas vale es lo que más movería este cuadro. El experimento 18b mide la Rapid Pro 25K; acá no se repite.")
        i += 1
    A("")
    A("Qué haría falta para reabrir la pregunta (cada cosa es un dato, no una corrida): la política de noticias, la hora de cierre y el piso después de un retiro de FundedNext Flex por escrito; "
      "cuánto dura el precio de $74,99; y la consistencia de la eval de la Rapid Pro. Con eso, un experimento nuevo con su propio plan; este no se reinterpreta.\n")
    # ------------------------------------------------------------------------------------------------------- no modelado
    A("## Qué no está modelado\n")
    A("- Los topes de micros y el plan de escala de cada firma. Las filas con † son eval a 3 contratos en cuentas de 30 micros (MFFU Rapid EOD, FundedNext Flex): tocarían el tope en 0,02 % de las entradas.")
    A("- MFFU Rapid: la prohibición de operar ±2 minutos alrededor de noticias Tier 1 en la fondeada y el pase a Live. Lucid: los retiros *On Demand* y el paso a Live después del quinto retiro (la simulación compra otra eval).")
    A("- FundedNext: el monitor de operaciones de menos de 10 segundos, la política de noticias, la hora de cierre, el tope de 10 cuentas por mes (solo se cuenta cuántos caminos lo pasarían) "
      "y qué pasa después del quinto retiro de la Flex (la simulación compra otra eval).")
    A("- La demora entre pedir un retiro y cobrarlo (la caja cuenta el cobro el día del pedido), VPS y datos de mercado.")
    A("- La comisión real de cada firma (la investigación usa $1,90 en todas) y el deslizamiento más allá de 1 tick por lado.")
    A("- MFFU Rapid 50K no EOD (drawdown intradía en la fondeada: los caminos no guardan el máximo de cada minuto), Lucid Pro 50K, FundedNext Rapid Daily, fondeada a 2 contratos: no se midieron.")
    A("- Los precios de Lucid ($177, $127, cupón) y el de la MFFU con límite diario ($200) salen de terceros; el del adicional de 50 % de Lucid es una estimación.")
    A("- La estrategia se diseñó conociendo 2020-26: 2023-26 no es fuera de muestra para el edge, solo para esta elección. Y el 2023-26 de las 50K con reglas de octubre ya estaba visto.")
    A("- Los caminos son remuestreos por bloques de 21 días de la historia: los intervalos de este informe miden el ruido de ese sorteo, no lo que el mercado puede hacer distinto.\n")
    A("## Archivos\n")
    A("- Plan: `docs/PLAN_2026-12-12_exp20.md` (commit 37ca4c4).")
    A(f"- Script: `research/mine/exp20_50k.py` (`--selftest` para los controles; `--md` rearma este informe desde el JSON). Corrida completa: {n(out['segundos'])} segundos con 2 procesos.")
    A("- Resultados: `research/mine/exp20_50k.json` (todas las configuraciones, las tres lecturas de precio, controles, intervalos y estabilidad).")
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    open(path, "w", encoding="utf-8").write("\n".join(L) + "\n")


if __name__ == "__main__":
    jobs = int(sys.argv[sys.argv.index("--jobs") + 1]) if "--jobs" in sys.argv else 2
    if "--selftest" in sys.argv:
        t0 = time.time(); cand, ctl, PP, EQ, EXT = compute(1000, jobs, "check"); S = controls(cand, ctl); S["C"] = hand_prices(); S["segundos"] = round(time.time() - t0, 1)
        print(json.dumps(S, indent=1, ensure_ascii=False)); sys.exit(0 if S["todos_ok"] and S["C"]["ok"] else 1)
    if "--md" in sys.argv: out = json.load(open(JS))
    else:
        out = run(1000, jobs); json.dump(out, open(JS, "w"), indent=1, ensure_ascii=False); out = json.load(open(JS))
    print(json.dumps({k: {q: w for q, w in v.items() if q != "por_cuenta"} if isinstance(v, dict) else v for k, v in out["controles"].items()}, ensure_ascii=False))
    print(json.dumps({k: v for k, v in out["veredicto"].items() if k not in ("condicionales", "con_cupones", "por_cuenta")}, indent=1, ensure_ascii=False)[:5000])
    if "por_cuenta" in out["veredicto"] and "mc" in out:
        write_md(out, MD); print("escrito", os.path.normpath(MD))
