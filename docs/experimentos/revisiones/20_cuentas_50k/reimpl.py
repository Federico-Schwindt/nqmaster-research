"""Revisión del experimento 20 — re-implementación independiente (pregunta 1).

Escrita desde el TEXTO del plan (docs/PLAN_2026-12-12_exp20.md) y del relevamiento (propfirms_2026-12-12.md). No llama a race / fund18 /
seat18 / flows20 / per_path / stats. Del repo solo usa la capa de DATOS (objective.setup + exp12_fast_payout.add_mix: las matrices de
P&L por minuto de cada mezcla) y, al final y aparte, el motor del 20 para comparar camino por camino.

Uso: python3 reimpl.py  -> reimpl_out.json, reimpl_events.npz
"""
import os, sys, json, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = "/home/user/nqmaster-research"
MINE = os.path.join(HERE, "base", "research", "mine")          # copia; solo datos y comparación final
os.environ.setdefault("NQ_SCRATCH", REPO + "/research/tmp/scratch")
H = 252; NB = 1000; SEED = 20261212; B0 = 1000.0
EDGES = {0.0: "completo", 0.35: "menos_35", 1.0: "cero"}
BIG = 10 ** 9


# ------------------------------------------------------------------ datos y caminos
def load():
    sys.path.insert(0, MINE)
    import objective as O, exp12_fast_payout as E
    days, M, FU, PER = O.setup(); E.add_mix(O.P, M, 150, 4)
    return np.asarray(days), M


def periods(days):
    t1 = np.nonzero(days < 20230101)[0]; t2 = np.nonzero((days >= 20230101) & (days < 20261001))[0]
    return {"T1": t1, "T2": t2}


def haircut(days, fin, hc):
    a = days < 20230101
    return np.where(a, hc * fin[a].mean(), hc * fin[~a].mean())


