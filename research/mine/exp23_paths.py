"""exp23_paths.py (2026-12-13, experimento 23, SOLO el paso de datos; plan pre-registrado en docs/PLAN_2026-12-13_exp23.md).

Reconstruye los caminos por minuto de la campaña (los de acct_2027.build()) para tres conjuntos de módulos:
  U = los 23 módulos del set de campaña (Ultra + los cuatro de seis años), C = CAM3, ICT, LON, ON07, ORFAIL, RV11, SO04, Q = U menos C.
build_subset() es acct_2027.build() línea por línea, salvo que el set se filtra a los módulos del conjunto ANTES de conflict_filter
(cada cuenta solo ve sus módulos). No calcula ninguna métrica de campaña (ni $/mes, ni M2, ni bootstrap): eso rompería el pre-registro.

Controles que imprime:
  R1: U reconstruido desde cero == research/tmp/scratch/acct2027_paths.pkl (mismos días; diferencia máxima <= 1e-6 en todos los arreglos).
  R3: Q y C no comparten ninguna operación; operaciones de U, Q y C tras su propio conflict_filter; cuántas cambian entre U y Q u C;
      identidad de caminos: Q + C - U (sin el oro repetido) == caminos(solo en Q u C) - caminos(solo en U).
  D1 (informativo, fuera del pre-registro): reglas entre módulos que ya vienen dentro de cand16_trades.pkl (conflict_filter interno,
      confluencias, acuerdo); se compara UltraR filtrado sin ON07/LON/ICT contra UltraWR (= UltraR - ON07 - LON - ICT con las reglas
      recalculadas por cand16.py).

Salidas (carpeta git-ignorada research/tmp/scratch_exp23, que además es NQ_SCRATCH para los módulos importados):
  acct2027_paths_{U,Q,C}.pkl  (days, P) con P[cap] = (a, b, ca, cb) para los topes 0, 150 y 300, igual que acct2027_paths.pkl
  acct2027_trades_{U,Q,C}.pkl la tabla de operaciones usada (date, mod, tin, d, u, w, risk + tout, fi, xi, e, tid)
  research/mine/exp23_paths.out y research/mine/exp23_paths.json
Uso (desde research/mine): python3 -B exp23_paths.py   (las cachés existentes se reutilizan: borrarlas para reconstruir)"""
import os, sys, json, time, pickle, numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); RES = os.path.dirname(HERE); ROOT = os.path.dirname(RES)
OUTDIR = os.path.join(RES, "tmp", "scratch_exp23")
OLD = os.path.join(RES, "tmp", "scratch", "acct2027_paths.pkl")          # caché vigente: solo se lee, nunca se escribe
os.environ["NQ_SCRATCH"] = OUTDIR                                       # antes de importar robust2_build: SP de todos los módulos = OUTDIR
sys.path.insert(0, HERE); sys.path.insert(0, RES)
import robust2_build as RB
from robust2_life import full_paths
from acct_2027 import DURABLE
assert os.path.abspath(RB.SP) == os.path.abspath(OUTDIR), RB.SP

CAPS = (0, 150, 300)
C_NT = ["CAM3", "ICT", "LON", "ON07", "ORFAIL", "RV11", "SO04"]      # C del plan (lo que UltraQ no opera); Q = U - C
# nombre de la investigación -> nombre en NQMaster.cs (las líneas que lo prueban se buscan y se imprimen en evidence())
FAM = {"CLOCK_ANCHOR#1527": "SO04", "RVOL_DRIVE#4226": "RV11", "OR_FAIL#142": "ORFAIL", "PIVOT_FADE#365": "CAM3"}
LOT = {"VW13b": "VW13"}                                                 # VW13b = lote ancho del mismo VW13 (NT lo opera como un trade de 2 lotes)
def nt_name(m): return FAM.get(m, LOT.get(m, m))
COLS = ["date", "mod", "tin", "d", "u", "w", "risk", "tout", "fi", "xi", "e", "tid"]
OUTF = os.path.join(HERE, "exp23_paths.out"); JSONF = os.path.join(HERE, "exp23_paths.json")
_LOG = None


def log(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True)
    if _LOG is not None: _LOG.write(s + "\n"); _LOG.flush()


