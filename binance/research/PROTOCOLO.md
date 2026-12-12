# Protocolo pre-registrado: Binance USDⓈ-M con capital propio

Escrito el 2026-12-12 **antes** de correr ningún backtest sobre estos datos. Sigue el
protocolo de NQMaster (`.claude/skills/validacion/SKILL.md`): se elige en un período,
se comprueba en otro sin re-optimizar, y se cuenta cuántas configuraciones se miraron.

## Datos

- Fuente: archivo público `data.binance.vision` (oficial). Velas de 1 hora y funding de
  **todos** los perpetuos USDⓈ-M cotizados en USDT, incluidos los delistados (LUNA, FTT, etc.).
- Universo punto-en-el-tiempo: en cada rebalanceo entran los N perpetuos con mayor mediana
  de volumen diario en USDT de los 30 días previos, con al menos 60 días de historia.
  Se excluyen pares estables / fiat / índices (lista en `helix/research/universe.py`).
- Un símbolo que deja de cotizar se cierra al último precio disponible.

## Períodos

| Etiqueta | Fechas | Uso |
|---|---|---|
| IS | 2020-01-01 → 2023-12-31 | Único período donde se elige |
| OOS | 2024-01-01 → 2026-11-30 | Comprobación, sin tocar nada |

No hay control de régimen anterior a 2020: los perpetuos USDⓈ-M empiezan a fines de 2019.

## Ejecución y costos

- La señal usa solo datos hasta el cierre de la última vela de 1 h completa. La orden se
  llena a la apertura de la vela siguiente (a mercado). Máquina de estados paso a paso.
- Comisión taker 0,05 % por lado (VIP 0 sin descuento). Slippage por lado según el ranking
  de liquidez: 1 pb (top 2), 2 pb (top 10), 4 pb (top 30), 8 pb (resto).
- Funding real, cobrado o pagado en cada marca de funding sobre el nocional vigente.
- Estrés: comisión y slippage al doble. Robustez: ejecución demorada 1 hora y rebalanceo
  a otras horas del día (00, 04, 08, 12, 16, 20 UTC).
- Spot (solo para cash-and-carry): comisión 0,10 % por lado.

## Familias y grillas (todo lo que se va a mirar)

| Familia | Qué es | Grilla | Configs |
|---|---|---|---|
| A. Tendencia (TSMOM) | signo de retornos pasados, peso inverso a la volatilidad | ventanas {rápida 5/10/20, media 20/40/80, lenta 60/120/180, mezcla 10/30/90} × {largo/corto, solo largo} × N {10, 20, 40} | 24 |
| B. Sección cruzada | ranking por retorno pasado, neutral al mercado | k {1, 3, 7, 14, 30, 60} días × {momentum, reversión} × N {20, 40} | 24 |
| C1. Carry de funding (perps) | corto los de funding alto, largo los de funding bajo, neutral | promedio {3, 7, 14} días × N {20, 40} | 6 |
| C2. Cash-and-carry | spot largo + perp corto cuando el funding supera un umbral | umbral {0, 5, 10 % anual} × promedio {3, 7} días, sobre BTC y ETH | 6 |
| D. ML de sección cruzada | gradient boosting walk-forward (reentrena cada 30 días, purga = horizonte), predice el ranking del retorno siguiente | horizonte {1, 3} días × N {20, 40} | 4 |

Total: **64 configuraciones**. Todas rebalancean una vez al día a las 00:00 UTC, objetivo
de volatilidad 20 % anual por manga, apalancamiento bruto máximo 2×, peso máximo 25 % por activo.

## Regla de aceptación (fijada antes de mirar)

Por familia se elige **una** configuración en IS: la de mayor Sharpe neto entre las que
tienen vecinos de grilla con Sharpe medio ≥ 70 % del propio (plateau). Esa configuración entra solo si:

1. IS: Sharpe neto ≥ 1,0.
2. OOS: Sharpe neto ≥ 0,5 **y** retorno neto > 0.
3. OOS con costos al doble: retorno neto > 0.
4. OOS con ejecución demorada 1 h: Sharpe ≥ 70 % del Sharpe OOS base.
5. La mediana del Sharpe OOS de los vecinos de grilla es > 0 (no es un pico aislado).

El portafolio final combina las mangas aceptadas con riesgo parejo. Si ninguna pasa, el
sistema queda en modo papel y se informa tal cual.

## Qué se reporta

- Las 64 configuraciones con IS y OOS, no solo las ganadoras.
- Tasa base: cuántas pasan IS y cuántas de esas pasan OOS.
- Tres casos para cualquier cifra de cuenta: edge completo, −35 % y edge cero (solo costos).
- Control nulo para ML: mismas características con el objetivo mezclado por fecha.
