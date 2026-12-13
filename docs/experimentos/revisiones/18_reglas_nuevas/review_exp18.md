# Revisión adversarial del experimento 18 (reglas nuevas de las firmas) — 2026-12-12

Revisión hecha por un agente independiente, con contexto limpio y solo lectura, sobre el commit `5a6e1ee`. Abajo va su informe tal cual. Antes, qué se hizo con cada hallazgo.

## Qué se re-corrió al archivar

Los scripts corren desde cualquier carpeta (`python3 docs/experimentos/revisiones/18_reglas_nuevas/r18_<nombre>.py`): cambian solos a `research/mine/`. No escriben nada en el repo.

| Script | Qué mide | Re-corrido al archivar |
|---|---|---|
| `r18_rg.py` | ayudantes: regenera los resultados por camino con el motor del repo | (lo usan los demás) |
| `r18_nodll.py` | FundedNext y MFFU Rapid sin el adicional de límite diario | sí, mismas cifras (y las mismas que el experimento 18b) |
| `r18_dllsens.py` | cuatro formas de disparar el límite diario; reset de Lucid a 70 % | sí, mismas cifras |
| `r18_dprice.py` | variante (d) de Lucid a $104, $111, $118 y $125 | sí, mismas cifras |
| `r18_misc.py` | períodos de los caminos, recorte de edge, evals pagables, sobrepaso del corte | sí, mismas cifras |
| `r18_q6.py` | corte 450 contra 560: sobrepaso, evals aprobadas, diferencia pareada, otras semillas, 8.000 caminos | sí, mismas cifras |
| `r18_jack.py` | la misma diferencia sacando un sexto de cada período por vez | sí, mismas cifras |
| `r18_verify_json.py` | veredicto recalculado desde el JSON; informe contra JSON | sí (el informe ya corregido sigue dando 0 diferencias en 1.520 celdas) |
| `r18_repro.py`, `r18_indep.py`, `r18_fn_payout.py`, `r18_explore.py` | JSON reproducible, re-implementación independiente, retiros de FundedNext | no; quedan con la cifra del revisor |

## Qué se hizo con cada hallazgo

| Hallazgo | Disposición |
|---|---|
| M1, FundedNext y MFFU solo con límite diario | Corregida la frase del informe y la de `docs/ESTADO.md`. La variante sin límite se midió con plan propio en el experimento 18b: veredicto "sin cambio". |
| M2, el límite diario se dispara distinto en eval y fondeada | Documentado en el informe (sección "Revisión adversarial", punto 2) con las cuatro lecturas. El motor no se tocó: es el de los experimentos 2 a 17 y ninguna lectura cambia un veredicto. |
| M3, reset de Lucid y precio estimado de la variante (d) | Agregadas las dos lecturas al informe (punto 3) y rotulado el precio de (d) como estimación. |
| B1, el corte 450 no garantiza quedar bajo 500 | Corregido el comentario del preset en `NQMaster.cs` (commit `bd44cb9`) y explicado en el informe (punto 4). |
| B2, "Evals por año" sin límite de caja | Nota bajo la tabla de los tres casos y punto 5. La columna no se recalculó: no entra en ninguna regla. |
| B3, tres frases imprecisas | Corregidas las tres ("5 de las 6", "mejor de Lucid entre las que cumplen", y "menos de la mitad" en `docs/ESTADO.md`). |
| B4, alcance de la regla del corte | Aclarado en el veredicto y en el punto 4. |
| B5 y B6, recorte con 942 días y bordes del sorteo | Anotados (punto 6). Preexistentes; no se tocan porque moverían todas las cifras publicadas por centésimas. |
| B7, reglas del relevamiento que el motor ignora | Agregadas a "Qué no está modelado" con su dirección. |
| B8, runbook de la Lucid 150K con consistencia 50 % | Resuelto aparte: parámetro `LucidConsistencyPct` y aviso en el runbook (commit `bd44cb9`). |

---

Federico — revisión adversarial del experimento 18 terminada. No encontré ningún defecto que cambie el veredicto pre-registrado ("sin cambio de firma", preset `Lucid25K` a 40 % / 450). El motor hace lo que dice el plan. Los defectos reales están en cómo se modela el límite diario, en el conjunto de candidatas y en algunas frases del informe.

No toqué el repo. Scripts: los `r18_*.py` de esta carpeta (en el informe figuran con su nombre original, sin el prefijo `r18_`).

## Hallazgos

### ALTO
Ninguno.

### MEDIO

