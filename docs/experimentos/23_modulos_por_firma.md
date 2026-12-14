# Experimento 23: módulos distintos por firma a 1× en el plan de campaña — 2026-12-13

Regla pre-registrada: `docs/PLAN_2026-12-13_exp23.md`. Scripts: `research/mine/exp23_paths.py` (caminos por conjunto de módulos) y `research/mine/exp23_firmas.py` → `research/mine/exp23_firmas.json`. Motor: `objective.py` y `prop_wf.py` sin tocar. Plan: 5 Lucid Flex 150K + 3 MFFU Rapid EOD 50K, arranques cada 5 días, tamaños de hoy. Conjuntos: **U** = los 23 módulos; **C** = CAM3, ICT, LON, ON07, ORFAIL, RV11, SO04; **Q** = U menos C. Cada celda es T1 / T2 (arranques 2020-22 / 2023-26). Es una simulación: no promete ingresos.

**Controles:** R0 (mezcla de este script = `prop_wf_mix.pkl`): diferencia 0, pasa. R1 (U reconstruido = `acct2027_paths.pkl`): pasa. R2 (A0 = `objective_baseline.json`, 12 celdas): diferencia 0, pasa. R3 (Q y C disjuntos): pasa. S (`objective.selftest`): 0 diferencias.

## Veredicto

Elegido en T1: **A1** (Lucid U, MFFU Q). **Sin cambio.** Falla: condición 1, condición 2, condición 4, condición 5, condición 6.

| Condición (T2) | Detalle | Cumple |
|---|---|---|
| 1. M2 contiguo mejora ≥ 3,0 puntos (completo / −35 %) | 0,4 / -0,7 | no |
| 2. M2 bootstrap mejora ≥ 1,0 y ≥ 60 % de caminos no peores | -0,5 / 0,0 · 85,6 / 88,5 % (estrictamente mejores: 5,5 / 11,6 %) | no |
| 3. Restricciones en T2 (ingreso −35 % ≥ 95 %, p10 ≥ 1.600, edge cero) | a sí · b sí · c sí | sí |
| 4. Mecanismo: correlación de la caja mensual Lucid–MFFU baja ≥ 0,20 | A0 0,57 → 0,52 | no |
| 5. Reglas de diciembre: mejora de M2 contiguo ≥ 1,5 | -0,1 / -0,6 | no |
| 6. +4 ticks por lado: mejora de M2 contiguo ≥ 1,5 (completo) | -0,1 | no |

## Lectura

El brazo elegido en T1 (A1: Lucid con los 23 módulos y MFFU sin los siete de C) casi no cambia el plan. Q conserva el 79 % de las operaciones de U, la correlación mensual Lucid–MFFU baja de 0,57 a 0,52 (hacía falta bajar 0,20) y el M2 contiguo en T2 mejora 0,4 puntos con edge completo y empeora 0,7 con −35 %. El 85,6 % y el 88,5 % de caminos «no peores» de la condición 2 son casi todos empates: los estrictamente mejores son 5,5 % y 11,6 %.

A2 y A3 no prueban el mecanismo. Con el conjunto C las MFFU casi no operan: C rinde unos $12,6 por día y contrato, contra $96 de Q. En la historia contigua de 2020-22 aprueban 28 de 84 evals, no pierden ninguna, no cobran nada y en 56 la eval sigue abierta al final; entre los días 20 y 252 su caja es cero en todos los caminos, por eso la correlación sale «—». En el bootstrap la caja de MFFU es cero en 751 de 1.000 caminos de T1, y la correlación de −0,05 es la mediana de los 247 restantes. Con −35 % la mediana del plan cae a 71 % (A2) y 76 % (A3) de A0: fallan la restricción (a) y no se leen en T2.

Lectura: A1 baja poco la correlación y no baja las rachas. A2 y A3 la «rompen» porque las MFFU dejan de producir, no porque dos firmas productivas se separen. Este experimento no mide si dos conjuntos con edge parecido y poco correlacionados bajarían las rachas: C es lo que UltraQ dejó afuera por débil y con los módulos de hoy no hay un segundo conjunto con edge parecido. Quedan descartados estos tres repartos; otros no se midieron. La revisión probó además, sin pre-registro, el reparto inverso (Lucid Q, MFFU U): también falla en T2 (M2 contiguo 23,6 contra 22,4 % con edge completo y 35,5 contra 27,5 % con −35 %).

La diferencia declarada en el plan (Q filtrado en vez de recalculado por NinjaTrader) se midió en la revisión: con Q recalculado (271 operaciones solo en el recálculo, 17 solo en Q y 35 con otro lote) A1 da +0,4 / −0,7 en la condición 1, −0,5 / −0,1 en la 2, 0,05 en la 4, −0,2 / −1,2 en la 5 y +0,1 en la 6. El veredicto no cambia.

## Revisión adversarial

