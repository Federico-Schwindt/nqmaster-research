# Experimento 17: ¿hay un módulo de día de NFP? — 2026-12-12

Regla pre-registrada: `docs/PLAN_2026-12-12_exp17_nfp.md` (commit 452fab4, antes de calcular). Script: `research/mine/exp17_nfp.py` → `research/mine/exp17_nfp.json`. Cifras por **1 MNQ equivalente** ($2 por punto), $1,90 de comisión + 1 tick por lado; estrés = 1 + 4 ticks por lado. No hay cifras de cuentas en este experimento.

## Veredicto

**Descartado.**

| Condición pre-registrada | Resultado |
|---|---|
| 1. C24 y REAL: PF ≥ 1,2 y neto > 0 | NO cumple (C24 PF 1,14, neto +410; REAL PF 1,04, neto +126) |
| 2. Estrés (1 + 4 ticks por lado): PF ≥ 1,0 en C24 y REAL | cumple (C24 1,11, REAL 1,01) |
| 3. NQ real 2010-14 y 2015-19, costo normalizado: PF ≥ 1,1 y neto > 0 en cada mitad | NO cumple (2010-14 PF 1,30; 2015-19 PF 1,00) |
| Lectura literal de la 3 en USD ($1,90 + 1 tick por lado) | NO cumple (2010-14 PF 1,14; 2015-19 PF 0,93) |
| Autotests (lookahead y máquina independiente) | 0 diferencias |

Falla la condición 1: el PF de C24 (1,14) y el de REAL (1,04) quedan debajo de 1,2. También falla la mitad 2015-19 de la condición 3 (PF normalizado 1,00; en USD 0,93); las dos lecturas de costo dan el mismo resultado, así que esa duda no pesa. No es "edge de régimen post-2020": ese rótulo exigía pasar C24 y REAL. `NQMaster.cs` no cambia.

**La regla no eligió la familia que motivó el experimento.** La lectura previa hablaba de "fade del movimiento 08:30 → 09:00, salida 09:29" (W 30). El 10 % superior de IS es casi todo fade temprano: 14 de 15 celdas son W 5 con x 0,1 (entrada 08:35) y la regla cayó en su centro. La familia de las 09:00 no se probó en 2010-19; ver "Lo que este experimento no probó".

## Celda elegida y cómo la eligió la regla

Sobre `macro.csv`, solo con `IS_n` e `IS_pf`: universo de 144 celdas de fade de NFP con n_IS ≥ 25; grupo del 10 % superior = 15 celdas (PF de IS entre 1,68 y 2,22; mediana del universo 1,15).

| Parámetro | Valores de la grilla | Mediana de posición en el grupo | Celda elegida |
|---|---|---|---|
| W: minutos desde las 08:30 hasta la señal | 5, 15, 30 | 0,0 | **5** |
| x: movimiento mínimo (× ATR) | 0.0, 0.1 | 1,0 | **0.1** |
| k: stop (× ATR) | 0.15, 0.3 | 1,0 | **0.3** |
| R: objetivo (× stop; 99 = sin objetivo) | 1.0, 2.0, 99.0 | 1,0 | **2.0** |
| X: salida por tiempo (hora ET) | 929, 1000, 1100, 1555 | 2,0 | **1100** |

**Celda: W 5 · x 0,1 · k 0,30 · R 2 · X 11:00** (fila 378 de `macro.csv`). Distancia L1 al vector de medianas 0,0; está dentro del grupo; puesto 11 de 144 por PF de IS (n 28, PF 1,74); 1 celda(s) a la misma distancia (desempate del plan).

En palabras: en un día de NFP, mirar el movimiento del NQ desde el cierre de las 08:29 hasta el cierre de la barra anterior a 08:30 + 5 min; si el movimiento es de al menos 0,1 × ATR, entrar **en contra** en la apertura de la barra siguiente; stop a 0,30 × ATR del cierre de la señal, objetivo a 2 × el stop, y salida por tiempo al cierre de la barra de las 11:00 ET.

Grupo del 10 % superior (solo IS):

