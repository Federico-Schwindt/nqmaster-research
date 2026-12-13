"""Complemento de la pregunta 2: horario de las operaciones (hora de cierre de FundedNext no encontrada en el relevamiento). Solo lectura."""
import os, sys
import numpy as np
os.environ.setdefault("NQ_SCRATCH", "/home/user/nqmaster-research/research/tmp/scratch")
sys.path.insert(0, os.getcwd()); sys.path.insert(0, os.path.join(os.getcwd(), ".."))
import nt_compare
r = nt_compare.research_set("ultra_d4"); df = (r[0] if isinstance(r, tuple) else r)
print("tin min/max", df.tin.min(), df.tin.max(), "| tout min/max", df.tout.min(), df.tout.max(), "(minutos del día; 570 = 9:30, 960 = 16:00)")
for lab, m in (("entra antes de 9:30 (tin < 570)", df.tin < 570), ("sale después de 16:00 (tout > 960)", df.tout > 960), ("sale después de 16:10 (tout > 970)", df.tout > 970), ("sale después de 17:00 (tout > 1020)", df.tout > 1020), ("entra después de 16:00", df.tin >= 960), ("entra de 18:00 en adelante", df.tin >= 1080)):
    print(f"  {lab}: {int(m.sum())} ({100 * m.mean():.1f} %), módulos {df['mod'][m].value_counts().head(6).to_dict()}, P&L u*w {float((df.u * df.w)[m].sum()):.0f} de {float((df.u * df.w).sum()):.0f}")
g = df.groupby("mod").agg(n=("tin", "size"), tin_min=("tin", "min"), tin_med=("tin", "median"), tout_max=("tout", "max"), pnl=("u", "sum"))
print(g.sort_values("tin_min").to_string())
