"""Pregunta 4: la regla del plan (puntos 1 a 6) recalculada desde exp20_50k.json con código propio. Solo lee el JSON."""
import json
J = json.load(open("/home/user/nqmaster-research/research/mine/exp20_50k.json")); C = J["candidatos"]; V = J["veredicto"]
BASE = "Lucid Flex 25K (c) $97 sin límite, 40 % | eval 1c | corte 450"
COMP = ("lucid50", "mffu50", "mffu50_dll", "fnflex50")
g = lambda k, e, per, q, rd="principal": C[k]["r"][rd][f"{e} | {per}"][q]
comp = [k for k, c in C.items() if c["grupo"] in COMP]
from collections import Counter
print("compiten", len(comp), dict(Counter(C[k]["grupo"] for k in comp)), "| grupos en el JSON:", dict(Counter(c["grupo"] for c in C.values())))

def cumple(k, per, rd="principal"):
    return g(k, "menos_35", per, "P_ruina", rd) <= 25.0 and g(k, "completo", per, "P_ruina", rd) <= 10.0 and g(k, "menos_35", per, "neto_med", rd) > 0

def regla(rd_of, rd_base, margen=2.0, con_3b=True, verbose=True):
    pri = lambda k, per="T1": g(k, "menos_35", per, "p44", rd_of(k)); pb = {per: g(BASE, "menos_35", per, "p44", rd_base) for per in ("T1", "T2")}
    el = [k for k in comp if cumple(k, "T1", rd_of(k))]
    if verbose: print("  1. elegibles en T1:", len(el), dict(Counter(C[k]["grupo"] for k in el)))
    if not el: return "sin cambio (sin elegibles)", None
    rank = sorted(el, key=lambda k: (-pri(k), k)); best = rank[0]
    if verbose:
        print("  2. mejor de T1:", best, "=", round(pri(best), 1), "| base", pb["T1"], "| top 6:", [(k.split(" | ", 1)[0][:22] + " | " + k.split(" | ", 1)[1], round(pri(k), 1)) for k in rank[:6]])
    if round(10 * pri(best)) - round(10 * pb["T1"]) <= round(10 * margen): return "sin cambio (3a: no supera el margen)", best
    pick = best; luc = [k for k in rank if C[k]["grupo"] == "lucid50"]
    if con_3b and C[best]["grupo"] != "lucid50" and luc:
        l = luc[0]
        if verbose: print(f"  3b. mejor Lucid 50K elegible: {l} = {pri(l):.1f}; distancia a la mejor {pri(best) - pri(l):.1f}; sobre la base {pri(l) - pb['T1']:.1f}; empatadas con ella: {[k for k in luc if pri(k) == pri(l)]}")
        if round(10 * pri(best)) - round(10 * pri(l)) <= round(10 * margen) and round(10 * pri(l)) - round(10 * pb["T1"]) > round(10 * margen): pick = l
    rd = rd_of(pick); a = lambda q, e="menos_35": g(pick, e, "T2", q, rd); nb = g(BASE, "menos_35", "T2", "neto_med", rd_base)
    c4 = dict(restricciones=cumple(pick, "T2", rd), ruina35=a("P_ruina"), ruina_completo=a("P_ruina", "completo"), primaria=a("p44"), primaria_base=pb["T2"], neto=a("neto_med"), neto_min=0.9 * nb)
    conf = c4["restricciones"] and c4["primaria"] > pb["T2"] and c4["neto"] >= 0.9 * nb
    if verbose: print("  4. elegida:", pick, "| T2:", {k: (round(v, 1) if isinstance(v, float) else v) for k, v in c4.items()}, "-> confirma" if conf else "-> NO confirma")
    return ("pasa el punto 4" if conf else "sin cambio (6: no confirma en T2)"), pick

