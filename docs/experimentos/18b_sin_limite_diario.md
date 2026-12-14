# Experimento 18b: las cuentas sin límite diario que el 18 no midió — 2026-12-12

Regla pre-registrada: `docs/PLAN_2026-12-12_exp18b.md` (commit ba24285, antes de calcular). Script: `research/mine/exp18b_no_dll.py` → `research/mine/exp18b_no_dll.json`; importa el motor del experimento 18 sin tocarlo. Reglas y precios: `research/mine/propfirms_2026-12-12.md`. Una plaza, una eval a la vez, caja inicial $1.000, 252 días hábiles, 1000 caminos por período y por edge, los mismos del experimento 18 (cifras pareadas). Cada celda es arranques 2020-22 / 2023-26. **El precio de MFFU sale de terceros; el de FundedNext, de su centro de ayuda (su sitio web muestra otro); las cifras de FTMO se mapearon por inferencia al correr esto.** El mismo día se confirmaron en páginas públicas de ftmo.com (`research/mine/propfirms_ftmo_2026-12-12.md`). Es una simulación: no promete ingresos.

**Qué clase de prueba es.** El experimento 18 ya mostró los dos períodos de las hermanas con límite diario, así que 2023-26 no es terreno nuevo: 18b llena un hueco con la misma regla, la misma grilla y los mismos caminos. No se agregó ninguna configuración después de mirar 2023-26.

## Veredicto

**Sin cambio.** La elegida de 2020-22 no confirma en 2023-26.

- Configuraciones nuevas que compiten: 16 (8 de FundedNext Rapid Pro 25K sin límite diario y 8 de MFFU Rapid EOD 25K sin límite diario); cumplen las tres restricciones en 2020-22: 8; de esas, las cumplen también en 2023-26: 6.
- **Base** (preset `Lucid25K` de hoy): Lucid Flex 25K (c) $97 sin límite, 40 % · eval 1c · corte 450. Primer cobro en 44 días o menos con −35 % de edge: 42,3 % / 42,3 %. Restricciones: cumple en 2020-22 y cumple en 2023-26.
- **Mejor nueva de 2020-22:** FundedNext Rapid Pro 25K sin límite diario · eval 2c · fondeada pide apenas puede, corte 250: 73,8 % contra 42,3 % de la base (31,5 puntos; el empate a favor de Lucid llega hasta 2,0).
- **Confirmación en 2023-26:** restricciones cumple; primaria 68,4 % contra 42,3 % de la base (gana); neto mediano a 12 meses con −35 % 2.147 contra 3.288 de la base, piso 2.959 (fuera del margen de 10 %). **No confirma.**
- Fuera de la regla (que solo lleva a 2023-26 a la mejor de 2020-22): de las 16 configuraciones nuevas, 0 cumplirían a la vez las restricciones de 2020-22 y la prueba completa de 2023-26 (restricciones, primaria mayor que la de la base y neto ≥ 90 % del de la base).
- **MFFU Rapid EOD 25K sin límite diario:** ninguna de sus 8 configuraciones cumple las restricciones en 2020-22. La que menos caja agota con −35 % (MFFU Rapid EOD 25K sin límite diario · eval 1c · corte 405 · deja 1100) lo hace en el 37,9 / 51,6 % de los caminos (tope 25 %), y su cobro en 44 días (33,7 / 33,0 %) queda debajo del de la base.
- `NQMaster.cs` y el preset `Lucid25K` no se tocan con ningún veredicto de este experimento.

## Lectura: cobra antes y deja menos

La mejor nueva de 2020-22 contra la base, los tres casos. "Cobrado" y "gastado en evals" son medias por camino con la caja de $1.000 (su diferencia es el neto medio).

| Caso | Cuenta | Cobro ≤ 44 d | Día del 1.er cobro (mediana) | Caja agotada | Neto 12 m (mediana) | Neto 12 m (p10) | Neto 12 m (media) | Cobrado (media) | Gastado en evals (media) | Evals por año |
|---|---|---|---|---|---|---|---|---|---|---|
| Edge completo | FundedNext sin límite | 85,7 / 88,6 % | 21 / 18 | 0,1 / 1,2 % | 7.202 / 6.037 | 3.999 / 2.902 | 7.192 / 6.047 | 8.433 / 7.705 | 1.241 / 1.658 | 16,9 / 22,8 |
| Edge completo | base | 66,9 / 60,2 % | 34 / 36 | 0,3 / 3,3 % | 8.395 / 6.929 | 4.183 / 2.335 | 8.301 / 6.711 | 9.169 / 7.865 | 868 / 1.154 | 9,0 / 12,1 |
| Edge −35 % | FundedNext sin límite | 73,8 / 68,4 % | 25 / 26 | 5,4 / 18,2 % | 3.637 / 2.147 | 618 / -947 | 3.632 / 2.202 | 5.442 / 4.262 | 1.810 / 2.060 | 25,5 / 31,9 |
| Edge −35 % | base | 42,3 / 42,3 % | 48 / 45 | 10,2 / 20,6 % | 4.336 / 3.288 | -935 / -970 | 4.287 / 3.259 | 5.444 / 4.648 | 1.156 / 1.389 | 12,6 / 16,0 |
| Edge cero | FundedNext sin límite | 38,4 / 40,3 % | 31 / 29 | 80,3 / 80,6 % | -945 / -945 | -993 / -991 | -679 / -669 | 1.025 / 1.060 | 1.704 / 1.729 | 47,6 / 50,3 |
| Edge cero | base | 14,9 / 19,5 % | 55 / 45 | 73,5 / 76,0 % | -970 / -970 | -970 / -970 | -243 / -290 | 1.048 / 1.109 | 1.290 / 1.399 | 23,9 / 27,7 |

- Con −35 % en 2023-26 la FundedNext cobra antes (día mediano 26 contra 45), pero en el año cobra $4.262 de media contra $4.648 de la base, compra 31,9 evals contra 16,0 y gasta en ellas $2.060 contra $1.389. Es el mismo canje de plata por tiempo que frenó a la eval de 2 contratos en los experimentos 15 y 16 y a la hermana con límite diario en el 18.
- Sacar el límite diario sí sirve: al mismo precio, el cobro en 44 días pasa de 55,4 / 46,8 % a 73,8 / 68,8 % y el neto mediano de 2.187 / 1.318 a 4.178 / 2.934. Los $20 más por eval lo bajan a 3.637 / 2.147: ni al precio de la hermana alcanzaría el piso de 2.959 en 2023-26.
- Por qué deja menos (descriptivo, −35 % de edge; la copia en Python de la fondeada cobra lo mismo que el motor, diferencia máxima 0): la política del motor pide siempre el máximo permitido ($600 en los tres primeros retiros), y eso deja la cuenta con un colchón mediano de $400 / 400 contra un drawdown de $1.000. El 88 / 87 % de las cuentas que cobran quiebra después (60 / 56 % de esas dentro de los 5 días hábiles del último retiro), cada cuenta que cobra da 1,84 / 1,80 retiros y solo el 3,4 / 3,3 % de las fondeadas llega al quinto.
- "Pide apenas puede" y "espera el tope" dan la misma cuenta (diferencia máxima 0 en cobro, caja agotada y neto entre las dos, en los tres edges): la regla del 40 % sobre el mejor día retrasa el pedido hasta que el saldo ya llega al tope de $600. La grilla heredada del 18 tiene, en los hechos, una sola política de retiro para FundedNext.

## Autotests

