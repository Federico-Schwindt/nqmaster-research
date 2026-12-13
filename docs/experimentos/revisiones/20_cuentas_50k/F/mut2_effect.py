"""Hallazgo F: efecto numérico de mut2 (todas las compras de FundedNext Flex a $74,99) sobre la FundedNext 2c, desde los eventos de reimpl.
Si el efecto es chico, que ningún control lo detecte es esperable; igual se propone un control barato."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + "/../D")
import robust as R   # noqa: imprime robust.py al importarse; la salida útil es la de abajo
print("\n\n===== mut2: FN 2c con promo en todas las compras ($74,99) contra lo publicado")
for edge in ("menos_35", "completo", "cero"):
    for per in ("T1", "T2"):
        key = f"{edge} | {per}"; P, B = R.ev("fn2c", key)
        a, _ = R.run(P, B, R.promo); b, _ = R.run(P, B, R.flat(74.99))
        print(f"{key:16s} publicado: p44 {a['p44']:.1f} caja {a['caja']:.1f} neto {a['neto']:.0f} | todas a 74,99: p44 {b['p44']:.1f} caja {b['caja']:.1f} neto {b['neto']:.0f} | Δcaja {b['caja'] - a['caja']:+.1f} Δneto {b['neto'] - a['neto']:+.0f}")
