# Experimento 21: FundedNext Flex 50K con la eval a 1 contrato, con lecturas adversas — 2026-12-13

Regla pre-registrada: `docs/PLAN_2026-12-13_exp21.md` (commit 875d905, escrita antes de calcular). Script: `research/mine/exp21_fnflex_adverse.py` → `research/mine/exp21_fnflex_adverse.json`. Reglas de la firma en fuente primaria: `research/mine/propfirms_fundednext_2026-12-13.md`. Motor: el del experimento 20 (`exp20_50k.py`, que importa el del 18), importado sin tocarlo; los mismos 1.000 caminos de 252 días hábiles por período y por edge (semilla 20261212), así que cada cifra queda pareada con las del 18 y del 20. Una plaza, una eval a la vez, caja inicial $1.000, fondeada a 1 contrato, costos de $1,90 por contrato + 1 tick por lado. Cada celda es arranques 2020-22 / 2023-26. Es una simulación: no promete ingresos.

**Pregunta del plan:** con todas las lecturas adversas juntas, ¿la FundedNext Flex 50K a 1 contrato sigue siendo mejor que la base en **robustez** (caja agotada, neto, año en pérdida) en los dos períodos? No se reabre «cobrar antes»: para eso sigue la Lucid Flex 25K.

**Salvedad fijada en el plan:** la candidata se eligió después de ver las cifras del experimento 20 y no hay período sin ver. Por eso el veredicto máximo es «alternativa robusta, condicional». Lo único nuevo son las lecturas A2, A3 y la conjunta A4.

## Veredicto

**Pista que no se sostiene con lecturas adversas.** Con la lectura conjunta A4 falla: condición 4 (con edge cero, neto mediano a 12 meses ≥ el de la base) en 2020-22; condición 4 (con edge cero, neto mediano a 12 meses ≥ el de la base) en 2023-26.

Candidata con la lectura conjunta **A4** (precio de lista $141,99 en todas las compras + cargo de 3,5 % sobre cada cobro + un día sin operar para pedir cada retiro) contra la base con sus reglas y su precio principales. Deciden las cifras puntuales; al lado va la diferencia pareada (candidata − base, mismos caminos) con su intervalo de 90 % (5.000 remuestreos de los 1.000 caminos). El intervalo mide el ruido de la simulación, no la incertidumbre de la historia.

| Condición | Período | Candidata A4 | Base | Diferencia [IC 90 %] | Cumple |
|---|---|---|---|---|---|
| 1. Caja agotada con −35 % | 2020-22 | 5,7 % | 10,2 % | -4,5 pp [-6,0; -3,0] | sí |
| 1. Caja agotada con −35 % | 2023-26 | 10,8 % | 20,6 % | -9,8 pp [-11,9; -7,7] | sí |
| 1. Caja agotada con edge completo | 2020-22 | 0,1 % | 0,3 % | -0,2 pp [-0,5; 0,1] | sí |
| 1. Caja agotada con edge completo | 2023-26 | 1,0 % | 3,3 % | -2,3 pp [-3,3; -1,3] | sí |
| 2. Neto mediano 12 m con −35 % | 2020-22 | 5.578 | 4.336 | +1.242 [1.014; 1.408] | sí |
| 2. Neto mediano 12 m con −35 % | 2023-26 | 4.710 | 3.288 | +1.422 [1.117; 1.714] | sí |
| 2. Neto mediano 12 m con edge completo | 2020-22 | 8.902 | 8.395 | +507 [207; 724] | sí |
| 2. Neto mediano 12 m con edge completo | 2023-26 | 7.969 | 6.929 | +1.041 [802; 1.328] | sí |
| 3. P(año en pérdida) con −35 % | 2020-22 | 11,8 % | 14,0 % | -2,2 pp [-4,0; -0,5] | sí |
| 3. P(año en pérdida) con −35 % | 2023-26 | 16,8 % | 26,3 % | -9,5 pp [-11,7; -7,2] | sí |
| 4. Neto mediano 12 m con edge cero | 2020-22 | -994 | -970 | -24 [-24; -24] | no |
| 4. Neto mediano 12 m con edge cero | 2023-26 | -994 | -970 | -24 [-24; -24] | no |

