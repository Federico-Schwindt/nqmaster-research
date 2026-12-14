# Experimento 19: cuenta propia de $1.000 contra la plaza prop — 2026-12-12

Regla pre-registrada: `docs/PLAN_2026-12-12_exp19_capital_propio.md` (commit `67e6655`, antes de calcular). Script: `research/mine/exp19_own_capital.py`. Salida: `research/mine/exp19_own_capital.json`. Caja inicial $1.000, 252 días hábiles, 1.000 caminos por período y por edge, los mismos del experimento 12; todas las rutas corren sobre el mismo camino. Cada celda es arranques 2020-22 / 2023-26 (T1 / T2). Montos en USD. Siempre los tres casos: edge completo, −35 % y cero. Nada de esto promete ingresos.

## Veredicto

**Por la regla pre-registrada: complementario (condicional).** En la práctica no cambia nada hoy: los primeros $1.000 siguen yendo a la plaza prop y el runbook no se toca.

- **La cuenta propia sola no es elegible.** Con $1.000 y 1 MNQ por entrada (O1), con −35 % de edge la ruta se queda sin plata en el 71,8 / 78,2 % de los caminos a 12 meses (tope de la regla: 25 %; plaza prop: 6,8 / 15,7 %) y la mediana del neto es −452 / −472 contra 4.750 / 3.796. Con el edge completo quiebra el 47,3 / 63,5 % (tope: 10 %; plaza prop: 0,4 / 2,2 %). Con edge cero quiebra el 98,4 / 98,1 % contra 63,2 / 72,1 %. La variante que junta colchón antes de retirar (O2) es peor en todo con −35 %.
- **Lo único que hace mejor es cobrar antes.** P(retirar los primeros $500 en 44 días hábiles o menos) con −35 %: 54,3 / 56,8 % contra 45,9 / 44,7 %; entre los que cobran, el día mediano del primer retiro es 4 / 4 contra 45 / 44. Con el edge completo la diferencia es chica (70,5 / 66,1 % contra 71,2 / 62,6 %) y con edge cero es donde más se nota (34,9 / 36,1 % contra 18,4 / 20,2 %): la cuenta propia cobra rápido porque no tiene que pasar una evaluación, no porque gane más. Ese retiro no saca la plata del riesgo: los $1.000 siguen en la cuenta, que se detiene por margen al menos una vez en todos los caminos, también con el edge completo (5,2 / 5,3 paradas por año con −35 %; en cada una quedan en promedio $269 / 249 de los $1.000).
- **El único candidato que pasa la regla es el híbrido H3:** empezar con la plaza prop y, cuando el bolsillo llega a $2.000, abrir la cuenta propia con $1.000 de los cobros. Hasta el primer cobro es idéntico a la plaza prop (misma P(primer cobro ≤ 44 d)). Con −35 %: neto mediano 8.803 / 5.092 contra 4.750 / 3.796; P(ruina) 6,8 / 16,2 % contra 6,8 / 15,7 %. Pasa en T1 por la vía «deja más» y confirma en T2 por la misma vía.
- **Es condicional (punto 6 de la regla):** el cambio no se sostiene en 2 de las 3 lecturas adversas. Umbral estricto, margen $100: H3 deja 5.036 / 2.272 contra 4.750 / 3.796 (el +10 % que pide la regla es 5.225 / 4.176) → no se sostiene; costos fijos $50 por mes: H3 deja 7.974 / 4.477 contra 4.750 / 3.796 (el +10 % que pide la regla es 5.225 / 4.176) → se sostiene; retiro $30 y depósito $40: H3 deja 7.621 / 4.068 contra 4.750 / 3.796 (el +10 % que pide la regla es 5.225 / 4.176) → no se sostiene. Con el umbral estricto (margen para los 7 contratos que el set puede llegar a tener, $750 siempre que hay posición) H3 deja menos que la plaza sola en T2. Por la regla, el runbook no se toca hasta confirmar con el bróker cómo calcula el margen y cuánto cuestan depósitos y retiros.
- **El resultado es frágil a la elección en T1.** En 6 de las 8 lecturas de sensibilidad la regla da «sin cambio»; en 2 de ellas (margen $50 y costos fijos $0, las dos favorables a la cuenta propia) porque en T1 elige a H2 por cobrar antes, y H2 no confirma. H3 mirado solo pasa T1 y confirma T2 en 5 de las 9 lecturas. En la lectura principal H2 queda afuera en T1 por la mediana del neto (2.310 contra el mínimo de 4.275); con $12 menos de costo fijo por mes habría sido el elegido y el veredicto habría sido «sin cambio».
- **Qué compra H3: más exposición al mismo edge, pagada con cobros.** No diversifica (la cuenta propia y la prop operan los mismos trades el mismo día). Gana si el edge existe y pierde si no. Con edge cero la media del neto es −146 / −425 contra 104 / −172 y la ruina 66,0 / 76,6 % contra 63,2 / 72,1 %. Con −35 % sube P(año en pérdida) a 12,0 / 25,3 % contra 9,6 / 20,5 % y el p10 del neto queda en −303 / −979 contra 60 / −979. La cuenta propia que abre se detiene por margen 7,1 / 7,3 veces por año en promedio. La vía «deja más» que escribí mira la mediana y la P(ruina), no esa cola: es una debilidad de la regla.
- **Prender la estrategia tal cual (`Contracts = 1` codificado, hasta 11 MNQ abiertos) en una cuenta de $1.000 es peor** (informativo): con −35 % quiebra el 83,7 / 89,1 % y con el edge completo el 61,9 / 75,0 %.

Los tres casos, lectura principal (T1 / T2):

