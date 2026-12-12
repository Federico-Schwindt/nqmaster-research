# Cuenta propia de $1.000 sola (12-dic) ❌
Volver a [[00 - MAPA]]

Experimento 19. Regla escrita antes de calcular: `docs/PLAN_2026-12-12_exp19_capital_propio.md` (commit `67e6655`). Informe: `docs/experimentos/19_capital_propio.md`. Script: `research/mine/exp19_own_capital.py`.

- **Pregunta:** con $1.000, ¿conviene una cuenta propia de futuros en vez de pagar evals? Ver [[Evaluaciones prop firm]].
- **Cómo se midió:** 1 MNQ por entrada de cada módulo (hasta 7 abiertos a la vez), margen intradía $100 por contrato, parada por margen minuto a minuto, datos $12 por mes, retiro de $500 cada vez que la cuenta pasa de base + 500. Contra la plaza prop del experimento 12, sobre los mismos caminos.
- **Resultado (2020-22 / 2023-26):**

| | Edge completo | Edge −35 % | Edge cero |
|---|---|---|---|
| Se queda sin plata en 12 meses, cuenta propia sola | 47,3 / 63,5 % | 71,8 / 78,2 % | 98,4 / 98,1 % |
| Se queda sin plata en 12 meses, plaza prop | 0,4 / 2,2 % | 6,8 / 15,7 % | 63,2 / 72,1 % |
| Neto mediano a 12 meses, cuenta propia sola | 8.808 / −239 | −452 / −472 | −669 / −678 |
| Neto mediano a 12 meses, plaza prop | 8.767 / 7.149 | 4.750 / 3.796 | −979 / −979 |

- **Veredicto:** ❌ la cuenta propia sola no cumple los topes de ruina en ningún período. La eval arriesga $97 por intento y la cuenta propia los $1.000 enteros.
- **Lo único que hace mejor:** cobra antes (primer retiro de $500 al día 4 mediano; 54,3 / 56,8 % en 44 días contra 45,9 / 44,7 %), con los $1.000 expuestos.
- **El problema es el capital, no el margen:** sin ninguna regla de margen igual quiebra 62,0 / 70,2 % con −35 %. Recién con $5.000 cumple los topes (ruina 2,5 / 10,4 %).
- **Híbrido condicional (no adoptado):** empezar con la plaza prop y abrir la cuenta propia con $1.000 de cobros cuando el bolsillo llega a $2.000. Neto mediano con −35 % 8.803 / 5.092 contra 4.750 / 3.796, misma ruina. Es más exposición al mismo edge: con edge cero es peor, y no se sostiene con un umbral estricto de margen ni con costos de retiro y depósito. Pide además un tamaño plano que `NQMaster.cs` no tiene fuera del modo prop.
- **Sin probar:** el híbrido contra una segunda plaza prop con el mismo disparador, y sobre la plaza del experimento 18.
