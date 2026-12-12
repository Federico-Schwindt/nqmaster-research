"""exp13_router.py (2026-12-12, experimento 13): router de contexto con un modelo congelado.

Regla pre-registrada: docs/PLAN_2026-12-12_exp13_14.md (commit b03b4d1, antes de correr).
Un HistGradientBoosting con los hiperparámetros de meta_ml.py se entrena UNA vez en T1 (fechas < 2023-01-01) sobre las operaciones
del set de campaña (ultra_d4, futuros reales de NQ con volumen) y se prueba congelado en T2 (>= 2023-01-01). Puntaje = P(gana) menos
la tasa de ganadoras del módulo en T1. Política: saltear las operaciones con puntaje bajo el percentil 20 del puntaje fuera de pliegue
de T1. Cuatro criterios fijos deciden (ver el plan). No se prueban otros umbrales, modelos ni variables después de ver T2.

Todas las variables se calculan con barras anteriores a la de entrada más la apertura de la barra de entrada.

Run (desde research/mine): python3 exp13_router.py   -> exp13_router.json + docs/experimentos/13_router_contexto.md
     python3 exp13_router.py --md   -> solo regenera el informe desde el JSON
"""
import os, sys, json, time, warnings
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
T1_END = 20230101; HALF = 20250101; Q = 20; NPERM = 10000; NSHUF = 100
HGB = dict(max_depth=3, learning_rate=0.04, max_iter=250, min_samples_leaf=60, l2_regularization=1.0, random_state=0)
BASE12 = ["vw", "open", "rng", "pos", "trend", "gap", "pdret", "m30", "ret5", "atr", "pd", "svw"]
CTX = BASE12 + ["hour", "dow", "d", "pw", "pl", "pnet", "same", "opp", "srng", "rvol", "v30", "act60", "eff60", "m60", "cpi", "nfp", "fomc_eve"]
RTH_ONLY = ("gap", "open", "rng", "vw")


