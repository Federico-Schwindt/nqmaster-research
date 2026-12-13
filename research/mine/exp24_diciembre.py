"""exp24_diciembre.py (2026-12-13): el plan de campaña con precios y reglas de diciembre (parte A) y dos cambios elegidos en T1 (parte B).

Regla pre-registrada: docs/PLAN_2026-12-13_exp24.md (commit 50543a5, escrito antes de calcular T2 de los cambios). Motor: objective.py y
prop_wf.py importados sin tocarlos.

  O    base de octubre: 5 Lucid Flex 150K (reglas del 02, $215) + 3 MFFU Rapid EOD 50K ($157)       -> control R2
  D    base de diciembre: Lucid con consistencia 40 %, 3 días, $379 + MFFU $165
  B1   D con 5 MFFU Rapid EOD 50K con DLL ($1.000 suave, $120) en vez de 3 sin DLL
  B2   D con las Lucid comprando la eval siguiente el día después del 4.º retiro (una fondeada por plaza)
  sensibilidad de A: D con Lucid a $286 (D286) y reglas de octubre con precios de diciembre (O379)

Run (desde research/mine): python3 exp24_diciembre.py        -> exp24_diciembre.json + docs/experimentos/24_plan_diciembre.md
                           python3 exp24_diciembre.py --md   (rearma el informe desde el JSON)
"""
import os, sys, json, time, pickle, numpy as np
from numba import njit
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import objective as O
import prop_wf as P

JS = os.path.join(HERE, "exp24_diciembre.json"); MD = os.path.join(HERE, "..", "..", "docs", "experimentos", "24_plan_diciembre.md")
NB = int(os.environ.get("EXP24_NB", "1000")); H = O.H; L = H + 25; LO_W, HI_W = 20, H; TOL = 1e-6
HCN = {0.0: "completo", 0.35: "menos_35", 1.0: "cero"}
MIXES = ((0, 4), (0, 8), (300, 4))
race = P.race; fund_flow = O.fund_flow

P.FIRMS["LucidFlex150K_dic"] = dict(P.FIRMS["LucidFlex150K"], cons=0.4, mind=3, G=0.9 * 0.4 * 9000.0, fee=379.0)   # como el 22 y el 23
P.FIRMS["MFFU50K_DLL"] = dict(P.FIRMS["MFFU50K"], dll=1000.0, hard=0)
O.SEATS["L150 6c/3c [dic]"] = ("LucidFlex150K_dic", (0, 6, 6, 0, 0, 0, 0), (0, 4), (3, 1687, 0, 6000.0, 0), 379.0, 379.0)
LUC_O, LUC_D, MFF = "L150 6c/3c", "L150 6c/3c [dic]", "MFFU 1x8"
MFFU_FP = (2, 2000.0, 4100.0, 1e9, 1, 0.0, 0.0, 0.0, 0.0, 2000.0)      # Fund.tiers rama "mffu" con la política (1, 2000, 0, 4100, 0)

# clase de plaza -> (nombre en O.SEATS o "MDLL", precio, modo); modo "pre" = eval siguiente tras el 4.º retiro
KINDS = {"L_oct": (LUC_O, 215.0, "std"), "L_dic": (LUC_D, 379.0, "std"), "L_dic286": (LUC_D, 286.0, "std"), "L_oct379": (LUC_O, 379.0, "std"),
         "L_pre": (LUC_D, 379.0, "pre"), "M_oct": (MFF, 157.0, "std"), "M_dic": (MFF, 165.0, "std"), "M_dll": ("MDLL", 120.0, "std"),
         "M_dic_lista": (MFF, 275.0, "std"), "M_dll_lista": ("MDLL", 200.0, "std")}
CONF = {"O": [("L_oct", 5), ("M_oct", 3)], "D": [("L_dic", 5), ("M_dic", 3)], "B1": [("L_dic", 5), ("M_dll", 5)], "B2": [("L_pre", 5), ("M_dic", 3)],
        "D286": [("L_dic286", 5), ("M_dic", 3)], "O379": [("L_oct379", 5), ("M_dic", 3)],
        "D_lista": [("L_dic", 5), ("M_dic_lista", 3)], "B1_lista": [("L_dic", 5), ("M_dll_lista", 5)]}     # informativas (sin CLUB), no pre-registradas
TRIG = 4


