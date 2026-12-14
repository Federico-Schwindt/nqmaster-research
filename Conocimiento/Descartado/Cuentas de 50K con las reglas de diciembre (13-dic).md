# Cuentas de 50K con las reglas de diciembre (13-dic) ❌
Volver a [[00 - MAPA]]

Experimento 20. Regla escrita antes de calcular: `docs/PLAN_2026-12-12_exp20.md` (commit `37ca4c4`). Informe: `docs/experimentos/20_cuentas_50k.md`. Script: `research/mine/exp20_50k.py`.

- **Pregunta:** con una caja de $1.000, ¿alguna cuenta de 50K con las reglas y precios de diciembre cobra antes que la Lucid Flex 25K sin quemar la caja? Ver [[Evaluaciones prop firm]].
- **Cómo se midió:** 72 configuraciones de Lucid Flex 50K ($177), MFFU Rapid EOD 50K ($275, y $200 con límite diario) y FundedNext Flex 50K ($74,99); eval a 1, 2 y 3 contratos, fondeada a 1. Motor y caminos del experimento 18.
- **Resultado (cobro en 44 días · caja agotada · neto mediano a 12 meses; 2020-22 / 2023-26):**

| | Edge completo | Edge −35 % | Edge cero |
|---|---|---|---|
| Base: Lucid Flex 25K $97, eval 1 contrato | 66,9 / 60,2 % · 0,3 / 3,3 % · 8.395 / 6.929 | 42,3 / 42,3 % · 10,2 / 20,6 % · 4.336 / 3.288 | 14,9 / 19,5 % · 73,5 / 76,0 % · −970 / −970 |
| Lucid Flex 50K $177, eval 2 contratos (la que elige la regla) | 71,7 / 68,9 % · 1,9 / 9,7 % · 11.666 / 9.822 | 49,8 / 48,9 % · 17,3 / 33,3 % · 6.045 / 3.616 | 18,0 / 22,1 % · 84,5 / 86,6 % · −885 / −885 |
| FundedNext Flex 50K $74,99, eval 3 contratos (la mejor de 2020-22) | 81,5 / 76,0 % · 0,3 / 6,0 % · 12.243 / 10.765 | 50,3 / 56,9 % · 21,9 / 24,2 % · 5.876 / 4.910 | 19,4 / 22,2 % · 84,2 / 88,6 % · −980 / −980 |
| FundedNext Flex 50K $74,99, eval 2 contratos (pista, no adoptada) | 74,3 / 68,3 % · 0,2 / 2,1 % · 11.865 / 10.454 | 48,5 / 47,2 % · 8,0 / 15,8 % · 6.591 / 5.751 | 17,3 / 25,0 % · 69,4 / 70,2 % · −980 / −980 |

- **Veredicto:** ❌ sin cambio. La Lucid Flex 50K elegida se queda sin caja en 33,3 % de los caminos de 2023-26 con −35 % de edge (tope 25 %). Queda la Lucid Flex 25K.
- **Por qué falla la Lucid 50K:** el precio. Su equilibrio es $157 y cuesta $177. Con eval a 1 contrato cumple, pero cobra 27 %.
- **MFFU Rapid EOD 50K:** 16-17 % en 44 días a los precios de hoy.
- **Pista abierta (no adoptada): FundedNext Flex 50K a $74,99, eval a 2 contratos, corte 900.** Con −35 %: 48,5 / 47,2 %, caja agotada 8,0 / 15,8 %, neto 6.591 / 5.751. Se leyó después de ver los dos períodos y depende del precio de promoción (equilibrio $98; sin promoción $141,99). Las reglas se confirmaron el 13-dic en su centro de ayuda (`research/mine/propfirms_fundednext_2026-12-13.md`): robots permitidos, sin restricción de noticias, plano a las 16:10 ET; falta modelar un cargo de hasta 3,5 % al cobrar y el día sin operar para pedir el retiro (experimento 21). **Revisión del 13-dic:** el $74,99 también es de cupón, y contra la base con cupón ($67,90) la FundedNext 2c agota más la caja (8,0 / 15,8 % contra 4,0 / 7,1 %) y tiene más años en pérdida (9,8 / 18,4 % contra 7,6 / 13,2 %): solo gana en velocidad y neto mediano. El «sin cambio» se sostiene.
- **Sin probar:** MFFU Rapid 50K no EOD, Lucid Pro 50K, fondeada a 2 contratos.
