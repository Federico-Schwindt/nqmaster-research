# Experimento 20: las cuentas de 50K con las reglas de hoy — 2026-12-12

Regla pre-registrada: `docs/PLAN_2026-12-12_exp20.md` (commit 37ca4c4, antes de calcular). Script: `research/mine/exp20_50k.py` → `research/mine/exp20_50k.json`. Reglas y precios: `research/mine/propfirms_2026-12-12.md`. Motor: el del experimento 18, importado sin tocarlo; los mismos 1.000 caminos de 252 días hábiles por período y por edge (semilla 20261212), así que cada cifra queda pareada con las del 18. Una plaza, una eval a la vez, caja inicial $1.000, fondeada a 1 contrato, costos de $1,90 por contrato + 1 tick por lado. Cada celda es arranques 2020-22 / 2023-26. **Los precios de Lucid y el de la MFFU con límite diario salen de terceros.** Es una simulación: no promete ingresos.

**Salvedad fijada en el plan:** el 2023-26 de las hermanas con reglas de octubre ya estaba visto (experimento 12). Este experimento no es una confirmación independiente; llena un hueco con la regla del 18 y una grilla fijada por convención.

## Veredicto

**Sin cambio.** Sigue la base: Lucid Flex 25K (c) $97 sin límite, 40 % · eval 1c · corte 450. Motivo: la elegida de 2020-22 no confirma en 2023-26.

- Compiten 72 configuraciones de 4 cuentas. Cumplen las restricciones en 2020-22: 42 (Lucid Flex 50K sin límite diario, 40 %: 12 de 18; MFFU Rapid EOD 50K sin límite diario: 6 de 18; MFFU Rapid EOD 50K con límite diario: 6 de 18; FundedNext Flex 50K: 18 de 18).
- **Base:** cobro en 44 días o menos con −35 % de edge 42,3 % / 42,3 %; restricciones: cumple en 2020-22 y cumple en 2023-26.
- **Mejor de 2020-22 (punto 2):** FundedNext Flex 50K ($74,99) · eval 3c · corte 900 · pide apenas puede: 50,3 %, +8,0 puntos sobre la base (el margen es de más de 2,0).
- **Empate a favor de Lucid (punto 3b):** la mejor Lucid Flex 50K elegible es Lucid Flex 50K sin límite, 40 % ($177) · eval 2c · corte 1080 · pide con 1000: 49,8 %, a 0,5 puntos de la mejor y +7,5 sobre la base. La regla elige esa Lucid y solo ella pasa a 2023-26.
- **Confirmación en 2023-26 (punto 4):** primaria 48,9 % contra 42,3 % de la base (gana); neto mediano a 12 meses con −35 % 3.616 contra 3.288 (dentro del margen de 10 %); restricciones: **NO cumple** (caja agotada con −35 % 33,3 % (tope 25 %)). **No confirma.**
- **Ruido de la simulación** (intervalo de 90 % por remuestreo de los 1.000 caminos; no mide la incertidumbre de la historia): la diferencia pareada de la primaria contra la base es +7,5 puntos [5,5; 9,5] en 2020-22 y +6,6 [4,6; 8,6] en 2023-26 (el intervalo de 2023-26 no incluye el cero). Lo que falla es la caja agotada: 33,3 % [30,9; 35,7] en 2023-26 con −35 %; queda dentro del tope de 25 % en 0,0 % de los remuestreos. El fallo no es ruido de la simulación.
- **Estabilidad del veredicto** (la regla completa sobre 2.000 remuestreos de los caminos de 2020-22 y, aparte, de 2023-26): sin cambio en 91,4 % (no confirma 91,4 %, no supera el margen 0,0 %); pasa el punto 4 en 8,6 % (FundedNext Flex 50K: 8,6 %).
- **Con cupones (informativo, no decide):** cada cuenta a su precio con cupón contra la base con cupón → **sin cambio** (la elegida de 2020-22 no confirma en 2023-26; la elegida sería Lucid Flex 50K sin límite, 40 % ($177) · eval 3c · corte 1080 · pide con 1000: 53,9 % / 56,1 %, caja agotada con −35 % 27,8 % (tope 25 %)).
- **Control de lectura con edge cero:** ninguna cuenta deja neto mediano positivo.
- **Lo que la regla no decide** (FundedNext Flex 50K habría pasado la prueba; el veredicto depende del punto 3b) está en su sección, con sus salvedades.

## Controles

Los mismos controles corren en `--selftest` (2 procesos, unos 3 minutos) y dentro de la corrida completa; los conteos de abajo son los de la corrida completa.

| Control | Qué compara | Conteo | Diferencias | Resultado |
|---|---|---|---|---|
| R | La base por el camino de código del 20 contra `exp18_new_rules.json` (dos lecturas de precio) | 12 celdas, 156 métricas | máxima 0 | pasa |
| K | Tres 50K del experimento 12 contra `exp12_fast_payout.json` (tipos `flex`, `mffu` y genérica) | 18 celdas, 216 métricas | máxima 0 | pasa |
| A | `seat18` + `fund18` (n1 = 1) contra `objective.seat_flow`, día por día, todas las configuraciones | 406.800 caminos | máxima 0 | pasa |
| E | La eval del motor contra una referencia independiente con el objetivo que crece como variable | 312 evals distintas, 52.416 carreras (19.680 aprobadas, 32.243 quebradas, 493 abiertas; 2.502 con el objetivo crecido) | 0 | pasa |
| F | La fondeada del motor contra referencias independientes día por día (Lucid Flex, MFFU, genérica) | 246 fondeadas, 110.700 corridas (270.144 retiros, 82.623 quiebres) | 0; monto máximo 0 | pasa |
| O | Precio según el orden de compra contra un recorrido compra por compra | 43.200 caminos, 801.007 compras | máxima 0 | pasa |
| M | Resultados por camino agregados contra `exp12_fast_payout.stats` | 2.478 comparaciones | máxima 4.5e-13 (redondeo de sumas) | pasa |
| L | Límite diario: `L = 0` en las evals sin límite; fondeada con límite = sin límite en los días que no lo tocan | 780 evals sin límite; 72 pares, 233.298 días sin tocar, 2.574 que tocan (distintos 2.574) | 0 y 0 | pasa |
| T | Topes por número de retiro (FundedNext Rapid Pro) | 20.028 retiros | 0 fuera de tope | pasa |

Base con −35 % por este camino de código: cobro en 44 días 42,3 / 42,3 %, caja agotada 10,2 / 20,6 %, neto mediano 4.336 / 3.288 (publicado en el 18: 42,3 / 42,3 %, 10,2 / 20,6 %, 4.336 / 3.288). Críticos (R, K, A, E, F, O, M): todos pasan.

## Tabla principal: edge −35 % (el caso de planeamiento)

La base, la elegida por la regla, la mejor de 2020-22, las que habrían pasado la prueba del punto 4 y, de cada cuenta, la mejor que cumple y la de mayor primaria sin mirar las restricciones. «Δ» es la diferencia de la primaria contra la base en puntos. «Cumple» son las tres restricciones (caja agotada ≤ 25 % con −35 % y ≤ 10 % con edge completo; neto mediano > 0). † = eval a 3 contratos en una cuenta de 30 micros: tocaría el tope en 0,02 % de las entradas (12b).

| Configuración | Precio | Cobro ≤ 44 d | Δ contra la base | Caja agotada (−35 %) | Caja agotada (completo) | Neto 12 m (mediana) | Neto 12 m (p10) | Evals por año | Cumple 2020-22 / 2023-26 |
|---|---|---|---|---|---|---|---|---|---|
| Lucid Flex 25K (c) $97 sin límite, 40 % · eval 1c · corte 450 **(base)** | $97 | 42,3 / 42,3 % | — | 10,2 / 20,6 % | 0,3 / 3,3 % | 4.336 / 3.288 | -935 / -970 | 12,6 / 16,0 | sí / sí |
| Lucid Flex 50K sin límite, 40 % ($177) · eval 2c · corte 1080 · pide con 1000 **(elegida por la regla)** | $177 | 49,8 / 48,9 % | +7,5 / +6,6 | 17,3 / 33,3 % | 1,9 / 9,7 % | 6.045 / 3.616 | -885 / -885 | 10,2 / 13,9 | sí / no |
| FundedNext Flex 50K ($74,99) · eval 3c · corte 900 · pide apenas puede *(mejor de 2020-22)* † | $74,99 las 2 primeras compras; después $84,99 la nueva y $82,99 el reset | 50,3 / 56,9 % | +8,0 / +14,6 | 21,9 / 24,2 % | 0,3 / 6,0 % | 5.876 / 4.910 | -982 / -982 | 19,5 / 25,0 | sí / sí |
| FundedNext Flex 50K ($74,99) · eval 2c · corte 900 · pide apenas puede | $74,99 las 2 primeras compras; después $84,99 la nueva y $82,99 el reset | 48,5 / 47,2 % | +6,2 / +4,9 | 8,0 / 15,8 % | 0,2 / 2,1 % | 6.591 / 5.751 | 44 / -980 | 13,7 / 19,3 | sí / sí |
| FundedNext Flex 50K ($74,99) · eval 2c · corte 750 · pide apenas puede | $74,99 las 2 primeras compras; después $84,99 la nueva y $82,99 el reset | 45,4 / 46,6 % | +3,1 / +4,3 | 8,6 / 15,8 % | 0,3 / 2,8 % | 6.377 / 5.723 | -200 / -980 | 13,8 / 18,8 | sí / sí |
| Lucid Flex 50K sin límite, 40 % ($177) · eval 3c · corte 1080 · pide con 1000 | $177 | 53,2 / 50,3 % | +10,9 / +8,0 | 34,8 / 50,0 % | 5,4 / 20,0 % | 4.723 / -821 | -885 / -885 | 14,3 / 20,2 | no / no |
| MFFU Rapid EOD 50K sin límite ($275) · eval 1c · corte 810 · deja 2100 | $275 | 16,1 / 18,2 % | -26,2 / -24,1 | 19,6 / 35,3 % | 1,0 / 12,9 % | 5.665 / 2.733 | -825 / -825 | 4,0 / 5,8 | sí / no |
| MFFU Rapid EOD 50K sin límite ($275) · eval 3c · corte 810 · deja 2100 † | $275 | 28,6 / 23,6 % | -13,7 / -18,7 | 55,2 / 73,2 % | 22,1 / 40,1 % | -825 / -825 | -825 / -825 | 9,0 / 16,5 | no / no |
| MFFU Rapid EOD 50K con límite 1.000 ($200) · eval 1c · corte 810 · deja 2100 | $200 | 17,0 / 14,8 % | -25,3 / -27,5 | 4,6 / 19,5 % | 0,2 / 2,5 % | 7.221 / 3.365 | -169 / -1.000 | 3,7 / 6,0 | sí / sí |
| MFFU Rapid EOD 50K con límite 1.000 ($200) · eval 2c · corte 675 · deja 2100 | $200 | 24,3 / 21,9 % | -18,0 / -20,4 | 29,8 / 47,5 % | 2,5 / 18,2 % | 5.663 / -108 | -1.000 / -1.000 | 7,6 / 11,6 | no / no |