@njit(cache=True)
def seat_pre(LO, CL, Hh, ep, fee, FL, FC, fp, idx, s0, end, flow, mtm, ev, act, tmp, fmask, trig):
    """objective.seat_flow con la eval siguiente comprada el día después del retiro número trig (99 = apagado). Las evals van en serie; la
    fondeada de una eval aprobada arranca el día después de que termine la anterior de la plaza (como máximo una viva por plaza).
    fmask[d] += 1 los días con una fondeada viva. ev como seat_flow (3 = día absoluto del quiebre de la fondeada, 4 = retiros)."""
    i = s0; k = 0; rec = np.zeros(5); pend = -1
    while i < end:
        flow[i] -= fee; mtm[i] -= fee
        r, j = race(LO, CL, Hh, idx, i, end, ep)
        jj = j if j < end else end - 1
        if k < ev.shape[0]:
            ev[k, 0] = i; ev[k, 1] = r; ev[k, 2] = jj if r != 0 else end - 1; ev[k, 3] = -1; ev[k, 4] = 0
        if r != 1:
            k += 1; i = j + 1; continue
        if act > 0.0: flow[jj] -= act; mtm[jj] -= act
        fs = j + 1 if j + 1 > pend else pend + 1
        if fs >= end:
            k += 1; break
        for d in range(fs, end): tmp[d] = 0.0
        fund_flow(FL, FC, fp, idx, fs, end, rec, tmp, mtm)
        e = int(rec[4]); last = e if e < end else end - 1; pend = last
        cnt = 0; dtr = -1
        for d in range(fs, last + 1):
            fmask[d] += 1.0
            if tmp[d] != 0.0:
                flow[d] += tmp[d]
                if tmp[d] > 0.0:
                    cnt += 1
                    if cnt == trig and dtr < 0: dtr = d
        if k < ev.shape[0]:
            ev[k, 3] = fs + rec[2] if rec[2] >= 0 else -1; ev[k, 4] = rec[3]
        k += 1
        i = dtr + 1 if (dtr >= 0 and dtr < e) else e + 1
    return k


def mix_of(days, Pc, g, extra=0.0):
    """prop_wf.build_mix() con extra ticks por lado de más (4 = estrés), restados como el tick extra de prop_wf (igual que exp23)."""
    M = {}
    for cap, m in MIXES:
        a, b, ca, cb = Pc[cap]; cc = (1.0 + extra) * (ca + m * cb)
        LO = a[0] - g[0] + m * b[0] - cc[:, None]; CL = a[1] - g[1] + m * b[1] - cc[:, None]; FIN = a[2] - g[2] + m * b[2] - cc
        M[(cap, m)] = (np.ascontiguousarray(np.minimum(LO, CL)), np.ascontiguousarray(CL), FIN)
    return M


class World:
    def __init__(s, days, M):
        s.days = days; s.M = M; s.FU = P.Fund(days, M)
    def hm(s, hc):
        return {m: P.haircut(s.days, s.M[m][2], hc) for m in ((0, 4), (0, 8))}
    def mffu_tiers(s, hc, dll):
        r0 = s.FU.vec(hc, (300, 4), 1, 0, 0, dll); r1 = s.FU.vec(hc, (0, 4), 1, 0, 0, dll)
        return (np.ascontiguousarray(np.array([r0[0], r1[0]])), np.ascontiguousarray(np.array([r0[1], r1[1]])), np.array(MFFU_FP, np.float64))
    def args(s, hc, Hm, kind):
        name, fee, mode = KINDS[kind]
        if name == "MDLL":
            F = P.FIRMS["MFFU50K_DLL"]
            return dict(ep=P.ep_of(F, (0, 1, 1, 0, 0, 0, 0)), mix=(0, 8), fee=fee, tiers=s.mffu_tiers(hc, 1000.0), act=0.0, Hh=Hm[(0, 8)], mode=mode)
        A = dict(O.seat_args(s.FU, hc, name, Hm)); A["fee"] = fee; A["mode"] = mode
        return A


def run_one(W, A, bi, s0, n):
    f = np.zeros(n); mm = np.zeros(n); ev = np.zeros((O.MAXEV, 5)); fmk = np.zeros(n)
    LO, CL, _ = W.M[A["mix"]]; FL, FC, fp = A["tiers"]
    if A["mode"] == "pre":
        k = seat_pre(LO, CL, A["Hh"], A["ep"], A["fee"], FL, FC, fp, bi, s0, s0 + H, f, mm, ev, A["act"], np.zeros(n), fmk, TRIG)
    else:
        k = O.seat_flow(LO, CL, A["Hh"], A["ep"], A["fee"], FL, FC, fp, bi, s0, s0 + H, f, mm, ev, A["act"])
    return f, mm, ev[:k].copy(), fmk


def run_plan(W, ARGS, conf, bi, s0, n):
    flow = np.zeros(L); mtm = np.zeros(L); tot = 0.0; evs = []; fmax = 0.0
    for kind, cnt in CONF[conf]:
        A = ARGS[kind]
        for s in range(cnt):
            f, mm, ev, fmk = run_one(W, A, bi, s0 + 5 * s, n)
            flow += f[s0:s0 + L]; mtm += mm[s0:s0 + L]; tot += f.sum() / 12.0; evs.append(ev); fmax = max(fmax, float(fmk.max()))
    return flow, mtm, tot, np.concatenate(evs), fmax


