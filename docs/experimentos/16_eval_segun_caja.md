# Experimento 16: tamaño de la eval según la caja que queda (Lucid Flex 25K) — 2026-12-12

Regla pre-registrada: `docs/PLAN_2026-12-12_exp16.md`. Script: `research/mine/exp16_eval_cash.py`. Mismos 1000 caminos por período y edge que los experimentos 12 y 15; caja inicial $1.000; fondeada a 1 contrato con retiro a $1.000. Cada celda es arranques 2020-22 / 2023-26.

Política: al comprar cada eval, 2 contratos si la caja disponible antes de pagarla está en el umbral o más; si no, 1 contrato.

## Veredicto

**Sin cambio.** El neto mediano de T2 baja más de 10 %. Base: 45,9 % / 44,7 % de primer cobro en 44 días con −35 %. Mejor de T1: 2 contratos con la caja en 600 o más (53,2 % / 48,6 %).

## Edge −35 % (caso de planificación)

| Eval | Cobro ≤ 22 d | Cobro ≤ 44 d | Cobro ≤ 66 d | Día del 1.er cobro (mediana) | Evals a 2 contratos | Evals por año | Sin caja | Neto 12 m (mediana) | Neto 12 m (p10) | Año en pérdida |
|---|---|---|---|---|---|---|---|---|---|---|
| siempre 1 contrato (base, experimento 12) | 18,8 / 15,5 % | 45,9 / 44,7 % | 65,6 / 62,1 % | 45 / 44 | 0 / 0 % | 12,7 / 16,0 | 6,8 / 15,7 % | 4.750 / 3.796 | 60 / −979 | 9,6 / 20,5 % |
| 2 contratos con la caja en 1.000 o más | 21,5 / 17,1 % | 47,9 / 45,2 % | 67,1 / 62,7 % | 44 / 43 | 72 / 67 % | 17,4 / 21,9 | 7,1 / 17,3 % | 4.747 / 3.344 | −242 / −979 | 11,5 / 22,9 % |
| 2 contratos con la caja en 800 o más | 21,8 / 19,0 % | 51,3 / 48,2 % | 69,0 / 65,2 % | 39 / 40 | 80 / 75 % | 18,3 / 22,9 | 9,0 / 19,7 % | 4.757 / 3.284 | −615 / −979 | 11,9 / 24,0 % |
| 2 contratos con la caja en 600 o más | 22,6 / 18,6 % | 53,2 / 48,6 % | 70,0 / 64,7 % | 37 / 38 | 86 / 80 % | 18,8 / 23,7 | 11,7 / 24,1 % | 4.729 / 3.036 | −960 / −979 | 14,9 / 28,6 % |
| siempre 2 contratos (experimento 15) | 22,6 / 18,5 % | 54,0 / 48,4 % | 71,8 / 65,3 % | 33 / 34 | 100 / 100 % | 20,5 / 27,2 | 22,0 / 36,8 % | 4.451 / 2.341 | −979 / −979 | 23,1 / 39,5 % |

## Edge completo