## Los tres casos: edge completo, −35 % y cero

El día mediano del primer cobro se calcula solo sobre los caminos que cobran. «Evals por año» cuenta las compras que haría la plaza sin frenar cuando la caja se agota: con edge cero sobrestima lo que se llega a pagar. Con edge cero el neto mediano es la caja perdida en evals.

### Edge completo

| Configuración | Cobro ≤ 22 d | Cobro ≤ 44 d | Cobro ≤ 66 d | Día del 1.er cobro (mediana) | 1.er cobro $ | Caja agotada | Neto 12 m (mediana) | Neto 12 m (p10) | Año en pérdida | Evals por año |
|---|---|---|---|---|---|---|---|---|---|---|
| Lucid Flex 25K (c) $97 sin límite, 40 % · eval 1c · corte 450 **(base)** | 30,4 / 23,6 % | 66,9 / 60,2 % | 84,6 / 78,6 % | 34 / 36 | 798 / 736 | 0,3 / 3,3 % | 8.395 / 6.929 | 4.183 / 2.335 | 0,6 / 4,1 % | 9,0 / 12,1 |
| Lucid Flex 50K sin límite, 40 % ($177) · eval 2c · corte 1080 · pide con 1000 **(elegida por la regla)** | 27,5 / 22,9 % | 71,7 / 68,9 % | 89,9 / 86,2 % | 32 / 31 | 762 / 775 | 1,9 / 9,7 % | 11.666 / 9.822 | 5.229 / 74 | 2,0 / 10,0 % | 7,3 / 10,4 |
| FundedNext Flex 50K ($74,99) · eval 3c · corte 900 · pide apenas puede *(mejor de 2020-22)* † | 31,9 / 28,4 % | 81,5 / 76,0 % | 95,2 / 89,8 % | 27 / 28 | 854 / 882 | 0,3 / 6,0 % | 12.243 / 10.765 | 7.175 / 3.883 | 0,4 / 6,0 % | 10,0 / 17,2 |
| FundedNext Flex 50K ($74,99) · eval 2c · corte 900 · pide apenas puede | 25,4 / 22,2 % | 74,3 / 68,3 % | 91,6 / 86,6 % | 32 / 33 | 924 / 868 | 0,2 / 2,1 % | 11.865 / 10.454 | 6.396 / 4.726 | 0,3 / 2,3 % | 8,7 / 12,7 |
| FundedNext Flex 50K ($74,99) · eval 2c · corte 750 · pide apenas puede | 23,2 / 20,3 % | 71,5 / 65,4 % | 89,5 / 84,4 % | 33 / 34 | 917 / 942 | 0,3 / 2,8 % | 11.697 / 10.219 | 6.247 / 4.608 | 0,3 / 2,8 % | 8,7 / 12,8 |
| MFFU Rapid EOD 50K sin límite ($275) · eval 1c · corte 810 · deja 2100 | 4,6 / 6,9 % | 30,0 / 30,5 % | 59,9 / 55,9 % | 58 / 56 | 678 / 678 | 1,0 / 12,9 % | 16.842 / 10.670 | 7.068 / -825 | 1,1 / 13,5 % | 1,9 / 4,6 |
| MFFU Rapid EOD 50K con límite 1.000 ($200) · eval 1c · corte 810 · deja 2100 | 4,6 / 4,8 % | 29,5 / 27,3 % | 60,1 / 49,9 % | 58 / 64 | 683 / 674 | 0,2 / 2,5 % | 16.876 / 9.406 | 7.368 / 2.093 | 0,4 / 4,7 % | 2,0 / 4,5 |

### Edge −35 %

| Configuración | Cobro ≤ 22 d | Cobro ≤ 44 d | Cobro ≤ 66 d | Día del 1.er cobro (mediana) | 1.er cobro $ | Caja agotada | Neto 12 m (mediana) | Neto 12 m (p10) | Año en pérdida | Evals por año |
|---|---|---|---|---|---|---|---|---|---|---|
| Lucid Flex 25K (c) $97 sin límite, 40 % · eval 1c · corte 450 **(base)** | 16,5 / 14,3 % | 42,3 / 42,3 % | 61,0 / 60,6 % | 48 / 45 | 853 / 766 | 10,2 / 20,6 % | 4.336 / 3.288 | -935 / -970 | 14,0 / 26,3 % | 12,6 / 16,0 |
| Lucid Flex 50K sin límite, 40 % ($177) · eval 2c · corte 1080 · pide con 1000 **(elegida por la regla)** | 16,6 / 15,6 % | 49,8 / 48,9 % | 68,9 / 66,7 % | 40 / 36 | 786 / 754 | 17,3 / 33,3 % | 6.045 / 3.616 | -885 / -885 | 19,5 / 35,1 % | 10,2 / 13,9 |
| FundedNext Flex 50K ($74,99) · eval 3c · corte 900 · pide apenas puede *(mejor de 2020-22)* † | 16,8 / 17,5 % | 50,3 / 56,9 % | 69,1 / 75,5 % | 39 / 34 | 876 / 839 | 21,9 / 24,2 % | 5.876 / 4.910 | -982 / -982 | 23,5 / 26,0 % | 19,5 / 25,0 |
| FundedNext Flex 50K ($74,99) · eval 2c · corte 900 · pide apenas puede | 15,3 / 13,3 % | 48,5 / 47,2 % | 68,1 / 67,2 % | 44 / 43 | 896 / 981 | 8,0 / 15,8 % | 6.591 / 5.751 | 44 / -980 | 9,8 / 18,4 % | 13,7 / 19,3 |
| FundedNext Flex 50K ($74,99) · eval 2c · corte 750 · pide apenas puede | 13,9 / 12,6 % | 45,4 / 46,6 % | 65,0 / 67,8 % | 46 / 42 | 908 / 942 | 8,6 / 15,8 % | 6.377 / 5.723 | -200 / -980 | 10,8 / 18,2 % | 13,8 / 18,8 |
| MFFU Rapid EOD 50K sin límite ($275) · eval 1c · corte 810 · deja 2100 | 3,2 / 5,9 % | 16,1 / 18,2 % | 35,0 / 34,3 % | 72 / 65 | 721 / 730 | 19,6 / 35,3 % | 5.665 / 2.733 | -825 / -825 | 23,3 / 38,6 % | 4,0 / 5,8 |
| MFFU Rapid EOD 50K con límite 1.000 ($200) · eval 1c · corte 810 · deja 2100 | 3,6 / 3,8 % | 17,0 / 14,8 % | 36,0 / 29,3 % | 81 / 82 | 708 / 711 | 4,6 / 19,5 % | 7.221 / 3.365 | -169 / -1.000 | 11,0 / 27,6 % | 3,7 / 6,0 |

### Edge cero

| Configuración | Cobro ≤ 22 d | Cobro ≤ 44 d | Cobro ≤ 66 d | Día del 1.er cobro (mediana) | 1.er cobro $ | Caja agotada | Neto 12 m (mediana) | Neto 12 m (p10) | Año en pérdida | Evals por año |
|---|---|---|---|---|---|---|---|---|---|---|
| Lucid Flex 25K (c) $97 sin límite, 40 % · eval 1c · corte 450 **(base)** | 5,8 / 8,0 % | 14,9 / 19,5 % | 24,5 / 30,4 % | 55 / 45 | 900 / 893 | 73,5 / 76,0 % | -970 / -970 | -970 / -970 | 78,8 / 80,3 % | 23,9 / 27,7 |
| Lucid Flex 50K sin límite, 40 % ($177) · eval 2c · corte 1080 · pide con 1000 **(elegida por la regla)** | 4,0 / 7,9 % | 18,0 / 22,1 % | 26,6 / 30,2 % | 40 / 35 | 875 / 909 | 84,5 / 86,6 % | -885 / -885 | -885 / -903 | 86,8 / 89,0 % | 21,7 / 25,5 |
| FundedNext Flex 50K ($74,99) · eval 3c · corte 900 · pide apenas puede *(mejor de 2020-22)* † | 5,2 / 6,6 % | 19,4 / 22,2 % | 29,5 / 29,8 % | 40 / 34 | 926 / 895 | 84,2 / 88,6 % | -980 / -980 | -982 / -982 | 85,4 / 89,8 % | 45,7 / 54,8 |
| FundedNext Flex 50K ($74,99) · eval 2c · corte 900 · pide apenas puede | 3,9 / 8,4 % | 17,3 / 25,0 % | 29,3 / 38,6 % | 53 / 42 | 995 / 1.037 | 69,4 / 70,2 % | -980 / -980 | -984 / -984 | 74,5 / 73,7 % | 29,6 / 34,6 |
| FundedNext Flex 50K ($74,99) · eval 2c · corte 750 · pide apenas puede | 3,1 / 7,4 % | 14,8 / 21,3 % | 25,6 / 34,1 % | 55 / 43 | 1.018 / 1.090 | 74,9 / 73,8 % | -980 / -980 | -984 / -982 | 78,5 / 77,6 % | 29,5 / 35,5 |
| MFFU Rapid EOD 50K sin límite ($275) · eval 1c · corte 810 · deja 2100 | 2,3 / 4,4 % | 6,9 / 9,0 % | 12,4 / 15,0 % | 60 / 52 | 784 / 688 | 83,7 / 84,2 % | -825 / -825 | -825 / -825 | 87,0 / 87,2 % | 9,8 / 10,2 |
| MFFU Rapid EOD 50K con límite 1.000 ($200) · eval 1c · corte 810 · deja 2100 | 2,3 / 2,7 % | 6,5 / 5,6 % | 13,0 / 11,2 % | 82 / 75 | 746 / 666 | 68,7 / 79,1 % | -1.000 / -1.000 | -1.000 / -1.000 | 74,2 / 84,5 % | 9,8 / 10,6 |