print("\nREGLA PRINCIPAL (precio principal, base a $97)")
res, pick = regla(lambda k: "principal", "principal")
print("  =>", res, "| JSON:", V["texto"], "|", V.get("motivo"), "| elegida JSON:", V.get("elegida"), "| coincide la elegida:", pick == V.get("elegida"))
print("\nSIN LA CLÁUSULA 3b (contrafáctico, no es la regla)")
res2, pick2 = regla(lambda k: "principal", "principal", con_3b=False)
if res2 == "pasa el punto 4":
    rd = "adversa" if "adversa" in C[pick2]["r"] else "principal"; a = lambda q, e="menos_35": g(pick2, e, "T2", q, rd)
    print(f"  => pasa el punto 4; punto 5 ({rd} contra la base con cupón): caja agotada {a('P_ruina'):.1f} / completo {a('P_ruina', 'completo'):.1f}, primaria {a('p44'):.1f} vs {g(BASE, 'menos_35', 'T2', 'p44', 'cupon'):.1f}, "
          f"neto {a('neto_med'):.0f} vs 0,9 x {g(BASE, 'menos_35', 'T2', 'neto_med', 'cupon'):.0f} -> {'se sostiene' if cumple(pick2, 'T2', rd) and a('p44') > g(BASE, 'menos_35', 'T2', 'p44', 'cupon') and a('neto_med') >= 0.9 * g(BASE, 'menos_35', 'T2', 'neto_med', 'cupon') else 'NO se sostiene'}; máximo para FundedNext: cambio condicional")
print("\nCON CUPONES (informativa)")
res3, pick3 = regla(lambda k: "cupon" if "cupon" in C[k]["r"] else "principal", "cupon")
print("  =>", res3, "| JSON:", V["con_cupones"]["texto"], "|", V["con_cupones"].get("elegida"))
print("\nSensibilidad del margen de 3b (contrafáctico): con qué margen deja de elegirse la Lucid")
for m in (0.4, 0.5, 1.0, 2.0):
    r_, p_ = regla(lambda k: "principal", "principal", margen=m, verbose=False); print(f"  margen {m}: {r_} | {p_}")

# pista FundedNext: cuántas de las 18 configuraciones (lectura dura) 'dominan' a la base en p44, caja agotada y neto mediano, con -35 %, en los dos períodos
print("\nFundedNext Flex 50K (18 configuraciones, lectura dura): dominio sobre la base a $97 con −35 % en los dos períodos")
fn = [k for k in comp if C[k]["grupo"] == "fnflex50"]; n = 0
for k in sorted(fn, key=lambda k: -g(k, "menos_35", "T1", "p44")):
    d = [all(g(k, "menos_35", per, q) > g(BASE, "menos_35", per, q) for per in ("T1", "T2")) for q in ("p44", "neto_med")] + [all(g(k, "menos_35", per, "P_ruina") < g(BASE, "menos_35", per, "P_ruina") for per in ("T1", "T2"))]
    dc = all(g(k, "menos_35", per, "P_ruina") < g(BASE, "menos_35", per, "P_ruina", "cupon") for per in ("T1", "T2"))
    n += all(d)
    print(f"  {k.split(' | ', 1)[1]:44s} p44 {g(k, 'menos_35', 'T1', 'p44'):5.1f}/{g(k, 'menos_35', 'T2', 'p44'):5.1f} caja {g(k, 'menos_35', 'T1', 'P_ruina'):5.1f}/{g(k, 'menos_35', 'T2', 'P_ruina'):5.1f} neto {g(k, 'menos_35', 'T1', 'neto_med'):6.0f}/{g(k, 'menos_35', 'T2', 'neto_med'):6.0f} "
          f"p10 {g(k, 'menos_35', 'T1', 'neto_p10'):6.0f}/{g(k, 'menos_35', 'T2', 'neto_p10'):6.0f} | mejor en p44 {d[0]}, neto {d[1]}, caja {d[2]} | caja mejor que la base con cupón: {dc}")
print("  dominan (p44, neto y caja, los dos períodos):", n, "de", len(fn))
print("  base $97:", [(q, g(BASE, "menos_35", "T1", q), g(BASE, "menos_35", "T2", q)) for q in ("p44", "P_ruina", "neto_med", "neto_p10", "P_anio_neg")])
print("  base cupón:", [(q, g(BASE, "menos_35", "T1", q, "cupon"), g(BASE, "menos_35", "T2", q, "cupon")) for q in ("p44", "P_ruina", "neto_med", "neto_p10", "P_anio_neg")])
print("\ncontroles del JSON:", {k: v.get("ok") for k, v in J["controles"].items() if isinstance(v, dict)}, "criticos_ok", J["controles"]["criticos_ok"], "| edge cero con neto positivo:", V["edge_cero_neto_positivo"])
print("estabilidad:", json.dumps(J["estabilidad"], ensure_ascii=False))