| W | x | k | R | X | n IS | PF IS |
|---|---|---|---|---|---|---|
| 5 | 0,1 | 0,15 | 99 | 929 | 28 | 2,22 |
| 5 | 0,1 | 0,15 | 2 | 929 | 28 | 2,00 |
| 5 | 0,1 | 0,30 | 99 | 1555 | 28 | 1,95 |
| 5 | 0,1 | 0,30 | 2 | 1000 | 28 | 1,90 |
| 5 | 0,1 | 0,30 | 2 | 929 | 28 | 1,89 |
| 5 | 0,1 | 0,30 | 2 | 1555 | 28 | 1,89 |
| 5 | 0,1 | 0,30 | 99 | 929 | 28 | 1,89 |
| 5 | 0,1 | 0,15 | 99 | 1555 | 28 | 1,82 |
| 5 | 0,1 | 0,15 | 99 | 1100 | 28 | 1,80 |
| 5 | 0,1 | 0,30 | 1 | 1555 | 28 | 1,79 |
| 5 | 0,1 | 0,30 | 2 | 1100 | 28 | 1,74 |
| 5 | 0,1 | 0,30 | 1 | 1100 | 28 | 1,72 |
| 5 | 0,1 | 0,15 | 2 | 1555 | 28 | 1,71 |
| 5 | 0,1 | 0,30 | 1 | 929 | 28 | 1,70 |
| 30 | 0,0 | 0,30 | 1 | 929 | 46 | 1,68 |

## Resultado de la celda elegida (calendario oficial)

| Período | n | Aciertos | PF | Neto USD | Promedio USD | t | PF estrés | Neto estrés |
|---|---|---|---|---|---|---|---|---|
| IS · CFD 2020-23 (elige) | 29 | 51,7 % | 2,62 | +2.394 | +82,6 | +2,14 | 2,50 | +2.302 |
| C24 · CFD 2024-26 | 26 | 38,5 % | 1,14 | +410 | +15,8 | +0,27 | 1,11 | +320 |
| REAL · MNQ 2024-26 | 25 | 36,0 % | 1,04 | +126 | +5,0 | +0,08 | 1,01 | +38 |
| NQ real 2010-14 | 40 | 42,5 % | 1,14 | +59 | +1,5 | +0,35 | 0,83 | −87 |
| NQ real 2015-19 | 42 | 38,1 % | 0,93 | −80 | −1,9 | −0,20 | 0,81 | −230 |

Las dos mitades de 2010-19 con el **costo normalizado** del protocolo (0,345 % del ATR por operación; unidades = % del ATR diario), que es la lectura que decide la condición 3:

| Período | n | Aciertos | PF normalizado | Neto (% ATR) | Promedio (% ATR) | t |
|---|---|---|---|---|---|---|
| NQ real 2010-14 | 40 | 42,5 % | 1,30 | +159,6 | +3,99 | +0,72 |
| NQ real 2015-19 | 42 | 38,1 % | 1,00 | +1,6 | +0,04 | +0,01 |
| NQ real 2020-23 | 30 | 53,3 % | 2,46 | +457,4 | +15,25 | +2,10 |
| NQ real 2024-26 | 26 | 34,6 % | 0,90 | −47,2 | −1,82 | −0,23 |

Informativo (sin valor de decisión):

| Período | n | Aciertos | PF | Neto USD | Promedio USD | t | PF estrés | Neto estrés |
|---|---|---|---|---|---|---|---|---|
| NQ real 2020-23 | 30 | 53,3 % | 2,64 | +2.462 | +82,1 | +2,19 | 2,52 | +2.366 |
| NQ real 2024-26 | 26 | 34,6 % | 1,04 | +125 | +4,8 | +0,08 | 1,01 | +35 |
| CFD 2015-19 | 40 | 37,5 % | 0,94 | −64 | −1,6 | −0,17 | 0,82 | −208 |
| IS · CFD 2020-23 · lista de `news.py` | 28 | 42,9 % | 1,74 | +1.341 | +47,9 | +1,19 | 1,67 | +1.249 |
| C24 · CFD 2024-26 · lista de `news.py` | 26 | 38,5 % | 1,14 | +410 | +15,8 | +0,27 | 1,11 | +320 |
| REAL · MNQ 2024-26 · lista de `news.py` | 25 | 36,0 % | 1,04 | +126 | +5,0 | +0,08 | 1,01 | +38 |

Lectura:

- El resultado de IS es real pero es de un tramo: en NQ real, 2021-23 suma +2.566 USD en 26 operaciones; 2010-19 suma −21 USD en 82 operaciones (plano), 2020 da −103 y 2024 da −965. Fuera de IS ningún período tiene un t mayor que 0,35.
- Corregir el calendario mejora IS (PF 1,74 con la lista de `news.py` → 2,62 con la oficial) y no mueve C24 ni REAL: la única fecha falsa de 2024-26 (2025-10-03) no daba señal. O sea, el mal calendario no escondía nada en los períodos de comprobación.
- CFD y futuros reales coinciden donde se superponen (2020-23: PF 2,62 en CFD y 2,64 en NQ real; 2015-19: 0,94 y 0,93).

## Vecinos inmediatos (un parámetro, un paso de grilla)

PF con costo normal; para 2010-14 y 2015-19, PF en USD / PF normalizado.

| Celda | IS n · PF | C24 n · PF | REAL n · PF | 2010-14 n · PF USD / norm. | 2015-19 n · PF USD / norm. |
|---|---|---|---|---|---|
| **W 5 · x 0,1 · k 0,30 · R 2 · X 11:00 (elegida)** | 29 · 2,62 | 26 · 1,14 | 25 · 1,04 | 40 · 1,14 / 1,30 | 42 · 0,93 / 1,00 |
| W = 15 | 29 · 1,85 | 26 · 1,09 | 27 · 1,00 | 42 · 0,76 / 0,95 | 39 · 0,60 / 0,63 |
| x = 0.0 | 48 · 2,07 | 31 · 0,85 | 31 · 0,79 | 52 · 0,94 / 1,10 | 58 · 0,93 / 0,91 |
| k = 0.15 | 29 · 1,89 | 26 · 1,21 | 25 · 1,22 | 40 · 0,61 / 0,82 | 42 · 0,86 / 0,95 |
| R = 1.0 | 29 · 2,69 | 26 · 1,41 | 25 · 1,47 | 40 · 1,05 / 1,24 | 42 · 0,85 / 1,05 |
| R = 99.0 | 29 · 2,07 | 26 · 1,20 | 25 · 1,04 | 40 · 1,43 / 1,58 | 42 · 0,87 / 0,91 |
| X = 1000 | 29 · 2,54 | 26 · 0,55 | 25 · 0,43 | 40 · 1,18 / 1,34 | 42 · 0,86 / 0,83 |
| X = 1555 | 29 · 2,71 | 26 · 1,12 | 25 · 1,03 | 40 · 0,96 / 1,07 | 42 · 1,00 / 1,13 |

Vecinos con PF < 1,0: 2 de 7 en C24, 2 de 7 en REAL.

## Sensibilidad al minuto de entrada

Señal y entrada corridas juntas (W ± minutos), todo lo demás igual. PF con costo normal (2010-19: USD / normalizado).

| Corrimiento | Entrada ET | IS | C24 | REAL | 2010-14 | 2015-19 |
|---|---|---|---|---|---|---|
| −10 min | 08:25 | no aplica: la entrada caería en el dato o antes | | | | |
| −5 min | 08:30 | no aplica: la entrada caería en el dato o antes | | | | |
| −2 min | 08:33 | 25 · 2,33 | 24 · 0,62 | 19 · 0,38 | 38 · 1,31 / 1,52 | 36 · 0,59 / 0,72 |
| −1 min | 08:34 | 25 · 2,21 | 26 · 0,77 | 24 · 0,95 | 38 · 1,55 / 1,82 | 42 · 0,68 / 0,77 |
| **0 (elegida)** | 08:35 | 29 · 2,62 | 26 · 1,14 | 25 · 1,04 | 40 · 1,14 / 1,30 | 42 · 0,93 / 1,00 |
| +1 min | 08:36 | 30 · 1,79 | 24 · 0,86 | 25 · 0,74 | 39 · 1,27 / 1,38 | 40 · 0,99 / 1,01 |
| +2 min | 08:37 | 32 · 2,50 | 25 · 1,42 | 26 · 1,48 | 39 · 1,76 / 2,10 | 39 · 0,70 / 0,75 |
| +5 min | 08:40 | 31 · 1,94 | 24 · 0,81 | 24 · 0,62 | 41 · 0,95 / 1,12 | 43 · 0,98 / 0,81 |
| +10 min | 08:45 | 29 · 1,85 | 26 · 1,09 | 27 · 1,00 | 42 · 0,76 / 0,95 | 39 · 0,60 / 0,63 |

Misma señal, orden demorada N barras (latencia):