- **R, reproducción del experimento 18 por el camino de código de 18b:** 20 configuraciones (la base, las 8 FundedNext y las 8 MFFU Rapid con límite diario y las 3 FTMO sin cambios), 2.886 cifras comparadas contra `exp18_new_rules.json` (todas las celdas, métricas y lecturas de precio): diferencia máxima 0 → pasa. En la corrida completa, otra vez: 0 → pasa.
  - Lucid Flex 25K (c) $97 sin límite, 40 % · eval 1c · corte 450, edge −35 %: cobro en 44 días 42,3 / 42,3 % (publicado 42,3 / 42,3), caja agotada 10,2 / 20,6 % (10,2 / 20,6), neto mediano 4.336 / 3.288 (4.336 / 3.288).
  - FundedNext Rapid Pro 25K · eval 2c · fondeada pide apenas puede, corte 250, edge −35 %: cobro en 44 días 55,4 / 46,8 % (publicado 55,4 / 46,8), caja agotada 6,1 / 16,8 % (6,1 / 16,8), neto mediano 2.187 / 1.318 (2.187 / 1.318).
- **A, el motor reproduce `objective.seat_flow` día por día:** 70 configuraciones (todas las de este experimento, incluidas las lecturas de FTMO), 126.000 caminos comparados, diferencia máxima 0 → pasa.
- **P, las dos predicciones de FTMO escritas en el plan:** mínimo de 3 días = sin mínimo (diferencia máxima 0); retiro mínimo de $500 con "pide apenas puede" = la fila "pide con 500" del 18, y no cambia las otras dos políticas (diferencia máxima 0); 468 cifras → pasa.
- **S, sin límite diario de verdad:** 96 revisiones de configuraciones nuevas (32 por edge), 0 con algún corte de pérdida; contra la hermana con límite, 157.248 días-vector comparados: 13.512 tocan el límite y 13.496 de esos difieren; fuera de esos días, 0 diferencias → pasa.

## Los tres casos: la base y las 16 configuraciones nuevas

Ordenadas por la métrica primaria (cobro en 44 días o menos con −35 %) en 2020-22. El día mediano del primer cobro se calcula solo sobre los caminos que cobran. Precio principal de cada cuenta.

### Edge completo

| Configuración | Precio | Cobro ≤ 22 d | Cobro ≤ 44 d | Cobro ≤ 66 d | Día del 1.er cobro (mediana) | 1.er cobro $ | Caja agotada | Neto 12 m (mediana) | Neto 12 m (p10) | Evals por año |
|---|---|---|---|---|---|---|---|---|---|---|
| Lucid Flex 25K (c) $97 sin límite, 40 % · eval 1c · corte 450 **(base)** | $97 | 30,4 / 23,6 % | 66,9 / 60,2 % | 84,6 / 78,6 % | 34 / 36 | 798 / 736 | 0,3 / 3,3 % | 8.395 / 6.929 | 4.183 / 2.335 | 9,0 / 12,1 |
| FundedNext Rapid Pro 25K sin límite diario · eval 2c · fondeada pide apenas puede, corte 250 **(mejor nueva de 2020-22)** | $64,99 la primera, $74,99 las nuevas, $72,99 el reset | 53,7 / 60,5 % | 85,7 / 88,6 % | 96,2 / 96,0 % | 21 / 18 | 540 / 540 | 0,1 / 1,2 % | 7.202 / 6.037 | 3.999 / 2.902 | 16,9 / 22,8 |
| FundedNext Rapid Pro 25K sin límite diario · eval 2c · fondeada pide con el tope, corte 250 | $64,99 la primera, $74,99 las nuevas, $72,99 el reset | 53,7 / 60,5 % | 85,7 / 88,6 % | 96,2 / 96,0 % | 21 / 18 | 540 / 540 | 0,1 / 1,2 % | 7.202 / 6.037 | 3.999 / 2.902 | 16,9 / 22,8 |
| FundedNext Rapid Pro 25K sin límite diario · eval 1c · fondeada pide apenas puede, corte 250 | $64,99 la primera, $74,99 las nuevas, $72,99 el reset | 42,0 / 35,6 % | 74,7 / 70,8 % | 89,2 / 87,0 % | 27 / 29 | 540 / 540 | 0,0 / 0,8 % | 5.898 / 4.970 | 3.132 / 2.064 | 12,1 / 14,7 |
| FundedNext Rapid Pro 25K sin límite diario · eval 1c · fondeada pide con el tope, corte 250 | $64,99 la primera, $74,99 las nuevas, $72,99 el reset | 42,0 / 35,6 % | 74,7 / 70,8 % | 89,2 / 87,0 % | 27 / 29 | 540 / 540 | 0,0 / 0,8 % | 5.898 / 4.970 | 3.132 / 2.064 | 12,1 / 14,7 |
| FundedNext Rapid Pro 25K sin límite diario · eval 2c · fondeada pide apenas puede, corte 0 | $64,99 la primera, $74,99 las nuevas, $72,99 el reset | 31,8 / 24,6 % | 67,1 / 57,4 % | 85,5 / 77,4 % | 32 / 36 | 540 / 540 | 0,9 / 6,1 % | 4.188 / 3.355 | 2.343 / 1.044 | 7,6 / 10,5 |
| FundedNext Rapid Pro 25K sin límite diario · eval 2c · fondeada pide con el tope, corte 0 | $64,99 la primera, $74,99 las nuevas, $72,99 el reset | 31,7 / 24,6 % | 67,1 / 57,4 % | 85,5 / 77,4 % | 32 / 36 | 540 / 540 | 0,9 / 6,1 % | 4.188 / 3.355 | 2.343 / 1.044 | 7,6 / 10,5 |
| MFFU Rapid EOD 25K sin límite diario · eval 1c · corte 405 · deja 1100 | $162 | 22,8 / 20,4 % | 55,4 / 52,6 % | 75,6 / 70,9 % | 39 / 37 | 609 / 650 | 4,9 / 16,8 % | 10.100 / 7.463 | 2.747 / -972 | 9,4 / 12,7 |
| MFFU Rapid EOD 25K sin límite diario · eval 2c · corte 405 · deja 1100 | $162 | 27,7 / 29,8 % | 63,5 / 56,1 % | 79,0 / 65,6 % | 29 / 25 | 630 / 678 | 17,9 / 39,5 % | 9.681 / 4.438 | -972 / -972 | 14,1 / 22,0 |
| MFFU Rapid EOD 25K sin límite diario · eval 2c · corte 337.5 · deja 1100 | $162 | 26,6 / 27,4 % | 63,1 / 60,5 % | 78,9 / 71,2 % | 30 / 27 | 625 / 675 | 16,2 / 31,8 % | 10.154 / 5.900 | -972 / -972 | 13,6 / 19,9 |
| MFFU Rapid EOD 25K sin límite diario · eval 1c · corte 337.5 · deja 1100 | $162 | 18,0 / 20,3 % | 51,0 / 50,9 % | 73,7 / 68,5 % | 42 / 38 | 623 / 670 | 5,9 / 19,2 % | 9.123 / 6.831 | 1.742 / -972 | 9,5 / 12,9 |
| FundedNext Rapid Pro 25K sin límite diario · eval 1c · fondeada pide apenas puede, corte 0 | $64,99 la primera, $74,99 las nuevas, $72,99 el reset | 22,2 / 17,1 % | 53,9 / 46,1 % | 76,8 / 66,6 % | 41 / 48 | 540 / 540 | 0,1 / 1,6 % | 3.867 / 3.037 | 2.320 / 1.261 | 5,5 / 7,4 |
| FundedNext Rapid Pro 25K sin límite diario · eval 1c · fondeada pide con el tope, corte 0 | $64,99 la primera, $74,99 las nuevas, $72,99 el reset | 22,1 / 17,1 % | 53,9 / 46,1 % | 76,8 / 66,6 % | 41 / 48 | 540 / 540 | 0,1 / 1,7 % | 3.867 / 3.037 | 2.320 / 1.263 | 5,5 / 7,4 |
| MFFU Rapid EOD 25K sin límite diario · eval 2c · corte 405 · deja 1600 | $162 | 19,6 / 20,4 % | 55,3 / 49,8 % | 74,3 / 61,8 % | 34 / 30 | 689 / 684 | 18,6 / 38,4 % | 13.208 / 6.655 | -972 / -972 | 9,2 / 16,9 |
| MFFU Rapid EOD 25K sin límite diario · eval 1c · corte 405 · deja 1600 | $162 | 16,1 / 16,3 % | 47,8 / 45,2 % | 70,3 / 64,7 % | 44 / 41 | 691 / 744 | 5,1 / 18,6 % | 13.173 / 9.924 | 3.956 / -972 | 6,4 / 10,1 |
| MFFU Rapid EOD 25K sin límite diario · eval 2c · corte 337.5 · deja 1600 | $162 | 17,6 / 19,9 % | 54,4 / 52,8 % | 74,3 / 66,9 % | 36 / 32 | 699 / 673 | 16,9 / 31,5 % | 13.101 / 8.387 | -972 / -972 | 9,0 / 15,5 |
| MFFU Rapid EOD 25K sin límite diario · eval 1c · corte 337.5 · deja 1600 | $162 | 11,4 / 16,1 % | 42,3 / 44,8 % | 66,7 / 62,7 % | 48 / 42 | 691 / 691 | 6,6 / 20,0 % | 12.189 / 9.612 | 2.384 / -972 | 6,6 / 10,2 |