def summarize(flows, mtms, tots, evs):
    nev = [len(e) for e in evs]; evp = [np.vstack([e, np.zeros((1, 5))]) for e in evs]
    r = dict(med_mes=float(np.median(tots)), p10_mes=float(np.percentile(tots, 10)), p90_mes=float(np.percentile(tots, 90)), P_anio_neg=100 * float((tots < 0).mean()))
    rw = O.metrics(flows, mtms, evp, nev, LO_W, HI_W)
    for k in ("neg60", "neg60_mtm", "evals_anio", "evals_perdidas_mes", "cuentas_perdidas_mes", "retiros_anio", "aprobacion", "dias_aprobar"):
        r[k] = rw[k]
    r["neg60_camino"] = [100 * O.neg_windows(f, LO_W, HI_W)[0] for f in flows]; r["tot_camino"] = [float(t) for t in tots]; r["n_caminos"] = int(len(flows))
    return r


def all_args(W, hc):
    Hm = W.hm(hc); return {k: W.args(hc, Hm, k) for k in KINDS}


def plan_boot(W, PER, confs):
    """Mismos caminos que objective.baseline() para el plan: rng 4242, hc por fuera, período por dentro, 1.000 caminos de 252 + 25 días."""
    rng = np.random.default_rng(4242); out = {c: {} for c in confs}; fm = {c: 0.0 for c in confs}
    for hc in P.HC:
        ARGS = all_args(W, hc)
        for per, ii in PER.items():
            paths = [P.boot_idx(ii[0], ii[-1] + 1, L, rng) for _ in range(NB)]
            for c in confs:
                flows = np.zeros((NB, L)); mtms = np.zeros((NB, L)); tots = np.zeros(NB); evs = []
                for b, bi in enumerate(paths):
                    flows[b], mtms[b], tots[b], e, fx = run_plan(W, ARGS, c, bi, 0, L); evs.append(e); fm[c] = max(fm[c], fx)
                out[c][f"{HCN[hc]} | {per}"] = summarize(flows, mtms, tots, evs)
            print(f"  boot {HCN[hc]:8s} {per} listo", flush=True)
    return out, fm


def plan_cont(W, PER, confs):
    n = len(W.days); idx = np.arange(n, dtype=np.int64); out = {c: {} for c in confs}; fm = {c: 0.0 for c in confs}
    for hc in P.HC:
        ARGS = all_args(W, hc)
        for per, ii in PER.items():
            starts = np.arange(ii[0], ii[-1] + 2 - L, 5)
            for c in confs:
                flows = np.zeros((len(starts), L)); mtms = np.zeros((len(starts), L)); tots = np.zeros(len(starts)); evs = []
                for b, s0 in enumerate(starts):
                    flows[b], mtms[b], tots[b], e, fx = run_plan(W, ARGS, c, idx, int(s0), n); evs.append(e); fm[c] = max(fm[c], fx)
                out[c][f"{HCN[hc]} | {per}"] = summarize(flows, mtms, tots, evs)
    return out, fm


# ---------------------------------------------------------------- controles
def control_R0(days, g):
    d0, P0 = pickle.load(open(P.SRC, "rb")); d1, M1 = P.build_mix(); M = mix_of(np.asarray(d0), P0, g); mx = 0.0
    for k in MIXES:
        for x, y in zip(M[k], M1[k]): mx = max(mx, float(np.max(np.abs(x - y))))
    ok = bool(mx == 0.0 and np.array_equal(np.asarray(d0), d1))
    return dict(max_dif=mx, dias_iguales=bool(np.array_equal(np.asarray(d0), d1)), ok=ok), P0


def control_R2(boot, cont):
    J = json.load(open(os.path.join(HERE, "objective_baseline.json"))); mx = 0.0; cells = 0
    for src, mine in (("plan", boot), ("plan_contiguo", cont)):
        for hc in P.HC:
            for per in ("T1", "T2"):
                ref = J[src][f"5 L150 + 3 MFFU | hc{hc} | {per} | coupon"]; got = mine[f"{HCN[hc]} | {per}"]; cells += 1
                for k in ("med_mes", "p10_mes", "neg60"): mx = max(mx, abs(ref[k] - got[k]))
    return dict(celdas=cells, metricas=3 * cells, max_dif=mx, ok=bool(mx <= TOL and cells == 12))