| Eval | Cobro ≤ 22 d | Cobro ≤ 44 d | Cobro ≤ 66 d | Día del 1.er cobro (mediana) | Evals a 2 contratos | Evals por año | Sin caja | Neto 12 m (mediana) | Neto 12 m (p10) | Año en pérdida |
|---|---|---|---|---|---|---|---|---|---|---|
| siempre 1 contrato (base, experimento 12) | 33,3 / 26,1 % | 71,2 / 62,6 % | 86,4 / 80,7 % | 31 / 35 | 0 / 0 % | 9,2 / 12,4 | 0,4 / 2,2 % | 8.767 / 7.149 | 4.763 / 2.724 | 0,6 / 2,9 % |
| 2 contratos con la caja en 1.000 o más | 38,8 / 33,2 % | 74,7 / 65,7 % | 88,5 / 82,1 % | 27 / 33 | 86 / 81 % | 12,0 / 16,9 | 0,5 / 2,0 % | 9.383 / 7.641 | 5.283 / 2.822 | 0,7 / 3,2 % |
| 2 contratos con la caja en 800 o más | 42,0 / 39,0 % | 78,0 / 68,1 % | 90,2 / 83,0 % | 25 / 29 | 94 / 88 % | 12,3 / 17,5 | 0,5 / 3,2 % | 9.496 / 7.618 | 5.427 / 2.610 | 0,6 / 3,9 % |
| 2 contratos con la caja en 600 o más | 42,3 / 38,4 % | 79,3 / 69,2 % | 91,2 / 83,9 % | 25 / 28 | 98 / 93 % | 12,5 / 17,9 | 0,6 / 4,3 % | 9.510 / 7.607 | 5.443 / 2.582 | 0,7 / 5,0 % |
| siempre 2 contratos (experimento 15) | 42,3 / 38,4 % | 79,7 / 70,9 % | 91,3 / 86,2 % | 25 / 27 | 100 / 100 % | 12,6 / 18,5 | 0,7 / 8,0 % | 9.510 / 7.511 | 5.447 / 1.846 | 0,9 / 8,2 % |

## Edge cero

| Eval | Cobro ≤ 22 d | Cobro ≤ 44 d | Cobro ≤ 66 d | Día del 1.er cobro (mediana) | Evals a 2 contratos | Evals por año | Sin caja | Neto 12 m (mediana) | Neto 12 m (p10) | Año en pérdida |
|---|---|---|---|---|---|---|---|---|---|---|
| siempre 1 contrato (base, experimento 12) | 7,1 / 8,6 % | 18,4 / 20,2 % | 31,1 / 31,2 % | 56 / 48 | 0 / 0 % | 23,3 / 27,7 | 63,2 / 72,1 % | −979 / −979 | −979 / −979 | 69,9 / 77,0 % |
| 2 contratos con la caja en 1.000 o más | 8,5 / 9,3 % | 19,5 / 20,6 % | 32,2 / 31,6 % | 55 / 44 | 32 / 30 % | 27,5 / 32,2 | 68,6 / 76,8 % | −979 / −979 | −979 / −979 | 77,4 / 83,7 % |
| 2 contratos con la caja en 800 o más | 8,5 / 9,0 % | 20,1 / 21,1 % | 32,4 / 31,7 % | 50 / 39 | 39 / 36 % | 28,7 / 33,5 | 72,2 / 80,3 % | −979 / −979 | −979 / −979 | 79,2 / 86,1 % |
| 2 contratos con la caja en 600 o más | 9,0 / 9,6 % | 19,7 / 22,8 % | 31,2 / 32,3 % | 45 / 36 | 46 / 42 % | 29,9 / 34,6 | 76,4 / 82,5 % | −979 / −979 | −979 / −979 | 82,9 / 87,1 % |
| siempre 2 contratos (experimento 15) | 9,0 / 9,8 % | 21,1 / 24,9 % | 28,2 / 30,1 % | 34 / 30 | 100 / 100 % | 45,1 / 52,7 | 86,5 / 89,5 % | −979 / −979 | −979 / −979 | 88,7 / 91,5 % |

"Sin caja" = la caja de $1.000 no alcanzó para la eval siguiente dentro de los 12 meses. El día mediano del primer cobro se calcula solo sobre los caminos que cobran.

## Control

`python3 exp16_eval_cash.py --selftest`: con el umbral en +∞ reproduce el flujo diario del experimento 12 (1 contrato) y con −∞ el del experimento 15 (2 contratos), 0 diferencias en los seis (edge, período).

## Límites

- Simulación, no resultados reales. T2 no es fuera de muestra para el edge de la estrategia.
- La idea nace de haber visto T2 en el experimento 15: T2 solo es ciego para elegir el umbral.
- Precio de la eval $89 y tope de $1.000 por retiro según el relevamiento de octubre de 2026; a $119 o más la caja se agota mucho más seguido (experimento 12b).
- Tres umbrales y una base: una sola comparación en T2.
