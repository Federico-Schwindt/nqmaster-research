# HELIX · resultados del protocolo pre-registrado

Generado por `python3 -m helix.research.report` a partir de `research/results.json`. No se edita a mano: si cambia un número, cambia acá.
Reglas, grilla y criterios: `research/PROTOCOLO.md` (escrito y commiteado **antes** de que existiera el motor).

## En una pantalla

- Datos: 930 perpetuos USDⓈ-M de Binance (incluye los delistados), velas de 1 h y funding, 2020-01-01 → 2026-12-01.
- Se corrieron las **64 configuraciones** registradas, una sola vez. Pasan el corte IS (Sharpe ≥ 1,0): **19**. Pasan además el corte OOS (Sharpe ≥ 0,5): **7**.
- De las 13 configuraciones direccionales que se veían bien en IS, **1** siguió funcionando fuera de muestra. Ese es el dato más importante de este documento: en cripto, verse bien en el pasado vale poco.
- Aceptadas por la regla: `B|k14|mom|N20`, `C2|thr0|k7`. El resto se rechaza y no opera.

## Veredicto por familia

| Familia | Elegida en IS | Sharpe IS | Sharpe OOS | CAGR OOS | maxDD OOS | OOS costos ×2 | Veredicto |
|---|---|---|---|---|---|---|---|
| A · tendencia (TSMOM) | `A\|mezcla\|LO\|N20` | 1,18 | 0,07 | -0,6 % | -25,3 % | -4,3 % | rechazada |
| B · corte transversal | `B\|k14\|mom\|N20` | 1,22 | 0,76 | +13,0 % | -20,8 % | +1,5 % | **ACEPTADA** |
| C1 · funding direccional | `C1\|k3\|N40` | 1,16 | -0,22 | -6,0 % | -31,4 % | -23,8 % | rechazada |
| C2 · cash-and-carry | `C2\|thr0\|k7` | 8,51 | 9,30 | +4,7 % | -1,2 % | +3,7 % | **ACEPTADA** |
| D · ML (ranking) | `D\|h3\|N40` | 0,78 | 0,54 | +8,9 % | -24,2 % | +1,2 % | rechazada |

Controles de cada elegida (✔ pasa, ✘ no pasa):

| Control | A | B | C1 | C2 | D |
|---|---|---|---|---|---|
| Sharpe IS ≥ 1,0 con meseta | ✔ | ✔ | ✔ | ✔ | ✘ |
| Sharpe OOS ≥ 0,5 y retorno > 0 | ✘ | ✔ | ✘ | ✔ | ✔ |
| OOS con costos ×2 > 0 | ✘ | ✔ | ✘ | ✔ | ✔ |
| OOS con 1 h de demora ≥ 70 % | ✔ | ✔ | ✘ | ✔ | ✔ |
| mediana OOS de las vecinas > 0 | ✔ | ✔ | ✔ | ✔ | ✔ |

## A · tendencia (TSMOM): `A|mezcla|LO|N20` — rechazada

| | IS 2020-23 | OOS 2024-26 |
|---|---|---|
| Sharpe | 1,18 | 0,07 |
| CAGR | +24,6 % | -0,6 % |
| Volatilidad | 20,3 % | 19,8 % |
| Máx. drawdown | -33,1 % | -25,3 % |
| Peor mes | -9,6 % | -10,7 % |
| Meses positivos | 56,2 % | 48,6 % |
| Bruto por año | +28,6 % | +2,7 % |
| Funding por año | -1,4 % | +2,5 % |
| Costos por año | -3,1 % | -3,8 % |
| Rotación (veces el capital por año) | 40 | 48 |
| Apalancamiento medio / máximo | 0,23 / 0,54 | 0,26 / 0,51 |
| Con costos ×2: CAGR | +20,8 % | -4,3 % |
| Con 1 h de demora: Sharpe | 1,14 | 0,14 |

Meseta: Sharpe IS medio de las vecinas 1,01 (elegida 1,18). Vecinas en OOS: `A|rapida|LO|N20` 0,21, `A|media|LO|N20` 0,47, `A|lenta|LO|N20` 0,10, `A|mezcla|LS|N20` 0,57, `A|mezcla|LO|N10` 0,31, `A|mezcla|LO|N40` -0,35.

| Año | Neto | Sharpe | Máx. DD | Bruto | Funding | Costos |
|---|---|---|---|---|---|---|
| 2020 | +53,1 % | 2,32 | -10,6 % | +51,0 % | -3,8 % | -2,7 % |
| 2021 | +55,8 % | 2,10 | -13,9 % | +56,8 % | -7,8 % | -2,2 % |
| 2022 | -26,9 % | -1,59 | -30,6 % | -26,9 % | +0,6 % | -3,3 % |
| 2023 | +38,5 % | 1,66 | -21,4 % | +33,6 % | +5,5 % | -4,3 % |
| 2024 | +2,3 % | 0,21 | -25,3 % | +11,1 % | -3,1 % | -3,7 % |
| 2025 | -4,9 % | -0,18 | -19,5 % | -2,0 % | +2,0 % | -3,3 % |
| 2026 | +1,1 % | 0,16 | -16,2 % | -1,3 % | +8,5 % | -4,1 % |

## B · corte transversal: `B|k14|mom|N20` — ACEPTADA

| | IS 2020-23 | OOS 2024-26 |
|---|---|---|
| Sharpe | 1,22 | 0,76 |
| CAGR | +25,0 % | +13,0 % |
| Volatilidad | 20,0 % | 18,4 % |
| Máx. drawdown | -21,4 % | -20,8 % |
| Peor mes | -7,0 % | -12,9 % |
| Meses positivos | 64,6 % | 60,0 % |
| Bruto por año | +32,4 % | +24,0 % |
| Funding por año | +2,2 % | +0,7 % |
| Costos por año | -10,2 % | -10,7 % |
| Rotación (veces el capital por año) | 129 | 131 |
| Apalancamiento medio / máximo | 0,80 / 2,00 | 0,80 / 1,52 |
| Con costos ×2: CAGR | +12,9 % | +1,5 % |
| Con 1 h de demora: Sharpe | 1,07 | 0,71 |

