"""Hallazgo A: base, Lucid 50K elegida y FundedNext 2c con y sin la condición 'saldo > el que dejó el último retiro' (Lucid).
Lee reimpl_out.json (re-implementación independiente; reimpl.py). Imprime también la diferencia contra el JSON publicado."""
import json, os
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
d = json.load(open(os.path.join(H, "reimpl_out.json")))
rows = [("base25+ganancia_ciclo", "base 25K (motor = con condición)"), ("base25", "base 25K literal (sin condición)"),
        ("lucid50_2c+ganancia_ciclo", "Lucid 50K 2c 1080 (motor)"), ("lucid50_2c", "Lucid 50K 2c literal"),
        ("fn2c", "FundedNext 2c 900 apenas puede"), ("fn2c_blanda", "FundedNext 2c piso blando")]
for edge in ("menos_35", "completo", "cero"):
    print(f"\n== edge {edge}   (T1 / T2)")
    print(f"{'config':38s} {'p44':>13s} {'caja agot':>13s} {'neto med':>15s} {'neto p10':>15s} {'anio<0':>13s} {'evals':>11s}  maxdif_vs_json")
    for k, lab in rows:
        a = d[k][f"{edge} | T1"]; b = d[k][f"{edge} | T2"]
        md = max(max(abs(v) for v in a["dif_vs_json"].values()), max(abs(v) for v in b["dif_vs_json"].values()))
        print(f"{lab:38s} {a['p44']:5.1f} / {b['p44']:5.1f} {a['P_ruina']:5.1f} / {b['P_ruina']:5.1f} {a['neto_med']:6.0f} / {b['neto_med']:6.0f} "
              f"{a['neto_p10']:6.0f} / {b['neto_p10']:6.0f} {a['P_anio_neg']:5.1f} / {b['P_anio_neg']:5.1f} {a['evals_anio']:4.1f} / {b['evals_anio']:4.1f}  {md:.3g}")
# Regla con la lectura literal (sin condición en Lucid), solo sobre estas configuraciones
print("\n== Regla, lectura literal (aproximación: solo las 3 configuraciones re-implementadas; las demás Lucid 50K no están re-implementadas)")
B = d["base25"]; L = d["lucid50_2c"]; F = d["fn2c"]
for per in ("T1", "T2"):
    b = B[f"menos_35 | {per}"]; l = L[f"menos_35 | {per}"]; f = F[f"menos_35 | {per}"]
    lc = L[f"completo | {per}"]; fc = F[f"completo | {per}"]
    print(per, f"base p44 {b['p44']:.1f} neto {b['neto_med']:.0f} | Lucid50 p44 {l['p44']:.1f} (Δ {l['p44']-b['p44']:+.1f}) ruina35 {l['P_ruina']:.1f} ruinaC {lc['P_ruina']:.1f} neto {l['neto_med']:.0f} (≥0,9×base {l['neto_med']>=0.9*b['neto_med']})"
          f" | FN2c p44 {f['p44']:.1f} (Δ {f['p44']-b['p44']:+.1f}) ruina35 {f['P_ruina']:.1f} ruinaC {fc['P_ruina']:.1f} neto {f['neto_med']:.0f} (≥0,9×base {f['neto_med']>=0.9*b['neto_med']})")
