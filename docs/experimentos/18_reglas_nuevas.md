# Experimento 18: qué cuenta cobra antes con las reglas de hoy — 2026-12-12

Regla pre-registrada: `docs/PLAN_2026-12-12_exp18.md` (commit 93957a2, antes de calcular). Script: `research/mine/exp18_new_rules.py` → `research/mine/exp18_new_rules.json`. Reglas y precios: `research/mine/propfirms_2026-12-12.md`. Una plaza, una eval a la vez, caja inicial $1.000, 252 días hábiles, 1000 caminos por período y por edge (los mismos del experimento 12). Cada celda es arranques 2020-22 / 2023-26. **Los precios de Lucid y de MFFU salen de terceros; las reglas de FTMO están mapeadas por inferencia.** Es una simulación: no promete ingresos.

## Veredicto

**Sin cambio.** La elegida de 2020-22 no confirma en 2023-26.

- Configuraciones que compiten: 44; cumplen las restricciones en 2020-22: 18.
- **Base** (lo que pasa si no se cambia nada): Lucid Flex 25K (c) $97 sin límite, 40 % · eval 1c · corte 560. Primer cobro en 44 días o menos con −35 % de edge: 41,4 % / 40,6 %. Restricciones: cumple en 2020-22 y cumple en 2023-26.
- **Mejor de 2020-22:** FundedNext Rapid Pro 25K · eval 2c · fondeada pide apenas puede, corte 250 (55,4 %). Mejor de Lucid: Lucid Flex 25K (d) $104 sin límite, 50 % · eval 1c · corte 562.5 (45,9 %).
- **Elegida por la regla:** FundedNext Rapid Pro 25K · eval 2c · fondeada pide apenas puede, corte 250: 55,4 % / 46,8 %.
- **Confirmación en 2023-26:** restricciones cumple; primaria 46,8 % contra 40,6 % de la base (gana); neto mediano a 12 meses con −35 % 1.318 contra 3.140 de la base (fuera del margen de 10 %). **No confirma.**
- **Corte de ganancia de la eval en Lucid (variante c, 1 contrato):** mejor de 2020-22 = Lucid Flex 25K (c) $97 sin límite, 40 % · eval 1c · corte 450 (42,3 % / 42,3 %) contra el corte actual de 560 (41,4 % / 40,6 %). **Cambia el preset.**
- **Lucid con límite diario (variante a) contra la base:** Lucid Flex 25K (a) $76 con límite 600, 40 % · eval 1c · corte 450: 29,9 % en 2020-22; en 2023-26 33,4 % contra 40,6 %, neto 2.370 contra 3.140. **No confirma.**
- **FTMO Growth 50K (condicional, no puede ser elegida):** FTMO Growth 50K · eval 4c · corte 1080 · fondeada pide apenas puede: 71,3 % en 2020-22; en 2023-26 71,5 % contra 40,6 % de la base, neto 5.267 contra 3.140; no confirmaría.

## Autotests

- A, el motor con los dos agregados reproduce `objective.seat_flow`: 142.200 caminos comparados, diferencia máxima 0 → pasa.
- B, la referencia con las reglas viejas reproduce el experimento 12 (edge −35 %, 2020-22 / 2023-26): cobro en 44 días 45,9 / 44,7 % (publicado 45,9 / 44,7), caja agotada 6,8 / 15,7 %, neto mediano 4.750 / 3.796 → pasa.
- C, cuotas mensuales contra un recorrido independiente del calendario: 6480 caminos, 0 diferencias → pasa.
- D, topes por número de retiro: 11328 retiros revisados, 0 fuera de tope; con los dos topes iguales el parámetro no cambia nada (diferencia 0) → pasa.

## Los tres casos: la elegida, la base y la mejor configuración de cada cuenta

La mejor de cada cuenta es la de mayor métrica primaria en 2020-22 entre las que cumplen las restricciones. El día mediano del primer cobro se calcula solo sobre los caminos que cobran.

### Edge completo