Meseta: Sharpe IS medio de las vecinas 0,93 (elegida 1,22). Vecinas en OOS: `B|k7|mom|N20` -0,05, `B|k14|mom|N40` 0,24, `B|k30|mom|N20` 0,46.

| Año | Neto | Sharpe | Máx. DD | Bruto | Funding | Costos |
|---|---|---|---|---|---|---|
| 2020 | +59,6 % | 2,46 | -8,2 % | +55,7 % | +3,0 % | -10,0 % |
| 2021 | +17,7 % | 0,93 | -16,5 % | +25,1 % | +0,7 % | -7,5 % |
| 2022 | +13,9 % | 0,72 | -20,1 % | +29,1 % | -3,3 % | -10,5 % |
| 2023 | +14,2 % | 0,79 | -21,4 % | +19,9 % | +8,3 % | -13,0 % |
| 2024 | +0,7 % | 0,13 | -19,8 % | +11,3 % | +1,6 % | -10,6 % |
| 2025 | +14,8 % | 0,87 | -20,8 % | +24,3 % | +0,8 % | -9,7 % |
| 2026 | +23,6 % | 1,30 | -13,1 % | +34,2 % | -0,3 % | -11,0 % |

Tres casos (regla del repo; el caso −35 % recorta el retorno bruto, el caso cero deja solo costos y funding):

| Caso | CAGR IS | CAGR OOS | Máx. DD OOS | Sharpe OOS |
|---|---|---|---|---|
| Edge completo | +25,0 % | +13,0 % | -20,8 % | 0,76 |
| Edge −35 % | +12,1 % | +4,7 % | -15,3 % | 0,44 |
| Edge cero | -9,7 % | -10,2 % | -26,9 % | — |

Incertidumbre del OOS (bootstrap por bloques de 20 días, 5.000 remuestreos): Sharpe p5/p25/p50/p75/p95 = -0,19 / 0,38 / 0,76 / 1,13 / 1,70; CAGR = -5,1 % / +5,5 % / +13,1 % / +20,8 % / +33,6 %. Probabilidad de Sharpe ≤ 0: 9,5 %.

## C1 · funding direccional: `C1|k3|N40` — rechazada

| | IS 2020-23 | OOS 2024-26 |
|---|---|---|
| Sharpe | 1,16 | -0,22 |
| CAGR | +23,0 % | -6,0 % |
| Volatilidad | 19,6 % | 19,7 % |
| Máx. drawdown | -39,2 % | -31,4 % |
| Peor mes | -11,4 % | -12,3 % |
| Meses positivos | 62,5 % | 42,9 % |
| Bruto por año | +20,4 % | -1,1 % |
| Funding por año | +20,3 % | +17,8 % |
| Costos por año | -18,0 % | -21,0 % |
| Rotación (veces el capital por año) | 189 | 207 |
| Apalancamiento medio / máximo | 1,29 / 2,00 | 1,20 / 2,00 |
| Con costos ×2: CAGR | +2,7 % | -23,8 % |
| Con 1 h de demora: Sharpe | 1,10 | -0,33 |

Meseta: Sharpe IS medio de las vecinas 1,04 (elegida 1,16). Vecinas en OOS: `C1|k3|N20` 0,46, `C1|k7|N40` 0,42.

| Año | Neto | Sharpe | Máx. DD | Bruto | Funding | Costos |
|---|---|---|---|---|---|---|
| 2020 | +72,4 % | 2,96 | -8,0 % | +50,5 % | +21,9 % | -16,0 % |
| 2021 | +83,8 % | 3,47 | -7,6 % | +59,5 % | +17,0 % | -14,0 % |
| 2022 | -12,2 % | -0,56 | -27,2 % | -12,8 % | +20,2 % | -18,5 % |
| 2023 | -17,6 % | -0,80 | -27,8 % | -15,5 % | +22,0 % | -23,5 % |
| 2024 | +6,6 % | 0,42 | -20,3 % | +17,0 % | +10,2 % | -18,8 % |
| 2025 | +2,9 % | 0,25 | -28,0 % | +11,0 % | +15,4 % | -21,7 % |
| 2026 | -24,0 % | -1,39 | -31,4 % | -31,3 % | +26,3 % | -20,5 % |

## C2 · cash-and-carry: `C2|thr0|k7` — ACEPTADA

| | IS 2020-23 | OOS 2024-26 |
|---|---|---|
| Sharpe | 8,51 | 9,30 |
| CAGR | +12,8 % | +4,7 % |
| Volatilidad | 1,4 % | 0,5 % |
| Máx. drawdown | -1,4 % | -1,2 % |
| Peor mes | -0,6 % | -0,5 % |
| Meses positivos | 81,2 % | 85,7 % |
| Bruto por año | -0,2 % | +0,0 % |
| Funding por año | +13,5 % | +5,5 % |
| Costos por año | -1,3 % | -0,9 % |
| Rotación (veces el capital por año) | 8 | 5 |
| Apalancamiento medio / máximo | 1,43 / 1,60 | 1,42 / 1,60 |
| Con costos ×2: CAGR | +11,3 % | +3,7 % |
| Con 1 h de demora: Sharpe | 7,30 | 9,06 |

Meseta: Sharpe IS medio de las vecinas 7,51 (elegida 8,51). Vecinas en OOS: `C2|thr0|k3` 6,00, `C2|thr5|k7` 3,63.

| Año | Neto | Sharpe | Máx. DD | Bruto | Funding | Costos |
|---|---|---|---|---|---|---|
| 2020 | +17,6 % | 9,44 | -1,4 % | -0,5 % | +17,8 % | -1,1 % |
| 2021 | +29,2 % | 13,61 | -0,9 % | -0,0 % | +26,9 % | -1,3 % |
| 2022 | +0,5 % | 1,00 | -0,8 % | +0,0 % | +2,8 % | -2,3 % |
| 2023 | +5,9 % | 12,85 | -0,3 % | -0,1 % | +6,4 % | -0,5 % |
| 2024 | +9,7 % | 15,11 | -0,5 % | +0,0 % | +9,8 % | -0,5 % |
| 2025 | +3,5 % | 11,04 | -0,2 % | -0,0 % | +4,0 % | -0,5 % |
| 2026 | +0,7 % | 1,99 | -1,2 % | +0,0 % | +2,3 % | -1,6 % |