Revisión adversarial hecha por un agente con scripts propios (archivada en `docs/experimentos/revisiones/exp23_2026-12-13/`). Recalculó las 48 celdas (4 brazos × 3 edges × 2 períodos × bootstrap y contiguo) con un motor propio armado con las primitivas del 02: diferencia 0. Verificó el cableado de las cuentas (un A1 invertido a propósito da otras cifras), el oro sumado y restado una vez, el emparejamiento de los caminos y la restricción (a) con tres bases de recorte distintas (en todas A2 y A3 quedan entre 64 y 76 %). Hallazgo medio: la lectura de A2 y A3 (corregida arriba). Hallazgos bajos: (1) el plan dice 89 y 137 arranques contiguos; el código usa la ventana de 277 días del plan y da 84 y 132, igual que el experimento 02 (89 y 137 son los de una cuenta de 252 días); (2) el control S corrió `selftest(50)`; la revisión lo repitió con 200 (2.400 cuentas): 0 diferencias; (3) las tablas no decían sobre cuántos caminos sale la correlación: ahora lo dicen.

## Elección en T1 (bootstrap)

| Brazo | Lucid | MFFU | M2 promedio (completo y −35 %) | Restricciones a · b · c |
|---|---|---|---|---|
| A0 | U | U | 13,4 % | — |
| A1 | U | Q | 13,5 % | sí · sí · sí |
| A2 | Q | C | 16,3 % | no · sí · sí |
| A3 | U | C | 15,7 % | no · sí · sí |

## Tres casos del plan: Bootstrap (1.000 caminos)

| Brazo | Edge | Mediana $/mes | p10 $/mes | M2 % | P(año en pérdida) % | Evals perdidas/mes | Correlación Lucid–MFFU |
|---|---|---|---|---|---|---|---|
| A0 | completo | 16.173 / 14.689 | 9.243 / 7.041 | 4,5 / 8,5 | 0,0 / 0,6 | 1,89 / 3,28 | 0,56 / 0,57 |
| A0 | −35 % | 8.824 / 8.418 | 2.464 / 1.801 | 22,3 / 22,6 | 3,9 / 4,2 | 4,00 / 5,72 | 0,54 / 0,52 |
| A0 | cero | -789 / -566 | -3.712 / -4.182 | 63,4 / 63,1 | 56,4 / 55,3 | 12,42 / 14,25 | 0,58 (999 de 1000) / 0,51 |
| A1 | completo | 15.697 / 14.073 | 8.983 / 6.687 | 4,7 / 9,0 | 0,0 / 0,5 | 1,90 / 3,34 | 0,51 / 0,52 |
| A1 | −35 % | 8.582 / 8.247 | 2.281 / 1.910 | 22,3 / 22,6 | 3,8 / 4,4 | 3,97 / 5,76 | 0,49 (998 de 1000) / 0,47 |
| A1 | cero | -739 / -566 | -3.646 / -4.146 | 63,6 / 63,0 | 56,4 / 54,7 | 12,19 / 14,18 | 0,50 (999 de 1000) / 0,47 (999 de 1000) |
| A2 | completo | 11.106 / 9.904 | 6.697 / 4.423 | 6,6 / 13,8 | 0,0 / 0,9 | 1,64 / 3,20 | -0,04 (247 de 1000) / -0,13 (205 de 1000) |
| A2 | −35 % | 6.259 / 5.514 | 1.741 / 644 | 25,9 / 29,4 | 4,6 / 6,8 | 3,58 / 5,48 | -0,11 (380 de 1000) / -0,08 (325 de 1000) |
| A2 | cero | -731 / -1.122 | -3.089 / -3.698 | 67,3 / 67,8 | 58,9 / 61,9 | 10,00 / 12,14 | 0,04 (707 de 1000) / 0,06 (680 de 1000) |
| A3 | completo | 12.011 / 11.103 | 7.306 / 5.526 | 6,5 / 10,5 | 0,0 / 0,4 | 1,85 / 3,11 | -0,00 (247 de 1000) / -0,07 (205 de 1000) |
| A3 | −35 % | 6.731 / 6.889 | 2.132 / 1.799 | 24,8 / 24,1 | 3,6 / 4,1 | 3,77 / 5,32 | 0,03 (380 de 1000) / 0,09 (325 de 1000) |
| A3 | cero | -473 / -315 | -3.250 / -3.771 | 63,2 / 62,5 | 55,1 / 53,0 | 10,65 / 12,44 | 0,12 (707 de 1000) / 0,15 (680 de 1000) |

La correlación es la mediana sobre los caminos en que las dos firmas mueven caja entre los días 20 y 252; entre paréntesis, cuántos caminos son cuando no son todos. «—»: en ningún camino la caja de MFFU se mueve.

## Tres casos del plan: Historia contigua (arranques reales cada 5 días)