| Configuración | Precio | Cobro ≤ 22 d | Cobro ≤ 44 d | Cobro ≤ 66 d | Día del 1.er cobro (mediana) | 1.er cobro $ | Caja agotada | Neto 12 m (mediana) | Neto 12 m (p10) | Evals por año |
|---|---|---|---|---|---|---|---|---|---|---|
| FundedNext Rapid Pro 25K · eval 2c · fondeada pide apenas puede, corte 250 **(elegida)** | $44,99 la primera, $54,99 las nuevas, $52,99 el reset | 43,0 / 38,1 % | 76,1 / 70,5 % | 89,8 / 87,7 % | 25 / 28 | 540 / 540 | 0,0 / 0,7 % | 5.750 / 4.302 | 2.918 / 1.645 | 16,6 / 20,7 |
| Lucid Flex 25K (c) $97 sin límite, 40 % · eval 1c · corte 560 **(base)** | $97 | 29,6 / 22,0 % | 66,6 / 58,9 % | 84,0 / 77,8 % | 34 / 36 | 798 / 749 | 0,7 / 3,9 % | 8.234 / 6.672 | 4.028 / 1.963 | 9,3 / 12,3 |
| Lucid Flex 25K (a) $76 con límite 600, 40 % · eval 1c · corte 450 | $76 | 22,5 / 20,1 % | 57,8 / 52,9 % | 78,3 / 73,4 % | 38 / 41 | 781 / 690 | 0,2 / 1,2 % | 7.241 / 5.307 | 3.439 / 1.784 | 9,5 / 11,5 |
| Lucid Flex 25K (b) $83 con límite 600, 50 % · eval 1c · corte 562.5 | $83 | 26,1 / 19,3 % | 63,6 / 54,0 % | 82,2 / 74,6 % | 36 / 41 | 755 / 671 | 0,3 / 2,1 % | 7.632 / 5.356 | 3.781 / 1.518 | 9,6 / 11,4 |
| Lucid Flex 25K (c) $97 sin límite, 40 % · eval 1c · corte 450 | $97 | 30,4 / 23,6 % | 66,9 / 60,2 % | 84,6 / 78,6 % | 34 / 36 | 798 / 736 | 0,3 / 3,3 % | 8.395 / 6.929 | 4.183 / 2.335 | 9,0 / 12,1 |
| Lucid Flex 25K (d) $104 sin límite, 50 % · eval 1c · corte 562.5 | $104 | 33,3 / 26,2 % | 71,4 / 62,7 % | 86,5 / 80,8 % | 31 / 35 | 795 / 709 | 0,7 / 4,8 % | 8.631 / 6.933 | 4.577 / 1.865 | 9,2 / 12,4 |
| FTMO Growth 50K · eval 4c · corte 1080 · fondeada pide apenas puede *(condicional)* | $119 la primera, $119 las nuevas, $109 el reset, $119 por mes con la eval abierta | 55,5 / 55,2 % | 92,4 / 87,7 % | 97,9 / 93,3 % | 21 / 20 | 462 / 518 | 0,9 / 8,2 % | 18.238 / 13.696 | 9.632 / 3.753 | 6,4 / 12,9 |

### Edge −35 %

| Configuración | Precio | Cobro ≤ 22 d | Cobro ≤ 44 d | Cobro ≤ 66 d | Día del 1.er cobro (mediana) | 1.er cobro $ | Caja agotada | Neto 12 m (mediana) | Neto 12 m (p10) | Evals por año |
|---|---|---|---|---|---|---|---|---|---|---|
| FundedNext Rapid Pro 25K · eval 2c · fondeada pide apenas puede, corte 250 **(elegida)** | $44,99 la primera, $54,99 las nuevas, $52,99 el reset | 28,7 / 22,6 % | 55,4 / 46,8 % | 72,5 / 64,7 % | 37 / 41 | 540 / 540 | 6,1 / 16,8 % | 2.187 / 1.318 | -253 / -952 | 24,6 / 27,7 |
| Lucid Flex 25K (c) $97 sin límite, 40 % · eval 1c · corte 560 **(base)** | $97 | 15,5 / 13,2 % | 41,4 / 40,6 % | 60,2 / 59,1 % | 50 / 45 | 843 / 770 | 10,9 / 22,2 % | 4.085 / 3.140 | -970 / -970 | 12,9 / 16,2 |
| Lucid Flex 25K (a) $76 con límite 600, 40 % · eval 1c · corte 450 | $76 | 10,3 / 11,1 % | 29,9 / 33,4 % | 45,5 / 50,7 % | 63 / 58 | 874 / 723 | 12,8 / 13,7 % | 3.208 / 2.370 | -988 / -988 | 13,8 / 15,7 |
| Lucid Flex 25K (b) $83 con límite 600, 50 % · eval 1c · corte 562.5 | $83 | 11,3 / 12,0 % | 32,7 / 34,5 % | 49,7 / 52,1 % | 58 / 55 | 828 / 736 | 12,5 / 14,8 % | 3.285 / 2.551 | -996 / -996 | 13,7 / 15,5 |
| Lucid Flex 25K (c) $97 sin límite, 40 % · eval 1c · corte 450 | $97 | 16,5 / 14,3 % | 42,3 / 42,3 % | 61,0 / 60,6 % | 48 / 45 | 853 / 766 | 10,2 / 20,6 % | 4.336 / 3.288 | -935 / -970 | 12,6 / 16,0 |
| Lucid Flex 25K (d) $104 sin límite, 50 % · eval 1c · corte 562.5 | $104 | 18,8 / 15,5 % | 45,9 / 44,4 % | 65,7 / 61,5 % | 44 / 43 | 843 / 759 | 11,0 / 22,6 % | 4.483 / 3.330 | -936 / -936 | 12,7 / 16,1 |
| FTMO Growth 50K · eval 4c · corte 1080 · fondeada pide apenas puede *(condicional)* | $119 la primera, $119 las nuevas, $109 el reset, $119 por mes con la eval abierta | 34,5 / 33,9 % | 71,3 / 71,5 % | 81,6 / 76,5 % | 27 / 24 | 493 / 468 | 16,9 / 31,5 % | 8.425 / 5.267 | -892 / -908 | 14,4 / 21,6 |

### Edge cero