Tres casos (regla del repo; el caso −35 % recorta el retorno bruto, el caso cero deja solo costos y funding):

| Caso | CAGR IS | CAGR OOS | Máx. DD OOS | Sharpe OOS |
|---|---|---|---|---|
| Edge completo | +12,8 % | +4,7 % | -1,2 % | 9,30 |
| Edge −35 % | +7,6 % | +2,7 % | -1,3 % | 7,03 |
| Edge cero | -1,3 % | -0,9 % | -2,7 % | — |

Incertidumbre del OOS (bootstrap por bloques de 20 días, 5.000 remuestreos): Sharpe p5/p25/p50/p75/p95 = 6,39 / 8,18 / 9,40 / 10,61 / 12,30; CAGR = +3,0 % / +3,9 % / +4,6 % / +5,4 % / +6,7 %. Probabilidad de Sharpe ≤ 0: 0,0 %.

## D · ML (ranking): `D|h3|N40` — rechazada

| | IS 2020-23 | OOS 2024-26 |
|---|---|---|
| Sharpe | 0,78 | 0,54 |
| CAGR | +11,7 % | +8,9 % |
| Volatilidad | 15,6 % | 19,5 % |
| Máx. drawdown | -22,9 % | -24,2 % |
| Peor mes | -19,7 % | -8,8 % |
| Meses positivos | 47,9 % | 57,1 % |
| Bruto por año | +21,2 % | +27,4 % |
| Funding por año | -3,1 % | -9,6 % |
| Costos por año | -5,9 % | -7,3 % |
| Rotación (veces el capital por año) | 61 | 72 |
| Apalancamiento medio / máximo | 0,65 / 1,60 | 0,80 / 1,63 |
| Con costos ×2: CAGR | +5,2 % | +1,2 % |
| Con 1 h de demora: Sharpe | 0,73 | 0,47 |

Meseta: Sharpe IS medio de las vecinas 0,68 (elegida 0,78). Vecinas en OOS: `D|h1|N40` 0,69, `D|h3|N20` 0,61.
La manga recién opera desde 2021-03-01 (necesita historia para entrenar); Sharpe IS desde ahí: 0,93.

| Año | Neto | Sharpe | Máx. DD | Bruto | Funding | Costos |
|---|---|---|---|---|---|---|
| 2021 | +27,3 % | 1,50 | -8,4 % | +32,9 % | +0,6 % | -7,9 % |
| 2022 | +52,4 % | 2,46 | -7,3 % | +57,2 % | -5,1 % | -8,4 % |
| 2023 | -19,9 % | -1,06 | -21,7 % | -5,2 % | -7,7 % | -7,4 % |
| 2024 | +26,1 % | 1,38 | -16,8 % | +32,1 % | -0,0 % | -7,3 % |
| 2025 | +19,8 % | 1,02 | -12,2 % | +37,0 % | -8,9 % | -8,1 % |
| 2026 | -15,1 % | -0,75 | -19,4 % | +10,7 % | -19,0 % | -6,0 % |

Tres casos (regla del repo; el caso −35 % recorta el retorno bruto, el caso cero deja solo costos y funding):

| Caso | CAGR IS | CAGR OOS | Máx. DD OOS | Sharpe OOS |
|---|---|---|---|---|
| Edge completo | +11,7 % | +8,9 % | -24,2 % | 0,54 |
| Edge −35 % | +5,5 % | +3,5 % | -17,2 % | 0,33 |
| Edge cero | -5,8 % | -7,1 % | -19,3 % | — |

Incertidumbre del OOS (bootstrap por bloques de 20 días, 5.000 remuestreos): Sharpe p5/p25/p50/p75/p95 = -0,33 / 0,15 / 0,54 / 0,91 / 1,45; CAGR = -8,2 % / +1,0 % / +8,9 % / +16,9 % / +29,1 %. Probabilidad de Sharpe ≤ 0: 16,9 %.

## Robustez a la hora de rebalanceo

El protocolo fija las 00:00 UTC. Se reporta qué pasa a otras horas; **no** se cambia la hora por haber visto esta tabla.

| Hora UTC | `A\|mezcla\|LO\|N20` IS / OOS | `B\|k14\|mom\|N20` IS / OOS | `C1\|k3\|N40` IS / OOS |
|---|---|---|---|
| 00:00 | 1,18 / 0,07 | 1,22 / 0,76 | 1,16 / -0,22 |
| 04:00 | 1,35 / 0,41 | 1,12 / 1,24 | 1,00 / -0,36 |
| 08:00 | 1,36 / 0,37 | 1,40 / 1,65 | 1,03 / -0,12 |
| 12:00 | 1,36 / 0,32 | 1,62 / 1,34 | 0,80 / -0,22 |
| 16:00 | 1,44 / 0,25 | 1,64 / 1,47 | 1,13 / 0,15 |
| 20:00 | 1,39 / 0,04 | 1,60 / 0,79 | 0,92 / -0,16 |

## Banda de no-operación (ronda 2, declarada)

No estaba en la grilla: se miró **después** de ver los resultados, así que no cuenta como validación. La configuración aceptada es con banda 0. El sistema en vivo trae 1 % por defecto (valor fijado antes de correr el protocolo) porque baja la rotación sin cambiar la señal; se puede poner en 0 desde el panel.

`B|k14|mom|N20`

| Banda | Sharpe IS | Sharpe OOS | CAGR OOS | Rotación OOS | Costos OOS |
|---|---|---|---|---|---|
| 0,00 % | 1,22 | 0,76 | +13,0 % | 131× | -10,7 % |
| 0,25 % | 1,22 | 0,76 | +13,1 % | 129× | -10,6 % |
| 0,50 % | 1,22 | 0,75 | +12,9 % | 127× | -10,4 % |
| 1,00 % | 1,25 | 0,86 | +14,9 % | 118× | -9,7 % |
| 2,00 % | 1,49 | 0,95 | +16,7 % | 99× | -8,1 % |

