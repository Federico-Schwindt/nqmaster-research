# Experimento 12: qué plaza cobra antes con una caja de $1.000 — 2026-12-12

Regla pre-registrada: `docs/PLAN_2026-12-12_exp12.md`. Script: `research/mine/exp12_fast_payout.py`. Una plaza, una eval a la vez, caja inicial $1.000, precio de lista, 252 días hábiles, 1000 caminos por período y edge. Cada celda es arranques 2020-22 / 2023-26.

## Veredicto

- **Elegido en T1 (plazas con preset):** Lucid Flex 25K | eval 1c | fondeada 1c | retiro 1000. Primer cobro en 44 días hábiles o menos con −35 %: 45,9 % en T1 y 44,7 % en T2.
- **Base (preset Lucid50K):** 14,6 % / 13,9 %.
- **Confirmación en T2:** confirma (restricciones en T2: cumple). 24 de 54 candidatos cumplen las restricciones en T1.
- **Relevamiento (condicional, sin confirmar con la firma):** FTMO Futures Growth 50K | eval 4c | fondeada 1c | retiro apenas se puede: 71,5 % / 72,6 %; no confirma en T2.

## Plazas con preset en NQMaster.cs: edge −35 % (caso de planificación)

| Configuración | Precio | Cobro ≤ 22 d | Cobro ≤ 44 d | Cobro ≤ 66 d | Día del 1.er cobro (mediana) | 1.er cobro $ | Sin caja | Neto 12 m (mediana) | Neto 12 m (p10) | Año en pérdida |
|---|---|---|---|---|---|---|---|---|---|---|
| Lucid Pro 50K | eval 3c | fondeada 2c | retiro 500 | 192 | 27 / 23 % | 52 / 44 % | 60 / 48 % | 26 / 23 | 828 / 868 | 48 / 63 % | 1.134 / -960 | -960 / -960 | 49 / 63 % |
| Lucid Pro 50K | eval 4c | fondeada 2c | retiro 500 | 192 | 30 / 27 % | 50 / 43 % | 55 / 45 % | 21 / 19 | 828 / 892 | 53 / 68 % | -869 / -960 | -960 / -960 | 53 / 69 % |
| Lucid Flex 50K | eval 3c | fondeada 2c | retiro 2500 | 146 | 22 / 16 % | 48 / 41 % | 60 / 47 % | 31 / 29 | 1.533 / 1.589 | 40 / 58 % | 7.154 / -876 | -876 / -876 | 40 / 58 % |
| Lucid Flex 50K | eval 4c | fondeada 2c | retiro 2500 | 146 | 21 / 18 % | 47 / 44 % | 53 / 48 % | 27 / 25 | 1.677 / 1.561 | 50 / 57 % | 1.098 / -876 | -876 / -876 | 50 / 58 % |
| Lucid Pro 50K | eval 2c | fondeada 2c | retiro 500 | 192 | 24 / 18 % | 47 / 41 % | 64 / 53 % | 34 / 32 | 828 / 868 | 35 / 51 % | 5.306 / -838 | -960 / -960 | 37 / 52 % |
| Lucid Flex 25K | eval 1c | fondeada 1c | retiro 1000 | 89 | 19 / 16 % | 46 / 45 % | 66 / 62 % | 45 / 44 | 844 / 773 | 7 / 16 % | 4.750 / 3.796 | 60 / -979 | 10 / 20 % |
| Lucid Pro 25K | eval 2c | fondeada 1c | retiro 500 | 123 | 19 / 16 % | 46 / 39 % | 64 / 52 % | 37 / 37 | 900 / 900 | 26 / 41 % | 4.242 / 2.479 | -984 / -984 | 27 / 42 % |
| Lucid Flex 50K | eval 2c | fondeada 2c | retiro 2500 | 146 | 20 / 14 % | 45 / 40 % | 63 / 56 % | 37 / 37 | 1.647 / 1.696 | 25 / 40 % | 9.330 / 4.860 | -876 / -876 | 25 / 41 % |
| Lucid Pro 50K | eval 4c | fondeada 1c | retiro 500 | 192 | 18 / 16 % | 43 / 38 % | 59 / 51 % | 38 / 35 | 735 / 695 | 28 / 47 % | 7.250 / 1.577 | -960 / -960 | 29 / 48 % |
| Lucid Pro 25K | eval 2c | fondeada 1c | retiro 1000 **(preset)** | 123 | 17 / 14 % | 43 / 36 % | 61 / 50 % | 40 / 39 | 900 / 900 | 26 / 40 % | 4.254 / 2.616 | -984 / -984 | 27 / 42 % |
| Lucid Pro 50K | eval 3c | fondeada 1c | retiro 500 | 192 | 15 / 15 % | 42 / 40 % | 61 / 54 % | 41 / 37 | 741 / 699 | 23 / 43 % | 7.575 / 3.008 | -960 / -960 | 24 / 44 % |
| Lucid Flex 25K | eval 1c | fondeada 1c | retiro 1500 **(preset)** | 89 | 17 / 13 % | 42 / 39 % | 60 / 56 % | 49 / 50 | 900 / 900 | 8 / 17 % | 4.832 / 3.928 | -263 / -979 | 11 / 20 % |
| Lucid Flex 50K | eval 4c | fondeada 1c | retiro 2500 | 146 | 12 / 16 % | 40 / 42 % | 57 / 55 % | 43 / 36 | 1.271 / 1.233 | 25 / 38 % | 7.138 / 4.351 | -876 / -876 | 26 / 40 % |
| Lucid Pro 50K | eval 3c | fondeada 2c | retiro 2000 | 192 | 18 / 15 % | 40 / 33 % | 50 / 39 % | 32 / 29 | 1.800 / 1.800 | 50 / 63 % | -888 / -960 | -960 / -960 | 51 / 63 % |
| Lucid Flex 50K | eval 3c | fondeada 2c | retiro 4000 | 146 | 16 / 14 % | 39 / 35 % | 52 / 42 % | 34 / 30 | 1.800 / 1.800 | 43 / 59 % | 6.299 / -876 | -876 / -876 | 43 / 60 % |
| Lucid Flex 50K | eval 3c | fondeada 1c | retiro 2500 | 146 | 12 / 14 % | 39 / 39 % | 59 / 53 % | 45 / 38 | 1.276 / 1.240 | 21 / 41 % | 7.692 / 3.462 | -876 / -876 | 21 / 42 % |
| Lucid Pro 50K | eval 4c | fondeada 2c | retiro 2000 | 192 | 21 / 17 % | 39 / 33 % | 48 / 38 % | 27 / 25 | 1.800 / 1.800 | 54 / 66 % | -960 / -960 | -960 / -960 | 54 / 67 % |
| Lucid Flex 50K | eval 4c | fondeada 2c | retiro 4000 | 146 | 17 / 13 % | 39 / 37 % | 47 / 44 % | 30 / 30 | 1.800 / 1.800 | 52 / 59 % | -876 / -876 | -876 / -876 | 52 / 59 % |
| Lucid Flex 50K | eval 2c | fondeada 2c | retiro 4000 | 146 | 13 / 12 % | 38 / 33 % | 55 / 50 % | 43 / 40 | 1.800 / 1.800 | 28 / 42 % | 9.340 / 5.302 | -876 / -876 | 29 / 43 % |
| Lucid Flex 150K | eval 6c | fondeada 3c | retiro 4600 | 285 | 17 / 15 % | 37 / 31 % | 44 / 36 % | 26 / 26 | 2.547 / 2.617 | 56 / 66 % | -855 / -855 | -855 / -855 | 56 / 66 % |
| Lucid Flex 150K | eval 4c | fondeada 3c | retiro 4600 | 285 | 12 / 11 % | 36 / 31 % | 51 / 42 % | 39 / 35 | 2.557 / 2.700 | 41 / 57 % | 9.606 / -855 | -855 / -855 | 41 / 57 % |
| Lucid Flex 50K | eval 2c | fondeada 1c | retiro 2500 | 146 | 9 / 12 % | 36 / 38 % | 57 / 56 % | 51 / 45 | 1.273 / 1.273 | 13 / 25 % | 7.914 / 6.405 | -876 / -876 | 14 / 26 % |
| Lucid Pro 50K | eval 2c | fondeada 1c | retiro 500 | 192 | 12 / 12 % | 35 / 38 % | 57 / 55 % | 48 / 43 | 693 / 705 | 19 / 33 % | 7.329 / 5.100 | -960 / -960 | 21 / 34 % |
| Lucid Pro 25K | eval 1c | fondeada 1c | retiro 500 | 123 | 14 / 11 % | 34 / 32 % | 54 / 46 % | 52 / 52 | 900 / 900 | 16 / 32 % | 4.458 / 3.108 | -984 / -984 | 18 / 35 % |
| Lucid Flex 150K | eval 6c | fondeada 3c | retiro 6000 **(preset)** | 285 | 12 / 14 % | 34 / 28 % | 41 / 33 % | 31 / 28 | 2.700 / 2.700 | 58 / 67 % | -855 / -855 | -855 / -855 | 58 / 67 % |
| Lucid Pro 50K | eval 2c | fondeada 2c | retiro 2000 | 192 | 12 / 14 % | 33 / 34 % | 50 / 46 % | 42 / 36 | 1.800 / 1.800 | 40 / 51 % | 4.122 / -888 | -960 / -960 | 41 / 52 % |
| MFFU Rapid 50K | eval 3c | fondeada 2c | retiro 2600 | 157 | 12 / 14 % | 33 / 38 % | 48 / 45 % | 37 / 31 | 901 / 868 | 48 / 59 % | 1.278 / -942 | -942 / -942 | 49 / 60 % |
| Lucid Flex 150K | eval 6c | fondeada 2c | retiro 4600 | 285 | 10 / 13 % | 33 / 29 % | 46 / 37 % | 38 / 34 | 2.388 / 2.328 | 48 / 61 % | 4.528 / -855 | -855 / -855 | 48 / 61 % |
| Lucid Pro 25K | eval 1c | fondeada 1c | retiro 1000 | 123 | 13 / 11 % | 32 / 30 % | 52 / 45 % | 53 / 53 | 900 / 900 | 16 / 32 % | 4.458 / 3.108 | -984 / -984 | 18 / 35 % |
| MFFU Rapid 50K | eval 2c | fondeada 2c | retiro 2600 | 157 | 12 / 13 % | 32 / 37 % | 51 / 51 % | 46 / 40 | 965 / 851 | 34 / 40 % | 5.768 / 4.298 | -942 / -942 | 36 / 42 % |
| Lucid Flex 150K | eval 4c | fondeada 2c | retiro 4600 | 285 | 9 / 8 % | 32 / 28 % | 50 / 43 % | 47 / 42 | 2.353 / 2.372 | 30 / 49 % | 11.858 / 627 | -855 / -855 | 31 / 49 % |
| Lucid Flex 150K | eval 4c | fondeada 3c | retiro 6000 | 285 | 10 / 9 % | 32 / 28 % | 46 / 39 % | 41 / 38 | 2.700 / 2.700 | 43 / 58 % | 8.948 / -855 | -855 / -855 | 44 / 58 % |
| Lucid Flex 50K | eval 1x8 | fondeada 2c | retiro 2500 | 146 | 7 / 7 % | 30 / 26 % | 47 / 42 % | 61 / 57 | 1.800 / 1.655 | 12 / 26 % | 8.270 / 5.324 | -876 / -876 | 14 / 29 % |
| MFFU Rapid 50K | eval 3c | fondeada 2c | retiro 4100 | 157 | 8 / 9 % | 26 / 28 % | 41 / 38 % | 44 / 38 | 1.145 / 1.130 | 50 / 61 % | 408 / -942 | -942 / -942 | 50 / 61 % |
| Lucid Flex 150K | eval 6c | fondeada 2c | retiro 6000 | 285 | 7 / 9 % | 26 / 23 % | 40 / 32 % | 44 / 39 | 2.700 / 2.700 | 48 / 62 % | 2.835 / -855 | -855 / -855 | 48 / 62 % |
| Lucid Pro 50K | eval 4c | fondeada 1c | retiro 2000 **(preset)** | 192 | 8 / 6 % | 26 / 22 % | 44 / 36 % | 55 / 52 | 1.800 / 1.800 | 28 / 48 % | 7.782 / 978 | -960 / -960 | 28 / 49 % |
| Lucid Flex 50K | eval 1x8 | fondeada 2c | retiro 4000 | 146 | 6 / 6 % | 26 / 21 % | 42 / 36 % | 67 / 62 | 1.800 / 1.800 | 15 / 30 % | 8.124 / 6.616 | -876 / -876 | 16 / 31 % |
| Lucid Flex 50K | eval 1x8 | fondeada 1c | retiro 2500 | 146 | 5 / 6 % | 25 / 23 % | 44 / 43 % | 70 / 66 | 1.297 / 1.288 | 5 / 14 % | 7.072 / 5.889 | 353 / -876 | 8 / 16 % |
| Lucid Flex 150K | eval 4c | fondeada 2c | retiro 6000 | 285 | 6 / 7 % | 25 / 22 % | 43 / 37 % | 53 / 48 | 2.700 / 2.700 | 32 / 51 % | 12.075 / -855 | -855 / -855 | 33 / 52 % |
| Lucid Pro 50K | eval 3c | fondeada 1c | retiro 2000 | 192 | 6 / 6 % | 25 / 21 % | 45 / 37 % | 56 / 54 | 1.800 / 1.800 | 24 / 44 % | 7.974 / 3.090 | -960 / -960 | 24 / 44 % |
| MFFU Rapid 50K | eval 2c | fondeada 2c | retiro 4100 | 157 | 7 / 9 % | 24 / 28 % | 40 / 41 % | 56 / 45 | 1.127 / 1.039 | 38 / 46 % | 7.708 / 2.875 | -942 / -942 | 39 / 47 % |
| Lucid Flex 50K | eval 4c | fondeada 1c | retiro 4000 | 146 | 6 / 7 % | 23 / 25 % | 44 / 40 % | 58 / 50 | 1.800 / 1.800 | 26 / 42 % | 7.686 / 4.159 | -876 / -876 | 27 / 43 % |
| MFFU Rapid 50K | eval 1x8 | fondeada 2c | retiro 2600 | 157 | 6 / 8 % | 23 / 26 % | 40 / 42 % | 70 / 62 | 965 / 769 | 15 / 22 % | 7.161 / 5.972 | -942 / -942 | 20 / 25 % |
| Lucid Flex 50K | eval 3c | fondeada 1c | retiro 4000 | 146 | 6 / 7 % | 22 / 22 % | 43 / 38 % | 61 / 52 | 1.800 / 1.800 | 22 / 43 % | 7.978 / 3.356 | -876 / -876 | 23 / 44 % |
| MFFU Rapid 50K | eval 3c | fondeada 1c | retiro 2600 | 157 | 6 / 4 % | 22 / 20 % | 42 / 34 % | 60 / 54 | 692 / 655 | 27 / 48 % | 7.727 / 457 | -942 / -942 | 28 / 49 % |
| Lucid Flex 50K | eval 2c | fondeada 1c | retiro 4000 | 146 | 4 / 8 % | 21 / 22 % | 41 / 41 % | 69 / 61 | 1.800 / 1.800 | 14 / 28 % | 8.124 / 7.005 | -876 / -876 | 15 / 28 % |
| MFFU Rapid 50K | eval 2c | fondeada 1c | retiro 2600 | 157 | 5 / 6 % | 20 / 20 % | 40 / 37 % | 68 / 64 | 716 / 684 | 18 / 30 % | 8.159 / 5.191 | -942 / -942 | 20 / 32 % |
| Lucid Pro 50K | eval 2c | fondeada 1c | retiro 2000 | 192 | 4 / 7 % | 20 / 20 % | 39 / 37 % | 68 / 61 | 1.800 / 1.800 | 20 / 34 % | 7.965 / 4.890 | -960 / -960 | 20 / 36 % |
| MFFU Rapid 50K | eval 1x8 | fondeada 2c | retiro 4100 | 157 | 3 / 5 % | 16 / 18 % | 31 / 32 % | 81 / 75 | 946 / 996 | 19 / 29 % | 10.547 / 6.995 | -942 / -942 | 23 / 32 % |
| Lucid Flex 50K | eval 1x8 | fondeada 1c | retiro 4000 **(preset)** | 146 | 4 / 5 % | 15 / 14 % | 32 / 31 % | 87 / 81 | 1.800 / 1.800 | 6 / 17 % | 8.124 / 6.616 | 291 / -876 | 10 / 18 % |
| MFFU Rapid 50K | eval 1x8 | fondeada 1c | retiro 2600 | 157 | 3 / 3 % | 14 / 14 % | 30 / 30 % | 87 / 84 | 754 / 665 | 5 / 12 % | 8.213 / 5.837 | -628 / -942 | 12 / 17 % |
| MFFU Rapid 50K | eval 3c | fondeada 1c | retiro 4100 | 157 | 2 / 2 % | 13 / 10 % | 28 / 21 % | 77 / 76 | 719 / 746 | 27 / 49 % | 7.511 / -83 | -942 / -942 | 28 / 50 % |
| MFFU Rapid 50K | eval 2c | fondeada 1c | retiro 4100 | 157 | 3 / 3 % | 12 / 11 % | 28 / 24 % | 84 / 83 | 719 / 712 | 19 / 32 % | 8.162 / 5.354 | -942 / -942 | 21 / 34 % |
| MFFU Rapid 50K | eval 1x8 | fondeada 1c | retiro 4100 **(preset)** | 157 | 2 / 1 % | 9 / 7 % | 22 / 19 % | 102 / 105 | 724 / 715 | 5 / 14 % | 8.060 / 5.915 | -785 / -942 | 15 / 22 % |

