# Experimento 13: router de contexto con un modelo congelado — 2026-12-12

Regla pre-registrada: `docs/PLAN_2026-12-12_exp13_14.md` (commit `b03b4d1`). Script: `research/mine/exp13_router.py`. Set de campaña `ultra_d4` sobre futuros reales de NQ: 2.609 operaciones puntuables en T1 (2020-10 a 2022-12, entrena) y 4.797 en T2 (2023-01 a 2026-10, prueba; 4.523 puntuables, LON siempre se toma). Resultado por operación en USD por contrato MNQ por los lotes del módulo.

## Veredicto

**Descartado: el router no pasa la regla.**

| Criterio (en T2, modelo congelado) | Resultado | |
|---|---|---|
| 1. Las salteadas rinden menos que las tomadas, p < 0,05 | tomadas $18,65 por operación, salteadas $28,91; p = 0,627 | **no cumple** |
| 2. Sube el Sharpe diario y el total no baja más de 5 % | Sharpe 3,56 → 2,99; total $99.448 → $73.428 (−26,2 %) | **no cumple** |
| 3. En las dos mitades las salteadas rinden menos | 2023-24: salteadas $22,55 / tomadas $9,65; 2025-26: $38,15 / $28,28 | **no cumple** |
| 4. Lo mismo en el set de paridad MNQ (20240111-20260925) | salteadas $34,17 / tomadas $27,44 | **no cumple** |

## Qué tan bien ordena el modelo

| | AUC | AUC dentro de cada módulo |
|---|---|---|
| T1, fuera de pliegue | 0,482 | 0,543 |
| T2, modelo congelado | 0,448 | 0,486 |
| MNQ, modelo congelado | 0,454 | 0,501 |

0,50 = no ordena nada. El AUC global incluye lo que el puntaje arrastra del módulo; el de adentro de cada módulo es lo que agrega el contexto.

## Política en T2

| | Operaciones | Winrate | PF | Total | Por día | Sharpe | Mayor caída |
|---|---|---|---|---|---|---|---|
| Tomar todo | 4.797 | 64,3 % | 1,44 | $99.448 | $105,7 | 3,56 | −$4.514 |
| Saltear el 20 % peor según el modelo | 3.897 | 63,1 % | 1,40 | $73.428 | $78,0 | 2,99 | −$3.861 |

Salteadas: 900 operaciones, winrate 69,8 %, total $26.020. En T1 fuera de pliegue las salteadas daban $16,79 por operación y las tomadas $24,64.

## Informativo (no decide)

- **Regresión logística L2 (C = 0,05):** AUC dentro de módulo 0,493; salteadas $17,51 / tomadas $21,50; Sharpe 3,56 → 3,29.
- **Duplicar el 20 % superior:** las duplicadas dan $25,60 por operación contra $19,72 del resto; Sharpe 3,56 → 3,28, mayor caída −$4.514 → −$5.384.
- **Control con las variables mezcladas** (100 reentrenamientos): cambio de Sharpe observado −0,57 contra mediana −0,35 y percentil 95 −0,11 del control (p = 0,94); diferencia tomadas − salteadas −$10,26 contra p95 $3,57 (p = 0,86).
- **Walk-forward por año** (reentrena con todo lo anterior):

| Año | Entrena con | AUC dentro de módulo | Salteadas $/op | Tomadas $/op | Sharpe todo → política | Total todo → política |
|---|---|---|---|---|---|---|
| 2023 | 2.609 | 0,438 | 19,59 | 6,27 | 2,04 → 1,38 | $11.739 → $6.704 |
| 2024 | 3.815 | 0,474 | 20,59 | 14,36 | 3,32 → 2,88 | $20.225 → $14.006 |
| 2025 | 5.016 | 0,472 | 43,90 | 23,89 | 4,51 → 3,60 | $32.777 → $23.164 |
| 2026 | 6.212 | 0,481 | 45,38 | 30,10 | 4,34 → 3,73 | $34.707 → $26.312 |

- **Variables que más pesan en T1** (caída de AUC al mezclarlas; dentro de la muestra de entrenamiento): pd (0,051), pdret (0,039), m_MOM11 (0,037), ret5 (0,035), m_REV06 (0,019), atr (0,018), act60 (0,018), m60 (0,016).

## Por módulo en T2

| Módulo | Operaciones | Salteadas | Salteadas $/op | Tomadas $/op |
|---|---|---|---|---|
| MOM11 | 724 | 126 | 8,9 | 5,6 |
| VOLB | 679 | 71 | 7,6 | 30,1 |
| ON07 | 387 | 34 | 8,0 | 4,7 |
| VW13 | 331 | 102 | 11,8 | 1,5 |
| MOM13 | 303 | 67 | 26,2 | 11,3 |
| REV06 | 296 | 51 | 4,8 | −1,3 |
| MSEQ | 241 | 87 | 57,4 | 21,4 |
| ORB60 | 191 | 95 | 55,6 | 63,7 |
| MOM1030 | 161 | 38 | 89,7 | 4,0 |
| ORB90 | 155 | 51 | 3,6 | 67,4 |
| LATE15 | 148 | 25 | −13,1 | 18,6 |
| ORFAIL | 141 | 8 | −30,2 | 16,0 |
| NF05 | 127 | 3 | 164,0 | 24,8 |
| LF0430 | 123 | 20 | 22,5 | 9,2 |
| LF06 | 101 | 43 | 21,5 | 4,5 |
| CRT11 | 87 | 6 | −39,0 | 133,0 |
| SO04 | 86 | 13 | 21,3 | 15,2 |
| ICT | 80 | 11 | 20,5 | −0,0 |
| CAM3 | 48 | 0 | — | 6,1 |
| RV11 | 40 | 7 | −18,5 | 35,2 |
| CPI09 | 39 | 35 | 174,8 | 7,5 |
| MSEQS | 35 | 7 | −75,6 | 91,0 |

## Límites

- T2 es un solo camino histórico y la estrategia se diseñó conociendo 2020-26.
- El set MNQ del criterio 4 se solapa con T2: no es una prueba independiente.
- Un solo modelo y un solo umbral, fijados antes de ver T2. No se probaron otros después.
