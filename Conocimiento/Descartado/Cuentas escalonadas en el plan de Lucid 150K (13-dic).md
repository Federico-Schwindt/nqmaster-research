# Cuentas escalonadas en el plan de Lucid 150K (13-dic) ❌
Volver a [[00 - MAPA]]

Experimento 22. Regla escrita antes de calcular: `docs/PLAN_2026-12-13_exp22.md` (commit `1b59a64`). Informe: `docs/experimentos/22_cuentas_escalonadas.md`. Script: `research/mine/exp22_tramos.py`.

- **Pregunta:** en el plan de campaña (5 Lucid Flex 150K + 3 MFFU Rapid EOD 50K), ¿darle a cada Lucid fondeada un tamaño distinto (2-3-3-3-4 o 2-2-3-4-4) o un umbral de retiro distinto (4.600 a 8.000) separa las compras de evals y baja M2 (ventanas de 60 días con caja negativa)? Sigue a [[Descartado/Campaña y cuenta, programa 5A-5F (27-oct a 4-nov)]], donde escalonar las fechas de compra ya no servía (diag 06).
- **Resultado:** T1 elige 2-2-3-4-4. Los pares de Lucid que compran el mismo día bajan de 95,6 a 88,4 % y el M2 bootstrap mejora 1,3 / 1,2 puntos, pero en la historia contigua de 2023-26 casi no cambia (22,4 → 21,9 % con el edge completo, 27,5 → 27,8 % con −35 %).
- **Tres casos de la base (bootstrap, mediana $/mes · M2; 2020-22 / 2023-26):**

| | Edge completo | Edge −35 % | Edge cero |
|---|---|---|---|
| Base (3 contratos, retiro 6.000) | 16.173 / 14.689 · 4,5 / 8,5 % | 8.824 / 8.418 · 22,3 / 22,6 % | −789 / −566 · 63,4 / 63,1 % |
| Elegida 2-2-3-4-4 | 15.727 / 14.182 · 3,5 / 7,2 % | 8.568 / 8.042 · 18,3 / 21,4 % | −735 / −839 · 63,7 / 66,2 % |

- **Veredicto:** ❌ sin cambio. Falla la historia contigua (se pedían 3 puntos), el edge cero en 2023-26, el orden inverso de las cuentas y las reglas de diciembre con −35 %.
- **Lectura (no medida aparte):** las rachas negativas vienen de semanas malas para todas las cuentas a la vez; repartir el tamaño no las separa. Es una simulación del plan, no promete ingresos.