## Comparación pareada contra la base y error de Monte Carlo

Cada configuración corre sobre los mismos caminos que la base. Intervalos de 90 % por remuestreo de los 1.000 caminos (5.000 remuestreos). Miden el ruido de la simulación, no la incertidumbre de la historia ni la del edge. «Discordantes» = caminos donde cobra en 44 días una y no la otra (candidata sí y base no / base sí y candidata no). «Dentro del tope» = fracción de remuestreos con la caja agotada dentro del tope de la regla para ese edge. El JSON trae además la mejor de cada cuenta sin mirar las restricciones y las condicionales.

| Configuración | Edge | Período | Δ primaria (puntos) | Discordantes | Caja agotada | Dentro del tope | Δ caja agotada (puntos) | Neto mediano / el de la base |
|---|---|---|---|---|---|---|---|---|
| Lucid Flex 50K sin límite, 40 % ($177) · eval 2c · corte 1080 · pide con 1000 **(elegida por la regla)** | −35 % | 2020-22 | +7,5 [5,5; 9,5] | 113 / 38 | 17,3 % [15,3; 19,3] | 100,0 % | +7,1 [5,1; 9,0] | 1,39 [1,33; 1,45] |
| Lucid Flex 50K sin límite, 40 % ($177) · eval 2c · corte 1080 · pide con 1000 **(elegida por la regla)** | −35 % | 2023-26 | +6,6 [4,6; 8,6] | 113 / 47 | 33,3 % [30,9; 35,7] | 0,0 % | +12,7 [10,3; 15,1] | 1,10 [0,95; 1,20] |
| Lucid Flex 50K sin límite, 40 % ($177) · eval 2c · corte 1080 · pide con 1000 **(elegida por la regla)** | completo | 2020-22 | +4,8 [3,0; 6,7] | 89 / 41 | 1,9 % [1,2; 2,6] | 100,0 % | +1,6 [0,9; 2,3] | 1,39 [1,35; 1,43] |
| Lucid Flex 50K sin límite, 40 % ($177) · eval 2c · corte 1080 · pide con 1000 **(elegida por la regla)** | completo | 2023-26 | +8,7 [6,4; 10,9] | 139 / 52 | 9,7 % [8,3; 11,3] | 64,8 % | +6,4 [5,0; 7,9] | 1,42 [1,36; 1,47] |
| FundedNext Flex 50K ($74,99) · eval 3c · corte 900 · pide apenas puede *(mejor de 2020-22)* † | −35 % | 2020-22 | +8,0 [5,6; 10,5] | 154 / 74 | 21,9 % [19,8; 24,1] | 98,9 % | +11,7 [9,5; 13,9] | 1,36 [1,30; 1,42] |
| FundedNext Flex 50K ($74,99) · eval 3c · corte 900 · pide apenas puede *(mejor de 2020-22)* † | −35 % | 2023-26 | +14,6 [12,1; 17,2] | 203 / 57 | 24,2 % [22,0; 26,5] | 72,4 % | +3,6 [1,1; 6,0] | 1,49 [1,40; 1,60] |
| FundedNext Flex 50K ($74,99) · eval 3c · corte 900 · pide apenas puede *(mejor de 2020-22)* † | completo | 2020-22 | +14,6 [12,4; 16,8] | 171 / 25 | 0,3 % [0,1; 0,6] | 100,0 % | 0,0 [-0,4; 0,4] | 1,46 [1,43; 1,48] |
| FundedNext Flex 50K ($74,99) · eval 3c · corte 900 · pide apenas puede *(mejor de 2020-22)* † | completo | 2023-26 | +15,8 [13,3; 18,2] | 205 / 47 | 6,0 % [4,8; 7,2] | 100,0 % | +2,7 [1,3; 4,0] | 1,55 [1,50; 1,61] |
| FundedNext Flex 50K ($74,99) · eval 2c · corte 900 · pide apenas puede | −35 % | 2020-22 | +6,2 [4,1; 8,3] | 117 / 55 | 8,0 % [6,6; 9,4] | 100,0 % | -2,2 [-3,6; -0,7] | 1,52 [1,46; 1,57] |
| FundedNext Flex 50K ($74,99) · eval 2c · corte 900 · pide apenas puede | −35 % | 2023-26 | +4,9 [2,7; 7,1] | 115 / 66 | 15,8 % [13,9; 17,8] | 100,0 % | -4,8 [-6,9; -2,7] | 1,75 [1,64; 1,84] |
| FundedNext Flex 50K ($74,99) · eval 2c · corte 900 · pide apenas puede | completo | 2020-22 | +7,4 [5,2; 9,5] | 120 / 46 | 0,2 % [0,0; 0,5] | 100,0 % | -0,1 [-0,5; 0,3] | 1,41 [1,39; 1,44] |
| FundedNext Flex 50K ($74,99) · eval 2c · corte 900 · pide apenas puede | completo | 2023-26 | +8,1 [5,9; 10,3] | 134 / 53 | 2,1 % [1,4; 2,9] | 100,0 % | -1,2 [-2,1; -0,3] | 1,51 [1,45; 1,57] |
| FundedNext Flex 50K ($74,99) · eval 2c · corte 750 · pide apenas puede | −35 % | 2020-22 | +3,1 [0,8; 5,5] | 115 / 84 | 8,6 % [7,1; 10,1] | 100,0 % | -1,6 [-3,1; -0,1] | 1,47 [1,41; 1,53] |
| FundedNext Flex 50K ($74,99) · eval 2c · corte 750 · pide apenas puede | −35 % | 2023-26 | +4,3 [2,1; 6,5] | 115 / 72 | 15,8 % [13,9; 17,7] | 100,0 % | -4,8 [-6,9; -2,7] | 1,74 [1,64; 1,84] |
| FundedNext Flex 50K ($74,99) · eval 2c · corte 750 · pide apenas puede | completo | 2020-22 | +4,6 [2,4; 6,7] | 109 / 63 | 0,3 % [0,0; 0,6] | 100,0 % | 0,0 [-0,4; 0,4] | 1,39 [1,37; 1,42] |
| FundedNext Flex 50K ($74,99) · eval 2c · corte 750 · pide apenas puede | completo | 2023-26 | +5,2 [3,0; 7,4] | 119 / 67 | 2,8 % [2,0; 3,7] | 100,0 % | -0,5 [-1,5; 0,4] | 1,47 [1,43; 1,52] |
| MFFU Rapid EOD 50K sin límite ($275) · eval 1c · corte 810 · deja 2100 | −35 % | 2020-22 | -26,2 [-28,6; -23,8] | 13 / 275 | 19,6 % [17,5; 21,7] | 100,0 % | +9,4 [7,3; 11,5] | 1,31 [1,23; 1,42] |
| MFFU Rapid EOD 50K sin límite ($275) · eval 1c · corte 810 · deja 2100 | −35 % | 2023-26 | -24,1 [-26,7; -21,6] | 23 / 264 | 35,3 % [32,8; 37,8] | 0,0 % | +14,7 [12,2; 17,3] | 0,83 [0,68; 1,02] |
| MFFU Rapid EOD 50K sin límite ($275) · eval 1c · corte 810 · deja 2100 | completo | 2020-22 | -36,9 [-39,5; -34,3] | 10 / 379 | 1,0 % [0,5; 1,6] | 100,0 % | +0,7 [0,2; 1,3] | 2,01 [1,94; 2,08] |
| MFFU Rapid EOD 50K sin límite ($275) · eval 1c · corte 810 · deja 2100 | completo | 2023-26 | -29,7 [-32,3; -27,0] | 25 / 322 | 12,9 % [11,2; 14,7] | 0,3 % | +9,6 [7,8; 11,4] | 1,54 [1,47; 1,62] |
| MFFU Rapid EOD 50K con límite 1.000 ($200) · eval 1c · corte 810 · deja 2100 | −35 % | 2020-22 | -25,3 [-27,7; -22,9] | 13 / 266 | 4,6 % [3,5; 5,7] | 100,0 % | -5,6 [-7,3; -4,0] | 1,67 [1,53; 1,77] |
| MFFU Rapid EOD 50K con límite 1.000 ($200) · eval 1c · corte 810 · deja 2100 | −35 % | 2023-26 | -27,5 [-30,0; -25,0] | 18 / 293 | 19,5 % [17,5; 21,6] | 100,0 % | -1,1 [-3,6; 1,4] | 1,02 [0,92; 1,13] |
| MFFU Rapid EOD 50K con límite 1.000 ($200) · eval 1c · corte 810 · deja 2100 | completo | 2020-22 | -37,4 [-40,0; -34,8] | 9 / 383 | 0,2 % [0,0; 0,5] | 100,0 % | -0,1 [-0,5; 0,3] | 2,01 [1,95; 2,08] |
| MFFU Rapid EOD 50K con límite 1.000 ($200) · eval 1c · corte 810 · deja 2100 | completo | 2023-26 | -32,9 [-35,5; -30,3] | 10 / 339 | 2,5 % [1,7; 3,3] | 100,0 % | -0,8 [-1,9; 0,3] | 1,36 [1,30; 1,42] |

