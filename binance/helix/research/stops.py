"""Anexo G del protocolo: stop de catástrofe por posición sobre la manga aceptada.

    python3 -m helix.research.stops

La regla, la grilla y el criterio están en research/PROTOCOLO.md y se escribieron antes de correr esto.
"""
from __future__ import annotations

import json
import sys

import numpy as np

from ..config import DATA_DIR, RESULTS_DIR
from . import protocol as P
from .engine import CostModel, metrics, simulate
from .steps import StepPanel, build_steps
from .universe import liquidity, universe

GRID = (0.30, 0.50, 1.00)
TOL = 0.05


class HourlyExit:
    """Precio de salida = cierre de la primera vela de 1 h que tocó el nivel dentro del período."""

    def __init__(self, sp: StepPanel, data_dir=None):
        self.sp, self.dir, self._c = sp, (data_dir or DATA_DIR) / "um_1h", {}

    def _bars(self, sym: str):
        if sym not in self._c:
            z = np.load(self.dir / f"{sym}.npz")
            self._c[sym] = (z["t"], z["h"], z["l"], z["c"])
        return self._c[sym]

    def __call__(self, r: int, i: int, x: float, is_short: bool) -> float | None:
        t, h, l, c = self._bars(self.sp.sym[i])
        a, b = int(np.searchsorted(t, self.sp.t[r])), int(np.searchsorted(t, self.sp.t[r + 1]))
        ref = float(self.sp.px[r, i])
        k = np.flatnonzero(h[a:b] >= ref * (1.0 + x)) if is_short else np.flatnonzero(l[a:b] <= ref * (1.0 - x))
        return float(c[a + k[0]]) if len(k) else None


def run(cid: str) -> dict:
    sp = build_steps(24, 0, 0)
    med, rank = liquidity(sp)
    ctx = {"rank": rank, "med": med, "U": {n: universe(sp, n, med=med) for n in (10, 20, 40)}, "pred": {}}
    W = P.weights({c["id"]: c for c in P.grid()}[cid], sp, ctx)
    per = P.periods(sp)
    ex = HourlyExit(sp)
    rows: dict[str, dict] = {}
    for x in (0.0,) + GRID:
        res = simulate(sp, W, rank, CostModel(), band=P.BAND, stop=x, stop_exit=ex)
        st = res.meta["stops"]
        row = {}
        for k, (a, b) in per.items():
            m = metrics(res, a, b)
            n = sum(1 for (t, *_rest) in st if sp.t[a] <= t < sp.t[min(b, len(sp.t) - 1)])
            row[k] = {**{q: m[q] for q in ("sharpe", "cagr", "maxdd", "worst_day", "worst_month", "cost_yr")}, "stops": n}
        row["cortos"] = sum(1 for (_t, _i, w, _r) in st if w < 0)
        row["largos"] = sum(1 for (_t, _i, w, _r) in st if w > 0)
        rows[f"{x:g}"] = row
    base = rows["0"]
    pick = max(GRID, key=lambda x: rows[f"{x:g}"]["IS"]["sharpe"])
    r = rows[f"{pick:g}"]
    checks = {"1_is": bool(r["IS"]["sharpe"] >= base["IS"]["sharpe"] - TOL), "2_oos": bool(r["OOS"]["sharpe"] >= base["OOS"]["sharpe"] - TOL),
              "3_peor_dia_oos": bool(r["OOS"]["worst_day"] > base["OOS"]["worst_day"])}
    return {"config": cid, "grid": rows, "pick": pick, "checks": checks, "accepted": all(checks.values())}


def main() -> int:
    res = json.loads((RESULTS_DIR / "results.json").read_text())
    acc = [s["pick"] for s in res["selection"].values() if s["accepted"] and not s["pick"].startswith("C2")]
    if not acc:
        print("no hay manga direccional aceptada")
        return 1
    out = run(acc[0])
    res.setdefault("extra", {})["stop"] = out
    (RESULTS_DIR / "results.json").write_text(json.dumps(res, indent=1, ensure_ascii=False, default=float))
    for x, row in out["grid"].items():
        print(f"X={x:>4}  IS Sharpe {row['IS']['sharpe']:.3f} CAGR {row['IS']['cagr']:+.1%} DD {row['IS']['maxdd']:.1%} peor día {row['IS']['worst_day']:.2%} stops {row['IS']['stops']:3d}"
              f" | OOS Sharpe {row['OOS']['sharpe']:.3f} CAGR {row['OOS']['cagr']:+.1%} DD {row['OOS']['maxdd']:.1%} peor día {row['OOS']['worst_day']:.2%} stops {row['OOS']['stops']:3d}"
              f" | cortos {row['cortos']} largos {row['largos']}")
    print("elegido en IS:", out["pick"], out["checks"], "ACEPTADO" if out["accepted"] else "no aceptado")
    return 0


if __name__ == "__main__":
    sys.exit(main())