### Edge −35 %

| Configuración | Precio | Cobro ≤ 22 d | Cobro ≤ 44 d | Cobro ≤ 66 d | Día del 1.er cobro (mediana) | 1.er cobro $ | Caja agotada | Neto 12 m (mediana) | Neto 12 m (p10) | Evals por año |
|---|---|---|---|---|---|---|---|---|---|---|
| Lucid Flex 25K (c) $97 sin límite, 40 % · eval 1c · corte 450 **(base)** | $97 | 16,5 / 14,3 % | 42,3 / 42,3 % | 61,0 / 60,6 % | 48 / 45 | 853 / 766 | 10,2 / 20,6 % | 4.336 / 3.288 | -935 / -970 | 12,6 / 16,0 |
| FundedNext Rapid Pro 25K sin límite diario · eval 2c · fondeada pide apenas puede, corte 250 **(mejor nueva de 2020-22)** | $64,99 la primera, $74,99 las nuevas, $72,99 el reset | 43,7 / 35,8 % | 73,8 / 68,4 % | 87,8 / 82,3 % | 25 / 26 | 540 / 540 | 5,4 / 18,2 % | 3.637 / 2.147 | 618 / -947 | 25,5 / 31,9 |
| FundedNext Rapid Pro 25K sin límite diario · eval 2c · fondeada pide con el tope, corte 250 | $64,99 la primera, $74,99 las nuevas, $72,99 el reset | 43,7 / 35,8 % | 73,8 / 68,4 % | 87,8 / 82,3 % | 25 / 26 | 540 / 540 | 5,4 / 18,2 % | 3.637 / 2.147 | 618 / -947 | 25,5 / 31,9 |
| FundedNext Rapid Pro 25K sin límite diario · eval 1c · fondeada pide apenas puede, corte 250 | $64,99 la primera, $74,99 las nuevas, $72,99 el reset | 31,2 / 22,6 % | 58,4 / 50,1 % | 76,3 / 69,4 % | 36 / 41 | 540 / 540 | 1,2 / 6,7 % | 2.802 / 2.143 | 617 / -457 | 15,8 / 18,9 |
| FundedNext Rapid Pro 25K sin límite diario · eval 1c · fondeada pide con el tope, corte 250 | $64,99 la primera, $74,99 las nuevas, $72,99 el reset | 31,2 / 22,6 % | 58,4 / 50,1 % | 76,3 / 69,4 % | 36 / 41 | 540 / 540 | 1,2 / 6,7 % | 2.802 / 2.143 | 617 / -457 | 15,8 / 18,9 |
| FundedNext Rapid Pro 25K sin límite diario · eval 2c · fondeada pide apenas puede, corte 0 | $64,99 la primera, $74,99 las nuevas, $72,99 el reset | 18,6 / 15,3 % | 42,9 / 39,1 % | 63,7 / 57,0 % | 46 / 44 | 540 / 540 | 12,9 / 27,3 % | 2.088 / 1.437 | -945 / -949 | 10,7 / 14,9 |
| FundedNext Rapid Pro 25K sin límite diario · eval 2c · fondeada pide con el tope, corte 0 | $64,99 la primera, $74,99 las nuevas, $72,99 el reset | 18,6 / 15,3 % | 42,9 / 39,1 % | 63,7 / 57,0 % | 46 / 44 | 540 / 540 | 12,9 / 27,3 % | 2.088 / 1.437 | -945 / -949 | 10,7 / 14,9 |
| MFFU Rapid EOD 25K sin límite diario · eval 1c · corte 405 · deja 1100 | $162 | 13,7 / 12,7 % | 33,7 / 33,0 % | 50,4 / 47,7 % | 46 / 40 | 692 / 671 | 37,9 / 51,6 % | 1.537 / -871 | -972 / -972 | 14,3 / 18,1 |
| MFFU Rapid EOD 25K sin límite diario · eval 2c · corte 405 · deja 1100 | $162 | 14,2 / 14,7 % | 32,6 / 33,3 % | 40,0 / 38,8 % | 29 / 27 | 708 / 638 | 66,6 / 77,5 % | -972 / -972 | -972 / -972 | 27,0 / 33,1 |
| MFFU Rapid EOD 25K sin límite diario · eval 2c · corte 337.5 · deja 1100 | $162 | 13,8 / 13,0 % | 31,9 / 32,0 % | 38,5 / 38,0 % | 29 / 28 | 681 / 685 | 70,5 / 79,1 % | -972 / -972 | -972 / -972 | 28,2 / 33,1 |
| MFFU Rapid EOD 25K sin límite diario · eval 1c · corte 337.5 · deja 1100 | $162 | 13,5 / 14,2 % | 31,8 / 35,6 % | 48,4 / 48,9 % | 47 / 39 | 690 / 684 | 39,3 / 52,2 % | 1.499 / -878 | -972 / -972 | 14,3 / 18,1 |
| FundedNext Rapid Pro 25K sin límite diario · eval 1c · fondeada pide apenas puede, corte 0 | $64,99 la primera, $74,99 las nuevas, $72,99 el reset | 10,7 / 10,0 % | 31,5 / 28,1 % | 52,1 / 44,3 % | 61 / 63 | 540 / 540 | 5,0 / 15,8 % | 2.098 / 1.513 | -21 / -947 | 7,1 / 10,5 |
| FundedNext Rapid Pro 25K sin límite diario · eval 1c · fondeada pide con el tope, corte 0 | $64,99 la primera, $74,99 las nuevas, $72,99 el reset | 10,7 / 10,0 % | 31,5 / 28,1 % | 52,1 / 44,3 % | 61 / 63 | 540 / 540 | 5,0 / 15,8 % | 2.098 / 1.513 | -21 / -947 | 7,1 / 10,5 |
| MFFU Rapid EOD 25K sin límite diario · eval 2c · corte 405 · deja 1600 | $162 | 11,2 / 9,7 % | 28,7 / 28,8 % | 37,3 / 36,2 % | 33 / 31 | 717 / 653 | 65,3 / 75,0 % | -972 / -972 | -972 / -972 | 22,6 / 29,1 |
| MFFU Rapid EOD 25K sin límite diario · eval 1c · corte 405 · deja 1600 | $162 | 8,5 / 10,9 % | 27,6 / 29,1 % | 43,7 / 43,2 % | 51 / 42 | 670 / 697 | 39,2 / 52,2 % | 2.241 / -893 | -972 / -972 | 12,0 / 16,1 |
| MFFU Rapid EOD 25K sin límite diario · eval 2c · corte 337.5 · deja 1600 | $162 | 9,9 / 9,9 % | 27,4 / 27,5 % | 35,4 / 35,5 % | 34 / 32 | 712 / 652 | 67,1 / 76,9 % | -972 / -972 | -972 / -972 | 23,7 / 29,1 |
| MFFU Rapid EOD 25K sin límite diario · eval 1c · corte 337.5 · deja 1600 | $162 | 8,0 / 10,9 % | 25,9 / 29,2 % | 41,8 / 42,6 % | 52 / 42 | 725 / 669 | 39,7 / 53,5 % | 2.254 / -901 | -972 / -972 | 11,9 / 16,1 |