def control_R4(W, PER):
    """Vectores de MFFU a mano (dll=0) = Fund.tiers de MFFU50K, y la plaza armada a mano = objective.seat_args (flujo, mtm, eventos)."""
    mx = 0.0; n = 0; rng = np.random.default_rng(7)
    for hc in P.HC:
        Hm = W.hm(hc); A0 = O.seat_args(W.FU, hc, MFF, Hm); T = W.mffu_tiers(hc, 0.0)
        for x, y in zip(A0["tiers"], T): mx = max(mx, float(np.max(np.abs(np.asarray(x, float) - np.asarray(y, float)))) if np.shape(x) == np.shape(y) else 1e9)
        A1 = dict(ep=P.ep_of(P.FIRMS["MFFU50K"], (0, 1, 1, 0, 0, 0, 0)), mix=(0, 8), fee=157.0, tiers=T, act=0.0, Hh=Hm[(0, 8)], mode="std")
        A0 = dict(A0); A0["mode"] = "std"; mx = max(mx, float(np.max(np.abs(A0["ep"] - A1["ep"]))))
        for per, ii in PER.items():
            for _ in range(100):
                bi = P.boot_idx(ii[0], ii[-1] + 1, L, rng)
                a = run_one(W, A0, bi, 0, L); b = run_one(W, A1, bi, 0, L); n += 1
                for x, y in zip(a[:3], b[:3]): mx = max(mx, float(np.max(np.abs(x - y))) if x.shape == y.shape else 1e9)
    return dict(caminos=n, max_dif=mx, ok=bool(mx == 0.0))


def control_R5(W, PER):
    """La plaza de B2 con el disparador apagado (99) = objective.seat_flow, para Lucid de octubre y de diciembre."""
    mx = 0.0; n = 0; rng = np.random.default_rng(11)
    for hc in P.HC:
        Hm = W.hm(hc)
        for name, fee in ((LUC_O, 215.0), (LUC_D, 379.0)):
            A = dict(O.seat_args(W.FU, hc, name, Hm)); A["fee"] = fee; LO, CL, _ = W.M[A["mix"]]; FL, FC, fp = A["tiers"]
            for per, ii in PER.items():
                for _ in range(100):
                    bi = P.boot_idx(ii[0], ii[-1] + 1, L, rng)
                    f1 = np.zeros(L); m1 = np.zeros(L); e1 = np.zeros((O.MAXEV, 5)); f2 = np.zeros(L); m2 = np.zeros(L); e2 = np.zeros((O.MAXEV, 5))
                    k1 = O.seat_flow(LO, CL, A["Hh"], A["ep"], fee, FL, FC, fp, bi, 0, H, f1, m1, e1, A["act"])
                    k2 = seat_pre(LO, CL, A["Hh"], A["ep"], fee, FL, FC, fp, bi, 0, H, f2, m2, e2, A["act"], np.zeros(L), np.zeros(L), 99)
                    n += 1; mx = max(mx, float(np.max(np.abs(f1 - f2))), float(np.max(np.abs(m1 - m2))), float(np.max(np.abs(e1 - e2))), float(abs(k1 - k2)))
    return dict(caminos=n, max_dif=mx, ok=bool(mx == 0.0))


# ---------------------------------------------------------------- veredicto
def paired(arm, base, key):
    a = np.array(arm[key]["tot_camino"]); b = np.array(base[key]["tot_camino"]); g = a - b
    return dict(media=float(g.mean()), mediana=float(np.median(g)), p_mejor=100 * float((g > 1e-9).mean()), p_peor=100 * float((g < -1e-9).mean()))


def verdict(boot, cont, st, arm):
    b, c, d, dc = boot[arm], cont[arm], boot["D"], cont["D"]; V = {}; pa = 75.0 if arm == "B1" else 60.0
    g = paired(b, d, "completo | T2"); V["a"] = dict(ganancia=g, umbral_p=pa, ok=bool(g["media"] > 0 and g["p_mejor"] >= pa))
    g = paired(b, d, "menos_35 | T2")
    V["b"] = dict(ganancia=g, ok=bool(g["media"] > 0 and g["p_mejor"] >= 60.0) if arm == "B1" else bool(g["media"] >= 0))
    g1 = paired(c, dc, "completo | T2"); g2 = paired(c, dc, "menos_35 | T2")
    V["c"] = dict(completo=g1, menos_35=g2, ok=bool(g1["media"] > 0 and g2["media"] >= 0))
    dm = {f"{src} {e}": X[arm][f"{e} | T2"]["neg60"] - X["D"][f"{e} | T2"]["neg60"] for src, X in (("boot", boot), ("cont", cont)) for e in ("completo", "menos_35")}
    V["d"] = dict(empeora_M2=dm, ok=bool(all(v <= (1.0 if k.startswith("boot") else 2.0) + 1e-12 for k, v in dm.items())))
    dp = b["menos_35 | T2"]["p10_mes"] - d["menos_35 | T2"]["p10_mes"]; V["e"] = dict(cambio_p10=dp, ok=bool(dp >= -200.0))
    dz = {src: X[arm]["cero | T2"]["med_mes"] - X["D"]["cero | T2"]["med_mes"] for src, X in (("boot", boot), ("cont", cont))}
    V["f"] = dict(cambio_mediana_cero=dz, ok=bool(all(v >= -200.0 for v in dz.values())))
    gs = paired(st[arm], st["D"], "completo | T2"); dms = st[arm]["completo | T2"]["neg60"] - st["D"]["completo | T2"]["neg60"]
    V["g"] = dict(ganancia=gs, empeora_M2=dms, ok=bool(gs["media"] > 0 and dms <= 2.0 + 1e-12))
    V["acepta"] = bool(all(V[k]["ok"] for k in "abcdefg"))
    return V