## Estabilidad del veredicto

La regla completa (puntos 1 a 4 y 6) aplicada a 2.000 remuestreos de los caminos de 2020-22 y, aparte, de 2023-26 (los mismos caminos para −35 % y edge completo). Mide cuánto del resultado es el máximo de 72 y cuánto depende del sorteo de caminos.

- Resultado: sin elegibles 0,0 %; no supera el margen 0,0 %; la elegida no confirma 91,4 %; pasa el punto 4 8,6 %.
- Mejor de 2020-22 por cuenta: FundedNext Flex 50K 66,1 %; Lucid Flex 50K sin límite diario, 40 % 33,9 %.
- Elegida (después del punto 3b) por cuenta: Lucid Flex 50K sin límite diario, 40 % 88,6 %; FundedNext Flex 50K 11,4 %.
- Pasa el punto 4, por cuenta: FundedNext Flex 50K 8,6 %.

Por configuración (lectura agregada después de ver los resultados; no decide): con qué frecuencia cumple las restricciones y supera el margen en remuestreos de 2020-22, y con qué frecuencia pasaría la prueba del punto 4 en remuestreos de 2023-26.

| Configuración | Cumple en 2020-22 | Cumple y supera el margen en 2020-22 | Cumple en 2023-26 | Pasaría el punto 4 en 2023-26 |
|---|---|---|---|---|
| Lucid Flex 50K sin límite, 40 % ($177) · eval 2c · corte 1080 · pide con 1000 **(elegida por la regla)** | 100,0 % | 100,0 % | 0,0 % | 0,0 % |
| FundedNext Flex 50K ($74,99) · eval 3c · corte 900 · pide apenas puede *(mejor de 2020-22)* † | 99,1 % | 99,1 % | 72,9 % | 72,9 % |
| FundedNext Flex 50K ($74,99) · eval 2c · corte 900 · pide apenas puede | 100,0 % | 99,9 % | 100,0 % | 100,0 % |
| FundedNext Flex 50K ($74,99) · eval 2c · corte 750 · pide apenas puede | 100,0 % | 77,0 % | 100,0 % | 100,0 % |
| Lucid Flex 50K sin límite, 40 % ($177) · eval 3c · corte 1080 · pide con 1000 | 0,0 % | 0,0 % | 0,0 % | 0,0 % |
| MFFU Rapid EOD 50K sin límite ($275) · eval 1c · corte 810 · deja 2100 | 100,0 % | 0,0 % | 0,0 % | 0,0 % |
| MFFU Rapid EOD 50K sin límite ($275) · eval 3c · corte 810 · deja 2100 † | 0,0 % | 0,0 % | 0,0 % | 0,0 % |
| MFFU Rapid EOD 50K con límite 1.000 ($200) · eval 1c · corte 810 · deja 2100 | 100,0 % | 0,0 % | 100,0 % | 0,0 % |
| MFFU Rapid EOD 50K con límite 1.000 ($200) · eval 2c · corte 675 · deja 2100 | 0,1 % | 0,0 % | 0,0 % | 0,0 % |

## Las 72 configuraciones que compiten, edge −35 % (ordenadas por la primaria de 2020-22)

