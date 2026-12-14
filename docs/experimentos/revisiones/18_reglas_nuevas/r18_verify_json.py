"""Independent recomputation of the pre-registered verdict from exp18_new_rules.json and full comparison of the report tables with the JSON."""
import os as _os, sys as _sys
_HERE = _os.path.dirname(_os.path.abspath(__file__)); _MINE = _os.path.normpath(_os.path.join(_HERE, "..", "..", "..", "..", "research", "mine"))
_os.chdir(_MINE)  # el motor abre sus archivos con rutas relativas a research/mine
import json, re, sys
J = _os.path.join(_MINE, "exp18_new_rules.json")
MD = _os.path.normpath(_os.path.join(_HERE, "..", "..", "18_reglas_nuevas.md"))
o = json.load(open(J)); C = o["candidatos"]; V = o["veredicto"]
BASE = "Lucid Flex 25K (c) $97 sin límite, 40 % | eval 1c | corte 560"
g = lambda k, e, per, key, rd="principal": C[k]["r"][rd][f"{e} | {per}"][key]

def cons_ok(k, per, rd="principal"):
    return g(k, "menos_35", per, "P_ruina", rd) <= 25.0 and g(k, "completo", per, "P_ruina", rd) <= 10.0 and g(k, "menos_35", per, "neto_med", rd) > 0

comp = [k for k in C if C[k]["grupo"] in ("lucid", "fnext", "mffu")]
elig = [k for k in comp if cons_ok(k, "T1")]
print("compiten", len(comp), "elegibles T1", len(elig), "| JSON:", V["candidatos"], V["elegibles_T1"])
p = lambda k, per="T1": g(k, "menos_35", per, "p44")
top = max(p(k) for k in elig); best = sorted([k for k in elig if p(k) == top])
print("mejor T1:", best, top)
luc = [k for k in elig if C[k]["grupo"] == "lucid"]; bl = max(luc, key=p)
print("mejor lucid T1:", bl, p(bl), "gap", round(top - p(bl), 2), "-> empate?", top - p(bl) <= 2.0)
pick = bl if (C[best[0]]["grupo"] != "lucid" and top - p(bl) <= 2.0) else best[0]
print("elegida:", pick, "| JSON:", V["elegido"], "| igual:", pick == V["elegido"])
a35 = lambda k, key: g(k, "menos_35", "T2", key)
conf = cons_ok(pick, "T2") and a35(pick, "p44") > a35(BASE, "p44") and a35(pick, "neto_med") >= 0.9 * a35(BASE, "neto_med")
print("T2: restricciones", cons_ok(pick, "T2"), "p44", a35(pick, "p44"), "vs base", a35(BASE, "p44"), "neto", round(a35(pick, "neto_med")), "vs 0.9*base", round(0.9 * a35(BASE, "neto_med")), "-> confirma", conf, "| JSON:", V["confirmacion_T2"]["confirma"], V["texto"])
# what-if: every eligible candidate through step 4 (not the rule; shows how close anything is)
print("\nwhat-if (no es la regla): elegibles T1 que cumplirían el punto 4 en T2:")
for k in sorted(elig, key=lambda k: -p(k)):
    c4 = cons_ok(k, "T2") and a35(k, "p44") > a35(BASE, "p44") and a35(k, "neto_med") >= 0.9 * a35(BASE, "neto_med")
    if c4: print("   ", k, p(k), a35(k, "p44"), round(a35(k, "neto_med")))
# Lucid profit stop sub-rule
cs = [k for k in C if C[k]["plaza"].startswith("Lucid Flex 25K (c)")]
for size in ("1c", "2c"):
    t = {k: (p(k), p(k, "T2"), cons_ok(k, "T1"), cons_ok(k, "T2")) for k in cs if C[k]["evk"] == size}
    print("\nvariante (c)", size)
    for k, v in sorted(t.items(), key=lambda kv: -kv[1][0]): print("   ", k.split("|")[-1].strip(), v)