### Edge cero

| Configuración | Precio | Cobro ≤ 22 d | Cobro ≤ 44 d | Cobro ≤ 66 d | Día del 1.er cobro (mediana) | 1.er cobro $ | Caja agotada | Neto 12 m (mediana) | Neto 12 m (p10) | Evals por año |
|---|---|---|---|---|---|---|---|---|---|---|
| Lucid Flex 25K (c) $97 sin límite, 40 % · eval 1c · corte 450 **(base)** | $97 | 5,8 / 8,0 % | 14,9 / 19,5 % | 24,5 / 30,4 % | 55 / 45 | 900 / 893 | 73,5 / 76,0 % | -970 / -970 | -970 / -970 | 23,9 / 27,7 |
| FundedNext Rapid Pro 25K sin límite diario · eval 2c · fondeada pide apenas puede, corte 250 **(mejor nueva de 2020-22)** | $64,99 la primera, $74,99 las nuevas, $72,99 el reset | 19,1 / 20,9 % | 38,4 / 40,3 % | 49,5 / 50,3 % | 31 / 29 | 540 / 540 | 80,3 / 80,6 % | -945 / -945 | -993 / -991 | 47,6 / 50,3 |
| FundedNext Rapid Pro 25K sin límite diario · eval 2c · fondeada pide con el tope, corte 250 | $64,99 la primera, $74,99 las nuevas, $72,99 el reset | 19,1 / 20,9 % | 38,4 / 40,3 % | 49,5 / 50,3 % | 31 / 29 | 540 / 540 | 80,3 / 80,6 % | -945 / -945 | -993 / -991 | 47,6 / 50,3 |
| FundedNext Rapid Pro 25K sin límite diario · eval 1c · fondeada pide apenas puede, corte 250 | $64,99 la primera, $74,99 las nuevas, $72,99 el reset | 9,2 / 15,7 % | 21,0 / 32,1 % | 32,2 / 48,4 % | 57 / 46 | 540 / 540 | 61,1 / 52,1 % | -943 / -941 | -991 / -991 | 26,0 / 28,4 |
| FundedNext Rapid Pro 25K sin límite diario · eval 1c · fondeada pide con el tope, corte 250 | $64,99 la primera, $74,99 las nuevas, $72,99 el reset | 9,2 / 15,7 % | 21,0 / 32,1 % | 32,2 / 48,4 % | 57 / 46 | 540 / 540 | 61,1 / 52,1 % | -943 / -941 | -991 / -991 | 26,0 / 28,4 |
| FundedNext Rapid Pro 25K sin límite diario · eval 2c · fondeada pide apenas puede, corte 0 | $64,99 la primera, $74,99 las nuevas, $72,99 el reset | 7,0 / 5,6 % | 17,6 / 15,4 % | 28,7 / 22,9 % | 48 / 41 | 540 / 540 | 74,6 / 84,6 % | -943 / -945 | -989 / -964 | 30,7 / 38,8 |
| FundedNext Rapid Pro 25K sin límite diario · eval 2c · fondeada pide con el tope, corte 0 | $64,99 la primera, $74,99 las nuevas, $72,99 el reset | 7,0 / 5,6 % | 17,6 / 15,4 % | 28,7 / 22,9 % | 48 / 41 | 540 / 540 | 74,6 / 84,6 % | -943 / -945 | -989 / -964 | 30,7 / 38,8 |
| MFFU Rapid EOD 25K sin límite diario · eval 1c · corte 405 · deja 1100 | $162 | 3,7 / 6,4 % | 8,9 / 14,2 % | 13,6 / 18,1 % | 39 / 34 | 931 / 769 | 93,5 / 96,7 % | -972 / -972 | -972 / -972 | 26,0 / 30,6 |
| MFFU Rapid EOD 25K sin límite diario · eval 2c · corte 405 · deja 1100 | $162 | 5,6 / 5,6 % | 8,8 / 8,9 % | 9,2 / 9,3 % | 20 / 20 | 935 / 776 | 98,4 / 99,8 % | -972 / -972 | -972 / -972 | 56,3 / 63,8 |
| MFFU Rapid EOD 25K sin límite diario · eval 2c · corte 337.5 · deja 1100 | $162 | 5,2 / 3,4 % | 8,7 / 6,0 % | 9,0 / 6,6 % | 20 / 22 | 1.017 / 916 | 99,2 / 99,9 % | -972 / -972 | -972 / -972 | 55,3 / 61,4 |
| MFFU Rapid EOD 25K sin límite diario · eval 1c · corte 337.5 · deja 1100 | $162 | 3,9 / 6,0 % | 8,5 / 13,4 % | 13,7 / 17,5 % | 39 / 36 | 1.072 / 659 | 92,4 / 94,6 % | -972 / -972 | -972 / -972 | 25,9 / 30,1 |
| FundedNext Rapid Pro 25K sin límite diario · eval 1c · fondeada pide apenas puede, corte 0 | $64,99 la primera, $74,99 las nuevas, $72,99 el reset | 3,3 / 5,2 % | 9,2 / 11,4 % | 18,0 / 18,6 % | 78 / 61 | 540 / 540 | 64,2 / 72,9 % | -943 / -945 | -949 / -951 | 19,6 / 23,4 |
| FundedNext Rapid Pro 25K sin límite diario · eval 1c · fondeada pide con el tope, corte 0 | $64,99 la primera, $74,99 las nuevas, $72,99 el reset | 3,3 / 5,2 % | 9,2 / 11,4 % | 18,0 / 18,6 % | 78 / 61 | 540 / 540 | 64,2 / 72,9 % | -943 / -945 | -949 / -951 | 19,6 / 23,4 |
| MFFU Rapid EOD 25K sin límite diario · eval 2c · corte 405 · deja 1600 | $162 | 4,7 / 4,3 % | 8,1 / 7,5 % | 8,7 / 8,0 % | 21 / 21 | 623 / 612 | 98,5 / 99,5 % | -972 / -972 | -972 / -972 | 55,4 / 61,9 |
| MFFU Rapid EOD 25K sin límite diario · eval 1c · corte 405 · deja 1600 | $162 | 3,3 / 4,8 % | 7,6 / 11,5 % | 11,8 / 15,0 % | 40 / 37 | 622 / 928 | 93,1 / 94,8 % | -972 / -972 | -972 / -972 | 25,6 / 29,6 |
| MFFU Rapid EOD 25K sin límite diario · eval 2c · corte 337.5 · deja 1600 | $162 | 4,6 / 3,3 % | 7,9 / 5,7 % | 8,4 / 6,2 % | 21 / 22 | 646 / 625 | 99,3 / 99,6 % | -972 / -972 | -972 / -972 | 54,2 / 60,3 |
| MFFU Rapid EOD 25K sin límite diario · eval 1c · corte 337.5 · deja 1600 | $162 | 3,7 / 4,8 % | 8,0 / 11,9 % | 12,7 / 15,6 % | 40 / 38 | 622 / 612 | 93,4 / 94,9 % | -972 / -972 | -972 / -972 | 25,7 / 29,3 |

## La regla, configuración por configuración (edge −35 % salvo donde dice)

"Cumple" = las tres restricciones del plan en ese período. La prueba de 2023-26 pide además primaria mayor que la de la base (42,3 %) y neto mediano ≥ 2.959 (90 % del de la base). La regla solo lleva a 2023-26 a la mejor de 2020-22; las demás columnas de 2023-26 se muestran para que se vea todo.

