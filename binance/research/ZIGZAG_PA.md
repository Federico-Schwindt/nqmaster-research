# Anexo I: script "ZigZag PA Strategy V4.1" de TradingView sobre SOLUSDT

Generado por `python3 -m helix.research.zigzag_pa`. Protocolo: `research/PROTOCOLO.md`, anexo I (escrito y commiteado antes de calcular). Nocional fijo igual al capital en cada operación; comisión taker 0,05 % + 2 pb de slippage por lado y funding real, salvo donde dice "sin costos". IS 2020-09-14 → 2023-12-31, OOS 2024-01-01 → 2026-11-30. Retornos y caídas en % del nocional, sumados sin interés compuesto: una cifra peor que −100 % quiere decir que la cuenta se habría vaciado antes.

## Veredicto

**0 de 6 candidatas pasan.** No hay bot que construir con este script.

| Candidata | 1 IS Sharpe ≥ 1 | 2 OOS Sharpe ≥ 0,5 y > 0 | 3 costos × 2 | 4 demora | 5 2 de 3 TF | Pasa |
|---|---|---|---|---|---|---|
| REAL|1m | no | no | no | no | no | **no** |
| REAL|5m | no | no | no | no | no | **no** |
| REAL|15m | no | no | no | no | no | **no** |
| CHART|1m | no | no | no | no | no | **no** |
| CHART|5m | no | no | no | no | no | **no** |
| CHART|15m | no | no | no | no | no | **no** |

## Resultados

| Variante | Gráfico | Período | Ops | Ops/día | Winrate | Bruto pb | Neto pb | PF | Sharpe | Ret. anual | Caída máx. | Acierta color de la hora |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| TV | 1m | IS | 3196 | 2,65 | 91,6 % | 116,50 | 102,50 | 49,33 | 17,54 | 993,1 % | 11,4 % | 99,9 % |
| TV | 1m | OOS | 2879 | 2,70 | 92,1 % | 74,15 | 60,16 | 46,42 | 21,00 | 593,6 % | 1,0 % | 99,8 % |
| TV | 1m | IS sin costos | 3196 | 2,65 | 95,7 % | 116,50 | 116,50 | 93,39 | 19,27 | 1.128,8 % | 5,4 % | 99,9 % |
| TV | 1m | OOS sin costos | 2879 | 2,70 | 96,9 % | 74,15 | 74,15 | 128,59 | 23,76 | 731,6 % | 0,1 % | 99,8 % |
| TV | 5m | IS | 2656 | 2,21 | 89,7 % | 117,97 | 103,97 | 28,84 | 15,52 | 837,1 % | 5,6 % | 99,8 % |
| TV | 5m | OOS | 2479 | 2,33 | 89,1 % | 75,31 | 61,31 | 27,81 | 18,98 | 520,9 % | 0,5 % | 99,9 % |
| TV | 5m | IS sin costos | 2656 | 2,21 | 94,1 % | 117,97 | 117,97 | 46,18 | 17,01 | 949,9 % | 5,5 % | 99,8 % |
| TV | 5m | OOS sin costos | 2479 | 2,33 | 94,5 % | 75,31 | 75,31 | 64,48 | 21,54 | 639,8 % | 0,3 % | 99,9 % |
| TV | 15m | IS | 1952 | 1,62 | 82,9 % | 113,03 | 99,02 | 11,87 | 12,68 | 586,0 % | 6,3 % | 98,2 % |
| TV | 15m | OOS | 1789 | 1,68 | 81,0 % | 69,17 | 55,19 | 11,35 | 13,77 | 338,4 % | 3,2 % | 99,0 % |
| TV | 15m | IS sin costos | 1952 | 1,62 | 87,6 % | 113,03 | 113,03 | 17,04 | 14,03 | 668,9 % | 6,2 % | 98,2 % |
| TV | 15m | OOS sin costos | 1789 | 1,68 | 87,7 % | 69,17 | 69,17 | 22,78 | 16,14 | 424,1 % | 2,9 % | 99,0 % |
| REAL | 1m | IS | 4840 | 4,02 | 28,9 % | -0,13 | -14,15 | 0,56 | -4,78 | -207,6 % | 692,7 % | 15,9 % |
| REAL | 1m | OOS | 4373 | 4,11 | 23,0 % | -0,48 | -14,47 | 0,40 | -7,54 | -216,9 % | 633,0 % | 14,2 % |
| REAL | 5m | IS | 2469 | 2,05 | 39,5 % | -0,22 | -14,26 | 0,68 | -3,19 | -106,7 % | 356,6 % | 23,7 % |
| REAL | 5m | OOS | 2294 | 2,15 | 32,4 % | -1,26 | -15,25 | 0,50 | -6,07 | -119,9 % | 351,3 % | 22,5 % |
| REAL | 15m | IS | 1744 | 1,45 | 41,6 % | -4,03 | -18,05 | 0,65 | -3,10 | -95,5 % | 327,4 % | 28,3 % |
| REAL | 15m | OOS | 1641 | 1,54 | 36,1 % | -2,45 | -16,43 | 0,52 | -5,29 | -92,4 % | 270,8 % | 26,6 % |
| CHART | 1m | IS | 35588 | 29,56 | 16,4 % | 0,01 | -13,99 | 0,18 | -49,81 | -1.509,8 % | 4.980,4 % | 40,9 % |
| CHART | 1m | OOS | 33270 | 31,24 | 10,6 % | -0,01 | -14,01 | 0,08 | -75,30 | -1.597,9 % | 4.662,4 % | 41,2 % |
| CHART | 5m | IS | 6637 | 5,51 | 28,1 % | -0,22 | -14,22 | 0,44 | -12,17 | -286,2 % | 950,2 % | 27,3 % |
| CHART | 5m | OOS | 5903 | 5,54 | 24,0 % | -0,17 | -14,17 | 0,29 | -17,38 | -286,6 % | 836,4 % | 26,6 % |
| CHART | 15m | IS | 1922 | 1,60 | 35,1 % | 0,38 | -13,69 | 0,64 | -3,54 | -79,8 % | 268,2 % | 38,5 % |
| CHART | 15m | OOS | 1726 | 1,62 | 30,0 % | -1,55 | -15,55 | 0,44 | -6,84 | -92,0 % | 268,9 % | 37,7 % |