| # | Configuración | Cobro ≤ 44 d | Día del 1.er cobro | Caja agotada (−35 %) | Caja agotada (completo) | Neto 12 m (mediana) | Cumple 2020-22 / 2023-26 |
|---|---|---|---|---|---|---|---|
| 1 | Lucid Flex 50K sin límite, 40 % ($177) · eval 3c · corte 1080 · pide con 1000 | 53,2 / 50,3 % | 33 / 30 | 34,8 / 50,0 % | 5,4 / 20,0 % | 4.723 / -821 | no / no |
| 2 | FundedNext Flex 50K ($74,99) · eval 3c · corte 900 · pide apenas puede *(mejor de 2020-22)* † | 50,3 / 56,9 % | 39 / 34 | 21,9 / 24,2 % | 0,3 / 6,0 % | 5.876 / 4.910 | sí / sí |
| 3 | Lucid Flex 50K sin límite, 40 % ($177) · eval 3c · corte 900 · pide con 1000 | 50,0 / 50,3 % | 34 / 30 | 37,1 / 51,1 % | 6,5 / 21,7 % | 3.892 / -848 | no / no |
| 4 | Lucid Flex 50K sin límite, 40 % ($177) · eval 2c · corte 1080 · pide con 1000 **(elegida por la regla)** | 49,8 / 48,9 % | 40 / 36 | 17,3 / 33,3 % | 1,9 / 9,7 % | 6.045 / 3.616 | sí / no |
| 5 | FundedNext Flex 50K ($74,99) · eval 2c · corte 900 · pide apenas puede | 48,5 / 47,2 % | 44 / 43 | 8,0 / 15,8 % | 0,2 / 2,1 % | 6.591 / 5.751 | sí / sí |
| 6 | FundedNext Flex 50K ($74,99) · eval 3c · corte 750 · pide apenas puede † | 47,4 / 51,3 % | 39 / 37 | 23,8 / 26,2 % | 0,7 / 4,6 % | 5.793 / 4.739 | sí / no |
| 7 | FundedNext Flex 50K ($74,99) · eval 2c · corte 750 · pide apenas puede | 45,4 / 46,6 % | 46 / 42 | 8,6 / 15,8 % | 0,3 / 2,8 % | 6.377 / 5.723 | sí / sí |
| 8 | Lucid Flex 50K sin límite, 40 % ($177) · eval 2c · corte 900 · pide con 1000 | 44,9 / 45,8 % | 42 / 37 | 20,6 / 35,9 % | 1,4 / 10,5 % | 5.517 / 3.231 | sí / no |
| 9 | FundedNext Flex 50K ($74,99) · eval 3c · corte 900 · pide con 750 † | 41,8 / 49,3 % | 44 / 37 | 20,1 / 22,9 % | 0,2 / 6,0 % | 6.187 / 5.466 | sí / sí |
| 10 | FundedNext Flex 50K ($74,99) · eval 2c · corte 900 · pide con 750 | 41,2 / 41,3 % | 48 / 47 | 7,9 / 16,3 % | 0,2 / 1,9 % | 6.764 / 6.003 | sí / sí |
| 11 | FundedNext Flex 50K ($74,99) · eval 3c · corte 750 · pide con 750 † | 40,4 / 44,9 % | 44 / 40 | 23,1 / 25,4 % | 0,7 / 4,7 % | 6.108 / 5.170 | sí / no |
| 12 | FundedNext Flex 50K ($74,99) · eval 2c · corte 750 · pide con 750 | 38,7 / 40,9 % | 52 / 47 | 8,3 / 16,4 % | 0,4 / 2,7 % | 6.620 / 5.954 | sí / sí |
| 13 | Lucid Flex 50K sin límite, 40 % ($177) · eval 3c · corte 1080 · pide con 2500 | 36,0 / 36,5 % | 43 / 36 | 33,2 / 48,7 % | 5,5 / 19,5 % | 6.139 / 152 | no / no |
| 14 | Lucid Flex 50K sin límite, 40 % ($177) · eval 3c · corte 900 · pide con 2500 | 34,3 / 34,1 % | 43 / 39 | 35,0 / 49,8 % | 6,3 / 21,8 % | 5.413 / -671 | no / no |
| 15 | Lucid Flex 50K sin límite, 40 % ($177) · eval 2c · corte 1080 · pide con 2500 | 32,7 / 35,4 % | 52 / 43 | 19,1 / 33,4 % | 2,1 / 11,5 % | 7.129 / 4.639 | sí / no |
| 16 | FundedNext Flex 50K ($74,99) · eval 1c · corte 900 · pide apenas puede | 31,6 / 32,6 % | 62 / 61 | 0,3 / 1,0 % | 0,0 / 0,0 % | 6.192 / 5.725 | sí / sí |
| 17 | FundedNext Flex 50K ($74,99) · eval 3c · corte 900 · pide con el tope † | 29,7 / 30,5 % | 54 / 51 | 23,3 / 26,4 % | 0,5 / 6,9 % | 6.305 / 5.719 | sí / no |
| 18 | Lucid Flex 50K sin límite, 40 % ($177) · eval 2c · corte 900 · pide con 2500 | 29,6 / 33,6 % | 55 / 44 | 21,8 / 35,6 % | 1,7 / 12,1 % | 6.734 / 4.316 | sí / no |
| 19 | FundedNext Flex 50K ($74,99) · eval 1c · corte 750 · pide apenas puede | 28,7 / 30,4 % | 65 / 63 | 0,3 / 1,4 % | 0,0 / 0,0 % | 5.960 / 5.310 | sí / sí |
| 20 | MFFU Rapid EOD 50K sin límite ($275) · eval 3c · corte 810 · deja 2100 † | 28,6 / 23,6 % | 40 / 34 | 55,2 / 73,2 % | 22,1 / 40,1 % | -825 / -825 | no / no |
| 21 | FundedNext Flex 50K ($74,99) · eval 1c · corte 900 · pide con 750 | 27,8 / 29,3 % | 67 / 66 | 0,4 / 1,3 % | 0,0 / 0,0 % | 6.325 / 5.861 | sí / sí |
| 22 | FundedNext Flex 50K ($74,99) · eval 2c · corte 900 · pide con el tope | 27,7 / 30,1 % | 61 / 57 | 10,2 / 19,1 % | 0,2 / 2,7 % | 6.805 / 6.057 | sí / sí |
| 23 | FundedNext Flex 50K ($74,99) · eval 3c · corte 750 · pide con el tope † | 27,6 / 28,8 % | 55 / 52 | 24,6 / 29,6 % | 0,8 / 6,7 % | 6.067 / 5.390 | sí / no |
| 24 | Lucid Flex 50K sin límite, 40 % ($177) · eval 1c · corte 1080 · pide con 1000 | 27,1 / 27,8 % | 64 / 61 | 3,3 / 10,8 % | 0,1 / 2,3 % | 5.400 / 4.085 | sí / sí |
| 25 | FundedNext Flex 50K ($74,99) · eval 2c · corte 750 · pide con el tope | 26,4 / 28,5 % | 63 / 57 | 11,1 / 19,9 % | 0,6 / 3,4 % | 6.475 / 6.098 | sí / sí |
| 26 | MFFU Rapid EOD 50K sin límite ($275) · eval 2c · corte 675 · deja 2100 | 26,4 / 26,7 % | 46 / 40 | 47,1 / 60,4 % | 10,7 / 32,6 % | 1.607 / -825 | no / no |
| 27 | MFFU Rapid EOD 50K sin límite ($275) · eval 2c · corte 810 · deja 2100 | 26,4 / 29,2 % | 46 / 38 | 45,5 / 59,1 % | 9,2 / 29,2 % | 2.265 / -825 | no / no |
| 28 | Lucid Flex 50K sin límite, 40 % ($177) · eval 1c · corte 900 · pide con 1000 | 26,0 / 28,5 % | 65 / 61 | 3,1 / 11,0 % | 0,1 / 1,5 % | 5.297 / 3.946 | sí / sí |
| 29 | FundedNext Flex 50K ($74,99) · eval 1c · corte 750 · pide con 750 | 25,5 / 27,1 % | 70 / 67 | 0,4 / 1,6 % | 0,0 / 0,0 % | 6.202 / 5.709 | sí / sí |
| 30 | MFFU Rapid EOD 50K sin límite ($275) · eval 3c · corte 675 · deja 2100 † | 24,8 / 25,7 % | 41 / 34 | 58,8 / 71,5 % | 20,4 / 42,5 % | -825 / -825 | no / no |
| 31 | MFFU Rapid EOD 50K con límite 1.000 ($200) · eval 2c · corte 675 · deja 2100 | 24,3 / 21,9 % | 57 / 55 | 29,8 / 47,5 % | 2,5 / 18,2 % | 5.663 / -108 | no / no |
| 32 | MFFU Rapid EOD 50K con límite 1.000 ($200) · eval 3c · corte 810 · deja 2100 † | 24,1 / 18,3 % | 52 / 46 | 41,6 / 71,6 % | 6,7 / 24,5 % | 3.221 / -1.000 | no / no |
| 33 | MFFU Rapid EOD 50K con límite 1.000 ($200) · eval 2c · corte 810 · deja 2100 | 23,8 / 24,6 % | 57 / 54 | 30,9 / 44,5 % | 2,0 / 18,7 % | 6.045 / 739 | no / no |
| 34 | MFFU Rapid EOD 50K sin límite ($275) · eval 3c · corte 810 · deja 2600 † | 23,0 / 19,0 % | 45 / 39 | 54,3 / 72,8 % | 22,1 / 41,2 % | -825 / -825 | no / no |
| 35 | MFFU Rapid EOD 50K sin límite ($275) · eval 2c · corte 675 · deja 2600 | 22,3 / 22,6 % | 51 / 44 | 47,0 / 60,3 % | 10,6 / 32,7 % | 2.131 / -825 | no / no |
| 36 | MFFU Rapid EOD 50K sin límite ($275) · eval 2c · corte 810 · deja 2600 | 22,3 / 23,8 % | 50 / 42 | 45,8 / 60,3 % | 9,3 / 30,0 % | 3.046 / -825 | no / no |
| 37 | MFFU Rapid EOD 50K con límite 1.000 ($200) · eval 3c · corte 675 · deja 2100 † | 22,0 / 21,1 % | 51 / 45 | 46,1 / 66,1 % | 7,0 / 22,4 % | 1.669 / -1.000 | no / no |
| 38 | Lucid Flex 50K sin límite, 40 % ($177) · eval 3c · corte 1080 · pide con 4000 | 20,6 / 21,4 % | 57 / 49 | 34,4 / 51,1 % | 5,5 / 21,5 % | 6.876 / -855 | no / no |
| 39 | MFFU Rapid EOD 50K sin límite ($275) · eval 3c · corte 675 · deja 2600 † | 20,6 / 21,2 % | 46 / 38 | 58,0 / 70,7 % | 20,6 / 43,5 % | -825 / -825 | no / no |
| 40 | MFFU Rapid EOD 50K con límite 1.000 ($200) · eval 2c · corte 675 · deja 2600 | 20,5 / 17,6 % | 60 / 59 | 29,9 / 47,3 % | 2,4 / 18,4 % | 6.605 / 67 | no / no |
| 41 | MFFU Rapid EOD 50K con límite 1.000 ($200) · eval 2c · corte 810 · deja 2600 | 20,5 / 19,1 % | 61 / 58 | 30,7 / 45,8 % | 2,0 / 19,1 % | 6.815 / 343 | no / no |
| 42 | MFFU Rapid EOD 50K con límite 1.000 ($200) · eval 3c · corte 810 · deja 2600 † | 20,1 / 13,7 % | 56 / 51 | 41,3 / 70,9 % | 6,4 / 24,4 % | 3.686 / -1.000 | no / no |
| 43 | MFFU Rapid EOD 50K con límite 1.000 ($200) · eval 3c · corte 675 · deja 2600 † | 19,4 / 17,4 % | 55 / 50 | 45,5 / 65,8 % | 7,0 / 23,3 % | 2.009 / -1.000 | no / no |
| 44 | Lucid Flex 50K sin límite, 40 % ($177) · eval 2c · corte 1080 · pide con 4000 | 19,3 / 20,3 % | 69 / 58 | 21,1 / 37,1 % | 2,1 / 13,0 % | 7.761 / 4.884 | sí / no |
| 45 | FundedNext Flex 50K ($74,99) · eval 1c · corte 900 · pide con el tope | 19,2 / 20,6 % | 80 / 78 | 0,4 / 2,1 % | 0,0 / 0,0 % | 6.639 / 6.471 | sí / sí |
| 46 | Lucid Flex 50K sin límite, 40 % ($177) · eval 3c · corte 900 · pide con 4000 | 18,8 / 19,6 % | 57 / 52 | 35,9 / 51,6 % | 6,6 / 23,4 % | 6.492 / -855 | no / no |
| 47 | Lucid Flex 50K sin límite, 40 % ($177) · eval 1c · corte 1080 · pide con 2500 | 18,4 / 18,4 % | 77 / 73 | 5,2 / 14,9 % | 0,2 / 3,4 % | 6.476 / 5.151 | sí / sí |
| 48 | Lucid Flex 50K sin límite, 40 % ($177) · eval 2c · corte 900 · pide con 4000 | 18,1 / 19,7 % | 71 / 58 | 23,0 / 38,8 % | 1,7 / 13,5 % | 7.584 / 4.176 | sí / no |
| 49 | Lucid Flex 50K sin límite, 40 % ($177) · eval 1c · corte 900 · pide con 2500 | 17,2 / 18,6 % | 80 / 74 | 4,9 / 14,9 % | 0,2 / 2,6 % | 6.372 / 5.040 | sí / sí |
| 50 | FundedNext Flex 50K ($74,99) · eval 1c · corte 750 · pide con el tope | 17,0 / 19,1 % | 85 / 83 | 0,4 / 2,7 % | 0,0 / 0,0 % | 6.637 / 6.388 | sí / sí |
| 51 | MFFU Rapid EOD 50K con límite 1.000 ($200) · eval 1c · corte 810 · deja 2100 | 17,0 / 14,8 % | 81 / 82 | 4,6 / 19,5 % | 0,2 / 2,5 % | 7.221 / 3.365 | sí / sí |
| 52 | MFFU Rapid EOD 50K sin límite ($275) · eval 1c · corte 810 · deja 2100 | 16,1 / 18,2 % | 72 / 65 | 19,6 / 35,3 % | 1,0 / 12,9 % | 5.665 / 2.733 | sí / no |
| 53 | MFFU Rapid EOD 50K con límite 1.000 ($200) · eval 1c · corte 675 · deja 2100 | 13,7 / 14,9 % | 84 / 82 | 4,9 / 20,8 % | 0,2 / 3,8 % | 6.512 / 3.253 | sí / sí |
| 54 | MFFU Rapid EOD 50K con límite 1.000 ($200) · eval 1c · corte 810 · deja 2600 | 13,4 / 11,5 % | 87 / 89 | 4,7 / 20,1 % | 0,2 / 2,9 % | 7.953 / 3.657 | sí / sí |
| 55 | MFFU Rapid EOD 50K sin límite ($275) · eval 1c · corte 675 · deja 2100 | 13,2 / 18,7 % | 76 / 65 | 21,9 / 33,6 % | 1,2 / 12,8 % | 5.406 / 2.871 | sí / no |
| 56 | MFFU Rapid EOD 50K sin límite ($275) · eval 1c · corte 810 · deja 2600 | 13,2 / 15,0 % | 79 / 70 | 20,7 / 37,0 % | 1,1 / 13,9 % | 7.263 / 3.140 | sí / no |
| 57 | MFFU Rapid EOD 50K sin límite ($275) · eval 3c · corte 810 · deja 4100 † | 12,8 / 10,7 % | 60 / 56 | 53,9 / 71,0 % | 22,3 / 40,9 % | -825 / -825 | no / no |
| 58 | MFFU Rapid EOD 50K sin límite ($275) · eval 2c · corte 810 · deja 4100 | 12,4 / 13,5 % | 65 / 58 | 45,5 / 59,7 % | 9,5 / 30,5 % | 3.342 / -825 | no / no |
| 59 | MFFU Rapid EOD 50K sin límite ($275) · eval 3c · corte 675 · deja 4100 † | 12,3 / 11,6 % | 60 / 54 | 57,6 / 69,9 % | 20,5 / 43,2 % | -825 / -825 | no / no |
| 60 | MFFU Rapid EOD 50K con límite 1.000 ($200) · eval 3c · corte 675 · deja 4100 † | 11,9 / 9,8 % | 70 / 64 | 45,5 / 64,6 % | 7,0 / 22,9 % | 2.647 / -1.000 | no / no |
| 61 | MFFU Rapid EOD 50K con límite 1.000 ($200) · eval 3c · corte 810 · deja 4100 † | 11,5 / 8,2 % | 72 / 65 | 41,6 / 69,6 % | 6,5 / 24,0 % | 4.428 / -1.000 | no / no |
| 62 | MFFU Rapid EOD 50K sin límite ($275) · eval 2c · corte 675 · deja 4100 | 11,5 / 12,4 % | 67 / 59 | 47,1 / 60,4 % | 10,7 / 33,2 % | 3.088 / -825 | no / no |
| 63 | MFFU Rapid EOD 50K con límite 1.000 ($200) · eval 1c · corte 675 · deja 2600 | 11,3 / 12,7 % | 90 / 87 | 5,1 / 22,0 % | 0,2 / 4,1 % | 7.579 / 3.596 | sí / sí |
| 64 | MFFU Rapid EOD 50K con límite 1.000 ($200) · eval 2c · corte 675 · deja 4100 | 11,3 / 9,2 % | 78 / 73 | 30,2 / 48,5 % | 2,4 / 19,0 % | 7.041 / -581 | no / no |
| 65 | MFFU Rapid EOD 50K con límite 1.000 ($200) · eval 2c · corte 810 · deja 4100 | 11,2 / 10,2 % | 77 / 73 | 31,0 / 47,7 % | 2,0 / 19,3 % | 7.080 / -128 | no / no |
| 66 | MFFU Rapid EOD 50K sin límite ($275) · eval 1c · corte 675 · deja 2600 | 11,2 / 15,5 % | 82 / 70 | 22,5 / 35,3 % | 1,2 / 13,2 % | 6.696 / 3.044 | sí / no |
| 67 | Lucid Flex 50K sin límite, 40 % ($177) · eval 1c · corte 1080 · pide con 4000 | 10,6 / 12,4 % | 94 / 88 | 5,7 / 18,5 % | 0,2 / 4,0 % | 8.115 / 6.315 | sí / sí |
| 68 | Lucid Flex 50K sin límite, 40 % ($177) · eval 1c · corte 900 · pide con 4000 | 10,1 / 12,1 % | 96 / 90 | 5,7 / 18,2 % | 0,2 / 3,4 % | 7.938 / 6.315 | sí / sí |
| 69 | MFFU Rapid EOD 50K con límite 1.000 ($200) · eval 1c · corte 810 · deja 4100 | 8,3 / 7,0 % | 103 / 108 | 5,1 / 22,8 % | 0,2 / 3,7 % | 7.960 / 4.064 | sí / sí |
| 70 | MFFU Rapid EOD 50K sin límite ($275) · eval 1c · corte 810 · deja 4100 | 8,3 / 10,0 % | 97 / 82 | 21,1 / 39,8 % | 1,2 / 15,0 % | 7.314 / 3.662 | sí / no |
| 71 | MFFU Rapid EOD 50K con límite 1.000 ($200) · eval 1c · corte 675 · deja 4100 | 6,7 / 6,2 % | 106 / 109 | 5,3 / 24,7 % | 0,2 / 4,7 % | 7.552 / 4.061 | sí / sí |
| 72 | MFFU Rapid EOD 50K sin límite ($275) · eval 1c · corte 675 · deja 4100 | 6,7 / 8,6 % | 99 / 85 | 23,5 / 38,1 % | 1,3 / 14,1 % | 6.833 / 4.250 | sí / no |