c1 = [k for k in cs if C[k]["evk"] == "1c"]; gbest = max(c1, key=p)
print("mejor corte T1 (1c):", gbest, "cambia:", gbest != BASE and cons_ok(gbest, "T2") and p(gbest, "T2") >= p(BASE, "T2"), "| JSON:", V["lucid_corte"]["cambia"])
call = max(cs, key=p); print("mejor corte T1 de (c) sin restringir a 1c ni a elegibles:", call, p(call))
# (a) vs base
av = [k for k in C if C[k]["plaza"].startswith("Lucid Flex 25K (a)") and cons_ok(k, "T1")]; a = max(av, key=p)
print("\n(a) mejor T1:", a, p(a), "T2", p(a, "T2"), "confirma:", cons_ok(a, "T2") and p(a, "T2") > p(BASE, "T2") and a35(a, "neto_med") >= 0.9 * a35(BASE, "neto_med"), "| JSON:", V["lucid_a_contra_c"]["confirma"])
ft = [k for k in C if C[k]["grupo"] == "ftmo" and cons_ok(k, "T1")]; f = max(ft, key=p)
print("FTMO mejor T1:", f, p(f), "T2 cumple", cons_ok(f, "T2"), "| JSON:", V["ftmo_condicional"]["mejor_T1"] == f, V["ftmo_condicional"]["confirma"])

# ---------------- report tables vs JSON
def num(s):
    s = s.strip().replace("%", "").replace("$", "").strip()
    if s in ("—", ""): return None
    return float(s.replace(".", "").replace(",", "."))
def fmt(v, d=0):
    return "—" if v is None else f"{v:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")
md = open(MD, encoding="utf-8").read().split("\n")
name2key = {k.replace(" | ", " · "): k for k in C}
def key_of(cell):
    c = re.sub(r"\s*\*\*\(.*?\)\*\*|\s*\*\(.*?\)\*", "", cell).strip()
    return name2key.get(c)
checked = 0; bad = []
sec = None; edge = None
EDG = {"### Edge completo": "completo", "### Edge −35 %": "menos_35", "### Edge cero": "cero"}
for ln in md:
    if ln.startswith("#"): sec = ln; edge = EDG.get(ln, edge if ln.startswith("###") else None); continue
    if not ln.startswith("|") or ln.startswith("|---") or ln.startswith("| Configuración") or ln.startswith("| #") or ln.startswith("| Edge"): continue
    cells = [x.strip() for x in ln.strip().strip("|").split("|")]
    def cmp(k, cell, e, key, d, rd="principal"):
        global checked
        exp = f"{fmt(g(k, e, 'T1', key, rd), d)} / {fmt(g(k, e, 'T2', key, rd), d)}"
        got = cell.replace("%", "").strip(); checked += 2
        if got != exp: bad.append((sec, k, e, key, got, exp))
    if sec.startswith("### Edge"):
        k = key_of(cells[0]); assert k, cells[0]
        for i, (key, d) in enumerate((("p22", 1), ("p44", 1), ("p66", 1), ("dias_med", 0), ("primer_cobro_med", 0), ("P_ruina", 1), ("neto_med", 0), ("neto_p10", 0), ("evals_anio", 1))): cmp(k, cells[2 + i], edge, key, d)
    elif sec.startswith("## Todas las configuraciones"):
        k = key_of(cells[1]); assert k, cells[1]
        cmp(k, cells[2], "menos_35", "p44", 1); cmp(k, cells[3], "menos_35", "dias_med", 0); cmp(k, cells[4], "menos_35", "P_ruina", 1); cmp(k, cells[5], "completo", "P_ruina", 1); cmp(k, cells[6], "menos_35", "neto_med", 0)
        checked += 1
        if (cells[7] == "sí") != cons_ok(k, "T1"): bad.append((sec, k, "cumple", cells[7]))
    elif sec.startswith("## Otras lecturas"):
        k = key_of(cells[0]); rd = {"precio principal": "principal", "con cupón": "cupon", "precio del sitio web": "adversa"}[cells[1]]
        cmp(k, cells[3], "menos_35", "p44", 1, rd); cmp(k, cells[4], "menos_35", "P_ruina", 1, rd); cmp(k, cells[5], "menos_35", "neto_med", 0, rd); cmp(k, cells[6], "menos_35", "neto_p10", 0, rd)
    elif sec.startswith("## Dentro de Lucid"):
        k = key_of(cells[0]); assert k, cells[0]
        for i, (key, d) in enumerate((("p44", 1), ("dias_med", 0), ("P_ruina", 1), ("neto_med", 0), ("evals_anio", 1))): cmp(k, cells[1 + i], "menos_35", key, d)
    elif sec.startswith("## FTMO"):
        k = key_of(cells[0]); assert k, cells[0]
        cmp(k, cells[1], "menos_35", "p44", 1); cmp(k, cells[2], "menos_35", "dias_med", 0); cmp(k, cells[3], "menos_35", "primer_cobro_med", 0); cmp(k, cells[4], "menos_35", "P_ruina", 1); cmp(k, cells[5], "completo", "P_ruina", 1)
        cmp(k, cells[6], "menos_35", "neto_med", 0); cmp(k, cells[7], "completo", "neto_med", 0); cmp(k, cells[8], "cero", "neto_med", 0); cmp(k, cells[9], "menos_35", "cuotas_anio", 1)
        exp = f"{'sí' if cons_ok(k, 'T1') else 'no'} / {'sí' if cons_ok(k, 'T2') else 'no'}"; checked += 2
        if cells[10] != exp: bad.append((sec, k, "cumple", cells[10], exp))