- Cumple las cuatro en 2020-22: **no**; en 2023-26: **no**.
- «Con reserva» (el intervalo de 2023-26 de la caja agotada o del neto con −35 % incluye el cero): **no** (caja [-11,9; -7,7] pp; neto [1.117; 1.714]).
- «pp» = puntos porcentuales. Con edge cero el neto mediano es la caja que se pierde en evals; la condición 4 pide que la candidata no pierda más que la base.
- **Por qué falla la condición 4 (aritmética de la caja, no ruido de la simulación):** con edge cero el camino mediano de las dos cuentas gasta toda la caja en evals y se detiene ahí. La base se detiene después de 10 compras de $97 ($970) y la candidata con el precio de lista después de 7 de $141,99 ($993,93). La diferencia de $23,93 es la misma en todos los remuestreos (intervalo [-24; -24] / [-24; -24]): sale de cuántas evals enteras entran en $1.000 a cada precio. Con la candidata, la condición 4 falla en: A1 (lista $141,99), A4 (conjunta); se cumple en los dos períodos con: principal, A2 (cargo 3,5 %), A3 (día sin operar). La cifra de A1 con edge cero ya estaba en el JSON del 20 (lectura «adversa», que el plan declara vista), aunque el plan solo citó las de −35 %.
- Con edge cero, el resto de las cifras (no deciden): caja agotada 68,7 / 73,5 % la candidata A4 contra 73,5 / 76,0 % la base; neto medio -23 / -151 contra -243 / -290; P(año en pérdida) 76,6 / 79,8 % contra 78,8 / 80,3 %. La regla pre-registrada mira el neto mediano y deciden las cifras puntuales: el veredicto queda como está.
- **Qué no cambia:** ningún veredicto toca `NQMaster.cs`, los presets ni el runbook. Para «cobrar antes» sigue la Lucid Flex 25K.
- **Qué significa:** no se agrega la segunda opción de primera cuenta a `docs/ESTADO.md` ni al vault (el plan lo preveía solo si confirmaba). La FundedNext Flex 50K a 1 contrato queda como pista que no se sostiene con las lecturas adversas, por la condición y los períodos de arriba.

## Los tres casos: edge completo, −35 % y cero

Base con su lectura principal; candidata con cada lectura. Cada celda es 2020-22 / 2023-26. «Caja agotada»: la caja de $1.000 llega a cero antes de los 12 meses (la plaza se detiene ahí). «Neto 12 m»: cobros menos compras en 12 meses, frenando donde la caja se agota. «Evals por año» cuenta las compras que haría la plaza sin frenar cuando la caja se agota (con edge cero sobrestima lo que se llega a pagar).

### Edge completo

| Configuración · lectura | Precio | Caja agotada | Neto 12 m (mediana) | Neto 12 m (p10) | Neto 12 m (media) | P(año en pérdida) | Cobro ≤ 44 d | Evals por año |
|---|---|---|---|---|---|---|---|---|
| Base: Lucid Flex 25K (c) $97 · eval 1c · corte 450 · principal | $97 | 0,3 / 3,3 % | 8.395 / 6.929 | 4.183 / 2.335 | 8.301 / 6.711 | 0,6 / 4,1 % | 66,9 / 60,2 % | 9,0 / 12,1 |
| Candidata (eval 1c · corte 900 · pide apenas puede) · principal | $74,99 ×2, después $84,99 / reset $82,99 | 0,0 / 0,0 % | 9.961 / 9.136 | 5.052 / 3.906 | 9.981 / 9.192 | 0,3 / 0,7 % | 52,6 / 50,0 % | 5,0 / 7,0 |
| Candidata (eval 1c · corte 900 · pide apenas puede) · A1 (lista $141,99) | $141,99 | 0,1 / 1,0 % | 9.687 / 8.687 | 4.776 / 3.293 | 9.673 / 8.730 | 0,8 / 2,3 % | 52,6 / 50,0 % | 5,0 / 7,0 |
| Candidata (eval 1c · corte 900 · pide apenas puede) · A2 (cargo 3,5 %) | $74,99 ×2, después $84,99 / reset $82,99 | 0,0 / 0,0 % | 9.597 / 8.796 | 4.859 / 3.754 | 9.618 / 8.851 | 0,3 / 0,7 % | 52,6 / 50,0 % | 5,0 / 7,0 |
| Candidata (eval 1c · corte 900 · pide apenas puede) · A3 (día sin operar) | $74,99 ×2, después $84,99 / reset $82,99 | 0,0 / 0,0 % | 9.585 / 8.754 | 5.162 / 3.578 | 9.610 / 8.820 | 0,3 / 0,6 % | 52,6 / 50,0 % | 4,9 / 6,8 |
| Candidata (eval 1c · corte 900 · pide apenas puede) · **A4 (conjunta)** | $141,99 | 0,1 / 1,0 % | 8.902 / 7.969 | 4.638 / 2.864 | 8.959 / 8.044 | 0,9 / 2,5 % | 52,6 / 50,0 % | 4,9 / 6,8 |

### Edge −35 % (el caso de planeamiento)

