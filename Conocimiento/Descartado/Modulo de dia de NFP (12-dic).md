# Módulo de día de NFP (12-dic) ❌
Volver a [[00 - MAPA]]

Experimento 17. Regla escrita antes de calcular: `docs/PLAN_2026-12-12_exp17_nfp.md` (commit `452fab4`). Informe: `docs/experimentos/17_nfp.md`. Script: `research/mine/exp17_nfp.py`.

- **Idea:** `NQMaster.cs` tiene un solo módulo de evento (CPI09). La exploración `macro.py` tenía 144 celdas de "fade" del movimiento de las 08:30 en días de NFP, archivadas por pocas muestras y nunca probadas sobre 2010-19.
- **Cómo se eligió:** una sola celda, el centro del 10 % mejor de IS (2020-23), sin mirar C24 ni REAL: fade del movimiento 08:30 → 08:35 si pasa de 0,1 ATR, entrada a las 08:35, stop 0,3 ATR, objetivo 2R, salida a las 11:00.
- **Calendario:** fechas oficiales del BLS (202 fechas, 2010-2026). El pico de las 08:30 aparece en el 99 % de ellas. La lista vieja de `news.py` tiene 7 fechas falsas y 6 faltantes en 2020-26.
- **Resultado (1 MNQ, $1,90 + 1 tick por lado):**

| Período | n | Ganadoras | PF | Neto USD |
|---|---|---|---|---|
| IS, CFD 2020-23 (elige) | 29 | 51,7 % | 2,62 | +2.394 |
| C24, CFD 2024-26 | 26 | 38,5 % | 1,14 | +410 |
| REAL, MNQ 2024-26 | 25 | 36,0 % | 1,04 | +126 |
| NQ real 2010-14 | 40 | 42,5 % | 1,14 | +59 |
| NQ real 2015-19 | 42 | 38,1 % | 0,93 | −80 |

- **Veredicto:** falla C24 y REAL (PF 1,14 y 1,04; pedía 1,2) y falla 2015-19 con las dos lecturas de costo. ❌ No se toca `NQMaster.cs`.
- **Por qué no insistir:** el resultado es 2021-23 solamente (+2.566 USD en 26 operaciones; 2010-19 neto −21 en 82). Sin sus tres mejores días C24 queda en PF 0,50 y REAL en 0,42. Mover la entrada entre 08:33 y 08:45 da PF de 0,38 a 1,48 sin patrón. La misma celda en días sin NFP da PF 1,4 en C24 y REAL: no es un efecto de NFP.
- **Sin probar:** la familia de las 09:00 (fade 08:30 → 09:00, salida 09:29). Se ve bien solo en C24 y REAL, que ya se miraron; una regla que elija en IS no la elige. Probarla en 2010-19 necesita su propio pre-registro.