| | Edge completo | Edge −35 % | Edge cero |
|---|---|---|---|
| P(primer cobro ≤ 44 d), plaza prop | 71,2 / 62,6 % | 45,9 / 44,7 % | 18,4 / 20,2 % |
| P(primer cobro ≤ 44 d), cuenta propia sola (O1) | 70,5 / 66,1 % | 54,3 / 56,8 % | 34,9 / 36,1 % |
| P(primer cobro ≤ 44 d), híbrido H3 | 71,2 / 62,6 % | 45,9 / 44,7 % | 18,4 / 20,2 % |
| P(ruina de la ruta a 12 meses), plaza prop | 0,4 / 2,2 % | 6,8 / 15,7 % | 63,2 / 72,1 % |
| P(ruina de la ruta a 12 meses), cuenta propia sola (O1) | 47,3 / 63,5 % | 71,8 / 78,2 % | 98,4 / 98,1 % |
| P(ruina de la ruta a 12 meses), híbrido H3 | 0,4 / 2,3 % | 6,8 / 16,2 % | 66,0 / 76,6 % |
| Neto a 12 meses, mediana, plaza prop | 8.767 / 7.149 | 4.750 / 3.796 | −979 / −979 |
| Neto a 12 meses, mediana, cuenta propia sola (O1) | 8.808 / −239 | −452 / −472 | −669 / −678 |
| Neto a 12 meses, mediana, híbrido H3 | 21.995 / 16.147 | 8.803 / 5.092 | −979 / −979 |
| Neto a 12 meses, p10, plaza prop | 4.763 / 2.724 | 60 / −979 | −979 / −979 |
| Neto a 12 meses, p10, cuenta propia sola (O1) | −784 / −798 | −849 / −858 | −885 / −881 |
| Neto a 12 meses, p10, híbrido H3 | 9.413 / 1.513 | −303 / −979 | −979 / −979 |
| Neto a 12 meses, media, plaza prop | 8.744 / 6.973 | 4.775 / 3.692 | 104 / −172 |
| Neto a 12 meses, media, cuenta propia sola (O1) | 10.126 / 6.131 | 3.452 / 2.312 | −506 / −484 |
| Neto a 12 meses, media, híbrido H3 | 22.013 / 16.330 | 9.986 / 7.171 | −146 / −425 |

## Las rutas, caso por caso (lectura principal)

Lectura principal: margen intradía $100 por MNQ, datos de mercado $12 por mes, retiros sin costo. «Cobro» es plata que llega al bolsillo: un retiro de $500 de la cuenta propia o un payout de la prop. «Ruina de la ruta»: no puede seguir con su propia plata (definición abajo). «Alguna parada»: la cuenta propia se detuvo por margen al menos una vez.

### Edge completo

| Ruta | Primer cobro ≤ 44 d | Día mediano del primer cobro | $1.000 cobrados ≤ 44 d | Día mediano de los $1.000 | Ruina de la ruta a 12 m | Alguna parada por margen | Neto 12 m (mediana) | Neto 12 m (p10) | Año en pérdida |
|---|---|---|---|---|---|---|---|---|---|
| P0 · plaza prop (experimento 12) | 71,2 / 62,6 % | 31 / 35 | 40,8 / 34,1 % | 50 / 59 | 0,4 / 2,2 % | — | 8.767 / 7.149 | 4.763 / 2.724 | 0,6 / 2,9 % |
| O1 · cuenta propia, base 1.000 | 70,5 / 66,1 % | 4 / 4 | 59,8 / 50,2 % | 8 / 6 | 47,3 / 63,5 % | 100,0 / 100,0 % | 8.808 / −239 | −784 / −798 | 47,3 / 63,5 % |
| O2 · cuenta propia, base 2.000 | 62,1 / 53,4 % | 14 / 12 | 56,4 / 48,3 % | 21 / 17 | 36,5 / 52,3 % | 78,5 / 95,7 % | 15.713 / −276 | −790 / −825 | 36,5 / 52,3 % |
| H1 · propia primero, evals con ganancias | 85,6 / 77,5 % | 8 / 6 | 72,8 / 63,2 % | 15 / 17 | 8,6 / 22,6 % | 100,0 / 100,0 % | 24.524 / 17.471 | 6.049 / −962 | 9,0 / 24,4 % |
| H2 · repartir 500 / 500 | 78,0 / 71,0 % | 24 / 25 | 59,2 / 51,5 % | 38 / 39 | 1,0 / 8,4 % | 100,0 / 100,0 % | 16.916 / 11.281 | 5.296 / −714 | 4,1 / 16,2 % |
| H3 · prop primero, propia con cobros | 71,2 / 62,6 % | 31 / 35 | 40,8 / 34,1 % | 50 / 59 | 0,4 / 2,3 % | 99,2 / 95,6 % | 21.995 / 16.147 | 9.413 / 1.513 | 0,8 / 3,9 % |
| O1c · informativo: `Contracts = 1` codificado | 58,3 / 55,5 % | 3 / 3 | 47,4 / 45,1 % | 6 / 5 | 61,9 / 75,0 % | 100,0 / 100,0 % | −248 / −403 | −701 / −767 | 61,9 / 75,0 % |

| Ruta | Cobro ≤ 22 d | Cobro ≤ 66 d | Cobra en 12 m | Neto (media) | Neto (p90) | Pierde $500 o más | Paradas por año | Resto medio en la parada | Evals por año | Cuentas propias abiertas | Le gana a P0 | Pierde contra P0 | Diferencia mediana contra P0 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P0 · plaza prop (experimento 12) | 33,3 / 26,1 % | 86,4 / 80,7 % | 99,7 / 98,1 % | 8.744 / 6.973 | 12.585 / 11.297 | 0,4 / 2,3 % | — | — | 9,2 / 12,2 | — | — | — | — |
| O1 · cuenta propia, base 1.000 | 68,6 / 66,0 % | 70,6 / 66,1 % | 70,6 / 66,1 % | 10.126 / 6.131 | 25.732 / 21.157 | 28,3 / 36,5 % | 5,8 / 6,4 | 296 / 260 | 0,0 / 0,0 | 6,3 / 6,7 | 52,8 / 38,5 % | 47,2 / 61,5 % | 3.022 / −4.389 |
| O2 · cuenta propia, base 2.000 | 49,1 / 42,5 % | 64,8 / 55,0 % | 65,6 / 55,1 % | 13.224 / 8.949 | 28.178 / 24.798 | 31,4 / 44,8 % | 1,1 / 2,2 | 290 / 248 | 0,0 / 0,0 | 1,8 / 2,7 | 63,9 / 49,3 % | 36,1 / 50,7 % | 8.128 / −688 |
| H1 · propia primero, evals con ganancias | 69,9 / 66,5 % | 90,1 / 82,1 % | 92,0 / 83,7 % | 23.553 / 16.022 | 38.335 / 32.648 | 8,8 / 23,9 % | 8,7 / 10,8 | 293 / 258 | 8,5 / 9,9 | 9,6 / 11,5 | 91,3 / 75,6 % | 8,7 / 24,4 % | 15.661 / 10.559 |
| H2 · repartir 500 / 500 | 48,7 / 43,0 % | 90,0 / 84,9 % | 99,1 / 95,0 % | 17.080 / 11.880 | 29.318 / 24.469 | 1,7 / 12,0 % | 44,8 / 41,9 | 257 / 222 | 9,1 / 11,7 | 45,5 / 42,5 | 88,8 / 73,3 % | 11,2 / 26,7 % | 7.820 / 4.300 |
| H3 · prop primero, propia con cobros | 33,3 / 26,1 % | 86,4 / 80,7 % | 99,7 / 98,1 % | 22.013 / 16.330 | 34.972 / 29.413 | 0,4 / 2,5 % | 7,5 / 9,6 | 295 / 259 | 9,2 / 12,2 | 8,4 / 10,4 | 96,1 / 86,5 % | 3,2 / 9,7 % | 12.972 / 9.275 |
| O1c · informativo: `Contracts = 1` codificado | 58,1 / 55,5 % | 58,3 / 55,5 % | 58,3 / 55,5 % | 8.348 / 4.107 | 27.276 / 19.329 | 30,8 / 41,7 % | 8,3 / 8,6 | 407 / 360 | 0,0 / 0,0 | 8,6 / 8,8 | 38,5 / 26,7 % | 61,5 / 73,3 % | −6.234 / −5.535 |