| Configuración · lectura | Precio | Caja agotada | Neto 12 m (mediana) | Neto 12 m (p10) | Neto 12 m (media) | P(año en pérdida) | Cobro ≤ 44 d | Evals por año |
|---|---|---|---|---|---|---|---|---|
| Base: Lucid Flex 25K (c) $97 · eval 1c · corte 450 · principal | $97 | 10,2 / 20,6 % | 4.336 / 3.288 | -935 / -970 | 4.287 / 3.259 | 14,0 / 26,3 % | 42,3 / 42,3 % | 12,6 / 16,0 |
| Candidata (eval 1c · corte 900 · pide apenas puede) · principal | $74,99 ×2, después $84,99 / reset $82,99 | 0,3 / 1,0 % | 6.192 / 5.725 | 677 / 353 | 5.857 / 5.478 | 5,0 / 6,5 % | 31,6 / 32,6 % | 6,9 / 8,8 |
| Candidata (eval 1c · corte 900 · pide apenas puede) · A1 (lista $141,99) | $141,99 | 5,4 / 10,8 % | 5.758 / 5.040 | -112 / -917 | 5.368 / 4.776 | 10,9 / 16,7 % | 31,6 / 32,6 % | 6,9 / 8,8 |
| Candidata (eval 1c · corte 900 · pide apenas puede) · A2 (cargo 3,5 %) | $74,99 ×2, después $84,99 / reset $82,99 | 0,3 / 1,0 % | 5.962 / 5.497 | 621 / 306 | 5.633 / 5.261 | 5,0 / 7,1 % | 31,6 / 32,6 % | 6,9 / 8,8 |
| Candidata (eval 1c · corte 900 · pide apenas puede) · A3 (día sin operar) | $74,99 ×2, después $84,99 / reset $82,99 | 0,3 / 1,0 % | 6.222 / 5.656 | 673 / 398 | 5.752 / 5.392 | 4,9 / 5,5 % | 31,6 / 32,6 % | 6,7 / 8,6 |
| Candidata (eval 1c · corte 900 · pide apenas puede) · **A4 (conjunta)** | $141,99 | 5,7 / 10,8 % | 5.578 / 4.710 | -266 / -918 | 5.052 / 4.477 | 11,8 / 16,8 % | 31,6 / 32,6 % | 6,7 / 8,6 |

### Edge cero

| Configuración · lectura | Precio | Caja agotada | Neto 12 m (mediana) | Neto 12 m (p10) | Neto 12 m (media) | P(año en pérdida) | Cobro ≤ 44 d | Evals por año |
|---|---|---|---|---|---|---|---|---|
| Base: Lucid Flex 25K (c) $97 · eval 1c · corte 450 · principal | $97 | 73,5 / 76,0 % | -970 / -970 | -970 / -970 | -243 / -290 | 78,8 / 80,3 % | 14,9 / 19,5 % | 23,9 / 27,7 |
| Candidata (eval 1c · corte 900 · pide apenas puede) · principal | $74,99 ×2, después $84,99 / reset $82,99 | 38,4 / 42,3 % | -438 / -378 | -984 / -984 | 676 / 776 | 56,6 / 56,8 % | 11,3 / 13,5 % | 14,0 / 15,9 |
| Candidata (eval 1c · corte 900 · pide apenas puede) · A1 (lista $141,99) | $141,99 | 68,0 / 72,1 % | -994 / -994 | -994 / -994 | -6 / -39 | 76,2 / 77,8 % | 11,3 / 13,5 % | 14,0 / 15,9 |
| Candidata (eval 1c · corte 900 · pide apenas puede) · A2 (cargo 3,5 %) | $74,99 ×2, después $84,99 / reset $82,99 | 38,5 / 42,4 % | -463 / -404 | -984 / -984 | 617 / 710 | 57,8 / 57,3 % | 11,3 / 13,5 % | 14,0 / 15,9 |
| Candidata (eval 1c · corte 900 · pide apenas puede) · A3 (día sin operar) | $74,99 ×2, después $84,99 / reset $82,99 | 38,2 / 42,4 % | -409 / -448 | -984 / -984 | 684 / 639 | 57,0 / 58,1 % | 11,3 / 13,5 % | 13,9 / 15,9 |
| Candidata (eval 1c · corte 900 · pide apenas puede) · **A4 (conjunta)** | $141,99 | 68,7 / 73,5 % | -994 / -994 | -994 / -994 | -23 / -151 | 76,6 / 79,8 % | 11,3 / 13,5 % | 13,9 / 15,9 |

### Qué condición rompe cada lectura (no decide)

La misma regla aplicada a la candidata con cada lectura por separado y a las dos informativas. «sí» = cumple esa condición en ese período.

