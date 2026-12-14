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

## Anexo F (2026-12-12, antes de calcular): NQMaster sobre `QQQUSDT`

Binance lista desde el 2026-04-06 un perpetuo sobre el ETF del Nasdaq-100 (`QQQUSDT`, 24/7,
tick 0,01, mínimo 5 USDT). Pregunta: ¿los módulos de NQMaster dejan dinero operados ahí con
capital propio? El movimiento del subyacente es el mismo; lo que cambia es el costo.

- Trades: `research_set("ultra_d4_mnq")` (set de paridad sobre MNQ real, 2024-01 → 2026-09),
  sin tocar reglas ni parámetros.
- Retorno bruto por trade en % del nocional: `(u + 2,90) / (2 × precio de entrada)`
  (`u` trae descontados $1,90 de comisión y 1 tick por lado).
- Escenarios de costo ida y vuelta, en % del nocional:
  MNQ (referencia, $2,90); Binance **T05** = taker 0,05 % × 2 + 0,5 pb × 2 = 0,11 %;
  **T04** = taker 0,04 % × 2 + 0,5 pb × 2 = 0,09 % (promoción citada por terceros, sin confirmar);
  **M0T4** = entrada maker 0 % + salida taker 0,04 % + 0,5 pb = 0,045 % (mejor caso teórico).
- Aceptación (la de NQMaster): PF neto ≥ 1,2 y ≥ 1,1 con costos × 1,5.
- Seguimiento: en 2026-04-06 → 2026-09-25 cada trade se re-precia con las velas de 1 minuto
  de `QQQUSDT` en los mismos minutos y se compara con MNQ (correlación, pendiente, suma).

## Anexo G (2026-12-12, antes de calcular): stop de catástrofe por posición

**Motivo.** El peor día de la manga aceptada (`B|k14|mom|N20`, 2026-11-13, −7,4 %) salió de un
corto de 2 % del capital en `AKEUSDT`, que subió 350 % en el día con volumen real. La pérdida
de un corto no tiene techo y un tope de peso no la acota. La idea nace de mirar el OOS: por eso
el parámetro se elige solo en IS y se declara que la comprobación OOS no es limpia.

- **Regla.** Por posición, precio de referencia = precio del último rebalanceo (00:00 UTC).
  Si el movimiento en contra llega a `X` (corto: máximo ≥ ref × (1 + X); largo: mínimo ≤
  ref × (1 − X)) se cierra la posición entera y no se reabre hasta el rebalanceo siguiente.
- **Ejecución en el backtest.** Al cierre de la primera vela de 1 h que tocó el nivel (no al
  nivel), con comisión taker y 4 × el slippage de su escalón de liquidez.
- **Grilla.** `X` ∈ {0,30; 0,50; 1,00}. Solo sobre la manga aceptada, banda 0, mismos costos.
- **Elección.** El `X` de mayor Sharpe IS.
- **Aceptación.** (1) Sharpe IS ≥ base − 0,05; (2) Sharpe OOS ≥ base − 0,05; (3) el peor día
  OOS mejora. Con las tres, el stop pasa a ser el valor por defecto en vivo. Si falla alguna,
  queda apagado por defecto, disponible como ajuste, y se informa cuánto cuesta la protección.
- **Se reportan los tres `X`** con IS y OOS, cantidad de stops y el peor día de cada uno.

## Anexo H (2026-12-12, antes de calcular): NQMaster por módulo sobre el perpetuo del Nasdaq

**Motivo.** Federico pide operar solo Nasdaq, sobre la base de NQMaster, y con winrate alto.
El anexo F midió el conjunto entero y no pasa: el costo de Binance supera al edge bruto medio.
Queda una pregunta que el anexo F no responde: si existe un subconjunto de módulos cuyo edge
por trade alcance para pagar ese costo, elegido sin mirar 2024-26.

- **Trades.** El set de seis años de NQMaster (`ultra_d4`, NQ real de Databento, 2020-10-15 →
  2026-10-08, con su filtro de conflictos y sus pesos `w`). Bruto por trade como fracción del
  nocional = (`u` + 2,90) / (2 × precio de entrada), igual que en el anexo F.