def make_paths(ii):
    rng = np.random.default_rng(SEED); lo = int(ii[0]); hi = int(ii[-1]) + 1; out = []
    for _ in range(NB):
        st = rng.integers(lo, hi - 21, H // 21 + 2)
        out.append(np.concatenate([np.arange(s, s + 21) for s in st])[:H].astype(np.int64))
    return out


# ------------------------------------------------------------------ eval (minuto a minuto)
class EvalData:
    """P&L acumulado del día por minuto para k contratos con el recorte de edge: cierre del minuto, mínimo corrido y minuto del corte de ganancia."""
    def __init__(s, LOW, CL, h, k, G):
        s.A = k * (CL - h[:, None]); s.RM = np.minimum.accumulate(k * (LOW - h[:, None]), axis=1); nm = CL.shape[1]
        hit = s.A >= G
        s.last = np.where(hit.any(axis=1), hit.argmax(axis=1), nm - 1) if G > 0 else np.full(len(CL), nm - 1)


def run_eval(ED, path, s, n, T, D, cons, mind, lock=100.0):
    """Texto del plan: piso = pico de cierres - D, trabado en +lock cuando el pico llega a D + lock. Objetivo del minuto = max(T, mejor día / cons),
    con el día en curso contando como mejor día. En el minuto: primero quiebre, después aprobación, después corte. Mínimo de días: espera sin operar."""
    bal = 0.0; peak = 0.0; best = -np.inf
    for d in range(s, n):
        t = path[d]; floor = lock if peak >= D + lock else peak - D
        e = ED.last[t] + 1; a = ED.A[t, :e]; rm = ED.RM[t, :e]
        x = floor - bal
        jb = int(np.argmax(rm <= x)) if rm[-1] <= x else BIG
        target = np.maximum(T, np.maximum(best, a) / cons)
        okp = bal + a >= target
        jp = int(np.argmax(okp)) if okp.any() else BIG
        if jb < BIG and jb <= jp: return -1, d
        if jp < BIG: return 1, max(d, s + mind - 1)
        g = a[-1]; bal += g; best = max(best, g); peak = max(peak, bal)
    return 0, n


# ------------------------------------------------------------------ fondeada (día a día)
def day_rows(M, days, hc, capmix):
    """(mínimo del día, cierre del día) a 1 contrato: fila con tope de riesgo (mezcla capmix) y fila sin tope (mezcla (0,4)). Recorte de edge de cada mezcla."""
    out = []
    for mix in (capmix, (0, 4)):
        LOW, CL, FIN = M[mix]; h = haircut(days, FIN, hc)
        out.append((np.minimum(LOW.min(axis=1), FIN) - h, FIN - h))
    return out


def fund_fn(rows, path, s, n, *, D=1500.0, lock=100.0, lock_on_pay=True, cushion_cap=750.0, qual=200.0, nqual=5, minprof=500.0, frac=0.5, capw=1500.0,
            minw=250.0, split=0.95, maxpay=5, ask=0.0):
    """FundedNext Flex 50K (relevamiento 3.3 + plan): 5 días >= $200 por ciclo, ganancia del ciclo >= $500, retiro min($1.500, 50 % de la ganancia), mínimo $250,
    reparto 95 %, termina en el quinto retiro. Lectura dura: el piso se traba en +100 al primer retiro."""
    (loC, clC), (loF, clF) = rows; bal = 0.0; peak = 0.0; locked = False; cyc = 0.0; q = 0; pays = []
    for d in range(s, n):
        t = path[d]; floor = lock if (locked or peak >= D + lock) else peak - D
        capped = (bal - floor) < cushion_cap
        lo = loC[t] if capped else loF[t]; cl = clC[t] if capped else clF[t]
        if bal + lo <= floor: return pays, "bust", d
        bal += cl; peak = max(peak, bal)
        if cl >= qual: q += 1
        w = min(capw, frac * bal)
        if q >= nqual and bal - cyc >= minprof and w >= max(minw, min(ask, capw)):
            bal -= w; pays.append((d, split * w)); cyc = bal; q = 0
            if lock_on_pay: locked = True
            if len(pays) >= maxpay: return pays, "done", d
    return pays, "open", n


def fund_lucid(rows, path, s, n, *, D, qual, capw, cushion_cap, ask, maxpay=5, cycle_profit=False):
    """Lucid Flex (relevamiento 3.1 + plan): 5 días >= qual; min(capw, 50 % de la ganancia), mínimo $500; 90 %; 5 retiros; el piso se traba al cobrar;
    pide con saldo >= ask. cycle_profit=True agrega la condición 'saldo por encima del que dejó el último retiro' (no está en el texto del plan)."""
    (loC, clC), (loF, clF) = rows; bal = 0.0; peak = 0.0; locked = False; cyc = 0.0; q = 0; pays = []
    for d in range(s, n):
        t = path[d]; floor = 100.0 if (locked or peak >= D + 100.0) else peak - D
        capped = (bal - floor) < cushion_cap
        lo = loC[t] if capped else loF[t]; cl = clC[t] if capped else clF[t]
        if bal + lo <= floor: return pays, "bust", d
        bal += cl; peak = max(peak, bal)
        if cl >= qual: q += 1
        if q >= 5 and bal >= ask and (not cycle_profit or bal - cyc > 0):
            w = min(capw, 0.5 * bal)
            if w >= 500.0:
                bal -= w; pays.append((d, 0.9 * w)); q = 0; locked = True; cyc = bal
                if len(pays) >= maxpay: return pays, "done", d
    return pays, "open", n


# ------------------------------------------------------------------ plaza: eval -> fondeada -> eval nueva
def seat(ED, evp, fund, path):
    """Devuelve compras [(día, tipo)] con tipo 0 primera, 1 nueva después de una fondeada, 2 reset después de quebrar la eval; cobros [(día, $)];
    y el registro de cada cuenta fondeada (día de inicio, fin, motivo, retiros)."""
    i = 0; kind = 0; buys = []; pays = []; accts = []
    while i < H:
        buys.append((i, kind))
        r, j = run_eval(ED, path, i, H, **evp)
        if r == -1: i = j + 1; kind = 2; continue
        if r == 0: break
        p, why, dl = fund(path, j + 1, H)
        pays += p; accts.append((j + 1, dl, why, len(p)))
        if why == "open": break
        i = dl + 1; kind = 1
    return buys, pays, accts


def price_flat(p):
    return lambda n, kind: p


def price_fn_flex(n, kind):                       # relevamiento 3.3: $74,99 las dos primeras compras; después $84,99 la nueva y $82,99 el reset
    return 74.99 if n < 2 else (82.99 if kind == 2 else 84.99)


def value(buys, pays, price, scale=1.0):
    """Caja limitada: la plaza se detiene el primer día en que la caja no alcanza. Devuelve (día del primer cobro 1..H o inf, neto, caja agotada, gastado en evals)."""
    flow = np.zeros(H)
    for n, (d, kind) in enumerate(buys): flow[d] -= price(n, kind)
    for d, v in pays: flow[d] += scale * v
    cash = B0; first = np.inf; spent = 0.0
    for d in range(H):
        f = flow[d]
        if f == 0.0: continue
        if cash + f < -1e-9: return first, cash - B0, True, spent
        cash += f
        if f < 0: spent -= f
        if f > 0 and not np.isfinite(first): first = d + 1.0
    return first, cash - B0, False, spent


def metrics(V, nev):
    first = np.array([v[0] for v in V]); net = np.array([v[1] for v in V]); ruin = np.array([v[2] for v in V]); spent = np.array([v[3] for v in V])
    return dict(p22=100 * float((first <= 22).mean()), p44=100 * float((first <= 44).mean()), p66=100 * float((first <= 66).mean()), P_ruina=100 * float(ruin.mean()),
                neto_med=float(np.median(net)), neto_p10=float(np.percentile(net, 10)), neto_media=float(net.mean()), P_anio_neg=100 * float((net < 0).mean()),
                evals_anio=float(np.mean(nev)), gasto_evals_media=float(spent.mean()), gasto_evals_med=float(np.median(spent)))


CONFIGS = {
    "fn2c": dict(id="FundedNext Flex 50K ($74,99) | eval 2c | corte 900 | pide apenas puede", k=2, G=900.0, ev=dict(T=2500.0, D=1500.0, cons=0.4, mind=1), capmix=(300, 4),
                 fund=("fn", dict(lock_on_pay=True, ask=0.0)), price=price_fn_flex),
    "fn2c_blanda": dict(id="FundedNext Flex 50K ($74,99) [piso sin trabar al cobrar] | eval 2c | corte 900 | pide apenas puede", k=2, G=900.0, ev=dict(T=2500.0, D=1500.0, cons=0.4, mind=1),
                        capmix=(300, 4), fund=("fn", dict(lock_on_pay=False, ask=0.0)), price=price_fn_flex),
    "lucid50_2c": dict(id="Lucid Flex 50K sin límite, 40 % ($177) | eval 2c | corte 1080 | pide con 1000", k=2, G=1080.0, ev=dict(T=3000.0, D=2000.0, cons=0.4, mind=3), capmix=(300, 4),
                       fund=("lucid", dict(D=2000.0, qual=150.0, capw=2000.0, cushion_cap=1000.0, ask=1000.0)), price=price_flat(177.0)),
    "base25": dict(id="Lucid Flex 25K (c) $97 sin límite, 40 % | eval 1c | corte 450", k=1, G=450.0, ev=dict(T=1250.0, D=1000.0, cons=0.4, mind=3), capmix=(150, 4),
                   fund=("lucid", dict(D=1000.0, qual=100.0, capw=1000.0, cushion_cap=500.0, ask=1000.0)), price=price_flat(97.0)),
}


def main():
    t0 = time.time(); days, M = load(); PER = periods(days); LOW, CL, FIN = M[(0, 4)]
    print("datos", len(days), {k: (int(v[0]), int(v[-1]), len(v)) for k, v in PER.items()}, "CL[:, -1] == FIN:", bool(np.array_equal(CL[:, -1], FIN)),
          "max|CL[:,-1]-FIN|", float(np.abs(CL[:, -1] - FIN).max()), flush=True)
    pub = json.load(open(REPO + "/research/mine/exp20_50k.json"))["candidatos"]
    OUT = {}; EV = {}
    for hc, en in EDGES.items():
        h = haircut(days, FIN, hc)
        for per, ii in PER.items():
            paths = make_paths(ii); key = f"{en} | {per}"
            for name, c in CONFIGS.items():
                ED = EvalData(LOW, CL, h, c["k"], c["G"]); rows = day_rows(M, days, hc, c["capmix"]); kind, fk = c["fund"]
                variants = {"": {}} if kind == "fn" else {"": {}, "+ganancia_ciclo": dict(cycle_profit=True)}
                for vn, extra in variants.items():
                    f = (lambda p, s, n: fund_fn(rows, p, s, n, **fk)) if kind == "fn" else (lambda p, s, n: fund_lucid(rows, p, s, n, **fk, **extra))
                    S = [seat(ED, c["ev"], f, p) for p in paths]
                    V = [value(b, p, c["price"]) for b, p, _ in S]; m = metrics(V, [len(b) for b, _, _ in S])
                    acc = [a for _, _, A in S for a in A]
                    m.update(cuentas_fondeadas_anio=len(acc) / NB, cuentas_5_retiros_anio=sum(a[2] == "done" for a in acc) / NB, quiebres_fondeada_anio=sum(a[2] == "bust" for a in acc) / NB,
                             retiros_anio=sum(a[3] for a in acc) / NB)
                    r = pub[c["id"]]["r"]["principal"][key]
                    m["dif_vs_json"] = {q: m[q] - r[q] for q in ("p22", "p44", "p66", "P_ruina", "neto_med", "neto_p10", "neto_media", "P_anio_neg", "evals_anio")}
                    OUT.setdefault(name + vn, {})[key] = m
                    PAY = np.zeros((NB, H)); BUY = np.zeros((NB, H), np.int8)
                    for b, (bu, pa, _) in enumerate(S):
                        for d, kd in bu: BUY[b, d] = kd + 1
                        for d, v in pa: PAY[b, d] += v
                    EV[f"{name}{vn}|{key}|pay"] = PAY; EV[f"{name}{vn}|{key}|buy"] = BUY
                    print(f"{time.time() - t0:5.0f}s {key:16s} {name + vn:28s} p44 {m['p44']:5.1f} ({r['p44']:5.1f}) ruina {m['P_ruina']:5.1f} ({r['P_ruina']:5.1f}) neto {m['neto_med']:8.0f} ({r['neto_med']:8.0f}) "
                          f"p10 {m['neto_p10']:7.0f} ({r['neto_p10']:7.0f}) evals {m['evals_anio']:5.2f} ({r['evals_anio']:5.2f})  maxdif {max(abs(v) for v in m['dif_vs_json'].values()):.3g}", flush=True)
    json.dump(OUT, open(os.path.join(HERE, "reimpl_out.json"), "w"), indent=1)
    np.savez_compressed(os.path.join(HERE, "reimpl_events.npz"), **EV)
    print("listo", round(time.time() - t0), "s")


if __name__ == "__main__":
    main()