**M1. El informe mide FundedNext y MFFU Rapid solo con el adicional de límite diario, y generaliza.**
- Dónde: `research/mine/exp18_new_rules.py:136-151`; frase en `docs/experimentos/18_reglas_nuevas.md:195` (`exp18_report.py:159-160`); `docs/ESTADO.md:336`.
- Defecto: "La variante más barata de cada firma es la que trae el límite diario, y con esta estrategia sale más cara" solo está medido en Lucid. La elegida es FundedNext con eval a 2 contratos y límite de $500 por cuenta, que se toca al cierre de un minuto en 34,8 / 42,7 % de los días (−35 %). La premisa del relevamiento ("rarely bind", `propfirms_2026-12-12.md:171`) es falsa para esta estrategia: a 1 contrato se toca 9,3 / 14,7 % de los días.
- Efecto: FundedNext sin el adicional ($64,99 / $74,99 / reset $72,99), mismo motor y mismos caminos, 2020-22 / 2023-26:

| Edge | Cobro ≤ 44 d | Caja agotada | Neto mediano 12 m |
|---|---|---|---|
| Completo | 85,7 / 88,6 % | 0,1 / 1,2 % | 7.202 / 6.037 |
| −35 % | 73,8 / 68,4 % | 5,4 / 18,2 % | 3.637 / 2.147 |
| Cero | 38,4 / 40,3 % | 80,3 / 80,6 % | −945 / −945 |

  Con límite daba 55,4 / 46,8 % y neto 2.187 / 1.318 con −35 %. "Deja menos de la mitad de neto" vale solo para la variante con límite: sin él deja 89 % / 68 % del neto de la base. El punto 4 de la regla sigue fallando (2.147 < 2.826), así que el veredicto no cambia. MFFU Rapid EOD sin límite ($162) tampoco cumple (caja agotada 38-79 %).
- REPRODUCIDO: `nodll.py`. Coincide al decimal con `research/mine/exp18b_no_dll.json`, que otro agente dejó sin commitear.
- Arreglo: corregir la frase y la de ESTADO; citar 18b con la salvedad de que 2023-26 ya estaba visto.

**M2. El límite diario se dispara distinto en la eval y en la fondeada, y el informe describe solo una.**
- Dónde: `prop_wf.py:108` (eval: cierre del minuto, anota el cierre) contra `prop_wf.py:184-185` (fondeada: mínimo del minuto, anota el mínimo). El informe (`18_reglas_nuevas.md:205`, `exp18_report.py:168`) dice "al cierre de un minuto" para todo; `dll_diag` (`exp18_new_rules.py:240-251`) mide solo esa versión a 1 contrato.
- Efecto: no hay lookahead en ninguna de las dos y el día queda en el valor del corte. Pero el costo en la fondeada es 29,0 / 37,8 dólares por día con límite de $500 (42 % / 57 % del día medio con −35 %), no el "10-35 %" del informe. Las cuentas con límite quedan subestimadas (−35 %):

| Cuenta | Motor | Cierre en las dos fases | Al tocar, anota −L |
|---|---|---|---|
| FundedNext 2c, cobro ≤ 44 d | 55,4 / 46,8 | 60,9 / 52,9 | 63,3 / 52,5 |
| FundedNext 2c, neto | 2.187 / 1.318 | 2.858 / 1.918 | 2.699 / 1.865 |
| Lucid (a), cobro ≤ 44 d | 29,9 / 33,4 | 33,2 / 36,1 | 30,3 / 34,6 |
| Lucid (a), neto | 3.208 / 2.370 | 3.492 / 3.202 | 3.282 / 2.262 |

  Los veredictos no cambian en ninguna variante (FundedNext neto 2023-26 máximo 1.918 < 2.826; Lucid (a) máximo 36,1 < 40,6).
- REPRODUCIDO: `dllsens.py` (control contra el motor: diferencia 0).
- Arreglo: una sola convención en las dos fases, re-correr las cuentas con límite y corregir la frase.

**M3. Precios de Lucid: dos desvíos respecto del relevamiento, los dos en contra de Lucid.**
- Reset: el relevamiento dice que cuesta más o menos el precio con descuento (`propfirms_2026-12-12.md:22`); el motor cobra lista (`exp18_new_rules.py:123`, `:132`). Con reset a 70 % (−35 %):
  - Base: caja agotada 10,9 / 22,2 → 6,0 / 13,1 %; neto 4.085 / 3.140 → 4.312 / 3.648.
  - Preset 450: caja agotada 10,2 / 20,6 → 6,0 / 10,7 %; neto 4.336 / 3.288 → 4.572 / 3.770.
  - Lucid (d) a 2 contratos pasa a elegible en 2020-22 (30,0 → 18,3 %) con 54,1 %, a 1,3 puntos de FundedNext. La regla de empate la elegiría a ella; en 2023-26 falla por caja (33,0 % > 25) y sigue "sin cambio".