## Stop de catástrofe por posición (anexo G, registrado antes de calcular)

Motivo: el peor día de `B|k14|mom|N20` fue un corto de 2 % del capital en una moneda que subió 350 % en un día (2026-11-13, movimiento real con volumen). La pérdida de un corto no tiene techo. Regla: si una posición va `X` en contra desde el último rebalanceo, se cierra y no se reabre hasta el siguiente. En el backtest sale al cierre de la primera vela de 1 h que tocó el nivel, con 4 × el slippage normal.

| X | Sharpe IS | CAGR IS | Peor día IS | Stops IS | Sharpe OOS | CAGR OOS | maxDD OOS | Peor día OOS | Stops OOS |
|---|---|---|---|---|---|---|---|---|---|
| sin stop | 1,22 | +25,0 % | -4,4 % | 0 | 0,76 | +13,0 % | -20,8 % | -7,4 % | 0 |
| 30 % | 1,24 | +25,9 % | -4,3 % | 144 | 0,83 | +14,0 % | -20,3 % | -5,0 % | 137 |
| 50 % | 1,21 | +25,0 % | -5,1 % | 24 | 0,89 | +15,2 % | -21,0 % | -5,3 % | 43 |
| 100 % ◀ elegido en IS | 1,25 | +25,9 % | -4,3 % | 4 | 0,92 | +16,0 % | -20,8 % | -5,3 % | 3 |

Veredicto por la regla registrada: **aceptado** (Sharpe IS y OOS no bajan más de 0,05 y el peor día OOS mejora). Con X = 100 % actuó 7 veces en 7 años (7 cortos, 0 largos).
Cómo leerlo: la mejora del Sharpe OOS sale casi toda de un solo evento, y la idea nació de mirar ese evento, así que **no** cuenta como edge. Las cifras de la manga que usa el plan siguen siendo las de la tabla sin stop. El stop queda prendido en vivo porque acota una pérdida que no tiene techo y en 7 años no costó nada.

## Qué esperar en vivo y cuánto tarda en saberse

Remuestreo por bloques de los días OOS de `B\|k14\|mom\|N20` (5.000 caminos por plazo). "Edge cero" es el mismo sistema con la misma volatilidad pero sin ganancia media: solo paga costos.

| Plazo | Edge completo: p5 / mediana / p95 | Termina en pérdida | Caída ≥ 20 % | Caída ≥ 25 % | Edge cero: p5 / mediana / p95 | Un sistema sin edge iguala la mediana |
|---|---|---|---|---|---|---|
| 30 días | -8,3 % / +1,1 % / +10,1 % | 41 % | 0 % | 0 % | -10,1 % / -0,9 % / +7,9 % | 35 % |
| 90 días | -11,7 % / +3,4 % / +19,3 % | 36 % | 1 % | 0 % | -16,9 % / -2,7 % / +12,3 % | 25 % |
| 180 días | -14,6 % / +6,4 % / +29,0 % | 31 % | 8 % | 2 % | -24,3 % / -5,7 % / +14,3 % | 16 % |
| 365 días | -16,6 % / +13,5 % / +50,9 % | 25 % | 23 % | 9 % | -34,8 % / -11,3 % / +18,0 % | 8 % |
| 730 días | -16,0 % / +27,3 % / +93,9 % | 16 % | 45 % | 22 % | -48,8 % / -22,3 % / +18,4 % | 3 % |

Cómo leerlo: con el edge intacto, un año de cada 4 termina en pérdida y en 9 % de los años el interruptor por caída de 25 % saltaría igual. Con este Sharpe hacen falta unos 7 años de operación para que el resultado en vivo, por sí solo, distinga el edge de la suerte (t = 2). Por eso el seguimiento en vivo no intenta "confirmar" el edge en pocos meses: mide lo que sí se puede medir rápido, que es si la ejecución real cuesta lo que supone el backtest.

## ¿Puede ser suerte?

Sin edge bruto, con estos costos el Sharpe esperado sería -0,58 y el error estándar sobre 2,9 años 0,59. La probabilidad de que una manga sin edge pase el corte OOS por azar es 3,2 %; de que pase al menos una de las 4 familias direccionales, 12,2 %. Es bajo pero no es cero: por eso el plan arranca en papel y con poco capital.

## Cash-and-carry: por qué pasa la regla y no se automatiza

- Lo que paga depende del funding, y el funding cayó: mirá la tabla por año de C2. Hoy rinde parecido a una letra del Tesoro, con riesgo de contraparte del exchange.
- El motor valida la pata corta con el 80 % del capital comprado en spot y 20 % de margen en el perpetuo. Peor suba intradía con la posición abierta: BTCUSDT +25,4 % el 2020-03-13; ETHUSDT +202,0 % el 2020-03-13. Una suba de 25 % liquida un corto con ese margen. El dato de ETH es una mecha de una sola vela en los datos oficiales (último precio, no precio de marca), pero el de BTC es real.
- Con 50 % en spot y 50 % de margen el riesgo de liquidación desaparece en la historia y el rendimiento baja a ~62 % del que muestra la tabla.
- Necesita operar spot y mover margen entre billeteras. HELIX v0.1 no tiene permisos de transferencia a propósito, así que esta manga queda documentada y no se opera sola.

## ML: qué aprendió y por qué no entra

| Modelo | Ajustes | IC IS | IC OOS | t del IC OOS |
|---|---|---|---|---|
| `h1\|N20\|real` | 71 | 0,1063 | 0,1131 | 11,0 |
| `h1\|N20\|null` | 71 | 0,0069 | -0,0006 | -0,1 |
| `h3\|N20\|real` | 71 | 0,1196 | 0,1341 | 13,1 |
| `h3\|N20\|null` | 71 | -0,0147 | 0,0015 | 0,2 |
| `h1\|N40\|real` | 71 | 0,1146 | 0,1172 | 14,5 |
| `h1\|N40\|null` | 71 | 0,0014 | 0,0029 | 0,6 |
| `h3\|N40\|real` | 71 | 0,1121 | 0,1392 | 17,5 |
| `h3\|N40\|null` | 71 | -0,0026 | 0,0001 | 0,0 |