| Configuración | Precio | Cobro ≤ 22 d | Cobro ≤ 44 d | Cobro ≤ 66 d | Día del 1.er cobro (mediana) | 1.er cobro $ | Caja agotada | Neto 12 m (mediana) | Neto 12 m (p10) | Evals por año |
|---|---|---|---|---|---|---|---|---|---|---|
| FundedNext Rapid Pro 25K · eval 2c · fondeada pide apenas puede, corte 250 **(elegida)** | $44,99 la primera, $54,99 las nuevas, $52,99 el reset | 6,9 / 14,4 % | 14,6 / 28,2 % | 23,0 / 42,3 % | 49 / 41 | 540 / 540 | 88,2 / 73,9 % | -952 / -950 | -997 / -997 | 49,9 / 47,5 |
| Lucid Flex 25K (c) $97 sin límite, 40 % · eval 1c · corte 560 **(base)** | $97 | 5,7 / 7,5 % | 15,0 / 17,1 % | 24,8 / 27,4 % | 57 / 45 | 900 / 893 | 72,4 / 79,7 % | -970 / -970 | -970 / -970 | 23,6 / 27,9 |
| Lucid Flex 25K (a) $76 con límite 600, 40 % · eval 1c · corte 450 | $76 | 3,5 / 4,8 % | 9,1 / 14,5 % | 15,6 / 22,4 % | 67 / 59 | 900 / 780 | 75,7 / 76,3 % | -988 / -988 | -988 / -988 | 26,0 / 27,9 |
| Lucid Flex 25K (b) $83 con límite 600, 50 % · eval 1c · corte 562.5 | $83 | 2,8 / 6,4 % | 8,9 / 16,5 % | 16,4 / 25,9 % | 62 / 54 | 895 / 859 | 79,4 / 78,4 % | -996 / -996 | -996 / -996 | 25,6 / 28,4 |
| Lucid Flex 25K (c) $97 sin límite, 40 % · eval 1c · corte 450 | $97 | 5,8 / 8,0 % | 14,9 / 19,5 % | 24,5 / 30,4 % | 55 / 45 | 900 / 893 | 73,5 / 76,0 % | -970 / -970 | -970 / -970 | 23,9 / 27,7 |
| Lucid Flex 25K (d) $104 sin límite, 50 % · eval 1c · corte 562.5 | $104 | 7,1 / 8,6 % | 18,4 / 20,1 % | 30,8 / 30,7 % | 50 / 40 | 900 / 859 | 71,2 / 78,7 % | -936 / -936 | -936 / -936 | 23,3 / 27,7 |
| FTMO Growth 50K · eval 4c · corte 1080 · fondeada pide apenas puede *(condicional)* | $119 la primera, $119 las nuevas, $109 el reset, $119 por mes con la eval abierta | 14,5 / 11,1 % | 33,7 / 26,8 % | 37,3 / 28,8 % | 26 / 26 | 517 / 496 | 84,4 / 92,1 % | -892 / -912 | -991 / -991 | 42,2 / 51,4 |

## Todas las configuraciones que compiten, edge −35 % (ordenadas por la métrica primaria en 2020-22)