### Edge −35 %

| Ruta | Primer cobro ≤ 44 d | Día mediano del primer cobro | $1.000 cobrados ≤ 44 d | Día mediano de los $1.000 | Ruina de la ruta a 12 m | Alguna parada por margen | Neto 12 m (mediana) | Neto 12 m (p10) | Año en pérdida |
|---|---|---|---|---|---|---|---|---|---|
| P0 · plaza prop (experimento 12) | 45,9 / 44,7 % | 45 / 44 | 20,0 / 19,9 % | 74 / 73 | 6,8 / 15,7 % | — | 4.750 / 3.796 | 60 / −979 | 9,6 / 20,5 % |
| O1 · cuenta propia, base 1.000 | 54,3 / 56,8 % | 4 / 4 | 43,1 / 41,5 % | 8 / 6 | 71,8 / 78,2 % | 100,0 / 100,0 % | −452 / −472 | −849 / −858 | 71,8 / 78,2 % |
| O2 · cuenta propia, base 2.000 | 41,5 / 39,7 % | 14 / 11 | 36,0 / 33,6 % | 20 / 17 | 62,5 / 71,8 % | 96,6 / 99,3 % | −576 / −632 | −875 / −880 | 62,5 / 71,8 % |
| H1 · propia primero, evals con ganancias | 67,8 / 65,4 % | 8 / 6 | 52,1 / 49,4 % | 18 / 13 | 36,0 / 49,0 % | 100,0 / 100,0 % | 7.224 / −749 | −972 / −979 | 40,0 / 53,6 % |
| H2 · repartir 500 / 500 | 53,9 / 53,6 % | 35 / 32 | 33,7 / 31,8 % | 56 / 54 | 17,7 / 36,0 % | 100,0 / 100,0 % | 2.310 / −295 | −940 / −976 | 39,3 / 55,7 % |
| H3 · prop primero, propia con cobros | 45,9 / 44,7 % | 45 / 44 | 20,0 / 19,9 % | 74 / 73 | 6,8 / 16,2 % | 86,3 / 76,4 % | 8.803 / 5.092 | −303 / −979 | 12,0 / 25,3 % |
| O1c · informativo: `Contracts = 1` codificado | 41,4 / 47,6 % | 3 / 3 | 29,4 / 34,1 % | 5 / 5 | 83,7 / 89,1 % | 100,0 / 100,0 % | −481 / −490 | −794 / −800 | 83,7 / 89,1 % |

| Ruta | Cobro ≤ 22 d | Cobro ≤ 66 d | Cobra en 12 m | Neto (media) | Neto (p90) | Pierde $500 o más | Paradas por año | Resto medio en la parada | Evals por año | Cuentas propias abiertas | Le gana a P0 | Pierde contra P0 | Diferencia mediana contra P0 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P0 · plaza prop (experimento 12) | 18,8 / 15,5 % | 65,6 / 62,1 % | 93,8 / 87,5 % | 4.775 / 3.692 | 8.823 / 8.121 | 7,8 / 17,3 % | — | — | 12,3 / 14,7 | — | — | — | — |
| O1 · cuenta propia, base 1.000 | 53,9 / 55,6 % | 54,3 / 56,9 % | 54,3 / 56,9 % | 3.452 / 2.312 | 15.727 / 12.347 | 45,5 / 48,1 % | 5,2 / 5,3 | 269 / 249 | 0,0 / 0,0 | 5,4 / 5,5 | 34,7 / 37,6 % | 65,3 / 62,4 % | −3.503 / −2.686 |
| O2 · cuenta propia, base 2.000 | 30,4 / 31,7 % | 43,0 / 40,5 % | 43,8 / 40,5 % | 5.241 / 3.489 | 18.884 / 16.094 | 51,8 / 62,2 % | 1,8 / 2,4 | 269 / 236 | 0,0 / 0,0 | 2,2 / 2,7 | 43,7 / 43,4 % | 56,3 / 56,6 % | −1.832 / −1.415 |
| H1 · propia primero, evals con ganancias | 56,4 / 56,3 % | 72,5 / 69,4 % | 74,9 / 70,5 % | 9.251 / 6.397 | 24.819 / 21.456 | 39,0 / 51,2 % | 8,4 / 8,6 | 268 / 250 | 9,1 / 9,9 | 9,0 / 9,0 | 61,4 / 53,9 % | 38,6 / 46,1 % | 2.927 / 16 |
| H2 · repartir 500 / 500 | 32,8 / 29,2 % | 70,7 / 67,5 % | 89,3 / 80,7 % | 4.845 / 2.777 | 14.528 / 11.218 | 25,0 / 45,1 % | 34,1 / 27,8 | 244 / 222 | 11,4 / 12,8 | 34,5 / 28,1 | 38,6 / 35,1 % | 61,4 / 64,9 % | −965 / −914 |
| H3 · prop primero, propia con cobros | 18,8 / 15,5 % | 65,6 / 62,1 % | 93,8 / 87,5 % | 9.986 / 7.171 | 22.326 / 19.247 | 8,1 / 18,5 % | 7,1 / 7,3 | 268 / 250 | 12,3 / 14,7 | 7,8 / 7,8 | 67,6 / 55,4 % | 19,6 / 22,3 % | 3.779 / 1.188 |
| O1c · informativo: `Contracts = 1` codificado | 41,1 / 47,5 % | 41,4 / 47,6 % | 41,4 / 47,6 % | 1.988 / 830 | 12.017 / 3.891 | 46,2 / 47,4 % | 5,9 / 5,6 | 393 / 347 | 0,0 / 0,0 | 6,0 / 5,7 | 23,0 / 27,4 % | 77,0 / 72,6 % | −4.335 / −3.559 |

