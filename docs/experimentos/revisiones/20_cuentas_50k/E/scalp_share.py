"""Hallazgo E: FundedNext descuenta la ganancia de operaciones < 10 s si pasa de 40 % de la ganancia (de las ganadoras) del ciclo.
Con datos de 1 minuto: tout = minuto de salida + 1, así que dur = tout - tin = 1 es 'entra y sale en la misma barra'. Toda operación < 10 s
tiene dur <= 2 (sale en el mismo minuto o en el siguiente): la fracción con dur <= 2 es una COTA SUPERIOR de la fracción < 10 s; la cota inferior es 0.
Lista de trades: nt_compare.research_set('ultra_d4') (correlación diaria 0,9988 con FIN de la mezcla (0,4), ver C_sens2.out).
Peso: el de la mezcla (0,4) de la simulación = 4 lotes en MOM1030/CPI09, w en el resto. Correr desde base/research/mine."""
import os, sys
import numpy as np, pandas as pd
os.environ.setdefault("NQ_SCRATCH", "/home/user/nqmaster-research/research/tmp/scratch")
sys.path.insert(0, os.getcwd()); sys.path.insert(0, os.path.join(os.getcwd(), ".."))
import nt_compare
r = nt_compare.research_set("ultra_d4"); df = (r[0] if isinstance(r, tuple) else r).reset_index(drop=True)
df["dur"] = df.tout - df.tin
df["lot"] = np.where(df["mod"].isin(["MOM1030", "CPI09"]), 4.0, df.w)
df["pnl"] = df.u * df.lot
print(f"trades {len(df)}  {df.date.min()}..{df.date.max()}  dur min {df.dur.min()}  dur==0: {(df.dur == 0).sum()}  dur==1: {(df.dur == 1).sum()}  dur==2: {(df.dur == 2).sum()}")
W = df[df.pnl > 0]
tot_w = W.pnl.sum(); tot_net = df.pnl.sum()
print(f"\nTODO: ganancia de ganadoras {tot_w:.0f}; neta {tot_net:.0f}")
for q in (1, 2):
    s = W.pnl[W.dur <= q].sum()
    print(f"  ganadoras con dur <= {q}: {100 * (W.dur <= q).mean():.2f} % de las ganadoras; {100 * s / tot_w:.2f} % de la ganancia de las ganadoras; {100 * s / tot_net:.2f} % de la ganancia neta")
print("\nPOR MÓDULO (ganadoras; % de la ganancia de las ganadoras del módulo y aporte al total de ganadoras)")
rows = []
for m, g in df.groupby("mod"):
    gw = g[g.pnl > 0]; sw = gw.pnl.sum()
    rows.append(dict(mod=m, n=len(g), gan=len(gw), gan_pnl=round(sw), neto=round(g.pnl.sum()),
                     pct_le1=round(100 * gw.pnl[gw.dur <= 1].sum() / sw, 1) if sw > 0 else np.nan,
                     pct_le2=round(100 * gw.pnl[gw.dur <= 2].sum() / sw, 1) if sw > 0 else np.nan,
                     aporte_le1_total=round(100 * gw.pnl[gw.dur <= 1].sum() / tot_w, 2), aporte_le2_total=round(100 * gw.pnl[gw.dur <= 2].sum() / tot_w, 2),
                     dur_med_gan=float(gw.dur.median()) if len(gw) else np.nan))
print(pd.DataFrame(rows).sort_values("aporte_le2_total", ascending=False).to_string(index=False))
# por ciclo: ventanas de 10 días hábiles con operaciones (un ciclo de FundedNext es >= 5 días que califican; con 2c suele durar 6-15 días)
print("\nPOR VENTANA (aproximación del ciclo): fracción de la ganancia de las ganadoras con dur <= 1 y dur <= 2, ventanas consecutivas de N días con operaciones")
days = np.sort(df.date.unique())
for N in (5, 10, 20):
    blk = {d: i // N for i, d in enumerate(days)}; df["blk"] = df.date.map(blk)
    gw = df[df.pnl > 0].groupby("blk")
    tot = gw.pnl.sum(); le1 = df[(df.pnl > 0) & (df.dur <= 1)].groupby("blk").pnl.sum().reindex(tot.index, fill_value=0) / tot
    le2 = df[(df.pnl > 0) & (df.dur <= 2)].groupby("blk").pnl.sum().reindex(tot.index, fill_value=0) / tot
    print(f"  N={N:2d}: {len(tot)} ventanas | dur<=1: mediana {100 * le1.median():.1f} %, p90 {100 * le1.quantile(.9):.1f} %, máx {100 * le1.max():.1f} %, ventanas >= 30 % {100 * (le1 >= .3).mean():.1f} %, >= 40 % {100 * (le1 >= .4).mean():.1f} %"
          f" | dur<=2 (cota superior de < 10 s): mediana {100 * le2.median():.1f} %, p90 {100 * le2.quantile(.9):.1f} %, máx {100 * le2.max():.1f} %, >= 30 % {100 * (le2 >= .3).mean():.1f} %, >= 40 % {100 * (le2 >= .4).mean():.1f} %")
for per, m in (("2020-22", df.date < 20230101), ("2023-26", df.date >= 20230101)):
    g = df[m & (df.pnl > 0)]; print(f"  {per}: dur<=1 {100 * g.pnl[g.dur <= 1].sum() / g.pnl.sum():.2f} %, dur<=2 {100 * g.pnl[g.dur <= 2].sum() / g.pnl.sum():.2f} % de la ganancia de las ganadoras")
