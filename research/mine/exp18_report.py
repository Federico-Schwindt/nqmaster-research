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
      f"**Los precios de Lucid y de MFFU salen de terceros.** Las cifras de FTMO se mapearon por inferencia al correr esto; el mismo día se confirmaron en páginas públicas de ftmo.com "
      f"(`research/mine/propfirms_ftmo_2026-12-12.md`), que además muestran reglas que el modelo no tiene (sección de FTMO). Es una simulación: no promete ingresos. "
      f"Una revisión adversarial posterior no cambió el veredicto; sus reservas están al final.\n")
    A("## Veredicto\n")
    A(f"**{cap(V['texto'])}.** {cap(V.get('motivo', '')).replace('T1', '2020-22').replace('T2', '2023-26')}.\n")
    A(f"- Configuraciones que compiten: {V['candidatos']}; cumplen las restricciones en 2020-22: {V['elegibles_T1']}.")
    A(f"- **Base** (lo que pasa si no se cambia nada): {nm(V['base'])}. Primer cobro en 44 días o menos con −35 % de edge: {n(V['base_T1'], 1)} % / {n(V['base_T2'], 1)} %. "
      f"Restricciones: {'cumple' if V['base_elegible_T1'] else 'NO cumple'} en 2020-22 y {'cumple' if V['base_cumple_T2'] else 'NO cumple'} en 2023-26.")
    if V.get("elegido"):
        A(f"- **Mejor de 2020-22:** {nm(V['mejor_T1'])} ({n(V['mejor_T1_primaria'], 1)} %)."
          + (f" Mejor de Lucid entre las que cumplen: {nm(V['mejor_lucid_T1'])} ({n(V['mejor_lucid_T1_primaria'], 1)} %)." if V.get("mejor_lucid_T1") else ""))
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
        A(f"- **Corte de ganancia de la eval en Lucid (variante c, 1 contrato, entre las que cumplen):** mejor de 2020-22 = {nm(lc['mejor_T1'])} ({n(lc['primaria_T1'], 1)} % / {n(lc['primaria_T2'], 1)} %) "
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
    A("La mejor de cada cuenta es la de mayor métrica primaria en 2020-22 entre las que cumplen las restricciones. El día mediano del primer cobro se calcula solo sobre los caminos que cobran. "
      "«Evals por año» cuenta las compras que haría la plaza sin frenar cuando la caja se agota: con edge cero sobrestima lo que se llega a pagar (ver la revisión, punto 5).\n")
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
          "pero vale como indicio y no como resultado confirmado. **El precio de $104 de esa variante es una estimación del relevamiento, no un precio publicado**: "
          "a $111 sigue cumpliendo y a $118 deja de cumplir en 2023-26 (revisión, punto 3).\n")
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
        two = [k for k in fts if "eval 2c" in k]; both = [k for k in two if okp(k, "T1") and okp(k, "T2")]
        A("La regla toma la mejor de 2020-22 por la métrica primaria (eval a 4 contratos), que en 2023-26 se queda sin caja más de lo permitido: por eso \"no confirmaría\". "
          f"Con la eval a 2 contratos cumplen las restricciones en los dos períodos {len(both)} de las {len(two)} configuraciones, pero ninguna es la que la regla elegía: es una **observación**, no un resultado confirmado.\n")
        A("**Reglas de FTMO, verificadas el 2026-12-12 después de correr esto** (`research/mine/propfirms_ftmo_2026-12-12.md`). Las cifras que usa el modelo (objetivo 3.000, pérdida máxima 2.000 al cierre que se traba "
          "en el capital inicial, sin límite diario en la eval y 1.000 blando en la fondeada, consistencia 40 % solo en la eval, $119 por mes, reset $109, 4 días de $150, retiro de hasta 50 % de la ganancia con tope 2.500 y reparto 90 %) "
          "figuran en páginas públicas de ftmo.com rotuladas por producto y tamaño. Lo que el modelo **no** tiene, y por qué FTMO sigue sin poder elegirse:\n")
        A("- **Tamaño distinto en la eval y en la fondeada.** La lista de prácticas prohibidas incluye operar la evaluación \"de manera materialmente distinta\" a la fondeada y el tamaño de posición inconsistente. "
          "Todas las configuraciones de la tabla usan la eval a 2-4 contratos y la fondeada a 1. Si hubiera que operar la eval al tamaño de la fondeada, el objetivo de 3.000 tardaría bastante más. Es el riesgo más serio y hay que preguntarlo por escrito al soporte.")
        A("- **Pase obligatorio a cuenta real** cuando FTMO lo decide: arranca con ganancia 0 y exige juntar 2.000 antes del primer retiro. El neto a 12 meses de la tabla supone retiros simulados sin fin.")
        A("- **La fondeada no arranca al día siguiente:** revisión de 1 a 3 días hábiles, más KYC y firma del contrato. El primer cobro se corre unos días.")
        A("- **La mitad de cada pedido tiene que ser ganancia nueva del ciclo**, y el tope de contratos de la fondeada baja si el saldo baja.")
        A("- A favor: quebrada la eval se puede esperar a la fecha de cobro y recibir una cuenta nueva sin pagar el reset (el modelo paga siempre el reset), y hay un código de 30 % sin verificar.\n")
    D = out.get("diagnostico_dll")
    if D:
        A("## Por qué rinden menos las variantes con límite diario\n")
        A("Descriptivo, no decide nada. A 1 contrato, días en que la pérdida del día toca el límite al cierre de algún minuto, cómo habrían terminado sin el límite y cuánto cuesta por día cortar ahí. "
          "Así corta el motor en la eval. En la fondeada corta cuando el mínimo del minuto toca el límite y anota ese mínimo, que cuesta más que lo de esta tabla (revisión, punto 2).\n")
        A("| Edge | Límite | Días que lo tocan | Cierre medio de esos días sin límite | Cierre medio con el corte | Costo por día | Como parte del resultado medio diario |\n|---|---|---|---|---|---|---|")
        for e, et in ED[:2]:
            for lim in ("500", "600"):
                a, b = D[f"{e} | T1 | {lim}"], D[f"{e} | T2 | {lim}"]
                A(f"| {et} | ${lim} | {n(a['dias_pct'], 1)} / {n(b['dias_pct'], 1)} % | {n(a['cierre_sin'])} / {n(b['cierre_sin'])} | {n(a['cierre_con'])} / {n(b['cierre_con'])} | "
                  f"{n(a['costo_dia'], 1)} / {n(b['costo_dia'], 1)} | {n(100 * a['costo_dia'] / a['media_dia'], 0)} / {n(100 * b['costo_dia'] / b['media_dia'], 0)} % |")
        A("")
        rec = [v["cierre_sin"] - v["cierre_con"] for v in D.values()]; sh = [100 * v["costo_dia"] / v["media_dia"] for v in D.values()]
        A(f"Los días que tocan el límite recuperan en promedio entre ${n(min(rec))} y ${n(max(rec))} antes del cierre. El límite los congela en la peor parte: cuesta entre "
          f"{n(min(sh))} % y {n(max(sh))} % del resultado medio diario. En Lucid la variante más barata es la que trae el límite diario, y con esta estrategia sale más cara. "
          "En FundedNext y en MFFU Rapid esta corrida midió solo la variante con límite; la variante sin límite se midió después (experimento 18b, `docs/experimentos/18b_sin_limite_diario.md`).\n")
    A("## Qué no está modelado\n")
    A("- **Precios.** Los de Lucid y MFFU salen de páginas de terceros; FundedNext muestra un precio en su centro de ayuda y otro en su sitio web. Confirmar en el checkout antes de pagar. "
      "Los $104 de la variante (d) de Lucid son una estimación del relevamiento. El reset de Lucid se cobra a precio de lista; el relevamiento dice que cuesta más o menos el precio con descuento (revisión, punto 3).")
    A("- **FundedNext:** el monitor de operaciones de menos de 10 segundos y qué pasa con el drawdown después de un retiro (se asume que no se traba).")
    A("- **MFFU Rapid:** la prohibición de operar ±2 minutos alrededor de noticias Tier 1 en la fondeada. Builder: el mínimo de un día que califica no está publicado (se tomó $100).")
    A("- **FTMO:** las cifras están confirmadas, pero no se modela el tamaño igual en eval y fondeada, el pase obligatorio a cuenta real, la espera de 1 a 3 días al fondearse, "
      "\"la mitad del pedido tiene que ser ganancia nueva del ciclo\" ni la cuenta nueva gratis en la fecha de cobro (sección de FTMO).")
    A("- **Lucid:** los retiros *On Demand* que habilita el límite diario, el paso a cuenta real después del quinto retiro (la simulación compra otra eval) y el código NINJAPROP (50 % en dos evals). Los tres juegan en contra de Lucid en esta comparación.")
    A("- **MFFU Rapid 100K y 150K** no se midieron: su fondeada sigue el drawdown intradía y el motor de la fondeada es diario.")
    A("- El límite diario blando se modela como corte del día al tocar esa pérdida: en la eval al cierre de un minuto (anota ese cierre) y en la fondeada cuando el mínimo del minuto lo toca (anota ese mínimo). "
      "Son dos convenciones distintas y las cuentas con límite quedan algo subestimadas (revisión, punto 2). El mínimo de días de la eval, como días de espera sin riesgo.")
    A("- **FundedNext:** \"10 issued per month\" del relevamiento tampoco se modela. **MFFU Rapid:** la inactividad de 7 días. **Builder:** el límite de $600 figura en la columna de la fondeada y el motor lo aplica también en la eval (en contra; no cumple por lejos igual).")
    A("- No incluye VPS ni datos de mercado. La estrategia se diseñó conociendo 2020-26: 2023-26 no es fuera de muestra para el edge, solo para esta elección.\n")
    review_notes(A)
    open(path, "w", encoding="utf-8").write("\n".join(L))