| Demora | IS | C24 | REAL | 2010-14 | 2015-19 |
|---|---|---|---|---|---|
| +1 barra(s) | 29 · 2,44 | 26 · 1,14 | 25 · 1,02 | 39 · 1,31 / 1,48 | 42 · 0,92 / 0,98 |
| +2 barra(s) | 29 · 2,33 | 26 · 1,21 | 25 · 1,09 | 39 · 1,37 / 1,56 | 42 · 0,89 / 0,96 |
| +5 barra(s) | 29 · 1,98 | 26 · 1,05 | 25 · 0,99 | 40 · 1,22 / 1,42 | 42 · 0,94 / 1,06 |

## Control: la misma celda donde no hay NFP

| Días | IS n · PF | C24 n · PF | REAL n · PF | 2010-14 n · PF USD / norm. | 2015-19 n · PF USD / norm. |
|---|---|---|---|---|---|
| Viernes sin NFP | 23 · 0,60 | 19 · 1,38 | 16 · 1,06 | 20 · 1,66 / 2,50 | 17 · 0,91 / 0,93 |
| Todos los días sin NFP | 108 · 0,73 | 97 · 1,42 | 93 · 1,40 | 117 · 1,00 / 1,31 | 72 · 1,14 / 1,14 |

## Por año (NQ real, `nqdb.npz`)

| Año | n | Aciertos | PF USD | Neto USD | Neto estrés | Neto normalizado (% ATR) |
|---|---|---|---|---|---|---|
| 2010 | 6 | 50 % | 0,58 | −26 | −50 | −6,3 |
| 2011 | 8 | 25 % | 0,51 | −57 | −89 | −64,5 |
| 2012 | 10 | 50 % | 1,37 | +32 | −4 | +73,2 |
| 2013 | 6 | 50 % | 2,06 | +54 | +34 | +86,6 |
| 2014 | 10 | 40 % | 1,47 | +56 | +22 | +70,6 |
| 2015 | 8 | 25 % | 0,41 | −138 | −168 | −94,6 |
| 2016 | 8 | 25 % | 0,93 | −13 | −41 | −39,4 |
| 2017 | 11 | 64 % | 1,75 | +89 | +49 | +120,5 |
| 2018 | 6 | 50 % | 1,61 | +109 | +89 | +79,1 |
| 2019 | 9 | 22 % | 0,67 | −127 | −159 | −64,1 |
| 2020 | 4 | 25 % | 0,49 | −103 | −119 | −29,7 |
| 2021 | 8 | 38 % | 1,86 | +387 | +361 | +61,1 |
| 2022 | 8 | 75 % | 4,21 | +1.144 | +1.118 | +161,5 |
| 2023 | 10 | 60 % | 3,12 | +1.035 | +1.007 | +264,6 |
| 2024 | 10 | 20 % | 0,33 | −965 | −1.001 | −124,9 |
| 2025 | 9 | 44 % | 1,53 | +523 | +493 | +53,8 |
| 2026 | 7 | 43 % | 1,78 | +568 | +544 | +23,9 |

## Concentración

| Período | Neto | Los 3 mejores días | Neto sin ellos | PF sin ellos | Mejor / peor operación | Largos / cortos | PF largos / cortos |
|---|---|---|---|---|---|---|---|
| IS · CFD 2020-23 | +2.394 | +1.245 (2022-05-06, 2022-11-04, 2021-03-05) | +1.150 | 1,78 | +519 / −185 | 12 / 17 | 4,97 / 1,70 |
| C24 · CFD 2024-26 | +410 | +1.847 (2026-07-02, 2025-04-04, 2025-03-07) | −1.437 | 0,50 | +757 / −310 | 8 / 18 | 0,45 / 1,52 |
| REAL · MNQ 2024-26 | +126 | +1.856 (2026-07-02, 2025-04-04, 2025-03-07) | −1.731 | 0,42 | +758 / −309 | 8 / 17 | 0,19 / 1,69 |
| NQ real 2010-14 | +59 | +157 (2014-04-04, 2014-02-07, 2014-03-07) | −98 | 0,77 | +58 / −31 | 19 / 21 | 0,72 / 1,58 |
| NQ real 2010-14 (normalizado, % ATR) | +159,6 | +180,1 (2014-03-07, 2014-02-07, 2013-07-05) | −20,5 | 0,96 | +60,3 / −31,2 | 19 / 21 | 0,86 / 1,76 |
| NQ real 2015-19 | −80 | +357 (2019-06-07, 2019-08-02, 2018-06-01) | −437 | 0,60 | +137 / −84 | 16 / 26 | 1,17 / 0,78 |
| NQ real 2015-19 (normalizado, % ATR) | +1,6 | +179,4 (2019-06-07, 2015-01-09, 2017-11-03) | −177,8 | 0,75 | +60,1 / −31,9 | 16 / 26 | 1,03 / 0,98 |

