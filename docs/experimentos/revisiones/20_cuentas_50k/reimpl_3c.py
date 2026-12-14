"""Pregunta 4, complemento: el veredicto depende de que la mejor de 2020-22 (FundedNext Flex 3c corte 900 pide apenas puede, 50,3 %) quede a 2,0 puntos o menos
de la mejor Lucid 50K elegible (49,8 %). Re-implementación independiente de esa configuración de 3 contratos y de sus vecinas. Correr desde base/research/mine."""
import os, sys, json
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import reimpl as RI
os.chdir(RI.MINE)
days, M = RI.load(); PER = RI.periods(days); LOW, CL, FIN = M[(0, 4)]
pub = json.load(open(RI.REPO + "/research/mine/exp20_50k.json"))["candidatos"]
CF = {"FundedNext Flex 50K ($74,99) | eval 3c | corte 900 | pide apenas puede": (3, 900.0, 0.0), "FundedNext Flex 50K ($74,99) | eval 3c | corte 750 | pide apenas puede": (3, 750.0, 0.0),
      "FundedNext Flex 50K ($74,99) | eval 2c | corte 750 | pide apenas puede": (2, 750.0, 0.0), "FundedNext Flex 50K ($74,99) | eval 2c | corte 900 | pide con 750": (2, 900.0, 750.0),
      "FundedNext Flex 50K ($74,99) | eval 1c | corte 900 | pide apenas puede": (1, 900.0, 0.0)}
ev = dict(T=2500.0, D=1500.0, cons=0.4, mind=1); worst = 0.0
for hc, en in ((0.0, "completo"), (0.35, "menos_35")):
    h = RI.haircut(days, FIN, hc); rows = RI.day_rows(M, days, hc, (300, 4))
    for per, ii in PER.items():
        paths = RI.make_paths(ii); key = f"{en} | {per}"
        for cid, (k, G, ask) in CF.items():
            ED = RI.EvalData(LOW, CL, h, k, G)
            S = [RI.seat(ED, ev, lambda p, s, n: RI.fund_fn(rows, p, s, n, lock_on_pay=True, ask=ask), p) for p in paths]
            m = RI.metrics([RI.value(b, p, RI.price_fn_flex) for b, p, _ in S], [len(b) for b, _, _ in S]); r = pub[cid]["r"]["principal"][key]
            d = max(abs(m[q] - r[q]) for q in ("p22", "p44", "p66", "P_ruina", "neto_med", "neto_p10", "neto_media", "P_anio_neg", "evals_anio")); worst = max(worst, d)
            print(f"{key:14s} {cid.split(' | ', 1)[1]:40s} p44 {m['p44']:5.1f} ({r['p44']:5.1f}) caja {m['P_ruina']:5.1f} ({r['P_ruina']:5.1f}) neto {m['neto_med']:7.0f} ({r['neto_med']:7.0f}) maxdif {d:.3g}", flush=True)
print("diferencia máxima en 9 métricas x", len(CF), "configuraciones x 4 celdas:", worst)
