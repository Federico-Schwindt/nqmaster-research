# Experimento 12b: cuánto dependen los números de la Lucid 25K de las reglas sin confirmar — 2026-12-12

Script: `research/mine/exp12_sens.py`. Configuración elegida en el experimento 12 (Lucid Flex 25K | eval 1c | fondeada 1c | retiro 1000), caja de $1.000, 1000 caminos por período y edge, las mismas semillas. Cada fila cambia **una** regla. Cada celda es arranques 2020-22 / 2023-26. No elige nada: muestra qué confirmar antes de pagar.

## Qué mirar

- **El precio de la eval es lo que más pesa.** A $89 la caja no alcanza 6,8 / 15,7 % de las veces con −35 % de edge. A $119 sube a 15,6 / 29,2 % y a $149 a 27,1 / 42,6 %: con $119 o más, 2023-26 queda por encima del tope de 25 % del experimento 12.
- **El mínimo del día que califica pesa poco.** Con $150 en vez de $100 el primer cobro en 44 días pasa de 45,9 / 44,7 % a 43,9 / 42,9 %.
- **Un tope de $500 por retiro** no cambia la rapidez, pero el neto mediano a 12 meses con −35 % cae de 4.750 / 3.796 a 2.621 / 1.726.
- **El tope de 10 micros de la fondeada no recorta nada a 1 contrato** (0,00 % / 0,02 % de las entradas). El límite que el experimento 12 dejó anotado ("las 25K quedan levemente optimistas") no mueve el resultado.

## Las variantes, los tres casos

### Edge −35 % (caso de planificación)

| Variante | Cobro ≤ 44 d | Día del 1.er cobro (mediana) | Sin caja | Neto 12 m (mediana) | Neto 12 m (p10) | Evals por año |
|---|---|---|---|---|---|---|
| Base del experimento 12 (día que califica $100, eval $89) | 45,9 / 44,7 % | 45 / 44 | 6,8 / 15,7 % | 4.750 / 3.796 | 60 / −979 | 12,7 / 16,0 |
| Día que califica $150 | 43,9 / 42,9 % | 47 / 45 | 7,1 / 15,7 % | 4.694 / 3.709 | 67 / −979 | 11,8 / 15,6 |
| Día que califica $200 | 41,7 / 39,5 % | 49 / 48 | 7,9 / 16,8 % | 4.421 / 3.717 | −75 / −979 | 11,0 / 14,7 |
| Eval a $99 | 45,9 / 44,7 % | 45 / 43 | 8,4 / 18,8 % | 4.612 / 3.542 | −469 / −990 | 12,7 / 16,0 |
| Eval a $119 | 45,9 / 44,7 % | 43 / 41 | 15,6 / 29,2 % | 4.206 / 2.887 | −952 / −952 | 12,7 / 16,0 |
| Eval a $149 | 45,9 / 44,5 % | 39 / 36 | 27,1 / 42,6 % | 3.609 / 1.096 | −894 / −894 | 12,7 / 16,0 |
| Día que califica $150 y eval a $119 | 43,9 / 42,9 % | 44 / 41 | 15,8 / 29,4 % | 4.152 / 2.878 | −952 / −952 | 11,8 / 15,6 |
| Tope de $500 por retiro | 45,9 / 44,7 % | 45 / 44 | 6,8 / 16,6 % | 2.621 / 1.726 | −74 / −979 | 11,5 / 15,0 |
| Objetivo de la eval $1.500 | 41,7 / 40,2 % | 50 / 47 | 8,7 / 19,8 % | 4.272 / 3.333 | −562 / −979 | 12,6 / 16,3 |

### Edge completo

