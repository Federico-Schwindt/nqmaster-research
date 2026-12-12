# Router de contexto y escalera de cuentas (12-dic) ❌
Volver a [[00 - MAPA]]

Dos experimentos con la regla escrita antes de calcular (`docs/PLAN_2026-12-12_exp13_14.md`, commit `b03b4d1`).

## Experimento 13: un modelo que elige qué operaciones tomar según el contexto ❌
- **Idea:** que los módulos no operen siempre; un modelo entrenado mira el día y la sesión (29 variables: VWAP, rango, tendencia, gap, ATR, volumen relativo real de futuros, actividad y eficiencia de la última hora, resultado del día hasta ese momento, posiciones abiertas, CPI, NFP, víspera de FOMC, hora, día de semana) y saltea el 20 % de operaciones con peor puntaje.
- **Cómo se midió:** HistGradientBoosting entrenado una sola vez en 2020-22 (2.609 operaciones) y probado congelado en 2023-26 (4.797). Set de campaña `ultra_d4` sobre futuros reales de NQ. Informe: `docs/experimentos/13_router_contexto.md`. Script: `research/mine/exp13_router.py` (prueba de no mirar el futuro: 0 diferencias).
- **Resultado:** falla los cuatro criterios. Las operaciones que el modelo habría salteado rindieron **más** que las que habría tomado: $28,91 contra $18,65 por operación (p = 0,63). El Sharpe diario baja de 3,56 a 2,99 y el total cae 26 %. Pasa lo mismo en 2023-24, en 2025-26 y en el set de MNQ real. AUC dentro de cada módulo: 0,486 (0,50 = no ordena nada).
- **Controles:** regresión logística (AUC 0,493), duplicar el 20 % mejor (Sharpe 3,56 → 3,28), reentrenar año por año (peor en los cuatro años) y un control con las variables mezcladas (el modelo real no se distingue del azar).
- **Conclusión:** el contexto del día no dice cuál operación de un módulo va a ganar. Es la forma número 12 en que se prueba (ver [[Filtros y optimizaciones rechazadas]] y [[Machine learning]]) y la primera con volumen real y cuatro años de prueba congelada. Los módulos ya son condicionales: cada uno entra solo cuando aparece su setup. No se prueban otros umbrales ni modelos sobre estos datos.

## Experimento 14: abrir más cuentas con lo cobrado (caja de $1.000) ❌ no confirma
- **Idea:** partir de la plaza elegida en el experimento 12 (Lucid Flex 25K) y abrir plazas adicionales cuando la caja supera `K` dólares por plaza. 25 políticas, tres niveles de edge, dos períodos.
- **Resultado:** la elegida en 2020-22 (hasta 5 plazas, abrir con $500 por plaza) sube el neto mediano a 12 meses con edge −35 % de $4.750 a $14.902 en 2020-22 y de $3.796 a $6.800 en 2023-26, pero en 2023-26 se queda sin caja el 35,9 % de las veces (tope fijado: 25 %). Regla: **sin cambio**. Informe: `docs/experimentos/14_escalera_cuentas.md`.
- **Lo que deja la tabla (observación, no validado):** las políticas que abren la segunda plaza solo con ganancias (caja ≥ $3.000) tuvieron el mismo riesgo de quedarse sin caja que una sola plaza en los dos períodos. No fue la elegida por la regla, así que no cuenta como confirmada. Con edge cero todas las políticas pierden la caja.
- **Límite que sigue en pie:** varias cuentas sobre la misma estrategia ganan y pierden juntas. La escalera multiplica, no diversifica.

## Eval de la Lucid Flex 25K a 2 contratos (experimento 15, 12-dic)

- Adelanta el primer cobro (día mediano 33 en vez de 45; cobro en 44 días 54,0 / 48,4 % contra 45,9 / 44,7 % con −35 % de edge).
- Con una caja de $1.000 quema evals: 20,5 / 27,2 por año contra 12,7 / 16,0, y la caja no alcanza 22,0 / 36,8 % de las veces (tope 25 %).
- Lotes de winrate alto ×8 en la eval de 25K: igual o peor que 1 contrato en todo.
- Informe: `docs/experimentos/15_eval_flex25k.md`. ❌ Queda la eval a 1 contrato.

## Eval a 2 contratos solo mientras la caja aguanta (experimento 16, 12-dic)

- Regla: 2 contratos si la caja antes de pagar la eval está en $600 o más; si no, 1.
- Cobra antes (día mediano 37 / 38 contra 45 / 44) y cumple el tope de caja agotada (11,7 / 24,1 %).
- Con −35 % de edge el neto mediano de 2023-26 baja 20 % (3.036 contra 3.796). Tope pre-registrado: 10 %.
- Es un canje de plata por tiempo, no una mejora. Informe: `docs/experimentos/16_eval_segun_caja.md`. ❌