def strip(r):
    return {k: v for k, v in r.items() if k not in ("neg60_camino", "tot_camino")}


def run():
    from seats_plan import gold_paths
    t0 = time.time(); nb = O.selftest(200); S = dict(objective_selftest_diferencias=int(nb), ok=bool(nb == 0))
    days, M, FU, PER = O.setup(); g = gold_paths(days, "Robust")
    R0, P0 = control_R0(days, g); print("control R0", R0, "| control S", S, flush=True)
    W = World(days, M); R4 = control_R4(W, PER); R5 = control_R5(W, PER); print("control R4", R4, "| control R5", R5, flush=True)
    confs = list(CONF)
    print("bootstrap...", flush=True); boot, fmb = plan_boot(W, PER, confs)
    print("contiguo...", flush=True); cont, fmc = plan_cont(W, PER, confs)
    R2 = control_R2(boot["O"], cont["O"]); print("control R2", R2, flush=True)
    print("estrés +4 ticks...", flush=True); Ws = World(days, mix_of(days, P0, g, 4.0)); st, fms = plan_cont(Ws, PER, ["D", "B1", "B2"])
    R6 = dict(fondeadas_vivas_max_por_plaza_B2=max(fmb["B2"], fmc["B2"], fms["B2"]), nota="B1: plazas MFFU en serie, como mucho 5 fondeadas y 5 evals por construcción")
    R6["ok"] = bool(R6["fondeadas_vivas_max_por_plaza_B2"] <= 1.0)
    ctrl_ok = bool(R0["ok"] and R2["ok"] and R4["ok"] and R5["ok"] and R6["ok"] and S["ok"])
    V = {a: verdict(boot, cont, st, a) for a in ("B1", "B2")} if ctrl_ok else dict(nota="algún control (R0, R2, R4, R5, R6, S) falla: no se lee ningún brazo")
    SENS = {f"{src} | {e}": paired(X["B1_lista"], X["D_lista"], f"{e} | T2") for src, X in (("boot", boot), ("cont", cont)) for e in HCN.values()}
    return dict(plan="docs/PLAN_2026-12-13_exp24.md", NB=NB, configuraciones={c: CONF[c] for c in CONF}, precios={k: v[1] for k, v in KINDS.items()},
                controles=dict(R0=R0, R2=R2, R4=R4, R5=R5, R6=R6, S=S),
                boot={c: {k: strip(r) for k, r in d.items()} for c, d in boot.items()}, cont={c: {k: strip(r) for k, r in d.items()} for c, d in cont.items()},
                estres={c: {k: strip(r) for k, r in d.items()} for c, d in st.items()}, veredicto=V, sensibilidad_sin_club=SENS, segundos=round(time.time() - t0, 1))


def n(x, d=0):
    s = f"{x:,.{d}f}"; return s.replace(",", "X").replace(".", ",").replace("X", ".")