- Variante (d): los "$104" no son de terceros, son una estimación del relevador ("NF (my estimate ~$104)", `propfirms:20`). Figuran como precio en `exp18_new_rules.py:126` y en la "Observación" del informe (línea 155). A $111 sigue cumpliendo (23,7 %); a $118 se agota 29,0 % en 2023-26 y el neto cae a 2.922, debajo del preset.
- REPRODUCIDO: `dllsens.py` sección 2, `dprice.py`.
- Arreglo: agregar la lectura "reset con descuento"; rotular (d) como precio estimado, con su punto de equilibrio entre $111 y $118.

### BAJO

- **B1. El corte 450 no garantiza quedar bajo 500.** El comentario de `NQMaster.cs:302` ("below the 500 a day may weigh") lo sugiere. Detalle en la sección del preset.
- **B2. "Evals por año" y "Cuotas por año" se cuentan sin límite de caja** (`exp12_fast_payout.py:80`, `exp18_new_rules.py:216`). Base con edge cero: tabla 23,6 / 27,9, pagables 13,4 / 13,8. FundedNext con edge cero: 49,9 / 47,5 contra 24,0 / 27,9. REPRODUCIDO: `misc.py`. Arreglo: contar compras hasta el día de ruina.
- **B3. Tres frases imprecisas.**
  - "La eval a 2 contratos cumple en los dos períodos" (informe línea 182): 5 de 6; "2c, corte 900, con 1000" falla en 2023-26 (26,6 %).
  - "Menos de la mitad de neto" (ESTADO:336 y el commit): 54 % en 2020-22, 42 % en 2023-26.
  - "Mejor de Lucid" (línea 11) es la mejor elegible; (d) a 2 contratos tiene 53,8 % y no cumple.
- **B4. Ambigüedad de la regla del corte.** El plan dice "el mejor corte de la variante (c)"; el código lo restringe a eval 1c y a elegibles (`exp18_new_rules.py:359-360`). A 2 contratos el mejor de 2020-22 es 560 (49,6 contra 48,4) y en (a) 560 gana en 2023-26 (34,2 contra 33,4).
- **B5. El haircut de 2023-26 usa 942 días y el período tiene 936** (`prop_wf.py:78-79`): con "edge cero" el día medio queda en +$1,5. Preexistente, trivial. REPRODUCIDO: `misc.py`.
- **B6. Bordes del bootstrap** (`prop_wf.py:338-339`): el último día de cada período nunca se sortea y los primeros y últimos 20 salen 17-85 veces contra una mediana de 375 / 277. Preexistente.
- **B7. Reglas del relevamiento que el motor ignora, y hacia dónde sesgan.**
  - Lucid: código NINJAPROP (50 % en dos evals), On Demand con límite, paso a real tras el quinto retiro, tope de 10 / 20 micros. Todo en contra de Lucid salvo el tope, que no ata a 1-2 contratos.
  - FundedNext: monitor de 10 segundos y "10 issued per month". A favor.
  - MFFU Rapid: noticias Tier 1 (a favor), inactividad de 7 días.
  - Builder: el límite de $600 está en la columna de la fondeada (`propfirms:96`) y el motor lo aplica también en la eval. En contra; irrelevante, no cumple por lejos.
  - FTMO: el reemplazo gratis en la fecha de cobro (`propfirms:139`). El motor paga siempre el reset de $109 además de la cuota: caja agotada sobrestimada, rapidez sobrestimada.
- **B8. Fuera del alcance, mismo hecho.** `RUNBOOK_OPERACION.md:33` sigue con "consistencia 50 %" y corte 4.050 para la Lucid 150K. Con 40 % un día puede pesar 3.600. Solo lo avisa `.claude/skills/prop-rules/SKILL.md:66`. RAZONADO.

## El preset: corte 450 contra 560

**Sobrepaso del corte** (días históricos a 1 contrato, 2020-22 / 2023-26; `q6.py`, `misc.py`):
- Terminan arriba de 500 el 12,8 / 17,3 % de los días que cortan con edge completo y el 13,2 / 16,1 % con −35 %. Es uno cada 21-41 días hábiles.
- Esos días promedian 537-565, lo que sube el objetivo a 1.342-1.413. El peor fue 638 / 760, que lo sube a 1.595 / 1.900.
- El 25,6 / 15,3 % de las evals aprobadas pasa con el objetivo subido. Objetivo efectivo medio 1.265, contra 1.467-1.471 con 560.
- El motor ya lo incluye (anota el cierre real del minuto): las cifras del JSON son netas de esto.

**Diferencia pareada 450 − 560**, variante (c), 1 contrato, −35 %:

