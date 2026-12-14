# Experimento 14: escalera de cuentas con una caja de $1.000 — 2026-12-12

Regla pre-registrada: `docs/PLAN_2026-12-12_exp13_14.md` (commit `b03b4d1`). Script: `research/mine/exp14_ladder.py`. Caja inicial $1.000, precio de lista, 252 días hábiles, 1000 caminos por período y edge, todas las plazas de una política sobre el mismo camino. Cada celda es arranques 2020-22 / 2023-26.

## Veredicto

- **Elegida en T1:** hasta 5 plazas | adicionales Lucid Flex 25K | abrir con 500 por plaza. Neto mediano a 12 meses con −35 %: $14.902 en T1 y $6.800 en T2.
- **Base (una plaza, experimento 12):** $4.750 / $3.796.
- **Confirmación en T2:** NO confirma (restricciones en T2: no cumple; exige superar a la base en al menos 10 %). 23 de 25 políticas cumplen las restricciones en T1.

## Todas las políticas: edge −35 % (caso de planificación)

| Política | Neto 12 m (mediana) | Neto 12 m (p10) | Sin caja | Año en pérdida | Cobro ≤ 44 d | Plazas vivas al final | Evals por año |
|---|---|---|---|---|---|---|---|
| hasta 5 plazas | adicionales Lucid Flex 25K | abrir con 500 por plaza | 14.902 / 6.800 | -969 / -979 | 19,3 / 35,9 % | 22,3 / 40,1 % | 45,9 / 44,7 % | 5 / 5 | 41,6 / 45,0 |
| hasta 3 plazas | adicionales Lucid Flex 150K | abrir con 1000 por plaza | 13.559 / 3.099 | -975 / -979 | 17,9 / 30,8 % | 25,9 / 40,0 % | 45,9 / 44,7 % | 3 / 3 | 24,3 / 27,3 |
| hasta 2 plazas | adicionales Lucid Flex 150K | abrir con 1000 por plaza | 12.407 / 6.148 | -958 / -979 | 14,3 / 26,5 % | 20,2 / 33,9 % | 45,9 / 44,7 % | 2 / 2 | 19,3 / 22,1 |
| hasta 3 plazas | adicionales Lucid Flex 25K | abrir con 500 por plaza | 10.951 / 6.793 | -969 / -979 | 16,1 / 29,0 % | 18,1 / 32,3 % | 45,9 / 44,7 % | 3 / 3 | 28,7 / 32,3 |
| hasta 5 plazas | adicionales Lucid Flex 150K | abrir con 1000 por plaza | 10.032 / 711 | -975 / -979 | 21,3 / 36,3 % | 29,9 / 45,5 % | 45,9 / 44,7 % | 5 / 2 | 32,1 / 35,2 |
| hasta 2 plazas | adicionales Lucid Flex 150K | abrir con 1500 por plaza | 9.937 / 4.390 | -715 / -979 | 8,8 / 19,9 % | 14,0 / 28,3 % | 45,9 / 44,7 % | 2 / 2 | 18,6 / 21,8 |
| hasta 5 plazas | adicionales Lucid Flex 25K | abrir con 250 por plaza | 9.807 / -966 | -979 / -979 | 44,6 / 57,0 % | 45,1 / 57,5 % | 47,5 / 42,7 % | 5 / 0 | 37,9 / 38,6 |
| hasta 3 plazas | adicionales Lucid Flex 150K | abrir con 1500 por plaza | 9.499 / 2.602 | -932 / -979 | 10,9 / 22,5 % | 16,4 / 31,6 % | 45,9 / 44,7 % | 3 / 3 | 22,6 / 26,1 |
| hasta 5 plazas | adicionales Lucid Flex 25K | abrir con 1000 por plaza | 9.278 / 4.623 | -336 / -979 | 7,8 / 19,3 % | 12,0 / 27,0 % | 45,9 / 44,7 % | 5 / 5 | 35,3 / 39,1 |
| hasta 3 plazas | adicionales Lucid Flex 25K | abrir con 250 por plaza | 9.132 / -941 | -979 / -979 | 40,2 / 52,2 % | 40,5 / 53,5 % | 47,5 / 42,7 % | 3 / 0 | 26,0 / 27,5 |
| hasta 2 plazas | adicionales Lucid Flex 25K | abrir con 250 por plaza | 8.538 / 4.953 | -979 / -979 | 24,6 / 37,8 % | 25,7 / 39,6 % | 47,0 / 45,6 % | 2 / 2 | 21,0 / 23,1 |
| hasta 3 plazas | adicionales Lucid Flex 25K | abrir con 1000 por plaza | 8.418 / 5.270 | -298 / -979 | 7,4 / 17,8 % | 11,3 / 25,2 % | 45,9 / 44,7 % | 3 / 3 | 25,9 / 29,4 |
| hasta 2 plazas | adicionales Lucid Flex 25K | abrir con 500 por plaza | 8.195 / 5.941 | -958 / -979 | 12,3 / 23,5 % | 14,8 / 27,1 % | 45,9 / 44,7 % | 2 / 2 | 21,1 / 24,3 |
| hasta 2 plazas | adicionales Lucid Flex 25K | abrir con 1000 por plaza | 7.206 / 4.856 | -230 / -979 | 7,1 / 16,7 % | 10,6 / 22,9 % | 45,9 / 44,7 % | 2 / 2 | 19,8 / 22,9 |
| hasta 5 plazas | adicionales Lucid Flex 150K | abrir con 1500 por plaza | 7.200 / 1.817 | -950 / -979 | 12,2 / 24,9 % | 19,1 / 35,8 % | 45,9 / 44,7 % | 5 / 2 | 29,0 / 32,6 |
| hasta 2 plazas | adicionales Lucid Flex 150K | abrir con 2000 por plaza | 7.022 / 3.133 | -460 / -979 | 7,9 / 18,1 % | 12,4 / 25,2 % | 45,9 / 44,7 % | 2 / 2 | 17,6 / 20,5 |
| hasta 3 plazas | adicionales Lucid Flex 25K | abrir con 1500 por plaza | 6.586 / 3.831 | 7 / -979 | 6,8 / 16,1 % | 9,9 / 21,9 % | 45,9 / 44,7 % | 3 / 3 | 23,0 / 26,2 |
| hasta 5 plazas | adicionales Lucid Flex 25K | abrir con 1500 por plaza | 6.206 / 3.572 | 4 / -979 | 6,9 / 16,1 % | 10,0 / 22,0 % | 45,9 / 44,7 % | 5 / 3 | 28,9 / 31,5 |
| hasta 2 plazas | adicionales Lucid Flex 25K | abrir con 1500 por plaza | 6.196 / 4.114 | 16 / -979 | 6,8 / 15,7 % | 9,8 / 21,0 % | 45,9 / 44,7 % | 2 / 2 | 18,4 / 21,4 |
| hasta 3 plazas | adicionales Lucid Flex 150K | abrir con 2000 por plaza | 6.037 / 2.717 | -460 / -979 | 7,9 / 18,5 % | 12,4 / 26,0 % | 45,9 / 44,7 % | 3 / 2 | 20,5 / 23,7 |
| hasta 2 plazas | adicionales Lucid Flex 25K | abrir con 2000 por plaza | 5.506 / 3.661 | 60 / -979 | 6,8 / 15,7 % | 9,6 / 20,5 % | 45,9 / 44,7 % | 2 / 2 | 17,3 / 20,2 |
| hasta 3 plazas | adicionales Lucid Flex 25K | abrir con 2000 por plaza | 5.215 / 3.537 | 60 / -979 | 6,8 / 15,7 % | 9,6 / 20,5 % | 45,9 / 44,7 % | 3 / 2 | 20,3 / 22,8 |
| hasta 5 plazas | adicionales Lucid Flex 25K | abrir con 2000 por plaza | 5.188 / 3.518 | 60 / -979 | 6,8 / 15,7 % | 9,6 / 20,5 % | 45,9 / 44,7 % | 3 / 2 | 23,6 / 25,7 |
| hasta 5 plazas | adicionales Lucid Flex 150K | abrir con 2000 por plaza | 4.760 / 2.534 | -626 / -979 | 8,2 / 19,5 % | 13,4 / 27,9 % | 45,9 / 44,7 % | 3 / 2 | 25,3 / 28,3 |
| base: una plaza (experimento 12) | 4.750 / 3.796 | 60 / -979 | 6,8 / 15,7 % | 9,6 / 20,5 % | 45,9 / 44,7 % | 1 / 1 | 12,3 / 14,7 |