## Calendario

- **Fuente: fechas oficiales.** Archivo de comunicados *Employment Situation* del BLS (202 fechas, 2010-02 → 2026-12), cruzado con la lista de fechas del release 50 de ALFRED: las 202 coinciden una por una. ALFRED trae 6 fechas más: 2010-01-08 (dato real, anterior al archivo y a los datos) y 5 que no son viernes ni comunicados (2012-12-12, 2013-05-06, 2020-05-11, 2024-01-10, 2024-08-21), que no se usan. Octubre de 2025 no se publicó. No hizo falta el plan B (primer viernes).
- El primer viernes del mes habría estado mal en 17 de 115 meses de 2010-06 → 2019-12 (2010-10-08, 2011-07-08, 2012-03-09, 2013-03-08, 2013-10-22, 2013-11-08, 2014-01-10, 2014-07-03, 2015-01-09, 2015-05-08, 2015-07-02, 2016-01-08, 2016-07-08, 2017-03-10, 2017-12-08, 2018-03-09, 2019-03-08). Es la lista aproximada que usó `news_hist.NFP_1019`.
- La lista de `news.py` (la de `macro.csv`) en 2020-01 → 2026-09: 7 fechas que no son NFP (2020-01-03, 2021-01-10, 2021-10-01, 2022-07-01, 2023-03-03, 2023-12-01, 2025-10-03) y 6 NFP reales que le faltan (2020-01-10, 2021-01-08, 2021-10-08, 2022-07-08, 2023-03-10, 2023-12-08).
- Control contra los datos (rango de la barra de 08:30 ET / ATR, sobre la mediana del mismo minuto en días sin NFP ni CPI del mismo año; acierto = cociente ≥ 2):

| Archivo | Tramo | Fechas con barra | Acierto | Mediana del cociente | Pico del tramo 07:00-10:30 en 08:30 | en 08:30 o 08:31 |
|---|---|---|---|---|---|---|
| `nqdb.npz` | 2010-14 | 54 | 100,0 % | 10,7 | 88,9 % | 94,4 % |
| `nqdb.npz` | 2015-19 | 60 | 98,3 % | 8,4 | 61,7 % | 70,0 % |
| `nqdb.npz` | 2020-23 | 48 | 97,9 % | 6,9 | 72,9 % | 75,0 % |
| `nqdb.npz` | 2024-26 | 33 | 100,0 % | 8,8 | 81,8 % | 81,8 % |
| `nqdb.npz` | verano | 126 | 99,2 % | 8,2 | 76,2 % | 82,5 % |
| `nqdb.npz` | invierno | 69 | 98,6 % | 9,1 | 73,9 % | 75,4 % |
| `nqdb.npz` | todo | 195 | 99,0 % | 8,4 | 75,4 % | 80,0 % |
| `nq_1m.npz` | 2020-23 | 48 | 97,9 % | 6,9 | 68,8 % | 70,8 % |
| `nq_1m.npz` | 2024-26 | 31 | 100,0 % | 8,6 | 71,0 % | 71,0 % |
| `nq_1m.npz` | verano | 50 | 98,0 % | 7,1 | 76,0 % | 76,0 % |
| `nq_1m.npz` | invierno | 29 | 100,0 % | 7,5 | 58,6 % | 62,1 % |
| `nq_1m.npz` | todo | 79 | 98,7 % | 7,2 | 69,6 % | 70,9 % |
| `mnq_fut.npz` | 2024-26 | 32 | 100,0 % | 9,4 | 87,5 % | 87,5 % |
| `mnq_fut.npz` | verano | 20 | 100,0 % | 9,2 | 95,0 % | 95,0 % |
| `mnq_fut.npz` | invierno | 12 | 100,0 % | 11,3 | 75,0 % | 75,0 % |
| `mnq_fut.npz` | todo | 32 | 100,0 % | 9,4 | 87,5 % | 87,5 % |
| `nqhd_long.npz` | 2015-19 | 60 | 95,0 % | 7,3 | 51,7 % | 61,7 % |
| `nqhd_long.npz` | 2020-23 | 45 | 97,8 % | 6,0 | 66,7 % | 68,9 % |
| `nqhd_long.npz` | 2024-26 | 31 | 100,0 % | 8,1 | 67,7 % | 67,7 % |
| `nqhd_long.npz` | verano | 87 | 96,6 % | 7,3 | 60,9 % | 66,7 % |
| `nqhd_long.npz` | invierno | 49 | 98,0 % | 6,9 | 59,2 % | 63,3 % |
| `nqhd_long.npz` | todo | 136 | 97,1 % | 7,2 | 60,3 % | 65,4 % |