| # | Configuración | Cobro ≤ 44 d | Diferencia con la base (puntos, ± error de Monte Carlo) | Caja agotada (−35 %) | Caja agotada (completo) | Neto 12 m (mediana) | Cumple 2020-22 / 2023-26 | Pasaría la prueba de 2023-26 |
|---|---|---|---|---|---|---|---|---|
| — | Lucid Flex 25K (c) $97 sin límite, 40 % · eval 1c · corte 450 **(base)** | 42,3 / 42,3 % | — | 10,2 / 20,6 % | 0,3 / 3,3 % | 4.336 / 3.288 | sí / sí | — |
| 1 | FundedNext Rapid Pro 25K sin límite diario · eval 2c · fondeada pide apenas puede, corte 250 | 73,8 / 68,4 % | 31,5 ± 1,6 / 26,1 ± 1,6 | 5,4 / 18,2 % | 0,1 / 1,2 % | 3.637 / 2.147 | sí / sí | no |
| 2 | FundedNext Rapid Pro 25K sin límite diario · eval 2c · fondeada pide con el tope, corte 250 | 73,8 / 68,4 % | 31,5 ± 1,6 / 26,1 ± 1,6 | 5,4 / 18,2 % | 0,1 / 1,2 % | 3.637 / 2.147 | sí / sí | no |
| 3 | FundedNext Rapid Pro 25K sin límite diario · eval 1c · fondeada pide apenas puede, corte 250 | 58,4 / 50,1 % | 16,1 ± 1,5 / 7,8 ± 1,4 | 1,2 / 6,7 % | 0,0 / 0,8 % | 2.802 / 2.143 | sí / sí | no |
| 4 | FundedNext Rapid Pro 25K sin límite diario · eval 1c · fondeada pide con el tope, corte 250 | 58,4 / 50,1 % | 16,1 ± 1,5 / 7,8 ± 1,4 | 1,2 / 6,7 % | 0,0 / 0,8 % | 2.802 / 2.143 | sí / sí | no |
| 5 | FundedNext Rapid Pro 25K sin límite diario · eval 2c · fondeada pide apenas puede, corte 0 | 42,9 / 39,1 % | 0,6 ± 1,3 / -3,2 ± 1,4 | 12,9 / 27,3 % | 0,9 / 6,1 % | 2.088 / 1.437 | sí / no | no |
| 6 | FundedNext Rapid Pro 25K sin límite diario · eval 2c · fondeada pide con el tope, corte 0 | 42,9 / 39,1 % | 0,6 ± 1,3 / -3,2 ± 1,4 | 12,9 / 27,3 % | 0,9 / 6,1 % | 2.088 / 1.437 | sí / no | no |
| 7 | MFFU Rapid EOD 25K sin límite diario · eval 1c · corte 405 · deja 1100 | 33,7 / 33,0 % | -8,6 ± 1,1 / -9,3 ± 1,2 | 37,9 / 51,6 % | 4,9 / 16,8 % | 1.537 / -871 | no / no | no |
| 8 | MFFU Rapid EOD 25K sin límite diario · eval 2c · corte 405 · deja 1100 | 32,6 / 33,3 % | -9,7 ± 1,3 / -9,0 ± 1,4 | 66,6 / 77,5 % | 17,9 / 39,5 % | -972 / -972 | no / no | no |
| 9 | MFFU Rapid EOD 25K sin límite diario · eval 2c · corte 337.5 · deja 1100 | 31,9 / 32,0 % | -10,4 ± 1,4 / -10,3 ± 1,3 | 70,5 / 79,1 % | 16,2 / 31,8 % | -972 / -972 | no / no | no |
| 10 | MFFU Rapid EOD 25K sin límite diario · eval 1c · corte 337.5 · deja 1100 | 31,8 / 35,6 % | -10,5 ± 1,2 / -6,7 ± 1,3 | 39,3 / 52,2 % | 5,9 / 19,2 % | 1.499 / -878 | no / no | no |
| 11 | FundedNext Rapid Pro 25K sin límite diario · eval 1c · fondeada pide apenas puede, corte 0 | 31,5 / 28,1 % | -10,8 ± 1,4 / -14,2 ± 1,3 | 5,0 / 15,8 % | 0,1 / 1,6 % | 2.098 / 1.513 | sí / sí | no |
| 12 | FundedNext Rapid Pro 25K sin límite diario · eval 1c · fondeada pide con el tope, corte 0 | 31,5 / 28,1 % | -10,8 ± 1,4 / -14,2 ± 1,3 | 5,0 / 15,8 % | 0,1 / 1,7 % | 2.098 / 1.513 | sí / sí | no |
| 13 | MFFU Rapid EOD 25K sin límite diario · eval 2c · corte 405 · deja 1600 | 28,7 / 28,8 % | -13,6 ± 1,3 / -13,5 ± 1,4 | 65,3 / 75,0 % | 18,6 / 38,4 % | -972 / -972 | no / no | no |
| 14 | MFFU Rapid EOD 25K sin límite diario · eval 1c · corte 405 · deja 1600 | 27,6 / 29,1 % | -14,7 ± 1,2 / -13,2 ± 1,2 | 39,2 / 52,2 % | 5,1 / 18,6 % | 2.241 / -893 | no / no | no |
| 15 | MFFU Rapid EOD 25K sin límite diario · eval 2c · corte 337.5 · deja 1600 | 27,4 / 27,5 % | -14,9 ± 1,4 / -14,8 ± 1,3 | 67,1 / 76,9 % | 16,9 / 31,5 % | -972 / -972 | no / no | no |
| 16 | MFFU Rapid EOD 25K sin límite diario · eval 1c · corte 337.5 · deja 1600 | 25,9 / 29,2 % | -16,4 ± 1,3 / -13,1 ± 1,3 | 39,7 / 53,5 % | 6,6 / 20,0 % | 2.254 / -901 | no / no | no |

El error de Monte Carlo es el desvío de la diferencia pareada sobre los 1000 caminos: mide el ruido del sorteo de caminos, no la incertidumbre del mercado ni la del edge.

Para la mejor nueva de 2020-22, remuestreando los caminos 2000 veces en 2023-26: su primaria supera a la de la base en el 100,0 % de los remuestreos y su neto mediano alcanza el 90 % del de la base en el 0,0 %. El "no confirma" no depende del sorteo de caminos.

## Otras lecturas de precio (edge −35 %)

Sin valor de decisión (el punto 5 del plan no llegó a usarse). Cupón: Lucid −30 %; MFFU con el código CLUB (50 % la primera, 40 % las demás y el reset). FundedNext: el precio de su sitio web (no dice si incluye el límite diario) y el precio "base" de su centro de ayuda, $125,99, tomado igual para compra nueva y reset porque el reset sin promoción no está publicado. Se muestran la base y, de cada cuenta nueva, la de mayor primaria en 2020-22 con la eval a 1 y a 2 contratos; el resto está en el JSON.