def review_notes(A):
    """Reservas de la revisión adversarial (docs/experimentos/revisiones/18_reglas_nuevas/). Texto fijo: las cifras salen de los scripts del revisor, no del JSON."""
    A("## Revisión adversarial (2026-12-12, después de publicar)\n")
    A("Un revisor independiente re-implementó el motor sin código compartido (1.300 caminos en 5 celdas, diferencia 0 día a día), regeneró el JSON (216 celdas, diferencia máxima 3,6e-12), "
      "recalculó el veredicto en todas sus ramas y comparó las cifras de este informe contra el JSON (1.520 celdas, 0 diferencias). **No encontró ningún defecto que cambie el veredicto.** "
      "Informe completo y scripts: `docs/experimentos/revisiones/18_reglas_nuevas/`. Las cifras de esta sección salen de esos scripts, re-corridos al archivarlos; "
      "cada celda es 2020-22 / 2023-26, el edge es −35 % salvo que se diga otra cosa, y ninguna pasó por el pre-registro: son lecturas hechas después de ver los dos períodos.\n")
    A("### 1. FundedNext y MFFU Rapid se midieron solo con el adicional de límite diario\n")
    A("La variante sin el adicional se midió después, con plan propio, en el experimento 18b (`docs/experimentos/18b_sin_limite_diario.md`). "
      "FundedNext Rapid Pro 25K sin límite diario ($64,99 la primera, $74,99 las nuevas, $72,99 el reset), eval a 2 contratos:\n")
    A("| Edge | Cobro ≤ 44 d | Caja agotada | Neto 12 m (mediana) |\n|---|---|---|---|")
    A("| Completo | 85,7 / 88,6 % | 0,1 / 1,2 % | 7.202 / 6.037 |")
    A("| −35 % | 73,8 / 68,4 % | 5,4 / 18,2 % | 3.637 / 2.147 |")
    A("| Cero | 38,4 / 40,3 % | 80,3 / 80,6 % | −945 / −945 |")
    A("")
    A("Cobra antes que la Lucid y deja bastante más que su gemela con límite (2.187 / 1.318), pero en 2023-26 el neto sigue por debajo de lo que exige la regla (2.147 contra 2.826, que es el 90 % de la base): "
      "**el veredicto no cambia**. MFFU Rapid EOD sin límite no cumple las restricciones. "
      "La elegida de este informe, con la eval a 2 contratos y límite de $500, toca ese límite al cierre de un minuto en 34,8 / 42,7 % de los días (9,3 / 14,7 % a 1 contrato): "
      "la idea de que el límite \"casi nunca ata\" no vale para esta estrategia.\n")
    A("### 2. El límite diario se dispara distinto en la eval y en la fondeada\n")
    A("El motor (`prop_wf.py`) corta la eval cuando la pérdida del día toca el límite al cierre de un minuto y anota ese cierre; en la fondeada corta cuando lo toca el mínimo del minuto y anota ese mínimo. "
      "Ninguna de las dos mira el futuro. La de la fondeada cuesta 29,0 / 37,8 dólares por día con límite de $500 a 1 contrato (42 % / 57 % del día medio), más que el 10-35 % de la tabla de arriba, que mide la de la eval. "
      "Las mismas cuentas con una sola convención:\n")
    A("| Cuenta con límite diario | Como lo hace el motor | Cierre del minuto en las dos fases | Al tocar, anota justo el límite | Mínimo del minuto en las dos fases |\n|---|---|---|---|---|")
    A("| FundedNext 2c, cobro ≤ 44 d | 55,4 / 46,8 % | 60,9 / 52,9 % | 63,3 / 52,5 % | 55,2 / 46,8 % |")
    A("| FundedNext 2c, neto 12 m | 2.187 / 1.318 | 2.858 / 1.918 | 2.699 / 1.865 | 2.021 / 1.212 |")
    A("| Lucid (a), cobro ≤ 44 d | 29,9 / 33,4 % | 33,2 / 36,1 % | 30,3 / 34,6 % | 29,8 / 32,5 % |")
    A("| Lucid (a), neto 12 m | 3.208 / 2.370 | 3.492 / 3.202 | 3.282 / 2.262 | 3.208 / 1.745 |")
    A("")
    A("Las cuentas con límite quedan algo subestimadas, pero en ninguna lectura cambia un veredicto: el neto de FundedNext en 2023-26 llega como máximo a 1.918 (hacen falta 2.826) "
      "y la Lucid con límite llega como máximo a 36,1 % (la base tiene 40,6 %). El motor no se tocó: es el mismo de los experimentos 2 a 17 y cambiarlo movería todas esas cifras.\n")
    A("### 3. Precios de Lucid: dos lecturas que el motor no usó\n")
    A("- **Reset.** El relevamiento dice que el reset cuesta más o menos el precio con descuento; el motor lo cobra a precio de lista. Con el reset a 70 %: la base (corte 560) pasa de caja agotada 10,9 / 22,2 % a 6,0 / 13,1 % "
      "y de neto 4.085 / 3.140 a 4.312 / 3.648; el preset (corte 450), de 10,2 / 20,6 % a 6,0 / 10,7 % y de 4.336 / 3.288 a 4.572 / 3.770. "
      "La variante (d) a 2 contratos pasaría a cumplir en 2020-22 (30,0 → 18,3 %) con 54,1 %, pero en 2023-26 se queda sin caja 33,0 % de las veces: sigue \"sin cambio\".")
    A("- **Variante (d), consistencia 50 % comprada.** Sus $104 son una estimación. A 1 contrato cobra en 44 días o menos 45,9 / 44,4 % contra 42,3 / 42,3 % del preset. "
      "Neto según el precio: $104 → 4.483 / 3.330; $111 → 4.393 / 3.208; $118 → 4.225 / 2.922; $125 → 4.131 / 2.734, contra 4.336 / 3.288 del preset. "
      "Caja agotada en 2023-26: 22,6 %, 23,7 %, 29,0 % y 30,2 %. En neto empata con el preset cuando el adicional cuesta unos $9 (2023-26) o unos $16 (2020-22), y con el adicional a $21 deja de cumplir el límite de caja en 2023-26. "
      "Si el checkout lo muestra a más de unos $10, la cuenta sin adicional es la opción segura.\n")
    A("### 4. El corte de 450 contra el de 560\n")
    A("- **El corte no garantiza quedar bajo 500.** El corte actúa al cierre del minuto: 12,8 / 17,3 % de los días que cortan terminan arriba de 500 con el edge completo (13,2 / 16,1 % con −35 %), "
      "en promedio en 537-565, lo que sube el objetivo efectivo a 1.342-1.413. El motor ya anota el cierre real, así que las cifras del informe lo incluyen.")
    A("- **Diferencia pareada 450 − 560** en el cobro en 44 días o menos: +0,90 ± 0,59 / +1,70 ± 0,65 puntos en los caminos oficiales; con otras 8 semillas +1,50 / +1,25 de media (positiva en 8 de 8 y en 7 de 8); "
      "con 8.000 caminos +1,39 ± 0,23 / +1,27 ± 0,23, con caja agotada −1,20 ± 0,20 / −2,21 ± 0,27 puntos y neto medio +193 ± 13 / +197 ± 16.")
    A("- **Frente a la historia no está demostrado.** Sacando un sexto de cada período por vez la diferencia es positiva en 12 de 12 (0,5 a 2,4 puntos), con error de alrededor de 1,0 punto (z ≈ 1,2). "
      "Es una mejora chica (unos 1,3 puntos) y de signo estable, no un salto. El nivel de la base se mueve entre 28,9 % y 50,7 % según qué sexto se saque: la incertidumbre de la historia es mucho mayor que la diferencia entre cortes.")
    A("- **Alcance de la regla.** El plan decía \"el mejor corte de la variante (c)\"; el código lo busca con la eval a 1 contrato y entre las que cumplen. "
      "A 2 contratos el mejor corte de 2020-22 es 560 (49,6 contra 48,4 %), pero ninguna configuración de 2 contratos cumple las restricciones.\n")
    A("### 5. \"Evals por año\" y \"Cuotas por año\" no frenan cuando la caja se agota\n")
    A("Cuentan las compras que haría la plaza con caja infinita. Base con −35 %: 12,9 / 16,2 en la tabla contra 12,1 / 14,3 que la caja alcanza a pagar; con edge cero 23,6 / 27,9 contra 13,4 / 13,8. "
      "FundedNext con edge cero: 49,9 / 47,5 contra 24,0 / 27,9. El neto y la caja agotada sí respetan la caja; solo esa columna sobrestima.\n")
    A("### 6. Preexistentes, sin efecto en el veredicto\n")
    A("- El recorte de edge de 2023-26 se calcula con 942 días y el período tiene 936: con \"edge cero\" el día medio queda en +$1,5, no en 0.")
    A("- En el sorteo de bloques de 21 días, el último día de cada período nunca sale y los primeros y últimos 20 salen 17-85 veces contra una mediana de 375 / 277.\n")


if __name__ == "__main__":
    out = json.load(open(os.path.join(HERE, "exp18_new_rules.json")))
    write_md(out, os.path.join(HERE, "..", "..", "docs", "experimentos", "18_reglas_nuevas.md")); print("ok")