_B = {}
def _base():
    """La parte común de acct_2027.build() (hasta antes de conflict_filter), una sola vez por proceso."""
    if _B: return _B
    t0 = time.time()
    from wrq_lib import getD
    from sniper_life import build as sbuild
    from six_life import new_trades
    from seats_plan import gold_paths
    E = RB.setup(); D = getD(RB.NAME)
    sp_days = os.path.join(RB.SP, "smallacct_paths.pkl")
    days = pickle.load(open(sp_days, "rb"))[0] if os.path.exists(sp_days) else np.asarray(RB.days_real())
    T = sbuild(E, D); T = T[T.date.isin(days)]
    NW = new_trades(D, DURABLE); NW = NW[NW.date.isin(days)]
    NW = NW.assign(tin=D.sm[NW.fi.to_numpy().astype(int)], tout=D.sm[NW.xi.to_numpy().astype(int)] + 1)
    ALL = pd.concat([T, NW], ignore_index=True).sort_values(["date", "tin"]).reset_index(drop=True)     # mismo orden que acct_2027.build()
    ALL["tid"] = ALL.index.to_numpy()                                   # identificador de la operación, común a U, Q y C
    rth = (D.om >= 570) & (D.om < 960); last = pd.Series(D.om[rth]).groupby(D.day[rth]).max().reindex(range(D.nd)).fillna(0).to_numpy()
    short = set(D.daydate[np.where(last < 959)[0]].tolist())
    g = gold_paths(days, "Robust")
    _B.update(D=D, days=days, ALL=ALL, short=short, g=g, seconds=time.time() - t0, from_small=os.path.exists(sp_days))
    return _B


def paths_file(tag): return os.path.join(OUTDIR, f"acct2027_paths_{tag}.pkl")
def trades_file(cache_path):
    assert os.path.basename(cache_path).startswith("acct2027_paths"), cache_path
    return os.path.join(os.path.dirname(cache_path), os.path.basename(cache_path).replace("acct2027_paths", "acct2027_trades", 1))


def build_subset(mods, cache_path):
    """acct_2027.build() con el set filtrado a `mods` (nombres de la investigación; None = todos) antes de conflict_filter.
    Devuelve (days, P) como acct2027_paths.pkl y guarda la tabla de operaciones usada al lado (acct2027_trades_*.pkl)."""
    if os.path.exists(cache_path): return pickle.load(open(cache_path, "rb"))
    assert os.path.abspath(os.path.dirname(cache_path)) == os.path.abspath(OUTDIR), "las cachés del exp. 23 van en " + OUTDIR
    from wrq_port import conflict_filter
    B = _base(); days = B["days"]; g = B["g"]
    X0 = B["ALL"] if mods is None else B["ALL"][B["ALL"]["mod"].isin(list(mods))]
    X = conflict_filter(X0)
    X = X[~X.date.isin(B["short"])]                                     # SkipShortSessions: el día queda en el camino con 0
    S = X["mod"].isin(["MOM1030", "CPI09"]); P = {}
    for cap in CAPS:                                                    # copiado de acct_2027.build()
        R0 = X[~S]; S1 = X[S].assign(w=1.0)
        if cap: R0 = R0[R0.risk <= cap]; S1 = S1[S1.risk / S1.w.clip(lower=1) <= cap]
        a = full_paths(R0, days); a = (a[0] + g[0], a[1] + g[1], a[2] + g[2])
        P[cap] = (a, full_paths(S1, days), R0.w.groupby(R0.date).sum().reindex(days, fill_value=0).to_numpy(), S1.w.groupby(S1.date).sum().reindex(days, fill_value=0).to_numpy())
    pickle.dump((days, P), open(cache_path, "wb"))
    pickle.dump(X[COLS].reset_index(drop=True), open(trades_file(cache_path), "wb"))
    return days, P


def cap_paths(X, days, cap):
    """Lo mismo que el lazo de build_subset para un tope, sin el oro (sirve para la identidad de R3)."""
    S = X["mod"].isin(["MOM1030", "CPI09"]); R0 = X[~S]; S1 = X[S].assign(w=1.0)
    if cap: R0 = R0[R0.risk <= cap]; S1 = S1[S1.risk / S1.w.clip(lower=1) <= cap]
    return (full_paths(R0, days), full_paths(S1, days), R0.w.groupby(R0.date).sum().reindex(days, fill_value=0).to_numpy(),
            S1.w.groupby(S1.date).sum().reindex(days, fill_value=0).to_numpy())