| Configuración | Lectura | Precio | Cobro ≤ 44 d | Caja agotada (−35 %) | Caja agotada (completo) | Neto 12 m (mediana) | Neto 12 m (p10) |
|---|---|---|---|---|---|---|---|
| Lucid Flex 25K (c) $97 sin límite, 40 % · eval 1c · corte 450 | con cupón | $67,90 | 42,3 / 42,3 % | 4,0 / 7,1 % | 0,0 / 0,4 % | 4.759 / 3.996 | 431 / -416 |
| FundedNext Rapid Pro 25K sin límite diario · eval 2c · fondeada pide apenas puede, corte 250 | precio del sitio web | $79,99 la primera, $99,99 las nuevas, $99,99 el reset | 73,7 / 67,1 % | 15,3 / 36,8 % | 0,6 / 3,7 % | 2.853 / 800 | -980 / -980 |
| FundedNext Rapid Pro 25K sin límite diario · eval 2c · fondeada pide apenas puede, corte 250 | precio base del centro de ayuda (sin promoción) | $125,99 | 72,3 / 60,6 % | 33,0 / 56,8 % | 3,0 / 12,3 % | 1.710 / -882 | -936 / -972 |
| FundedNext Rapid Pro 25K sin límite diario · eval 1c · fondeada pide apenas puede, corte 250 | precio del sitio web | $79,99 la primera, $99,99 las nuevas, $99,99 el reset | 58,4 / 50,1 % | 4,4 / 18,4 % | 0,1 / 1,5 % | 2.400 / 1.560 | 40 / -980 |
| FundedNext Rapid Pro 25K sin límite diario · eval 1c · fondeada pide apenas puede, corte 250 | precio base del centro de ayuda (sin promoción) | $125,99 | 58,4 / 50,0 % | 14,4 / 34,4 % | 1,0 / 6,7 % | 1.854 / 671 | -882 / -936 |
| MFFU Rapid EOD 25K sin límite diario · eval 2c · corte 405 · deja 1100 | con cupón | $81 la primera, $97,20 las nuevas, $97,20 el reset | 34,7 / 37,7 % | 42,7 / 51,7 % | 4,1 / 15,4 % | 1.325 / -922 | -956 / -956 |
| MFFU Rapid EOD 25K sin límite diario · eval 1c · corte 405 · deja 1100 | con cupón | $81 la primera, $97,20 las nuevas, $97,20 el reset | 33,7 / 33,2 % | 15,3 / 25,4 % | 0,4 / 4,2 % | 3.964 / 2.688 | -956 / -956 |

Gemelas adversas de la mejor nueva de 2020-22 (consistencia de 40 % en la eval y precio del sitio web, $79,99 la primera y $99,99 las demás), edge −35 %:

| Configuración | Cobro ≤ 44 d | Caja agotada (−35 %) | Caja agotada (completo) | Neto 12 m (mediana) |
|---|---|---|---|---|
| FundedNext Rapid Pro 25K sin límite diario (eval con consistencia 40 %, corte 540) · eval 2c · fondeada pide apenas puede, corte 250 | 59,4 / 53,8 % | 34,8 / 55,0 % | 1,3 / 9,7 % | 913 / -940 |
| FundedNext Rapid Pro 25K sin límite diario (eval con consistencia 40 %, corte 450) · eval 2c · fondeada pide apenas puede, corte 250 | 56,6 / 56,9 % | 36,9 / 48,2 % | 2,7 / 8,3 % | 750 / -760 |

## Cuánto mueve sacar el límite diario: cada cuenta contra su hermana del experimento 18 (edge −35 %)

Mismos caminos. "Solo la regla" valora la cuenta sin límite al precio de la hermana con límite (un precio que no existe: sirve para separar el efecto de la regla del efecto del precio). "Con su precio" es la cuenta que se puede comprar. Descriptivo: no decide nada.

| Configuración (sin límite diario) | Cobro ≤ 44 d: con límite → solo la regla → con su precio | Caja agotada: con límite → solo la regla → con su precio | Neto 12 m (mediana): con límite → solo la regla → con su precio |
|---|---|---|---|
| FundedNext Rapid Pro 25K sin límite diario · eval 2c · fondeada pide apenas puede, corte 250 | 55,4 / 46,8 → 73,8 / 68,8 → 73,8 / 68,4 % | 6,1 / 16,8 → 1,6 / 5,9 → 5,4 / 18,2 % | 2.187 / 1.318 → 4.178 / 2.934 → 3.637 / 2.147 |
| FundedNext Rapid Pro 25K sin límite diario · eval 2c · fondeada pide con el tope, corte 250 | 55,4 / 46,8 → 73,8 / 68,8 → 73,8 / 68,4 % | 6,1 / 16,8 → 1,6 / 5,9 → 5,4 / 18,2 % | 2.187 / 1.318 → 4.178 / 2.934 → 3.637 / 2.147 |
| FundedNext Rapid Pro 25K sin límite diario · eval 1c · fondeada pide apenas puede, corte 250 | 38,4 / 36,7 → 58,4 / 50,1 → 58,4 / 50,1 % | 0,9 / 3,7 → 0,2 / 1,9 → 1,2 / 6,7 % | 1.468 / 1.361 → 3.140 / 2.550 → 2.802 / 2.143 |
| FundedNext Rapid Pro 25K sin límite diario · eval 1c · fondeada pide con el tope, corte 250 | 38,4 / 36,7 → 58,4 / 50,1 → 58,4 / 50,1 % | 0,9 / 3,7 → 0,2 / 1,9 → 1,2 / 6,7 % | 1.468 / 1.361 → 3.140 / 2.550 → 2.802 / 2.143 |
| FundedNext Rapid Pro 25K sin límite diario · eval 2c · fondeada pide apenas puede, corte 0 | 26,8 / 22,7 → 42,9 / 39,2 → 42,9 / 39,1 % | 12,0 / 31,9 → 5,4 / 13,4 → 12,9 / 27,3 % | 982 / 178 → 2.295 / 1.910 → 2.088 / 1.437 |
| FundedNext Rapid Pro 25K sin límite diario · eval 2c · fondeada pide con el tope, corte 0 | 26,8 / 22,7 → 42,9 / 39,2 → 42,9 / 39,1 % | 12,1 / 31,9 → 5,4 / 13,4 → 12,9 / 27,3 % | 982 / 178 → 2.295 / 1.910 → 2.088 / 1.437 |
| MFFU Rapid EOD 25K sin límite diario · eval 1c · corte 405 · deja 1100 | 20,2 / 21,3 → 33,7 / 33,0 → 33,7 / 33,0 % | 57,7 / 62,2 → 35,6 / 49,2 → 37,9 / 51,6 % | -870 / -870 → 1.962 / -769 → 1.537 / -871 |
| MFFU Rapid EOD 25K sin límite diario · eval 2c · corte 405 · deja 1100 | 18,5 / 21,2 → 32,6 / 33,3 → 32,6 / 33,3 % | 84,2 / 87,3 → 64,4 / 74,1 → 66,6 / 77,5 % | -870 / -870 → -870 / -870 → -972 / -972 |
| MFFU Rapid EOD 25K sin límite diario · eval 2c · corte 337.5 · deja 1100 | 17,0 / 20,6 → 31,9 / 32,0 → 31,9 / 32,0 % | 83,1 / 87,5 → 69,5 / 76,3 → 70,5 / 79,1 % | -870 / -870 → -870 / -870 → -972 / -972 |
| MFFU Rapid EOD 25K sin límite diario · eval 1c · corte 337.5 · deja 1100 | 18,1 / 22,7 → 31,8 / 35,6 → 31,8 / 35,6 % | 57,5 / 60,1 → 37,2 / 49,6 → 39,3 / 52,2 % | -870 / -870 → 1.777 / -768 → 1.499 / -878 |
| FundedNext Rapid Pro 25K sin límite diario · eval 1c · fondeada pide apenas puede, corte 0 | 15,0 / 18,6 → 31,5 / 28,1 → 31,5 / 28,1 % | 3,8 / 12,5 → 1,2 / 7,3 → 5,0 / 15,8 % | 713 / 389 → 2.181 / 1.718 → 2.098 / 1.513 |
| FundedNext Rapid Pro 25K sin límite diario · eval 1c · fondeada pide con el tope, corte 0 | 15,0 / 18,6 → 31,5 / 28,1 → 31,5 / 28,1 % | 3,8 / 12,5 → 1,2 / 7,3 → 5,0 / 15,8 % | 713 / 389 → 2.181 / 1.718 → 2.098 / 1.513 |
| MFFU Rapid EOD 25K sin límite diario · eval 2c · corte 405 · deja 1600 | 15,5 / 17,3 → 28,7 / 28,8 → 28,7 / 28,8 % | 83,4 / 85,9 → 63,7 / 72,6 → 65,3 / 75,0 % | -870 / -870 → -870 / -870 → -972 / -972 |
| MFFU Rapid EOD 25K sin límite diario · eval 1c · corte 405 · deja 1600 | 15,8 / 15,7 → 27,6 / 29,1 → 27,6 / 29,1 % | 58,5 / 64,1 → 37,5 / 50,8 → 39,2 / 52,2 % | -870 / -870 → 2.555 / -870 → 2.241 / -893 |
| MFFU Rapid EOD 25K sin límite diario · eval 2c · corte 337.5 · deja 1600 | 14,4 / 16,9 → 27,4 / 27,5 → 27,4 / 27,5 % | 82,7 / 86,1 → 66,0 / 74,4 → 67,1 / 76,9 % | -870 / -870 → -870 / -870 → -972 / -972 |
| MFFU Rapid EOD 25K sin límite diario · eval 1c · corte 337.5 · deja 1600 | 14,2 / 16,4 → 25,9 / 29,2 → 25,9 / 29,2 % | 58,4 / 62,7 → 38,3 / 51,6 → 39,7 / 53,5 % | -870 / -870 → 2.524 / -870 → 2.254 / -901 |