- El modelo ordena bien (IC ≈ 0,11 contra ≈ 0 del control con el objetivo permutado), pero el IC mide el orden del retorno **mediano**. Lo que más pesa es la volatilidad: aprende que las monedas más volátiles rinden peor en mediana. Eso es cierto y casi no deja plata después de costos y funding.
- La cartera que arma no llega a Sharpe 1,0 en IS, así que el protocolo la rechaza aunque en OOS haya dado positivo. En el sistema corre **en sombra**: predice, se mide contra lo que pasó y no mueve capital.
- Importancia por permutación (último ajuste, h3 N40): `xs_vol_30` 0,0564, `dist_high_60` 0,0112, `liq_rank` 0,0086, `fund_30` 0,0083, `relvol_1` 0,0083, `xs_ret_7` 0,0081, `range_pos_20` 0,0075, `ret_7` 0,0063.

## Lo que hay que saber antes de creerle a estos números

- **Un vistazo previo, declarado.** Antes de correr el protocolo se probó el motor con datos parciales (598 símbolos) y una sola configuración de tendencia (mezcla 10/30/90, N20, LS): Sharpe IS 0,77 y OOS −0,06. No se cambió nada del protocolo por eso; la familia de tendencia terminó rechazada igual.
- **Universo.** Los perpetuos de acciones, materias primas e índices que Binance listó desde fines de 2025 quedan fuera del universo cripto (regla por tipo de subyacente y, si falta el tipo, por fecha de listado). Sin esa regla se colaban en el top de liquidez.
- **Costos.** Comisión taker 0,05 % (VIP 0) más slippage de 1/2/4/8 pb según liquidez, sin descuento por BNB ni por volumen. La comisión real de la cuenta hay que leerla del endpoint firmado.
- **Precios.** El backtest ejecuta al precio de apertura de la vela de 1 h posterior a la decisión. No modela impacto de mercado: vale para cuentas chicas (el filtro de liquidez exige estar en el top 20/40 por volumen), no para millones.
- **Sin mirar el futuro.** Test automático: truncar los datos en cualquier fecha no cambia ni un peso de lo calculado antes de esa fecha (universo, pesos de las 54 configuraciones A/B/C1 y predicciones del ML).
- **Motor = vivo.** El mismo código de cartera y riesgo corre en backtest y en vivo; la repetición del OOS por la ruta en vivo (órdenes, redondeos, broker de papel) reproduce el backtest día por día.
- **Rendimiento pasado no garantiza nada.** El OOS son 2,9 años y un solo régimen de mercado.

## Las 64 configuraciones