Cumplen las restricciones en los dos períodos 26 de 72: Lucid Flex 50K sin límite diario, 40 % 6; MFFU Rapid EOD 50K sin límite diario 0; MFFU Rapid EOD 50K con límite diario 6; FundedNext Flex 50K 14.

## Cuentas condicionales (no pueden ser elegidas)

Les falta una regla o un precio en fuente primaria. Misma grilla y mismos caminos. De cada una, la de mayor primaria en 2020-22 entre las que cumplen; «confirmaría» es la prueba del punto 4 contra la base. Edge −35 % salvo la columna de edge completo.

| Cuenta | Qué falta | Cumplen en 2020-22 | Mejor configuración | Cobro ≤ 44 d | Caja agotada (−35 %) | Caja agotada (completo) | Neto 12 m (mediana) | ¿Confirmaría? |
|---|---|---|---|---|---|---|---|---|
| Lucid Flex 50K con límite diario, 40 % | el monto del límite diario ($1.200) sale de terceros | 15 de 18 | eval 3c · corte 1080 · pide con 1000 | 50,1 / 47,8 % | 19,2 / 34,1 % | 2,3 / 7,7 % | 6.181 / 3.200 | no: caja agotada con −35 % 34,1 % (tope 25 %) |
| Lucid Flex 50K sin límite, adicional de 50 % | el precio del adicional no está publicado (se estima $190) | 12 de 18 | eval 2c · corte 1350 · pide con 1000 | 53,5 / 52,3 % | 16,5 / 32,8 % | 2,0 / 7,9 % | 6.356 / 4.051 | no: caja agotada con −35 % 32,8 % (tope 25 %) |
| MFFU Builder 50K | el mínimo del día que califica no está publicado (se usa $150) | 12 de 12 | eval 3c · fondeada pide apenas puede, corte 0 | 39,4 / 34,7 % | 17,6 / 42,4 % | 1,7 / 12,2 % | 6.191 / 2.367 | no: no supera el margen en 2020-22; caja agotada con −35 % 42,4 % (tope 25 %); caja agotada con edge completo 12,2 % (tope 10 %); primaria 34,7 % no supera el 42,3 % de la base; neto 2.367 menor que 0,90 × 3.288 |
| MFFU Builder 50K (día que califica ≥ $250) | lectura adversa: día que califica ≥ $250 | 12 de 12 | eval 3c · fondeada pide apenas puede, corte 0 | 39,4 / 34,7 % | 17,6 / 42,5 % | 1,7 / 12,2 % | 6.162 / 2.367 | no: no supera el margen en 2020-22; caja agotada con −35 % 42,5 % (tope 25 %); caja agotada con edge completo 12,2 % (tope 10 %); primaria 34,7 % no supera el 42,3 % de la base; neto 2.367 menor que 0,90 × 3.288 |
| FundedNext Rapid Pro 50K sin límite diario | la consistencia de la eval: ninguna según el centro de ayuda | 18 de 18 | eval 3c · fondeada pide apenas puede, corte 250 | 69,4 / 64,3 % | 15,7 / 26,4 % | 2,2 / 5,4 % | 5.438 / 5.054 | no: caja agotada con −35 % 26,4 % (tope 25 %) |
| FundedNext Rapid Pro 50K sin límite diario (eval con 40 %) | lectura adversa: consistencia de 40 % en la eval (sitio web) | 12 de 18 | eval 2c · fondeada pide apenas puede, corte 250 | 55,6 / 53,7 % | 12,4 / 23,7 % | 1,3 / 6,0 % | 4.599 / 4.106 | sí |
| FundedNext Rapid Pro 50K con límite diario | la consistencia de la eval (ninguna según el centro de ayuda) y el precio del reset | 18 de 18 | eval 3c · fondeada pide apenas puede, corte 250 | 68,0 / 58,4 % | 8,6 / 24,3 % | 0,7 / 4,1 % | 6.048 / 4.466 | sí |
| FundedNext Rapid Pro 50K con límite diario (eval con 40 %) | lectura adversa: consistencia de 40 % en la eval (sitio web) | 18 de 18 | eval 3c · fondeada pide apenas puede, corte 250 | 51,2 / 49,8 % | 17,9 / 33,7 % | 1,6 / 7,1 % | 4.110 / 2.873 | no: caja agotada con −35 % 33,7 % (tope 25 %); neto 2.873 menor que 0,90 × 3.288 |

## Lecturas de sensibilidad (informativas)

### Cupones

Lucid −30 % (50K sin límite: $123,90); MFFU con el código CLUB (50 % la primera, 40 % las demás: $137,50 / $165 sin límite, $100 / $120 con él); FundedNext no tiene. La base lleva su cupón ($67,90). De cada cuenta, la mejor de 2020-22 entre las que cumplen con cupón. Edge −35 %.

| Configuración | Precio | Cobro ≤ 44 d | Caja agotada (−35 %) | Caja agotada (completo) | Neto 12 m (mediana) | Cumple 2020-22 / 2023-26 | ¿Pasaría el punto 4? |
|---|---|---|---|---|---|---|---|
| Lucid Flex 25K (c) $97 sin límite, 40 % · eval 1c · corte 450 **(base con cupón)** | $67,90 | 42,3 / 42,3 % | 4,0 / 7,1 % | 0,0 / 0,4 % | 4.759 / 3.996 | sí / sí | — |
| Lucid Flex 50K sin límite, 40 % ($177) · eval 3c · corte 1080 · pide con 1000 **(elegida con cupones)** | $123,90 | 53,9 / 56,1 % | 15,2 / 27,8 % | 0,9 / 6,1 % | 6.763 / 4.631 | sí / no | no: caja agotada con −35 % 27,8 % (tope 25 %) |
| MFFU Rapid EOD 50K sin límite ($275) · eval 2c · corte 675 · deja 2100 | $137,50 la primera, $165 las nuevas, $165 el reset | 27,1 / 30,5 % | 19,7 / 30,3 % | 1,5 / 8,4 % | 6.748 / 5.199 | sí / no | no: caja agotada con −35 % 30,3 % (tope 25 %); primaria 30,5 % no supera el 42,3 % de la base |
| MFFU Rapid EOD 50K con límite 1.000 ($200) · eval 2c · corte 675 · deja 2100 | $100 la primera, $120 las nuevas, $120 el reset | 24,4 / 21,9 % | 12,9 / 25,1 % | 0,3 / 5,0 % | 7.730 / 3.915 | sí / no | no: caja agotada con −35 % 25,1 % (tope 25 %); primaria 21,9 % no supera el 42,3 % de la base |
| FundedNext Flex 50K ($74,99) · eval 3c · corte 900 · pide apenas puede † | $74,99 las 2 primeras compras; después $84,99 la nueva y $82,99 el reset | 50,3 / 56,9 % | 21,9 / 24,2 % | 0,3 / 6,0 % | 5.876 / 4.910 | sí / sí | sí |
| Lucid Flex 50K sin límite, 40 % ($177) · eval 2c · corte 1080 · pide con 1000 *(elegida por la regla a precio de lista)* | $123,90 | 49,9 / 49,5 % | 4,7 / 13,8 % | 0,2 / 1,8 % | 6.918 / 5.947 | sí / sí | sí |