| Configuración · lectura | 2020-22: 1 · 2 · 3 · 4 | 2023-26: 1 · 2 · 3 · 4 | Cumpliría | IC de 2023-26 incluye el cero |
|---|---|---|---|---|
| Candidata (eval 1c · corte 900 · pide apenas puede) · principal | sí · sí · sí · sí | sí · sí · sí · sí | sí | no |
| Candidata (eval 1c · corte 900 · pide apenas puede) · A1 (lista $141,99) | sí · sí · sí · no | sí · sí · sí · no | no | no |
| Candidata (eval 1c · corte 900 · pide apenas puede) · A2 (cargo 3,5 %) | sí · sí · sí · sí | sí · sí · sí · sí | sí | no |
| Candidata (eval 1c · corte 900 · pide apenas puede) · A3 (día sin operar) | sí · sí · sí · sí | sí · sí · sí · sí | sí | no |
| Candidata (eval 1c · corte 900 · pide apenas puede) · **A4 (conjunta)** | sí · sí · sí · no | sí · sí · sí · no | no | no |
| Informativa: eval 1c · corte 900 · pide con 750 · principal | sí · sí · sí · sí | sí · sí · sí · sí | sí | no |
| Informativa: eval 1c · corte 900 · pide con 750 · A1 (lista $141,99) | sí · sí · sí · no | sí · sí · sí · no | no | no |
| Informativa: eval 1c · corte 900 · pide con 750 · A2 (cargo 3,5 %) | sí · sí · sí · sí | sí · sí · sí · sí | sí | no |
| Informativa: eval 1c · corte 900 · pide con 750 · A3 (día sin operar) | sí · sí · sí · sí | sí · sí · sí · sí | sí | no |
| Informativa: eval 1c · corte 900 · pide con 750 · **A4 (conjunta)** | sí · sí · sí · no | sí · sí · sí · no | no | no |
| Informativa: eval 2c · corte 900 · pide apenas puede · principal | sí · sí · sí · no | sí · sí · sí · no | no | no |
| Informativa: eval 2c · corte 900 · pide apenas puede · A1 (lista $141,99) | no · sí · no · no | no · no · no · no | no | no |
| Informativa: eval 2c · corte 900 · pide apenas puede · A2 (cargo 3,5 %) | sí · sí · sí · no | sí · sí · sí · no | no | no |
| Informativa: eval 2c · corte 900 · pide apenas puede · A3 (día sin operar) | sí · sí · sí · no | sí · sí · sí · no | no | no |
| Informativa: eval 2c · corte 900 · pide apenas puede · **A4 (conjunta)** | no · sí · no · no | no · no · no · no | no | no |

## Las dos informativas (no deciden)

Mismas lecturas que la candidata. Cada celda es 2020-22 / 2023-26.

| Configuración · lectura | Caja agotada (completo) | Caja agotada (−35 %) | Neto mediano (completo) | Neto mediano (−35 %) | P(año en pérdida) (−35 %) | Neto mediano (cero) | Cobro ≤ 44 d (−35 %) | Evals por año (−35 %) |
|---|---|---|---|---|---|---|---|---|
| Base: Lucid Flex 25K (c) $97 · eval 1c · corte 450 · principal | 0,3 / 3,3 % | 10,2 / 20,6 % | 8.395 / 6.929 | 4.336 / 3.288 | 14,0 / 26,3 % | -970 / -970 | 42,3 / 42,3 % | 12,6 / 16,0 |
| Informativa: eval 1c · corte 900 · pide con 750 · principal | 0,0 / 0,0 % | 0,4 / 1,3 % | 10.533 / 9.344 | 6.325 / 5.861 | 4,3 / 6,2 % | -299 / -375 | 27,8 / 29,3 % | 6,7 / 8,5 |
| Informativa: eval 1c · corte 900 · pide con 750 · A1 (lista $141,99) | 0,1 / 1,2 % | 6,0 / 11,0 % | 10.232 / 8.954 | 5.898 / 5.294 | 10,8 / 15,2 % | -994 / -994 | 27,8 / 29,3 % | 6,7 / 8,5 |
| Informativa: eval 1c · corte 900 · pide con 750 · A2 (cargo 3,5 %) | 0,0 / 0,0 % | 0,4 / 1,3 % | 10.150 / 9.000 | 6.083 / 5.634 | 4,5 / 6,4 % | -328 / -411 | 27,8 / 29,3 % | 6,7 / 8,5 |
| Informativa: eval 1c · corte 900 · pide con 750 · A3 (día sin operar) | 0,0 / 0,0 % | 0,4 / 1,3 % | 10.023 / 9.082 | 6.281 / 5.847 | 4,4 / 6,1 % | -302 / -451 | 27,8 / 29,3 % | 6,5 / 8,3 |
| Informativa: eval 1c · corte 900 · pide con 750 · **A4 (conjunta)** | 0,1 / 1,2 % | 6,0 / 10,8 % | 9.385 / 8.313 | 5.628 / 5.032 | 11,2 / 15,8 % | -994 / -994 | 27,8 / 29,3 % | 6,5 / 8,3 |
| Informativa: eval 2c · corte 900 · pide apenas puede · principal | 0,2 / 2,1 % | 8,0 / 15,8 % | 11.865 / 10.454 | 6.591 / 5.751 | 9,8 / 18,4 % | -980 / -980 | 48,5 / 47,2 % | 13,7 / 19,3 |
| Informativa: eval 2c · corte 900 · pide apenas puede · A1 (lista $141,99) | 3,0 / 11,8 % | 28,2 / 44,2 % | 11.321 / 9.288 | 5.089 / 1.903 | 29,9 / 46,0 % | -994 / -994 | 48,5 / 47,0 % | 13,7 / 19,3 |
| Informativa: eval 2c · corte 900 · pide apenas puede · A2 (cargo 3,5 %) | 0,2 / 2,1 % | 8,0 / 16,2 % | 11.430 / 10.047 | 6.324 / 5.492 | 10,2 / 18,7 % | -980 / -980 | 48,5 / 47,2 % | 13,7 / 19,3 |
| Informativa: eval 2c · corte 900 · pide apenas puede · A3 (día sin operar) | 0,2 / 2,1 % | 8,1 / 15,9 % | 11.379 / 9.999 | 6.483 / 5.602 | 10,1 / 18,6 % | -980 / -980 | 48,5 / 47,2 % | 13,5 / 19,0 |
| Informativa: eval 2c · corte 900 · pide apenas puede · **A4 (conjunta)** | 2,9 / 11,4 % | 28,3 / 45,4 % | 10.427 / 8.516 | 4.859 / 1.357 | 30,3 / 47,2 % | -994 / -994 | 48,5 / 47,0 % | 13,5 / 19,0 |

