"""exp18_report.py: arma docs/experimentos/18_reglas_nuevas.md desde exp18_new_rules.json (lo llama exp18_new_rules.py; no calcula nada)."""
import os, sys, json

HERE = os.path.dirname(os.path.abspath(__file__))
ED = (("completo", "Edge completo"), ("menos_35", "Edge −35 %"), ("cero", "Edge cero"))
RD = {"principal": "precio principal", "cupon": "con cupón", "adversa": "precio del sitio web"}


def n(v, d=0):
    return "—" if v is None else f"{v:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def price(p):
    a = f"${n(p[0], 2 if p[0] % 1 else 0)}"
    if p[1] != p[0] or p[2] != p[0]: a += f" la primera, ${n(p[1], 2 if p[1] % 1 else 0)} las nuevas, ${n(p[2], 2 if p[2] % 1 else 0)} el reset"
    if p[3] > 0: a += f", ${n(p[3])} por mes con la eval abierta"
    return a


def nm(k):
    return k.replace(" | ", " · ")


def cap(t):
    return t[:1].upper() + t[1:]


def write_md(out, path):
    C = out["candidatos"]; V = out["veredicto"]; S = out["selftest"]; L = []; A = L.append
    r = lambda k, e, per, rd="principal": C[k]["r"][rd][f"{e} | {per}"]
    pair = lambda k, e, key, d=0, rd="principal": f"{n(r(k, e, 'T1', rd)[key], d)} / {n(r(k, e, 'T2', rd)[key], d)}"
    A("# Experimento 18: qué cuenta cobra antes con las reglas de hoy — 2026-12-12\n")
    A(f"Regla pre-registrada: `docs/PLAN_2026-12-12_exp18.md` (commit 93957a2, antes de calcular). Script: `research/mine/exp18_new_rules.py` → "
      f"`research/mine/exp18_new_rules.json`. Reglas y precios: `research/mine/propfirms_2026-12-12.md`. Una plaza, una eval a la vez, caja inicial "
      f"${n(out['B'])}, 252 días hábiles, {out['NB']} caminos por período y por edge (los mismos del experimento 12). Cada celda es arranques 2020-22 / 2023-26. "
      f"**Los precios de Lucid y de MFFU salen de terceros; las reglas de FTMO están mapeadas por inferencia.** Es una simulación: no promete ingresos.\n")
    A("## Veredicto\n")
    A(f"**{cap(V['texto'])}.** {cap(V.get('motivo', '')).replace('T1', '2020-22').replace('T2', '2023-26')}.\n")
    A(f"- Configuraciones que compiten: {V['candidatos']}; cumplen las restricciones en 2020-22: {V['elegibles_T1']}.")
    A(f"- **Base** (lo que pasa si no se cambia nada): {nm(V['base'])}. Primer cobro en 44 días o menos con −35 % de edge: {n(V['base_T1'], 1)} % / {n(V['base_T2'], 1)} %. "
      f"Restricciones: {'cumple' if V['base_elegible_T1'] else 'NO cumple'} en 2020-22 y {'cumple' if V['base_cumple_T2'] else 'NO cumple'} en 2023-26.")
    if V.get("elegido"):
        A(f"- **Mejor de 2020-22:** {nm(V['mejor_T1'])} ({n(V['mejor_T1_primaria'], 1)} %)."
          + (f" Mejor de Lucid: {nm(V['mejor_lucid_T1'])} ({n(V['mejor_lucid_T1_primaria'], 1)} %)." if V.get("mejor_lucid_T1") else ""))
        A(f"- **Elegida por la regla:** {nm(V['elegido'])}: {n(V['primaria_T1'], 1)} % / {n(V['primaria_T2'], 1)} %.")
    cf = V.get("confirmacion_T2")
    if cf:
        A(f"- **Confirmación en 2023-26:** restricciones {'cumple' if cf['restricciones'] else 'NO cumple'}; primaria {n(cf['primaria'], 1)} % contra {n(cf['primaria_base'], 1)} % de la base "
          f"({'gana' if cf['gana_primaria'] else 'no gana'}); neto mediano a 12 meses con −35 % {n(cf['neto'])} contra {n(cf['neto_base'])} de la base "
          f"({'dentro' if cf['neto_ok'] else 'fuera'} del margen de 10 %). **{'Confirma' if cf['confirma'] else 'No confirma'}.**")
    rb = V.get("robustez_T2")
    if rb:
        A(f"- **Lectura adversa** (la elegida a su precio más caro y con su regla más dura, la base con cupón): {nm(rb['gemela'])} → restricciones "
          f"{'cumple' if rb['restricciones'] else 'NO cumple'}; primaria {n(rb['primaria'], 1)} % contra {n(rb['primaria_base'], 1)} %; neto {n(rb['neto'])} contra {n(rb['neto_base'])}. "
          f"**{'Se sostiene' if rb['confirma'] else 'No se sostiene'}.**")
    lc = V.get("lucid_corte", {})
    if lc.get("mejor_T1"):
        A(f"- **Corte de ganancia de la eval en Lucid (variante c, 1 contrato):** mejor de 2020-22 = {nm(lc['mejor_T1'])} ({n(lc['primaria_T1'], 1)} % / {n(lc['primaria_T2'], 1)} %) "
          f"contra el corte actual de 560 ({n(lc['base_T1'], 1)} % / {n(lc['base_T2'], 1)} %). **{'Cambia el preset' if lc['cambia'] else 'El preset no cambia'}.**")
    la = V.get("lucid_a_contra_c")
    if la:
        A(f"- **Lucid con límite diario (variante a) contra la base:** {nm(la['mejor_T1'])}: {n(la['primaria_T1'], 1)} % en 2020-22; en 2023-26 {n(la['primaria'], 1)} % contra {n(la['primaria_base'], 1)} %, "
          f"neto {n(la['neto'])} contra {n(la['neto_base'])}. **{'Confirma: conviene comprar la variante con límite diario' if la['confirma'] else 'No confirma'}.**")
    ft = V.get("ftmo_condicional", {})
    if ft.get("mejor_T1"):
        A(f"- **FTMO Growth 50K (condicional, no puede ser elegida):** {nm(ft['mejor_T1'])}: {n(ft['primaria_T1'], 1)} % en 2020-22; en 2023-26 {n(ft['primaria'], 1)} % contra {n(ft['primaria_base'], 1)} % de la base, "
          f"neto {n(ft['neto'])} contra {n(ft['neto_base'])}; {'confirmaría' if ft['confirma'] else 'no confirmaría'}.")
    elif ft: A(f"- **FTMO Growth 50K (condicional):** {ft.get('motivo')}.")
    A("")
    A("## Autotests\n")
    A(f"- A, el motor con los dos agregados reproduce `objective.seat_flow`: {n(S['A']['comparaciones'])} caminos comparados, diferencia máxima {S['A']['max_dif']:.2g} → {'pasa' if S['A']['ok'] else 'FALLA'}.")
    b = S["B"]; A(f"- B, la referencia con las reglas viejas reproduce el experimento 12 (edge −35 %, 2020-22 / 2023-26): cobro en 44 días {n(b['obtenido']['p44'][0], 1)} / {n(b['obtenido']['p44'][1], 1)} % "
                  f"(publicado {n(b['publicado']['p44'][0], 1)} / {n(b['publicado']['p44'][1], 1)}), caja agotada {n(b['obtenido']['P_ruina'][0], 1)} / {n(b['obtenido']['P_ruina'][1], 1)} %, "
                  f"neto mediano {n(b['obtenido']['neto_med'][0])} / {n(b['obtenido']['neto_med'][1])} → {'pasa' if b['ok'] else 'FALLA'}.")
    A(f"- C, cuotas mensuales contra un recorrido independiente del calendario: {S['C']['caminos']} caminos, {S['C']['difs']} diferencias → {'pasa' if S['C']['ok'] else 'FALLA'}.")
    A(f"- D, topes por número de retiro: {S['D']['retiros']} retiros revisados, {S['D']['violaciones']} fuera de tope; con los dos topes iguales el parámetro no cambia nada "
      f"(diferencia {S['D']['max_dif_caps_iguales']:.2g}) → {'pasa' if S['D']['ok'] else 'FALLA'}.\n")
    # los tres casos
    keys = []
    for k in (V.get("elegido"), V["base"]):
        if k and k not in keys: keys.append(k)
    for pl, k in V.get("mejor_por_plaza_T1", {}).items():
        if k not in keys: keys.append(k)
    if ft.get("mejor_T1") and ft["mejor_T1"] not in keys: keys.append(ft["mejor_T1"])
    tag = lambda k: (" **(elegida)**" if k == V.get("elegido") else "") + (" **(base)**" if k == V["base"] else "") + (" *(condicional)*" if C[k]["grupo"] == "ftmo" else "")
    head = ("| Configuración | Precio | Cobro ≤ 22 d | Cobro ≤ 44 d | Cobro ≤ 66 d | Día del 1.er cobro (mediana) | 1.er cobro $ | Caja agotada | Neto 12 m (mediana) | Neto 12 m (p10) | Evals por año |\n"
            "|---|---|---|---|---|---|---|---|---|---|---|")
    row = lambda k, e, rd="principal": (f"| {nm(k)}{tag(k)} | {price(C[k]['precios'][rd])} | {pair(k, e, 'p22', 1, rd)} % | {pair(k, e, 'p44', 1, rd)} % | {pair(k, e, 'p66', 1, rd)} % | "
                                        f"{pair(k, e, 'dias_med', 0, rd)} | {pair(k, e, 'primer_cobro_med', 0, rd)} | {pair(k, e, 'P_ruina', 1, rd)} % | {pair(k, e, 'neto_med', 0, rd)} | "
                                        f"{pair(k, e, 'neto_p10', 0, rd)} | {pair(k, e, 'evals_anio', 1, rd)} |")
    A("## Los tres casos: la elegida, la base y la mejor configuración de cada cuenta\n")
    A("La mejor de cada cuenta es la de mayor métrica primaria en 2020-22 entre las que cumplen las restricciones. El día mediano del primer cobro se calcula solo sobre los caminos que cobran.\n")
    for e, et in ED:
        A(f"### {et}\n"); A(head)
        for k in keys: A(row(k, e))
        A("")
    # ranking con -35 %
    comp = [k for k, c in C.items() if c["grupo"] in ("lucid", "fnext", "mffu")]
    order = sorted(comp, key=lambda k: -r(k, "menos_35", "T1")["p44"])
    A("## Todas las configuraciones que compiten, edge −35 % (ordenadas por la métrica primaria en 2020-22)\n")
    A("| # | Configuración | Cobro ≤ 44 d | Día del 1.er cobro | Caja agotada (−35 %) | Caja agotada (completo) | Neto 12 m (mediana) | Cumple en 2020-22 |\n|---|---|---|---|---|---|---|---|")
    for i, k in enumerate(order, 1):
        okk = (r(k, "menos_35", "T1")["P_ruina"] <= out["regla"]["ruina_35"] and r(k, "completo", "T1")["P_ruina"] <= out["regla"]["ruina_completo"] and r(k, "menos_35", "T1")["neto_med"] > 0)
        A(f"| {i} | {nm(k)}{tag(k)} | {pair(k, 'menos_35', 'p44', 1)} % | {pair(k, 'menos_35', 'dias_med')} | {pair(k, 'menos_35', 'P_ruina', 1)} % | {pair(k, 'completo', 'P_ruina', 1)} % | "
          f"{pair(k, 'menos_35', 'neto_med')} | {'sí' if okk else 'no'} |")
    A("")
    # otras lecturas de precio
    A("## Otras lecturas de precio y de regla (edge −35 %)\n")
    A("Sin valor de decisión salvo el punto 5 del plan. Cupón: Lucid −30 %; MFFU con el código CLUB (50 % la primera, 40 % las demás). Lectura adversa de FundedNext: precio de su sitio web "
      "y consistencia de 40 % en la eval.\n")
    A("| Configuración | Lectura | Precio | Cobro ≤ 44 d | Caja agotada | Neto 12 m (mediana) | Neto 12 m (p10) |\n|---|---|---|---|---|---|---|")
    extra = list(keys)
    if rb and rb["gemela"] not in extra: extra.append(rb["gemela"])
    for k in extra:
        for rd in C[k]["r"]:
            if rd == "principal" and C[k]["grupo"] != "fnext_adv": continue
            A(f"| {nm(k)} | {RD[rd]} | {price(C[k]['precios'][rd])} | {pair(k, 'menos_35', 'p44', 1, rd)} % | {pair(k, 'menos_35', 'P_ruina', 1, rd)} % | {pair(k, 'menos_35', 'neto_med', 0, rd)} | {pair(k, 'menos_35', 'neto_p10', 0, rd)} |")
    A("")
    # Lucid por dentro
    A("## Dentro de Lucid Flex 25K: variantes, contratos y corte de ganancia (edge −35 %)\n")
    A("| Configuración | Cobro ≤ 44 d | Día del 1.er cobro | Caja agotada | Neto 12 m (mediana) | Evals por año |\n|---|---|---|---|---|---|")
    for k in sorted((k for k, c in C.items() if c["grupo"] in ("lucid", "ref")), key=lambda k: -r(k, "menos_35", "T1")["p44"]):
        A(f"| {nm(k)}{tag(k)} | {pair(k, 'menos_35', 'p44', 1)} % | {pair(k, 'menos_35', 'dias_med')} | {pair(k, 'menos_35', 'P_ruina', 1)} % | {pair(k, 'menos_35', 'neto_med')} | {pair(k, 'menos_35', 'evals_anio', 1)} |")
    A("")
    A("La fila de referencia usa las reglas viejas ($89, 50 %, sin mínimo de días): es la cuenta del experimento 12, que ya no se vende así.\n")
    ld = V.get("mejor_lucid_T1")
    if ld and ld != V["base"] and C[ld]["grupo"] == "lucid":
        A(f"**Observación que la regla no decide.** La mejor configuración de Lucid en 2020-22 es {nm(ld)}: cobra en 44 días o menos {pair(ld, 'menos_35', 'p44', 1)} % "
          f"contra {pair(V['base'], 'menos_35', 'p44', 1)} % de la base, con neto mediano {pair(ld, 'menos_35', 'neto_med')} contra {pair(V['base'], 'menos_35', 'neto_med')} "
          f"y caja agotada {pair(ld, 'menos_35', 'P_ruina', 1)} % contra {pair(V['base'], 'menos_35', 'P_ruina', 1)} %. "
          "La regla solo llevaba a 2023-26 a la mejor de todas las firmas, así que esta comparación no pasó por la confirmación pre-registrada: "
          "es una lectura de la tabla hecha después de ver los dos períodos. No hay parámetro elegido de por medio (es la misma cuenta con la consistencia de 50 % comprada como opción), "
          "pero vale como indicio y no como resultado confirmado.\n")
    fts = sorted((k for k, c in C.items() if c["grupo"] == "ftmo"), key=lambda k: -r(k, "menos_35", "T1")["p44"])
    if fts:
        A("## FTMO Futures Growth 50K (condicional), edge −35 %\n")
        A("Todas las configuraciones probadas. \"Cumple\" = las tres restricciones del plan en ese período.\n")
        A("| Configuración | Cobro ≤ 44 d | Día del 1.er cobro | 1.er cobro $ | Caja agotada (−35 %) | Caja agotada (completo) | Neto 12 m −35 % (mediana) | Neto 12 m completo | Neto 12 m cero | Cuotas por año | Cumple 2020-22 / 2023-26 |\n|---|---|---|---|---|---|---|---|---|---|---|")
        okp = lambda k, per: (r(k, "menos_35", per)["P_ruina"] <= out["regla"]["ruina_35"] and r(k, "completo", per)["P_ruina"] <= out["regla"]["ruina_completo"] and r(k, "menos_35", per)["neto_med"] > 0)
        for k in fts:
            A(f"| {nm(k)} | {pair(k, 'menos_35', 'p44', 1)} % | {pair(k, 'menos_35', 'dias_med')} | {pair(k, 'menos_35', 'primer_cobro_med')} | {pair(k, 'menos_35', 'P_ruina', 1)} % | {pair(k, 'completo', 'P_ruina', 1)} % | "
              f"{pair(k, 'menos_35', 'neto_med')} | {pair(k, 'completo', 'neto_med')} | {pair(k, 'cero', 'neto_med')} | {pair(k, 'menos_35', 'cuotas_anio', 1)} | {'sí' if okp(k, 'T1') else 'no'} / {'sí' if okp(k, 'T2') else 'no'} |")
        A("")
        A("La regla toma la mejor de 2020-22 por la métrica primaria (eval a 4 contratos), que en 2023-26 se queda sin caja más de lo permitido: por eso \"no confirmaría\". "
          "La eval a 2 contratos cumple las restricciones en los dos períodos, pero no es la que la regla elegía: es una **observación**, no un resultado confirmado. "
          "Antes de darle valor hay que verificar las reglas en el configurador de FTMO (está detrás de un login).\n")
    D = out.get("diagnostico_dll")
    if D:
        A("## Por qué rinden menos las variantes con límite diario\n")
        A("Descriptivo, no decide nada. A 1 contrato, días en que la pérdida del día toca el límite al cierre de algún minuto, cómo habrían terminado sin el límite y cuánto cuesta por día cortar ahí.\n")
        A("| Edge | Límite | Días que lo tocan | Cierre medio de esos días sin límite | Cierre medio con el corte | Costo por día | Como parte del resultado medio diario |\n|---|---|---|---|---|---|---|")
        for e, et in ED[:2]:
            for lim in ("500", "600"):
                a, b = D[f"{e} | T1 | {lim}"], D[f"{e} | T2 | {lim}"]
                A(f"| {et} | ${lim} | {n(a['dias_pct'], 1)} / {n(b['dias_pct'], 1)} % | {n(a['cierre_sin'])} / {n(b['cierre_sin'])} | {n(a['cierre_con'])} / {n(b['cierre_con'])} | "
                  f"{n(a['costo_dia'], 1)} / {n(b['costo_dia'], 1)} | {n(100 * a['costo_dia'] / a['media_dia'], 0)} / {n(100 * b['costo_dia'] / b['media_dia'], 0)} % |")
        A("")
        rec = [v["cierre_sin"] - v["cierre_con"] for v in D.values()]; sh = [100 * v["costo_dia"] / v["media_dia"] for v in D.values()]
        A(f"Los días que tocan el límite recuperan en promedio entre ${n(min(rec))} y ${n(max(rec))} antes del cierre. El límite los congela en la peor parte: cuesta entre "
          f"{n(min(sh))} % y {n(max(sh))} % del resultado medio diario. La variante más barata de cada firma es la que trae el límite diario, y con esta estrategia sale más cara.\n")
    A("## Qué no está modelado\n")
    A("- **Precios.** Los de Lucid y MFFU salen de páginas de terceros; FundedNext muestra un precio en su centro de ayuda y otro en su sitio web. Confirmar en el checkout antes de pagar.")
    A("- **FundedNext:** el monitor de operaciones de menos de 10 segundos y qué pasa con el drawdown después de un retiro (se asume que no se traba).")
    A("- **MFFU Rapid:** la prohibición de operar ±2 minutos alrededor de noticias Tier 1 en la fondeada. Builder: el mínimo de un día que califica no está publicado (se tomó $100).")
    A("- **FTMO:** el mapeo de cifras por tamaño es inferido; no se modela \"la mitad del pedido tiene que ser ganancia nueva del ciclo\" ni un mínimo de días de la eval.")
    A("- **Lucid:** los retiros *On Demand* que habilita el límite diario, y el paso a cuenta real después del quinto retiro (la simulación compra otra eval).")
    A("- **MFFU Rapid 100K y 150K** no se midieron: su fondeada sigue el drawdown intradía y el motor de la fondeada es diario.")
    A("- El límite diario blando se modela como corte del día al tocar esa pérdida al cierre de un minuto; el mínimo de días de la eval, como días de espera sin riesgo.")
    A("- No incluye VPS ni datos de mercado. La estrategia se diseñó conociendo 2020-26: 2023-26 no es fuera de muestra para el edge, solo para esta elección.\n")
    open(path, "w", encoding="utf-8").write("\n".join(L))


if __name__ == "__main__":
    out = json.load(open(os.path.join(HERE, "exp18_new_rules.json")))
    write_md(out, os.path.join(HERE, "..", "..", "docs", "experimentos", "18_reglas_nuevas.md")); print("ok")