| # | Configuración | Cobro ≤ 44 d | Día del 1.er cobro | Caja agotada (−35 %) | Caja agotada (completo) | Neto 12 m (mediana) | Cumple en 2020-22 |
|---|---|---|---|---|---|---|---|
| 1 | FundedNext Rapid Pro 25K · eval 2c · fondeada pide apenas puede, corte 250 **(elegida)** | 55,4 / 46,8 % | 37 / 41 | 6,1 / 16,8 % | 0,0 / 0,7 % | 2.187 / 1.318 | sí |
| 2 | FundedNext Rapid Pro 25K · eval 2c · fondeada pide con el tope, corte 250 | 55,4 / 46,8 % | 37 / 41 | 6,1 / 16,8 % | 0,0 / 0,7 % | 2.187 / 1.318 | sí |
| 3 | Lucid Flex 25K (d) $104 sin límite, 50 % · eval 2c · corte 562.5 | 53,8 / 47,7 % | 31 / 31 | 30,0 / 46,0 % | 3,0 / 14,2 % | 3.843 / 691 | no |
| 4 | Lucid Flex 25K (d) $104 sin límite, 50 % · eval 2c · corte 468.75 | 53,2 / 51,0 % | 31 / 31 | 28,9 / 42,3 % | 2,4 / 17,8 % | 3.970 / 1.276 | no |
| 5 | Lucid Flex 25K (c) $97 sin límite, 40 % · eval 2c · corte 560 | 49,6 / 43,0 % | 34 / 34 | 33,4 / 51,2 % | 2,5 / 17,8 % | 3.184 / -915 | no |
| 6 | Lucid Flex 25K (c) $97 sin límite, 40 % · eval 2c · corte 450 | 48,4 / 47,0 % | 35 / 34 | 30,9 / 45,5 % | 2,0 / 11,7 % | 3.455 / 537 | no |
| 7 | Lucid Flex 25K (c) $97 sin límite, 40 % · eval 2c · corte 375 | 46,1 / 45,8 % | 36 / 35 | 31,4 / 43,6 % | 1,7 / 7,8 % | 3.219 / 851 | no |
| 8 | Lucid Flex 25K (d) $104 sin límite, 50 % · eval 1c · corte 562.5 | 45,9 / 44,4 % | 44 / 43 | 11,0 / 22,6 % | 0,7 / 4,8 % | 4.483 / 3.330 | sí |
| 9 | Lucid Flex 25K (d) $104 sin límite, 50 % · eval 1c · corte 468.75 | 44,1 / 43,1 % | 45 / 43 | 12,8 / 23,7 % | 0,6 / 5,0 % | 4.257 / 3.234 | sí |
| 10 | Lucid Flex 25K (c) $97 sin límite, 40 % · eval 1c · corte 450 | 42,3 / 42,3 % | 48 / 45 | 10,2 / 20,6 % | 0,3 / 3,3 % | 4.336 / 3.288 | sí |
| 11 | Lucid Flex 25K (c) $97 sin límite, 40 % · eval 1c · corte 560 **(base)** | 41,4 / 40,6 % | 50 / 45 | 10,9 / 22,2 % | 0,7 / 3,9 % | 4.085 / 3.140 | sí |
| 12 | MFFU Builder 25K · eval 2c · fondeada pide apenas puede, corte 0 | 41,0 / 36,9 % | 38 / 37 | 36,4 / 56,6 % | 4,9 / 17,6 % | 1.665 / -945 | no |
| 13 | Lucid Flex 25K (c) $97 sin límite, 40 % · eval 1c · corte 375 | 40,5 / 39,2 % | 50 / 47 | 10,8 / 20,3 % | 0,3 / 3,2 % | 4.096 / 3.393 | sí |
| 14 | FundedNext Rapid Pro 25K · eval 1c · fondeada pide apenas puede, corte 250 | 38,4 / 36,7 % | 55 / 57 | 0,9 / 3,7 % | 0,0 / 0,1 % | 1.468 / 1.361 | sí |
| 15 | FundedNext Rapid Pro 25K · eval 1c · fondeada pide con el tope, corte 250 | 38,4 / 36,7 % | 55 / 57 | 0,9 / 3,7 % | 0,0 / 0,1 % | 1.468 / 1.361 | sí |
| 16 | Lucid Flex 25K (b) $83 con límite 600, 50 % · eval 2c · corte 562.5 | 37,8 / 39,2 % | 44 / 41 | 34,0 / 44,1 % | 0,9 / 8,9 % | 2.196 / 30 | no |
| 17 | MFFU Builder 25K · eval 2c · fondeada pide apenas puede, corte 250 | 37,3 / 35,5 % | 39 / 39 | 48,5 / 64,2 % | 5,8 / 17,6 % | -553 / -945 | no |
| 18 | Lucid Flex 25K (b) $83 con límite 600, 50 % · eval 2c · corte 468.75 | 35,9 / 39,3 % | 46 / 41 | 32,8 / 42,0 % | 1,1 / 9,5 % | 2.339 / 259 | no |
| 19 | MFFU Builder 25K · eval 2c · fondeada pide con el tope, corte 0 | 34,7 / 31,9 % | 43 / 39 | 35,9 / 55,9 % | 4,9 / 18,2 % | 1.875 / -945 | no |
| 20 | Lucid Flex 25K (a) $76 con límite 600, 40 % · eval 2c · corte 560 | 33,4 / 32,9 % | 48 / 44 | 36,6 / 49,0 % | 1,7 / 10,1 % | 1.784 / -761 | no |
| 21 | Lucid Flex 25K (a) $76 con límite 600, 40 % · eval 2c · corte 375 | 32,9 / 37,5 % | 49 / 43 | 32,8 / 39,5 % | 0,9 / 5,2 % | 2.414 / 446 | no |
| 22 | Lucid Flex 25K (b) $83 con límite 600, 50 % · eval 1c · corte 562.5 | 32,7 / 34,5 % | 58 / 55 | 12,5 / 14,8 % | 0,3 / 2,1 % | 3.285 / 2.551 | sí |
| 23 | Lucid Flex 25K (a) $76 con límite 600, 40 % · eval 2c · corte 450 | 31,8 / 38,2 % | 50 / 43 | 36,4 / 42,1 % | 1,6 / 7,5 % | 1.915 / 161 | no |
| 24 | Lucid Flex 25K (b) $83 con límite 600, 50 % · eval 1c · corte 468.75 | 30,4 / 33,1 % | 62 / 57 | 14,2 / 17,8 % | 0,3 / 2,2 % | 3.089 / 2.243 | sí |
| 25 | Lucid Flex 25K (a) $76 con límite 600, 40 % · eval 1c · corte 450 | 29,9 / 33,4 % | 63 / 58 | 12,8 / 13,7 % | 0,2 / 1,2 % | 3.208 / 2.370 | sí |
| 26 | Lucid Flex 25K (a) $76 con límite 600, 40 % · eval 1c · corte 560 | 27,5 / 34,2 % | 67 / 57 | 13,4 / 14,8 % | 0,2 / 1,2 % | 3.132 / 2.278 | sí |
| 27 | FundedNext Rapid Pro 25K · eval 2c · fondeada pide apenas puede, corte 0 | 26,8 / 22,7 % | 64 / 66 | 12,0 / 31,9 % | 0,3 / 4,7 % | 982 / 178 | sí |
| 28 | FundedNext Rapid Pro 25K · eval 2c · fondeada pide con el tope, corte 0 | 26,8 / 22,7 % | 64 / 66 | 12,1 / 31,9 % | 0,3 / 4,7 % | 982 / 178 | sí |
| 29 | Lucid Flex 25K (a) $76 con límite 600, 40 % · eval 1c · corte 375 | 25,8 / 31,7 % | 69 / 59 | 12,2 / 13,5 % | 0,3 / 1,1 % | 3.109 / 2.376 | sí |
| 30 | MFFU Builder 25K · eval 1c · fondeada pide apenas puede, corte 250 | 25,0 / 31,1 % | 60 / 53 | 31,7 / 39,7 % | 1,6 / 6,7 % | 406 / -82 | no |
| 31 | MFFU Builder 25K · eval 1c · fondeada pide apenas puede, corte 0 | 23,4 / 28,7 % | 63 / 53 | 26,0 / 38,4 % | 2,1 / 6,6 % | 1.875 / 711 | no |
| 32 | MFFU Builder 25K · eval 1c · fondeada pide con el tope, corte 0 | 21,6 / 23,8 % | 65 / 58 | 25,5 / 37,8 % | 2,2 / 7,6 % | 1.875 / 760 | no |
| 33 | MFFU Builder 25K · eval 2c · fondeada pide con el tope, corte 250 | 21,6 / 20,6 % | 56 / 50 | 48,2 / 64,5 % | 5,3 / 20,8 % | -605 / -945 | no |
| 34 | MFFU Rapid EOD 25K · eval 1c · corte 405 · deja 1100 | 20,2 / 21,3 % | 51 / 50 | 57,7 / 62,2 % | 11,5 / 28,3 % | -870 / -870 | no |
| 35 | MFFU Rapid EOD 25K · eval 2c · corte 405 · deja 1100 | 18,5 / 21,2 % | 34 / 28 | 84,2 / 87,3 % | 26,3 / 47,5 % | -870 / -870 | no |
| 36 | MFFU Rapid EOD 25K · eval 1c · corte 337.5 · deja 1100 | 18,1 / 22,7 % | 53 / 48 | 57,5 / 60,1 % | 12,5 / 27,9 % | -870 / -870 | no |
| 37 | MFFU Rapid EOD 25K · eval 2c · corte 337.5 · deja 1100 | 17,0 / 20,6 % | 38 / 32 | 83,1 / 87,5 % | 23,9 / 46,0 % | -870 / -870 | no |
| 38 | MFFU Rapid EOD 25K · eval 1c · corte 405 · deja 1600 | 15,8 / 15,7 % | 56 / 55 | 58,5 / 64,1 % | 11,6 / 31,4 % | -870 / -870 | no |
| 39 | MFFU Rapid EOD 25K · eval 2c · corte 405 · deja 1600 | 15,5 / 17,3 % | 38 / 32 | 83,4 / 85,9 % | 27,1 / 47,6 % | -870 / -870 | no |
| 40 | MFFU Builder 25K · eval 1c · fondeada pide con el tope, corte 250 | 15,2 / 19,6 % | 76 / 64 | 34,1 / 41,8 % | 2,0 / 8,8 % | 340 / -112 | no |
| 41 | FundedNext Rapid Pro 25K · eval 1c · fondeada pide apenas puede, corte 0 | 15,0 / 18,6 % | 94 / 92 | 3,8 / 12,5 % | 0,0 / 0,9 % | 713 / 389 | sí |
| 42 | FundedNext Rapid Pro 25K · eval 1c · fondeada pide con el tope, corte 0 | 15,0 / 18,6 % | 94 / 92 | 3,8 / 12,5 % | 0,0 / 0,9 % | 713 / 389 | sí |
| 43 | MFFU Rapid EOD 25K · eval 2c · corte 337.5 · deja 1600 | 14,4 / 16,9 % | 41 / 36 | 82,7 / 86,1 % | 24,1 / 46,4 % | -870 / -870 | no |
| 44 | MFFU Rapid EOD 25K · eval 1c · corte 337.5 · deja 1600 | 14,2 / 16,4 % | 60 / 53 | 58,4 / 62,7 % | 13,4 / 30,4 % | -870 / -870 | no |

