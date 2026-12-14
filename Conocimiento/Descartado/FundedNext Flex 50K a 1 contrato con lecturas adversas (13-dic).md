# FundedNext Flex 50K a 1 contrato con lecturas adversas (13-dic) ❌
Volver a [[00 - MAPA]]

Experimento 21. Regla escrita antes de calcular: `docs/PLAN_2026-12-13_exp21.md` (commit `875d905`). Informe: `docs/experimentos/21_fundednext_flex_1c.md`. Script: `research/mine/exp21_fnflex_adverse.py`.

- **Pregunta:** la FundedNext Flex 50K con eval a 1 contrato (la pista que dejó [[Descartado/Cuentas de 50K con las reglas de diciembre (13-dic)]]), ¿sigue siendo más robusta que la Lucid Flex 25K si se le suman las tres reglas que aparecieron en su centro de ayuda? Ver [[Evaluaciones prop firm]].
- **Lectura que decide (A4):** precio de lista $141,99 en todas las compras + cargo de 3,5 % sobre cada cobro + un día sin operar para pedir cada retiro.
- **Resultado (caja agotada · neto mediano a 12 meses; 2020-22 / 2023-26):**

| | Edge completo | Edge −35 % | Edge cero |
|---|---|---|---|
| Base: Lucid Flex 25K $97, eval 1 contrato | 0,3 / 3,3 % · 8.395 / 6.929 | 10,2 / 20,6 % · 4.336 / 3.288 | 73,5 / 76,0 % · −970 / −970 |
| FundedNext Flex 50K, eval 1 contrato, A4 | 0,1 / 1,0 % · 8.902 / 7.969 | 5,7 / 10,8 % · 5.578 / 4.710 | 68,7 / 73,5 % · −994 / −994 |
| FundedNext Flex 50K, eval 1 contrato, precio de promoción | 0,0 / 0,0 % · 9.961 / 9.136 | 0,3 / 1,0 % · 6.192 / 5.725 | 38,4 / 42,3 % · −438 / −378 |

- **Veredicto:** ❌ pista que no se sostiene. Con A4 falla la condición de edge cero: pierde $994 contra $970 de la base, porque con $1.000 entran 7 evals de $141,99 y 10 de $97. Gana en todo lo demás, pero la regla se escribió antes y se respeta.
- **Con el cupón FNFLEX ($74,99) cumple todo.** No es un resultado nuevo (es la lectura del experimento 20) y el cupón no tiene fecha de fin. Cobra más tarde que la base: 31,6 / 32,6 % en 44 días con −35 % contra 42,3 / 42,3 %.
- **Reglas de la firma contra la estrategia:** sin salidas después de las 16:10 ET; 3,4 % de la ganancia de las ganadoras viene de operaciones de hasta 2 barras (la regla de micro-scalping actúa arriba de 40 %).
- **Sin modelar:** la regla de "account rolling" (sin umbral publicado; la candidata compra 6,7 / 8,6 evals por año con −35 %), la base del cargo de 3,5 % y la demora del cobro.