## FTMO Futures Growth 50K: sensibilidad a las lecturas adversas de sus reglas (solo informativo)

Eval a 2 contratos con corte 1.080, $119 por mes con la eval abierta y reset $109. Cada lectura cambia un solo supuesto del experimento 18; L6 las junta. "Supera" = primaria mayor que la de la base (42,3 / 42,3 %). "Neto" = neto mediano con −35 % ≥ 90 % del de la base. **FTMO no puede ser elegida:** el plan la dejó como informativa y, aunque sus cifras se confirmaron después de correr esto, tiene reglas que el modelo no cubre (al final de la sección).

| Lectura | Fondeada | Cobro ≤ 44 d (−35 %) | Día del 1.er cobro | Caja agotada (−35 %) | Caja agotada (completo) | Neto 12 m −35 % | Neto 12 m completo | Neto 12 m cero | Cumple 2020-22 / 2023-26 | Supera a la base | Neto ≥ 90 % de la base |
|---|---|---|---|---|---|---|---|---|---|---|---|
| L0: tal cual el experimento 18 | pide apenas puede | 63,4 / 60,4 % | 34 / 34 | 9,8 / 18,7 % | 1,5 / 4,1 % | 8.187 / 6.263 | 16.402 / 13.108 | -902 / -892 | sí / sí | sí / sí | sí / sí |
| L0: tal cual el experimento 18 | pide con 500 | 54,0 / 51,5 % | 38 / 38 | 10,4 / 19,5 % | 1,6 / 4,0 % | 8.291 / 6.104 | 16.381 / 13.199 | -902 / -892 | sí / sí | sí / sí | sí / sí |
| L0: tal cual el experimento 18 | pide con 1000 | 40,3 / 39,9 % | 48 / 44 | 12,0 / 23,6 % | 1,9 / 5,5 % | 8.402 / 5.987 | 17.536 / 13.352 | -902 / -893 | sí / sí | no / no | sí / sí |
| L1: mínimo 3 días en la eval | pide apenas puede | 63,4 / 60,4 % | 34 / 34 | 9,8 / 18,7 % | 1,5 / 4,1 % | 8.187 / 6.263 | 16.402 / 13.108 | -902 / -892 | sí / sí | sí / sí | sí / sí |
| L1: mínimo 3 días en la eval | pide con 500 | 54,0 / 51,5 % | 38 / 38 | 10,4 / 19,5 % | 1,6 / 4,0 % | 8.291 / 6.104 | 16.381 / 13.199 | -902 / -892 | sí / sí | sí / sí | sí / sí |
| L1: mínimo 3 días en la eval | pide con 1000 | 40,3 / 39,9 % | 48 / 44 | 12,0 / 23,6 % | 1,9 / 5,5 % | 8.402 / 5.987 | 17.536 / 13.352 | -902 / -893 | sí / sí | no / no | sí / sí |
| L2: día que califica ≥ $200 | pide apenas puede | 60,6 / 57,3 % | 36 / 35 | 10,2 / 19,3 % | 1,5 / 4,3 % | 8.572 / 6.280 | 17.213 / 13.601 | -902 / -892 | sí / sí | sí / sí | sí / sí |
| L2: día que califica ≥ $200 | pide con 500 | 51,1 / 49,6 % | 40 / 39 | 11,0 / 20,1 % | 1,6 / 4,3 % | 8.312 / 6.148 | 17.307 / 13.446 | -902 / -892 | sí / sí | sí / sí | sí / sí |
| L2: día que califica ≥ $200 | pide con 1000 | 39,6 / 39,4 % | 48 / 44 | 12,1 / 23,4 % | 1,9 / 5,5 % | 8.410 / 6.041 | 17.790 / 13.494 | -902 / -897 | sí / sí | no / no | sí / sí |
| L3: retiro mínimo $500 | pide apenas puede | 54,0 / 51,5 % | 38 / 38 | 10,4 / 19,5 % | 1,6 / 4,0 % | 8.291 / 6.104 | 16.381 / 13.199 | -902 / -892 | sí / sí | sí / sí | sí / sí |
| L3: retiro mínimo $500 | pide con 500 | 54,0 / 51,5 % | 38 / 38 | 10,4 / 19,5 % | 1,6 / 4,0 % | 8.291 / 6.104 | 16.381 / 13.199 | -902 / -892 | sí / sí | sí / sí | sí / sí |
| L3: retiro mínimo $500 | pide con 1000 | 40,3 / 39,9 % | 48 / 44 | 12,0 / 23,6 % | 1,9 / 5,5 % | 8.402 / 5.987 | 17.536 / 13.352 | -902 / -893 | sí / sí | no / no | sí / sí |
| L4: ciclo de retiro de 5 días | pide apenas puede | 63,4 / 60,4 % | 34 / 34 | 9,8 / 18,7 % | 1,5 / 4,1 % | 8.187 / 6.254 | 16.405 / 13.108 | -902 / -892 | sí / sí | sí / sí | sí / sí |
| L4: ciclo de retiro de 5 días | pide con 500 | 54,0 / 51,5 % | 38 / 38 | 10,4 / 19,5 % | 1,6 / 4,0 % | 8.291 / 6.114 | 16.399 / 13.176 | -902 / -892 | sí / sí | sí / sí | sí / sí |
| L4: ciclo de retiro de 5 días | pide con 1000 | 40,3 / 39,9 % | 48 / 44 | 12,0 / 23,6 % | 1,9 / 5,5 % | 8.402 / 6.010 | 17.536 / 13.503 | -902 / -893 | sí / sí | no / no | sí / sí |
| L5: el drawdown se traba después de un retiro | pide apenas puede | 63,4 / 60,4 % | 34 / 34 | 16,9 / 25,6 % | 2,4 / 5,8 % | 6.383 / 3.991 | 14.344 / 11.080 | -902 / -902 | sí / no | sí / sí | sí / sí |
| L5: el drawdown se traba después de un retiro | pide con 500 | 54,0 / 51,5 % | 38 / 38 | 10,9 / 21,5 % | 1,6 / 4,2 % | 7.510 / 4.989 | 15.552 / 11.957 | -902 / -896 | sí / sí | sí / sí | sí / sí |
| L5: el drawdown se traba después de un retiro | pide con 1000 | 40,3 / 39,9 % | 48 / 44 | 12,0 / 23,6 % | 1,9 / 5,5 % | 8.402 / 5.987 | 17.536 / 13.352 | -902 / -893 | sí / sí | no / no | sí / sí |
| L6: las cinco juntas | pide apenas puede | 51,1 / 49,6 % | 40 / 39 | 11,2 / 21,9 % | 1,6 / 4,6 % | 7.579 / 5.173 | 16.296 / 12.578 | -902 / -897 | sí / sí | sí / sí | sí / sí |
| L6: las cinco juntas | pide con 500 | 51,1 / 49,6 % | 40 / 39 | 11,2 / 21,9 % | 1,6 / 4,6 % | 7.579 / 5.173 | 16.296 / 12.578 | -902 / -897 | sí / sí | sí / sí | sí / sí |
| L6: las cinco juntas | pide con 1000 | 39,6 / 39,4 % | 48 / 44 | 12,1 / 23,4 % | 1,9 / 5,5 % | 8.410 / 6.039 | 17.795 / 13.494 | -902 / -897 | sí / sí | no / no | sí / sí |