## Otras lecturas de precio y de regla (edge −35 %)

Sin valor de decisión salvo el punto 5 del plan. Cupón: Lucid −30 %; MFFU con el código CLUB (50 % la primera, 40 % las demás). Lectura adversa de FundedNext: precio de su sitio web y consistencia de 40 % en la eval.

| Configuración | Lectura | Precio | Cobro ≤ 44 d | Caja agotada | Neto 12 m (mediana) | Neto 12 m (p10) |
|---|---|---|---|---|---|---|
| FundedNext Rapid Pro 25K · eval 2c · fondeada pide apenas puede, corte 250 | precio del sitio web | $79,99 la primera, $99,99 las nuevas, $99,99 el reset | 55,3 / 46,1 % | 32,3 / 53,0 % | 660 / -940 | -980 / -980 |
| Lucid Flex 25K (c) $97 sin límite, 40 % · eval 1c · corte 560 | con cupón | $67,90 | 41,4 / 40,6 % | 4,5 / 8,8 % | 4.470 / 3.858 | 262 / -704 |
| Lucid Flex 25K (a) $76 con límite 600, 40 % · eval 1c · corte 450 | con cupón | $53,20 | 29,9 / 33,4 % | 3,7 / 4,2 % | 3.563 / 2.830 | -345 / -372 |
| Lucid Flex 25K (b) $83 con límite 600, 50 % · eval 1c · corte 562.5 | con cupón | $58,10 | 32,7 / 34,5 % | 3,9 / 4,6 % | 3.672 / 3.097 | -208 / -288 |
| Lucid Flex 25K (c) $97 sin límite, 40 % · eval 1c · corte 450 | con cupón | $67,90 | 42,3 / 42,3 % | 4,0 / 7,1 % | 4.759 / 3.996 | 431 / -416 |
| Lucid Flex 25K (d) $104 sin límite, 50 % · eval 1c · corte 562.5 | con cupón | $72,80 | 45,9 / 44,4 % | 4,3 / 9,0 % | 4.985 / 4.110 | 754 / -762 |

## Dentro de Lucid Flex 25K: variantes, contratos y corte de ganancia (edge −35 %)