## Velocidad (se informa, no decide)

Probabilidad de haber cobrado en 22, 44 y 66 días hábiles; día mediano y monto mediano del primer cobro (solo sobre los caminos que cobran). Cada celda es 2020-22 / 2023-26. Con A3 el cobro se registra el día *d* en que se cumple la condición (el retiro se calcula con ese saldo); lo que demora es la operación siguiente.

| Edge | Configuración · lectura | Cobro ≤ 22 d | ≤ 44 d | ≤ 66 d | Día mediano | Monto del primer cobro (mediana) |
|---|---|---|---|---|---|---|
| completo | Base: Lucid Flex 25K (c) $97 · eval 1c · corte 450 · principal | 30,4 / 23,6 % | 66,9 / 60,2 % | 84,6 / 78,6 % | 34 / 36 | 798 / 736 |
| completo | Candidata (eval 1c · corte 900 · pide apenas puede) · principal | 12,1 / 12,2 % | 52,6 / 50,0 % | 76,3 / 72,6 % | 43 / 44 | 972 / 966 |
| completo | Candidata (eval 1c · corte 900 · pide apenas puede) · A3 (día sin operar) | 12,1 / 12,2 % | 52,6 / 50,0 % | 76,3 / 72,6 % | 43 / 44 | 972 / 966 |
| completo | Candidata (eval 1c · corte 900 · pide apenas puede) · **A4 (conjunta)** | 12,1 / 12,2 % | 52,6 / 50,0 % | 76,3 / 72,6 % | 43 / 44 | 937 / 933 |
| −35 % | Base: Lucid Flex 25K (c) $97 · eval 1c · corte 450 · principal | 16,5 / 14,3 % | 42,3 / 42,3 % | 61,0 / 60,6 % | 48 / 45 | 853 / 766 |
| −35 % | Candidata (eval 1c · corte 900 · pide apenas puede) · principal | 6,0 / 7,3 % | 31,6 / 32,6 % | 53,0 / 52,8 % | 62 / 61 | 1.028 / 937 |
| −35 % | Candidata (eval 1c · corte 900 · pide apenas puede) · A3 (día sin operar) | 6,0 / 7,3 % | 31,6 / 32,6 % | 53,0 / 52,8 % | 62 / 61 | 1.028 / 937 |
| −35 % | Candidata (eval 1c · corte 900 · pide apenas puede) · **A4 (conjunta)** | 6,0 / 7,3 % | 31,6 / 32,6 % | 53,0 / 52,8 % | 60 / 58 | 989 / 904 |
| −35 % | Informativa: eval 1c · corte 900 · pide con 750 · **A4 (conjunta)** | 4,7 / 6,9 % | 27,8 / 29,3 % | 47,6 / 48,4 % | 65 / 61 | 1.091 / 988 |
| −35 % | Informativa: eval 2c · corte 900 · pide apenas puede · **A4 (conjunta)** | 15,3 / 13,3 % | 48,5 / 47,0 % | 67,1 / 63,2 % | 39 / 35 | 865 / 945 |
| cero | Base: Lucid Flex 25K (c) $97 · eval 1c · corte 450 · principal | 5,8 / 8,0 % | 14,9 / 19,5 % | 24,5 / 30,4 % | 55 / 45 | 900 / 893 |
| cero | Candidata (eval 1c · corte 900 · pide apenas puede) · principal | 1,6 / 5,2 % | 11,3 / 13,5 % | 21,1 / 24,5 % | 90 / 82 | 1.034 / 1.051 |
| cero | Candidata (eval 1c · corte 900 · pide apenas puede) · A3 (día sin operar) | 1,6 / 5,2 % | 11,3 / 13,5 % | 21,1 / 24,5 % | 90 / 82 | 1.034 / 1.051 |
| cero | Candidata (eval 1c · corte 900 · pide apenas puede) · **A4 (conjunta)** | 1,6 / 5,2 % | 11,3 / 13,5 % | 21,1 / 24,5 % | 68 / 57 | 1.002 / 1.043 |