Ordenado por la métrica primaria en T1. "Sin caja" = la caja de $1.000 no alcanzó para la eval siguiente dentro de los 12 meses.

## Plazas con preset en NQMaster.cs: edge completo

| Configuración | Precio | Cobro ≤ 22 d | Cobro ≤ 44 d | Cobro ≤ 66 d | Día del 1.er cobro (mediana) | 1.er cobro $ | Sin caja | Neto 12 m (mediana) | Neto 12 m (p10) | Año en pérdida |
|---|---|---|---|---|---|---|---|---|---|---|
| Lucid Pro 50K | eval 3c | fondeada 2c | retiro 500 | 192 | 38 / 34 % | 74 / 66 % | 86 / 72 % | 25 / 23 | 842 / 885 | 14 / 32 % | 17.912 / 13.757 | -960 / -960 | 14 / 32 % |
| Lucid Pro 50K | eval 4c | fondeada 2c | retiro 500 | 192 | 42 / 40 % | 79 / 65 % | 86 / 68 % | 23 / 19 | 826 / 859 | 14 / 38 % | 18.395 / 12.742 | -960 / -960 | 14 / 38 % |
| Lucid Flex 50K | eval 3c | fondeada 2c | retiro 2500 | 146 | 35 / 33 % | 72 / 68 % | 85 / 77 % | 27 / 25 | 1.597 / 1.490 | 10 / 23 % | 18.652 / 15.778 | -876 / -876 | 10 / 23 % |
| Lucid Flex 50K | eval 4c | fondeada 2c | retiro 2500 | 146 | 39 / 34 % | 76 / 66 % | 86 / 70 % | 24 / 23 | 1.597 / 1.489 | 11 / 31 % | 19.841 / 14.718 | -876 / -876 | 11 / 31 % |
| Lucid Pro 50K | eval 2c | fondeada 2c | retiro 500 | 192 | 31 / 24 % | 66 / 58 % | 82 / 73 % | 31 / 31 | 804 / 904 | 8 / 25 % | 17.047 / 13.106 | 6.174 / -960 | 8 / 25 % |
| Lucid Flex 25K | eval 1c | fondeada 1c | retiro 1000 | 89 | 33 / 26 % | 71 / 63 % | 86 / 81 % | 31 / 35 | 795 / 715 | 0 / 2 % | 8.767 / 7.149 | 4.763 / 2.724 | 1 / 3 % |
| Lucid Pro 25K | eval 2c | fondeada 1c | retiro 500 | 123 | 31 / 24 % | 67 / 57 % | 84 / 76 % | 32 / 33 | 900 / 900 | 5 / 15 % | 8.539 / 6.546 | 4.578 / -984 | 5 / 15 % |
| Lucid Flex 50K | eval 2c | fondeada 2c | retiro 2500 | 146 | 30 / 25 % | 65 / 62 % | 83 / 79 % | 32 / 34 | 1.650 / 1.561 | 4 / 13 % | 18.173 / 15.662 | 8.953 / -876 | 4 / 13 % |
| Lucid Pro 50K | eval 4c | fondeada 1c | retiro 500 | 192 | 28 / 25 % | 66 / 62 % | 84 / 78 % | 33 / 32 | 699 / 686 | 2 / 15 % | 14.127 / 11.735 | 8.416 / -960 | 2 / 15 % |
| Lucid Pro 25K | eval 2c | fondeada 1c | retiro 1000 **(preset)** | 123 | 29 / 19 % | 64 / 54 % | 83 / 72 % | 33 / 35 | 900 / 900 | 5 / 16 % | 8.343 / 6.542 | 4.578 / -984 | 5 / 16 % |
| Lucid Pro 50K | eval 3c | fondeada 1c | retiro 500 | 192 | 25 / 21 % | 61 / 59 % | 82 / 79 % | 35 / 36 | 705 / 687 | 4 / 12 % | 13.898 / 11.601 | 7.633 / -960 | 4 / 12 % |
| Lucid Flex 25K | eval 1c | fondeada 1c | retiro 1500 **(preset)** | 89 | 28 / 20 % | 66 / 57 % | 83 / 76 % | 34 / 39 | 865 / 868 | 0 / 2 % | 8.954 / 7.525 | 4.893 / 3.030 | 1 / 3 % |
| Lucid Flex 50K | eval 4c | fondeada 1c | retiro 2500 | 146 | 23 / 23 % | 64 / 61 % | 85 / 78 % | 34 / 33 | 1.254 / 1.261 | 2 / 15 % | 14.502 / 12.339 | 8.251 / -876 | 2 / 15 % |
| Lucid Pro 50K | eval 3c | fondeada 2c | retiro 2000 | 192 | 25 / 21 % | 60 / 54 % | 78 / 65 % | 32 / 30 | 1.800 / 1.800 | 15 / 34 % | 18.165 / 13.475 | -960 / -960 | 15 / 34 % |
| Lucid Flex 50K | eval 3c | fondeada 2c | retiro 4000 | 146 | 24 / 23 % | 62 / 58 % | 79 / 71 % | 32 / 30 | 1.800 / 1.800 | 12 / 25 % | 18.486 / 15.956 | -876 / -876 | 12 / 26 % |
| Lucid Flex 50K | eval 3c | fondeada 1c | retiro 2500 | 146 | 20 / 21 % | 59 / 59 % | 81 / 79 % | 38 / 35 | 1.271 / 1.259 | 2 / 11 % | 14.107 / 12.749 | 7.660 / -876 | 2 / 11 % |
| Lucid Pro 50K | eval 4c | fondeada 2c | retiro 2000 | 192 | 29 / 24 % | 65 / 55 % | 79 / 62 % | 29 / 26 | 1.800 / 1.800 | 16 / 38 % | 19.114 / 12.933 | -960 / -960 | 16 / 38 % |
| Lucid Flex 50K | eval 4c | fondeada 2c | retiro 4000 | 146 | 29 / 24 % | 67 / 56 % | 82 / 65 % | 29 / 27 | 1.800 / 1.800 | 13 / 34 % | 19.994 / 14.691 | -876 / -876 | 13 / 34 % |
| Lucid Flex 50K | eval 2c | fondeada 2c | retiro 4000 | 146 | 23 / 19 % | 56 / 52 % | 77 / 72 % | 38 / 38 | 1.800 / 1.800 | 5 / 16 % | 18.632 / 16.102 | 9.048 / -876 | 5 / 16 % |
| Lucid Flex 150K | eval 6c | fondeada 3c | retiro 4600 | 285 | 27 / 22 % | 61 / 54 % | 72 / 60 % | 28 / 27 | 2.543 / 2.532 | 24 / 41 % | 26.255 / 18.639 | -855 / -855 | 24 / 41 % |
| Lucid Flex 150K | eval 4c | fondeada 3c | retiro 4600 | 285 | 20 / 16 % | 53 / 48 % | 72 / 62 % | 37 / 35 | 2.594 / 2.596 | 15 / 32 % | 25.079 / 18.939 | -855 / -855 | 15 / 32 % |
| Lucid Flex 50K | eval 2c | fondeada 1c | retiro 2500 | 146 | 17 / 18 % | 54 / 53 % | 79 / 77 % | 41 / 41 | 1.284 / 1.275 | 1 / 6 % | 13.964 / 12.238 | 7.760 / 4.509 | 1 / 6 % |
| Lucid Pro 50K | eval 2c | fondeada 1c | retiro 500 | 192 | 20 / 18 % | 54 / 51 % | 78 / 73 % | 41 / 40 | 668 / 688 | 1 / 11 % | 13.062 / 11.015 | 7.816 / -941 | 1 / 12 % |
| Lucid Pro 25K | eval 1c | fondeada 1c | retiro 500 | 123 | 22 / 16 % | 52 / 47 % | 76 / 67 % | 41 / 44 | 900 / 900 | 2 / 8 % | 7.812 / 6.130 | 4.581 / 1.545 | 2 / 8 % |
| Lucid Flex 150K | eval 6c | fondeada 3c | retiro 6000 **(preset)** | 285 | 22 / 19 % | 55 / 48 % | 68 / 57 % | 31 / 29 | 2.700 / 2.700 | 25 / 42 % | 26.850 / 17.752 | -855 / -855 | 25 / 42 % |
| Lucid Pro 50K | eval 2c | fondeada 2c | retiro 2000 | 192 | 19 / 19 % | 51 / 49 % | 74 / 66 % | 40 / 36 | 1.800 / 1.800 | 9 / 26 % | 17.106 / 13.002 | 2.256 / -960 | 9 / 27 % |
| MFFU Rapid 50K | eval 3c | fondeada 2c | retiro 2600 | 157 | 23 / 22 % | 56 / 54 % | 74 / 67 % | 33 / 30 | 854 / 883 | 17 / 30 % | 24.306 / 15.900 | -942 / -942 | 17 / 30 % |
| Lucid Flex 150K | eval 6c | fondeada 2c | retiro 4600 | 285 | 17 / 17 % | 53 / 50 % | 71 / 62 % | 34 / 32 | 2.341 / 2.354 | 19 / 34 % | 23.197 / 17.243 | -855 / -855 | 19 / 34 % |
| Lucid Pro 25K | eval 1c | fondeada 1c | retiro 1000 | 123 | 19 / 14 % | 49 / 42 % | 74 / 64 % | 45 / 47 | 900 / 900 | 2 / 8 % | 7.913 / 6.216 | 4.581 / 1.385 | 2 / 9 % |
| MFFU Rapid 50K | eval 2c | fondeada 2c | retiro 2600 | 157 | 20 / 21 % | 53 / 53 % | 74 / 71 % | 40 / 36 | 843 / 832 | 7 / 16 % | 23.822 / 18.252 | 5.384 / -942 | 7 / 16 % |
| Lucid Flex 150K | eval 4c | fondeada 2c | retiro 4600 | 285 | 13 / 12 % | 47 / 42 % | 72 / 66 % | 44 / 41 | 2.394 / 2.367 | 9 / 23 % | 23.330 / 18.139 | 5.358 / -855 | 9 / 23 % |
| Lucid Flex 150K | eval 4c | fondeada 3c | retiro 6000 | 285 | 15 / 14 % | 48 / 43 % | 69 / 59 % | 40 / 37 | 2.700 / 2.700 | 16 / 34 % | 25.290 / 19.035 | -855 / -855 | 16 / 34 % |
| Lucid Flex 50K | eval 1x8 | fondeada 2c | retiro 2500 | 146 | 14 / 14 % | 44 / 43 % | 66 / 63 % | 50 / 48 | 1.729 / 1.643 | 2 / 7 % | 15.345 / 12.605 | 6.913 / 1.751 | 2 / 8 % |
| MFFU Rapid 50K | eval 3c | fondeada 2c | retiro 4100 | 157 | 15 / 15 % | 47 / 44 % | 68 / 60 % | 39 / 36 | 886 / 867 | 17 / 34 % | 33.742 / 18.063 | -942 / -942 | 17 / 34 % |
| Lucid Flex 150K | eval 6c | fondeada 2c | retiro 6000 | 285 | 12 / 13 % | 45 / 40 % | 66 / 58 % | 41 / 38 | 2.700 / 2.700 | 19 / 35 % | 23.730 / 17.190 | -855 / -855 | 19 / 35 % |
| Lucid Pro 50K | eval 4c | fondeada 1c | retiro 2000 **(preset)** | 192 | 12 / 10 % | 44 / 39 % | 71 / 63 % | 47 / 46 | 1.800 / 1.800 | 2 / 16 % | 14.082 / 11.598 | 9.078 / -960 | 2 / 16 % |
| Lucid Flex 50K | eval 1x8 | fondeada 2c | retiro 4000 | 146 | 11 / 11 % | 38 / 37 % | 59 / 57 % | 54 / 54 | 1.800 / 1.800 | 2 / 9 % | 16.832 / 13.378 | 7.978 / 778 | 2 / 9 % |
| Lucid Flex 50K | eval 1x8 | fondeada 1c | retiro 2500 | 146 | 9 / 9 % | 38 / 38 % | 66 / 64 % | 52 / 53 | 1.288 / 1.261 | 0 / 2 % | 12.438 / 10.489 | 6.626 / 4.410 | 0 / 2 % |
| Lucid Flex 150K | eval 4c | fondeada 2c | retiro 6000 | 285 | 9 / 8 % | 40 / 36 % | 65 / 59 % | 48 / 47 | 2.700 / 2.700 | 10 / 24 % | 23.445 / 18.045 | 6.390 / -855 | 10 / 24 % |
| Lucid Pro 50K | eval 3c | fondeada 1c | retiro 2000 | 192 | 10 / 10 % | 40 / 37 % | 68 / 63 % | 50 / 49 | 1.800 / 1.800 | 4 / 12 % | 13.890 / 11.640 | 8.358 / -960 | 4 / 13 % |
| MFFU Rapid 50K | eval 2c | fondeada 2c | retiro 4100 | 157 | 12 / 15 % | 43 / 41 % | 66 / 62 % | 47 / 43 | 1.007 / 893 | 8 / 21 % | 34.072 / 21.606 | 7.404 / -942 | 8 / 21 % |
| Lucid Flex 50K | eval 4c | fondeada 1c | retiro 4000 | 146 | 11 / 11 % | 43 / 40 % | 70 / 64 % | 49 / 46 | 1.800 / 1.800 | 2 / 16 % | 15.470 / 12.648 | 8.270 / -876 | 2 / 16 % |
| MFFU Rapid 50K | eval 1x8 | fondeada 2c | retiro 2600 | 157 | 9 / 12 % | 35 / 40 % | 58 / 60 % | 56 / 51 | 858 / 845 | 2 / 6 % | 18.948 / 15.042 | 4.239 / 2.101 | 4 / 7 % |
| Lucid Flex 50K | eval 3c | fondeada 1c | retiro 4000 | 146 | 9 / 11 % | 39 / 40 % | 67 / 65 % | 51 / 48 | 1.800 / 1.800 | 2 / 12 % | 14.108 / 13.013 | 7.978 / -876 | 3 / 12 % |
| MFFU Rapid 50K | eval 3c | fondeada 1c | retiro 2600 | 157 | 11 / 10 % | 41 / 38 % | 68 / 62 % | 49 / 49 | 688 / 686 | 5 / 15 % | 18.068 / 12.681 | 7.378 / -942 | 5 / 15 % |
| Lucid Flex 50K | eval 2c | fondeada 1c | retiro 4000 | 146 | 6 / 9 % | 35 / 35 % | 65 / 60 % | 54 / 55 | 1.800 / 1.800 | 1 / 6 % | 13.962 / 12.502 | 8.270 / 5.244 | 1 / 6 % |
| MFFU Rapid 50K | eval 2c | fondeada 1c | retiro 2600 | 157 | 8 / 9 % | 36 / 34 % | 65 / 60 % | 53 / 56 | 677 / 701 | 1 / 7 % | 17.733 / 13.266 | 7.906 / 3.180 | 1 / 7 % |
| Lucid Pro 50K | eval 2c | fondeada 1c | retiro 2000 | 192 | 6 / 8 % | 34 / 33 % | 63 / 57 % | 55 / 54 | 1.800 / 1.800 | 1 / 12 % | 13.521 / 11.229 | 8.457 / -960 | 1 / 12 % |
| MFFU Rapid 50K | eval 1x8 | fondeada 2c | retiro 4100 | 157 | 4 / 7 % | 26 / 31 % | 49 / 51 % | 65 / 60 | 914 / 886 | 3 / 9 % | 30.212 / 20.049 | 7.566 / -256 | 4 / 10 % |
| Lucid Flex 50K | eval 1x8 | fondeada 1c | retiro 4000 **(preset)** | 146 | 5 / 6 % | 25 / 22 % | 51 / 48 % | 65 / 68 | 1.800 / 1.800 | 0 / 2 % | 12.308 / 10.362 | 8.124 / 4.801 | 0 / 2 % |
| MFFU Rapid 50K | eval 1x8 | fondeada 1c | retiro 2600 | 157 | 3 / 5 % | 24 / 24 % | 51 / 50 % | 65 / 65 | 683 / 685 | 0 / 2 % | 16.695 / 12.479 | 7.246 / 4.056 | 1 / 3 % |
| MFFU Rapid 50K | eval 3c | fondeada 1c | retiro 4100 | 157 | 5 / 6 % | 25 / 21 % | 52 / 44 % | 63 / 65 | 681 / 666 | 5 / 16 % | 18.033 / 14.510 | 7.003 / -942 | 5 / 16 % |
| MFFU Rapid 50K | eval 2c | fondeada 1c | retiro 4100 | 157 | 3 / 5 % | 21 / 19 % | 47 / 42 % | 68 / 70 | 678 / 685 | 1 / 8 % | 17.863 / 15.138 | 8.052 / 2.690 | 2 / 8 % |
| MFFU Rapid 50K | eval 1x8 | fondeada 1c | retiro 4100 **(preset)** | 157 | 2 / 3 % | 13 / 14 % | 37 / 34 % | 79 / 81 | 691 / 656 | 0 / 3 % | 16.641 / 14.465 | 7.084 / 4.034 | 1 / 4 % |