LECTURA = (                                    # escrita después de leer el resultado y corregida tras la revisión adversarial, sin tocar las cifras
    "**Parte A: con los precios y las reglas de diciembre el plan rinde menos.** En el bootstrap de 2023-26 la mediana pasa de 14.689 a "
    "13.710 $/mes con edge completo, de 8.418 a 7.057 con −35 % y de −566 a −3.105 con edge cero. M2 con edge completo sube de 8,5 a "
    "11,3 %: ahora supera el tope de 10 % aun con todo el edge. En la historia contigua de 2020-22 con −35 % la mediana cae de 6.163 a "
    "3.769 $/mes y M2 sube de 30,8 a 47,4 %. Ahí pesan sobre todo las reglas (consistencia 40 % y 3 días): con las reglas de octubre y "
    "los precios nuevos queda en 5.231 y 31,7 %. Con edge cero pesa el precio. Si el cupón de octubre siguiera en la misma proporción "
    "(Lucid a $286), el bootstrap de 2023-26 daría 14.214 / 7.692 / −1.769.\n\n"
    "**B1 (5 MFFU con DLL en vez de 3 sin DLL): la regla lo acepta con el motor tal cual, pero no se adopta.** Con el motor gana 1.683 "
    "$/mes en promedio con edge completo (mejor en 85,6 % de los caminos) y 649 con −35 %; M2 queda igual y con edge cero pierde unos "
    "180 $/mes más. La revisión adversarial mostró que eso no es robusto:\n"
    "- El motor corta el día de la eval cuando el **cierre** de un minuto llega a −$1.000; una firma en tiempo real corta al **tocarlo**. "
    "Con el corte al tocar, B1 falla la condición f (edge cero, contiguo: −509 $/mes contra −200 permitido) y, en otras variantes, la b. "
    "La eval de MFFU opera ×8 y esos lotes bajan y se recuperan dentro del minuto a menudo.\n"
    "- Las condiciones e y f están dentro del ruido del sorteo: con otras tres semillas, dos rechazan B1.\n"
    "- Sin el código CLUB, B1 falla la d (M2 contiguo con −35 % sube 2,5 puntos) y la f (−306 / −287 $/mes).\n"
    "- No es «la misma economía por cuenta»: en 2023-26 una MFFU con DLL a $120 deja 12 % menos que una sin DLL a $165 con edge completo "
    "y 19-28 % menos con −35 %. La ganancia de B1 son dos cuentas más menos ese castigo por cuenta.\n\n"
    "Queda como pregunta para MFFU, no como cambio: (1) ¿el DLL de la Rapid EOD 50K rige también en la eval y cómo se dispara? Si rige "
    "solo en la fondeada, B1 sale más fuerte en todas las variantes; si rige en la eval al tocar, B1 no pasa. (2) ¿Cómo se combinan los "
    "topes de 3 sin DLL y 5 con DLL? La revisión vio, fuera del pre-registro y con T1 y T2 ya leídos, que 3 sin DLL más 2 con DLL rinde "
    "más que B1 en todos los casos (+2.107 / +989 $/mes en el bootstrap de 2023-26); como ya no hay datos sin mirar, eso es una hipótesis "
    "y no un resultado.\n\n"
    "**B2 (eval de Lucid tras el 4.º retiro) no pasa:** en la historia contigua con −35 % pierde 36 $/mes en promedio (se pedía ≥ 0), y "
    "la revisión lo confirma en las cinco fases de la grilla de arranques (−16 a −65). Con edge completo la ganancia se concentra en "
    "pocos caminos (mediana 0; mejor en 40 %, peor en 44 % de los arranques contiguos).\n\n"
    "Nota de procedimiento: una prueba corta con 20 caminos, para buscar errores, mostró las medianas contiguas de 2023-26 de D, B1 y B2 "
    "antes de la corrida completa. La regla ya estaba commiteada (`50543a5`) y no se tocó. La sensibilidad sin CLUB se agregó después de "
    "leer el veredicto y no cuenta para él."
)

REVISION = (
    "Revisión adversarial hecha por un agente con un motor propio armado desde el texto del plan (solo reusa `race`, `dayvec`, "
    "`seat_flow` y `fund_flow`); archivada en `docs/experimentos/revisiones/exp24_2026-12-13/`. Reprodujo todas las celdas de T2 de D, "
    "B1 y B2 y las siete condiciones con diferencia 0 (máximo 3e-15). Verificó los vectores de la MFFU con DLL contra `ep_of` y "
    "`Fund.vec`, que el DLL suave corta el día y nunca quiebra la cuenta, el cableado de las cinco MFFU, los caminos compartidos entre "
    "brazos, el mundo de +4 ticks, la plaza de B2 escrita aparte en Python puro y la firma de Lucid de diciembre contra el relevamiento. "
    "Hallazgos: (alto) B1 depende de que el DLL de la eval se dispare al cierre del minuto; (medio) e y f dentro del ruido de la "
    "semilla; (medio) la frase «misma economía por cuenta» es falsa en 2023-26; (medio) sin CLUB B1 falla d y f; (bajo) R6 de B1 es "
    "por construcción y la revisión lo confirmó; (bajo) el recorte del edge se resta desde la apertura en cada minuto, lo que adelanta "
    "el DLL y juega en contra de B1. Sobre el diagnóstico del explorador: sus cifras se reproducen, pero con todas las ventanas de 60 días "
    "del período la estrategia sola queda negativa el 8,2 % (T1) y el 13,3 % (T2) del tiempo con edge completo, así que «ya por encima de "
    "10 %» vale solo para 2023-26; y el ruido del M2 contiguo, con un bootstrap de bloques de 60 días, es de 4,3 puntos (T1) y 9,2 (T2)."
)

NOMBRES = {"O": "Octubre (reglas del 02, Lucid $215, MFFU $157)", "D": "Diciembre (Lucid 40 %, 3 días, $379; MFFU $165)",
           "B1": "B1: 5 MFFU con DLL a $120", "B2": "B2: eval de Lucid tras el 4.º retiro", "D286": "Diciembre con Lucid a $286",
           "O379": "Reglas de octubre, Lucid $379 y MFFU $165", "D_lista": "Diciembre sin CLUB (MFFU $275)",
           "B1_lista": "B1 sin CLUB (MFFU con DLL $200)"}