Con cupones cumplen en 2020-22 63 de 72. La regla con cupones da **sin cambio**: la mejor de 2020-22 es Lucid Flex 50K sin límite, 40 % ($177) · eval 3c · corte 1080 · pide con 1000 (53,9 %) y es la elegida; en 2023-26 caja agotada con −35 % 27,8 % (tope 25 %).

### FundedNext Flex 50K: el piso después de un retiro y el precio sin promoción

Lectura principal (dura): el piso se traba en +100 al primer retiro. Lectura blanda: no se traba. Precio sin promoción: $141,99 en todas las compras (centro de ayuda). Edge −35 %.

| Configuración | Lectura | Cobro ≤ 44 d | Caja agotada (−35 %) | Caja agotada (completo) | Neto 12 m (mediana) | Cumple 2020-22 / 2023-26 |
|---|---|---|---|---|---|---|
| eval 3c · corte 900 · pide apenas puede † | principal | 50,3 / 56,9 % | 21,9 / 24,2 % | 0,3 / 6,0 % | 5.876 / 4.910 | sí / sí |
| eval 3c · corte 900 · pide apenas puede † | piso sin trabar | 50,3 / 56,9 % | 19,2 / 21,2 % | 0,2 / 5,6 % | 6.291 / 5.555 | sí / sí |
| eval 3c · corte 900 · pide apenas puede † | a $141,99 | 49,6 / 54,5 % | 45,2 / 52,7 % | 3,4 / 24,0 % | 1.374 / -873 | no / no |
| eval 2c · corte 900 · pide apenas puede | principal | 48,5 / 47,2 % | 8,0 / 15,8 % | 0,2 / 2,1 % | 6.591 / 5.751 | sí / sí |
| eval 2c · corte 900 · pide apenas puede | piso sin trabar | 48,5 / 47,2 % | 6,8 / 15,0 % | 0,2 / 1,8 % | 6.735 / 6.029 | sí / sí |
| eval 2c · corte 900 · pide apenas puede | a $141,99 | 48,5 / 47,0 % | 28,2 / 44,2 % | 3,0 / 11,8 % | 5.089 / 1.903 | no / no |
| eval 2c · corte 750 · pide apenas puede | principal | 45,4 / 46,6 % | 8,6 / 15,8 % | 0,3 / 2,8 % | 6.377 / 5.723 | sí / sí |
| eval 2c · corte 750 · pide apenas puede | piso sin trabar | 45,4 / 46,6 % | 7,5 / 14,6 % | 0,3 / 2,6 % | 6.534 / 5.957 | sí / sí |
| eval 2c · corte 750 · pide apenas puede | a $141,99 | 45,4 / 46,3 % | 29,7 / 43,0 % | 3,0 / 12,4 % | 4.944 / 2.058 | no / no |

A $141,99 cumplen las restricciones en 2020-22 6 de 18 configuraciones de FundedNext Flex y en los dos períodos 6 (eval a 1c; la mejor cobra en 44 días 31,6 / 32,6 %, menos que la base). Con el piso sin trabar: 18 de 18 en 2020-22.

### Precio de equilibrio

Precio único más alto de la eval (en dólares enteros, el mismo en todas las compras) con el que la configuración todavía cumple: caja agotada ≤ 25 % y neto mediano > 0 con −35 %, caja agotada ≤ 10 % con edge completo. La columna final es el mínimo de las cuatro celdas.

| Configuración | Precio de hoy | −35 %, 2020-22 | −35 %, 2023-26 | Completo, 2020-22 | Completo, 2023-26 | Precio de equilibrio |
|---|---|---|---|---|---|---|
| Lucid Flex 25K (c) $97 sin límite, 40 % · eval 1c · corte 450 **(base)** | $97 | $142 | $105 | $200 | $135 | **$105** |
| Lucid Flex 50K sin límite, 40 % ($177) · eval 2c · corte 1080 · pide con 1000 **(elegida por la regla)** | $177 | $200 | $157 | $297 | $181 | **$157** |
| FundedNext Flex 50K ($74,99) · eval 3c · corte 900 · pide apenas puede *(mejor de 2020-22)* † | $74,99 las 2 primeras compras; después $84,99 la nueva y $82,99 el reset | $90 | $83 | $183 | $96 | **$83** |
| FundedNext Flex 50K ($74,99) · eval 2c · corte 900 · pide apenas puede | $74,99 las 2 primeras compras; después $84,99 la nueva y $82,99 el reset | $125 | $98 | $200 | $125 | **$98** |
| FundedNext Flex 50K ($74,99) · eval 2c · corte 750 · pide apenas puede | $74,99 las 2 primeras compras; después $84,99 la nueva y $82,99 el reset | $125 | $100 | $200 | $125 | **$100** |
| Lucid Flex 50K sin límite, 40 % ($177) · eval 3c · corte 1080 · pide con 1000 | $177 | $145 | $111 | $214 | $142 | **$111** |
| MFFU Rapid EOD 50K sin límite ($275) · eval 1c · corte 810 · deja 2100 | $275 | $333 | $250 | $500 | $250 | **$250** |
| MFFU Rapid EOD 50K sin límite ($275) · eval 3c · corte 810 · deja 2100 † | $275 | $146 | $99 | $200 | $125 | **$99** |
| MFFU Rapid EOD 50K con límite 1.000 ($200) · eval 1c · corte 810 · deja 2100 | $200 | $333 | $200 | $500 | $250 | **$200** |
| MFFU Rapid EOD 50K con límite 1.000 ($200) · eval 2c · corte 675 · deja 2100 | $200 | $166 | $116 | $250 | $142 | **$116** |

### Tope de FundedNext de 10 cuentas emitidas por mes

Fracción de caminos con más de 10 compras en 21 días hábiles seguidos (contando hasta que la caja se agota) y el máximo visto.

| Configuración | Completo | −35 % | Cero | Máximo de compras en 21 días |
|---|---|---|---|---|
| eval 3c · corte 900 · pide apenas puede † | 0,0 / 0,0 % | 2,1 / 0,5 % | 2,8 / 10,3 % | 14 |
| eval 2c · corte 900 · pide apenas puede | 0,0 / 0,0 % | 0,0 / 0,0 % | 0,0 / 0,0 % | 10 |
| eval 2c · corte 750 · pide apenas puede | 0,0 / 0,0 % | 0,0 / 0,0 % | 0,0 / 0,0 % | 10 |

## Lo que se ve y la regla no decide

**Todo lo de esta sección se leyó después de ver los dos períodos. No pasó por la confirmación pre-registrada y no es un resultado confirmado.** Además, el 2023-26 de las hermanas con reglas de octubre ya estaba visto antes de escribir el plan.