print("\ninforme vs JSON: celdas comparadas", checked, "diferencias", len(bad))
for b in bad[:20]: print("  DIFF", b)
# DLL diagnostic table
D = o["diagnostico_dll"]; nb = 0; nd = 0
for ln in md:
    if ln.startswith("| Edge completo | $") or ln.startswith("| Edge −35 % | $"):
        cells = [x.strip() for x in ln.strip().strip("|").split("|")]; e = "completo" if "completo" in cells[0] else "menos_35"; lim = cells[1].replace("$", "")
        a, b = D[f"{e} | T1 | {lim}"], D[f"{e} | T2 | {lim}"]
        exp = [f"{fmt(a['dias_pct'],1)} / {fmt(b['dias_pct'],1)} %", f"{fmt(a['cierre_sin'])} / {fmt(b['cierre_sin'])}", f"{fmt(a['cierre_con'])} / {fmt(b['cierre_con'])}", f"{fmt(a['costo_dia'],1)} / {fmt(b['costo_dia'],1)}",
               f"{fmt(100*a['costo_dia']/a['media_dia'])} / {fmt(100*b['costo_dia']/b['media_dia'])} %"]
        for x, y in zip(cells[2:], exp):
            nd += 2
            if x != y: nb += 1; print("  DLL DIFF", cells[:2], x, y)
rec = [v["cierre_sin"] - v["cierre_con"] for v in D.values()]; sh = [100 * v["costo_dia"] / v["media_dia"] for v in D.values()]
print("diagnóstico DLL: celdas", nd, "diferencias", nb, "| recuperan", round(min(rec)), "-", round(max(rec)), "| costo %", round(min(sh)), "-", round(max(sh)))
# ruin vs fees sanity: neto_p10 -970 = 10 x 97 etc.
for k in (BASE, "FundedNext Rapid Pro 25K | eval 2c | fondeada pide apenas puede, corte 250"):
    print(k[:40], {e: (g(k, e, "T1", "neto_p10"), g(k, e, "T2", "neto_p10")) for e in ("completo", "menos_35", "cero")})