| Variante | Cobro ≤ 44 d | Día del 1.er cobro (mediana) | Sin caja | Neto 12 m (mediana) | Neto 12 m (p10) | Evals por año |
|---|---|---|---|---|---|---|
| Base del experimento 12 (día que califica $100, eval $89) | 71,2 / 62,6 % | 31 / 35 | 0,4 / 2,2 % | 8.767 / 7.149 | 4.763 / 2.724 | 9,2 / 12,4 |
| Día que califica $150 | 69,0 / 60,0 % | 34 / 36 | 0,4 / 2,4 % | 8.506 / 7.143 | 4.694 / 2.897 | 8,4 / 11,5 |
| Día que califica $200 | 66,1 / 56,9 % | 35 / 38 | 0,4 / 2,6 % | 8.199 / 7.043 | 4.510 / 2.962 | 7,6 / 10,7 |
| Eval a $99 | 71,2 / 62,6 % | 31 / 35 | 0,6 / 2,8 % | 8.673 / 7.011 | 4.657 / 2.413 | 9,2 / 12,4 |
| Eval a $119 | 71,2 / 62,6 % | 31 / 34 | 1,4 / 6,5 % | 8.499 / 6.715 | 4.396 / 1.045 | 9,2 / 12,4 |
| Eval a $149 | 71,2 / 62,6 % | 30 / 32 | 3,8 / 14,0 % | 8.225 / 6.031 | 3.795 / −894 | 9,2 / 12,4 |
| Día que califica $150 y eval a $119 | 69,0 / 60,0 % | 34 / 35 | 1,4 / 6,7 % | 8.232 / 6.720 | 4.323 / 1.414 | 8,4 / 11,5 |
| Tope de $500 por retiro | 71,2 / 62,6 % | 31 / 35 | 0,4 / 2,4 % | 4.688 / 3.877 | 2.799 / 1.459 | 8,5 / 11,5 |
| Objetivo de la eval $1.500 | 65,4 / 58,8 % | 35 / 37 | 0,1 / 3,0 % | 8.226 / 6.873 | 4.141 / 2.243 | 9,2 / 12,3 |

### Edge cero

| Variante | Cobro ≤ 44 d | Día del 1.er cobro (mediana) | Sin caja | Neto 12 m (mediana) | Neto 12 m (p10) | Evals por año |
|---|---|---|---|---|---|---|
| Base del experimento 12 (día que califica $100, eval $89) | 18,4 / 20,2 % | 56 / 48 | 63,2 / 72,1 % | −979 / −979 | −979 / −979 | 23,3 / 27,7 |
| Día que califica $150 | 16,7 / 18,7 % | 58 / 51 | 63,9 / 73,1 % | −979 / −979 | −979 / −979 | 22,8 / 27,3 |
| Día que califica $200 | 15,1 / 16,4 % | 59 / 52 | 65,1 / 73,2 % | −979 / −979 | −979 / −979 | 22,4 / 26,9 |
| Eval a $99 | 18,4 / 20,2 % | 54 / 44 | 68,1 / 76,1 % | −990 / −990 | −990 / −990 | 23,3 / 27,7 |
| Eval a $119 | 18,4 / 20,2 % | 46 / 37 | 76,7 / 81,7 % | −952 / −952 | −952 / −952 | 23,3 / 27,7 |
| Eval a $149 | 18,4 / 19,9 % | 38 / 32 | 85,0 / 88,8 % | −894 / −894 | −894 / −894 | 23,3 / 27,7 |
| Día que califica $150 y eval a $119 | 16,7 / 18,7 % | 49 / 38 | 76,8 / 82,1 % | −952 / −952 | −952 / −952 | 22,8 / 27,3 |
| Tope de $500 por retiro | 18,4 / 20,2 % | 56 / 48 | 65,9 / 75,0 % | −979 / −979 | −979 / −979 | 22,1 / 26,6 |
| Objetivo de la eval $1.500 | 14,8 / 17,2 % | 58 / 51 | 68,5 / 75,6 % | −979 / −979 | −979 / −979 | 23,6 / 27,8 |

## Tope de contratos abiertos

Operaciones de la campaña (`ultra_d4`, NQ real 2020-26) en orden de entrada; cada entrada se recorta al lugar libre bajo el tope.

| Tamaño y tope | Entradas recortadas | P&L que queda | Pico de contratos abiertos en un día (mediana / p90 / máximo) |
|---|---|---|---|
| 1 contrato(s), tope 10 | 0,00 / 0,02 % | 100,0 / 100,0 % | 2 / 5 / 10 |
| 1 contrato(s), tope 20 | 0,00 / 0,00 % | 100,0 / 100,0 % | 2 / 5 / 11 |
| 2 contrato(s), tope 20 | 0,00 / 0,02 % | 100,0 / 100,0 % | 4 / 10 / 20 |
| 2 contrato(s), tope 10 | 3,10 / 2,40 % | 94,4 / 91,8 % | 4 / 10 / 10 |

Con 2 contratos y tope 10 se recorta una de cada 35 entradas y se pierde entre 6 y 8 % del P&L: la fondeada de 25K a 2 contratos sigue sin medirse en la simulación de cuenta.

## Límites

- Las mismas del experimento 12: simulación, no resultados reales; T2 no es fuera de muestra para el edge.
- Las variantes son supuestos míos sobre qué podría ser distinto, no reglas leídas de la firma. La regla real se confirma con Lucid antes de pagar.
- El recorte del tope supone que una salida en el mismo minuto libera lugar antes de la entrada.