Comparación en `nqdb.npz`: oficial 2010-19 acierto 99,1 % (mediana 9,6) contra primer viernes 86,7 % (mediana 7,6); oficial 2020-26 98,8 % contra `news.py` 91,2 %.

Fechas oficiales sin pico (cociente < 2) en `nqdb.npz`: 2 — 2015-03-06 (1,4), 2022-04-01 (1,5). No se sacó ninguna (plan).

## Días con huecos o sesiones cortas

| Período | Fechas oficiales | Operadas | Sin datos ese día | Sin señal (movimiento menor al mínimo) | Barras faltantes entre 08:29 y la entrada | Sesiones cortas |
|---|---|---|---|---|---|---|
| IS · CFD 2020-23 | 48 | 29 | 0 | 19 | ninguna | 2021-04-02 (última barra 09:14, sin señal), 2023-04-07 (última barra 09:15, operada) |
| C24 · CFD 2024-26 | 35 | 26 | 4 | 5 | ninguna | 2025-07-03 (última barra 12:58, operada) |
| REAL · MNQ 2024-26 | 34 | 25 | 3 | 6 | ninguna | 2025-07-03 (última barra 13:14, operada), 2026-04-03 (última barra 09:14, sin señal) |
| NQ real 2010-14 | 59 | 40 | 5 | 14 | ninguna | 2012-04-06 (última barra 09:14, operada), 2014-07-03 (última barra 13:14, operada) |
| NQ real 2015-19 | 60 | 42 | 0 | 18 | ninguna | 2015-04-03 (última barra 09:14, operada) |

Las sesiones cortas operadas cierran en la última barra del día. En `nqdb.npz` (toda la historia) el 30 % de las operaciones sale por tiempo; el resto, por stop u objetivo. ATR mediano de los días operados: 35 puntos en 2010-14 y 357 en 2024-26.

## Horario de verano

Los datos se convierten a hora de Nueva York con la base de zonas horarias (`America/New_York`); el dato sale siempre 08:30 ET. El pico cae en la barra de 08:30 en verano y en invierno (tabla de arriba). Resultado de la celda por tramo del año (`nqdb.npz`):

| Tramo | 2010-19 n · PF USD | 2010-19 PF normalizado | 2020-26 n · PF USD |
|---|---|---|---|
| Verano | 55 · 1,14 | 1,12 | 38 · 1,19 |
| Invierno | 27 · 0,77 | 1,15 | 18 · 2,65 |

## Autotests

- **A. Reproducción de `macro.csv`** (lista de `news.py`): idéntica — IS n 28 (csv 28), PF 1,740 (csv 1,740), promedio 47,9 (csv 47,9); C24 n 26 (csv 26), PF 1,142 (csv 1,142), promedio 15,8 (csv 15,8); REAL n 25 (csv 25), PF 1,042 (csv 1,042), promedio 5,0 (csv 5,0).
- **B. Lookahead:** 312 señales en los cuatro archivos (nq_1m.npz 55, mnq_fut.npz 26, nqdb.npz 138, nqhd_long.npz 93). Para cada una, el ATR recalculado con `ict.day_levels` sobre los datos cortados en la barra de señal, la señal recalculada por una función aparte que solo recibe esos datos, y `gen()` con las 3.000 barras posteriores envenenadas: **0 diferencias**.
- **C. Máquina de estados independiente** (barra por barra; decide con barras anteriores y la apertura de la actual) contra `core.run_events`, cuatro archivos × tres niveles de slippage: 936 operaciones comparadas, **0 diferencias** (barra de entrada, barra de salida, dirección y puntos).

## Lo que este experimento no probó

