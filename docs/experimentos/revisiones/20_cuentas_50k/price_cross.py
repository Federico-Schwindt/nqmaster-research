"""Pregunta 5, complemento: a qué precio único de la eval la FundedNext Flex 2c (corte 900, pide apenas puede) deja de tener menos caja agotada que la base a $97
y que la base con cupón ($67,90), con −35 %. Usa solo los eventos de la re-implementación (reimpl_events.npz)."""
import os
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); EVN = np.load(os.path.join(HERE, "reimpl_events.npz")); B0 = 1000.0


def ruin_net(pay, buy, price):
    flow = pay - price * (buy > 0); cash = B0 + np.cumsum(flow, axis=1); bad = cash < -1e-9; ruin = bad.any(axis=1)
    lim = np.where(ruin, bad.argmax(axis=1), flow.shape[1]); live = np.arange(flow.shape[1])[None, :] < lim[:, None]
    return 100 * ruin.mean(), float(np.median(np.where(live, flow, 0.0).sum(axis=1)))


for per in ("T1", "T2"):
    key = f"menos_35 | {per}"; pf, bf = EVN[f"fn2c|{key}|pay"], EVN[f"fn2c|{key}|buy"]; pb, bb = EVN[f"base25+ganancia_ciclo|{key}|pay"], EVN[f"base25+ganancia_ciclo|{key}|buy"]
    r97, n97 = ruin_net(pb, bb, 97.0); r68, n68 = ruin_net(pb, bb, 67.90)
    tab = {p: ruin_net(pf, bf, float(p)) for p in range(60, 151)}
    c97 = max(p for p, (r, _) in tab.items() if r < r97); c68 = max([p for p, (r, _) in tab.items() if r < r68] or [0])
    c25 = max(p for p, (r, _) in tab.items() if r <= 25.0)
    print(f"{key}: base a $97 caja agotada {r97:.1f} % (neto {n97:.0f}); base con cupón {r68:.1f} % (neto {n68:.0f})")
    print(f"   FundedNext 2c a precio único: " + "; ".join(f"${p}: {tab[p][0]:.1f} % (neto {tab[p][1]:.0f})" for p in (65, 70, 75, 80, 85, 90, 95, 97, 100, 110, 125, 142)))
    print(f"   precio único más alto con menos caja agotada que la base a $97: ${c97}; que la base con cupón: ${c68}; con caja agotada <= 25 %: ${c25}")