Robustez de las candidatas (OOS):

| Candidata | Sharpe OOS | Sharpe con costos × 2 | Ret. anual con costos × 2 | Sharpe con demora de una vela |
|---|---|---|---|---|
| REAL|1m | -7,54 | -10,08 | -426,8 % | -7,66 |
| REAL|5m | -6,07 | -10,09 | -230,0 % | -6,40 |
| REAL|15m | -5,29 | -9,15 | -171,2 % | -4,82 |
| CHART|1m | -75,30 | -90,82 | -3.194,2 % | -74,74 |
| CHART|5m | -17,38 | -29,41 | -569,9 % | -18,90 |
| CHART|15m | -6,84 | -12,01 | -174,8 % | -6,95 |

Tres casos, retorno anual OOS sobre el nocional (edge completo / bruto × 0,65 / edge cero = solo costos):

- REAL|1m: -216,9 % / -214,4 % / -209,8 %
- REAL|5m: -119,9 % / -116,4 % / -110,0 %
- REAL|15m: -92,4 % / -87,6 % / -78,7 %
- CHART|1m: -1.597,9 % / -1.597,4 % / -1.596,4 %
- CHART|5m: -286,6 % / -285,4 % / -283,2 %
- CHART|15m: -92,0 % / -88,8 % / -82,8 %

## Lo que mostraría TradingView

Variante `TV` sin costos, con 10.000 SOL fijos por operación como el script, en dólares por año (capital declarado: $100.000):

- 1m: 2020: $77.996, 2021: $11.539.305, 2022: $5.769.420, 2023: $2.599.630, 2024: $13.684.120, 2025: $13.317.600, 2026: $4.406.000
- 5m: 2020: $63.818, 2021: $10.007.107, 2022: $5.000.540, 2023: $2.110.850, 2024: $11.891.700, 2025: $11.680.900, 2026: $3.829.300
- 15m: 2020: $45.404, 2021: $6.860.485, 2022: $3.431.460, 2023: $1.371.790, 2024: $8.063.000, 2025: $7.682.100, 2026: $2.475.000

## Controles

R1, sin futuro (señales con los datos cortados en 5 fechas al azar contra la serie completa; tiene que dar limpio en `REAL` y `CHART` y fallar en `TV`):

- TV|1m: usa datos del futuro (diferencias pivotes/posición por corte: 0/0, 0/0, 0/0, 0/0, 1/49)
- TV|5m: usa datos del futuro (diferencias pivotes/posición por corte: 0/0, 0/0, 0/0, 0/0, 1/7)
- TV|15m: limpio (diferencias pivotes/posición por corte: 0/0, 0/0, 0/0, 0/0, 0/0)
- REAL|1m: limpio (diferencias pivotes/posición por corte: 0/0, 0/0, 0/0, 0/0, 0/0)
- REAL|5m: limpio (diferencias pivotes/posición por corte: 0/0, 0/0, 0/0, 0/0, 0/0)
- REAL|15m: limpio (diferencias pivotes/posición por corte: 0/0, 0/0, 0/0, 0/0, 0/0)
- CHART|1m: limpio (diferencias pivotes/posición por corte: 0/0, 0/0, 0/0, 0/0, 0/0)
- CHART|5m: limpio (diferencias pivotes/posición por corte: 0/0, 0/0, 0/0, 0/0, 0/0)
- CHART|15m: limpio (diferencias pivotes/posición por corte: 0/0, 0/0, 0/0, 0/0, 0/0)

R1 ronda 2 (agregada después de ver que con 5 cortes `TV|15m` salió limpio; no cambia el veredicto): 200 cortes al azar en 15m.

- TV|15m: 35 de 200 cortes con diferencias (usa datos del futuro)
- REAL|15m: 0 de 200 cortes con diferencias (limpio)
- CHART|15m: 0 de 200 cortes con diferencias (limpio)

R2 está en la columna "Acierta color de la hora": la fracción de operaciones que van en el sentido del color con que cierra la hora en que se entra.