def build_features(D, F, news):
    """Variables de contexto de cada operación de F (date, mod, tin, tout, d, u, w) sobre los datos D. Sin lookahead: barras < barra de entrada."""
    from core import S
    F = F.sort_values(["date", "tin"]).reset_index(drop=True).copy()
    day_of = pd.Series(np.arange(D.nd), index=D.daydate).groupby(level=0).last()
    sma = pd.Series(D.pdc).rolling(20, min_periods=15).mean().to_numpy()
    cv = np.zeros((D.nd, 1441)); np.add.at(cv, (D.day, D.sm + 1), D.v); cv = np.cumsum(cv, axis=1)     # cv[d, m] = volumen de la sesión antes del minuto m
    dates = np.sort(np.unique(D.daydate[D.daydate > 0])); nxt = dict(zip(dates[:-1], dates[1:]))
    rows = []
    for r in F.itertuples():
        d = day_of.get(r.date, -1)
        if d < 0: rows.append([np.nan] * 18); continue
        a, b = D.ds[d], D.de[d] + 1; sm = D.sm[a:b]
        i = a + min(int(np.searchsorted(sm, r.tin)), b - a - 1)
        A = D.atr[d]; s = r.d; px = D.o[i]; ro = D.ro[d]
        vw = D.vwap[i - 1] if i > a else np.nan
        f_vw = (px - vw) * s / A if not np.isnan(vw) else np.nan
        f_open = (px - D.o[ro]) * s / A if 0 <= ro < i else np.nan
        hi = D.h[a:i].max() if i > a else np.nan; lo = D.l[a:i].min() if i > a else np.nan
        rhi = D.h[ro:i].max() if 0 <= ro < i else np.nan; rlo = D.l[ro:i].min() if 0 <= ro < i else np.nan
        f_rng = (rhi - rlo) / A if not np.isnan(rhi) else np.nan
        f_pos = ((px - lo) / (hi - lo) if s == 1 else (hi - px) / (hi - lo)) if i > a and hi > lo else np.nan
        f_trend = (D.pdc[d] - sma[d]) * s / A if not np.isnan(sma[d]) else np.nan
        f_gap = (D.o[ro] - D.pdc[d]) * s / A if ro >= 0 and not np.isnan(D.pdc[d]) else np.nan
        f_pdret = (D.pdc[d] - D.pdc[d - 1]) * s / A if d >= 1 and not np.isnan(D.pdc[d - 1]) else np.nan
        f_m30 = (D.c[i - 1] - D.c[max(a, i - 31)]) * s / A if i > a + 1 else np.nan
        f_5d = (D.pdc[d] - D.pdc[d - 5]) * s / A if d >= 5 and not np.isnan(D.pdc[d - 5]) else np.nan
        f_atr = A / np.nanmedian(D.atr[max(0, d - 100):d]) if d > 20 else np.nan
        pdh, pdl = D.L[d, 0], D.L[d, 3]
        f_pd = ((px - pdh) / A if s == 1 else (pdl - px) / A) if not np.isnan(pdh) else np.nan
        f_svw = (px - D.svwap[i - 1]) * s / A if i > a else np.nan
        # nuevas
        f_srng = (hi - lo) / A if i > a else np.nan
        m = int(D.sm[i]); prev = [k for k in range(d - 20, d) if k >= 0 and D.ds[k] >= 0]
        base = np.mean([cv[k, m] for k in prev]) if len(prev) >= 10 else np.nan
        f_rvol = cv[d, m] / base if base and base > 0 else np.nan
        m0 = max(m - 30, 0); b30 = np.mean([cv[k, m] - cv[k, m0] for k in prev]) if len(prev) >= 10 else np.nan
        f_v30 = (cv[d, m] - cv[d, m0]) / b30 if b30 and b30 > 0 and m > m0 else np.nan
        j0 = max(a, i - 61)
        if i - 1 > j0:
            seg = D.c[j0:i]; path = np.abs(np.diff(seg)).sum(); net = seg[-1] - seg[0]
            f_act = path / A; f_eff = abs(net) / path if path > 0 else np.nan; f_m60 = net * s / A
        else: f_act = f_eff = f_m60 = np.nan
        rows.append([f_vw, f_open, f_rng, f_pos, f_trend, f_gap, f_pdret, f_m30, f_5d, f_atr, f_pd, f_svw, f_srng, f_rvol, f_v30, f_act, f_eff, f_m60])
    X = pd.DataFrame(rows, columns=BASE12 + ["srng", "rvol", "v30", "act60", "eff60", "m60"], index=F.index)
    F = pd.concat([F, X], axis=1)
    pre = F.tin < S(930)
    for c in RTH_ONLY: F.loc[pre, c] = np.nan
    F["hour"] = (F.tin + 1080) % 1440 / 60.0
    F["dow"] = pd.to_datetime(F.date.astype(str), format="%Y%m%d").dt.dayofweek
    F["cpi"] = F.date.isin(news["CPI"]).astype(int); F["nfp"] = F.date.isin(news["NFP"]).astype(int)
    fomc = set(news["FOMC"]); F["fomc_eve"] = F.date.map(lambda x: int(nxt.get(x, 0) in fomc))
    pw, pl, pn, same, opp = [], [], [], [], []
    for _, g in F.groupby("date", sort=False):
        t = list(zip(g.tin, g.tout, g.u * g.w, g.d))
        for k, (ti, to, x, dd) in enumerate(t):
            closed = [xx for (a_, b_, xx, _) in t[:k] if b_ < ti]                  # cerradas antes de la barra de entrada
            op = [d_ for (a_, b_, _, d_) in t[:k] if a_ < ti <= b_]               # abiertas al entrar
            pw.append(sum(1 for v in closed if v > 0)); pl.append(sum(1 for v in closed if v <= 0)); pn.append(sum(closed))
            same.append(sum(1 for v in op if v == dd)); opp.append(sum(1 for v in op if v != dd))
    F["pw"] = pw; F["pl"] = pl; F["pnet"] = pn; F["same"] = same; F["opp"] = opp
    F["x"] = F.u * F.w; F["win"] = (F.u > 0).astype(int); F["scored"] = F["mod"] != "LON"
    return F


def design(F, mods):
    X = F[CTX].copy()
    for m in mods: X["m_" + m] = (F["mod"] == m).astype(int)
    return X


def fit_hgb(Xtr, ytr):
    from sklearn.ensemble import HistGradientBoostingClassifier
    return HistGradientBoostingClassifier(**HGB).fit(Xtr, ytr)


