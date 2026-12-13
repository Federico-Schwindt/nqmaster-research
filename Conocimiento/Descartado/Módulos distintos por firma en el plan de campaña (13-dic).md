# Módulos distintos por firma en el plan de campaña (13-dic) ❌
Volver a [[00 - MAPA]]

Experimento 23. Regla escrita antes de calcular: `docs/PLAN_2026-12-13_exp23.md` (commits `66734f3` y `af3164e`). Informe: `docs/experimentos/23_modulos_por_firma.md`. Scripts: `research/mine/exp23_paths.py` y `research/mine/exp23_firmas.py`.

- **Pregunta:** en el plan de campaña (5 Lucid Flex 150K + 3 MFFU Rapid EOD 50K), ¿que las Lucid y las MFFU operen módulos distintos, a 1×, separa sus rachas y baja M2? Es lo que el diagnóstico 11 dejó sin probar. Sigue a [[Descartado/Cuentas escalonadas en el plan de Lucid 150K (13-dic)]].
- **Conjuntos:** U = los 23 módulos; C = CAM3, ICT, LON, ON07, ORFAIL, RV11 y SO04 (lo que UltraQ no opera); Q = U menos C.
- **Resultado:** T1 elige A1 (Lucid U, MFFU Q). En T2 la correlación Lucid–MFFU baja de 0,57 a 0,52 y el M2 contiguo casi no cambia (+0,4 puntos con edge completo, −0,7 con −35 %; se pedían 3). En A2 (Lucid Q, MFFU C) y A3 (Lucid U, MFFU C) las MFFU casi no producen con C: la mediana con −35 % cae a 71-76 % de la base y la correlación «cero» sale de una minoría de caminos.
- **Tres casos (bootstrap, mediana $/mes · M2; 2020-22 / 2023-26):**

| | Edge completo | Edge −35 % | Edge cero |
|---|---|---|---|
| Base (todos los módulos en todas las cuentas) | 16.173 / 14.689 · 4,5 / 8,5 % | 8.824 / 8.418 · 22,3 / 22,6 % | −789 / −566 · 63,4 / 63,1 % |
| Elegido A1 (MFFU sin C) | 15.697 / 14.073 · 4,7 / 9,0 % | 8.582 / 8.247 · 22,3 / 22,6 % | −739 / −566 · 63,6 / 63,0 % |
| A2 (Lucid Q, MFFU C), solo T1 | 11.106 · 6,6 % | 6.259 · 25,9 % | −731 · 67,3 % |

- **Veredicto:** ❌ sin cambio. Fallan la historia contigua, la mejora bootstrap, el mecanismo (correlación), las reglas de diciembre y +4 ticks.
- **Lectura:** cambiar qué opera MFFU con estos conjuntos no baja las rachas. No se midió con dos conjuntos de edge parecido: con los módulos de hoy no lo hay. La revisión adversarial recalculó todo con diferencia 0 y probó Q recalculado por NinjaTrader y el reparto inverso: el veredicto no cambia. Es una simulación del plan, no promete ingresos.