### Edge cero

| Ruta | Primer cobro ≤ 44 d | Día mediano del primer cobro | $1.000 cobrados ≤ 44 d | Día mediano de los $1.000 | Ruina de la ruta a 12 m | Alguna parada por margen | Neto 12 m (mediana) | Neto 12 m (p10) | Año en pérdida |
|---|---|---|---|---|---|---|---|---|---|
| P0 · plaza prop (experimento 12) | 18,4 / 20,2 % | 56 / 48 | 5,9 / 7,7 % | 88 / 67 | 63,2 / 72,1 % | — | −979 / −979 | −979 / −979 | 69,9 / 77,0 % |
| O1 · cuenta propia, base 1.000 | 34,9 / 36,1 % | 4 / 3 | 22,2 / 23,1 % | 6 / 5 | 98,4 / 98,1 % | 100,0 / 100,0 % | −669 / −678 | −885 / −881 | 98,5 / 98,1 % |
| O2 · cuenta propia, base 2.000 | 18,3 / 20,2 % | 8 / 9 | 15,5 / 14,6 % | 12 / 11 | 94,8 / 96,4 % | 100,0 / 100,0 % | −712 / −714 | −889 / −888 | 94,8 / 96,4 % |
| H1 · propia primero, evals con ganancias | 39,8 / 38,5 % | 5 / 5 | 23,5 / 25,8 % | 9 / 8 | 91,2 / 93,1 % | 100,0 / 100,0 % | −955 / −957 | −987 / −988 | 94,5 / 95,6 % |
| H2 · repartir 500 / 500 | 26,1 / 27,0 % | 34 / 27 | 11,3 / 14,1 % | 58 / 38 | 87,2 / 94,0 % | 100,0 / 100,0 % | −941 / −948 | −993 / −994 | 97,3 / 99,3 % |
| H3 · prop primero, propia con cobros | 18,4 / 20,2 % | 56 / 48 | 5,9 / 7,7 % | 88 / 67 | 66,0 / 76,6 % | 30,3 / 24,6 % | −979 / −979 | −979 / −979 | 79,7 / 87,8 % |
| O1c · informativo: `Contracts = 1` codificado | 24,3 / 28,0 % | 2 / 2 | 15,3 / 17,3 % | 4 / 4 | 99,7 / 100,0 % | 100,0 / 100,0 % | −602 / −614 | −877 / −878 | 99,7 / 100,0 % |

| Ruta | Cobro ≤ 22 d | Cobro ≤ 66 d | Cobra en 12 m | Neto (media) | Neto (p90) | Pierde $500 o más | Paradas por año | Resto medio en la parada | Evals por año | Cuentas propias abiertas | Le gana a P0 | Pierde contra P0 | Diferencia mediana contra P0 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P0 · plaza prop (experimento 12) | 7,1 / 8,6 % | 31,1 / 31,2 % | 48,9 / 43,3 % | 104 / −172 | 2.966 / 2.394 | 66,4 / 74,8 % | — | — | 15,1 / 15,7 | — | — | — | — |
| O1 · cuenta propia, base 1.000 | 34,6 / 35,6 % | 34,9 / 36,1 % | 34,9 / 36,1 % | −506 / −484 | −164 / −165 | 70,6 / 67,8 % | 2,4 / 2,5 | 243 / 242 | 0,0 / 0,0 | 2,4 / 2,5 | 66,5 / 75,2 % | 33,5 / 24,8 % | 179 / 200 |
| O2 · cuenta propia, base 2.000 | 15,6 / 18,1 % | 18,4 / 20,5 % | 18,5 / 20,5 % | −242 / −410 | −275 / −252 | 81,2 / 80,0 % | 1,8 / 1,9 | 244 / 240 | 0,0 / 0,0 | 1,9 / 1,9 | 68,1 / 76,0 % | 31,9 / 24,0 % | 171 / 178 |
| H1 · propia primero, evals con ganancias | 36,2 / 35,2 % | 40,9 / 39,4 % | 41,1 / 39,4 % | −480 / −569 | −914 / −913 | 93,3 / 94,6 % | 3,3 / 3,3 | 242 / 243 | 6,4 / 6,6 | 3,3 / 3,4 | 51,8 / 57,2 % | 48,2 / 42,8 % | 3 / 9 |
| H2 · repartir 500 / 500 | 16,1 / 17,0 % | 36,5 / 34,6 % | 42,0 / 37,6 % | −816 / −917 | −739 / −913 | 93,5 / 97,1 % | 6,6 / 5,0 | 218 / 202 | 10,4 / 9,9 | 6,6 / 5,0 | 42,2 / 47,4 % | 57,8 / 52,6 % | −9 / −4 |
| H3 · prop primero, propia con cobros | 7,1 / 8,6 % | 31,1 / 31,2 % | 48,9 / 43,3 % | −146 / −425 | 782 / 284 | 72,1 / 81,6 % | 1,9 / 1,7 | 245 / 241 | 15,0 / 15,4 | 2,0 / 1,8 | 5,2 / 4,4 % | 25,1 / 20,3 % | 0 / 0 |
| O1c · informativo: `Contracts = 1` codificado | 24,3 / 28,0 % | 24,3 / 28,0 % | 24,3 / 28,0 % | −562 / −584 | −206 / −197 | 66,7 / 67,6 % | 1,9 / 1,7 | 343 / 302 | 0,0 / 0,0 | 1,9 / 1,7 | 65,2 / 73,2 % | 34,8 / 26,8 % | 198 / 210 |

«Le gana a P0» y «pierde contra P0» comparan el neto a 12 meses camino por camino (lo que falta para 100 % son empates). El peor neto de un camino de O1 es −1.087: la cuenta puede quedar debiéndole al bróker.

