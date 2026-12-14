# Experimento 22: cuentas escalonadas en el plan de Lucid 150K — 2026-12-13

Regla pre-registrada: `docs/PLAN_2026-12-13_exp22.md`. Script: `research/mine/exp22_tramos.py` → `research/mine/exp22_tramos.json`. Motor: `objective.py` y `prop_wf.py` sin tocar; mismas operaciones y mismos caminos que el experimento 02. Plan: 5 Lucid Flex 150K + 3 MFFU Rapid EOD 50K, arranques cada 5 días. Cada celda es T1 / T2 (arranques 2020-22 / 2023-26). Es una simulación: no promete ingresos.

**Controles:** R (la base de este script contra `objective_baseline.json`, 12 celdas, 36 métricas): diferencia máxima 0, pasa. S (`objective.selftest`): 0 diferencias, pasa.

## Veredicto

Elegida en T1: **F2** (contratos [2, 2, 3, 4, 4], retiro [6000, 6000, 6000, 6000, 6000]). **Sin cambio.** Falla: condición 1, condición 3, condición 5, condición 6.

| Condición (T2) | Detalle | Cumple |
|---|---|---|
| 1. M2 contiguo mejora ≥ 3,0 puntos (completo / −35 %) | 0,5 / -0,3 | no |
| 2. M2 bootstrap mejora ≥ 1,0 y ≥ 60 % de caminos no peores | 1,3 / 1,2 · 84,8 / 70,5 % | sí |
| 3. Restricciones en T2 (ingreso −35 % ≥ 95 %, p10 ≥ 1.600, edge cero) | a sí · b sí · c no | no |
| 4. Mecanismo: pares de Lucid que compran el mismo día | base 95,6 % → 88,4 % | sí |
| 5. Orden inverso de cuentas: mejora de M2 contiguo > 0 | 0,7 / -0,5 | no |
| 6. Reglas de diciembre: mejora de M2 contiguo ≥ 1,5 | 2,4 / -1,4 | no |

## Lectura

Escalonar los contratos sí hace lo que buscaba en el remuestreo: los pares de Lucid que compran el mismo día bajan (95,6 % → 88,4 % en T2) y el M2 bootstrap mejora alrededor de un punto. Pero en la historia contigua, que es lo que de verdad pasó, el M2 casi no se mueve (22,4 % → 21,9 % con el edge completo; 27,5 % → 27,8 % con −35 %), y con edge cero se pierde más en T2 (mediana -566 → -839 $/mes en el bootstrap). Con −35 % la mejora contigua es negativa en las tres lecturas (principal, orden inverso y reglas de diciembre). Lectura (no medida aparte): las rachas negativas del plan vienen de semanas malas que golpean a todas las cuentas a la vez, y repartir el tamaño entre cuentas no las separa. Se queda la base.

## Elección en T1 (bootstrap)

| Variante | Contratos | Retiro | M2 promedio (completo y −35 %) | Restricciones a · b · c |
|---|---|---|---|---|
| Base | [3, 3, 3, 3, 3] | [6000, 6000, 6000, 6000, 6000] | 13,4 % | — |
| F1 | [2, 3, 3, 3, 4] | [6000, 6000, 6000, 6000, 6000] | 11,8 % | sí · sí · sí |
| F2 | [2, 2, 3, 4, 4] | [6000, 6000, 6000, 6000, 6000] | 10,9 % | sí · sí · sí |
| X1 | [3, 3, 3, 3, 3] | [4600, 5000, 6000, 7000, 8000] | 11,8 % | sí · sí · sí |
| F1+X1 | [2, 3, 3, 3, 4] | [4600, 5000, 6000, 7000, 8000] | 11,8 % | sí · sí · sí |
| F2+X1 | [2, 2, 3, 4, 4] | [4600, 5000, 6000, 7000, 8000] | 11,6 % | sí · sí · sí |

## Tres casos del plan: Bootstrap (1.000 caminos)