1. **FundedNext Flex 50K a $74,99 habría pasado la prueba del punto 4 con 3 configuraciones** (cumplen en 2020-22, superan el margen y pasan la prueba en 2023-26): eval 3c · corte 900 · pide apenas puede †: 50,3 / 56,9 %, caja agotada 21,9 / 24,2 % (completo 0,3 / 6,0 %), neto 5.876 / 4.910, Δ primaria en 2023-26 +14,6 [12,1; 17,2], pasaría el punto 4 en 72,9 % de los remuestreos de 2023-26; eval 2c · corte 900 · pide apenas puede: 48,5 / 47,2 %, caja agotada 8,0 / 15,8 % (completo 0,2 / 2,1 %), neto 6.591 / 5.751, Δ primaria en 2023-26 +4,9 [2,7; 7,1], pasaría el punto 4 en 100,0 % de los remuestreos de 2023-26; eval 2c · corte 750 · pide apenas puede: 45,4 / 46,6 %, caja agotada 8,6 / 15,8 % (completo 0,3 / 2,8 %), neto 6.377 / 5.723, Δ primaria en 2023-26 +4,3 [2,1; 6,5], pasaría el punto 4 en 100,0 % de los remuestreos de 2023-26. La base: 42,3 / 42,3 %, caja agotada 10,2 / 20,6 %, neto 4.336 / 3.288. La mejor de 2020-22 era una de ellas (FundedNext Flex 50K ($74,99) · eval 3c · corte 900 · pide apenas puede); el punto 3b la reemplazó por la Lucid Flex 50K, que quedó a 0,5 puntos, y esa Lucid no confirmó. **El veredicto «sin cambio» depende de esa cláusula, que estaba escrita antes de calcular.** Sin ella, FundedNext Flex habría pasado a 2023-26 y el veredicto máximo habría sido «cambio condicional» (noticias, hora de cierre y piso después de un retiro sin verificar), y la robustez de precios del punto 5 no se habría sostenido: a $141,99 agota la caja 45,2 / 52,7 % con −35 %. No se cambia la regla después de ver el resultado.
2. **La variante a 2 contratos es la que domina a la base a $97, no la de 3** (contra la base con cupón no la domina: ver la nota de la revisión al final de este punto). FundedNext Flex 50K ($74,99) · eval 2c · corte 900 · pide apenas puede: cobra antes (48,5 / 47,2 % contra 42,3 / 42,3 %), con menos caja agotada (8,0 / 15,8 % contra 10,2 / 20,6 %) y más neto mediano (6.591 / 5.751 contra 4.336 / 3.288), y no toca el tope de 30 micros. La de 3 contratos queda a 0,8 puntos del tope de caja agotada en 2023-26 (24,2 %; cumple en 72,9 % de los remuestreos). Con edge cero las dos pierden la caja como la base (neto mediano -980 / -980; caja agotada 69,4 / 70,2 % contra 73,5 / 76,0 % de la base). **Corrección de la revisión del 13-dic:** el $74,99 también es precio de cupón (FNFLEX), así que la comparación pareja es contra la base con el código de 30 % ($67,90). Ahí la FundedNext 2c es **peor** en caja agotada (8,0 / 15,8 % contra 4,0 / 7,1 %), en neto p10 (44 / −980 contra 431 / −416) y en año en pérdida (9,8 / 18,4 % contra 7,6 / 13,2 %), en los dos períodos; solo gana en cobro ≤ 44 días y en neto mediano (6.591 / 5.751 contra 4.759 / 3.996).
3. **Esa ventaja es del precio de promoción.** A $141,99 la misma configuración da caja agotada 28,2 / 44,2 % con −35 % y deja de cumplir; su precio de equilibrio es $98 (el de la de 3 contratos, $83; hoy paga $74,99 las dos primeras y $84,99 / $82,99 después). La base tampoco tiene mucho margen: su precio de equilibrio es $105 y hoy cuesta $97.
4. **Lucid Flex 50K a $177 queda afuera por la caja agotada, no por la velocidad.** Lucid Flex 50K sin límite, 40 % ($177) · eval 2c · corte 1080 · pide con 1000 cobra antes que la base (49,8 / 48,9 %), pero agota la caja 17,3 / 33,3 % con −35 %; su precio de equilibrio es $157. Las 6 configuraciones de Lucid 50K que cumplen en los dos períodos son todas de eval a 1 contrato y la mejor cobra en 44 días 27,1 / 27,8 %, menos que la base. Con el código de 30 % ($123,90) la misma configuración da 49,9 / 49,5 %, caja agotada 4,7 / 13,8 % y neto 6.918 / 5.947 contra 4,0 / 7,1 % y 4.759 / 3.996 de la base con cupón: pasaría la prueba del punto 4, pero la regla con cupones no la elige (elige la de 3 contratos, que no confirma).
5. **La regla elige en el borde de la caja.** En las 72 configuraciones la caja agotada con −35 % sube de 2020-22 a 2023-26 (mediana +14,1 puntos; la base +10,4). La de mayor primaria entre las que cumplen en 2020-22 suele estar cerca del tope y lo cruza en 2023-26; pasó con la lectura principal y con la de cupones.
6. **MFFU Rapid EOD 50K no compite en velocidad a los precios de hoy.** La mejor que cumple: MFFU Rapid EOD 50K sin límite ($275) · eval 1c · corte 810 · deja 2100: 16,1 / 18,2 %; MFFU Rapid EOD 50K con límite 1.000 ($200) · eval 1c · corte 810 · deja 2100: 17,0 / 14,8 %. Sin mirar las restricciones: MFFU Rapid EOD 50K sin límite ($275) · eval 3c · corte 810 · deja 2100: 28,6 / 23,6 % con caja agotada 55,2 / 73,2 %; MFFU Rapid EOD 50K con límite 1.000 ($200) · eval 2c · corte 675 · deja 2100: 24,3 / 21,9 % con caja agotada 29,8 / 47,5 %. La base da 42,3 / 42,3 %.
7. **La cuenta condicional que más cobra es la FundedNext Rapid Pro 50K, y depende de una regla sin verificar.** Sin consistencia en la eval (centro de ayuda): 69,4 / 64,3 % sin el límite diario (no confirmaría: caja agotada con −35 % 26,4 % (tope 25 %)) y 68,0 / 58,4 % con él (confirmaría). Con 40 % de consistencia en la eval (sitio web): 55,6 / 53,7 % (confirmaría) y 51,2 / 49,8 % (no confirmaría: caja agotada con −35 % 33,7 % (tope 25 %); neto 2.873 menor que 0,90 × 3.288). Saber cuál de las dos lecturas vale es lo que más movería este cuadro. El experimento 18b mide la Rapid Pro 25K; acá no se repite.

Qué haría falta para reabrir la pregunta (cada cosa es un dato, no una corrida): la política de noticias, la hora de cierre y el piso después de un retiro de FundedNext Flex por escrito; cuánto dura el precio de $74,99; y la consistencia de la eval de la Rapid Pro. Con eso, un experimento nuevo con su propio plan; este no se reinterpreta.

## Qué no está modelado

- Los topes de micros y el plan de escala de cada firma. Las filas con † son eval a 3 contratos en cuentas de 30 micros (MFFU Rapid EOD, FundedNext Flex): tocarían el tope en 0,02 % de las entradas.
- MFFU Rapid: la prohibición de operar ±2 minutos alrededor de noticias Tier 1 en la fondeada y el pase a Live. Lucid: los retiros *On Demand* y el paso a Live después del quinto retiro (la simulación compra otra eval).
- FundedNext: el monitor de operaciones de menos de 10 segundos, la política de noticias, la hora de cierre, el tope de 10 cuentas por mes (solo se cuenta cuántos caminos lo pasarían) y qué pasa después del quinto retiro de la Flex (la simulación compra otra eval).
- La demora entre pedir un retiro y cobrarlo (la caja cuenta el cobro el día del pedido), VPS y datos de mercado.
- La comisión real de cada firma (la investigación usa $1,90 en todas) y el deslizamiento más allá de 1 tick por lado.
- MFFU Rapid 50K no EOD (drawdown intradía en la fondeada: los caminos no guardan el máximo de cada minuto), Lucid Pro 50K, FundedNext Rapid Daily, fondeada a 2 contratos: no se midieron.
- Los precios de Lucid ($177, $127, cupón) y el de la MFFU con límite diario ($200) salen de terceros; el del adicional de 50 % de Lucid es una estimación.
- La estrategia se diseñó conociendo 2020-26: 2023-26 no es fuera de muestra para el edge, solo para esta elección. Y el 2023-26 de las 50K con reglas de octubre ya estaba visto.
- Los caminos son remuestreos por bloques de 21 días de la historia: los intervalos de este informe miden el ruido de ese sorteo, no lo que el mercado puede hacer distinto.

## Archivos

- Plan: `docs/PLAN_2026-12-12_exp20.md` (commit 37ca4c4).
- Script: `research/mine/exp20_50k.py` (`--selftest` para los controles; `--md` rearma este informe desde el JSON). Corrida completa: 426 segundos con 2 procesos.
- Resultados: `research/mine/exp20_50k.json` (todas las configuraciones, las tres lecturas de precio, controles, intervalos y estabilidad).

## Revisión adversarial (2026-12-13)

Revisor independiente; informe, scripts y salidas en `docs/experimentos/revisiones/20_cuentas_50k/`. **El «sin cambio» se sostiene.** Una re-implementación propia
reproduce el motor en 24 celdas, 24.000 caminos y 6.048.000 días con 0 diferencias; el veredicto recalculado desde el JSON da lo mismo (42 elegibles, la mejor es
la FundedNext 3c con 50,3, el punto 3b elige la Lucid 2c 1080, que agota la caja 33,3 % en 2023-26); `--selftest` pasa los nueve controles.

| # | Hallazgo | Peso | Qué se hizo |
|---|---|---|---|
| 1 | La condición de Lucid «saldo mayor que el que dejó el último retiro» (centro de ayuda: «net cycle profit > 0») la lleva el motor desde `objective.py` y también `NQMaster.cs`, pero ni el plan ni el relevamiento del 12-dic la nombran | Bajo | Anotado acá. Sin la condición, el cobro ≤ 44 días es idéntico (el primer retiro no la toca); la caja agotada con −35 % se mueve ≤ 0,1 punto y la Lucid elegida sigue en 33,3 % en 2023-26 |
| 2 | «Domina a la base» vale contra la base a $97, no contra la base con cupón, que es la comparación pareja | Medio | Corregido en el punto 2 de «Lo que se ve», en `docs/ESTADO.md` y en la nota del vault |
| 3 | «50 % de la ganancia» del retiro puede ser del saldo o del ciclo (la fuente solo da el ejemplo del primer retiro). Afecta a las dos firmas | Bajo | Anotado. Leída como ganancia del ciclo, el neto mediano con −35 % baja a 4.452 / 4.026 en la FundedNext 2c y a 3.316 / 2.657 en la base ($97): la ventaja en neto sigue, un tercio menor. Preguntar a Lucid y a FundedNext |
| 4 | Lookahead | — | Ninguno. El «edge cero» deja +0,86 $/día en 2020-22 (0,8 % del edge): despreciable |
| 5 | Operaciones de menos de 10 s (regla de FundedNext) | Bajo | Cota superior 3,9 % de la ganancia de las ganadoras (máximo 28,1 % en ventanas de 5 días; MOM1030 28,2 % de la suya). En la lista simulada la regla de 40 % no ata; la duración real en segundos solo sale de las ejecuciones de NT8. Última salida 15:56 ET, antes del cierre de FundedNext (16:10 ET) |
| 6 | El mutante que cambia la cantidad de compras con precio de promoción (2 → 10⁶) sobrevive al `--selftest`: ningún control compara parámetros con el relevamiento | Bajo | Hecho el 13-dic: control C en `--selftest` (primera, reset, reset y nueva = $317,96; a precio de lista 4 × $141,99 = $567,96). Detecta los mutantes de precio del reset, de cantidad de compras con promoción (2 → 1) y de precio de lista; autotest completo en 145 s, código 0 |

La robustez de la FundedNext 2c contra la base a $97 se sostiene sin promoción, con el cargo de 3,5 % y con reparto de 80 %, todo junto (neto 5.127 / 4.308,
caja agotada 9,3 / 18,4 %), y se cae a $141,99 en todas las compras (28,2 / 44,2 %). **Sin verificar:** las otras 15 Lucid 50K con la lectura literal, si el
motor de 1 minuto prohíbe llenar el objetivo en la barra de entrada, y la FundedNext 3c (a 0,8 puntos del tope en 2023-26) con el cargo de 3,5 % o sin promoción.