| Configuración | Sharpe IS | CAGR IS | maxDD IS | Sharpe OOS | CAGR OOS | maxDD OOS | OOS costos ×2 | Rotación |
|---|---|---|---|---|---|---|---|---|
| `A\|rapida\|LS\|N20` | 0,85 | +17,2 % | -33,2 % | 0,46 | +7,5 % | -20,8 % | -2,5 % | 121× |
| `A\|rapida\|LO\|N10` | 0,92 | +16,8 % | -38,3 % | 0,35 | +4,9 % | -20,8 % | +0,7 % | 57× |
| `A\|rapida\|LS\|N10` | 0,88 | +17,3 % | -30,7 % | 0,34 | +5,0 % | -21,0 % | -3,0 % | 112× |
| `A\|rapida\|LS\|N40` | 0,61 | +11,5 % | -34,5 % | -0,07 | -3,5 % | -32,8 % | -15,6 % | 135× |
| `A\|rapida\|LO\|N20` | 1,17 | +23,9 % | -32,7 % | 0,21 | +2,1 % | -30,2 % | -3,0 % | 65× |
| `A\|media\|LS\|N10` | 0,76 | +14,0 % | -36,0 % | 0,58 | +10,4 % | -26,3 % | +4,7 % | 75× |
| `A\|rapida\|LO\|N40` | 1,06 | +22,0 % | -40,4 % | -0,32 | -8,8 % | -40,5 % | -15,3 % | 74× |
| `A\|media\|LS\|N20` | 0,86 | +16,9 % | -27,0 % | 0,47 | +8,0 % | -26,6 % | +0,9 % | 84× |
| `A\|media\|LO\|N20` | 1,08 | +21,7 % | -34,7 % | 0,47 | +7,7 % | -25,5 % | +4,5 % | 38× |
| `A\|media\|LO\|N10` | 0,94 | +17,7 % | -35,9 % | 0,60 | +10,0 % | -17,8 % | +7,3 % | 35× |
| `A\|media\|LS\|N40` | 0,83 | +16,4 % | -23,1 % | 0,33 | +4,8 % | -22,7 % | -4,4 % | 92× |
| `A\|media\|LO\|N40` | 1,02 | +20,8 % | -39,0 % | 0,15 | +1,0 % | -25,1 % | -3,3 % | 44× |
| `A\|lenta\|LS\|N10` | 0,65 | +11,6 % | -28,5 % | 0,13 | +0,6 % | -29,2 % | -2,9 % | 49× |
| `A\|lenta\|LS\|N20` | 0,78 | +14,7 % | -26,3 % | 0,06 | -0,8 % | -35,5 % | -5,2 % | 55× |
| `A\|lenta\|LS\|N40` | 0,49 | +8,1 % | -30,6 % | -0,03 | -2,6 % | -34,5 % | -8,2 % | 59× |
| `A\|lenta\|LO\|N10` | 0,74 | +13,2 % | -34,1 % | 0,11 | +0,3 % | -24,6 % | -1,4 % | 24× |
| `A\|lenta\|LO\|N20` | 0,73 | +13,1 % | -41,0 % | 0,10 | -0,1 % | -28,1 % | -2,2 % | 26× |
| `A\|lenta\|LO\|N40` | 0,74 | +13,8 % | -42,6 % | -0,02 | -2,4 % | -27,7 % | -5,1 % | 29× |
| `A\|mezcla\|LS\|N20` | 0,80 | +16,2 % | -33,0 % | 0,57 | +10,1 % | -25,2 % | +1,4 % | 101× |
| `A\|mezcla\|LS\|N10` | 0,67 | +12,7 % | -43,0 % | 0,45 | +7,3 % | -26,3 % | +0,5 % | 92× |
| `A\|mezcla\|LS\|N40` | 1,01 | +21,0 % | -18,8 % | 0,03 | -1,5 % | -27,3 % | -12,3 % | 115× |
| `A\|mezcla\|LO\|N20` ◀ elegida | 1,18 | +24,6 % | -33,1 % | 0,07 | -0,6 % | -25,3 % | -4,3 % | 48× |
| `A\|mezcla\|LO\|N10` | 1,17 | +23,2 % | -31,5 % | 0,31 | +4,2 % | -19,8 % | +1,0 % | 44× |
| `A\|mezcla\|LO\|N40` | 1,11 | +23,5 % | -37,4 % | -0,35 | -8,8 % | -35,6 % | -13,7 % | 56× |
| `B\|k1\|mom\|N20` | -1,03 | -19,7 % | -65,9 % | -1,47 | -26,2 % | -60,2 % | -46,9 % | 402× |
| `B\|k1\|rev\|N40` | -3,27 | -47,7 % | -92,7 % | -2,47 | -38,5 % | -78,5 % | -61,8 % | 474× |
| `B\|k1\|rev\|N20` | -2,34 | -37,8 % | -85,1 % | -1,90 | -32,3 % | -70,4 % | -51,3 % | 401× |
| `B\|k1\|mom\|N40` | -1,72 | -29,5 % | -76,3 % | -2,56 | -39,5 % | -77,3 % | -62,4 % | 475× |
| `B\|k3\|mom\|N20` | 0,56 | +9,8 % | -24,3 % | -0,84 | -16,3 % | -58,2 % | -31,8 % | 249× |
| `B\|k3\|mom\|N40` | -0,09 | -3,8 % | -52,1 % | -1,67 | -27,7 % | -66,2 % | -45,8 % | 285× |
| `B\|k3\|rev\|N20` | -2,49 | -41,3 % | -88,3 % | -1,29 | -23,4 % | -56,5 % | -37,5 % | 249× |
| `B\|k3\|rev\|N40` | -2,67 | -43,5 % | -90,1 % | -1,44 | -24,7 % | -59,9 % | -43,5 % | 285× |
| `B\|k7\|mom\|N20` | 0,75 | +13,8 % | -25,2 % | -0,05 | -2,6 % | -36,8 % | -15,9 % | 179× |
| `B\|k7\|rev\|N20` | -2,15 | -36,1 % | -84,8 % | -1,53 | -26,0 % | -62,1 % | -36,1 % | 179× |
| `B\|k7\|mom\|N40` | 0,50 | +8,5 % | -33,9 % | -0,99 | -18,4 % | -48,1 % | -33,3 % | 198× |
| `B\|k7\|rev\|N40` | -2,41 | -39,9 % | -88,1 % | -1,15 | -20,9 % | -56,5 % | -35,3 % | 199× |
| `B\|k14\|mom\|N20` ◀ elegida | 1,22 | +25,0 % | -21,4 % | 0,76 | +13,0 % | -20,8 % | +1,5 % | 131× |
| `B\|k14\|rev\|N20` | -2,24 | -37,4 % | -85,3 % | -1,92 | -31,0 % | -68,1 % | -38,1 % | 131× |
| `B\|k14\|mom\|N40` | 0,71 | +13,2 % | -27,6 % | 0,24 | +2,8 % | -25,6 % | -11,3 % | 146× |
| `B\|k14\|rev\|N40` | -2,12 | -36,3 % | -84,3 % | -1,88 | -30,1 % | -68,0 % | -39,8 % | 146× |
| `B\|k30\|mom\|N20` | 1,34 | +26,9 % | -16,9 % | 0,46 | +7,2 % | -16,1 % | -1,0 % | 97× |
| `B\|k30\|mom\|N40` | 0,75 | +13,9 % | -21,0 % | -0,25 | -6,5 % | -31,4 % | -16,3 % | 108× |
| `B\|k30\|rev\|N20` | -2,09 | -34,3 % | -83,7 % | -1,28 | -23,5 % | -58,8 % | -29,4 % | 97× |
| `B\|k30\|rev\|N40` | -1,74 | -31,1 % | -80,2 % | -0,89 | -17,4 % | -48,8 % | -26,1 % | 108× |
| `B\|k60\|mom\|N20` | 0,64 | +10,6 % | -30,0 % | 0,42 | +6,4 % | -22,9 % | -0,2 % | 77× |
| `B\|k60\|mom\|N40` | 0,16 | +1,3 % | -40,2 % | 0,20 | +2,0 % | -17,0 % | -6,2 % | 81× |
| `B\|k60\|rev\|N40` | -0,95 | -18,3 % | -60,9 % | -1,04 | -20,4 % | -55,2 % | -26,8 % | 82× |
| `C1\|k3\|N20` | 1,07 | +19,8 % | -36,4 % | 0,46 | +7,3 % | -25,0 % | -7,7 % | 184× |
| `B\|k60\|rev\|N20` | -1,25 | -21,7 % | -66,6 % | -1,07 | -20,5 % | -53,1 % | -25,4 % | 78× |
| `C1\|k3\|N40` ◀ elegida | 1,16 | +23,0 % | -39,2 % | -0,22 | -6,0 % | -31,4 % | -23,8 % | 207× |
| `C1\|k7\|N20` | 0,95 | +17,2 % | -36,5 % | 1,35 | +26,7 % | -15,5 % | +14,9 % | 119× |
| `C1\|k7\|N40` | 1,00 | +19,5 % | -30,6 % | 0,42 | +6,4 % | -21,9 % | -7,0 % | 132× |
| `C2\|thr0\|k3` | 7,53 | +11,6 % | -2,5 % | 6,00 | +3,6 % | -2,5 % | +1,5 % | 12× |
| `C2\|thr0\|k7` ◀ elegida | 8,51 | +12,8 % | -1,4 % | 9,30 | +4,7 % | -1,2 % | +3,7 % | 5× |
| `C2\|thr5\|k3` | 5,60 | +9,0 % | -8,2 % | 0,77 | +0,5 % | -6,3 % | -3,7 % | 25× |
| `C1\|k14\|N20` | 0,49 | +7,9 % | -42,9 % | 1,33 | +26,4 % | -21,1 % | +17,9 % | 85× |
| `C2\|thr5\|k7` | 7,49 | +11,4 % | -2,1 % | 3,63 | +2,2 % | -2,5 % | -0,4 % | 15× |
| `C1\|k14\|N40` | 0,69 | +12,2 % | -32,5 % | 0,76 | +13,4 % | -24,8 % | +3,0 % | 93× |
| `C2\|thr10\|k3` | 6,86 | +10,1 % | -3,4 % | 2,62 | +1,4 % | -1,7 % | -0,3 % | 10× |
| `C2\|thr10\|k7` | 7,21 | +10,7 % | -1,3 % | 4,37 | +2,1 % | -0,6 % | +1,2 % | 5× |
| `D\|h1\|N40` | 0,58 | +8,3 % | -22,2 % | 0,69 | +12,6 % | -19,7 % | -6,2 % | 180× |
| `D\|h3\|N20` | 0,79 | +11,0 % | -20,5 % | 0,61 | +10,1 % | -25,6 % | +4,8 % | 60× |
| `D\|h1\|N20` | 0,03 | -0,7 % | -35,6 % | 0,49 | +7,6 % | -29,6 % | -5,7 % | 162× |
| `D\|h3\|N40` ◀ elegida | 0,78 | +11,7 % | -22,9 % | 0,54 | +8,9 % | -24,2 % | +1,2 % | 72× |
| `D\|h1\|N20\|nulo` | -1,48 | -21,4 % | -62,8 % | -0,75 | -14,8 % | -51,3 % | -33,4 % | 302× |
| `D\|h1\|N40\|nulo` | -2,92 | -38,7 % | -86,0 % | -2,41 | -36,5 % | -74,5 % | -56,1 % | 367× |
| `D\|h3\|N20\|nulo` | -0,96 | -14,9 % | -52,7 % | -0,91 | -16,9 % | -47,5 % | -29,3 % | 199× |
| `D\|h3\|N40\|nulo` | -0,24 | -5,0 % | -32,5 % | -0,29 | -6,7 % | -39,2 % | -23,9 % | 204× |