| Configuración | Cobro ≤ 44 d | Día del 1.er cobro | Caja agotada | Neto 12 m (mediana) | Evals por año |
|---|---|---|---|---|---|
| Lucid Flex 25K (d) $104 sin límite, 50 % · eval 2c · corte 562.5 | 53,8 / 47,7 % | 31 / 31 | 30,0 / 46,0 % | 3.843 / 691 | 20,5 / 27,3 |
| Lucid Flex 25K (d) $104 sin límite, 50 % · eval 2c · corte 468.75 | 53,2 / 51,0 % | 31 / 31 | 28,9 / 42,3 % | 3.970 / 1.276 | 20,2 / 25,7 |
| Lucid Flex 25K (c) $97 sin límite, 40 % · eval 2c · corte 560 | 49,6 / 43,0 % | 34 / 34 | 33,4 / 51,2 % | 3.184 / -915 | 22,7 / 29,8 |
| Lucid Flex 25K (c) $97 sin límite, 40 % · eval 2c · corte 450 | 48,4 / 47,0 % | 35 / 34 | 30,9 / 45,5 % | 3.455 / 537 | 21,8 / 27,7 |
| Lucid Flex 25K (c) $97 sin límite, 40 % · eval 2c · corte 375 | 46,1 / 45,8 % | 36 / 35 | 31,4 / 43,6 % | 3.219 / 851 | 22,0 / 26,6 |
| Lucid Flex 25K (d) $104 sin límite, 50 % · eval 1c · corte 562.5 | 45,9 / 44,4 % | 44 / 43 | 11,0 / 22,6 % | 4.483 / 3.330 | 12,7 / 16,1 |
| Referencia: Flex 25K reglas viejas ($89, 50 %, 1 día) · eval 1c · corte 560 | 45,9 / 44,7 % | 45 / 44 | 6,8 / 15,7 % | 4.750 / 3.796 | 12,7 / 16,0 |
| Lucid Flex 25K (d) $104 sin límite, 50 % · eval 1c · corte 468.75 | 44,1 / 43,1 % | 45 / 43 | 12,8 / 23,7 % | 4.257 / 3.234 | 12,7 / 15,9 |
| Lucid Flex 25K (c) $97 sin límite, 40 % · eval 1c · corte 450 | 42,3 / 42,3 % | 48 / 45 | 10,2 / 20,6 % | 4.336 / 3.288 | 12,6 / 16,0 |
| Lucid Flex 25K (c) $97 sin límite, 40 % · eval 1c · corte 560 **(base)** | 41,4 / 40,6 % | 50 / 45 | 10,9 / 22,2 % | 4.085 / 3.140 | 12,9 / 16,2 |
| Lucid Flex 25K (c) $97 sin límite, 40 % · eval 1c · corte 375 | 40,5 / 39,2 % | 50 / 47 | 10,8 / 20,3 % | 4.096 / 3.393 | 12,4 / 15,4 |
| Lucid Flex 25K (b) $83 con límite 600, 50 % · eval 2c · corte 562.5 | 37,8 / 39,2 % | 44 / 41 | 34,0 / 44,1 % | 2.196 / 30 | 23,1 / 27,7 |
| Lucid Flex 25K (b) $83 con límite 600, 50 % · eval 2c · corte 468.75 | 35,9 / 39,3 % | 46 / 41 | 32,8 / 42,0 % | 2.339 / 259 | 22,6 / 26,6 |
| Lucid Flex 25K (a) $76 con límite 600, 40 % · eval 2c · corte 560 | 33,4 / 32,9 % | 48 / 44 | 36,6 / 49,0 % | 1.784 / -761 | 24,2 / 29,2 |
| Lucid Flex 25K (a) $76 con límite 600, 40 % · eval 2c · corte 375 | 32,9 / 37,5 % | 49 / 43 | 32,8 / 39,5 % | 2.414 / 446 | 22,7 / 26,9 |
| Lucid Flex 25K (b) $83 con límite 600, 50 % · eval 1c · corte 562.5 | 32,7 / 34,5 % | 58 / 55 | 12,5 / 14,8 % | 3.285 / 2.551 | 13,7 / 15,5 |
| Lucid Flex 25K (a) $76 con límite 600, 40 % · eval 2c · corte 450 | 31,8 / 38,2 % | 50 / 43 | 36,4 / 42,1 % | 1.915 / 161 | 23,4 / 27,5 |
| Lucid Flex 25K (b) $83 con límite 600, 50 % · eval 1c · corte 468.75 | 30,4 / 33,1 % | 62 / 57 | 14,2 / 17,8 % | 3.089 / 2.243 | 13,8 / 15,9 |
| Lucid Flex 25K (a) $76 con límite 600, 40 % · eval 1c · corte 450 | 29,9 / 33,4 % | 63 / 58 | 12,8 / 13,7 % | 3.208 / 2.370 | 13,8 / 15,7 |
| Lucid Flex 25K (a) $76 con límite 600, 40 % · eval 1c · corte 560 | 27,5 / 34,2 % | 67 / 57 | 13,4 / 14,8 % | 3.132 / 2.278 | 13,8 / 15,8 |
| Lucid Flex 25K (a) $76 con límite 600, 40 % · eval 1c · corte 375 | 25,8 / 31,7 % | 69 / 59 | 12,2 / 13,5 % | 3.109 / 2.376 | 13,7 / 15,2 |

La fila de referencia usa las reglas viejas ($89, 50 %, sin mínimo de días): es la cuenta del experimento 12, que ya no se vende así.