COND = {"a": "Bootstrap, edge completo: ganancia media > 0 y P(ganancia > 0) ≥ umbral", "b": "Bootstrap, −35 %: ganancia (B1: media > 0 y P ≥ 60 %; B2: media ≥ 0)",
        "c": "Contiguo: ganancia media > 0 (completo) y ≥ 0 (−35 %)", "d": "M2 no empeora más de 1,0 (bootstrap) ni 2,0 (contiguo)",
        "e": "p10 con −35 % (bootstrap) no baja más de $200", "f": "Edge cero: mediana no empeora más de $200", "g": "+4 ticks, contiguo: ganancia media > 0 y M2 ≤ +2,0"}


def write_md(o):
    A = []; a = A.append; V = o["veredicto"]; C = o["controles"]; sn = lambda v: "sí" if v else "no"
    a("# Experimento 24: el plan de campaña con precios y reglas de diciembre, y dos cambios — 2026-12-13\n")
    a("Regla pre-registrada: `docs/PLAN_2026-12-13_exp24.md` (commit `50543a5`). Script: `research/mine/exp24_diciembre.py` → "
      "`research/mine/exp24_diciembre.json`. Motor: `objective.py` y `prop_wf.py` sin tocar. Plan: Lucid Flex 150K + MFFU Rapid EOD 50K, "
      "arranques cada 5 días. Cada celda es T1 / T2 (arranques 2020-22 / 2023-26). Es una simulación: no promete ingresos.\n")
    a(f"**Controles:** R0 (mezcla = `prop_wf_mix.pkl`) diferencia {C['R0']['max_dif']:.2g}; R2 (octubre = `objective_baseline.json`, "
      f"{C['R2']['celdas']} celdas) diferencia {C['R2']['max_dif']:.2g}; R4 (MFFU armada a mano = motor, {C['R4']['caminos']} caminos) "
      f"diferencia {C['R4']['max_dif']:.2g}; R5 (Lucid de B2 con el disparador apagado = motor, {C['R5']['caminos']} caminos) diferencia "
      f"{C['R5']['max_dif']:.2g}; R6 (fondeadas vivas por plaza en B2, máximo) {n(C['R6']['fondeadas_vivas_max_por_plaza_B2'])}; S "
      f"(`objective.selftest(200)`) {C['S']['objective_selftest_diferencias']} diferencias. "
      + ("Todos pasan." if all(C[k]["ok"] for k in C) else "**Alguno falla: no se lee ningún brazo.**") + "\n")
    if LECTURA: a("## Lectura\n"); a(LECTURA + "\n")
    if REVISION: a("## Revisión adversarial\n"); a(REVISION + "\n")
    a("## Parte A: el plan con precios y reglas de diciembre\n")
    cols = "| Plan | Edge | Mediana $/mes | p10 $/mes | M2 % | P(año en pérdida) % | Evals perdidas/mes |\n|---|---|---|---|---|---|---|"
    for src, tit in (("boot", "bootstrap, 1.000 caminos"), ("cont", "historia contigua, arranques cada 5 días")):
        a(f"**{tit.capitalize()}**\n"); a(cols)
        for c in ("O", "D", "D286", "O379"):
            for e, en in (("completo", "completo"), ("menos_35", "−35 %"), ("cero", "cero")):
                r1, r2 = o[src][c][f"{e} | T1"], o[src][c][f"{e} | T2"]
                a(f"| {NOMBRES[c]} | {en} | {n(r1['med_mes'])} / {n(r2['med_mes'])} | {n(r1['p10_mes'])} / {n(r2['p10_mes'])} | {n(r1['neg60'], 1)} / {n(r2['neg60'], 1)} | "
                  f"{n(r1['P_anio_neg'], 1)} / {n(r2['P_anio_neg'], 1)} | {n(r1['evals_perdidas_mes'], 2)} / {n(r2['evals_perdidas_mes'], 2)} |")
        a("")
    a("## Parte B: veredicto por la regla (T2, contra diciembre)\n")
    if "nota" in V: a(f"**No se lee:** {V['nota']}.\n")
    else:
        for arm in ("B1", "B2"):
            v = V[arm]; a(f"**{NOMBRES[arm]}: " + ("la regla lo acepta con el motor tal cual** (no se adopta: ver la lectura y la revisión adversarial)." if v["acepta"]
              else "sin cambio.** Falla: " + ", ".join(k for k in "abcdefg" if not v[k]["ok"]) + ".") + "\n")
            a("| Condición | Detalle | Cumple |\n|---|---|---|")
            gg = lambda g: f"media {n(g['media'])} $/mes, mejor en {n(g['p_mejor'], 1)} %, peor en {n(g['p_peor'], 1)} %"
            a(f"| a. {COND['a']} ({n(v['a']['umbral_p'])} %) | {gg(v['a']['ganancia'])} | {sn(v['a']['ok'])} |")
            a(f"| b. {COND['b']} | {gg(v['b']['ganancia'])} | {sn(v['b']['ok'])} |")
            a(f"| c. {COND['c']} | completo: {gg(v['c']['completo'])}; −35 %: {gg(v['c']['menos_35'])} | {sn(v['c']['ok'])} |")
            a(f"| d. {COND['d']} | " + "; ".join(f"{k.replace('menos_35', '−35 %')} {n(x, 1)}" for k, x in v["d"]["empeora_M2"].items()) + f" | {sn(v['d']['ok'])} |")
            a(f"| e. {COND['e']} | {n(v['e']['cambio_p10'])} $/mes | {sn(v['e']['ok'])} |")
            a(f"| f. {COND['f']} | bootstrap {n(v['f']['cambio_mediana_cero']['boot'])}; contiguo {n(v['f']['cambio_mediana_cero']['cont'])} $/mes | {sn(v['f']['ok'])} |")
            a(f"| g. {COND['g']} | {gg(v['g']['ganancia'])}; M2 {n(v['g']['empeora_M2'], 1)} | {sn(v['g']['ok'])} |\n")
    a("## Tres casos de los cambios\n"); a(cols.replace("| Plan |", "| Plan |"))
    for src, tit in (("boot", "bootstrap"), ("cont", "contiguo")):
        for c in ("D", "B1", "B2"):
            for e, en in (("completo", "completo"), ("menos_35", "−35 %"), ("cero", "cero")):
                r1, r2 = o[src][c][f"{e} | T1"], o[src][c][f"{e} | T2"]
                a(f"| {NOMBRES[c]} ({tit}) | {en} | {n(r1['med_mes'])} / {n(r2['med_mes'])} | {n(r1['p10_mes'])} / {n(r2['p10_mes'])} | {n(r1['neg60'], 1)} / {n(r2['neg60'], 1)} | "
                  f"{n(r1['P_anio_neg'], 1)} / {n(r2['P_anio_neg'], 1)} | {n(r1['evals_perdidas_mes'], 2)} / {n(r2['evals_perdidas_mes'], 2)} |")
    a("")
    if o.get("sensibilidad_sin_club"):
        a("## Sensibilidad sin el código CLUB (informativa, no pre-registrada)\n")
        a("B1 contra diciembre con MFFU a precio de lista en los dos lados ($200 con DLL, $275 sin DLL). Ganancia emparejada en T2.\n")
        a("| Fuente | Edge | Ganancia media $/mes | Mejor en % | Peor en % |\n|---|---|---|---|---|")
        for k, g in o["sensibilidad_sin_club"].items():
            src, e = k.split(" | "); a(f"| {'bootstrap' if src == 'boot' else 'contiguo'} | {e.replace('menos_35', '−35 %')} | {n(g['media'])} | {n(g['p_mejor'], 1)} | {n(g['p_peor'], 1)} |")
        a("")
    a("## +4 ticks por lado (condición g, contiguo)\n"); a("| Plan | Edge | Mediana $/mes | p10 $/mes | M2 % |\n|---|---|---|---|---|")
    for c, d in o["estres"].items():
        for e, en in (("completo", "completo"), ("menos_35", "−35 %"), ("cero", "cero")):
            r1, r2 = d[f"{e} | T1"], d[f"{e} | T2"]
            a(f"| {NOMBRES[c]} | {en} | {n(r1['med_mes'])} / {n(r2['med_mes'])} | {n(r1['p10_mes'])} / {n(r2['p10_mes'])} | {n(r1['neg60'], 1)} / {n(r2['neg60'], 1)} |")
    a("")
    a("## Riesgos que el motor no modela\n")
    a("- B1: cómo se combinan los topes de MFFU (3 sin DLL, 5 con DLL) no está escrito; el apagón de noticias de ±2 minutos en la fondeada no "
      "está modelado; el DLL se aplica al cierre del minuto en la eval y al mínimo del minuto en la fondeada; el descuento CLUB puede no durar.\n"
      "- B2: depende de la convención del motor al 5.º retiro (el saldo que queda no se cobra), distinta del paso a LucidLive; puede que Lucid "
      "no permita demorar la activación de una fondeada.\n- Los precios de Lucid son de terceros (sin cupón confirmado); confirmarlos en el checkout.\n")
    a("## Cómo repetirlo\n")
    a("```bash\ncd research/mine\npython3 exp24_diciembre.py        # JSON + este informe\npython3 exp24_diciembre.py --md   # rearma el informe desde el JSON\n```\n")
    a(f"Corrida: {o['segundos']:.0f} s.")
    open(MD, "w").write("\n".join(A) + "\n")


if __name__ == "__main__":
    if "--md" in sys.argv:
        write_md(json.load(open(JS)))
    else:
        o = run(); json.dump(o, open(JS, "w"), indent=1, ensure_ascii=False); write_md(o)
        print(json.dumps({k: o[k] for k in ("controles", "veredicto")}, indent=1, ensure_ascii=False))