- De las 144 celdas de fade de NFP de `macro.csv`, 38 tienen PF ≥ 1,2 en los tres períodos (la lectura previa): 16 con W 5, 1 con W 15 y 21 con W 30. Son dos familias con perfiles opuestos. Mediana del PF en IS / C24 / REAL: W 5 → 1,47 / 1,07 / 1,08; W 30 → 1,14 / 2,54 / 2,35. El fade temprano es fuerte en IS y flojo después; el fade de las 09:00 es flojo en IS y fuerte en 2024-26.
- Las 12 celdas "W 30, salida 09:29" tienen en IS un PF mediano de 1,39 (entre 0,92 y 1,68); la mejor queda en el puesto 15 de 144. Con el protocolo (se elige solo en IS) esa familia no sale elegida: su atractivo viene de C24 y REAL, que ya estaban mirados.
- **Esa familia no se corrió sobre 2010-19.** Fue a propósito: mirarla ahora, después de que la celda pre-registrada falló, sería un segundo intento sobre los únicos datos nunca vistos. Si se quiere probar, va con su propio pre-registro (por ejemplo, la misma regla restringida a W 30, o la única celda W 30 del grupo: x 0, k 0,30, R 1, salida 09:29) y contando que es el segundo test sobre 2010-19. El antecedente del 14-oct (CPI09 en días de NFP, entrada 09:30, primeros viernes: 2015-19 PF 0,6-0,9) no la favorece.

## Dudas y límites

- **Muestra chica.** 26 y 25 operaciones en C24 y REAL, 40 y 42 en las mitades de 2010-19 (el filtro de movimiento mínimo deja sin señal a 28 % de los NFP con datos). Con esas muestras un PF de 1,0-1,3 no se distingue de cero. C24 y REAL son los mismos días de mercado: una sola comprobación.
- **Concentración.** En C24 el neto (+410) es menor que lo que aportan los 3 mejores días (+1.847); sin ellos el PF es 0,50 (REAL: 0,42). En 2010-14 pasa lo mismo: sin los 3 mejores días el PF normalizado baja de 1,30 a 0,96.
- **Filo de navaja en el minuto de entrada.** Entrando entre 08:33 y 08:45 el PF de C24 / REAL va de 0,38 a 1,48 sin ningún orden; en IS todos los minutos dan PF ≥ 1,79. Es la firma de un efecto que existió en 2021-23 y de ruido en el resto.
- **No es propio del NFP.** La misma celda en los días sin NFP (otros datos de las 08:30 que mueven 0,1 × ATR en 5 minutos) da PF 1,42 en C24 y 1,40 en REAL con n ≈ 97, y 0,73 en IS: el signo se invierte entre períodos igual que en CPI (el fade temprano de CPI pierde en 2020-23 y gana en 2024-26).
- **Fills.** La entrada es una orden a mercado a las 08:35 de un día de NFP. El modelo cobra 1 tick; el estrés (5 ticks por lado) deja el PF de REAL en 1,01. En 2010-19 el costo fijo en USD pesa mucho más contra el ATR (ATR mediano 35 puntos): por eso la condición 3 se lee con costo normalizado; la lectura en USD da lo mismo.
- **La elección usó el calendario defectuoso de `news.py`**: en IS, 6 de sus fechas no eran NFP y le faltaban 6 verdaderas. No se rehízo la grilla con el calendario oficial: habría sido otra elección.
- **Horario de verano:** sin problema. En `nqdb.npz` el pico de las 08:30 aparece en el 99,2 % de las fechas oficiales de verano y en el 98,6 % de las de invierno; con una hora corrida no aparecería.
- **Datos:** ninguna fecha oficial tiene barras faltantes entre 08:29 y la entrada. NFP operados en Viernes Santo, con la sesión cortada a las 09:15 y cierre forzado en la última barra: 2012-04-06, 2015-04-03, 2023-04-07. `nqdb.npz` empieza el 2010-06-07: la primera mitad son 4 años y medio, y el ATR lleva 19 sesiones de calentamiento en la primera operación (2010-07-02). Dos fechas oficiales no muestran pico en la barra de 08:30 en futuros: 2015-03-06 (la reacción aparece en las barras de 08:31-08:32) y 2022-04-01 (reacción chica). Se dejaron en la lista (plan) y ninguna de las dos dio señal.
- **No se midió** el efecto en el portafolio (la posición puede seguir abierta hasta las 11:00 y cruzarse con ORB, MOM11 y los demás): no corresponde con un descartado.

Corrida: 47 s. Comparaciones múltiples: la celda sale de 144 celdas de fade de NFP dentro de las 936 de `macro.csv`.