**Observación que la regla no decide.** La mejor configuración de Lucid en 2020-22 es Lucid Flex 25K (d) $104 sin límite, 50 % · eval 1c · corte 562.5: cobra en 44 días o menos 45,9 / 44,4 % contra 41,4 / 40,6 % de la base, con neto mediano 4.483 / 3.330 contra 4.085 / 3.140 y caja agotada 11,0 / 22,6 % contra 10,9 / 22,2 %. La regla solo llevaba a 2023-26 a la mejor de todas las firmas, así que esta comparación no pasó por la confirmación pre-registrada: es una lectura de la tabla hecha después de ver los dos períodos. No hay parámetro elegido de por medio (es la misma cuenta con la consistencia de 50 % comprada como opción), pero vale como indicio y no como resultado confirmado.

## FTMO Futures Growth 50K (condicional), edge −35 %

Todas las configuraciones probadas. "Cumple" = las tres restricciones del plan en ese período.

| Configuración | Cobro ≤ 44 d | Día del 1.er cobro | 1.er cobro $ | Caja agotada (−35 %) | Caja agotada (completo) | Neto 12 m −35 % (mediana) | Neto 12 m completo | Neto 12 m cero | Cuotas por año | Cumple 2020-22 / 2023-26 |
|---|---|---|---|---|---|---|---|---|---|---|
| FTMO Growth 50K · eval 4c · corte 1080 · fondeada pide apenas puede | 71,3 / 71,5 % | 27 / 24 | 493 / 468 | 16,9 / 31,5 % | 0,9 / 8,2 % | 8.425 / 5.267 | 18.238 / 13.696 | -892 / -912 | 1,1 / 1,3 | sí / no |
| FTMO Growth 50K · eval 3c · corte 1080 · fondeada pide apenas puede | 68,7 / 68,1 % | 29 / 28 | 570 / 487 | 15,2 / 25,5 % | 1,6 / 8,0 % | 8.471 / 6.282 | 17.312 / 13.422 | -892 / -892 | 1,8 / 1,6 | sí / no |
| FTMO Growth 50K · eval 4c · corte 900 · fondeada pide apenas puede | 66,0 / 71,3 % | 27 / 25 | 493 / 528 | 25,8 / 29,8 % | 1,0 / 6,1 % | 7.618 / 5.590 | 17.679 / 13.466 | -892 / -905 | 1,5 / 1,2 | no / no |
| FTMO Growth 50K · eval 3c · corte 900 · fondeada pide apenas puede | 64,5 / 67,8 % | 31 / 28 | 519 / 417 | 19,0 / 27,2 % | 2,3 / 8,4 % | 7.570 / 5.369 | 16.951 / 13.376 | -892 / -892 | 2,1 / 1,7 | sí / no |
| FTMO Growth 50K · eval 2c · corte 1080 · fondeada pide apenas puede | 63,4 / 60,4 % | 34 / 34 | 550 / 541 | 9,8 / 18,7 % | 1,5 / 4,1 % | 8.187 / 6.263 | 16.402 / 13.108 | -902 / -892 | 2,4 / 2,7 | sí / sí |
| FTMO Growth 50K · eval 4c · corte 1080 · fondeada pide con 500 | 59,8 / 60,7 % | 31 / 28 | 648 / 625 | 17,6 / 32,4 % | 0,9 / 8,3 % | 8.522 / 5.122 | 18.230 / 13.543 | -892 / -902 | 1,1 / 1,2 | sí / no |
| FTMO Growth 50K · eval 3c · corte 1080 · fondeada pide con 500 | 58,9 / 58,1 % | 32 / 31 | 673 / 642 | 16,2 / 26,0 % | 1,5 / 8,1 % | 8.335 / 6.118 | 17.381 / 13.330 | -892 / -892 | 1,8 / 1,6 | sí / no |
| FTMO Growth 50K · eval 2c · corte 900 · fondeada pide apenas puede | 57,9 / 55,9 % | 36 / 35 | 517 / 541 | 12,4 / 21,8 % | 1,4 / 4,0 % | 7.460 / 5.752 | 16.187 / 12.967 | -902 / -892 | 2,7 / 2,9 | sí / sí |
| FTMO Growth 50K · eval 4c · corte 900 · fondeada pide con 500 | 55,3 / 59,8 % | 31 / 28 | 617 / 656 | 26,0 / 30,7 % | 1,1 / 6,0 % | 7.486 / 5.410 | 17.570 / 13.382 | -892 / -902 | 1,5 / 1,2 | no / no |
| FTMO Growth 50K · eval 3c · corte 900 · fondeada pide con 500 | 54,6 / 57,0 % | 34 / 32 | 673 / 604 | 20,0 / 28,3 % | 2,4 / 8,8 % | 7.446 / 5.212 | 17.061 / 13.142 | -892 / -892 | 2,1 / 1,7 | sí / no |
| FTMO Growth 50K · eval 2c · corte 1080 · fondeada pide con 500 | 54,0 / 51,5 % | 38 / 38 | 689 / 664 | 10,4 / 19,5 % | 1,6 / 4,0 % | 8.291 / 6.104 | 16.381 / 13.199 | -902 / -892 | 2,3 / 2,7 | sí / sí |
| FTMO Growth 50K · eval 2c · corte 900 · fondeada pide con 500 | 48,9 / 47,2 % | 41 / 39 | 675 / 665 | 12,9 / 22,6 % | 1,3 / 3,9 % | 7.535 / 5.738 | 16.141 / 13.069 | -902 / -892 | 2,7 / 2,9 | sí / sí |
| FTMO Growth 50K · eval 4c · corte 1080 · fondeada pide con 1000 | 44,9 / 45,0 % | 40 / 36 | 1.042 / 1.055 | 20,6 / 35,1 % | 1,0 / 10,2 % | 8.633 / 4.682 | 19.058 / 13.982 | -892 / -902 | 1,0 / 1,2 | sí / no |
| FTMO Growth 50K · eval 3c · corte 1080 · fondeada pide con 1000 | 42,4 / 45,6 % | 44 / 37 | 1.049 / 1.055 | 19,1 / 29,4 % | 1,6 / 9,6 % | 8.205 / 5.691 | 18.254 / 13.560 | -892 / -892 | 1,6 / 1,5 | sí / no |
| FTMO Growth 50K · eval 4c · corte 900 · fondeada pide con 1000 | 40,4 / 45,9 % | 41 / 35 | 1.045 / 1.046 | 28,4 / 33,5 % | 1,7 / 9,3 % | 7.400 / 4.744 | 18.546 / 13.670 | -892 / -892 | 1,3 / 1,2 | no / no |
| FTMO Growth 50K · eval 2c · corte 1080 · fondeada pide con 1000 | 40,3 / 39,9 % | 48 / 44 | 1.055 / 1.051 | 12,0 / 23,6 % | 1,9 / 5,5 % | 8.402 / 5.987 | 17.536 / 13.352 | -902 / -893 | 2,2 / 2,5 | sí / sí |
| FTMO Growth 50K · eval 3c · corte 900 · fondeada pide con 1000 | 39,2 / 42,7 % | 44 / 39 | 1.055 / 1.041 | 22,7 / 31,8 % | 2,6 / 10,3 % | 7.450 / 4.917 | 18.112 / 13.287 | -892 / -892 | 1,9 / 1,6 | sí / no |
| FTMO Growth 50K · eval 2c · corte 900 · fondeada pide con 1000 | 36,0 / 37,7 % | 51 / 45 | 1.062 / 1.055 | 15,5 / 26,6 % | 1,5 / 5,4 % | 7.698 / 5.580 | 17.501 / 13.294 | -902 / -901 | 2,5 / 2,8 | sí / no |