## La regla, punto por punto (lectura principal, −35 %)

Base P0: P(primer cobro ≤ 44 d) 45,9 / 44,7 %, neto mediano 4.750 / 3.796, P(ruina) 6,8 / 15,7 %.

| Candidato | P(ruina) −35 % | P(ruina) edge completo | Neto mediano −35 % | P(primer cobro ≤ 44 d) −35 % | Elegible T1 / T2 | «Cobra antes» T1 / T2 | «Deja más» T1 / T2 | Pasa T1 | Confirma T2 |
|---|---|---|---|---|---|---|---|---|---|
| O1 · cuenta propia, base 1.000 | 71,8 / 78,2 % | 47,3 / 63,5 % | −452 / −472 | 54,3 / 56,8 % | no / no | no / no | no / no | no | no |
| O2 · cuenta propia, base 2.000 | 62,5 / 71,8 % | 36,5 / 52,3 % | −576 / −632 | 41,5 / 39,7 % | no / no | no / no | no / no | no | no |
| H1 · propia primero, evals con ganancias | 36,0 / 49,0 % | 8,6 / 22,6 % | 7.224 / −749 | 67,8 / 65,4 % | no / no | sí / no | no / no | no | no |
| H2 · repartir 500 / 500 | 17,7 / 36,0 % | 1,0 / 8,4 % | 2.310 / −295 | 53,9 / 53,6 % | sí / no | no / no | no / no | no | no |
| H3 · prop primero, propia con cobros | 6,8 / 16,2 % | 0,4 / 2,3 % | 8.803 / 5.092 | 45,9 / 44,7 % | sí / sí | no / no | sí / sí | sí | sí |

Elegido en T1: H3 (pasan T1: H3). Confirma en T2: sí. Veredicto de la lectura principal: **complementario**. La cuenta propia sola contra la plaza prop, con −35 %: O1 es mejor en una cosa y peor en otra (cobra antes, deja menos y quiebra más); O2 es peor en todo.

H1 cobra antes que nadie pero no es elegible por la ruina; H2 es elegible en T1 y no mejora por ninguna de las dos vías (su cuenta de $500 se detiene a los pocos días de cada apertura: 34,1 / 27,8 paradas por año con 34,5 / 28,1 cuentas abiertas).

## Lecturas de sensibilidad (−35 %)

| Lectura | O1: P(ruina) | O1: P(primer cobro ≤ 44 d) | O1: neto mediano | P0: neto mediano | H3: neto mediano | H3: P(ruina) | P0: P(ruina) | Regla en esa lectura | H3 solo: pasa T1 y confirma T2 |
|---|---|---|---|---|---|---|---|---|---|
| Principal: margen $100, datos $12 por mes | 71,8 / 78,2 % | 54,3 / 56,8 % | −452 / −472 | 4.750 / 3.796 | 8.803 / 5.092 | 6,8 / 16,2 % | 6,8 / 15,7 % | complementario (elige H3) | sí |
| Margen $50 | 65,4 / 72,1 % | 62,2 / 64,0 % | −402 / −426 | 4.750 / 3.796 | 9.098 / 5.934 | 6,9 / 16,2 % | 6,8 / 15,7 % | sin cambio (elige H2) | sí |
| Umbral estricto, margen $100 (adversa) | 91,9 / 96,0 % | 24,7 / 23,1 % | −281 / −282 | 4.750 / 3.796 | 5.036 / 2.272 | 6,8 / 15,7 % | 6,8 / 15,7 % | sin cambio (elige H1) | no |
| Umbral estricto, margen $50 | 74,9 / 82,7 % | 51,8 / 52,6 % | −473 / −473 | 4.750 / 3.796 | 8.970 / 4.066 | 6,8 / 16,2 % | 6,8 / 15,7 % | sin cambio (elige H3) | no |
| Costos fijos $0 | 71,2 / 76,7 % | 55,0 / 57,6 % | −414 / −412 | 4.750 / 3.796 | 9.000 / 5.311 | 6,8 / 16,3 % | 6,8 / 15,7 % | sin cambio (elige H2) | sí |
| Costos fijos $50 por mes (adversa) | 74,9 / 79,5 % | 51,8 / 54,8 % | −493 / −494 | 4.750 / 3.796 | 7.974 / 4.477 | 6,8 / 16,1 % | 6,8 / 15,7 % | complementario (elige H3) | sí |
| Retiro $30 y depósito $40 (adversa) | 75,6 / 81,3 % | 51,6 / 54,8 % | −531 / −525 | 4.750 / 3.796 | 7.621 / 4.068 | 6,8 / 16,1 % | 6,8 / 15,7 % | sin cambio (elige H3) | no |
| Costos B: sin el tick extra, las dos rutas | 68,8 / 76,6 % | 55,4 / 58,4 % | −422 / −402 | 5.074 / 4.031 | 9.921 / 6.405 | 5,1 / 13,6 % | 5,1 / 13,2 % | complementario (elige H3) | sí |
| Historia contigua, sin bootstrap | 74,2 / 85,4 % | 53,9 / 57,7 % | −479 / −494 | 4.139 / 4.301 | 6.068 / 8.065 | 0,0 / 43,1 % | 0,0 / 42,3 % | sin cambio (elige H3) | no |

La conclusión sobre la cuenta propia sola no depende de la lectura: con −35 % la ruina de O1 va de 65,4 % a 96,0 % en todas, siempre muy por encima del tope de 25 %. La del híbrido sí depende: con el umbral estricto de $100 H3 no pasa T1 y en T2 deja menos que la plaza sola. La historia contigua (89 y 137 ventanas, muy solapadas) no confirma a H3 porque en T2 ni la propia plaza prop cumple el tope de ruina (42,3 %). En la lectura con umbral estricto de $100 la regla elige a H1 en T1 porque su cuenta propia se detiene casi enseguida, deja unos $719 en el bolsillo y la ruta sigue como una plaza prop con menos caja; no confirma.

**Error de Monte Carlo de la comparación que decide** (mediana del neto de H3 dividida por la de P0, −35 %; la regla pide ≥ 1,10). Remuestreo de los mismos caminos de a pares; mide el ruido de simular 1.000 caminos, no la incertidumbre sobre el edge.