- **Períodos.** IS = trades hasta 2023-12-31. OOS = trades desde 2024-01-01.
- **Costos ida y vuelta** (los del anexo F): T05 = 0,11 % (taker 0,05 % + 0,5 pb por lado),
  T04 = 0,09 %, M0T4 = 0,045 % (una punta maker sin costo, otra taker 0,04 %).
- **Elección por módulo, solo en IS y a costo T05:** al menos 60 trades, PF neto ≥ 1,30 y PF
  neto ≥ 1,10 con el costo × 1,5.
- **Aceptación del conjunto elegido, en OOS y a costo T05:** al menos 100 trades, PF neto ≥
  1,20, PF neto ≥ 1,10 con el costo × 1,5, y cada año calendario del OOS (2024, 2025, 2026)
  con resultado neto positivo. Si ningún módulo pasa la elección en IS, el veredicto es "no
  pasa" sin mirar el OOS.
- **Secundario, no cuenta como validación:** la misma regla a costo T04 y M0T4. M0T4 supone
  que la orden límite se ejecuta siempre, cosa que un backtest no puede modelar.
- **Se reporta** por módulo (IS y OOS): trades, bruto medio, PF y winrate neto a cada costo.
  Del conjunto elegido: trades por año, winrate neto, retorno anual sobre el nocional base,
  caída máxima sobre el nocional base, peso máximo simultáneo y los tres casos (edge completo,
  bruto × 0,65, edge cero = solo costos). El winrate se informa; no es criterio: un winrate
  alto con PF menor a 1 pierde plata.
- **Referencia:** los mismos trades a costo de MNQ ($2,90 ida y vuelta), en IS y OOS.

**Lo que esta comprobación no puede dar.** (1) QQQUSDT existe desde 2026-04-06: antes de esa
fecha el resultado es "si hubiera existido un perpetuo con este costo que siguiera a NQ". El
seguimiento real se midió en el anexo F sobre 592 trades. (2) No se modelan el funding ni los
horarios del perpetuo TradFi; los módulos nocturnos cruzan horas de funding. (3) Los módulos
de NQMaster se diseñaron conociendo 2020-26, así que el OOS no es limpio para los módulos;
lo que se elige acá sin mirar el OOS es solo qué módulos pagan el costo. (4) La tabla por
módulo de 2024-26 sobre MNQ ya existía (anexo F); los umbrales de este anexo son los de
aceptación de NQMaster (1,2 y 1,1) más una barra más alta para la elección en IS.

## Anexo I (2026-12-13, antes de calcular): script "ZigZag PA Strategy V4.1" de TradingView sobre `SOLUSDT`

**Motivo.** Federico trae un script público de TradingView (`[STRATEGY][RS]ZigZag PA Strategy
V4.1`) que en Solana mostró muy buen rendimiento, pregunta si hay algo mal y, si funciona, si
sirve para un bot. Ninguna cifra de este anexo se miró antes de escribirlo.

**Hipótesis escrita leyendo el código, antes de calcular.** El script no tiene `//@version` y
declara variables que se leen a sí mismas (`_direction = ... nz(_direction[1])`), cosa que solo
compila en Pine v1/v2. En esas versiones `security()` devuelve en las velas históricas el valor
final de la vela de 1 h desde el primer minuto de esa hora. El script muestrea esa señal justo
en el primer minuto de cada hora (`change(time(tf)) != 0`). Entonces, en el histórico, sabe al
abrir la hora de qué color va a cerrar (el pivote del zigzag solo existe si la vela cambia de
color) y dónde quedan su máximo y su mínimo, que son los puntos `d` de los patrones y la base
del objetivo y del stop. En tiempo real ese dato no existe: la señal se repinta.

**Réplica.** Máquina de estados vela por vela sobre velas de 1, 5 y 15 minutos de `SOLUSDT`
(perpetuo USDⓈ-M, archivo público `data.binance.vision`), horas en UTC.