def flat(p):
    """(a, b, ca, cb) -> 8 arreglos con nombre."""
    a, b, ca, cb = p
    return [("a.low", a[0]), ("a.close", a[1]), ("a.fin", a[2]), ("b.low", b[0]), ("b.close", b[1]), ("b.fin", b[2]), ("ca", ca), ("cb", cb)]


def find_line(rel, needle):
    """file:line de la primera línea que contiene `needle` (evidencia del mapeo, verificada al correr)."""
    p = os.path.join(ROOT, rel)
    with open(p, encoding="utf-8-sig", errors="replace") as f:
        for i, s in enumerate(f, 1):
            if needle in s: return f"{rel}:{i}"
    return None


def evidence(mods):
    """Para cada nombre de la investigación: nombre NT y las líneas del repo que lo prueban."""
    ev = {}
    fam_needles = {"CLOCK_ANCHOR#1527": '"SO04": ("CLOCK_ANCHOR", 1527)', "RVOL_DRIVE#4226": '"RV11": ("RVOL_DRIVE", 4226)',
                   "OR_FAIL#142": '"ORFAIL": ("OR_FAIL", 142)', "PIVOT_FADE#365": '"CAM3": ("PIVOT_FADE", 365)'}
    for m in mods:
        nt = nt_name(m); refs = []
        if m in fam_needles:
            for rel in ("research/mine/six_build.py", "research/mine/six_oos.py", "research/mine/exp08_monitor.py", "research/mine/ddlab.py"):
                r = find_line(rel, fam_needles[m]); refs.append(r) if r else None
        elif m in LOT:
            r = find_line("research/mine/nt_compare.py", '"VW13b": "VW13"'); refs.append(r) if r else None
        else:
            r = find_line("research/mine/wrq_port.py", f'"{m}": {{}}') if m != "CPI09" else find_line("research/mine/sniper_life.py", 'C["mod"] == "CPI09"')
            refs.append(r) if r else None
        for nd in (f'NewMod("{nt}"', f'AddTime("{nt}"', f'Sig = "{nt}"'):               # Sig del módulo en NQMaster.cs
            r = find_line("NQMaster.cs", nd)
            if r: refs.append(r); break
        ev[m] = dict(nt=nt, refs=refs)
    return ev


def keyset(X): return set(zip(X.date.to_numpy().tolist(), X["mod"].tolist(), X.tin.to_numpy().tolist()))