| Lectura | Razón T1 (intervalo de 90 %) | Remuestreos con razón ≥ 1,10, T1 | Razón T2 (intervalo de 90 %) | Remuestreos con razón ≥ 1,10, T2 | Remuestreos con razón ≥ 1,00, T2 |
|---|---|---|---|---|---|
| Principal: margen $100, datos $12 por mes | 1,85 (1,71 a 1,91) | 100 % | 1,34 (1,21 a 1,50) | 99 % | 100 % |
| Umbral estricto, margen $100 (adversa) | 1,06 (0,95 a 1,14) | 20 % | 0,60 (0,45 a 0,71) | 0 % | 0 % |
| Umbral estricto, margen $50 | 1,89 (1,73 a 1,97) | 100 % | 1,07 (0,94 a 1,26) | 48 % | 87 % |
| Costos fijos $50 por mes (adversa) | 1,68 (1,57 a 1,79) | 100 % | 1,18 (1,03 a 1,33) | 82 % | 97 % |
| Retiro $30 y depósito $40 (adversa) | 1,60 (1,47 a 1,67) | 100 % | 1,07 (0,93 a 1,24) | 40 % | 73 % |

En la lectura principal el error estándar de la mediana de H3 es $391 / $431 y el de la diferencia de medianas $312 / $350. Donde la razón de T2 queda cerca de 1,10 (umbral estricto de $50, retiros con costo), que confirme o no es ruido de simulación; con el umbral estricto de $100 no lo es.

## Qué pasa en una parada (O1, lectura principal, primera parada de cada camino)

| Caso | Caminos con parada | Día mediano | Patrimonio al abrir ese día (mediana) | Patrimonio en la parada (mediana / p10 / mínimo) | Paradas con 1 / 2 / 3 / 4 o más contratos | Coinciden con una entrada nueva | Cierre del minuto − peor punto (media) | Cierre del día − peor punto (media / mediana) |
|---|---|---|---|---|---|---|---|---|
| Edge completo, T1 | 100,0 % | 17 | 509 | 321 / 146 / −98 | 16 / 21 / 33 / 30 % | 21,6 % | 33 | 185 / 181 |
| Edge completo, T2 | 100,0 % | 12 | 575 | 286 / 138 / −83 | 20 / 24 / 26 / 31 % | 17,0 % | 44 | 167 / 90 |
| Edge −35 %, T1 | 100,0 % | 12 | 470 | 285 / 147 / −50 | 17 / 29 / 27 / 27 % | 31,9 % | 31 | 188 / 172 |
| Edge −35 %, T2 | 100,0 % | 10 | 574 | 245 / 139 / 30 | 23 / 28 / 20 / 29 % | 21,2 % | 41 | 152 / 84 |
| Edge cero, T1 | 100,0 % | 7 | 493 | 246 / 135 / −5 | 28 / 25 / 18 / 29 % | 30,6 % | 26 | 143 / 77 |
| Edge cero, T2 | 100,0 % | 6 | 560 | 246 / 129 / −91 | 21 / 29 / 17 / 33 % | 27,6 % | 39 | 191 / 120 |

La cuenta llega al día de la parada ya con cerca de la mitad del capital perdido (mediana $470-575) y se detiene con $245-321. Entre el 17 % y el 32 % de las paradas coinciden con una entrada nueva que, con los contratos del minuto anterior, no habría disparado el chequeo: ahí un bróker real rechazaría la orden en lugar de liquidar, y la cuenta seguiría viva con poco margen. El modelo la detiene igual. Valuar al peor precio del minuto cuesta $26-44 por parada contra el cierre de ese minuto; contra el cierre del día, la parada deja $143-191 en promedio sobre la mesa (los trades que se cortan en su peor momento suelen recuperar). El plan decía que el error por tratar una orden rechazada como liquidación era de «pocas decenas de dólares por parada»: está subestimado. La cota de abajo acota cuánto importa.

## Fuera del pre-registro (descriptivo, no entra en la regla)

Calculado después de ver los resultados, para no afirmar sin experimento que el problema es el capital y no la regla de margen. No se usa para elegir nada.

**Cota favorable: sin ninguna regla de margen.** La cuenta solo se detiene cuando el patrimonio en el peor punto del minuto es negativo. Ningún bróker es más permisivo que esto.

| Ruta | Ruina: edge completo | Ruina: −35 % | Ruina: cero | Neto mediano: edge completo | Neto mediano: −35 % | Neto mediano: cero | Primer cobro ≤ 44 d: −35 % |
|---|---|---|---|---|---|---|---|
| P0 · plaza prop (experimento 12) | 0,4 / 2,2 % | 6,8 / 15,7 % | 63,2 / 72,1 % | 8.767 / 7.149 | 4.750 / 3.796 | −979 / −979 | 45,9 / 44,7 % |
| O1 · cuenta propia, base 1.000 | 33,4 / 52,7 % | 62,0 / 70,2 % | 94,4 / 95,3 % | 15.902 / −30 | −109 / −528 | −1.027 / −1.026 | 67,8 / 68,7 % |
| O2 · cuenta propia, base 2.000 | 21,3 / 39,9 % | 48,2 / 60,7 % | 91,9 / 93,1 % | 18.494 / 12.991 | 3.899 / −541 | −1.030 / −1.032 | 53,4 / 50,8 % |
| H1 · propia primero, evals con ganancias | 19,7 / 31,1 % | 45,4 / 53,0 % | 91,4 / 92,1 % | 24.679 / 17.317 | 4.355 / −929 | −1.028 / −1.028 | 65,0 / 65,8 % |
| H2 · repartir 500 / 500 | 4,0 / 15,0 % | 26,0 / 41,6 % | 89,4 / 92,6 % | 24.096 / 16.519 | 8.519 / −142 | −971 / −971 | 67,8 / 65,6 % |
| H3 · prop primero, propia con cobros | 0,4 / 2,3 % | 6,9 / 16,2 % | 67,0 / 76,3 % | 23.093 / 17.659 | 9.660 / 6.548 | −979 / −979 | 45,9 / 44,7 % |
| O1c · informativo: `Contracts = 1` codificado | 41,9 / 48,6 % | 67,9 / 71,7 % | 96,6 / 97,9 % | 17.103 / 9.422 | −527 / −529 | −1.027 / −1.028 | 64,4 / 67,6 % |