| Variante | Edge | Mediana $/mes | p10 $/mes | M2 % | P(año en pérdida) % | Evals perdidas/mes | Pares que compran el mismo día % |
|---|---|---|---|---|---|---|---|
| Base | completo | 16.173 / 14.689 | 9.243 / 7.041 | 4,5 / 8,5 | 0,0 / 0,6 | 1,89 / 3,28 | 86,8 / 95,6 |
| Base | −35 % | 8.824 / 8.418 | 2.464 / 1.801 | 22,3 / 22,6 | 3,9 / 4,2 | 4,00 / 5,72 | 97,0 / 99,1 |
| Base | cero | -789 / -566 | -3.712 / -4.182 | 63,4 / 63,1 | 56,4 / 55,3 | 12,42 / 14,25 | 99,9 / 100,0 |
| F1 | completo | 16.029 / 14.519 | 8.983 / 6.877 | 3,8 / 7,5 | 0,0 / 0,7 | 1,91 / 3,23 | 75,6 / 90,7 |
| F1 | −35 % | 8.666 / 8.258 | 2.472 / 1.903 | 19,8 / 21,6 | 3,5 / 4,7 | 3,95 / 5,66 | 92,5 / 97,5 |
| F1 | cero | -749 / -700 | -3.570 / -4.037 | 63,3 / 64,5 | 56,8 / 55,9 | 12,21 / 14,05 | 99,9 / 100,0 |
| F2 | completo | 15.727 / 14.182 | 8.837 / 6.745 | 3,5 / 7,2 | 0,0 / 0,6 | 1,92 / 3,18 | 69,6 / 88,4 |
| F2 | −35 % | 8.568 / 8.042 | 2.425 / 1.797 | 18,3 / 21,4 | 3,6 / 5,1 | 3,89 / 5,62 | 90,4 / 96,8 |
| F2 | cero | -735 / -839 | -3.522 / -3.955 | 63,7 / 66,2 | 56,3 / 57,4 | 11,99 / 13,84 | 99,7 / 100,0 |
| X1 | completo | 16.004 / 14.611 | 9.124 / 7.101 | 3,7 / 7,6 | 0,0 / 0,6 | 1,90 / 3,26 | 82,3 / 93,5 |
| X1 | −35 % | 8.732 / 8.310 | 2.337 / 1.768 | 20,0 / 21,7 | 3,7 / 4,1 | 3,99 / 5,71 | 95,9 / 98,3 |
| X1 | cero | -778 / -679 | -3.677 / -4.148 | 64,1 / 64,3 | 57,1 / 55,3 | 12,38 / 14,26 | 99,9 / 100,0 |
| F1+X1 | completo | 15.792 / 14.389 | 8.996 / 6.856 | 3,8 / 7,6 | 0,0 / 0,6 | 1,91 / 3,24 | 78,5 / 91,8 |
| F1+X1 | −35 % | 8.761 / 8.267 | 2.334 / 1.825 | 19,9 / 21,7 | 3,8 / 4,6 | 3,94 / 5,69 | 94,0 / 98,0 |
| F1+X1 | cero | -754 / -709 | -3.614 / -4.076 | 63,7 / 64,7 | 56,9 / 55,8 | 12,25 / 14,11 | 99,9 / 100,0 |
| F2+X1 | completo | 15.577 / 14.089 | 8.901 / 6.756 | 3,8 / 7,8 | 0,0 / 0,8 | 1,91 / 3,22 | 74,9 / 90,9 |
| F2+X1 | −35 % | 8.565 / 8.034 | 2.352 / 1.779 | 19,4 / 21,9 | 3,5 / 4,5 | 3,90 / 5,65 | 92,8 / 97,7 |
| F2+X1 | cero | -771 / -748 | -3.565 / -4.011 | 63,1 / 65,6 | 56,5 / 57,5 | 12,10 / 13,92 | 99,8 / 100,0 |

## Tres casos del plan: Historia contigua (arranques reales cada 5 días)