- Velas de 1 h armadas desde las de la temporalidad del gráfico. Zigzag de Pine replicado tal
  cual (una vela con cierre igual a la apertura cuenta como alcista y bajista; pivote =
  máximo o mínimo de las dos últimas velas de 1 h).
- Tres variantes de la señal:
  - `TV`: el pivote de la hora H se ve desde la primera vela del gráfico de la hora H (lo que
    hace TradingView en el histórico con este script). **Diagnóstico, no candidata.**
  - `REAL`: el pivote de la hora H se ve desde la primera vela de la hora H+1 (lo más temprano
    que se puede saber en vivo; igual a `lookahead_off`).
  - `CHART`: `useAltTF = false`, zigzag sobre la propia vela del gráfico (sin `security`).
- Patrones, ventana de entrada y salidas copiados del script con sus valores por defecto
  (entrada si el cierre está dentro del 0,236 del último tramo, objetivo 0,618, stop −0,236,
  meta 2 apagada), incluido el error de `isBat` (`xad <= 0.618 and xad <= 1.000`). Una razón
  con divisor cero da falso.
- Órdenes: la condición se evalúa al cierre de cada vela y se llena a mercado en la apertura
  de la siguiente (como el backtester de TradingView). `pyramiding = 0`; una entrada en
  sentido contrario da vuelta la posición.
- Tamaño: nocional fijo igual al capital en cada operación, sin interés compuesto. (El script
  opera 10.000 SOL fijos con $100.000 de capital: con SOL entre 3 y 250 dólares eso es un
  apalancamiento de 0,3× a 25× que cambia con el precio.)
- Costos: comisión taker 0,05 % + slippage 2 pb por lado (escalón top 10 del protocolo) y
  funding real sobre la posición abierta en cada marca. Estrés: comisión y slippage × 2.
  Demora: ejecución una vela del gráfico más tarde.

**Períodos.** IS 2020-09-14 → 2023-12-31, OOS 2024-01-01 → 2026-11-30. Lo posterior no se usa.

**Candidatas.** `REAL` y `CHART` × gráfico {1m, 5m, 15m} = 6 configuraciones, sin elegir
parámetros (los del script).

**Aceptación** (una candidata pasa a papel en HELIX solo si cumple todo):
1. IS: Sharpe neto ≥ 1,0.
2. OOS: Sharpe neto ≥ 0,5 y retorno neto > 0.
3. OOS con costos × 2: retorno neto > 0.
4. OOS con la ejecución demorada una vela: Sharpe ≥ 70 % del Sharpe OOS base.
5. La misma variante tiene retorno neto OOS > 0 en al menos 2 de las 3 temporalidades.

**Controles.** (R1) Sin futuro: las señales de `REAL` y `CHART` calculadas con los datos
cortados en 5 fechas al azar tienen que coincidir con las de la serie completa antes del
corte. El mismo control sobre `TV` tiene que fallar (si no falla, la hipótesis está mal y se
dice). (R2) En `TV` se mide qué fracción de las operaciones va en el sentido del color con que
cierra la hora de la señal; en `REAL`, la misma medida contra la hora siguiente.

**Se reporta** por variante, temporalidad y período: operaciones, operaciones por día, winrate,
bruto y neto medio por operación en pb, PF, Sharpe diario anualizado, retorno anual y caída
máxima sobre el nocional, y el resultado por año. `TV` se reporta con y sin costos. Cualquier
cifra de cuenta va con los tres casos (edge completo, bruto × 0,65 y edge cero).

**Lo que esta prueba no puede dar.** Alta frecuencia en sentido estricto (libro de órdenes,
colas, latencia de microsegundos) no se puede probar con velas de 1 minuto y no es lo que hace
este script, que opera pivotes de 1 h. Las salidas a mercado en la apertura siguiente copian a
TradingView; un bot real podría usar órdenes límite en los niveles, cosa que con velas no se
modela sin suponer que siempre se llenan.