## Las tres mediciones informativas del plan

Lista de operaciones que usa la simulación: 8.289 operaciones en 1.638 días (2020-02 a 2026-10), armada como `acct_2027.build`. Comprobación: el P&L diario de esa lista con los pesos de la mezcla reproduce el que usa el motor con diferencia máxima 9.1e-13 (coincide). Pesos de la mezcla del motor (MOM1030 y CPI09 a 4 lotes), 1 contrato, P&L neto de costos, edge completo.

### 1. Operaciones cortas (regla de micro-scalping)

FundedNext descuenta la ganancia de las operaciones cerradas en menos de 10 segundos si pasan de 40 % de la ganancia registrada del ciclo (30 % = aviso), contando solo operaciones ganadoras. Con barras de 1 minuto no se puede medir en segundos: se informa la fracción de la ganancia de las operaciones ganadoras que viene de operaciones que entran y salen en la misma barra y la de las de hasta 2 barras. Una operación de menos de 10 segundos puede cruzar el cambio de minuto, así que la cota superior estricta es la de hasta 2 barras. Período completo de la lista; por período está en el JSON.

| Módulo | Operaciones | De 1 barra | De ≤ 2 barras | Ganancia de las ganadoras ($) | % de 1 barra | % de ≤ 2 barras | % de ≤ 2 barras sobre la ganancia neta |
|---|---|---|---|---|---|---|---|
| MOM1030 | 286 | 0 | 59 | 31.881 | 0,0 % | 26,9 % | 103,4 % |
| VW13 | 156 | 1 | 19 | 4.689 | 0,0 % | 15,4 % | 43,2 % |
| MOM11 | 1.254 | 2 | 127 | 43.110 | 0,0 % | 12,5 % | 76,1 % |
| VW13b | 429 | 1 | 37 | 12.396 | 0,0 % | 12,0 % | 58,9 % |
| LATE15 | 267 | 0 | 6 | 11.536 | 0,0 % | 4,8 % | 17,7 % |
| REV06 | 487 | 0 | 11 | 13.103 | 0,0 % | 3,4 % | 52,2 % |
| PIVOT_FADE#365 | 84 | 6 | 20 | 3.229 | 0,0 % | 3,0 % | 22,3 % |
| RVOL_DRIVE#4226 | 88 | 0 | 1 | 5.328 | 0,0 % | 2,5 % | 6,3 % |
| ICT | 135 | 0 | 6 | 7.455 | 0,0 % | 1,9 % | 13,1 % |
| CLOCK_ANCHOR#1527 | 153 | 0 | 3 | 8.219 | 0,0 % | 1,1 % | 3,2 % |
| ORB60 | 339 | 0 | 2 | 40.789 | 0,0 % | 0,9 % | 1,8 % |
| ORB90 | 288 | 0 | 1 | 26.496 | 0,0 % | 0,3 % | 0,7 % |
| CPI09 | 64 | 0 | 0 | 20.306 | 0,0 % | 0,0 % | 0,0 % |
| CRT11 | 140 | 0 | 0 | 24.958 | 0,0 % | 0,0 % | 0,0 % |
| LF0430 | 199 | 0 | 0 | 11.182 | 0,0 % | 0,0 % | 0,0 % |
| LF06 | 184 | 0 | 0 | 7.645 | 0,0 % | 0,0 % | 0,0 % |
| LON | 462 | 0 | 1 | 28.725 | 0,0 % | 0,0 % | 0,0 % |
| MOM13 | 532 | 0 | 0 | 31.789 | 0,0 % | 0,0 % | 0,0 % |
| MSEQ | 398 | 0 | 0 | 38.405 | 0,0 % | 0,0 % | 0,0 % |
| MSEQS | 58 | 0 | 0 | 8.094 | 0,0 % | 0,0 % | 0,0 % |
| NF05 | 232 | 0 | 0 | 17.082 | 0,0 % | 0,0 % | 0,0 % |
| ON07 | 640 | 0 | 1 | 15.984 | 0,0 % | 0,0 % | 0,0 % |
| OR_FAIL#142 | 241 | 1 | 2 | 16.674 | 0,0 % | 0,0 % | 0,0 % |
| VOLB | 1.173 | 9 | 10 | 104.034 | 0,0 % | 0,0 % | 0,0 % |
| **todos** | 8.289 | 20 | 306 | 533.110 | 0,0 % | 3,4 % | 10,8 % |