## Todas las políticas: edge completo

| Política | Neto 12 m (mediana) | Neto 12 m (p10) | Sin caja | Año en pérdida | Cobro ≤ 44 d | Plazas vivas al final | Evals por año |
|---|---|---|---|---|---|---|---|
| hasta 5 plazas | adicionales Lucid Flex 25K | abrir con 500 por plaza | 35.697 / 25.936 | 16.062 / 3.217 | 1,2 / 7,1 % | 1,4 / 7,9 % | 71,2 / 62,6 % | 5 / 5 | 38,1 / 47,4 |
| hasta 3 plazas | adicionales Lucid Flex 150K | abrir con 1000 por plaza | 47.094 / 36.778 | 17.339 / 785 | 1,1 / 5,8 % | 2,2 / 7,8 % | 71,2 / 62,6 % | 3 / 3 | 21,6 / 27,6 |
| hasta 2 plazas | adicionales Lucid Flex 150K | abrir con 1000 por plaza | 29.909 / 23.790 | 14.157 / 2.847 | 0,9 / 4,8 % | 1,8 / 6,5 % | 71,2 / 62,6 % | 2 / 2 | 15,8 / 20,6 |
| hasta 3 plazas | adicionales Lucid Flex 25K | abrir con 500 por plaza | 23.371 / 17.461 | 11.504 / 3.883 | 1,1 / 5,9 % | 1,2 / 6,5 % | 71,2 / 62,6 % | 3 / 3 | 24,4 / 31,1 |
| hasta 5 plazas | adicionales Lucid Flex 150K | abrir con 1000 por plaza | 76.842 / 59.024 | 19.401 / -365 | 1,3 / 8,3 % | 3,0 / 11,0 % | 71,2 / 62,6 % | 5 / 5 | 32,1 / 39,7 |
| hasta 2 plazas | adicionales Lucid Flex 150K | abrir con 1500 por plaza | 27.143 / 20.623 | 10.057 / 2.122 | 0,4 / 2,8 % | 0,7 / 4,0 % | 71,2 / 62,6 % | 2 / 2 | 15,2 / 19,8 |
| hasta 5 plazas | adicionales Lucid Flex 25K | abrir con 250 por plaza | 40.557 / 26.470 | -954 / -979 | 10,6 / 28,8 % | 10,7 / 29,0 % | 74,1 / 63,7 % | 5 / 5 | 39,6 / 44,4 |
| hasta 3 plazas | adicionales Lucid Flex 150K | abrir con 1500 por plaza | 40.966 / 31.304 | 10.332 / 1.606 | 0,5 / 3,1 % | 0,9 / 4,6 % | 71,2 / 62,6 % | 3 / 3 | 20,3 / 25,9 |
| hasta 5 plazas | adicionales Lucid Flex 25K | abrir con 1000 por plaza | 30.008 / 21.562 | 10.733 / 2.190 | 0,4 / 2,6 % | 0,6 / 4,1 % | 71,2 / 62,6 % | 5 / 5 | 34,0 / 41,1 |
| hasta 3 plazas | adicionales Lucid Flex 25K | abrir con 250 por plaza | 25.818 / 17.953 | 2.952 / -979 | 9,6 / 24,2 % | 9,6 / 24,4 % | 74,1 / 63,7 % | 3 / 3 | 25,3 / 29,4 |
| hasta 2 plazas | adicionales Lucid Flex 25K | abrir con 250 por plaza | 17.439 / 13.365 | 9.124 / -979 | 3,0 / 12,5 % | 3,1 / 13,0 % | 73,3 / 64,4 % | 2 / 2 | 17,9 / 22,4 |
| hasta 3 plazas | adicionales Lucid Flex 25K | abrir con 1000 por plaza | 20.789 / 15.456 | 9.124 / 2.835 | 0,4 / 2,4 % | 0,6 / 3,6 % | 71,2 / 62,6 % | 3 / 3 | 22,6 / 28,4 |
| hasta 2 plazas | adicionales Lucid Flex 25K | abrir con 500 por plaza | 16.342 / 12.370 | 8.505 / 3.909 | 0,8 / 3,7 % | 1,0 / 4,6 % | 71,2 / 62,6 % | 2 / 2 | 17,0 / 22,2 |
| hasta 2 plazas | adicionales Lucid Flex 25K | abrir con 1000 por plaza | 15.175 / 11.509 | 7.373 / 3.019 | 0,4 / 2,4 % | 0,6 / 3,5 % | 71,2 / 62,6 % | 2 / 2 | 16,2 / 20,8 |
| hasta 5 plazas | adicionales Lucid Flex 150K | abrir con 1500 por plaza | 65.542 / 48.234 | 8.702 / 1.133 | 0,6 / 4,4 % | 1,1 / 6,4 % | 71,2 / 62,6 % | 5 / 5 | 29,3 / 36,3 |
| hasta 2 plazas | adicionales Lucid Flex 150K | abrir con 2000 por plaza | 24.239 / 18.948 | 6.407 / 1.916 | 0,4 / 2,6 % | 0,6 / 3,7 % | 71,2 / 62,6 % | 2 / 2 | 14,7 / 18,9 |
| hasta 3 plazas | adicionales Lucid Flex 25K | abrir con 1500 por plaza | 19.012 / 14.189 | 6.832 / 2.251 | 0,4 / 2,2 % | 0,6 / 3,1 % | 71,2 / 62,6 % | 3 / 3 | 21,1 / 25,8 |
| hasta 5 plazas | adicionales Lucid Flex 25K | abrir con 1500 por plaza | 25.891 / 16.636 | 6.478 / 2.127 | 0,4 / 2,2 % | 0,6 / 3,1 % | 71,2 / 62,6 % | 5 / 5 | 29,8 / 34,6 |
| hasta 2 plazas | adicionales Lucid Flex 25K | abrir con 1500 por plaza | 14.442 / 11.023 | 6.189 / 2.572 | 0,4 / 2,2 % | 0,6 / 3,1 % | 71,2 / 62,6 % | 2 / 2 | 15,5 / 19,8 |
| hasta 3 plazas | adicionales Lucid Flex 150K | abrir con 2000 por plaza | 35.911 / 25.548 | 5.403 / 1.815 | 0,4 / 2,8 % | 0,7 / 4,1 % | 71,2 / 62,6 % | 3 / 3 | 19,0 / 23,8 |
| hasta 2 plazas | adicionales Lucid Flex 25K | abrir con 2000 por plaza | 13.661 / 10.454 | 5.359 / 2.412 | 0,4 / 2,2 % | 0,6 / 2,9 % | 71,2 / 62,6 % | 2 / 2 | 15,0 / 18,8 |
| hasta 3 plazas | adicionales Lucid Flex 25K | abrir con 2000 por plaza | 17.402 / 11.521 | 5.274 / 2.412 | 0,4 / 2,2 % | 0,6 / 2,9 % | 71,2 / 62,6 % | 3 / 3 | 19,3 / 23,0 |
| hasta 5 plazas | adicionales Lucid Flex 25K | abrir con 2000 por plaza | 21.000 / 11.449 | 5.187 / 2.412 | 0,4 / 2,2 % | 0,6 / 2,9 % | 71,2 / 62,6 % | 5 / 5 | 25,8 / 28,9 |
| hasta 5 plazas | adicionales Lucid Flex 150K | abrir con 2000 por plaza | 55.782 / 31.385 | 4.882 / 1.592 | 0,4 / 3,0 % | 0,8 / 4,5 % | 71,2 / 62,6 % | 5 / 5 | 26,4 / 31,9 |
| base: una plaza (experimento 12) | 8.767 / 7.149 | 4.763 / 2.724 | 0,4 / 2,2 % | 0,6 / 2,9 % | 71,2 / 62,6 % | 1 / 1 | 9,2 / 12,2 |