## Plazas con preset en NQMaster.cs: edge cero

| Configuración | Precio | Cobro ≤ 22 d | Cobro ≤ 44 d | Cobro ≤ 66 d | Día del 1.er cobro (mediana) | 1.er cobro $ | Sin caja | Neto 12 m (mediana) | Neto 12 m (p10) | Año en pérdida |
|---|---|---|---|---|---|---|---|---|---|---|
| Lucid Pro 50K | eval 3c | fondeada 2c | retiro 500 | 192 | 12 / 13 % | 20 / 20 % | 21 / 20 % | 21 / 20 | 1.029 / 1.225 | 96 / 95 % | -960 / -960 | -960 / -960 | 97 / 95 % |
| Lucid Pro 50K | eval 4c | fondeada 2c | retiro 500 | 192 | 13 / 14 % | 18 / 18 % | 19 / 19 % | 18 / 16 | 1.029 / 1.060 | 98 / 96 % | -960 / -960 | -960 / -960 | 98 / 96 % |
| Lucid Flex 50K | eval 3c | fondeada 2c | retiro 2500 | 146 | 10 / 9 % | 19 / 18 % | 22 / 18 % | 25 / 24 | 1.800 / 1.594 | 86 / 92 % | -876 / -876 | -876 / -876 | 87 / 92 % |
| Lucid Flex 50K | eval 4c | fondeada 2c | retiro 2500 | 146 | 8 / 8 % | 16 / 15 % | 17 / 16 % | 23 / 21 | 1.800 / 1.597 | 92 / 95 % | -876 / -876 | -876 / -876 | 92 / 96 % |
| Lucid Pro 50K | eval 2c | fondeada 2c | retiro 500 | 192 | 8 / 12 % | 16 / 22 % | 21 / 25 % | 33 / 26 | 1.029 / 1.137 | 95 / 89 % | -960 / -960 | -960 / -960 | 96 / 90 % |
| Lucid Flex 25K | eval 1c | fondeada 1c | retiro 1000 | 89 | 7 / 9 % | 18 / 20 % | 31 / 31 % | 56 / 48 | 900 / 859 | 63 / 72 % | -979 / -979 | -979 / -979 | 70 / 77 % |
| Lucid Pro 25K | eval 2c | fondeada 1c | retiro 500 | 123 | 7 / 6 % | 16 / 15 % | 23 / 18 % | 36 / 30 | 900 / 900 | 85 / 91 % | -984 / -984 | -984 / -984 | 87 / 92 % |
| Lucid Flex 50K | eval 2c | fondeada 2c | retiro 2500 | 146 | 6 / 8 % | 18 / 20 % | 27 / 26 % | 39 / 34 | 1.800 / 1.785 | 78 / 83 % | -876 / -876 | -876 / -876 | 79 / 84 % |
| Lucid Pro 50K | eval 4c | fondeada 1c | retiro 500 | 192 | 9 / 8 % | 18 / 15 % | 24 / 19 % | 34 / 28 | 704 / 742 | 88 / 90 % | -960 / -960 | -960 / -960 | 89 / 92 % |
| Lucid Pro 25K | eval 2c | fondeada 1c | retiro 1000 **(preset)** | 123 | 7 / 6 % | 16 / 14 % | 23 / 17 % | 37 / 30 | 900 / 900 | 85 / 91 % | -984 / -984 | -984 / -984 | 87 / 92 % |
| Lucid Pro 50K | eval 3c | fondeada 1c | retiro 500 | 192 | 6 / 7 % | 16 / 17 % | 23 / 22 % | 41 / 34 | 707 / 742 | 86 / 88 % | -960 / -960 | -960 / -960 | 88 / 90 % |
| Lucid Flex 25K | eval 1c | fondeada 1c | retiro 1500 **(preset)** | 89 | 7 / 8 % | 17 / 18 % | 29 / 29 % | 58 / 48 | 900 / 900 | 63 / 72 % | -979 / -979 | -979 / -979 | 69 / 77 % |
| Lucid Flex 50K | eval 4c | fondeada 1c | retiro 2500 | 146 | 6 / 6 % | 16 / 13 % | 21 / 18 % | 35 / 32 | 1.320 / 1.244 | 88 / 92 % | -876 / -876 | -876 / -876 | 89 / 93 % |
| Lucid Pro 50K | eval 3c | fondeada 2c | retiro 2000 | 192 | 4 / 8 % | 10 / 16 % | 12 / 17 % | 32 / 23 | 1.800 / 1.800 | 97 / 94 % | -960 / -960 | -960 / -960 | 98 / 95 % |
| Lucid Flex 50K | eval 3c | fondeada 2c | retiro 4000 | 146 | 8 / 7 % | 16 / 14 % | 19 / 14 % | 28 / 25 | 1.800 / 1.800 | 87 / 92 % | -876 / -876 | -876 / -876 | 88 / 92 % |
| Lucid Flex 50K | eval 3c | fondeada 1c | retiro 2500 | 146 | 6 / 7 % | 16 / 15 % | 23 / 20 % | 40 / 36 | 1.345 / 1.295 | 81 / 88 % | -876 / -876 | -876 / -876 | 84 / 89 % |
| Lucid Pro 50K | eval 4c | fondeada 2c | retiro 2000 | 192 | 5 / 10 % | 10 / 15 % | 11 / 16 % | 24 / 19 | 1.800 / 1.800 | 98 / 96 % | -960 / -960 | -960 / -960 | 98 / 96 % |
| Lucid Flex 50K | eval 4c | fondeada 2c | retiro 4000 | 146 | 6 / 6 % | 13 / 11 % | 15 / 12 % | 24 / 21 | 1.800 / 1.800 | 92 / 95 % | -876 / -876 | -876 / -876 | 92 / 95 % |
| Lucid Flex 50K | eval 2c | fondeada 2c | retiro 4000 | 146 | 6 / 6 % | 16 / 15 % | 24 / 21 % | 40 / 35 | 1.800 / 1.800 | 79 / 84 % | -876 / -876 | -876 / -876 | 80 / 86 % |
| Lucid Flex 150K | eval 6c | fondeada 3c | retiro 4600 | 285 | 6 / 8 % | 12 / 12 % | 12 / 12 % | 23 / 18 | 2.700 / 2.700 | 94 / 94 % | -855 / -855 | -855 / -855 | 94 / 94 % |
| Lucid Flex 150K | eval 4c | fondeada 3c | retiro 4600 | 285 | 3 / 6 % | 10 / 11 % | 14 / 14 % | 34 / 28 | 2.700 / 2.700 | 89 / 91 % | -855 / -855 | -855 / -855 | 90 / 92 % |
| Lucid Flex 50K | eval 2c | fondeada 1c | retiro 2500 | 146 | 5 / 6 % | 15 / 16 % | 24 / 25 % | 47 / 42 | 1.361 / 1.325 | 74 / 79 % | -876 / -876 | -876 / -876 | 77 / 81 % |
| Lucid Pro 50K | eval 2c | fondeada 1c | retiro 500 | 192 | 5 / 8 % | 15 / 17 % | 24 / 24 % | 44 / 39 | 669 / 742 | 83 / 84 % | -960 / -960 | -960 / -960 | 86 / 86 % |
| Lucid Pro 25K | eval 1c | fondeada 1c | retiro 500 | 123 | 4 / 6 % | 11 / 14 % | 20 / 21 % | 55 / 42 | 900 / 900 | 76 / 82 % | -984 / -984 | -984 / -984 | 81 / 86 % |
| Lucid Flex 150K | eval 6c | fondeada 3c | retiro 6000 **(preset)** | 285 | 5 / 6 % | 10 / 10 % | 11 / 10 % | 24 / 19 | 2.700 / 2.700 | 94 / 94 % | -855 / -855 | -855 / -855 | 94 / 95 % |
| Lucid Pro 50K | eval 2c | fondeada 2c | retiro 2000 | 192 | 2 / 8 % | 6 / 18 % | 10 / 22 % | 43 / 31 | 1.800 / 1.800 | 96 / 88 % | -960 / -960 | -960 / -960 | 97 / 90 % |
| MFFU Rapid 50K | eval 3c | fondeada 2c | retiro 2600 | 157 | 8 / 10 % | 14 / 17 % | 16 / 19 % | 21 / 22 | 1.108 / 1.193 | 93 / 92 % | -942 / -942 | -942 / -942 | 94 / 93 % |
| Lucid Flex 150K | eval 6c | fondeada 2c | retiro 4600 | 285 | 4 / 6 % | 10 / 10 % | 12 / 12 % | 27 / 24 | 2.510 / 2.499 | 93 / 92 % | -855 / -855 | -855 / -855 | 93 / 92 % |
| Lucid Pro 25K | eval 1c | fondeada 1c | retiro 1000 | 123 | 4 / 6 % | 11 / 13 % | 20 / 20 % | 56 / 42 | 900 / 900 | 76 / 82 % | -984 / -984 | -984 / -984 | 81 / 85 % |
| MFFU Rapid 50K | eval 2c | fondeada 2c | retiro 2600 | 157 | 4 / 5 % | 11 / 14 % | 17 / 19 % | 41 / 37 | 950 / 1.193 | 88 / 88 % | -942 / -942 | -942 / -942 | 90 / 90 % |
| Lucid Flex 150K | eval 4c | fondeada 2c | retiro 4600 | 285 | 4 / 6 % | 10 / 11 % | 16 / 15 % | 40 / 34 | 2.558 / 2.602 | 88 / 89 % | -855 / -855 | -855 / -855 | 88 / 90 % |
| Lucid Flex 150K | eval 4c | fondeada 3c | retiro 6000 | 285 | 3 / 6 % | 9 / 10 % | 13 / 12 % | 37 / 29 | 2.700 / 2.700 | 90 / 91 % | -855 / -855 | -855 / -855 | 90 / 92 % |
| Lucid Flex 50K | eval 1x8 | fondeada 2c | retiro 2500 | 146 | 4 / 5 % | 12 / 10 % | 21 / 18 % | 64 / 59 | 1.800 / 1.785 | 61 / 72 % | -876 / -876 | -876 / -876 | 66 / 78 % |
| MFFU Rapid 50K | eval 3c | fondeada 2c | retiro 4100 | 157 | 5 / 6 % | 11 / 12 % | 12 / 14 % | 30 / 26 | 982 / 1.011 | 93 / 92 % | -942 / -942 | -942 / -942 | 94 / 92 % |
| Lucid Flex 150K | eval 6c | fondeada 2c | retiro 6000 | 285 | 3 / 6 % | 7 / 9 % | 9 / 10 % | 33 / 22 | 2.700 / 2.700 | 93 / 93 % | -855 / -855 | -855 / -855 | 94 / 94 % |
| Lucid Pro 50K | eval 4c | fondeada 1c | retiro 2000 **(preset)** | 192 | 2 / 4 % | 8 / 8 % | 14 / 12 % | 50 / 42 | 1.800 / 1.800 | 87 / 91 % | -960 / -960 | -960 / -960 | 89 / 92 % |
| Lucid Flex 50K | eval 1x8 | fondeada 2c | retiro 4000 | 146 | 3 / 4 % | 10 / 8 % | 18 / 15 % | 66 / 60 | 1.800 / 1.800 | 64 / 75 % | -876 / -876 | -876 / -876 | 69 / 79 % |
| Lucid Flex 50K | eval 1x8 | fondeada 1c | retiro 2500 | 146 | 3 / 5 % | 11 / 10 % | 20 / 20 % | 72 / 63 | 1.413 / 1.361 | 56 / 63 % | -876 / -876 | -876 / -876 | 65 / 73 % |
| Lucid Flex 150K | eval 4c | fondeada 2c | retiro 6000 | 285 | 3 / 6 % | 8 / 9 % | 13 / 12 % | 41 / 31 | 2.700 / 2.700 | 88 / 90 % | -855 / -855 | -855 / -855 | 89 / 90 % |
| Lucid Pro 50K | eval 3c | fondeada 1c | retiro 2000 | 192 | 2 / 5 % | 8 / 10 % | 15 / 14 % | 55 / 40 | 1.800 / 1.800 | 86 / 89 % | -960 / -960 | -960 / -960 | 88 / 91 % |
| MFFU Rapid 50K | eval 2c | fondeada 2c | retiro 4100 | 157 | 2 / 4 % | 7 / 9 % | 11 / 14 % | 47 / 39 | 1.136 / 1.343 | 90 / 89 % | -942 / -942 | -942 / -942 | 91 / 90 % |
| Lucid Flex 50K | eval 4c | fondeada 1c | retiro 4000 | 146 | 2 / 3 % | 8 / 7 % | 14 / 12 % | 48 / 42 | 1.800 / 1.800 | 88 / 92 % | -876 / -876 | -876 / -876 | 89 / 93 % |
| MFFU Rapid 50K | eval 1x8 | fondeada 2c | retiro 2600 | 157 | 4 / 4 % | 9 / 9 % | 16 / 17 % | 67 / 59 | 1.108 / 870 | 72 / 75 % | -942 / -942 | -942 / -942 | 76 / 80 % |
| Lucid Flex 50K | eval 3c | fondeada 1c | retiro 4000 | 146 | 4 / 3 % | 9 / 8 % | 16 / 13 % | 51 / 44 | 1.800 / 1.800 | 83 / 87 % | -876 / -876 | -876 / -876 | 85 / 89 % |
| MFFU Rapid 50K | eval 3c | fondeada 1c | retiro 2600 | 157 | 2 / 3 % | 7 / 7 % | 11 / 11 % | 43 / 46 | 756 / 715 | 92 / 92 % | -942 / -942 | -942 / -942 | 93 / 94 % |
| Lucid Flex 50K | eval 2c | fondeada 1c | retiro 4000 | 146 | 2 / 4 % | 8 / 10 % | 15 / 17 % | 58 / 50 | 1.800 / 1.800 | 76 / 80 % | -876 / -876 | -876 / -876 | 81 / 82 % |
| MFFU Rapid 50K | eval 2c | fondeada 1c | retiro 2600 | 157 | 2 / 3 % | 6 / 6 % | 11 / 12 % | 60 / 56 | 903 / 715 | 85 / 88 % | -942 / -942 | -942 / -942 | 87 / 90 % |
| Lucid Pro 50K | eval 2c | fondeada 1c | retiro 2000 | 192 | 2 / 5 % | 6 / 9 % | 13 / 15 % | 61 / 49 | 1.800 / 1.800 | 83 / 85 % | -960 / -960 | -960 / -960 | 85 / 87 % |
| MFFU Rapid 50K | eval 1x8 | fondeada 2c | retiro 4100 | 157 | 2 / 3 % | 6 / 6 % | 11 / 11 % | 72 / 66 | 1.230 / 1.229 | 77 / 80 % | -942 / -942 | -942 / -942 | 79 / 82 % |
| Lucid Flex 50K | eval 1x8 | fondeada 1c | retiro 4000 **(preset)** | 146 | 2 / 4 % | 6 / 8 % | 12 / 13 % | 84 / 74 | 1.800 / 1.800 | 64 / 70 % | -876 / -876 | -876 / -876 | 66 / 74 % |
| MFFU Rapid 50K | eval 1x8 | fondeada 1c | retiro 2600 | 157 | 2 / 2 % | 6 / 5 % | 10 / 8 % | 84 / 94 | 840 / 715 | 72 / 74 % | -942 / -942 | -942 / -942 | 76 / 81 % |
| MFFU Rapid 50K | eval 3c | fondeada 1c | retiro 4100 | 157 | 1 / 1 % | 4 / 4 % | 7 / 7 % | 56 / 57 | 919 / 649 | 92 / 93 % | -942 / -942 | -942 / -942 | 93 / 94 % |
| MFFU Rapid 50K | eval 2c | fondeada 1c | retiro 4100 | 157 | 1 / 1 % | 3 / 3 % | 7 / 7 % | 70 / 66 | 872 / 651 | 87 / 89 % | -942 / -942 | -942 / -942 | 88 / 91 % |
| MFFU Rapid 50K | eval 1x8 | fondeada 1c | retiro 4100 **(preset)** | 157 | 1 / 1 % | 3 / 3 % | 6 / 5 % | 102 / 108 | 824 / 741 | 76 / 78 % | -942 / -942 | -942 / -942 | 80 / 84 % |

