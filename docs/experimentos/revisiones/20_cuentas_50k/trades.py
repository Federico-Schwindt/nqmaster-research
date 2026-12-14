"""Preguntas 5 (tope de 30 micros a 2 contratos) y 6 (duración de las operaciones). Solo lectura de la lista de trades de campaña (nt_compare.research_set('ultra_d4')).
Correr desde base/research/mine (los módulos abren archivos con ruta relativa)."""
import os, sys, json, pickle
import numpy as np, pandas as pd
os.environ.setdefault("NQ_SCRATCH", "/home/user/nqmaster-research/research/tmp/scratch")
sys.path.insert(0, os.getcwd()); sys.path.insert(0, os.path.join(os.getcwd(), ".."))
import nt_compare
r = nt_compare.research_set("ultra_d4"); df = (r[0] if isinstance(r, tuple) else r).reset_index(drop=True)
print("trades", len(df), "fechas", df.date.min(), df.date.max(), "columnas", list(df.columns))
print(df.head(5).to_string()); print("w:", df.w.value_counts().to_dict()); print("mods:", df["mod"].value_counts().to_dict())
dur = (df.tout - df.tin).to_numpy(); win = (df.u > 0).to_numpy()
print("\nduración = tout - tin (minutos de barra; acct_2027: tout = minuto de salida + 1, así que 1 = entra y sale dentro de la misma barra de 1 minuto)")
print("min", dur.min(), "p1", np.percentile(dur, 1), "p5", np.percentile(dur, 5), "p25", np.percentile(dur, 25), "mediana", np.median(dur), "p75", np.percentile(dur, 75))
for per, m in (("todo", np.ones(len(df), bool)), ("2020-22", (df.date < 20230101).to_numpy()), ("2023-26", (df.date >= 20230101).to_numpy())):
    row = {}
    for lab, sel in (("todas", m), ("ganadoras", m & win)):
        d = dur[sel]; row[lab] = dict(n=int(sel.sum()), **{f"<= {q} barras": round(100 * float((d <= q).mean()), 2) for q in (0, 1, 2, 3, 5)})
    print(per, json.dumps(row, ensure_ascii=False))
print("\npor módulo, % de operaciones GANADORAS con duración <= 1 barra y <= 2 barras:")
g = df[win].assign(dur=dur[win]).groupby("mod")["dur"].agg(n="size", le1=lambda x: 100 * (x <= 1).mean(), le2=lambda x: 100 * (x <= 2).mean(), med="median")
print(g.sort_values("le1", ascending=False).head(12).round(1).to_string())
# peso por lotes (w): FundedNext cuenta operaciones; con w > 1 una señal son varias órdenes iguales
print("\nponderado por lotes w: ganadoras <= 1 barra:", round(100 * float((df.w[win] * (dur[win] <= 1)).sum() / df.w[win].sum()), 2), "%")

# tope de micros abiertos: pico sin tope y entradas recortadas con tope 30, a 1, 2 y 3 contratos
print("\ntope de micros abiertos (misma lógica que exp12_sens.cap_check, escrita de nuevo):")
for k in (1, 2, 3):
    for cap in (30, 10 ** 6):
        kept = np.ones(len(df)); peak = []
        for _, gdf in df.groupby("date", sort=False):
            gdf = gdf.sort_values(["tin", "tout"]); op = []; mx = 0.0
            for i, tin, tout, w in zip(gdf.index, gdf.tin.values, gdf.tout.values, gdf.w.values):
                op = [(to, q) for to, q in op if to > tin]; cur = sum(q for _, q in op); want = k * w; q = max(0.0, min(want, cap - cur)); kept[i] = q / want
                if q > 0: op.append((tout, q))
                mx = max(mx, cur + q)
            peak.append(mx)
        peak = np.array(peak)
        print(f"  {k} contrato(s), tope {'30' if cap == 30 else 'sin tope'}: pico mediana {np.median(peak):.0f} p90 {np.percentile(peak, 90):.0f} p99 {np.percentile(peak, 99):.0f} máx {peak.max():.0f}; días con pico > 30: {int((peak > 30).sum())} de {len(peak)}; "
              f"entradas recortadas {100 * float((kept < 1).mean()):.3f} % ({int((kept < 1).sum())} de {len(df)}); P&L que queda {100 * float((df.u * kept * df.w).sum() / (df.u * df.w).sum()):.2f} %")

# ¿es el mismo conjunto de trades que alimenta los caminos de la simulación? P&L diario de la lista contra FIN de la mezcla (0,4)
days, M = pickle.load(open(os.environ["NQ_SCRATCH"] + "/prop_wf_mix.pkl", "rb")); FIN = M[(0, 4)][2]
S = df["mod"].isin(["MOM1030", "CPI09"])
for lab, val in (("u*w", df.u * df.w), ("u*(4 si MOM1030/CPI09, si no w)", df.u * np.where(S, 4.0, df.w)), ("u", df.u)):
    dd = val.groupby(df.date).sum().reindex(days, fill_value=0.0).to_numpy()
    print(f"P&L diario {lab}: suma {dd.sum():.0f} vs FIN {FIN.sum():.0f}; correlación diaria {np.corrcoef(dd, FIN)[0, 1]:.4f}; días con trades en la lista {int((dd != 0).sum())}, días con FIN != 0 {int((FIN != 0).sum())}")
