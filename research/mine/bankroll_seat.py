"""bankroll_seat.py (2026-12-12): una sola plaza con una caja inicial limitada.

Pregunta: con B dólares propios para pagar evaluaciones, ¿cuántas veces la caja se agota antes de que la plaza se pague sola, y
qué queda a 12 meses? Reusa objective.seat_flow (flujo de caja diario de la plaza: fee al comprar cada eval, activación, 90 % de
cada retiro) sobre los mismos caminos bootstrap de 252 días hábiles que la línea de base (bloques de 21 días), con los tres edges
de prop_wf.HC (completo, −35 %, cero). No cambia ninguna regla de eval ni de fondeada.

Caja: arranca en B; cada día suma el flujo de la plaza. Si un día la caja queda < 0 (no alcanza para la eval que toca), la plaza
se da por terminada el día anterior: el resultado es lo cobrado menos lo gastado hasta ahí. "Ruina" = eso pasó dentro de los 12 meses.
Precio de la eval: el de lista (el cupón se informa aparte).

Run (desde research/mine): python3 bankroll_seat.py [B=1000] [NB=1000]  -> bankroll_seat.json
"""
import os, sys, json, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)

SEATS = {  # nombre: firma, política de eval, mix, política de fondeada, fee cupón, fee lista (integ_paired.py CFG)
    "Lucid Flex 150K 6c/3c": ("LucidFlex150K", (0, 6, 6, 0, 0, 0, 0), (0, 4), (3, 1687, 0, 6000, 0), 215.0, 285.0),
    "Lucid Flex 50K 2c/1c":  ("LucidFlex50K", (0, 2, 2, 0, 0, 0, 0), (0, 4), (1, 1000, 0, 4000, 0), 105.2, 146.0),
    "Lucid Flex 50K 1x8/1c": ("LucidFlex50K", (0, 1, 1, 0, 0, 0, 0), (0, 8), (1, 1000, 0, 4000, 0), 105.2, 146.0),   # = preset Lucid50K con Contracts 1
    "Lucid Pro 50K 4c/1c":   ("LucidPro50K", (0, 4, 4, 0, 0, 0, 0), (0, 4), (1, 1000, 1000, 2000, 0), 115.4, 192.0),
    "MFFU Rapid 50K 1x8":    ("MFFU50K", (0, 1, 1, 0, 0, 0, 0), (0, 8), (1, 2000, 0, 4100, 0), 157.0, 157.0),
}
EDGE = {0.0: "completo", 0.35: "menos_35", 1.0: "cero"}


def with_bankroll(flow, B):
    """Resultado a fin de camino con caja inicial B, y si hubo ruina. flow: flujo diario de la plaza sin límite de caja."""
    cash = B + np.cumsum(flow)
    bad = np.nonzero(cash < -1e-9)[0]
    if not len(bad):
        return float(flow.sum()), False, float(-min(0.0, np.cumsum(flow).min()))
    i = int(bad[0])
    return float(flow[:i].sum()), True, float(-min(0.0, np.cumsum(flow[:i]).min())) if i else 0.0


def main(B=1000.0, NB=1000):
    import objective as O
    P = O.P
    days, M, FU, PER = O.setup(); H = O.H; out = {"B": B, "NB": NB, "plazas": {}}; t0 = time.time()
    for hc in P.HC:
        Hm = {m: P.haircut(days, M[m][2], hc) for m in ((0, 4), (0, 8))}
        for per, ii in PER.items():
            rng = np.random.default_rng(20261212)                # mismos caminos para todas las plazas de un (edge, período)
            paths = [P.boot_idx(ii[0], ii[-1] + 1, H, rng) for _ in range(NB)]
            for name, (firm, pe, mix, pf, fc, fl) in SEATS.items():
                F = P.FIRMS[firm]
                A = dict(ep=P.ep_of(F, pe), mix=mix, fee=fl, tiers=FU.tiers(hc, firm, pf), act=float(F.get("act", 0.0)), Hh=Hm[mix])
                net = np.zeros(NB); free = np.zeros(NB); ruin = np.zeros(NB, bool); need = np.zeros(NB); first = np.full(NB, np.nan); nev = np.zeros(NB)
                for b, bi in enumerate(paths):
                    flow = np.zeros(H); mtm = np.zeros(H); ev = np.zeros((O.MAXEV, 5))
                    nev[b] = O.run_seat(M, A, bi, 0, H, flow, mtm, ev)
                    free[b] = flow.sum(); need[b] = -min(0.0, np.cumsum(flow).min())
                    net[b], ruin[b], _ = with_bankroll(flow, B)
                    pos = np.nonzero(flow > 0)[0]
                    if len(pos) and (not ruin[b] or pos[0] < np.nonzero(B + np.cumsum(flow) < -1e-9)[0][0]): first[b] = pos[0] + 1
                paid = ~np.isnan(first)
                r = dict(fee_lista=fl, fee_cupon=fc,
                         P_ruina=100 * float(ruin.mean()), P_cobra_en_12m=100 * float(paid.mean()),
                         dias_al_primer_cobro_med=float(np.nanmedian(first)) if paid.any() else None,
                         neto_12m_med=float(np.median(net)), neto_12m_p10=float(np.percentile(net, 10)), neto_12m_p90=float(np.percentile(net, 90)),
                         neto_12m_media=float(net.mean()), P_anio_neg=100 * float((net < 0).mean()),
                         sin_limite_med=float(np.median(free)), caja_necesaria_med=float(np.median(need)), caja_necesaria_p90=float(np.percentile(need, 90)),
                         caja_necesaria_p95=float(np.percentile(need, 95)), evals_anio=float(nev.mean()))
                out["plazas"][f"{name} | {EDGE[hc]} | {per}"] = r
                print(f"{time.time()-t0:5.0f}s {name:22s} {EDGE[hc]:9s} {per}  ruina {r['P_ruina']:5.1f}%  cobra {r['P_cobra_en_12m']:5.1f}%  1er cobro día {r['dias_al_primer_cobro_med'] or float('nan'):5.0f}  "
                      f"neto 12m med {r['neto_12m_med']:8.0f} p10 {r['neto_12m_p10']:8.0f} p90 {r['neto_12m_p90']:8.0f}  P(año<0) {r['P_anio_neg']:5.1f}%  "
                      f"caja necesaria med {r['caja_necesaria_med']:5.0f} p90 {r['caja_necesaria_p90']:5.0f} p95 {r['caja_necesaria_p95']:5.0f}  evals/año {r['evals_anio']:.1f}", flush=True)
    json.dump(out, open(os.path.join(HERE, "bankroll_seat.json"), "w"), indent=1)
    return out


if __name__ == "__main__":
    main(float(sys.argv[1]) if len(sys.argv) > 1 else 1000.0, int(sys.argv[2]) if len(sys.argv) > 2 else 1000)