## Todas las políticas: edge cero

| Política | Neto 12 m (mediana) | Neto 12 m (p10) | Sin caja | Año en pérdida | Cobro ≤ 44 d | Plazas vivas al final | Evals por año |
|---|---|---|---|---|---|---|---|
| hasta 5 plazas | adicionales Lucid Flex 25K | abrir con 500 por plaza | -979 / -979 | -979 / -979 | 86,5 / 92,0 % | 89,4 / 92,9 % | 18,4 / 20,2 % | 0 / 0 | 26,1 / 24,8 |
| hasta 3 plazas | adicionales Lucid Flex 150K | abrir con 1000 por plaza | -979 / -979 | -979 / -979 | 82,1 / 90,5 % | 90,4 / 95,0 % | 18,4 / 20,2 % | 0 / 0 | 17,7 / 17,5 |
| hasta 2 plazas | adicionales Lucid Flex 150K | abrir con 1000 por plaza | -979 / -979 | -979 / -979 | 79,0 / 88,0 % | 87,4 / 92,3 % | 18,4 / 20,2 % | 0 / 0 | 17,1 / 17,0 |
| hasta 3 plazas | adicionales Lucid Flex 25K | abrir con 500 por plaza | -979 / -979 | -979 / -979 | 80,0 / 87,2 % | 83,9 / 89,5 % | 18,4 / 20,2 % | 0 / 0 | 22,4 / 22,3 |
| hasta 5 plazas | adicionales Lucid Flex 150K | abrir con 1000 por plaza | -979 / -979 | -979 / -979 | 83,6 / 92,0 % | 92,4 / 96,8 % | 18,4 / 20,2 % | 0 / 0 | 18,5 / 18,0 |
| hasta 2 plazas | adicionales Lucid Flex 150K | abrir con 1500 por plaza | -979 / -979 | -979 / -979 | 71,6 / 81,1 % | 81,2 / 87,9 % | 18,4 / 20,2 % | 0 / 0 | 17,0 / 17,3 |
| hasta 5 plazas | adicionales Lucid Flex 25K | abrir con 250 por plaza | -979 / -979 | -979 / -979 | 90,6 / 93,2 % | 91,3 / 94,1 % | 18,0 / 17,1 % | 0 / 0 | 22,0 / 22,2 |
| hasta 3 plazas | adicionales Lucid Flex 150K | abrir con 1500 por plaza | -979 / -979 | -979 / -979 | 72,8 / 82,0 % | 82,4 / 89,3 % | 18,4 / 20,2 % | 0 / 0 | 17,6 / 17,7 |
| hasta 5 plazas | adicionales Lucid Flex 25K | abrir con 1000 por plaza | -979 / -979 | -979 / -979 | 71,3 / 83,2 % | 80,4 / 89,1 % | 18,4 / 20,2 % | 0 / 0 | 23,5 / 23,3 |
| hasta 3 plazas | adicionales Lucid Flex 25K | abrir con 250 por plaza | -979 / -979 | -979 / -979 | 87,1 / 90,1 % | 88,2 / 90,7 % | 18,0 / 17,1 % | 0 / 0 | 18,6 / 19,0 |
| hasta 2 plazas | adicionales Lucid Flex 25K | abrir con 250 por plaza | -979 / -979 | -979 / -979 | 80,4 / 85,1 % | 82,5 / 86,3 % | 18,6 / 20,2 % | 0 / 0 | 17,9 / 18,2 |
| hasta 3 plazas | adicionales Lucid Flex 25K | abrir con 1000 por plaza | -979 / -979 | -979 / -979 | 69,8 / 80,8 % | 78,6 / 87,1 % | 18,4 / 20,2 % | 0 / 0 | 21,4 / 21,4 |
| hasta 2 plazas | adicionales Lucid Flex 25K | abrir con 500 por plaza | -979 / -979 | -979 / -979 | 75,2 / 82,1 % | 79,2 / 84,6 % | 18,4 / 20,2 % | 0 / 0 | 19,6 / 19,9 |
| hasta 2 plazas | adicionales Lucid Flex 25K | abrir con 1000 por plaza | -979 / -979 | -979 / -979 | 68,2 / 77,2 % | 75,4 / 83,8 % | 18,4 / 20,2 % | 0 / 0 | 19,1 / 19,5 |
| hasta 5 plazas | adicionales Lucid Flex 150K | abrir con 1500 por plaza | -979 / -979 | -979 / -979 | 73,6 / 82,7 % | 83,3 / 90,1 % | 18,4 / 20,2 % | 0 / 0 | 18,3 / 18,2 |
| hasta 2 plazas | adicionales Lucid Flex 150K | abrir con 2000 por plaza | -979 / -979 | -979 / -979 | 66,5 / 76,8 % | 74,9 / 83,3 % | 18,4 / 20,2 % | 0 / 0 | 16,5 / 17,0 |
| hasta 3 plazas | adicionales Lucid Flex 25K | abrir con 1500 por plaza | -979 / -979 | -979 / -979 | 64,4 / 75,1 % | 73,0 / 81,7 % | 18,4 / 20,2 % | 0 / 0 | 18,9 / 19,6 |
| hasta 5 plazas | adicionales Lucid Flex 25K | abrir con 1500 por plaza | -979 / -979 | -979 / -979 | 64,4 / 75,4 % | 73,1 / 81,9 % | 18,4 / 20,2 % | 0 / 0 | 19,6 / 20,3 |
| hasta 2 plazas | adicionales Lucid Flex 25K | abrir con 1500 por plaza | -979 / -979 | -979 / -979 | 64,2 / 73,8 % | 72,3 / 80,1 % | 18,4 / 20,2 % | 0 / 0 | 17,9 / 18,5 |
| hasta 3 plazas | adicionales Lucid Flex 150K | abrir con 2000 por plaza | -979 / -979 | -979 / -979 | 67,3 / 77,0 % | 75,8 / 83,6 % | 18,4 / 20,2 % | 0 / 0 | 16,8 / 17,3 |
| hasta 2 plazas | adicionales Lucid Flex 25K | abrir con 2000 por plaza | -979 / -979 | -979 / -979 | 63,3 / 72,3 % | 70,6 / 78,5 % | 18,4 / 20,2 % | 0 / 0 | 16,7 / 17,6 |
| hasta 3 plazas | adicionales Lucid Flex 25K | abrir con 2000 por plaza | -979 / -979 | -979 / -979 | 63,3 / 72,3 % | 70,6 / 78,6 % | 18,4 / 20,2 % | 0 / 0 | 17,0 / 17,9 |
| hasta 5 plazas | adicionales Lucid Flex 25K | abrir con 2000 por plaza | -979 / -979 | -979 / -979 | 63,3 / 72,3 % | 70,6 / 78,6 % | 18,4 / 20,2 % | 0 / 0 | 17,3 / 18,2 |
| hasta 5 plazas | adicionales Lucid Flex 150K | abrir con 2000 por plaza | -979 / -979 | -979 / -979 | 67,7 / 77,4 % | 76,2 / 83,9 % | 18,4 / 20,2 % | 0 / 0 | 17,2 / 17,6 |
| base: una plaza (experimento 12) | -979 / -979 | -979 / -979 | 63,2 / 72,1 % | 69,9 / 77,0 % | 18,4 / 20,2 % | 0 / 0 | 15,1 / 15,7 |