La regla toma la mejor de 2020-22 por la métrica primaria (eval a 4 contratos), que en 2023-26 se queda sin caja más de lo permitido: por eso "no confirmaría". La eval a 2 contratos cumple las restricciones en los dos períodos, pero no es la que la regla elegía: es una **observación**, no un resultado confirmado. Antes de darle valor hay que verificar las reglas en el configurador de FTMO (está detrás de un login).

## Por qué rinden menos las variantes con límite diario

Descriptivo, no decide nada. A 1 contrato, días en que la pérdida del día toca el límite al cierre de algún minuto, cómo habrían terminado sin el límite y cuánto cuesta por día cortar ahí.

| Edge | Límite | Días que lo tocan | Cierre medio de esos días sin límite | Cierre medio con el corte | Costo por día | Como parte del resultado medio diario |
|---|---|---|---|---|---|---|
| Edge completo | $500 | 7,0 / 12,4 % | -350 / -388 | -528 / -540 | 12,6 / 18,8 | 12 / 18 % |
| Edge completo | $600 | 4,5 / 7,6 % | -402 / -506 | -641 / -643 | 10,6 / 10,4 | 10 / 10 % |
| Edge −35 % | $500 | 9,3 / 14,7 % | -348 / -380 | -533 / -540 | 17,3 / 23,6 | 25 / 35 % |
| Edge −35 % | $600 | 5,2 / 8,5 % | -402 / -496 | -640 / -651 | 12,3 / 13,2 | 18 / 20 % |

Los días que tocan el límite recuperan en promedio entre $137 y $239 antes del cierre. El límite los congela en la peor parte: cuesta entre 10 % y 35 % del resultado medio diario. La variante más barata de cada firma es la que trae el límite diario, y con esta estrategia sale más cara.

## Qué no está modelado

- **Precios.** Los de Lucid y MFFU salen de páginas de terceros; FundedNext muestra un precio en su centro de ayuda y otro en su sitio web. Confirmar en el checkout antes de pagar.
- **FundedNext:** el monitor de operaciones de menos de 10 segundos y qué pasa con el drawdown después de un retiro (se asume que no se traba).
- **MFFU Rapid:** la prohibición de operar ±2 minutos alrededor de noticias Tier 1 en la fondeada. Builder: el mínimo de un día que califica no está publicado (se tomó $100).
- **FTMO:** el mapeo de cifras por tamaño es inferido; no se modela "la mitad del pedido tiene que ser ganancia nueva del ciclo" ni un mínimo de días de la eval.
- **Lucid:** los retiros *On Demand* que habilita el límite diario, y el paso a cuenta real después del quinto retiro (la simulación compra otra eval).
- **MFFU Rapid 100K y 150K** no se midieron: su fondeada sigue el drawdown intradía y el motor de la fondeada es diario.
- El límite diario blando se modela como corte del día al tocar esa pérdida al cierre de un minuto; el mínimo de días de la eval, como días de espera sin riesgo.
- No incluye VPS ni datos de mercado. La estrategia se diseñó conociendo 2020-26: 2023-26 no es fuera de muestra para el edge, solo para esta elección.