## Planes del relevamiento (condicionales): edge −35 % (caso de planificación)

| Configuración | Precio | Cobro ≤ 22 d | Cobro ≤ 44 d | Cobro ≤ 66 d | Día del 1.er cobro (mediana) | 1.er cobro $ | Sin caja | Neto 12 m (mediana) | Neto 12 m (p10) | Año en pérdida |
|---|---|---|---|---|---|---|---|---|---|---|
| FTMO Futures Growth 50K | eval 4c | fondeada 1c | retiro apenas se puede | 119 | 34 / 35 % | 72 / 73 % | 83 / 78 % | 27 / 24 | 536 / 496 | 16 / 30 % | 8.181 / 5.548 | -952 / -952 | 16 / 32 % |
| FTMO Futures Growth 50K | eval 3c | fondeada 1c | retiro apenas se puede | 119 | 32 / 28 % | 68 / 68 % | 84 / 79 % | 30 / 28 | 581 / 529 | 12 / 26 % | 8.221 / 5.924 | -941 / -952 | 13 / 27 % |
| Tradeify Select 50K | eval 4c | fondeada 1c | retiro apenas se puede | 116 | 25 / 23 % | 64 / 64 % | 79 / 73 % | 31 / 28 | 624 / 691 | 23 / 38 % | 6.438 / 3.483 | -928 / -928 | 26 / 40 % |
| FTMO Futures Growth 50K | eval 2c | fondeada 1c | retiro apenas se puede | 119 | 25 / 23 % | 62 / 60 % | 80 / 80 % | 36 / 35 | 613 / 563 | 4 / 11 % | 8.243 / 6.983 | 1.671 / -935 | 4 / 12 % |
| Lucid Flex 50K | eval 4c | fondeada 1c | retiro apenas se puede | 146 | 25 / 27 % | 62 / 61 % | 74 / 69 % | 28 / 26 | 730 / 742 | 26 / 40 % | 5.967 / 3.411 | -876 / -876 | 28 / 42 % |
| Tradeify Select 50K | eval 3c | fondeada 1c | retiro apenas se puede | 116 | 23 / 20 % | 61 / 60 % | 80 / 76 % | 34 / 32 | 701 / 651 | 17 / 31 % | 7.071 / 4.301 | -928 / -928 | 20 / 33 % |
| Lucid Flex 50K | eval 3c | fondeada 1c | retiro apenas se puede | 146 | 24 / 20 % | 60 / 56 % | 76 / 66 % | 32 / 30 | 764 / 729 | 20 / 43 % | 6.658 / 2.154 | -876 / -876 | 21 / 44 % |
| Trading Pit Prime 50K | eval 3c | fondeada 1c | retiro apenas se puede | 150 | 26 / 26 % | 58 / 57 % | 74 / 67 % | 31 / 27 | 412 / 410 | 26 / 42 % | 4.900 / 1.799 | -900 / -900 | 27 / 44 % |
| FTMO Futures Pro 50K | eval 3c | fondeada 1c | retiro apenas se puede | 139 | 18 / 13 % | 58 / 44 % | 70 / 47 % | 31 / 28 | 1.160 / 1.365 | 29 / 61 % | 6.760 / -973 | -973 / -973 | 29 / 62 % |
| Trading Pit Prime 50K | eval 2c | fondeada 1c | retiro apenas se puede | 150 | 25 / 23 % | 57 / 60 % | 74 / 78 % | 35 / 33 | 426 / 419 | 13 / 19 % | 6.001 / 5.362 | -900 / -900 | 15 / 20 % |
| Tradeify Select 50K | eval 2c | fondeada 1c | retiro apenas se puede | 116 | 19 / 16 % | 56 / 53 % | 75 / 74 % | 40 / 39 | 711 / 738 | 5 / 15 % | 7.434 / 6.231 | 507 / -928 | 8 / 18 % |
| FundedNext Flex 50K | eval 4c | fondeada 1c | retiro apenas se puede | 71 | 19 / 20 % | 55 / 63 % | 74 / 80 % | 36 / 31 | 741 / 753 | 19 / 22 % | 6.545 / 5.796 | -994 / -994 | 21 / 24 % |
| Lucid Flex 50K | eval 2c | fondeada 1c | retiro apenas se puede | 146 | 19 / 18 % | 54 / 52 % | 72 / 72 % | 39 / 37 | 800 / 748 | 12 / 24 % | 7.188 / 5.362 | -876 / -876 | 13 / 26 % |
| Trading Pit Prime 50K | eval 4c | fondeada 1c | retiro apenas se puede | 150 | 24 / 25 % | 52 / 51 % | 62 / 56 % | 28 / 24 | 413 / 379 | 43 / 59 % | 1.969 / -900 | -900 / -904 | 44 / 60 % |
| FTMO Futures Pro 50K | eval 2c | fondeada 1c | retiro apenas se puede | 139 | 14 / 11 % | 50 / 50 % | 71 / 68 % | 39 / 36 | 1.390 / 1.325 | 20 / 29 % | 6.997 / 5.968 | -973 / -973 | 20 / 29 % |
| FundedNext Rapid Daily 50K | eval 4c | fondeada 1c | retiro apenas se puede | 150 | 19 / 19 % | 49 / 43 % | 65 / 56 % | 36 / 33 | 476 / 432 | 22 / 45 % | 5.873 / 1.734 | -900 / -900 | 23 / 45 % |
| FundedNext Flex 50K | eval 3c | fondeada 1c | retiro apenas se puede | 71 | 17 / 18 % | 49 / 56 % | 69 / 77 % | 41 / 36 | 755 / 753 | 18 / 19 % | 6.372 / 5.209 | -994 / -994 | 20 / 21 % |
| FundedNext Rapid Pro 50K | eval 4c | fondeada 1c | retiro apenas se puede | 150 | 23 / 18 % | 48 / 44 % | 65 / 58 % | 36 / 35 | 1.080 / 1.080 | 21 / 34 % | 3.870 / 3.045 | -900 / -900 | 21 / 35 % |
| FundedNext Flex 50K | eval 2c | fondeada 1c | retiro apenas se puede | 71 | 15 / 14 % | 47 / 47 % | 67 / 66 % | 45 / 44 | 757 / 859 | 7 / 12 % | 6.696 / 5.829 | 125 / -960 | 10 / 15 % |
| TradeDay Fast Pass 50K | eval 4c | fondeada 1c | retiro apenas se puede | 95 | 19 / 20 % | 46 / 50 % | 67 / 68 % | 43 / 37 | 1.200 / 1.200 | 11 / 19 % | 5.490 / 4.610 | -950 / -950 | 12 / 20 % |