Ordenadas por la métrica primaria en T1. "Sin caja" = no queda ninguna plaza viva y la caja no alcanza para una eval de $89.

## Elegida contra la base, los tres casos

| Caso | Política | Neto 12 m (mediana) | Neto 12 m (p10) | Neto 12 m (p90) | Sin caja | Año en pérdida | Cobro ≤ 44 d | Día del 1.er cobro |
|---|---|---|---|---|---|---|---|---|
| Edge completo | elegida | 35.697 / 25.936 | 16.062 / 3.217 | 53.331 / 45.828 | 1,2 / 7,1 % | 1,4 / 7,9 % | 71,2 / 62,6 % | 31 / 35 |
| Edge completo | base | 8.767 / 7.149 | 4.763 / 2.724 | 12.585 / 11.297 | 0,4 / 2,2 % | 0,6 / 2,9 % | 71,2 / 62,6 % | 31 / 35 |
| Edge −35 % | elegida | 14.902 / 6.800 | -969 / -979 | 33.845 / 29.794 | 19,3 / 35,9 % | 22,3 / 40,1 % | 45,9 / 44,7 % | 45 / 44 |
| Edge −35 % | base | 4.750 / 3.796 | 60 / -979 | 8.823 / 8.121 | 6,8 / 15,7 % | 9,6 / 20,5 % | 45,9 / 44,7 % | 45 / 44 |
| Edge cero | elegida | -979 / -979 | -979 / -979 | 509 / -921 | 86,5 / 92,0 % | 89,4 / 92,9 % | 18,4 / 20,2 % | 56 / 48 |
| Edge cero | base | -979 / -979 | -979 / -979 | 2.966 / 2.394 | 63,2 / 72,1 % | 69,9 / 77,0 % | 18,4 / 20,2 % | 56 / 48 |

## Detalle de implementación no escrito en el plan

- Si no queda ninguna plaza viva y la caja alcanza para la eval base, la plaza base vuelve a arrancar al día siguiente. Con una sola plaza no ocurre nunca.
- Las plazas adicionales se abren de a una por día. Con `K` chico y $1.000 arrancan dos o tres plazas en días seguidos.

## Límites

- Simulación, no resultados reales. La estrategia se diseñó conociendo 2020-26: T2 no es fuera de muestra para el edge, solo para esta elección.
- Varias cuentas sobre el mismo camino ganan y pierden juntas: la escalera multiplica el resultado, no lo diversifica. Con edge cero la pérdida máxima es la caja.
- No modela el tope de 10 micros de la 25K fondeada, el VPS, costos mensuales de plataforma ni un cambio de reglas de la firma.
- Confirmar con Lucid que permite varias cuentas con la misma estrategia automática (límite conocido: 5 fondeadas y 10 cuentas por hogar).