| Variante | Edge | Mediana $/mes | p10 $/mes | M2 % | P(año en pérdida) % | Evals perdidas/mes | Pares que compran el mismo día % |
|---|---|---|---|---|---|---|---|
| Base | completo | 12.685 / 18.522 | 6.925 / 2.101 | 12,5 / 22,4 | 0,0 / 5,3 | 2,62 / 3,48 | 100,0 / 92,1 |
| Base | −35 % | 6.163 / 11.285 | 894 / -1.502 | 30,8 / 27,5 | 0,0 / 14,4 | 5,03 / 7,20 | 100,0 / 100,0 |
| Base | cero | -3.583 / 512 | -4.212 / -5.078 | 79,3 / 73,2 | 59,5 / 49,2 | 13,68 / 16,01 | 100,0 / 100,0 |
| F1 | completo | 12.266 / 17.773 | 7.136 / 1.688 | 11,4 / 22,0 | 0,0 / 5,3 | 2,50 / 3,47 | 93,6 / 90,5 |
| F1 | −35 % | 5.700 / 10.915 | 644 / -1.679 | 30,9 / 27,4 | 6,0 / 15,2 | 5,04 / 6,84 | 98,8 / 98,0 |
| F1 | cero | -3.583 / 630 | -4.213 / -5.026 | 79,3 / 72,9 | 59,5 / 47,7 | 13,57 / 15,12 | 100,0 / 100,0 |
| F2 | completo | 11.971 / 17.019 | 7.128 / 1.184 | 8,8 / 21,9 | 0,0 / 6,1 | 2,38 / 3,47 | 87,3 / 91,6 |
| F2 | −35 % | 5.708 / 10.582 | 457 / -1.810 | 30,7 / 27,8 | 7,1 / 15,9 | 5,04 / 6,49 | 98,8 / 97,8 |
| F2 | cero | -3.538 / 626 | -4.223 / -4.972 | 79,1 / 73,0 | 60,7 / 47,0 | 13,46 / 14,24 | 100,0 / 100,0 |
| X1 | completo | 12.378 / 17.517 | 6.838 / 1.626 | 9,2 / 21,9 | 0,0 / 6,1 | 2,64 / 3,52 | 94,0 / 91,5 |
| X1 | −35 % | 5.870 / 10.963 | 854 / -1.612 | 30,3 / 27,9 | 0,0 / 15,9 | 5,04 / 6,84 | 99,4 / 97,1 |
| X1 | cero | -3.290 / 660 | -4.190 / -5.078 | 79,3 / 73,1 | 60,7 / 48,5 | 13,86 / 16,03 | 100,0 / 100,0 |
| F1+X1 | completo | 12.180 / 17.032 | 6.741 / 1.730 | 10,4 / 22,4 | 0,0 / 6,1 | 2,32 / 3,59 | 87,7 / 93,3 |
| F1+X1 | −35 % | 5.568 / 11.329 | 674 / -1.298 | 30,6 / 28,3 | 3,6 / 15,9 | 5,29 / 6,90 | 99,3 / 98,4 |
| F1+X1 | cero | -3.407 / 582 | -4.177 / -5.026 | 79,3 / 72,6 | 60,7 / 48,5 | 13,75 / 15,21 | 100,0 / 100,0 |
| F2+X1 | completo | 12.187 / 16.653 | 6.575 / 1.790 | 10,3 / 21,6 | 0,0 / 4,5 | 2,09 / 3,67 | 84,2 / 96,1 |
| F2+X1 | −35 % | 5.370 / 11.231 | 636 / -1.541 | 31,1 / 28,5 | 4,8 / 15,9 | 5,42 / 6,83 | 99,4 / 97,9 |
| F2+X1 | cero | -3.451 / 508 | -4.223 / -4.972 | 79,3 / 72,6 | 59,5 / 48,5 | 13,60 / 14,25 | 100,0 / 100,0 |

## Reglas de diciembre (condición 6, historia contigua)

Consistencia 40 %, 3 días mínimos, corte del día 3.240, $379 por eval; igual en la base y en la elegida.

| Variante | Edge | Mediana $/mes | p10 $/mes | M2 % |
|---|---|---|---|---|
| Base | completo | 12.121 / 16.179 | 6.458 / 1.696 | 15,9 / 20,0 |
| Base | −35 % | 3.779 / 9.946 | -2.867 / -3.106 | 47,4 / 29,8 |
| Base | cero | -5.943 / -1.475 | -6.947 / -8.597 | 81,7 / 76,1 |
| F2 | completo | 11.150 / 15.657 | 5.511 / 743 | 11,8 / 17,5 |
| F2 | −35 % | 4.308 / 9.295 | -2.041 / -3.075 | 38,2 / 31,2 |
| F2 | cero | -5.848 / -1.791 | -6.950 / -8.586 | 82,2 / 79,6 |

## Cómo repetirlo

```bash
cd research/mine
python3 exp22_tramos.py        # JSON + este informe
python3 exp22_tramos.py --md   # rearma el informe desde el JSON
```

Corrida completa: 95 s.