## Elegido contra la base, los tres casos

| Caso | Plaza | Cobro ≤ 44 d | Día del 1.er cobro (mediana) | Cobra dentro de 12 m | Sin caja | Neto 12 m (mediana) | Neto 12 m (p10) | Evals por año |
|---|---|---|---|---|---|---|---|---|
| Edge completo | elegido: Lucid Flex 25K | eval 1c | fondeada 1c | retiro 1000 | 71 / 63 % | 31 / 35 | 100 / 98 % | 0 / 2 % | 8.767 / 7.149 | 4.763 / 2.724 | 9,2 / 12,4 |
| Edge completo | base: Lucid Flex 50K | eval 1x8 | fondeada 1c | retiro 4000 | 25 / 22 % | 65 / 68 | 100 / 98 % | 0 / 2 % | 12.308 / 10.362 | 8.124 / 4.801 | 3,2 / 4,9 |
| Edge −35 % | elegido: Lucid Flex 25K | eval 1c | fondeada 1c | retiro 1000 | 46 / 45 % | 45 / 44 | 94 / 88 % | 7 / 16 % | 4.750 / 3.796 | 60 / -979 | 12,7 / 16,0 |
| Edge −35 % | base: Lucid Flex 50K | eval 1x8 | fondeada 1c | retiro 4000 | 15 / 14 % | 87 / 81 | 90 / 82 % | 6 / 17 % | 8.124 / 6.616 | 291 / -876 | 4,6 / 6,3 |
| Edge cero | elegido: Lucid Flex 25K | eval 1c | fondeada 1c | retiro 1000 | 18 / 20 % | 56 / 48 | 49 / 43 % | 63 / 72 % | -979 / -979 | -979 / -979 | 23,3 / 27,7 |
| Edge cero | base: Lucid Flex 50K | eval 1x8 | fondeada 1c | retiro 4000 | 6 / 8 % | 84 / 74 | 35 / 29 % | 64 / 70 % | -876 / -876 | -876 / -876 | 10,7 / 11,7 |

El día mediano del primer cobro se calcula solo sobre los caminos que cobran; con edge cero la mayoría no cobra nunca (columna "Cobra dentro de 12 m").

## Desvíos respecto del plan

- El plan decía fondeada de 1 y 2 contratos para todas las plazas chicas. En las dos 25K se corrió solo 1 contrato: con 2 el tope de 10 micros de la firma (que el simulador no modela) se violaría seguido. La fondeada de 25K a 2 contratos queda sin medir.

## Límites

- Simulación, no resultados reales. La estrategia se diseñó conociendo 2020-26: T2 no es fuera de muestra para el edge, solo para esta elección.
- Reglas de los presets verificadas por web en octubre de 2026; las del relevamiento vienen de resúmenes de terceros. Confirmar precio y reglas antes de pagar.
- El tope de 10 micros de la 25K fondeada no está modelado: las 25K quedan levemente optimistas.
- No incluye el VPS ni costos mensuales de plataforma, que salen de la misma caja.
- Un retiro temprano deja menos colchón: mirar el neto a 12 meses y el p10 al lado de la rapidez.
