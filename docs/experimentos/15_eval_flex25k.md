# Experimento 15: tamaño de la eval en la Lucid Flex 25K con una caja de $1.000 — 2026-12-12

Regla pre-registrada: `docs/PLAN_2026-12-12_exp15.md`. Script: `research/mine/exp15_eval25k.py`. Mismo motor y mismos 1000 caminos por período y edge que el experimento 12; caja inicial $1.000; fondeada a 1 contrato con retiro a $1.000. Cada celda es arranques 2020-22 / 2023-26.

## Veredicto

**Sin cambio.** No cumple las restricciones en T2; el neto mediano de T2 baja más de 10 %. Base: 45,9 % / 44,7 % de primer cobro en 44 días con −35 %. Mejor de T1: eval 2 contratos (54,0 % / 48,4 %).

## Edge −35 % (caso de planificación)

| Eval | Cobro ≤ 22 d | Cobro ≤ 44 d | Cobro ≤ 66 d | Día del 1.er cobro (mediana) | Evals aprobadas | Evals por año | Sin caja | Neto 12 m (mediana) | Neto 12 m (p10) | Año en pérdida |
|---|---|---|---|---|---|---|---|---|---|---|
| eval 1 contrato (base, experimento 12) | 18,8 / 15,5 % | 45,9 / 44,7 % | 65,6 / 62,1 % | 45 / 44 | 44,9 / 39,8 % | 12,7 / 16,0 | 6,8 / 15,7 % | 4.750 / 3.796 | 60 / −979 | 9,6 / 20,5 % |
| eval 2 contratos | 22,6 / 18,5 % | 54,0 / 48,4 % | 71,8 / 65,3 % | 33 / 34 | 35,6 / 29,8 % | 20,5 / 27,2 | 22,0 / 36,8 % | 4.451 / 2.341 | −979 / −979 | 23,1 / 39,5 % |
| eval 1 contrato con lotes de winrate alto x8 | 17,7 / 15,8 % | 44,1 / 44,6 % | 63,2 / 62,4 % | 45 / 43 | 37,6 / 34,3 % | 15,0 / 18,7 | 12,3 / 22,4 % | 4.358 / 3.263 | −979 / −979 | 15,6 / 25,8 % |

## Edge completo

| Eval | Cobro ≤ 22 d | Cobro ≤ 44 d | Cobro ≤ 66 d | Día del 1.er cobro (mediana) | Evals aprobadas | Evals por año | Sin caja | Neto 12 m (mediana) | Neto 12 m (p10) | Año en pérdida |
|---|---|---|---|---|---|---|---|---|---|---|
| eval 1 contrato (base, experimento 12) | 33,3 / 26,1 % | 71,2 / 62,6 % | 86,4 / 80,7 % | 31 / 35 | 63,3 / 53,3 % | 9,2 / 12,4 | 0,4 / 2,2 % | 8.767 / 7.149 | 4.763 / 2.724 | 0,6 / 2,9 % |
| eval 2 contratos | 42,3 / 38,4 % | 79,7 / 70,9 % | 91,3 / 86,2 % | 25 / 27 | 55,9 / 42,3 % | 12,6 / 18,5 | 0,7 / 8,0 % | 9.510 / 7.511 | 5.447 / 1.846 | 0,9 / 8,2 % |
| eval 1 contrato con lotes de winrate alto x8 | 32,3 / 29,9 % | 70,5 / 65,6 % | 87,0 / 82,0 % | 32 / 32 | 56,9 / 48,0 % | 10,4 / 14,0 | 0,6 / 4,0 % | 8.596 / 7.045 | 4.460 / 2.286 | 1,0 / 4,8 % |

## Edge cero

| Eval | Cobro ≤ 22 d | Cobro ≤ 44 d | Cobro ≤ 66 d | Día del 1.er cobro (mediana) | Evals aprobadas | Evals por año | Sin caja | Neto 12 m (mediana) | Neto 12 m (p10) | Año en pérdida |
|---|---|---|---|---|---|---|---|---|---|---|
| eval 1 contrato (base, experimento 12) | 7,1 / 8,6 % | 18,4 / 20,2 % | 31,1 / 31,2 % | 56 / 48 | 18,3 / 18,6 % | 23,3 / 27,7 | 63,2 / 72,1 % | −979 / −979 | −979 / −979 | 69,9 / 77,0 % |
| eval 2 contratos | 9,0 / 9,8 % | 21,1 / 24,9 % | 28,2 / 30,1 % | 34 / 30 | 15,0 / 13,3 % | 45,1 / 52,7 | 86,5 / 89,5 % | −979 / −979 | −979 / −979 | 88,7 / 91,5 % |
| eval 1 contrato con lotes de winrate alto x8 | 6,4 / 8,1 % | 15,9 / 19,8 % | 27,2 / 29,9 % | 53 / 42 | 13,7 / 17,6 % | 27,5 / 31,5 | 73,2 / 75,9 % | −979 / −979 | −979 / −979 | 78,4 / 81,4 % |

"Sin caja" = la caja de $1.000 no alcanzó para la eval siguiente dentro de los 12 meses. El día mediano del primer cobro se calcula solo sobre los caminos que cobran.

## Límites

- Simulación, no resultados reales. T2 no es fuera de muestra para el edge de la estrategia, solo para esta elección.
- Precio de la eval $89 y tope de $1.000 por retiro según el relevamiento de octubre de 2026; ver `docs/experimentos/12b_sensibilidad_reglas.md`.
- Dos candidatos y una base: la confirmación en T2 es una sola comparación.