def main():
    global _LOG
    os.makedirs(OUTDIR, exist_ok=True); _LOG = open(OUTF, "w")
    J = {"seconds": {}}; t_all = time.time()
    log("exp23_paths.py", time.strftime("%Y-%m-%d %H:%M:%S"), "| NQ_SCRATCH =", os.path.relpath(OUTDIR, ROOT), "| comparación R1 contra", os.path.relpath(OLD, ROOT))
    log("Solo caminos y controles R1 / R3. Ninguna métrica de campaña.")
    B = _base(); J["seconds"]["base_comun"] = round(B["seconds"], 1); ALL = B["ALL"]
    log(f"base común (setup, sniper_life.build, six_life.new_trades, oro): {B['seconds']:.1f} s | días {len(B['days'])} "
        f"({B['days'][0]}..{B['days'][-1]}), origen de los días: {'smallacct_paths.pkl' if B['from_small'] else 'robust2_build.days_real()'}")

    # ---------------------------------------------------------------- módulos y mapeo
    mods = sorted(ALL["mod"].unique()); ev = evidence(mods)
    nts = sorted(set(nt_name(m) for m in mods))
    cmods = [m for m in mods if nt_name(m) in C_NT]; qmods = [m for m in mods if m not in cmods]
    found = sorted(set(nt_name(m) for m in cmods))
    log(f"\n== Módulos del set (antes de conflict_filter): {len(mods)} nombres de la investigación = {len(nts)} módulos de NQMaster")
    log(f"{'investigación':20s} {'NT':8s} {'conj':4s} {'ops':>5s}  evidencia")
    cnt = ALL["mod"].value_counts()
    for m in mods: log(f"{m:20s} {ev[m]['nt']:8s} {'C' if m in cmods else 'Q':4s} {cnt[m]:5d}  {', '.join(ev[m]['refs'])}")
    missing = [c for c in C_NT if c not in found]
    noref = [m for m in cmods if len(ev[m]["refs"]) < 2]
    if missing or noref:
        log("ALTO: módulos de C sin identificar", missing, "o sin evidencia", noref); _LOG.close(); sys.exit(2)
    log(f"C (investigación): {cmods}\nQ (investigación): {qmods}  ({len(set(nt_name(m) for m in qmods))} módulos NT)")
    J["mapping"] = {c: [m for m in cmods if nt_name(m) == c][0] for c in C_NT}
    J["mapping_refs"] = {c: ev[J["mapping"][c]]["refs"] for c in C_NT}
    J["mapping_all"] = {m: ev[m]["nt"] for m in mods}
    J["sets"] = {"U": mods, "Q": qmods, "C": cmods}

    # ---------------------------------------------------------------- caminos por conjunto
    out = {}
    for tag, ms in (("U", None), ("Q", qmods), ("C", cmods)):
        cp = paths_file(tag); pre = os.path.exists(cp); t0 = time.time()
        days, P = build_subset(ms, cp); dt = time.time() - t0
        X = pickle.load(open(trades_file(cp), "rb")); out[tag] = (days, P, X)
        J["seconds"][tag] = round(dt, 1)
        n0 = len(ALL) if ms is None else int(ALL["mod"].isin(ms).sum())
        log(f"\n[{tag}] {'(caché existente) ' if pre else ''}{dt:.1f} s | operaciones antes de conflict_filter {n0}, en la tabla final {len(X)} "
            f"| {os.path.relpath(cp, ROOT)}")
        log("   por módulo (tabla final): " + ", ".join(f"{m} {k}" for m, k in X["mod"].value_counts().sort_index().items()))

    # ---------------------------------------------------------------- R1
    log("\n== R1: U reconstruido vs acct2027_paths.pkl vigente")
    d0, P0 = pickle.load(open(OLD, "rb")); dU, PU, _ = out["U"]
    deq = bool(len(d0) == len(dU) and np.array_equal(np.asarray(d0), np.asarray(dU)))
    log(f"días iguales: {deq} ({len(d0)} vs {len(dU)}) | topes en la caché vigente {sorted(P0)}, en la nueva {sorted(PU)}")
    mx = 0.0; r1caps = []
    for cap in CAPS:
        if cap not in P0: log(f"  tope {cap}: no está en la caché vigente"); continue
        r1caps.append(cap); row = []
        for (nm, x0), (_, x1) in zip(flat(P0[cap]), flat(PU[cap])):
            same = np.shape(x0) == np.shape(x1)
            dif = float(np.max(np.abs(np.asarray(x0) - np.asarray(x1)))) if same else float("inf")
            mx = max(mx, dif); row.append(f"{nm} {dif:.2e}")
        log(f"  tope {cap}: " + " | ".join(row))
    r1 = deq and mx <= 1e-6 and set(r1caps) >= {0, 300}
    log(f"R1 {'PASA' if r1 else 'FALLA'}: diferencia máxima {mx:.3e} (tope 1e-6), topes {r1caps}")
    J["R1"] = {"ok": bool(r1), "max_dif": mx, "caps": r1caps, "days_equal": deq, "n_days": int(len(dU))}
    del P0

    # ---------------------------------------------------------------- R3
    log("\n== R3: partición Q / C")
    XU, XQ, XC = out["U"][2], out["Q"][2], out["C"][2]
    shared = len(keyset(XQ) & keyset(XC)); shared_tid = len(set(XQ.tid) & set(XC.tid))
    tU, tQC = set(XU.tid), set(XQ.tid) | set(XC.tid)
    plus, minus = sorted(tQC - tU), sorted(tU - tQC)
    log(f"operaciones tras su propio conflict_filter (y sin sesiones cortas): U {len(XU)}, Q {len(XQ)}, C {len(XC)}, Q+C {len(XQ) + len(XC)}")
    log(f"Q y C comparten (fecha, módulo, entrada): {shared}; mismo tid: {shared_tid}")
    log(f"cambian entre U y Q u C por conflict_filter: {len(plus) + len(minus)} = {len(plus)} que aparecen en Q u C y no en U "
        f"+ {len(minus)} que están en U y no en Q u C")
    byset = lambda tids: (ALL.loc[tids].assign(set=lambda z: np.where(z["mod"].isin(cmods), "C", "Q")).groupby(["set", "mod"]).size())
    if plus: log("   aparecen (por conjunto / módulo): " + ", ".join(f"{s}:{m} {k}" for (s, m), k in byset(plus).items()))
    if minus: log("   desaparecen (por conjunto / módulo): " + ", ".join(f"{s}:{m} {k}" for (s, m), k in byset(minus).items()))
    # identidad de caminos: Q + C - U - g (el oro entra una vez en cada conjunto) == caminos(+) - caminos(-)
    days = out["U"][0]; g = B["g"]; Xp = XQ[XQ.tid.isin(plus)]; Xp = pd.concat([Xp, XC[XC.tid.isin(plus)]]); Xm = XU[XU.tid.isin(minus)]
    idm = 0.0
    for cap in CAPS:
        Pp, Pm = cap_paths(Xp, days, cap), cap_paths(Xm, days, cap); row = []
        for k, ((nm, q), (_, c), (_, u), (_, p), (_, m)) in enumerate(zip(flat(out["Q"][1][cap]), flat(out["C"][1][cap]), flat(out["U"][1][cap]), flat(Pp), flat(Pm))):
            lhs = q + c - u - (g[k] if k < 3 else 0.0); dif = float(np.max(np.abs(lhs - (p - m)))); idm = max(idm, dif); row.append(f"{nm} {dif:.1e}")
        log(f"  identidad tope {cap}: " + " | ".join(row))
    log(f"identidad Q + C - U == solo(Q u C) - solo(U): diferencia máxima {idm:.3e}")
    r3 = shared == 0 and shared_tid == 0
    log(f"R3 {'PASA' if r3 else 'FALLA'} (Q y C sin operaciones comunes)")
    J["R3"] = {"ok": bool(r3), "n_U": int(len(XU)), "n_Q": int(len(XQ)), "n_C": int(len(XC)), "shared_QC": int(shared),
               "changed_by_conflict_filter": int(len(plus) + len(minus)), "only_in_QC": int(len(plus)), "only_in_U": int(len(minus)),
               "path_identity_max_dif": idm}

    # ---------------------------------------------------------------- D1 (informativo)
    log("\n== D1 (informativo, fuera del pre-registro): reglas entre módulos que ya trae cand16_trades.pkl")
    TR = pickle.load(open(os.path.join(HERE, "cand16_trades.pkl"), "rb"))
    UR, WR = TR["UltraR"][0], TR["UltraWR"][0]; UR = UR[UR.date.isin(days)]; WR = WR[WR.date.isin(days)]
    URf = UR[~UR["mod"].isin(["ON07", "LON", "ICT"])]
    k = ["date", "mod", "tin", "d"]; M = URf[k + ["w"]].merge(WR[k + ["w"]], on=k, how="outer", suffixes=("_f", "_wr"), indicator=True)
    a_only, b_only = int((M._merge == "left_only").sum()), int((M._merge == "right_only").sum())
    both = M[M._merge == "both"]; wdif = int((np.abs(both.w_f - both.w_wr) > 1e-9).sum())
    log(f"UltraR sin ON07/LON/ICT (filtrado, como Q) {len(URf)} ops vs UltraWR (reglas recalculadas) {len(WR)} ops: solo en el filtrado {a_only}, "
        f"solo en UltraWR {b_only}, en ambos con otro lote w {wdif} (días de la campaña, antes del conflict_filter con los de seis años)")
    if b_only: log("   solo en UltraWR por módulo: " + ", ".join(f"{m} {n}" for m, n in M[M._merge == "right_only"]["mod"].value_counts().sort_index().items()))
    if a_only: log("   solo en el filtrado por módulo: " + ", ".join(f"{m} {n}" for m, n in M[M._merge == "left_only"]["mod"].value_counts().sort_index().items()))
    if wdif: log("   otro w por módulo: " + ", ".join(f"{m} {n}" for m, n in both[np.abs(both.w_f - both.w_wr) > 1e-9]["mod"].value_counts().sort_index().items()))
    J["D1_informativo"] = {"filtered_ops": int(len(URf)), "ultrawr_ops": int(len(WR)), "only_filtered": a_only, "only_ultrawr": b_only, "w_differs": wdif}

    J["seconds"]["total"] = round(time.time() - t_all, 1)
    log(f"\ntiempo total {J['seconds']['total']:.1f} s | {json.dumps(J['seconds'])}")
    json.dump(J, open(JSONF, "w"), indent=1, ensure_ascii=False)
    log("->", os.path.relpath(OUTF, ROOT), os.path.relpath(JSONF, ROOT)); _LOG.close()


if __name__ == "__main__":
    main()
