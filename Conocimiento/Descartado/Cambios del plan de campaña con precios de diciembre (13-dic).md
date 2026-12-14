# Cambios del plan de campaña con precios de diciembre (13-dic) ❌
Volver a [[00 - MAPA]]

Experimento 24. Regla escrita antes de calcular: `docs/PLAN_2026-12-13_exp24.md` (commit `50543a5`). Informe: `docs/experimentos/24_plan_diciembre.md`. Script: `research/mine/exp24_diciembre.py`. Revisión adversarial: `docs/experimentos/revisiones/exp24_2026-12-13/`.

- **Base de diciembre** (Lucid Flex 150K $379, consistencia 40 %, 3 días; MFFU $165): rinde menos que la de octubre y con edge completo M2 ya supera el 10 % en 2023-26. Sigue siendo el plan; cambian sus cifras de referencia.
- **5 MFFU con límite diario en vez de 3 sin él** ❌ (no se adopta): con el motor tal cual cumple la regla, pero falla con el corte del límite diario al tocar −$1.000 en la eval (como en tiempo real), es frágil a la semilla y sin el código CLUB, y una MFFU con DLL deja 12-28 % menos por cuenta en 2023-26. Pendiente de dos respuestas de MFFU: si el DLL rige en la eval y cómo se combinan los topes de 3 y 5.
- **Comprar la eval de Lucid tras el 4.º retiro** ❌: pierde en la historia contigua de 2023-26 con −35 %.

| Plan (bootstrap, mediana $/mes · M2; 2020-22 / 2023-26) | Edge completo | Edge −35 % | Edge cero |
|---|---|---|---|
| Octubre | 16.173 / 14.689 · 4,5 / 8,5 % | 8.824 / 8.418 · 22,3 / 22,6 % | −789 / −566 · 63,4 / 63,1 % |
| Diciembre | 15.268 / 13.710 · 5,8 / 11,3 % | 7.517 / 7.057 · 26,2 / 28,2 % | −3.297 / −3.105 · 72,5 / 71,5 % |
| 5 MFFU con DLL (motor tal cual) | 17.823 / 15.471 · 5,3 / 11,1 % | 8.673 / 7.615 · 25,5 / 28,2 % | −3.391 / −3.288 · 72,3 / 71,9 % |

- **Lectura:** con reglas de cuenta no se baja M2 por debajo de 10 % en 2023-26: las ventanas negativas siguen al resultado de 60 días de la estrategia. Es una simulación del plan, no promete ingresos.