| Brazo | Edge | Mediana $/mes | p10 $/mes | M2 % | P(año en pérdida) % | Evals perdidas/mes | Correlación Lucid–MFFU |
|---|---|---|---|---|---|---|---|
| A0 | completo | 12.685 / 18.522 | 6.925 / 2.101 | 12,5 / 22,4 | 0,0 / 5,3 | 2,62 / 3,48 | 0,57 / 0,59 |
| A0 | −35 % | 6.163 / 11.285 | 894 / -1.502 | 30,8 / 27,5 | 0,0 / 14,4 | 5,03 / 7,20 | 0,59 / 0,63 |
| A0 | cero | -3.583 / 512 | -4.212 / -5.078 | 79,3 / 73,2 | 59,5 / 49,2 | 13,68 / 16,01 | 0,60 / 0,67 |
| A1 | completo | 12.337 / 17.922 | 6.994 / 2.050 | 11,2 / 22,0 | 0,0 / 5,3 | 2,55 / 3,59 | 0,38 / 0,58 |
| A1 | −35 % | 6.078 / 11.113 | 940 / -1.467 | 30,7 / 28,2 | 0,0 / 14,4 | 5,03 / 7,12 | 0,48 / 0,61 |
| A1 | cero | -3.481 / 450 | -4.118 / -5.029 | 79,3 / 73,2 | 59,5 / 49,2 | 13,37 / 15,89 | 0,58 / 0,45 |
| A2 | completo | 10.481 / 11.422 | 6.549 / 879 | 7,1 / 25,2 | 0,0 / 7,6 | 1,72 / 3,66 | — (0 de 84) / -0,55 (22 de 132) |
| A2 | −35 % | 4.078 / 5.906 | -1.152 / -1.881 | 49,9 / 41,3 | 15,5 / 17,4 | 3,97 / 5,09 | -0,15 (75 de 84) / -0,49 (24 de 132) |
| A2 | cero | -2.811 / 90 | -3.361 / -4.059 | 81,3 / 67,4 | 59,5 / 50,0 | 11,53 / 10,57 | -0,22 / 0,11 (106 de 132) |
| A3 | completo | 10.284 / 12.798 | 6.270 / 2.305 | 15,5 / 24,5 | 0,0 / 4,5 | 2,54 / 3,26 | — (0 de 84) / -0,40 (22 de 132) |
| A3 | −35 % | 5.839 / 7.277 | 1.081 / -1.220 | 30,9 / 29,4 | 0,0 / 14,4 | 4,74 / 6,60 | 0,04 (75 de 84) / -0,13 (24 de 132) |
| A3 | cero | -3.171 / 237 | -3.698 / -4.470 | 79,3 / 73,2 | 59,5 / 48,5 | 11,80 / 14,04 | 0,05 / 0,22 (106 de 132) |

## Reglas de diciembre (condición 5, historia contigua)

| Brazo | Edge | Mediana $/mes | p10 $/mes | M2 % |
|---|---|---|---|---|
| A0 | completo | 12.121 / 16.179 | 6.458 / 1.696 | 15,9 / 20,0 |
| A0 | −35 % | 3.779 / 9.946 | -2.867 / -3.106 | 47,4 / 29,8 |
| A0 | cero | -5.943 / -1.475 | -6.947 / -8.597 | 81,7 / 76,1 |
| A1 | completo | 11.718 / 15.613 | 6.303 / 1.645 | 13,4 / 20,1 |
| A1 | −35 % | 3.791 / 9.816 | -2.825 / -3.104 | 49,2 / 30,4 |
| A1 | cero | -5.858 / -1.436 | -6.852 / -8.543 | 82,0 / 76,1 |

## +4 ticks por lado (condición 6, historia contigua)

| Brazo | Edge | Mediana $/mes | p10 $/mes | M2 % |
|---|---|---|---|---|
| A0 | completo | 8.072 / 11.479 | 2.700 / -1.024 | 27,6 / 31,0 |
| A0 | −35 % | 2.921 / 7.010 | -1.953 / -2.722 | 52,2 / 39,4 |
| A0 | cero | -3.436 / -847 | -4.114 / -5.054 | 77,1 / 74,6 |
| A1 | completo | 8.395 / 11.518 | 2.739 / -985 | 27,4 / 31,0 |
| A1 | −35 % | 3.117 / 7.124 | -1.831 / -2.711 | 52,1 / 40,1 |
| A1 | cero | -3.364 / -1.058 | -4.028 / -5.029 | 77,1 / 74,6 |

## Cómo repetirlo

```bash
cd research/mine
python3 exp23_paths.py         # caminos de U, Q y C (caché en research/tmp/scratch_exp23) + controles R1 y R3
python3 exp23_firmas.py        # JSON + este informe
python3 exp23_firmas.py --md   # rearma el informe desde el JSON
```

Corrida de campaña: 83 s.