Resumen por lectura (políticas de fondeada que cumplen las restricciones y superan a la base en los dos períodos):

- **L0, tal cual el experimento 18:** cumplen las restricciones en los dos períodos: pide apenas puede, pide con 500, pide con 1000; además superan a la base en los dos: pide apenas puede, pide con 500.
- **L1, mínimo 3 días en la eval:** cumplen las restricciones en los dos períodos: pide apenas puede, pide con 500, pide con 1000; además superan a la base en los dos: pide apenas puede, pide con 500.
- **L2, día que califica ≥ $200:** cumplen las restricciones en los dos períodos: pide apenas puede, pide con 500, pide con 1000; además superan a la base en los dos: pide apenas puede, pide con 500.
- **L3, retiro mínimo $500:** cumplen las restricciones en los dos períodos: pide apenas puede, pide con 500, pide con 1000; además superan a la base en los dos: pide apenas puede, pide con 500.
- **L4, ciclo de retiro de 5 días:** cumplen las restricciones en los dos períodos: pide apenas puede, pide con 500, pide con 1000; además superan a la base en los dos: pide apenas puede, pide con 500.
- **L5, el drawdown se traba después de un retiro:** cumplen las restricciones en los dos períodos: pide con 500, pide con 1000; además superan a la base en los dos: pide con 500.
- **L6, las cinco juntas:** cumplen las restricciones en los dos períodos: pide apenas puede, pide con 500, pide con 1000; además superan a la base en los dos: pide apenas puede, pide con 500.

**Conclusión.**

- **Fondeada "pide apenas puede":** cumple las restricciones y supera a la base en los dos períodos con L0, L1, L2, L3, L4, L6; no con L5 (caja agotada con −35 % 16,9 / 25,6 %, con edge completo 2,4 / 5,8 %). Neto mediano con −35 % ≥ 90 % del de la base en todas las lecturas: sí.
- **Fondeada "pide con 500":** cumple las restricciones y supera a la base en los dos períodos con L0, L1, L2, L3, L4, L5, L6. Neto mediano con −35 % ≥ 90 % del de la base en todas las lecturas: sí.
- **Fondeada "pide con 1000":** cumple las restricciones y supera a la base en los dos períodos con ninguna lectura; no con L0 (primaria 40,3 / 39,9 %), L1 (primaria 40,3 / 39,9 %), L2 (primaria 39,6 / 39,4 %), L3 (primaria 40,3 / 39,9 %), L4 (primaria 40,3 / 39,9 %), L5 (primaria 40,3 / 39,9 %), L6 (primaria 39,6 / 39,4 %). Neto mediano con −35 % ≥ 90 % del de la base en todas las lecturas: sí.
- La lectura más dura para "pide apenas puede" es L5 sola, no las cinco juntas: si el drawdown se traba al cobrar, pedir retiros chicos deja la cuenta sin margen; con el retiro mínimo de $500 (L3, incluido en L6) la cuenta espera a tener más saldo y sobrevive más.
- L1 y L3 no agregan información (son las dos predicciones del plan). L4 casi no mueve nada: juntar 4 días que califican ya lleva 5 días o más en casi todos los ciclos.
- **Verificación posterior (2026-12-12, `research/mine/propfirms_ftmo_2026-12-12.md`).** Las páginas públicas de ftmo.com, rotuladas por producto y tamaño, confirman la lectura L0 en lo que estas lecturas ponían en duda: sin mínimo de días fuera del que impone la consistencia (L1), día que califica desde $150 (L2), retiro mínimo de $20 (L3) y un límite de pérdida que no se mueve al cobrar (L5). El largo del ciclo de retiro (L4) no está publicado.
- Lo que esta tabla **no** cubre, y por qué FTMO sigue sin poder elegirse: la lista de prácticas prohibidas incluye operar la evaluación de manera materialmente distinta a la fondeada (acá la eval va a 2 contratos y la fondeada a 1); FTMO puede pasar la cuenta a real cuando quiera (arranca con ganancia 0 y pide juntar 2.000 antes del primer retiro); la fondeada arranca después de una revisión de 1 a 3 días hábiles; y "la mitad del pedido tiene que ser ganancia nueva del ciclo". Antes de darle valor hay que preguntar por escrito al soporte si el tamaño distinto en la eval está permitido.

## Qué no está modelado

- **Precios.** El de MFFU ($162) sale de páginas de terceros. FundedNext muestra $64,99 / $74,99 en su centro de ayuda, otro precio en su sitio web y un precio "base" de $125,99: confirmar en el checkout antes de pagar. El precio del reset de MFFU no está publicado (se tomó igual al de una compra nueva).
- **FundedNext:** el monitor de operaciones de menos de 10 segundos; qué pasa con el drawdown después de un retiro (se asume que no se traba al cobrar; sí se traba en +100 cuando el pico llega a +1.100); la consistencia de la eval (ninguna según el centro de ayuda, 40 % según el sitio web: las gemelas adversas la incluyen). La política de retiro es una sola: pedir el máximo apenas se puede.
- **MFFU Rapid EOD:** la prohibición de operar ±2 minutos alrededor de noticias Tier 1 en la fondeada.
- **FTMO:** el mapeo de cifras por tamaño; "la mitad del pedido tiene que ser ganancia nueva del ciclo"; el ciclo de retiro se cuenta en días operados, no en días corridos; el patrón prohibido de concentración en noticias.
- **El límite diario de las hermanas del 18** se modela distinto en las dos fases: en la eval corta el día cuando un minuto *cierra* debajo del límite; en la fondeada, cuando el *mínimo* del minuto lo toca, y anota ese mínimo. Las cuentas nuevas no llevan límite y no les afecta; sí afecta a la columna "con límite" de la tabla de hermanas.
- El mínimo de días de la eval se modela como días de espera sin riesgo. No se modela el tope de micros de cada cuenta.
- No se corrió la historia contigua (sin bootstrap): los niveles absolutos del bootstrap de bloques de 21 días son optimistas; la comparación es pareada sobre los mismos caminos.
- No incluye VPS ni datos de mercado. La estrategia se diseñó conociendo 2020-26: 2023-26 no es fuera de muestra para el edge, y en 18b tampoco lo es del todo para la elección.

## Desvíos respecto del plan

- El autotest R se corrió sobre más de lo pedido: además de la base, una FundedNext con límite y las tres FTMO, las otras 15 hermanas con límite diario (hacían falta para la tabla de hermanas).
- Agregados descriptivos que el plan no nombraba y que no deciden nada: la lectura "solo la regla" (cuenta sin límite al precio de la hermana; escrita antes de correr), y el reparto cobrado / gastado y el diagnóstico de la fondeada de la mejor nueva de 2020-22 (escritos después de ver los resultados, para explicar el neto).
- Ninguna configuración, grilla, regla ni período distinto de los del plan.

## Qué queda abierto

- El veredicto es "sin cambio" **con la grilla del experimento 18**. Esa grilla solo prueba, para FundedNext, pedir el máximo apenas se puede; no prueba pedir menos ni dejar colchón (el motor ya tiene los parámetros: `B` y `frac`). Este experimento no demuestra que ninguna política de retiro de FundedNext pueda pasar la prueba del neto: eso necesita su propio plan, escrito antes, y sabiendo que 2023-26 ya está visto.
- FTMO Growth 50K sigue siendo la cuenta con mejores cifras de las medidas y sigue sin poder elegirse: sus cifras ya están confirmadas, pero falta la respuesta escrita del soporte sobre operar la eval a más tamaño que la fondeada, y el modelo no tiene el pase obligatorio a cuenta real.