Aun así, con −35 % O1 quiebra el 62,0 / 70,2 % y con el edge completo el 33,4 / 52,7 %: el problema es que $1.000 no aguantan la varianza de 5 trades por día a 1 MNQ (desvío diario de $350 / $379, drawdown máximo de la historia $2.811 / $4.139), no la regla de margen. El híbrido sí depende de ella: con −35 % el neto mediano de H3 va de 5.036 / 2.272 con el umbral estricto de $100 a 9.660 / 6.548 sin margen, contra 4.750 / 3.796 de la plaza sola. La regla de margen del bróker decide si H3 deja más o menos que la plaza sola.

**Cuenta propia sola con más capital** (misma lectura principal; base = capital inicial, retira cada $500 de ganancia; ruina = se detuvo y el bolsillo no alcanza para volver a fondearla con el mismo capital; el neto es en dólares, no en porcentaje del capital). No es la pregunta del experimento (la caja es $1.000) ni se compara contra lo que haría esa misma plata en plazas prop.

| Capital inicial | Ruina: edge completo | Ruina: −35 % | Ruina: cero | Alguna parada: −35 % | Neto mediano: edge completo | Neto mediano: −35 % | Neto mediano: cero | Neto p10: −35 % |
|---|---|---|---|---|---|---|---|---|
| $1.000 | 47,3 / 63,5 % | 71,8 / 78,2 % | 98,4 / 98,1 % | 100,0 / 100,0 % | 8.808 / −239 | −452 / −472 | −669 / −678 | −849 / −858 |
| $2.000 | 10,2 / 29,3 % | 33,3 / 53,1 % | 88,6 / 91,3 % | 94,3 / 99,1 % | 19.444 / 15.062 | 10.074 / −226 | −1.377 / −1.376 | −1.644 / −1.780 |
| $3.000 | 1,3 / 11,5 % | 14,0 / 31,7 % | 81,0 / 81,8 % | 41,3 / 76,8 % | 20.345 / 17.343 | 12.495 / 9.605 | −1.880 / −1.898 | −1.276 / −2.380 |
| $5.000 | 0,0 / 2,0 % | 2,5 / 10,4 % | 62,2 / 66,7 % | 5,0 / 21,1 % | 20.383 / 18.058 | 13.190 / 11.367 | −2.198 / −2.688 | 4.749 / −596 |
| $10.000 | 0,0 / 0,0 % | 0,1 / 0,6 % | 16,9 / 22,1 % | 0,1 / 0,7 % | 20.383 / 18.069 | 13.190 / 11.581 | −338 / −786 | 5.315 / 2.982 |
| $20.000 | 0,0 / 0,0 % | 0,0 / 0,0 % | 0,1 / 0,3 % | 0,0 / 0,0 % | 20.383 / 18.069 | 13.190 / 11.581 | −168 / −466 | 5.315 / 3.023 |

El primer capital de la lista que cumple los topes de ruina de la regla en los dos períodos (≤ 25 % con −35 % y ≤ 10 % con el edge completo) es $5.000. Es una lista de seis valores, no una búsqueda: no dice cuál es el mínimo. La historia del repo estimaba $15-20k por contrato base para el tamaño codificado.

**Contexto, no recalculado acá:** el experimento 14 probó usar los cobros para abrir una segunda plaza prop con el mismo disparador que H3 (caja ≥ $2.000; política «hasta 2 plazas, adicionales Lucid Flex 25K, abrir con 1.000 por plaza»). Cifras publicadas con −35 %: neto mediano 7.206 / 4.856, sin caja 7,1 / 16,7 %, año en pérdida 10,6 / 22,9 %; edge completo 15.175 / 11.509; edge cero −979 / −979 con 68,2 / 77,2 % sin caja. H3 da 8.803 / 5.092 con ruina 6,8 / 16,2 % y año en pérdida 12,0 / 25,3 %. Son del mismo orden; ese experimento no confirmó su política elegida y esta comparación no estaba pre-registrada.

## Definiciones del plan (resumen)

- **Tamaño:** 1 MNQ en cada entrada de cada módulo (pesos en 1; el código lo llama `noBoost`). 8.289 trades en 1.638 días (2020-02-26 a 2026-10-08), 5,06 por día; como máximo 7 MNQ abiertos a la vez. Resultado diario de esa mezcla antes de recortes: media $81,6 / $73,6, desvío $350 / $379; peor día −$1.229, peor punto intradía −$1.611.
- **Costos por trade:** los de los caminos de campaña, iguales para las dos rutas: $1,90 ida y vuelta por contrato + 1 tick por lado + el tick extra por lado de la campaña. La comisión real de un micro en el bróker consultado ($1,88 ida y vuelta en el plan gratuito) no es más baja. Lectura B: sin el tick extra, las dos rutas.
- **Costos fijos:** $12 por mes de datos de mercado (paquete CME nivel 1, no profesional), cobrados el día que se abre la cuenta y cada 21 días hábiles. Sensibilidad: $0 y $50. Retiros y depósitos sin costo; sensibilidad: $30 por retiro y $40 por depósito.
- **Margen:** $100 intradía por MNQ (tabla del bróker al 2026-08-31; otro bróker minorista publica lo mismo). Segunda lectura: $50. El set está plano a las 15:55 ET: nunca usa el margen de mantenimiento ($4.225).
- **Ruina de la cuenta (parada por margen):** en cada minuto con contratos abiertos, si el patrimonio en el peor punto del minuto es menor que margen × contratos abiertos + $50, la cuenta se detiene: se cierra todo a ese peor precio, se cobran $25 de liquidación y el resto va al bolsillo (puede ser negativo). Lectura estricta: el umbral es margen × 7 + $50 siempre.
- **Retiro:** al cierre de cada día, mientras el patrimonio sea ≥ base + $500 se retiran $500. Base $1.000 (O1): la cuenta conserva siempre el capital inicial. Si la cuenta se detiene y el bolsillo llega a $1.000, se vuelve a abrir con $1.000 al día siguiente.
- **Ruina de la ruta** (la de la regla): cuenta propia sola, la cuenta se detuvo y el bolsillo no llega a $1.000; plaza prop, la caja no alcanza para la eval que toca; híbridos, no hay cuenta propia viva ni eval o fondeada activa y el bolsillo no alcanza para una eval.
- **Neto a 12 meses:** bolsillo + patrimonio de la cuenta propia al día 252 − 1.000. El saldo de una fondeada no cuenta, como en el experimento 12.
- **Regla:** elegible (ruina ≤ 25 % con −35 % y ≤ 10 % con edge completo; mediana del neto > 0 con −35 %); mejora a P0 en T1 por «cobra antes» (más de 2 puntos de P(primer cobro ≤ 44 d) sin bajar la mediana del neto más de 10 %) o por «deja más» (mediana ≥ +10 %, sin perder más de 2 puntos de cobro ni sumar más de 2 de ruina); se elige el de mayor P(primer cobro ≤ 44 d) y confirma en T2 por la misma vía; un cambio que no se sostiene en una lectura adversa queda condicional.