## Anexo F · NQMaster sobre el perpetuo del Nasdaq de Binance (QQQUSDT)

3271 trades de NQMaster entre 2024-01-11 y 2026-09-25: mismos trades, solo cambia el costo. Bruto medio por trade: 0,0489 % del nocional.

| Escenario de costos | Costo ida y vuelta | PF | PF con estrés | Neto por trade | Pasa |
|---|---|---|---|---|---|
| MNQ ($2,90 ida y vuelta) | 0,006 % | 1,58 | 1,53 | 0,043 % | sí |
| T05 taker 0,05% | 0,110 % | 0,57 | 0,33 | -0,061 % | no |
| T04 taker 0,04% | 0,090 % | 0,70 | 0,45 | -0,041 % | no |
| M0T4 maker+taker | 0,045 % | 1,10 | 0,88 | 0,004 % | no |

Seguimiento: los 592 trades que caen desde que existe QQQUSDT (2026-04-06), medidos con las velas de cada mercado, tienen correlación 0,9958; diferencia absoluta mediana 1,5 pb por trade.
El perpetuo sigue al Nasdaq casi perfecto, pero la comisión de Binance es más de 15 veces el costo de MNQ y se come el edge de un sistema intradía de pocos puntos por trade. La fila maker+taker queda apenas arriba de 1 y no resiste el estrés. NQMaster con capital propio va en MNQ con un broker de futuros, no en Binance.

## Anexo H · NQMaster por módulo sobre el perpetuo del Nasdaq

7573 trades del set de seis años de NQMaster (2020-10-15 a 2026-10-08). Los módulos se eligen solo con los trades hasta 2023-12-29 y el conjunto elegido se comprueba desde 2024-01-02. Regla y umbrales: `PROTOCOLO.md`, anexo H, escritos antes de calcular.

**Veredicto (taker 0,05 %): no pasa.** Ningún módulo cumple la elección en IS (al menos 60 trades, PF neto ≥ 1,30 y ≥ 1,10 con el costo × 1,5), así que no hay conjunto que comprobar en OOS.

| En puntos de NQ por trade | IS | OOS |
|---|---|---|
| Edge bruto medio | 8,3 | 10,7 |
| Costo en MNQ (comisión + 1 tick por lado) | 1,45 | 1,45 |
| Costo en Binance, taker 0,05 % | 14,8 | 22,6 |
| Costo en Binance, taker 0,04 % | 12,1 | 18,5 |
| Costo en Binance, maker gratis + taker 0,04 % | 6,1 | 9,2 |

| Elección | Cuenta como validación | Módulos elegidos en IS | Trades OOS | PF OOS | PF OOS estrés | Aciertos OOS | Anual s/ nocional base | Caída máx. | Pasa |
|---|---|---|---|---|---|---|---|---|---|
| taker 0,05 % | sí | ninguno | — | — | — | — | — | — | no |
| taker 0,04 % | no | ninguno | — | — | — | — | — | — | no |
| maker gratis + taker 0,04 % | no | MSEQ, ORB60, ORB90 | 415 | 1,34 | 1,15 | 61,4 % | 9,8 % | -8,8 % | sí |