Las 20 operaciones de una barra son todas perdedoras: aportan 0 de la ganancia de las ganadoras.

La firma mide sobre la cuenta entera (todos los módulos juntos), así que la fila que cuenta es «todos»; por módulo se ve de dónde sale. La fuente dice «ganancia registrada» sin aclarar si es la de las ganadoras o la neta del ciclo: la última columna usa la neta (por eso un módulo puede pasar de 100 %).

Por período (todos los módulos): de 1 barra 0,0 % / 0,0 %; de ≤ 2 barras 3,2 % / 3,5 % de la ganancia de las ganadoras; sobre la ganancia neta 9,2 % / 11,8 % (2020-22 / 2023-26). La firma mide por ciclo (desde el último retiro), no por período: un ciclo corto con varias operaciones rápidas ganadoras podría pasar el umbral aunque el promedio no lo pase. No se modela.

### 2. Cierre a las 16:10 ET

FundedNext exige estar plano a las 15:10 CT (16:10 ET), con cierre automático y sin posición de un día a otro. Última salida de la lista: **15:55 ET** (2020-22: 15:55; 2023-26: 15:55); primera entrada 03:02 ET, última entrada 15:45 ET. Salidas después de las 16:10 ET: **0**; desde las 16:00 ET: 0. Hora = minuto ET de la barra de salida.

### 3. Compras de evals por año de la candidata

Exposición a la regla de «account rolling» (comprar muchas evals para pasar por azar), que la firma no cuantifica. «Sin frenar»: las que compraría la plaza en 252 días aunque la caja se agote; «hasta quedarse sin caja»: las que llega a pagar. Cada celda es 2020-22 / 2023-26.

| Lectura | Edge completo: sin frenar | hasta quedarse sin caja | −35 %: sin frenar | hasta quedarse sin caja | Cero: sin frenar | hasta quedarse sin caja |
|---|---|---|---|---|---|---|
| principal | 5,0 / 7,0 | 5,0 / 7,0 | 6,9 / 8,8 | 6,9 / 8,8 | 14,0 / 15,9 | 12,4 / 13,5 |
| A1 (lista $141,99) | 5,0 / 7,0 | 5,0 / 7,0 | 6,9 / 8,8 | 6,7 / 8,4 | 14,0 / 15,9 | 8,8 / 9,3 |
| A2 (cargo 3,5 %) | 5,0 / 7,0 | 5,0 / 7,0 | 6,9 / 8,8 | 6,9 / 8,8 | 14,0 / 15,9 | 12,3 / 13,5 |
| A3 (día sin operar) | 4,9 / 6,8 | 4,9 / 6,8 | 6,7 / 8,6 | 6,7 / 8,6 | 13,9 / 15,9 | 12,3 / 13,4 |
| **A4 (conjunta)** | 4,9 / 6,8 | 4,9 / 6,8 | 6,7 / 8,6 | 6,6 / 8,2 | 13,9 / 15,9 | 8,7 / 9,2 |

La base compra 12,6 / 16,0 evals por año con −35 % (sin frenar).

## Controles

Corren en `--selftest` (sin escribir el JSON ni el informe; sale con código 0 solo si pasan los cinco) y dentro de la corrida completa; los conteos de abajo son los de la corrida completa. Se corrieron antes de leer ningún resultado nuevo.

| Control | Qué compara | Conteo | Diferencias | Resultado |
|---|---|---|---|---|
| R | La base por este código contra `exp20_50k.json` (lectura principal) | 6 celdas, 78 métricas | máxima 0 | pasa |
| P | Candidata e informativas, lecturas principal y A1, contra `exp20_50k.json` (principal y «adversa») | 36 celdas, 468 métricas | máxima 0 | pasa |
| G | Referencia día por día sin el día sin operar contra el motor: cada fondeada contra `fund18` (retiros con día y monto, quiebre, día final) y la plaza completa contra `seat18` (cobros, compras por tipo, evals), todos los caminos de las tres configuraciones | 65.734 fondeadas (98.516 retiros, 46.345 quiebres, 10.567 terminadas en el quinto retiro); 18.000 caminos, 232.441 evals | 0 fondeadas distintas, monto máximo 0; plaza 0 (máxima 0) | pasa |
| H | A2 (motor con reparto 0,91675) contra 0,965 × la principal; A4 contra 0,965 × A3 (referencia) | 98.516 cobros A2; 95.436 cobros A4 | máxima 2.3e-13 / 2.3e-13; días distintos 0 / 0; compras y evals distintas 0 y 0 | pasa |
| D | A3: el día siguiente a cada pedido tiene resultado 0, el saldo no cambia, no califica y el ciclo queda con 0 días que califican; tras el quinto retiro la plaza no compra ese día; ningún día anulado sin pedido | 95.436 pedidos: 84.989 días anulados, 10.034 días de plaza quieta tras el quinto, 413 pedidos el último día del camino | 0 violaciones, 0 anulados sin pedido, 0 compras y 0 cobros en días anulados | pasa |
| M (informativo) | Métricas por camino agregadas contra `exp12_fast_payout.stats` | 96 comparaciones | máxima 2.8e-14 | pasa |

