# Experimento 25: tres ideas públicas sin probar (ORB de Zarattini, ciclo FOMC, compra nocturna) — 2026-12-13

Regla pre-registrada: `docs/PLAN_2026-12-13_exp25.md` (commit `c60ac2e`). Script: `research/mine/exp25_ideas_publicas.py` → `research/mine/exp25_ideas_publicas.json`. Origen: el relevamiento de métodos de la ronda 10 (`docs/experimentos/revisiones/ideas_2026-12-13_r10/informe_metodos.md`), que buscó el método de Fede Esses y los de traders con evidencia pública. Fede Esses opera ICT con IFVG sobre NQ, el método con el que empezó este proyecto y que ya está probado.

**Controles:** sin futuro, 0 diferencias en 100 señales al azar por archivo (C1 y C3, en los tres archivos). Máquina independiente en Python puro, 0 diferencias en 200 sesiones al azar por archivo (C1: 597 sesiones con operación; C3: 286). El filtro de conflictos rápido reproduce `research_set("ultra_d4")` y `research_set("ultra_d4_mnq")` exactamente (7.573 y 3.271 operaciones).

## Veredicto

**Ninguna de las tres pasa. No cambia nada en `NQMaster.cs`.**

| Idea | Criterio 1: PF ≥ 1,2 en los tres períodos | Criterio 2: PF ≥ 1,1 con +4 ticks | Criterio 3: régimen 2010-19 | Criterio 4: regla 3 (T1 / T2) | Pasa |
|---|---|---|---|---|---|
| C1 ORB de 5 minutos | no (1,09 / 1,06 / 1,03) | no (1,02 / 1,00 / 0,98) | sí (1,17) | no / no | no |
| C3 nocturna tras día bajista | no (1,16 / 1,30 / 1,20) | no (1,08 / 1,24 / 1,15) | sí (1,21) | sí / no | no |

PF en IS / C24 / REAL. Régimen: NQ real 2010-06 → 2019-12 con costo normalizado (0,345 % del ATR).

| C2: sin cortos en semanas pares | Sharpe diario base → filtrado | Caída máxima | Peor mes | Cortos sacados (n · suma) | Control nulo (percentil de la mejora) | Cumple |
|---|---|---|---|---|---|---|
| `ultra_d4` T1 (2020-10 → 2023) | 3,49 → 3,03 | 4.514 → 3.521 | −1.162 → −1.082 | 734 · +$19.533 | 15,5 (hacía falta > 90) | no |
| `ultra_d4` T2 (2024 → 2026-10) | 4,05 → 3,66 | 3.462 → 2.998 | −2.191 → −1.510 | 569 · +$15.465 | 62,5 | no |
| `ultra_d4_mnq` (MNQ 2024-26) | 4,44 → 3,96 | 3.722 → 3.081 | −2.126 → −1.403 | 548 · +$17.571 | 49,3 | no |

C2 falla las tres condiciones: el Sharpe baja en los tres conjuntos, los cortos que se sacan ganan plata y la mejora observada no supera al azar.

## C1: ORB de 5 minutos con las reglas del paper

| Período | n | PF | Winrate | Neto (1 MNQ) | PF +4 ticks |
|---|---|---|---|---|---|
| IS 2020-23 | 1.029 | 1,09 | 23,7 % | $5.261 | 1,02 |
| C24 2024-26 | 705 | 1,06 | 25,4 % | $3.040 | 1,00 |
| REAL 2024-26 | 700 | 1,03 | 25,3 % | $1.791 | 0,98 |

- Opera casi todos los días. Sale por stop el 74-75 % de las veces, al cierre el 23-24 % y por el objetivo de 10 R el 2 %.
- Por año (REAL): 2024 PF 1,19; 2025 1,07; 2026 0,89. En 2010-19 tenía algo (PF 1,17 normalizado) y desde 2020 queda cerca de cero, como la réplica pública en NQ.
- En el portafolio baja el Sharpe (3,49 → 3,04 y 4,05 → 3,51) y empeora la caída máxima. Su Sharpe diario solo es 0,42 / 0,16, con correlación 0,33 / 0,22 con el sistema: se parece a lo que ya hacen OPEN_DRIVE, ORB60 y MOM1030, pero rinde menos.

## C3: compra nocturna después de un día RTH bajista