La fila maker supone que la orden límite se ejecuta siempre y que esa punta no paga comisión. Una cuenta regular paga 0,02 % de maker y 0,05 % de taker: con ese costo (0,075 % ida y vuelta) el mismo conjunto da en OOS PF 1,09, 0,84 con estrés y 2,9 % anual sobre el nocional base. Esta cuenta se hizo después de ver el resultado (ronda 2): es informativa.

| Módulo | Trades IS | Bruto IS | PF MNQ IS | PF taker 0,05 % IS | Aciertos IS | Trades OOS | Bruto OOS | PF MNQ OOS | PF taker 0,05 % OOS | Aciertos OOS |
|---|---|---|---|---|---|---|---|---|---|---|
| MSEQS | 28 | 0,183 % | 2,09 | 1,37 | 53,6 % | 27 | 0,184 % | 1,75 | 1,26 | 51,9 % |
| CPI09 | 37 | 0,149 % | 2,13 | 1,27 | 78,4 % | 27 | 0,147 % | 2,63 | 1,35 | 77,8 % |
| ORB60 | 170 | 0,160 % | 1,98 | 1,25 | 72,9 % | 135 | 0,123 % | 2,16 | 1,19 | 66,7 % |
| ORB90 | 145 | 0,132 % | 1,95 | 1,20 | 66,9 % | 112 | 0,084 % | 1,84 | 0,95 | 60,7 % |
| CRT11 | 62 | 0,093 % | 1,50 | 0,99 | 43,5 % | 66 | 0,157 % | 2,67 | 1,47 | 54,5 % |
| VOLB | 561 | 0,095 % | 1,38 | 0,94 | 38,9 % | 507 | 0,091 % | 1,50 | 0,92 | 34,1 % |
| MSEQ | 177 | 0,086 % | 1,80 | 0,92 | 58,2 % | 168 | 0,037 % | 1,36 | 0,61 | 46,4 % |
| NF05 | 94 | 0,091 % | 1,55 | 0,90 | 45,7 % | 111 | 0,076 % | 1,52 | 0,82 | 42,3 % |
| MOM13 | 275 | 0,076 % | 1,52 | 0,83 | 53,5 % | 206 | 0,046 % | 1,48 | 0,64 | 48,1 % |
| ORFAIL | 106 | 0,065 % | 1,28 | 0,82 | 46,2 % | 115 | 0,044 % | 1,26 | 0,66 | 53,9 % |
| ICT | 72 | 0,067 % | 1,40 | 0,77 | 56,9 % | 59 | 0,032 % | 1,19 | 0,56 | 54,2 % |
| CAM3 | 44 | 0,072 % | 1,68 | 0,75 | 29,5 % | 32 | -0,009 % | 0,87 | 0,44 | 15,6 % |
| RV11 | 42 | 0,065 % | 1,48 | 0,71 | 57,1 % | 31 | 0,084 % | 1,60 | 0,85 | 58,1 % |
| LON | 253 | 0,036 % | 1,15 | 0,68 | 37,5 % | 188 | 0,065 % | 1,46 | 0,76 | 39,9 % |
| LATE15 | 138 | 0,062 % | 1,53 | 0,66 | 52,9 % | 103 | 0,033 % | 1,25 | 0,49 | 50,5 % |
| LF0430 | 90 | 0,046 % | 1,28 | 0,62 | 50,0 % | 93 | 0,043 % | 1,27 | 0,62 | 55,9 % |
| SO04 | 58 | 0,033 % | 1,17 | 0,56 | 55,2 % | 70 | 0,056 % | 1,48 | 0,62 | 58,6 % |
| LF06 | 86 | 0,043 % | 1,31 | 0,50 | 68,6 % | 75 | 0,041 % | 1,39 | 0,40 | 73,3 % |
| ON07 | 329 | 0,029 % | 1,30 | 0,35 | 25,5 % | 284 | 0,022 % | 1,26 | 0,28 | 25,0 % |
| VW13 | 310 | 0,039 % | 1,38 | 0,31 | 50,3 % | 228 | 0,023 % | 1,23 | 0,16 | 39,9 % |
| MOM11 | 594 | 0,025 % | 1,15 | 0,29 | 61,4 % | 536 | 0,026 % | 1,22 | 0,22 | 53,2 % |
| MOM1030 | 164 | 0,044 % | 1,54 | 0,26 | 47,0 % | 107 | 0,041 % | 1,61 | 0,18 | 36,4 % |
| REV06 | 233 | 0,029 % | 1,25 | 0,19 | 44,6 % | 225 | 0,010 % | 1,03 | 0,07 | 27,1 % |

Aciertos = porcentaje de trades con resultado neto positivo después del costo de Binance. El costo convierte ganadores chicos en perdedores: el conjunto entero pasa de 65 % de aciertos en MNQ a menos de 50 % con taker 0,05 %.

### Referencia: los mismos trades en MNQ, por unidad base

Una unidad base opera cada módulo con su peso (1, 2 o 4 contratos MNQ) y llega a tener abiertos unos 10 contratos a la vez. Dólares netos de comisión y deslizamiento. Son cifras de backtest; la planificación de `docs/ESTADO.md` les aplica un recorte.

| Tramo | Trades | PF | Aciertos | Edge completo (USD/año) | Edge −35 % | Edge cero | Caída máx. | Peor mes | Meses positivos |
|---|---|---|---|---|---|---|---|---|---|
| NQ real 2020-23 | 4068 | 1,46 | 65,4 % | +22.706 | +13.185 | -4.498 | -4.565 | -1.162 | 82,1 % |
| NQ real 2024-26 | 3505 | 1,50 | 64,8 % | +31.719 | +19.079 | -4.393 | -3.547 | -2.191 | 91,2 % |
| MNQ real 2024-26 | 3271 | 1,58 | 65,5 % | +34.710 | +21.088 | -4.209 | -3.832 | -2.126 | 93,9 % |

Límites: QQQUSDT existe desde 2026-04-06, no se modelan el funding ni los horarios del perpetuo, y los módulos se diseñaron conociendo 2020-26 (el OOS no es limpio para los módulos; lo que se eligió sin mirarlo es solo qué módulos pagan el costo).
