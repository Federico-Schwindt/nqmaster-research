"""Pregunta 1, segunda parte: mi re-implementación contra el MOTOR del 20 camino por camino y día por día (cobros y compras), y la explicación,
hasta el camino y el día, de la única diferencia (lectura literal de Lucid Flex sin la condición 'saldo por encima del que dejó el último retiro').
Correr desde base/research/mine."""
import os, sys, json
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import reimpl as RI
os.chdir(RI.MINE); sys.path.insert(0, RI.MINE)
import exp20_50k as X20
X = X20.X
E, O, P, days, M, FU, PER = X20._setup(); Hh_of = lambda hc: P.haircut(days, M[X.MIX][2], hc)
C = {c["id"]: c for c in X20.candidates()}
EVN = np.load(os.path.join(HERE, "reimpl_events.npz"))
tot = dict(celdas=0, caminos=0, dias=0, dif_cobros=0, dif_compras=0, max_dif_cobro=0.0)
lit = {}
for hc, en in RI.EDGES.items():
    Hh = Hh_of(hc)
    for per in ("T1", "T2"):
        paths = X.paths_of(P, PER[per], O.H, RI.NB); mine = RI.make_paths(RI.periods(np.asarray(days))[per])
        assert all(np.array_equal(a, b) for a, b in zip(paths, mine)), "caminos distintos"
        key = f"{en} | {per}"
        for name, cfg in RI.CONFIGS.items():
            c = C[cfg["id"]]; pay, cnt, nev, _ = X.sim(P, M, FU, hc, Hh, c, paths, O.H)
            buy_e = (cnt[:, 0] * 1 + cnt[:, 1] * 2 + cnt[:, 2] * 3).astype(np.int8)          # 1 primera, 2 nueva, 3 reset (como guarda reimpl)
            for vn in ("", "+ganancia_ciclo") if cfg["fund"][0] == "lucid" else ("",):
                PAY = EVN[f"{name}{vn}|{key}|pay"]; BUY = EVN[f"{name}{vn}|{key}|buy"]
                dp = np.abs(PAY - pay) > 1e-9; db = BUY != buy_e
                if vn == "" and cfg["fund"][0] == "lucid":
                    lit[f"{name}|{key}"] = dict(caminos_con_dif=int((dp.any(axis=1) | db.any(axis=1)).sum()), primer_camino=int(np.argmax(dp.any(axis=1))) if dp.any() else None,
                                                primer_dia=int(np.argmax(dp[np.argmax(dp.any(axis=1))])) if dp.any() else None)
                    continue
                tot["celdas"] += 1; tot["caminos"] += len(paths); tot["dias"] += PAY.size; tot["dif_cobros"] += int(dp.sum()); tot["dif_compras"] += int(db.sum())
                tot["max_dif_cobro"] = max(tot["max_dif_cobro"], float(np.abs(PAY - pay).max()))
print("MI IMPLEMENTACIÓN (con la condición de ganancia del ciclo en Lucid) contra el motor, día por día:", json.dumps(tot))
print("\nLECTURA LITERAL de Lucid Flex (sin 'saldo > el que dejó el último retiro') contra el motor: caminos con alguna diferencia")
for k, v in lit.items(): print("  ", k, v)

# explicación hasta el camino y el día: base25, menos_35 | T1
def trace_lucid(rows, path, s, n, D, qual, capw, cushion_cap, ask, cycle_profit):
    (loC, clC), (loF, clF) = rows; bal = 0.0; peak = 0.0; locked = False; cyc = 0.0; q = 0; log = []
    for d in range(s, n):
        t = path[d]; floor = 100.0 if (locked or peak >= D + 100.0) else peak - D; capped = (bal - floor) < cushion_cap
        lo = loC[t] if capped else loF[t]; cl = clC[t] if capped else clF[t]
        if bal + lo <= floor: log.append((d, "QUIEBRE", round(bal, 2), round(floor, 2))); return log
        bal += cl; peak = max(peak, bal)
        if cl >= qual: q += 1
        if q >= 5 and bal >= ask:
            w = min(capw, 0.5 * bal)
            if cycle_profit and not bal - cyc > 0:
                log.append((d, "NO PIDE (saldo %.2f <= %.2f que dejó el último retiro; días que califican %d)" % (bal, cyc, q), round(bal, 2), round(floor, 2))); continue
            if w >= 500.0:
                log.append((d, "RETIRO %.2f (cobra %.2f); saldo antes %.2f, dejó el anterior %.2f" % (w, 0.9 * w, bal, cyc), round(bal - w, 2), round(floor, 2)))
                bal -= w; q = 0; locked = True; cyc = bal
                if sum("RETIRO" in x[1] for x in log) >= 5: return log
    return log

for name in ("base25", "lucid50_2c"):
    key = "menos_35 | T1"; info = lit[f"{name}|{key}"]; b = info["primer_camino"]; cfg = RI.CONFIGS[name]
    if b is None: continue
    path = X.paths_of(P, PER["T1"], O.H, RI.NB)[b]; rows = RI.day_rows(M, np.asarray(days), 0.35, cfg["capmix"]); fk = cfg["fund"][1]
    LOW, CL, FIN = M[(0, 4)]; ED = RI.EvalData(LOW, CL, RI.haircut(np.asarray(days), FIN, 0.35), cfg["k"], cfg["G"])
    # ubicar la cuenta fondeada que contiene el primer día distinto
    S = RI.seat(ED, cfg["ev"], lambda p, s, n: RI.fund_lucid(rows, p, s, n, **fk, cycle_profit=True), path)
    acct = [a for a in S[2] if a[0] <= info["primer_dia"] <= a[1]][0]
    print(f"\n{name} | {key}: camino {b}, primer día distinto {info['primer_dia']} (fecha {int(days[path[info['primer_dia']]])}); cuenta fondeada que empieza el día {acct[0]}")
    for lab, cp in (("motor (con la condición)", True), ("texto del plan (sin la condición)", False)):
        print("  ", lab)
        for x in trace_lucid(rows, path, acct[0], O.H, fk["D"], fk["qual"], fk["capw"], fk["cushion_cap"], fk["ask"], cp):
            if x[0] <= info["primer_dia"] + 12: print("      día", x[0], x[1], "| saldo después", x[2], "| piso", x[3])
