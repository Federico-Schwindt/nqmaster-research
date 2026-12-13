# Relevamiento de métodos de traders con evidencia pública (ronda 10, 2026-12-13)

Informe de un agente de solo lectura, sin revisión. Pedido de Federico: buscar el método de Fede Esses y los de los traders más rentables, y cruzarlos con lo probado. Las URL son las que citó el agente; no se volvieron a verificar una por una.

## Fede Esses

- **Quién es:** Federico Esses, de Mendoza (Argentina).
  - Canal de YouTube "Fede Esses", con un curso gratis de unos 50 videos ("Esses Bootcamp"), y comunidad paga "Esses Club" en Whop.
  - Es afiliado (código ESSES) de Apex, Alpha Futures, Lucid y el copiador TradeSyncer.
- **Método:** ICT intradía sobre futuros del Nasdaq, en la sesión de Nueva York, unas 2 horas por día.
  - El núcleo es el IFVG: un FVG que el precio cierra por el otro lado y que cambia de rol.
  - Lo combina con barrido de liquidez, quiebre de estructura, sesgo diario, SMT, CISD y el indicador "ICT Killzones & Pivots".
  - No publica reglas cerradas de stop, objetivo ni horario.
- **Evidencia:** ninguna auditada.
  - Las cifras son de él: "+100k en un mes" y 47 cuentas copiadas. Copiar el mismo trade en 47 cuentas no prueba ventaja.
  - En las reseñas, un alumno reporta 20-25 % de acierto en dos meses.
- **Cruce con el repo: ya probado.** El IFVG es el origen del proyecto:
  - `docs/historia/ifvg-sniper-nt8-project.md:24-25`: 8.225 variantes; el IFVG estilo TradingView da 81,5 % de acierto en el gráfico y 42 % con PF 0,71 con fills reales.
  - Descarte: `Conocimiento/Descartado/IFVG y SMC.md`.
  - Sobrevivió el módulo ICT (barrido + CISD entre 9:30 y 10:30 a favor de la tendencia), con PF 1,23 en NinjaTrader real.
- Fuentes: https://www.youtube.com/@fedeesses · https://www.marketframework.com/traders/fede-esses · https://whop.com/curso-trading-de-0-a-100-completo/reviews/5/p/1/

## Métodos con evidencia pública y su estado en el repo

| Método | Evidencia | Estado |
|---|---|---|
| ORB de 5 minutos en QQQ (Zarattini y Aziz 2023, SSRN 4416622) | 2016-23 sin slippage. La réplica independiente en NQ 2015-26 da +0,13 R bruto y ≈ 0 neto | Probado en esencia (OPEN_DRIVE, ORB de 5 minutos de Gerard García). La regla exacta (10 R o cierre) no se corrió → **C1 del experimento 25** |
| "Stocks in play" (Zarattini, Barbon y Aziz 2024) | ORB sobre acciones elegidas por volumen relativo | No aplica a un índice. El volumen relativo en NQ ya se probó (RVOL_DRIVE) |
| "Noise area" en SPY (Zarattini, Aziz y Barbon 2024) | 2007-24, Sharpe 1,33 (working paper) | Probado: real en NQ, pero duplica VOLB (correlación 0,55) |
| Tendencia por VWAP (Zarattini y Aziz 2023) | QQQ 2018-23; las réplicas dan mucho menos | Probado en variantes (EMA9/VWAP, bandas de VWAP: 0 aceptados) |
| Momentum de la última media hora (Gao et al. 2018; Baltussen et al. 2021) | SPY 1993-2013; más de 60 futuros 1974-2020 | Probado: desde 2024 revierte. Hay variantes en el sistema (LATEFH, LATE15) |
| Drift nocturno (Boyarchenko et al. 2023) | Se concentra entre las 2 y las 3 AM ET; los autores dicen que desde 2021 es ≈ 0 | La versión incondicional está probada. **La versión después de un día bajista no** → **C3** |
| Calendario (pre-FOMC, cambio de mes, OPEX, día de la semana) | Varios papers, debilitados | Probados, nada robusto |
| Clásicos (Williams, Crabel, Raschke, Connors, Steidlmayer, Taylor) | — | 3.105 celdas, 0 aceptados. El volatility breakout de Williams ya es VOLB |
| Ciclo FOMC, semanas pares (Cieslak, Morse y Vissing-Jorgensen, JF 2019) | 1994-2016: todo el premio de las acciones en las semanas 0, 2, 4 y 6 | **No probado** → **C2** |
| Última media hora condicionada al gamma de los dealers (Baltussen 2021) | La evidencia más fuerte | No probado: necesita datos pagos de GEX. No se prueba |

**Ranking del agente entre lo no probado:**
1. Gamma de los dealers: necesita datos pagos.
2. Semanas pares del ciclo FOMC: sin parámetros, barata.
3. ORB de Zarattini exacto: es un control.
4. Drift nocturno después de una caída: los autores dicen que murió en 2021.

**Ya cubierto por módulos existentes:** noise area ≈ VOLB; Gao / Baltussen ≈ LATEFH / LATE15; ORB de Zarattini ≈ OPEN_DRIVE / ORB60 / MOM1030; Williams = VOLB; IFVG / ICT = módulo ICT.