## Controles

- **Experimento 12 reproducido:** 66 cifras publicadas de la plaza elegida (6 celdas × 11 métricas), 0 diferencias. P(primer cobro ≤ 44 d) con −35 %: 45,9 % / 44,7 % (publicado: 45,9 % / 44,7 %).
- **Autotest (`--selftest`, también corre antes de cada corrida): 0 diferencias.** A) 4.000 casos al azar, todas las rutas y lecturas, motor contra una referencia de fuerza bruta escrita aparte que recorre minuto por minuto: 0 diferencias (en esos casos hubo 6.029 paradas, 663 ruinas, 5.558 reaperturas, 10.160 evals y 14.032 días con cobro). B1) con la cuenta propia apagada, el motor contra `objective.run_seat` + la caja de `bankroll_seat` del experimento 12 en 1.800 caminos reales: 0 diferencias. B2) todas las rutas contra la referencia que recorre los 1.440 minutos de cada día, en 3.150 rutas-camino reales y tres lecturas: 0 diferencias. C) la lista de trades reconstruida reproduce la mezcla de campaña en caché: diferencia máxima 4,5e-13.
- Lo que el autotest no prueba: que la regla de parada sea la del bróker (motor y referencia implementan el mismo texto del plan) ni la paridad con NinjaTrader.

## Lo que no se modeló y las dudas

- **El bróker.** Margen, costos y cargos salen de páginas públicas, no de una cuenta abierta. El bróker puede subir el margen sin aviso y lo lleva a 4× para entradas nuevas desde 15 minutos antes de noticias clave (el set entra en día de CPI). Solo lo acota la lectura estricta, y en esa lectura el híbrido no se sostiene.
- **Orden rechazada contra liquidación.** El modelo detiene la cuenta en los dos casos y nunca saltea un trade. Es duro con la cuenta propia (tabla de paradas); la cota sin margen muestra que no cambia la conclusión sobre la cuenta sola, pero el neto del híbrido sí se mueve con la regla de margen.
- **Precio de la liquidación:** el peor del minuto, con todas las posiciones valuadas en su peor precio del mismo minuto. Es conservador.
- **El «cobro» no es lo mismo en las dos rutas.** Un payout de la prop llega con $89 en riesgo; un retiro de $500 de la cuenta propia deja $1.000 expuestos. Comparar P(primer cobro) favorece a la cuenta propia; por eso la regla también mira ruina y neto.
- **Retiro el mismo día.** El retiro se acredita al cierre del día en que se cumple la condición; una transferencia real tarda días. Con el primer retiro en el día 4 mediano, no cambia la lectura de 44 días.
- **El tamaño plano no existe hoy en `NQMaster.cs`** fuera del modo prop: `Contracts = 1` manda 4 MNQ en MOM1030 y CPI09 y 2 en las confluencias. H3 pide además dos cuentas operando a la vez con tamaños distintos. Nada de eso está hecho ni probado.
- **La base es la plaza del experimento 12** ($89, consistencia 50 %). Lucid cambió precio y reglas (experimento 18: 2 a 4 puntos menos de cobro en 44 días y $400-500 menos de neto mediano con −35 %). No alcanza para acercar la cuenta propia sola; el híbrido habría que recalcularlo con la base nueva.
- **Costos de la prop:** los caminos le cobran $1,90 por MNQ y la historia del repo anota $1,00 en Lucid: la prop queda apenas castigada.
- **El recorte de edge y el tick extra del día se cargan desde el primer minuto** (convención de `prop_wf.race`). Para el chequeo de margen es unas decenas de dólares en contra de la cuenta propia en los casos −35 % y cero.
- **Bootstrap en bloques de 21 días:** rompe la dependencia más larga. La historia contigua va en la tabla de sensibilidad; son pocas ventanas y se solapan.
- **1.000 caminos:** una probabilidad cerca de 45 % tiene ±1,6 puntos de error; las diferencias de la cuenta propia sola (decenas de puntos) no están en duda, las de 2 puntos sí. T2 no es fuera de muestra para el edge de la estrategia, solo para esta elección.
- **Fuera del modelo:** deslizamiento mayor que el de los caminos, cortes de conexión, errores de operación, cargo por inactividad, impuestos, cambio de moneda, VPS.
- **Paridad:** el set es el de investigación sobre NQ (94-98 % contra NinjaTrader).

## Desvíos respecto del plan

- El plan enumera «costo fijo, reapertura, eval» antes de abrir; el código reabre primero y cobra el costo fijo ese mismo día, que es lo que el plan define en «costos fijos». No hay diferencia de resultado.
- El control «con la prop apagada reproduce la cuenta propia sola» no es una función aparte: O1 y O2 se comparan contra la referencia de fuerza bruta en las partes A y B2 del autotest.
- Se agregaron la tabla de paradas y la sección «fuera del pre-registro». Ninguna entra en la regla.
- El plan subestimó el efecto de tratar una orden rechazada como liquidación (ver «Qué pasa en una parada»).

## Qué cambia

Nada en `NQMaster.cs`, el runbook ni `docs/ESTADO.md` en este experimento. Para decidir: (1) los primeros $1.000 van a la plaza prop; (2) una cuenta propia de $1.000 con este set se queda sin plata en el 71,8 / 78,2 % de los años en el caso de planificación (−35 %) y en el 47,3 / 63,5 % con el edge completo: no es una alternativa; (3) usar cobros para abrir una cuenta propia (H3) queda como idea condicional: antes de considerarla hay que saber con el bróker elegido si el margen se exige por contrato abierto o por el máximo del set, cuánto cuestan depósitos y retiros, y recalcular con la plaza del experimento 18. No se afirma que no exista una forma mejor de usar capital propio: solo se midieron estos cinco candidatos con $1.000.