| Muestra | 2020-22 | 2023-26 |
|---|---|---|
| Semilla oficial, 1.000 caminos | +0,90 ± 0,59 (z 1,5) | +1,70 ± 0,65 (z 2,6) |
| Otras 8 semillas, media | +1,50 (8 de 8 positivas) | +1,25 (7 de 8; una en 0,0) |
| 8.000 caminos | +1,39 ± 0,23 | +1,27 ± 0,23 |
| Caja agotada, 8.000 caminos | −1,20 ± 0,20 | −2,21 ± 0,27 |
| Neto medio, 8.000 caminos | +193 ± 13 | +197 ± 16 |

- Frente al ruido de los caminos el signo es firme. El 2020-22 de la corrida oficial, solo, está dentro del ruido.
- El tamaño es chico: unos 1,3 puntos.
- Frente a la historia no está demostrado: sacando un sexto del período por vez la diferencia es positiva en 12 de 12 (0,5 a 2,4), con error jackknife de alrededor de 1,0 punto (z ≈ 1,2). El nivel de la base se mueve entre 28,9 % y 50,7 % según qué sexto se saque (`jack.py`).

## Revisado y correcto

- **Autotests** (`python3 exp18_new_rules.py --selftest`, 86 s): A 142.200 comparaciones, diferencia 0; B 45,9 / 44,7, 6,8 / 15,7, 4.750 / 3.796; C 6.480 caminos, 0 diferencias; D 11.328 retiros, 0 fuera de tope.
- **JSON reproducible:** 216 celdas regeneradas, diferencia máxima 3,6e-12 (`repro.py`).
- **Chequeo independiente** (`indep.py`): re-implementación sin numba ni código compartido, 1.300 caminos en 5 celdas (Lucid (c) 450 y 560, Lucid (a), FundedNext 2c con dos edges), diferencia día a día 0. Caminos de juguete calculados a mano por `seat18`, todos correctos:
  - un día de 600 sube el objetivo a 1.500 y no aprueba en 1.260;
  - retiro de Lucid, compra nueva y reset en los días esperados;
  - con caja de 96 no compra;
  - el límite de 600 anota −650 y no +200;
  - topes 600 × 3 y 850 × 2, termina en el quinto.
- **Veredicto recalculado desde el JSON** (`verify_json.py`), idéntico en todas las ramas:
  - 44 compiten, 18 elegibles.
  - FundedNext 2c 55,4; mejor Lucid elegible 45,9; brecha 9,5 > 2,0.
  - 2023-26: restricciones sí, 46,8 > 40,6, neto 1.318 < 2.826 → sin cambio.
  - Corte 450 (42,3 / 42,3) contra 560 (41,4 / 40,6) → cambia.
  - (a) no confirma; FTMO 4c falla por caja (31,5 %).
- **Informe contra JSON:** 1.480 celdas de tablas más 40 del diagnóstico, 0 diferencias.
- **Reglas del motor:**
  - El mínimo de días nunca ata: 40 % exige al menos 3 días ganadores, 50 % 2, 30 % 4.
  - Compras: el cargo va el primer día de la eval; reset al día siguiente de quebrar; compra nueva al día siguiente de terminar la fondeada; nunca coinciden con un retiro; el retiro entra antes.
  - Ruina: la misma función del experimento 12.
  - Sin lookahead: orden por minuto quiebre, aprobación, corte; la fondeada decide con el colchón del inicio del día.
- **Períodos:** 0 índices fuera del período, sin días en común.
- **Pre-registro:** plan 22:48:36, resultados 23:04:16, plan sin tocar después.
- **FundedNext "sin colchón":** 0 % de los retiros deja el saldo en el piso (`fn_payout.py`).
- **Mapeo al relevamiento:** coincide en lo demás (objetivos, drawdown, traba en +100 o en el saldo inicial, consistencias, parámetros de retiro, split, precios y cupones).
- **Preset en HEAD:** `NQMaster.cs` con ConsistencyPct 40, EvalProfitStop 450 y Fee 97; `propcycle.py` con cons 0,4 y fee 97. El corte se chequea al cierre de barra de 1 minuto, como el motor.

## No pude verificar

- Reglas y precios reales de las firmas (sin web), ni cómo ejecuta cada una el límite blando.
- La construcción de `acct2027_paths.pkl` (costos y mínimos por minuto).
- `tools/propcycle_test/run_test.py` y `tools/run_tests.sh`: no los corrí, escriben archivos.
- El fill real en NinjaTrader después del corte.
- `nqpanel/data/campaign.json`.
- La incertidumbre de historia, más allá del jackknife grueso de 6 tramos.