def fit_logit(Xtr, ytr):
    from sklearn.pipeline import make_pipeline
    from sklearn.impute import SimpleImputer
    from sklearn.preprocessing import StandardScaler
    from sklearn.linear_model import LogisticRegression
    return make_pipeline(SimpleImputer(strategy="median", add_indicator=True), StandardScaler(), LogisticRegression(C=0.05, max_iter=2000)).fit(Xtr, ytr)


def lift_of(model, X, mod, base):
    return model.predict_proba(X)[:, 1] - mod.map(base).fillna(base.mean()).to_numpy()


def oof_lift(F1, mods, fit):
    """Puntaje fuera de pliegue en T1: 5 bloques contiguos de meses."""
    ym = (F1.date // 100).to_numpy(); folds = np.array_split(np.sort(np.unique(ym)), 5); out = np.full(len(F1), np.nan)
    X = design(F1, mods)
    for f in folds:
        te = np.isin(ym, f); tr = ~te
        mdl = fit(X[tr], F1.win[tr]); base = F1[tr].groupby("mod").win.mean()
        out[te] = lift_of(mdl, X[te], F1["mod"][te], base)
    return out


def daily(F, keep, days):
    return (F.x * keep).groupby(F.date).sum().reindex(days, fill_value=0.0)


def perf(F, keep, days, mult=None):
    x = F.x * (keep if mult is None else mult); d = x.groupby(F.date).sum().reindex(days, fill_value=0.0); eq = d.cumsum()
    k = F[keep.astype(bool)] if mult is None else F
    xx = (k.x if mult is None else x)
    gl = -xx[xx <= 0].sum()
    return dict(n=int(len(k)), wr=round(100 * float((k.u > 0).mean()), 2), pf=round(float(xx[xx > 0].sum() / gl), 3) if gl > 0 else None, total=round(float(x.sum())),
                por_dia=round(float(d.mean()), 1), sharpe=round(float(d.mean() / d.std() * np.sqrt(252)), 3), max_dd=round(float((eq - eq.cummax()).min())))


def auc(score, y):
    from sklearn.metrics import roc_auc_score
    return float(roc_auc_score(y, score)) if len(np.unique(y)) > 1 else float("nan")


def within_auc(F, score):
    """AUC dentro de cada módulo, promedio ponderado por operaciones (quita el efecto de la identidad del módulo)."""
    num = den = 0.0
    for m, g in F.groupby("mod"):
        if len(g) >= 30 and g.win.nunique() > 1:
            num += len(g) * auc(score[g.index], g.win); den += len(g)
    return num / den if den else float("nan")


def perm_test(F, skip, rng, n=NPERM):
    """Diferencia promedio(tomadas) - promedio(salteadas) contra permutaciones de la marca de salteada dentro de cada módulo."""
    x = F.x.to_numpy(); sk = skip.to_numpy().astype(bool)
    if sk.sum() == 0 or (~sk).sum() == 0: return float("nan"), float("nan")
    obs = x[~sk].mean() - x[sk].mean()
    groups = [np.nonzero((F["mod"] == m).to_numpy())[0] for m in F["mod"].unique()]
    cnt = 0
    for _ in range(n):
        p = sk.copy()
        for g in groups: p[g] = sk[rng.permutation(g)]
        cnt += (x[~p].mean() - x[p].mean()) >= obs
    return float(obs), float((cnt + 1) / (n + 1))


def evaluate(F2, lift, thr, days):
    skip = pd.Series(np.asarray(lift) < thr, index=F2.index) & F2.scored
    keep = (~skip).astype(float)
    sk, kp = F2[skip], F2[F2.scored & ~skip]
    return skip, keep, dict(salteadas=dict(n=int(len(sk)), wr=round(100 * float((sk.u > 0).mean()), 2) if len(sk) else None, prom=round(float(sk.x.mean()), 2) if len(sk) else None, total=round(float(sk.x.sum()))),
                            tomadas=dict(n=int(len(kp)), wr=round(100 * float((kp.u > 0).mean()), 2), prom=round(float(kp.x.mean()), 2), total=round(float(kp.x.sum()))),
                            todo=perf(F2, pd.Series(1.0, index=F2.index), days), politica=perf(F2, keep, days))


def run():
    from core import Data
    from news import NEWS
    from nt_compare import research_set
    warnings.filterwarnings("ignore")
    t0 = time.time(); rng = np.random.default_rng(20261213)
    X, _ = research_set("ultra_d4"); D = Data("nqdb.npz"); F = build_features(D, X, NEWS); print(f"{time.time() - t0:4.0f}s variables NQ {len(F)}", flush=True)
    mods = sorted(F["mod"][F.scored].unique())
    F1 = F[(F.date < T1_END) & F.scored].reset_index(drop=True); F2 = F[F.date >= T1_END].reset_index(drop=True)
    days2 = np.sort(F2.date.unique())
    out = dict(plan="docs/PLAN_2026-12-12_exp13_14.md", commit_plan="b03b4d1", n_T1=int(len(F1)), n_T2=int(len(F2)), n_T2_puntuadas=int(F2.scored.sum()), q=Q, variables=CTX, hgb=HGB,
               cobertura={c: round(float(F[c].notna().mean()), 3) for c in CTX})
    # ---- modelo primario
    oof = oof_lift(F1, mods, fit_hgb); thr = float(np.percentile(oof, Q)); out["umbral"] = thr
    out["T1_oof"] = dict(auc=auc(oof, F1.win), auc_dentro=within_auc(F1, pd.Series(oof, index=F1.index)),
                         salteadas_prom=round(float(F1.x[oof < thr].mean()), 2), tomadas_prom=round(float(F1.x[oof >= thr].mean()), 2))
    base = F1.groupby("mod").win.mean(); mdl = fit_hgb(design(F1, mods), F1.win)
    l2 = pd.Series(lift_of(mdl, design(F2, mods), F2["mod"], base), index=F2.index)
    skip, keep, ev = evaluate(F2, l2, thr, days2); out["T2"] = ev
    S2 = F2[F2.scored]
    out["T2"]["auc"] = auc(l2[S2.index], S2.win); out["T2"]["auc_dentro"] = within_auc(S2, l2)
    obs, p = perm_test(S2, skip[S2.index], rng); out["T2"]["dif_tomadas_menos_salteadas"] = obs; out["T2"]["p_permutacion"] = p
    halves = {}
    for nm, msk in (("2023-24", F2.date < HALF), ("2025-26", F2.date >= HALF)):
        G = F2[msk]; sk = G[skip[G.index]]; kp = G[G.scored & ~skip[G.index]]; dd = np.sort(G.date.unique())
        halves[nm] = dict(salteadas_n=int(len(sk)), salteadas_prom=round(float(sk.x.mean()), 2) if len(sk) else None, tomadas_prom=round(float(kp.x.mean()), 2),
                          sharpe_todo=perf(G, pd.Series(1.0, index=G.index), dd)["sharpe"], sharpe_politica=perf(G, keep[G.index], dd)["sharpe"])
    out["T2_mitades"] = halves
    # por módulo
    pm = []
    for m, g in S2.groupby("mod"):
        sk = g[skip[g.index]]; kp = g[~skip[g.index]]
        pm.append(dict(mod=m, n=int(len(g)), salteadas=int(len(sk)), salteadas_prom=round(float(sk.x.mean()), 1) if len(sk) else None, tomadas_prom=round(float(kp.x.mean()), 1) if len(kp) else None))
    out["T2_por_modulo"] = pm
    # ---- criterio 4: set de paridad en MNQ con el mismo modelo congelado
    XM, _ = research_set("ultra_d4_mnq"); DM = Data("mnq_fut.npz"); FM = build_features(DM, XM, NEWS); print(f"{time.time() - t0:4.0f}s variables MNQ {len(FM)}", flush=True)
    FM = FM[FM.date >= 20240101].reset_index(drop=True)
    lm = pd.Series(lift_of(mdl, design(FM, mods), FM["mod"], base), index=FM.index)
    skm, kpm, evm = evaluate(FM, lm, thr, np.sort(FM.date.unique())); SM = FM[FM.scored]
    evm["auc"] = auc(lm[SM.index], SM.win); evm["auc_dentro"] = within_auc(SM, lm); evm["desde"] = int(FM.date.min()); evm["hasta"] = int(FM.date.max())
    out["MNQ"] = evm
    # ---- decisión
    c1 = bool(obs > 0 and p < 0.05)
    c2 = bool(ev["politica"]["sharpe"] > ev["todo"]["sharpe"] and ev["politica"]["total"] >= 0.95 * ev["todo"]["total"])
    c3 = bool(all(h["salteadas_prom"] is not None and h["salteadas_prom"] < h["tomadas_prom"] for h in halves.values()))
    c4 = bool(evm["salteadas"]["prom"] is not None and evm["salteadas"]["prom"] < evm["tomadas"]["prom"])
    out["criterios"] = dict(c1_salteadas_rinden_menos_p05=c1, c2_sharpe_sube_y_total_95=c2, c3_dos_mitades=c3, c4_mnq=c4); out["pasa"] = bool(c1 and c2 and c3 and c4)
    print(f"{time.time() - t0:4.0f}s primario listo: criterios {out['criterios']} -> pasa {out['pasa']}", flush=True)
    # ---- informativos (no deciden)
    inf = {}
    oofL = oof_lift(F1, mods, fit_logit); thrL = float(np.percentile(oofL, Q)); mL = fit_logit(design(F1, mods), F1.win)
    lL = pd.Series(lift_of(mL, design(F2, mods), F2["mod"], base), index=F2.index); skL, kpL, evL = evaluate(F2, lL, thrL, days2)
    inf["logistica"] = dict(auc=auc(lL[S2.index], S2.win), auc_dentro=within_auc(S2, lL), salteadas=evL["salteadas"], tomadas=evL["tomadas"], politica=evL["politica"])
    top = float(np.percentile(oof, 100 - Q)); mult = pd.Series(np.where((l2 >= top) & F2.scored, 2.0, 1.0), index=F2.index)
    inf["duplicar_20_superior"] = dict(n_duplicadas=int((mult > 1).sum()), prom_duplicadas=round(float(F2.x[mult > 1].mean()), 2), prom_resto=round(float(F2.x[mult == 1].mean()), 2), **perf(F2, None, days2, mult=mult))
    wf = []; FS = F[F.scored]
    for Y in (2023, 2024, 2025, 2026):
        tr = FS[FS.date < Y * 10000].reset_index(drop=True); te = F[(F.date // 10000) == Y].reset_index(drop=True)
        o = oof_lift(tr, mods, fit_hgb); th = float(np.percentile(o, Q)); m_ = fit_hgb(design(tr, mods), tr.win); b_ = tr.groupby("mod").win.mean()
        ll = pd.Series(lift_of(m_, design(te, mods), te["mod"], b_), index=te.index); sk_, kp_, e_ = evaluate(te, ll, th, np.sort(te.date.unique())); St = te[te.scored]
        wf.append(dict(anio=Y, n_train=int(len(tr)), auc_dentro=within_auc(St, ll), salteadas_n=e_["salteadas"]["n"], salteadas_prom=e_["salteadas"]["prom"], tomadas_prom=e_["tomadas"]["prom"],
                       sharpe_todo=e_["todo"]["sharpe"], sharpe_politica=e_["politica"]["sharpe"], total_todo=e_["todo"]["total"], total_politica=e_["politica"]["total"]))
    inf["walk_forward"] = wf
    # nulo: reentrenar con las variables de contexto mezcladas dentro de cada módulo en T1
    dS = []; dD = []; X1 = design(F1, mods)
    for k in range(NSHUF):
        Xs = X1.copy(); perm = np.arange(len(F1))
        for m in mods:
            g = np.nonzero((F1["mod"] == m).to_numpy())[0]; perm[g] = rng.permutation(g)
        Xs[CTX] = X1[CTX].to_numpy()[perm]
        Fs = F1.copy(); Fs[CTX] = F1[CTX].to_numpy()[perm]
        o = oof_lift(Fs, mods, fit_hgb); th = float(np.percentile(o, Q)); m_ = fit_hgb(Xs, F1.win)
        ll = pd.Series(lift_of(m_, design(F2, mods), F2["mod"], base), index=F2.index); sk_, kp_, e_ = evaluate(F2, ll, th, days2)
        dS.append(e_["politica"]["sharpe"] - e_["todo"]["sharpe"])
        dD.append((e_["tomadas"]["prom"] - e_["salteadas"]["prom"]) if e_["salteadas"]["prom"] is not None else 0.0)
    obsS = ev["politica"]["sharpe"] - ev["todo"]["sharpe"]; obsD = ev["tomadas"]["prom"] - ev["salteadas"]["prom"]
    inf["nulo_variables_mezcladas"] = dict(n=NSHUF, d_sharpe_obs=round(obsS, 3), d_sharpe_nulo_p50=round(float(np.median(dS)), 3), d_sharpe_nulo_p95=round(float(np.percentile(dS, 95)), 3),
                                           p_sharpe=float((np.sum(np.array(dS) >= obsS) + 1) / (NSHUF + 1)), dif_obs=round(obsD, 2), dif_nulo_p50=round(float(np.median(dD)), 2),
                                           dif_nulo_p95=round(float(np.percentile(dD, 95)), 2), p_dif=float((np.sum(np.array(dD) >= obsD) + 1) / (NSHUF + 1)))
    try:
        from sklearn.inspection import permutation_importance
        pi = permutation_importance(mdl, design(F1, mods), F1.win, n_repeats=5, random_state=0, scoring="roc_auc")
        cols = list(design(F1, mods).columns); order = np.argsort(-pi.importances_mean)[:10]
        inf["importancia_T1"] = [dict(variable=cols[i], caida_auc=round(float(pi.importances_mean[i]), 4)) for i in order]
    except Exception as e:
        inf["importancia_T1"] = str(e)
    out["informativo"] = inf
    print(f"{time.time() - t0:4.0f}s listo", flush=True)
    return out


def selftest(n=60):
    """Sin lookahead: las variables de mercado de una operación no cambian si se alteran las barras desde la de entrada en adelante (salvo su apertura)."""
    from core import Data
    from nt_compare import research_set
    warnings.filterwarnings("ignore")
    X, _ = research_set("ultra_d4"); D = Data("nqdb.npz"); rng = np.random.default_rng(7); cols = BASE12 + ["srng", "rvol", "v30", "act60", "eff60", "m60"]
    ref = build_features(D, X, {"CPI": [], "NFP": [], "FOMC": []}); day_of = pd.Series(np.arange(D.nd), index=D.daydate).groupby(level=0).last(); bad = 0
    for k in rng.choice(len(ref), n, replace=False):
        r = ref.iloc[[k]]; d = day_of[int(r.date.iloc[0])]; a, b = D.ds[d], D.de[d] + 1; i = a + min(int(np.searchsorted(D.sm[a:b], int(r.tin.iloc[0]))), b - a - 1)
        keep = {nm: getattr(D, nm)[i:b].copy() for nm in "ohlcv"}; o_i = D.o[i]
        for nm in "ohlc": getattr(D, nm)[i:b] = 1.0
        D.v[i:b] = 1e9; D.o[i] = o_i
        got = build_features(D, r[["date", "mod", "tin", "tout", "d", "u", "w"]], {"CPI": [], "NFP": [], "FOMC": []})
        for nm in "ohlcv": getattr(D, nm)[i:b] = keep[nm]
        pre = int(r.tin.iloc[0]) < 930
        for c in cols:
            x, y = float(r[c].iloc[0]), float(got[c].iloc[0])
            if not ((np.isnan(x) and np.isnan(y)) or abs(x - y) < 1e-9):
                bad += 1; print("DIFERENCIA", int(r.date.iloc[0]), r["mod"].iloc[0], c, x, y, "pre-RTH" if pre else "")
    print(f"selftest: {bad} diferencias en {n} operaciones x {len(cols)} variables")
    return bad


def _n(v, d=0):
    return "—" if v is None or (isinstance(v, float) and np.isnan(v)) else f"{v:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".").replace("-", "−")


def _u(v, d=0):
    if v is None or (isinstance(v, float) and np.isnan(v)): return "—"
    return ("−$" if v < 0 else "$") + _n(abs(v), d)


def write_md(o, path):
    L = []; A = L.append; T = o["T2"]; C = o["criterios"]; I = o["informativo"]; yn = lambda b: "cumple" if b else "**no cumple**"
    A("# Experimento 13: router de contexto con un modelo congelado — 2026-12-12\n")
    A(f"Regla pre-registrada: `docs/PLAN_2026-12-12_exp13_14.md` (commit `{o['commit_plan']}`). Script: `research/mine/exp13_router.py`. "
      f"Set de campaña `ultra_d4` sobre futuros reales de NQ: {_n(o['n_T1'])} operaciones puntuables en T1 (2020-10 a 2022-12, entrena) y {_n(o['n_T2'])} en T2 "
      f"(2023-01 a 2026-10, prueba; {_n(o['n_T2_puntuadas'])} puntuables, LON siempre se toma). Resultado por operación en USD por contrato MNQ por los lotes del módulo.\n")
    A("## Veredicto\n")
    A(f"**{'El router pasa los cuatro criterios.' if o['pasa'] else 'Descartado: el router no pasa la regla.'}**\n")
    A("| Criterio (en T2, modelo congelado) | Resultado | |\n|---|---|---|")
    A(f"| 1. Las salteadas rinden menos que las tomadas, p < 0,05 | tomadas {_u(T['tomadas']['prom'], 2)} por operación, salteadas {_u(T['salteadas']['prom'], 2)}; p = {_n(T['p_permutacion'], 3)} | {yn(C['c1_salteadas_rinden_menos_p05'])} |")
    A(f"| 2. Sube el Sharpe diario y el total no baja más de 5 % | Sharpe {_n(T['todo']['sharpe'], 2)} → {_n(T['politica']['sharpe'], 2)}; total {_u(T['todo']['total'])} → {_u(T['politica']['total'])} "
      f"({_n(100 * T['politica']['total'] / T['todo']['total'] - 100, 1).replace('-', '−')} %) | {yn(C['c2_sharpe_sube_y_total_95'])} |")
    h = o["T2_mitades"]
    A(f"| 3. En las dos mitades las salteadas rinden menos | 2023-24: salteadas {_u(h['2023-24']['salteadas_prom'], 2)} / tomadas {_u(h['2023-24']['tomadas_prom'], 2)}; "
      f"2025-26: {_u(h['2025-26']['salteadas_prom'], 2)} / {_u(h['2025-26']['tomadas_prom'], 2)} | {yn(C['c3_dos_mitades'])} |")
    M = o["MNQ"]
    A(f"| 4. Lo mismo en el set de paridad MNQ ({M['desde']}-{M['hasta']}) | salteadas {_u(M['salteadas']['prom'], 2)} / tomadas {_u(M['tomadas']['prom'], 2)} | {yn(C['c4_mnq'])} |")
    A("")
    A("## Qué tan bien ordena el modelo\n")
    A("| | AUC | AUC dentro de cada módulo |\n|---|---|---|")
    A(f"| T1, fuera de pliegue | {_n(o['T1_oof']['auc'], 3)} | {_n(o['T1_oof']['auc_dentro'], 3)} |")
    A(f"| T2, modelo congelado | {_n(T['auc'], 3)} | {_n(T['auc_dentro'], 3)} |")
    A(f"| MNQ, modelo congelado | {_n(M['auc'], 3)} | {_n(M['auc_dentro'], 3)} |")
    A("\n0,50 = no ordena nada. El AUC global incluye lo que el puntaje arrastra del módulo; el de adentro de cada módulo es lo que agrega el contexto.\n")
    A("## Política en T2\n")
    A("| | Operaciones | Winrate | PF | Total | Por día | Sharpe | Mayor caída |\n|---|---|---|---|---|---|---|---|")
    for nm, k in (("Tomar todo", "todo"), ("Saltear el 20 % peor según el modelo", "politica")):
        r = T[k]; A(f"| {nm} | {_n(r['n'])} | {_n(r['wr'], 1)} % | {_n(r['pf'], 2)} | {_u(r['total'])} | {_u(r['por_dia'], 1)} | {_n(r['sharpe'], 2)} | {_u(r['max_dd'])} |")
    A(f"\nSalteadas: {_n(T['salteadas']['n'])} operaciones, winrate {_n(T['salteadas']['wr'], 1)} %, total {_u(T['salteadas']['total'])}. "
      f"En T1 fuera de pliegue las salteadas daban {_u(o['T1_oof']['salteadas_prom'], 2)} por operación y las tomadas {_u(o['T1_oof']['tomadas_prom'], 2)}.\n")
    A("## Informativo (no decide)\n")
    lg = I["logistica"]
    A(f"- **Regresión logística L2 (C = 0,05):** AUC dentro de módulo {_n(lg['auc_dentro'], 3)}; salteadas {_u(lg['salteadas']['prom'], 2)} / tomadas {_u(lg['tomadas']['prom'], 2)}; "
      f"Sharpe {_n(T['todo']['sharpe'], 2)} → {_n(lg['politica']['sharpe'], 2)}.")
    du = I["duplicar_20_superior"]
    A(f"- **Duplicar el 20 % superior:** las duplicadas dan {_u(du['prom_duplicadas'], 2)} por operación contra {_u(du['prom_resto'], 2)} del resto; Sharpe {_n(T['todo']['sharpe'], 2)} → {_n(du['sharpe'], 2)}, "
      f"mayor caída {_u(T['todo']['max_dd'])} → {_u(du['max_dd'])}.")
    nu = I["nulo_variables_mezcladas"]
    A(f"- **Control con las variables mezcladas** ({nu['n']} reentrenamientos): cambio de Sharpe observado {_n(nu['d_sharpe_obs'], 2)} contra mediana {_n(nu['d_sharpe_nulo_p50'], 2)} y "
      f"percentil 95 {_n(nu['d_sharpe_nulo_p95'], 2)} del control (p = {_n(nu['p_sharpe'], 2)}); diferencia tomadas − salteadas {_u(nu['dif_obs'], 2)} contra p95 {_u(nu['dif_nulo_p95'], 2)} (p = {_n(nu['p_dif'], 2)}).")
    A("- **Walk-forward por año** (reentrena con todo lo anterior):\n")
    A("| Año | Entrena con | AUC dentro de módulo | Salteadas $/op | Tomadas $/op | Sharpe todo → política | Total todo → política |\n|---|---|---|---|---|---|---|")
    for w in I["walk_forward"]:
        A(f"| {w['anio']} | {_n(w['n_train'])} | {_n(w['auc_dentro'], 3)} | {_n(w['salteadas_prom'], 2)} | {_n(w['tomadas_prom'], 2)} | {_n(w['sharpe_todo'], 2)} → {_n(w['sharpe_politica'], 2)} | {_u(w['total_todo'])} → {_u(w['total_politica'])} |")
    A("")
    if isinstance(I.get("importancia_T1"), list):
        A("- **Variables que más pesan en T1** (caída de AUC al mezclarlas; dentro de la muestra de entrenamiento): " + ", ".join(f"{x['variable']} ({_n(x['caida_auc'], 3)})" for x in I["importancia_T1"][:8]) + ".\n")
    A("## Por módulo en T2\n")
    A("| Módulo | Operaciones | Salteadas | Salteadas $/op | Tomadas $/op |\n|---|---|---|---|---|")
    for r in sorted(o["T2_por_modulo"], key=lambda r: -r["n"]):
        A(f"| {r['mod']} | {_n(r['n'])} | {_n(r['salteadas'])} | {_n(r['salteadas_prom'], 1)} | {_n(r['tomadas_prom'], 1)} |")
    A("\n## Límites\n")
    A("- T2 es un solo camino histórico y la estrategia se diseñó conociendo 2020-26.")
    A("- El set MNQ del criterio 4 se solapa con T2: no es una prueba independiente.")
    A("- Un solo modelo y un solo umbral, fijados antes de ver T2. No se probaron otros después.\n")
    open(path, "w").write("\n".join(L))


if __name__ == "__main__":
    JS = os.path.join(HERE, "exp13_router.json")
    if "--selftest" in sys.argv: sys.exit(1 if selftest() else 0)
    if "--md" in sys.argv: out = json.load(open(JS))
    else:
        out = run(); json.dump(out, open(JS, "w"), indent=1)
    write_md(out, os.path.join(HERE, "..", "..", "docs", "experimentos", "13_router_contexto.md"))
    print(json.dumps(dict(criterios=out["criterios"], pasa=out["pasa"]), ensure_ascii=False))