De los 84.989 días anulados, en 83.850 el mercado habría dado un resultado distinto de 0 (25.430 habrían calificado, ≥ $200; 40.166 habrían perdido).

## Desvíos del plan

Nada del plan se cambió. Donde el plan no dice cómo, se eligió lo siguiente:

1. **Quinto retiro con A3.** El quinto retiro termina la cuenta el día *d* (como en el motor). El plan no dice qué pasa con la plaza al día siguiente; se tomó la lectura más cara: la plaza queda quieta el día *d* + 1 (el pedido se hace ese día) y la eval nueva arranca en *d* + 2 (10.034 casos en la corrida).
2. **Día del cobro con A3.** El retiro se calcula con el saldo de *d* y el cobro se anota el día *d*, como en el motor (la demora del cobro no se modela, como fija el plan). Un pedido el último día del camino (413 casos) se cobra aunque el día sin operar caería fuera del horizonte.
3. **El día anulado** tampoco cuenta como día operado del ciclo ni entra en el mejor día del ciclo; en la Flex fondeada no hay mínimo de días operados ni consistencia, así que no cambia nada. No se mira el quiebre ese día (no hay posición).
4. **Referencia extendida.** `ref_gen21` es una copia de `exp20_50k.ref_gen` con el día sin operar; devuelve el monto bruto y el reparto se aplica afuera (cobro = reparto × monto, la misma cuenta que hace `fund18`), para que A3 y A4 salgan de una sola pasada. El control G compara contra el motor, no contra la `ref_gen` original.
5. **Semilla de los remuestreos:** el plan no la fija; se usó 20261213, con un juego de 5.000 remuestreos por celda (edge, período), el mismo para todas las configuraciones y lecturas de esa celda.
6. **Operaciones cortas.** El plan llama a la de una barra «cota superior de las de menos de 10 segundos»; en rigor una operación de menos de 10 segundos puede ocupar dos barras, así que la cota estricta es la de hasta 2 barras. Se informan las dos. Se mide sobre la lista completa y por período, no por ciclo como la firma.
7. **Control M** (métricas por camino contra `stats`) se agregó como informativo: las diferencias pareadas usan los resultados por camino y la regla usa `stats`.

## Qué no está modelado

- El cargo «de hasta 3,5 %» se toma entero y sobre lo cobrado; la fuente no dice la base ni el valor por medio de pago.
- De las dos redacciones sobre cuándo se puede pedir el retiro (un día sin operar, o esperar al cierre) se modela la más cara.
- El programa disciplinario y la regla de «account rolling» (sin umbral publicado): solo se informan las compras de evals por año.
- La comisión real de MNQ en la firma: se usa $1,90 por contrato + 1 tick por lado, como en todo el proyecto (la firma solo publica un ejemplo de NQ a $2,88 por lado).
- La demora del cobro (la firma promete 24 horas; la transferencia bancaria queda fuera) y los topes por medio de cobro (USDT hasta $1.000 por retiro; el retiro neto máximo es 1.425).
- El descuento por micro-scalping por ciclo (se informa la fracción de la ganancia con barras de 1 minuto) y el cierre de las 16:10 ET (la lista no tiene salidas después).
- La ganancia que queda en la cuenta al concluir tras el quinto retiro no se cobra (como en el motor). El paso a live a los 15 retiros del perfil no se modela.
- El precio de promoción ($74,99 las dos primeras compras con el cupón FNFLEX) no tiene fecha de fin; si un reset cuenta como una de las dos primeras compras no está publicado (el modelo cuenta toda compra, como el 20). A1 y A4 usan la lista en todas las compras, también en los resets.
- Es una simulación con caminos remuestreados de 2020-26: se informan siempre los tres casos (edge completo, −35 % y cero) y no se prometen ingresos.

## Cómo repetirlo

```bash
cd research/mine
python3 exp21_fnflex_adverse.py --selftest --jobs 2   # solo los controles R, P, G, H, D (no escribe nada)
python3 exp21_fnflex_adverse.py --jobs 2              # corrida completa: JSON + este informe
python3 exp21_fnflex_adverse.py --md                   # rearma el informe desde el JSON
```

Si falta `research/data/nq_1m.npz`: `bash tools/cloud_setup.sh`. La corrida completa tardó 45 s con 2 procesos.