| Período | n | PF | Winrate | Neto (1 MNQ) | PF +4 ticks |
|---|---|---|---|---|---|
| IS 2020-23 | 453 | 1,16 | 54,5 % | $3.613 | 1,08 |
| C24 2024-26 | 328 | 1,30 | 57,9 % | $7.201 | 1,24 |
| REAL 2024-26 | 331 | 1,20 | 57,4 % | $5.510 | 1,15 |
| Régimen 2010-19 (normalizado) | 1.117 | 1,21 | 56,0 % | — | — |

- Es la única con señal: positiva en los cuatro períodos y casi sin correlación con el sistema (−0,04 / 0,06). Falla igual: en IS da PF 1,16 (se pedía 1,2) y 1,08 con +4 ticks (se pedía 1,1).
- Por año (IS): 2020 PF 1,23; 2021 1,80; 2022 0,95; 2023 1,01. En 2024-26 vuelve a dar 1,06-1,34 en REAL. No confirma que el drift haya desaparecido desde 2021, como dicen sus autores, pero 2022-23 fue plano.
- **Regla 3:** en T1 el Sharpe sube 3,49 → 3,50 (dentro del ruido). En T2 baja 4,05 → 3,97 y el peor mes empeora 5,2 %. A peso 1 su varianza (sin stop, 9 horas de posición) pesa más que su aporte: su Sharpe diario solo es 0,30 / 0,70.
- **Ronda 2 (no cuenta como validación, se miró después del resultado):** con estos números, la fórmula del Sharpe combinado da que sumaría en T2 con un peso cercano a 0,3 contra el sistema. A 1 MNQ eso pide que el resto opere unos 3 contratos por módulo. No se implementa: falla los criterios 1 y 2 en IS, y elegir el peso después de ver el resultado es sobreoptimizar.

## C2: semanas pares del ciclo FOMC

- Los cortos de NQMaster en semanas pares ganan $15.000-19.500 por período. Sacarlos baja la caída máxima y el peor mes, pero cuesta más ingreso del que ahorra en riesgo: el Sharpe cae en los tres conjuntos.
- El control nulo muestra que sacar la misma cantidad de cortos al azar cuesta parecido (mejora media −0,30 / −0,46 / −0,48). En T1, sacar los de semanas pares sale peor que el 84,5 % de los sorteos.
- **Descriptivo (no es criterio):** retorno diario medio de NQ (cierre a cierre de sesión) en semanas pares contra impares: 2020-23 0,063 % contra 0,077 %; 2024-26 0,083 % contra 0,086 %. El premio de las semanas pares que el paper midió en 1994-2016 no aparece en NQ 2020-26. 2010-19 no se pudo calcular porque el calendario FOMC de `research/news.py` empieza en 2020.

## Detalles de implementación

Se fijaron antes de ver resultados, solo mirando la cobertura de los datos. Están en el encabezado del script.

- C3 entra en la apertura de la primera vela de la sesión siguiente si es anterior a las 19:00 ET: en el CFD la sesión abre entre las 18:00 y las 18:07 el 15 % de los días.
- Las semanas FOMC se cuentan en días con sesión RTH de `nqdb.npz`.
- En la regla 3 el módulo no opera los días FOMC, igual que NQMaster: `ultra_d4` tiene 1 operación en día FOMC de 7.573.
- C2 rearma el portafolio desde las operaciones anteriores al `conflict_filter`: sacar un corto puede liberar un largo que antes quedaba bloqueado (37 / 26 / 24 largos nuevos).

## Lectura

Con esto quedan probadas todas las ideas con evidencia pública del relevamiento, salvo la de la última media hora condicionada al gamma de los dealers, que necesita datos pagos de GEX. Las tres que faltaban se probaron sin parámetros elegidos y ninguna pasa. Lo esperable era eso: la tasa base del repo ronda el 21 %, y la réplica del ORB y los autores del drift nocturno ya avisaban que estaban débiles.

La única con algo de señal (C3) tiene un Sharpe solo de 0,3-0,7, que con el tamaño mínimo de 1 MNQ diluye un sistema de Sharpe 3,5-4. No es la pieza «fuerte» que Federico pidió. Por el lado de las operaciones el techo sigue siendo el mismo: el sistema actual ya contiene las versiones que funcionan de estas familias.
