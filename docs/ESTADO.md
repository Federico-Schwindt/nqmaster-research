# Estado de NQMaster (actualizado el 2026-12-13)

Leer esto primero. Detalle por tema en `docs/guia/INDICE.md`, historia de decisiones en `docs/historia/`.

## Qué es hoy

- Una sola estrategia de NinjaTrader 8 (`NQMaster.cs`, ~3.450 líneas) que opera NQ/MNQ en 1 minuto, con una serie interna de 5 minutos.
- Corre unos 20 módulos en paralelo: ORB60/90, MOM11, MOM1030, CRT11, ICT, VOLB, LON, módulos nocturnos (NF05, LF06, LF0430, ON07, REV06), CPI09 y cuatro módulos de seis años.
- Solo NQ. GoldMaster está en `archive/legacy/` y no se usa.
- Tiene panel en español, motor de ciclo de cuenta (`PropCycle`), guarda entre cuentas, monitor de ventaja y capas de seguridad operativa.
- Los módulos y el motor de cuentas están descritos en `docs/guia/modulos.md` y `docs/guia/reglas-prop.md`.
- Servidor MCP `ntmcp/` (13-dic): Claude lee cuentas y telemetría y puede operar por la ATI de NT8 con vista previa, confirmación y topes (por defecto solo cuentas `Sim*`). Nunca opera NQ/MNQ donde corre NQMaster. Falta la primera prueba en Sim en la PC. Guía: `docs/guia/mcp-ninjatrader.md`.

## Perfil activo

- Perfil **Ultra** (el default), con `SixYearModules` en true: SO04, RV11, ORFAIL y CAM3. Es el conjunto que la investigación llama `ultra_d4`.
- CPI09 y los multiplicadores x4 de MOM1030 y CPI09 están activos.
- Alternativas: UltraQ (Ultra sin los módulos de menor calidad, más winrate y menos ingreso), WR70Plus, Durable (6 módulos, defensivo) y Custom.
- Defensa ante alarma de edge: `DisableModules = MOM1030,MOM13,REV06`.
- Sin multiplicador de order flow ni re-entrada de VOLB: ambos están apagados y falló su validación.

## Firmas y presets en uso

| Plan | Preset | Notas |
|---|---|---|
| Primera cuenta con caja de $1.000 | `Lucid25K` | Lucid Flex 25K sin límite diario, 1 contrato en eval y en fondeada (experimento 18; las de 50K no la reemplazan, experimento 20) |
| 5 cuentas Lucid Flex 150K | `Lucid150K` | Eval 6 contratos, fondeada 3. Tope de 5 fondeadas por hogar |
| 3 cuentas MFFU Rapid EOD 50K | `Mffu50K` | Eval y fondeada a 1 contrato. Apagón de noticias en fondeada |
| Alternativa de 50K rápida | `LucidPro50K` | Eval 4 contratos, no está en el plan base |

- Misma firma, mismo perfil, misma PC. Lucid y MFFU prohíben posiciones opuestas entre cuentas propias.
- **Consistencia de las Lucid Flex (12-dic):** Lucid las vende con 40 % por defecto y 50 % como adicional pago. `Lucid25K` trae 40 %; `Lucid50K` y `Lucid150K` traen 50 %. La cuenta comprada se declara en *Lucid Flex: consistencia de la cuenta comprada* (`LucidConsistencyPct`, 40 o 50): el preset usa ese valor y mueve el corte de la eval (0,9 × consistencia × objetivo). Cargar `ConsistencyPct` a mano con un preset puesto no queda, el preset lo pisa al habilitar. Las cifras por cuenta del runbook son con 50 %; el plan completo con 40 % y los precios de diciembre está medido en el experimento 24.
- Reglas exactas en `.claude/skills/prop-rules/SKILL.md`. Operación diaria en `RUNBOOK_OPERACION.md`.
- Apex y Topstep quedaron fuera por prohibir automatización o exigir su plataforma.

## Métricas honestas

Son las del nivel de planificación (perturbaciones de ±20% en todos los parámetros), no las del mejor backtest.

| Métrica | Valor |
|---|---|
| Sharpe | ~2,5 (el backtest puntual da 3,6) |
| Profit factor | ~1,3 (el backtest da 1,5) |
| Drawdown máximo | ~$5.600 por contrato base |
| Win rate | ~65% |
| Ingreso por contrato base | mediana ~$29k al año con edge completo, ~$19k con 35% menos |

- El edge es de régimen posterior a 2020. Antes de 2020, con costos normalizados, es débil o nulo.
- Con edge cero, el sistema pierde unos $130 al mes por cuenta en fees.
- Cotizar siempre tres casos: edge completo, −35% y edge cero.

## Cinco problemas abiertos

1. **Paridad NT cerrada (27-oct, v4.3):** `parity_check.py --set ultra_d4_mnq` sobre el export Off 2024 → hoy con el parche de paridad: **G1 98,5 %, G2 −1,6 %, G3 0,981, PASA**, 13 módulos en 100 %, el más bajo CAM3 91,7 % (VOLB 94,5 %). Causas (S2, `docs/experimentos/01_paridad.md`): artefactos de la investigación (tendencia apagada 20 sesiones tras una sesión sin RTH, medias ruedas), set construido sobre NQ cuando NT opera MNQ, y 4 bugs de port (ORFAIL/CAM3 sin reintento al diferir, ICT diferido, MSEQS atado al fill de ORB60). Sobre el set de campaña en NQ (`ultra_d4`) da 94,1 % y G3 0,970 (fallan ICT 89,5, MSEQS 81,5 y RV11 67,7 por instrumento). Queda abierto: VOLB 94,5 % y CAM3 91,7 % bajo el 95 % del programa (bordes de umbral y `conflict_filter`). **Revisión adversarial (27-oct, `docs/experimentos/01_paridad.md`): aprobado con reservas** — H4 falla sobre el set preregistrado en NQ (ICT 89,5, MSEQS 81,5, RV11 67,7 por instrumento) y pasa sobre MNQ; 164 trades entran una barra después en NT (investigación ≈ $31/mes/contrato optimista); el parche NT baja el neto de NinjaTrader 3,7 % ($100.417 → $96.676 en 2024-26); la campaña lleva 2 ticks por lado; la corrida Off con Slippage = 0 pasa a obligatoria.
2. **Compilado y probado (26/27-oct, v4.3 = v4.2 + `patch_parity_s2.py`): F5 ok, Off idéntico al baseline salvo los 4 módulos parcheados, Playback Tick1 (6 contratos) y Playback Off pasados, paridad PASA.** Decisión del 27-oct: **ICT a 1 contrato** (standalone 2024-26 PF 1,09 / +4 ticks 1,04, bajo el protocolo; portafolio x2 → x1: Sharpe T1 3,55 → 3,53, T2 3,99 → 4,00, REAL 4,56 igual, DD −$124 a −$267, $/mes −$9 a −$27). Falta F5 de ese cambio (`IctMultiplier = 1`) y el recálculo de campaña con la lista corregida (S3) antes de comprar cuentas.
3. **Fragilidad horaria.** Correr 15 minutos un módulo de reloj baja el Sharpe del portafolio entre 0,3 y 0,7 (CRT11, MOM11, MOM1030, CPI09). Si la zona horaria ET queda mal tras un cambio de horario de verano, el edge desaparece. Chequear el reloj de barras en cada DST. **29-oct:** `ToEt()` convierte con la zona de NinjaTrader y la "Eastern Standard Time" de Windows y la investigación usa la misma hora ET. Control de reloj solo de aviso (`patch_clock_check.py` v2, hoy en `archive/patches/`, tras la revisión adversarial del parche: la v1 solo veía la plantilla de sesión): (1) plantilla de sesión distinta de CME US Index Futures ETH (la sesión no termina 17:00 ET) y (2) hora ET de Windows distinta de la calculada desde UTC con la regla fija de EE.UU. (verificada contra la base de zonas horarias: 0 diferencias en 2010-2035); corre al empezar cada sesión y al habilitar. `check.sh` verde, **falta F5**.
4. **Meses malos de la campaña.** Agosto-2026 dio −$3.700 por contrato y el verano 2026 quemó el 59-88% de las fondeadas nuevas en 60 días. Un drawdown de $3.700 no cabe en un trailing de $2.000. No hay filtro de régimen que lo evite: la autocorrelación es ~0.
5. **Panel sin datos de riesgo de cuenta.** Según tu lista, el panel no muestra el riesgo de la cuenta. Qué mostrar está sin definir. El runbook ya cita el colchón y el monitor de borde como lo que se mira a diario. Revisar el panel contra eso antes de diseñar nada. **29-oct:** el panel ya mostraba lo que el runbook manda mirar (saldo, límite, colchón, resultado del día, objetivo, retiro y monitor de borde); faltaba el riesgo abierto: `patch_open_risk.py` v2 (hoy en `archive/patches/`) agrega "Si tocan los stops abiertos de NQMaster (este gráfico, con comisión y 1 tick): −$X · colchón que queda $Y" (aviso si alcanza para perder la cuenta) en la cuenta simulada y en la CUENTA REAL, con campos propios del panel (no toca la lógica de órdenes en ningún modo). Revisión adversarial: aprobado (v1) y mejoras aplicadas en v2. `check.sh` verde, **falta F5**. **30-oct (frente 5E, `patch_panel_risk.py`, hoy en `archive/patches/`, solo panel):** "Estado:" en castellano (los estados que frenan la operación salían en inglés); en la CUENTA REAL, contratos base del día y si el tope de riesgo de la fondeada está activo; los stops del día (ganancia por consistencia y pérdida, los mismos valores que `PropDailyCheck`) y "DETENIDO por hoy"; el objetivo de la eval con la consistencia (si el mejor día obliga a más que el objetivo). `check.sh` verde, **falta F5**.

## Experimento 01 en curso (2026-10-26): realismo de ejecución y paridad

Plan aprobado: `docs/PLAN_2026-10-26.md`. Programa completo (5A-5F) en la consigna de esa sesión; cada frente termina en `docs/experimentos/<nn>_<nombre>.md`.

- **Código (S1, sin F5):** `NQMaster.cs` tiene la propiedad `FillSeries` (Off / Tick1 / Second1, grupo "09. Backtest: realismo de ejecución"). Con Tick1 o Second1 agrega una serie intrabar (índice 2) y manda todas las órdenes ahí (patrón SampleIntrabarBacktest); con Off (default) el comportamiento es el de antes: `fillBip = 0` en cada llamada, guard `BarsInProgress == 2` inerte, `FillBar()`/`FillBarTime()` devuelven lo mismo que antes. Imprime `RUN TIME` en Output para medir el ratio Off / Tick1. Parche reproducible: `archive/patches/patch_fillseries.py` (hoy v4.2; v3 tras la revisión adversarial: en `State.Realtime` las órdenes vuelven a la serie de 1 min con aviso, contador `TICK GAP` en el `RUN TIME`, `FillBar()` guiado también por la hora del fill); backup `archive/backups/NQMaster_backup_pre_fillseries.cs`; `check.sh` verde. Revisor: con Off, sin hallazgos. **P2a hecho (26-oct, noche): F5 ok en la PC y el export con `FillSeries = Off` 2024-01-01 → 2026-10-23 es idéntico byte a byte al export pre-parche en los 3.295 trades, y en las 13.869 órdenes salvo los identificadores de orden y OCO que NinjaTrader numera por corrida** (`research/nt_exports/2026-10-26/fillseries_off/`, informe `fill_gap_off_vs_standard.md`). El template de las cuentas en vivo lleva `FillSeries = Off`.
- **Herramientas:** `research/mine/fill_gap.py` (Standard vs Tick1 vs investigación: Δticks de entrada y salida, Δ$/trade con IC 95 %, cambios de desenlace, fills fuera de la barra) y `research/mine/slip_model.py` (slippage real por cuenta prop / sim, módulo y franja, contra el export Standard). Autotest con el export del 14-oct contra sí mismo: 100 % emparejado, Δ = 0; slippage = exactamente el tick que el backtest ya cobra. `research/nt_trades.py` ahora conserva precios de fill, nombre de salida, dirección y barras.
- **Baseline Standard con el código actual (P1 hecho el 26-oct, F5 ok en la PC):** `research/nt_exports/2026-10-26/standard/` (trades + orders, 2024-01-01 → 2026-10-23, 3.295 trades, neto NT $100.417). `parity_check.py --set ultra_d4` → **FALLA**: G1 91,0 % (< 92), G2 +1,1 % ok, G3 correlación diaria 0,918 (< 0,95), G4 falla en 6 módulos: ORFAIL 34,3 % (NT 40 trades vs 105 en la investigación), RV11 53,8 % (29 vs 39), CAM3 56,2 % (26 vs 32), MSEQS 55,6 %, ICT 80,4 %, SO04 89,2 %. Los cuatro módulos de 6 años, que entraron el 16-19 oct sin pasar por el Analyzer, son el problema nuevo; con el umbral del programa (95 %) además quedan cortos VOLB 90,1, LON 91,9, NF05 91,8, CRT11 92,2, CPI09 92,3, MSEQ 92,7, ON07 93,5, MOM13 94,6. Informe: `research/nt_exports/2026-10-26/standard/parity_ultra_d4.md`.
- **P0 (26-oct):** el Analyzer confirma que `High` solo existe para estrategias de una serie → va el parche `FillSeries`. Proveedor Continuum (demo), 32 GB RAM, **ticks de MNQ solo desde 2026-08-25 (44 días hábiles)**; `Second1` no extiende la ventana (los segundos se construyen desde los ticks). H1/H2 ajustadas a esa ventana en el plan.
- **Dato de datos:** el feed de NinjaTrader (MNQ DEC26) y `mnq_fut.npz` difieren de nivel de precio en 2 fechas (2025-07-15 y 2025-08-19, 135-350 puntos en el mismo minuto). No afecta el $ de cada lado, sí cualquier comparación de niveles entre feeds; `fill_gap.py` los cuenta aparte (`feed_offset`). Revisar esos dos días antes de usar la paridad de precios.
- **P2b (26-oct, noche, `research/nt_exports/2026-10-26/tick1_trace/README.md`):** corrida Tick1 con TraceOrders. Las 495 órdenes trazadas (entradas, salidas por tiempo y los 16 cierres `Sell` / `Buy to cover`) salieron con `BarsInProgress=2`; 0 ignoradas, 0 errores, 0 `TICK GAP`. NinjaTrader no traza las órdenes protectoras de `SetStopLoss` / `SetProfitTarget`, así que su serie se verifica en el export de trades (segundos ≠ :00 en "Stop loss" / "Profit target"). **Los ticks de Continuum empiezan el 2026-08-02**, no el 25-08: ventana de ~58 días hábiles. 121 M ticks procesados en 33,9 s (82.560 barras de 1 min).
- **P2c (26-oct, noche, `research/nt_exports/2026-10-26/tick1_jun_today/README.md`):** corrida Tick1 2026-06-01 → 2026-10-23 (392 trades, 236 M ticks en 68 s, 0 `TICK GAP`; ticks de Continuum desde al menos el 2026-05-31). **El modelo de fills de v3 es mixto:** las entradas y salidas que emite NQMaster van a la serie de ticks, pero las protectoras de `SetStopLoss` / `SetProfitTarget` quedan en la serie de 1 minuto (0 % de los 283 fills de "Stop loss" / "Profit target" con segundos ≠ :00) y NinjaTrader no aplica `Slippage` en la serie secundaria (entradas exactamente 1 tick mejores que Standard). Resultado crudo +13,7 % (+$598 en 392 trades) y +9,5 % con el tick sintético en entradas: **no es una medición de H1**. Sigue el parche v4 (plan B: salidas explícitas en la serie de llenado) y la repetición de las corridas (c)/(d) sobre 2026-06-01 → hoy.
- **Aporte de SO04 / RV11 / ORFAIL / CAM3 (medido 26-oct, anotado en el runbook):** investigación 2024-26 +$100/mes por contrato (5,2 % del neto), Sharpe 3,54 → 3,64, DD igual, peor mes −$2.279 → −$2.410; 2020-23 +$87/mes (6,1 %), Sharpe 3,21 → 3,32; en NinjaTrader +$143/mes (6,7 %). Etiqueta "paridad pendiente" levantada el 27-oct (v4.3 + `ultra_d4_mnq`: SO04 100 %, ORFAIL 100 %, RV11 96 %, CAM3 92 %).
- **Parche v4 (26-oct, noche; `archive/patches/patch_fillseries.py`, `check.sh` verde, revisión adversarial en curso, SIN F5):** con `FillSeries` ≠ Off los `Set*` se reemplazan por brackets explícitos `StopX` / `TargetX` en la serie de llenado (`BracketStop` / `BracketTarget` guardan el nivel, `PlaceBrackets` los emite en cada ejecución de la entrada, `ModuleMarketExit` los cancela antes de una salida a mercado y la manda al confirmarse el cancel, guardia de huérfanas y contadores en la línea `RUN TIME`). En `Realtime` vuelve a la serie de 1 min salvo en la conexión Playback (prueba de brackets con 6 contratos: `ORPHAN` y `market exits forced` deben ser 0 en el Output y la pestaña Orders tiene que quedar vacía tras el flatten de 15:56). Con Off los `Bracket*` caen en los `Set*` originales.
- **Variable de estado que separa corridas con distinto inicio (26-oct):** `atrDaily` es un suavizado de Wilder (k = 14) que arranca en el primer día cargado: dos corridas con dos meses de diferencia difieren en los stops/targets de 36 de 62 trades iguales y en 20 de 74 trades sobre la misma ventana (la mayoría en los dos primeros días tras el calentamiento, por la SMA de 20 cierres con mínimo 15). Afecta cuentas en vivo que arrancan con otro *Days to load*: el runbook pasa a **Days to load = 120 fijo** (peso del arranque 0,6 % contra ~28 % con 45). La investigación usa el mismo EMA desde 2020.
- **Nube:** `tools/propcycle_test/run_test.py` vuelve a correr: las grillas `research/tmp/dense` se reconstruyen con la cadena `dense_build → ict_redo → dense_profiles → dense_extra → gnq_port → nqdrive_port` (4 min, 2,1 GB), ahora en `tools/cloud_setup.sh`. Resultado con el código v3: 780 casos, 0 diferencias C# vs investigación, 0 port Python vs investigación.
- **Reproducibilidad (26-oct, `docs/experimentos/00_reproducibilidad_tablas.md`):** de las tres tablas que regenera la cadena `dense`, `gnq_port.csv` y `nqdrive_port.csv` se reproducen exactas (solo cambian finales de línea CRLF → LF); **`nqdrive_lc.csv` es no reproducible en el período REAL** (38 de 72 filas, $/mes hasta +16 %, p10 hasta ±43 %): determinista, datos sin cambios desde el 5-oct, causa más probable el estado de las grillas densas del 7-oct (bug de reconstrucción, corregido el 15-oct), no demostrable porque ese estado no se guardó. Heredan la etiqueta **no reproducible** las frases "en el ciclo de cuenta" de NF05 y LF06/LF0430 en `docs/guia/modulos.md`. Ningún número del runbook ni de los presets sale de esas tablas. Regenerada guardada en `research/mine/nqdrive_lc_regen_2026-10-26.csv`.
- **Revisión adversarial de v4 (26-oct, `docs/experimentos/01_revision_parche_fillseries.md`):** Off sin hallazgos de comportamiento; con Tick1 cuatro correcciones aplicadas en v4.1 (hedge guard literal con Off, re-dimensión de brackets en fills parciales, callbacks tardíos de brackets viejos ignorados, salida a mercado acotada a los lotes que quedan, cancelación de brackets al quedar plano). `check.sh` verde; **falta F5**.
- **v4.1 en la PC (26-oct, noche, `research/nt_exports/2026-10-26/v41/README.md`):** F5 ok. `Off` 2024 → hoy **idéntico byte a byte** al baseline (tercera prueba de equivalencia). Tick1 2026-06-01 → hoy: los brackets explícitos llenan en la serie de ticks (export de trades: `StopX`/`TargetX` con segundos, fill exacto en el nivel, sin el tick de slippage), 113/113 `StopX` llenados con su `TargetX` cancelado y 170/170 al revés, 0 huérfanas, 0 salidas forzadas; **19 minutos sin ticks el 2026-06-25 11:01-11:19** (día excluido de H1 con `--exclude-dates`). Tiempo: ×21 por barra de 1 min respecto de Off (444 µs vs 21 µs). La columna `Time` del export de órdenes es la hora de envío, no la del fill. El Off 2024 → hoy no servía para H1 (el ATR de Wilder cambia los niveles respecto del Tick1 que arranca el 1-jun; MOM11: 56 de 65 pares con otro nivel). Con el mismo período, v4.1 vs v3 (brackets en ticks vs `Set*` en 1 min): +$302 (+6,1 %) en 392 pares, salidas −1,54 ticks.
- **H1 / H2 leídas (26-oct, `research/nt_exports/2026-10-26/v41/fill_gap_h1.md`):** Off vs Tick1 v4.1 sobre **2026-06-01 → 2026-10-23, mismo *Days to load***: 388 pares (sin el 25-jun), 100 % emparejados, 0 cambios de desenlace. Tick1 − Off = **−$58 (−1,1 %), IC 95 % −8,2 % .. +5,9 %** del neto Standard, con el tick sintético y los brackets relativos al fill desplazados con él; sin las 48 salidas por tiempo que v4.1 decidió una barra después (mecánica): +$10 (+0,2 %, IC −0,1 % .. +0,6 %, 0 flips). **Regla 5A.4: el IC queda entero por encima de −15 % → el modelo de fills de 1 minuto se da por bueno; ningún neto del programa se corrige por fills.** Lectura cruda sin desplazar los brackets: −3,5 % (sesgo de exactamente 1 tick por bracket: `fill_gap.py` ahora lo corrige). Ventana corta (4 meses, un período): la (c) Off con Slippage = 0 contra Tick1 sin modelo confirma el número sin hipótesis de slippage.
- **Parche v4.2 (26-oct; `check.sh` verde, SIN F5):** dos hallazgos de la comparación. (1) `FillAhead()` sumaba una barra a todo fill de la serie de ticks; para una orden a mercado Off carga el fill a la barra que la envió (NinjaTrader llama `OnExecutionUpdate` con `CurrentBars[0]` en esa barra aunque llene en la apertura siguiente), así que 48 de 108 salidas por MaxHold (ON07, NF05, LF0430, SO04, MOM1030, ORFAIL) salían una barra tarde en Tick1; ahora suma la barra solo si `OrderType != Market`. (2) **Playback sin trades:** `Core.Globals.Now` es el reloj de la PC bajo la conexión Playback → `LateBar()` rechazó todas las barras del 13-15 oct ("bar processed late"); ahora `LateBar()` y `RollDue()` usan `NowClock()` (= última barra de 1 min bajo Playback, leído en cada llamada; `Core.Globals.Now` en vivo). Revisión adversarial de v4.2 (`docs/experimentos/01_revision_parche_fillseries.md`): Off fuera de Playback sin cambios; sus dos hallazgos medios (flag muestreado una sola vez, `RollDue` con el reloj de la PC) ya corregidos. Con Off fuera de Playback no cambia nada (el export Off debe seguir idéntico). Pendiente en vivo: si `CurrentBar` en tiempo real es la última barra cerrada, un fill stop/límite en la barra en formación da `EntryBar` una barra antes que el backtest (MaxHold una barra antes): se prueba con Playback Off vs backtest Off de los mismos días.
- **v4.2 en la PC (26-oct, `research/nt_exports/2026-10-26/v42/README.md`):** F5 ok. (a) Off 2024 → hoy **idéntico byte a byte** (cuarta prueba). (b) Tick1 2026-06-01 → hoy: `RUN TIME` 66,7 s, 236 M ticks, 0 huérfanas, 0 forzadas, 19 minutos sin ticks (solo el 25-jun); contra el Tick1 de v4.1 difieren exactamente las 49 salidas por MaxHold (una barra menos, igual a Off) y nada más. **H1/H2 final: Tick1 − Off = +$19 (+0,4 %) en 388 pares, por trade +0,05 (IC 95 % −0,00 .. +0,10) = +0,4 % (IC −0,0 % .. +0,7 %) del neto Standard, 0 flips, 0 cambios de desenlace, 0 salidas en otra barra.** Por tipo: mercado +0,04/trade, stop +0,07, límite +0,10 (LON llena 0,26 ticks mejor en ticks). **Regla 5A.4: el modelo de fills de 1 minuto se da por bueno; la lista de trades Standard sigue siendo la referencia del motor de campaña.** Alcance: jun-oct 2026, 1 contrato, Continuum demo. Borrador del informe: `docs/experimentos/01_paridad.md`.
- **Playback Tick1 6 contratos (26-oct, `research/nt_exports/2026-10-26/v42/README.md`): pasó.** Modo Historical 13 → 15 oct: **16 de 16 trades del backtest Tick1** con la misma barra de entrada y salida (brackets llenan a 1-4 s de los del Analyzer); fills parciales por volumen de tick (37 ejecuciones de entrada, 51 de salida; CPI09 20 lotes en 12 fills) con los brackets re-dimensionados en cada ejecución (55 `ChangeOrder`, 0 fallos); NinjaTrader reduce solo el bracket hermano al llenar el otro (12 "Amended") y lo cancela al cerrar; **59 órdenes, todas Filled o Cancelled, pestaña Orders vacía, 90 lotes entrados = 90 salidos, 0 huérfanas, 0 forzadas, 0 ignoradas**. Un primer intento no avanzó (el replay quedó en pausa); su parte histórica ya había probado brackets de 6/8/12/14/20 lotes. Los archivos de estado por cuenta (`nqmaster_edge_Playback101.txt`) persisten entre replays: borrarlos para un replay limpio. Queda sin cubrir el off-by-one de `EntryBar` en tiempo real (no hubo salidas por MaxHold en esos días).
- **Playback Off 1 contrato, 16-oct (26-oct, `v42/README.md`): sin off-by-one en vivo.** 10 de 10 trades del backtest Off en la misma barra de entrada y salida, incluidas las tres salidas por tiempo (NF05 240 barras, ON07 60, LON 09:30 ET): en tiempo real `CurrentBars[0]` en `OnExecutionUpdate` es la última barra cerrada, igual que el motor Standard → el `EntryBar` de las entradas a mercado (todos los MaxHold de Ultra) coincide. Residuo acotado para entradas stop/límite (VOLB y ENG10 con MaxHold 400 que el flatten corta antes; `orbFirstMin` ±1 min): candidato v4.3 de una línea, documentado, se aplica con el próximo F5. Export de órdenes: 40 órdenes Filled/Cancelled, `Set*` con id OCO por entrada. Los fills a mercado del motor de Playback difieren del Analyzer hasta 8 puntos: Playback sirve para barras y mecánica, no para precio.
- **S2 (27-oct, nube; `docs/experimentos/01_paridad.md` sección S2):** causas de la paridad clasificadas trade por trade. Fixes Python: tendencia sobre los cierres RTH que existen (≥ 15, como NT; antes una sesión sin RTH apagaba la tendencia 20 sesiones: 100 trades solo-NT), lookahead de niveles de Londres en ICT, medias ruedas fuera del set (59 solo-investigación), set de paridad sobre MNQ (`build_parity_mnq.py`, `research_set('ultra_d4_mnq')`; el `ultra_d4` sobre NQ sigue siendo el set de campaña). Paridad del export de P1: `ultra_d4` 91,0 → 91,2 % G1; **`ultra_d4_mnq` G1 95,5 %, G2 −1,5 %, G3 0,937, 11 módulos en 100 %**; en rojo solo ORFAIL 35 %, CAM3 56 %, MSEQS 68 %, ICT 88 % = los 4 bugs de port del parche NT (`patch_parity_s2.py` v2 tras la revisión adversarial: el reintento se descarta si la barra cruzó el stop, lotes del ICT pendiente re-escalados al pasar a vivo, `ParkSetup` si bloquea una posición; `check.sh` verde, **sin F5**). Efecto de los fixes en la investigación sin re-optimizar: Sharpe T1 3,53 → 3,55, T2 4,03 → 3,99, DD y peor mes iguales; **ICT standalone T2 PF 1,15 → 1,09 (+4 ticks 1,04): bajo el 1,2 del protocolo, decisión pendiente**; CAM3 T2 PF 0,74.
- **v4.3 en la PC (27-oct, `research/nt_exports/2026-10-27/s2/`):** F5 ok; Off 2024 → hoy contra el Off de v4.2: 3.269 pares idénticos ($ iguales), diferencias solo en los módulos parcheados y su cascada (ORFAIL +74, CAM3 +13, MSEQS +7, ICT +13/−6, VOLB −7/+1, MOM11 −12, MOM1030 +6). **Paridad `ultra_d4_mnq`: G1 98,5 %, G2 −1,6 %, G3 0,981, PASA; ORFAIL 100 %, MSEQS 100 %, ICT 100 %, CAM3 91,7 %.** Decisión: ICT a 1 contrato (`patch_parity_s2.py` v3 pone `IctMultiplier = 1`; `wrq_port.BASE_W` ICT 1,0; sets regenerados).
- **S3 (27-oct, nube):** caminos de campaña reproducibles (`research/tmp/scratch`, antes en un scratchpad muerto) y recálculo con la lista corregida: plan completo $16.280 → $16.173 / $14.739 → $14.689 (edge completo), $8.838 → $8.824 / $8.610 → $8.418 (−35 %), −$699 → −$789 / −$266 → −$566 (cero); asientos y reglas de incumbentes sin cambio material. Neto por módulo en IS/C24/REAL antes → después en `docs/experimentos/01_paridad.md` (total $1.990 → $1.956 / $2.731 → $2.687 / $2.974 → $2.946 por mes; la baja es ICT ×1). Runbook actualizado.
- **Pendiente de la PC (Federico):** (1) F5 con el `IctMultiplier = 1`, el control de reloj (`patch_clock_check.py`, solo aviso) y el riesgo abierto en el panel (`patch_open_risk.py`, solo panel), los tres ya en el repo, y Off 2024 → hoy: los trades de ICT pasan de 2 a 1 lote y nada más cambia; mandar también el **Output** (líneas `deferred`) y el **export de settings**. (2) **Hecho el 27-oct (`research/nt_exports/2026-10-27/s4/`):** Off 2026-06-01 → hoy con **Slippage = 0** contra el Tick1 v4.2 sin `--slip-b`: **+0,4 % (IC +0,0 % .. +0,8 %), 387 pares, 1 cambio de desenlace** = la lectura de H1 sin ningún modelo de slippage coincide con la del tick sintético con brackets desplazados; reserva del revisor cerrada. El export vino con comisión 0 (se le restó $1,90 por contrato para compararlo). (3) Decisiones tomadas el 29-oct (`docs/DECISIONES_2026-10-29.md`): ICT ×1 se queda con regla de salida trimestral (PF de 12 meses en el export Off < 1,0 o PF de investigación 2024-26 < 1,05 → off; D4); la campaña sigue sobre los sets construidos en NQ, con una verificación cruzada sobre MNQ en la próxima reconstrucción (D5). **P3 / H5 (slippage real) queda en espera: todavía no hay cuentas prop operando (27-oct), así que no hay fills reales; sigue la hipótesis de 1 tick por lado (+4 en estrés) en todas las cifras.** Exports de Sim101 en vivo, si los hay, miden el motor de simulación de NinjaTrader (al bid/ask del feed, el mismo que Playback), no el slippage de un bróker: se reportan aparte con esa etiqueta y no reemplazan la hipótesis. Después P3 (exports de cada cuenta prop; Sim101 aparte) y S2 (paridad por módulo).
- **Herramientas (26-oct):** `fill_gap.py` lee los sellos de tiempo por export (serie de ticks = hora del tick, serie de 1 min = cierre de barra) y acepta `--slip-b N` (slippage sintético para los fills de la serie de ticks, desplazando con el fill los brackets que la estrategia calcula desde `EntryPx`), `--stamps-b` y `--exclude-dates`; marca como mecánica (`mech`) las salidas por tiempo decididas en otra barra y da el Δ relativo con la regla 5A.4. `docs/experimentos/01_revision_parche_fillseries.md`: informe del revisor adversarial del parche con la disposición de cada hallazgo.
- **Nube:** `tools/propcycle_test/run_test.py` no corre acá: necesita `research/tmp/dense/meta.pkl`, que está en `.gitignore` y fuera de `tools/data_manifest.json`. `mcs` hay que instalarlo (`apt-get install mono-mcs`, ~4 min).

## Experimento 02 (2026-10-27, nube): línea de base de la función objetivo (frente 5B)

- **Qué:** `research/mine/objective.py` mide por primera vez las cinco condiciones de la consigna sobre los caminos de campaña (`seat_flow` / `fund_flow` = `prop_wf.seat` / `fund` con flujo de caja diario y registro por eval; autotest 2.400 asientos, 0 diferencias, verificado además eval por eval por el revisor; reproduce al dólar `integ_paired.json` e `integ_port.json`; `contiguous()` da las mismas métricas sobre historia contigua sin bootstrap). Plan pre-registrado `docs/PLAN_2026-10-27.md`; informe `docs/experimentos/02_objetivo_baseline.md` (revisor adversarial: **aprobado con reservas**, todas aplicadas; su informe y scripts en `docs/experimentos/revisiones/02_objetivo_baseline/`). Corrida 35 s (1.000 caminos por celda).
- **Unidad de los umbrales = plan completo (decisión de Federico, 27-oct).** Resultado (5 Lucid 150K 6c/3c + 3 MFFU 1x8, cupón, T1 2020-22 / T2 2023-26, edge completo): **cumple 4 de 6** — mediana **$16.173 / $14.689** por mes (> 2.759) ✓, p10 **$9.243 / $7.041** (≥ 1.600) ✓, ventanas de 60 días negativas en caja **4,5 / 8,5 %** (< 10 %) ✓, días para aprobar **9 / 8** (≤ 10) ✓; **falla evals perdidas 1,89 / 3,28 por mes** entre las 8 cuentas (< 0,12; casi todas de Lucid 150K: 6 contratos aprueba en 8 días y quiebra la mitad, $215 cada una) **y aprobación por intento 51 / 43 %** (≥ 65 %; P(fondeado ≤ 22 d con ≤ 3 evals) de la 150K: 69 / 71 %). Con −35 %: 3 de 6 (ingreso $8.824 / $8.418 y días; ventanas 22 %). **Sobre historia contigua (sin bootstrap) el nivel de riesgo es peor: ventanas negativas 12,5 / 22,4 % → 3 de 6; p10 $6.925 / $2.101.** El asiento L150 solo: mediana $2.417 / $2.242, p10 $1.450 / $1.235, ventanas 7,9 / 11,4 % (contiguo 16,6 / 25,5 %), 0,34 / 0,60 evals perdidas por mes, aprobación 49 / 41 %, 8 / 7 días → 2 / 1 de 6.
- **Lectura:** el ingreso sobra con el plan como unidad; lo que falla son las evals de las firmas (la de Lucid 6c paga velocidad con quiebres; las MFFU solas ya superan el umbral de evals perdidas en 3 de 4 celdas), no los módulos. Los niveles absolutos del bootstrap de bloques de 21 días son optimistas frente a la historia contigua: la base sirve para comparaciones pareadas sobre los mismos caminos, y la cifra contigua va siempre al lado. Runbook y `reglas-prop.md`: filas por plaza actualizadas a `integ_paired.json` del 27-oct (estaban con los caminos del 21-oct).
- **Pendiente de Federico:** definición de "aprobación" (por intento, como está medida, o P(fondeado ≤ 22 d, ≤ 3 evals): con la segunda el plan cumple 5 de 6). Siguientes sesiones de 5B (una idea cada una, contra esta base con ganancia pareada, P(gain) ≥ 0,80, sin empeorar las otras métricas > 5 % relativo, cifra contigua al lado): tamaño de la eval 6c vs menos contratos medido con las cinco métricas, umbral y momento del retiro, escalonado de las compras, regla de pausa del runbook dentro de la simulación.

## Experimento 03 (2026-10-27, nube): tamaño de la eval de Lucid 150K (frente 5B)

- **Qué:** `research/mine/exp03_eval_size.py` sobre la base de `objective.py`: eval de k = 1..6 contratos (fondeada 3c, MFFU y todo lo demás sin cambios), plan completo como unidad, 1.000 caminos pareados por celda + historia contigua, regla de decisión pre-registrada (`docs/PLAN_2026-10-27_exp03.md`: elección en 2020-22 por condiciones cumplidas, confirmación en 2023-26). Informe `docs/experimentos/03_tamano_eval_lucid.md`.
- **Veredicto: sin cambio, el 6c sigue.** Ningún k cumple las 6 condiciones. Trade-off monótono: menos contratos = menos evals perdidas y más aprobación por intento, pero aprobación más lenta y menos ingreso. Solo el 1c cumple evals perdidas (< 0,12) y aprobación (≥ 65 %), tardando 60 días (umbral 10) y perdiendo el 44 / 50 % del ingreso del plan. El 5c empata con el 6c en ingreso (-0.6 / -1.1 %, P(ganar) 0,41) con 20 % menos de evals perdidas y 5 puntos más de aprobación, pero la aprobación mediana llega a 10-11 días y pierde la elección (6 contra 7 condiciones sumando edge completo y −35 %). Historia contigua: mismo orden, ningún signo cambia.
- **Revisión adversarial: aprobado con reservas** (ninguna lectura de la regla ni semilla cambia al ganador; ningún k ≠ 6 confirmaría en 2023-26). Correcciones aplicadas: el 5c empata solo en ingreso y no queda como candidato (tampoco ganaría con aprobación = P(fondeado ≤ 22 d)); lo probado son tamaños fijos, no engranajes; **las 3 MFFU solas ya pierden 0,078 / 0,215 evals por mes con el edge completo y 0,321 / 0,474 con −35 %: M3 (< 0,12) no se cumple con ninguna política de Lucid.** Rótulos de período de las cifras de `prop_wf` corregidos en el runbook y en `reglas-prop.md` (arranques 2020-22 / 2023-26, no 2020-23 / 2024-26).
- **Decisión para Federico:** M3 (< 0,12 evals perdidas por mes entre 8 cuentas) y M4 (≥ 65 % por intento) no se alcanzan con ningún tamaño fijo de eval sin romper M5 e ingreso, y M3 lo rompen ya las MFFU; fijar qué condición cede.

## Experimento 04 (2026-10-27, nube): umbral de retiro de la Lucid 150K fondeada (frente 5B)

- **Qué:** `research/mine/exp04_payout_x.py`: retiro al llegar a X ∈ {4.600 … 12.000} (hoy 6.000, `FundedPayoutAt` del preset `Lucid150K`), todo lo demás igual, plan completo como unidad, 1.000 caminos pareados + historia contigua, regla pre-registrada (`docs/PLAN_2026-10-27_exp04.md`). Informe `docs/experimentos/04_umbral_retiro_lucid.md`.
- **Veredicto: sin cambio, el retiro sigue a $6.000.** Ningún umbral gana condiciones en 2020-22 (todos 7 de 12); desde $8.000 se pierde el p10 en 2023-26 y, en contiguo, el $4.600 gana ventanas en 2020-22 pero pierde p10 e ingreso (−10 %) en 2023-26. Cobrar antes baja ~2 puntos las ventanas en el bootstrap pero no con −35 % en contiguo; cobrar tarde ($10.000-12.000) quema menos fondeadas y pierde 7-14 % del ingreso (en parte por el saldo que queda al 5.º retiro, que la convención da por perdido). Ninguno acerca las condiciones que fallan (ventanas con −35 % 20-28 %; evals perdidas 1,5-3,5 por mes con el edge completo, 3,2-6,1 con −35 %).
- **Revisión adversarial: aprobado con reservas** (reproducible al bit; el desempate es ruido pero el punto 2 de la regla bloquea cualquier cambio bajo cualquier lectura). Correcciones de redacción aplicadas; agregado el saldo perdido al 5.º retiro.

## Experimento 05 (2026-10-27, nube): presupuesto por plaza, regla 6 del runbook (frente 5B)

- **Qué:** `research/mine/exp05_budget.py`: la plaza deja de comprar evals cuando su caja desde la última revisión cae debajo del presupuesto; seis candidatos (sin, trimestrales −1.500 / −2.500 / −4.000 (regla 6) / −6.000 en Lucid con su par MFFU, y −4.000 / −1.500 anual); autotest 3.600 asientos, 0 diferencias; plan completo, tres edges, 1.000 caminos pareados + contiguo; regla pre-registrada `docs/PLAN_2026-10-27_exp05.md`. Informe `docs/experimentos/05_presupuesto_plaza.md`.
- **Veredicto: la regla 6 queda como está; con la lectura pre-registrada (reinicio en cada revisión trimestral) no actúa.** Se dispara 1 vez en 8.000 plazas-año sin edge (plan idéntico al sin presupuesto). La protección que el runbook citaba (p10 sin edge −$2.095) es la del modo anual, que gana la elección en 2020-22 pero no confirma: con −35 % en 2023-26 baja el p10 del plan de $1.801 a $1.452 (rompe $1.600) y sube P(año negativo) de 4,2 a 6,0 %. Con la lectura "acumula hasta disparar" (medida por el revisor) actúa de forma moderada (p10 sin edge +$434 / +$441 por mes; con −35 % en 2023-26 el p10 queda en $1.609).
- **Revisión adversarial: aprobado con reservas.** Encontró un bug (plazas escalonadas pausadas en su primer trimestre reanudaban tarde) que inflaba los presupuestos chicos sin cambiar el veredicto: corregido, autotest con presupuesto finito contra una referencia independiente (6.000 asientos, 0 diferencias), experimento re-corrido. Runbook anotado con las tres lecturas.
- **Decisión para Federico:** regla 6 trimestral con reinicio (no actúa), "acumula hasta disparar" (protección moderada), anual (protege más sin edge, rompe el p10 con −35 % en 2023-26) o sacarla y apoyarse en las pausas del sistema (puntos 1-4 del runbook).

## Diagnóstico 06 (2026-10-27, nube): sincronización de las plazas (cierra el frente 5B)

- `research/mine/diag_sync_seats.py`, `docs/experimentos/06_sincronizacion_plazas.md`: en el 87-100 % de los pares de plazas de Lucid, las dos compran una eval el mismo día en algún momento (mediana día 22-70) y desde ahí son idénticas; las MFFU, 19-72 % con edge; la correlación de caja + saldo mensual entre plazas es ~1 siempre (mismos trades). **El plan de 8 cuentas es una sola cuenta multiplicada:** escala ingreso y riesgo, no diversifica. Las cifras publicadas ya lo incluyen. El escalonado inicial se borra en 1-2 meses, así que no se corre como experimento. **Frente 5B cerrado:** ninguna palanca de política de campaña (tamaño de eval, retiro, presupuesto, escalonado) mueve la función objetivo.

## Decisiones delegadas (2026-10-29, `docs/DECISIONES_2026-10-29.md`)

Federico delegó las decisiones pendientes con el criterio de rendimiento del bot. **D1, función objetivo:** se mantienen M1 (mediana > $2.759 y p10 ≥ $1.600), M2 (ventanas negativas de 60 días < 10 %, leída también sobre historia contigua y con −35 %) y M5 (días para aprobar ≤ 10); M4 pasa a P(fondeado ≤ 22 días con ≤ 3 evals) ≥ 65 % en la eval de Lucid; M3 (evals perdidas) deja de ser condición y se informa como costo (ninguna política la cumple y su costo ya está en M1). Con D1 la base cumple 5 de 5 con el edge completo en el bootstrap y 4 de 5 en contiguo: **falla M2 (12,5 / 22,4 % contiguo; 22 % con −35 %)**. **D2:** regla 6 (presupuesto por plaza) retirada del runbook; la protección contra un edge muerto queda en las pausas 1-4, que se validan en 5C. **D3:** siguiente frente 5C (régimen) con M2 como objetivo. `objective.py` tiene `verdict_d1` y `python3 objective.py d1`.

## Experimento 07 (2026-10-29, nube): reglas de pausa 1 y 4 del runbook en la campaña (frente 5C)

- **Qué:** `research/mine/exp07_pause_rules.py` (+ `exp07_open_balance.py`): pausa del perfil (todas las cuentas) cuando el P&L del sistema por contrato base cumple la regla; escenarios edge completo / −35 % / cero y edge que muere en el día 63 o 126; 1.000 caminos (sin regla reproduce la base al dólar) + historia contigua; regla pre-registrada `docs/PLAN_2026-10-29_exp07.md`; informe `docs/experimentos/07_reglas_pausa.md`.
- **Veredicto: regla 1 retirada; regla 4 pasa a señal de revisión manual (decisión D6).** La 1 (acumulado < 0 desde el día 60) con −35 % pausa 24-28 % de los años y lleva P(año negativo) de 4 % a 23-26 %; la 4 (dos trimestres negativos) rompe el p10 con −35 % en 2023-26 ($1.801 → $1.409) y sobre historia real con trimestres calendario pausaría 24-30 % de los arranques de 2023-26 aun con el edge completo. Con D1 ninguna regla mejora a "sin regla". **Revisión adversarial (aprobado con reservas):** sin edge el plan tiene valor esperado positivo (+$251 / +$81 por mes de media) por la forma de los retiros, así que pausar baja el valor esperado y solo recorta la cola (ni un oráculo cumple el criterio de protección pre-registrado). Decisión D6: ninguna pausa automática por P&L; la protección queda en el monitor de borde con fallback (regla 2) y en `impl_gap` (regla 3). Runbook actualizado.
- **Siguiente (5C):** re-validar el monitor de borde y su respuesta a la alarma sobre 2010-19 con el z corregido (`os_adapt.py` dividía antes de 2020 un P&L ya en % del ATR otra vez por 2 × ATR, y usó k/h viejos).

## Experimento 08 (2026-10-29, nube): monitor de borde re-validado con el z corregido (frente 5C)

- `research/mine/exp08_monitor.py`, informe `docs/experimentos/08_monitor_borde.md`: `os_adapt.py` dividía antes de 2020 un P&L normalizado (ya en unidades de 2 × ATR × 100) otra vez por 2 × ATR. Con el z corregido, el set y los k / h vigentes, el monitor alarma 4 veces en 2010-19 y nunca en 2020-26. **Sin cambio:** la respuesta implementada (252 días sin los módulos con PF de 5 años ≤ 1,05) sigue siendo la mejor en 2013-19 (Sharpe 1.25 contra 1.08 sin respuesta y 1.04-1.20 con pausas) y es idéntica en 2020-26 (por construcción de h); el medio tamaño con el aviso cuesta 8-9 % del neto en 2020-26 y no pasa. **Revisión adversarial (aprobado con reservas):** ningún retador la supera de forma estable, pero su ventaja sobre "solo alerta" no es significativa (P 0,77-0,94) y con arranque en 2012 gana la pausa de 126 días; el JSON del control se regeneró.

## Experimento 09 (2026-10-29, nube): contratos de Lucid según la volatilidad (frente 5C)

- `research/mine/exp09_volsize.py`, informe `docs/experimentos/09_contratos_por_volatilidad.md`: contratos = base × ATR de referencia / ATR del día (eval 3-9, fondeada 2-4). **Sin cambio:** empata en 2020-22 (14 de 20 condiciones contra 14) y en 2023-26 pierde 6 % / 11 % de la mediana (edge completo / −35 %) y rompe M2 en el bootstrap (10.8 %). El tercil de ATR bajo rinde ~40 % menos por punto de ATR (t ≈ 1,9) y la regla le carga 7-9 contratos; entre ATR medio y alto el edge es proporcional. Revisión adversarial: aprobado con reservas de texto (implementación verificada al bit, explicación corregida). Anotado en `Conocimiento/Descartado`.

## Experimento 10 (2026-10-29, nube): estrés de la campaña por costos y por edge de régimen (frente 5D)

- `research/mine/exp10_stress.py`, informe `docs/experimentos/10_estres_costos_regimen.md`: costo extra 0 a +3 ticks por lado × edge completo / −35 % / 2015-19 (32 % del actual) / cero, plan completo, mismos caminos. **Con el edge completo el plan aguanta al menos +3 ticks por lado sin romper M1 en el bootstrap** (cada tick cuesta ~$1.120-1.160 por mes de mediana); sobre historia contigua de 2023-26 el p10 rompe con +1 tick; **con −35 % no hay margen** (p10 esperado ~$2.300 en T1 y ~$1.650 en T2, en el umbral; error de Monte Carlo ~$250). Edge de 2015-19: mediana +$3.290 / +$3.243 por mes, p10 −$2.000 / −$2.200, 26-27 % de años negativos. Sin edge la media es positiva solo con los costos actuales (+1 tick: negativa). **Umbral operativo en el runbook (corregido tras la revisión adversarial, aprobado con reservas):** comparar el costo real de cada trade con su costo modelado (~$3,62 por contrato ida y vuelta en promedio; $3,90 es el máximo, en entradas a mercado o stop y salidas por stop o tiempo); si el real supera al modelado, no comprar cuentas nuevas hasta recalcular. D6 queda atada al costo modelado: sin edge la media es ≈ 0 a +$200 y se vuelve negativa con menos de medio tick extra.

## Frente 5F (2026-10-29, nube): revisión de código completa de `NQMaster.cs`

- Revisión adversarial completa (3.054 líneas; `docs/experimentos/revisiones/codigo_2026-10-29/`): **dos hallazgos altos que podían costar una cuenta en silencio** (doble salida / overfill que deja una posición inversa sin stop; estado de la cuenta prop faltante → colchón sobrestimado y tope de riesgo apagado) y varios medios (monitor de borde que descarta su estado si NinjaTrader no está corriendo a las 18:00, deshabilitar con posición abierta, guarda entre cuentas que no publicaba las salidas, roll una sesión tarde, barras tardías sin aviso). Veredicto del revisor: no lista para dinero real sin los dos altos.
- **`archive/patches/patch_live_safety.py`**: corrige los dos altos y la mayoría de los medios; **todo lo que puede cambiar órdenes corre solo en vivo**, así que el export Off tiene que salir idéntico. `IgnoreOverfill = true` (con el control nuevo). `patch_clock_check.py` pasa a v3 (`Times[0][0]`). Runbook: mensajes nuevos, reglas de manejo (no deshabilitar con posición abierta, cuenta nueva, retiros, `NQAccountGuard.cs` fuera) y tres simulacros en Sim antes de comprar cuentas. Pendiente: arreglar la restauración del monitor de borde antes de feb-2027 (hoy avisa cuando descarta el estado) y fijar `ConnectionLossHandling` después del simulacro de desconexión.
- **Revisión adversarial del parche v1** (`revision_patch_live_safety_v1.md`, tal cual; disposición en `DISPOSICION.md`): F5 sí, dinero real todavía no. El arreglo del alto 2 no prendía el tope de riesgo en ninguna Lucid (bajaba el colchón a 0,5 × trailing, que no alcanza el umbral), un archivo de estado viejo pasaba por bueno, la publicación previa a sincronizar no tenía efecto y `ExitOrd` podía bloquear salidas. **`patch_live_safety.py` v2** corrige todo eso: el estado desconocido prende el tope directamente en la fondeada; el archivo guarda el saldo y uno viejo con saldo distinto cuenta como desconocido; el override de límite sube el pico guardado; antes de sincronizar se publica solo la posición de la cuenta (y también en `OnPositionUpdate`); `ExitOrd` se limpia al pasar a vivo, la salida suprimida se reintenta y hay vigía de 3 barras; el aplanado escala a `Account.Flatten` si en 3 barras no queda plano. `IgnoreOverfill` queda `true` (decisión en la disposición). Runbook corregido (filas de estado desconocido, override, cierre con posición, roll, avisos nuevos, cambio de PC y simulacro 3). `check.sh` verde, regeneración idéntica e idempotente. **Revisión corta de la v2** (`revision_patch_live_safety_v2.md`, tal cual; disposición en `DISPOSICION.md`): F5 sí, dinero real todavía no. Dos medias: el escalamiento a `Account.Flatten` no detenía la estrategia (la barra siguiente podía abrir una posición inversa real) y un `PropPeakOverride` que quedaba cargado apagaba el estado desconocido. **v3** (30-oct) corrige las dos medias y los bajos. El escalamiento ahora detiene la estrategia como la guarda de sincronización. El reintento de salidas corre después de los aplanados de la barra. Una salida cancelada o rechazada se reintenta hasta 2 veces. Al quedar plano o al entrar de nuevo, el módulo no arrastra salidas del trade anterior. `PropThresholdOverride` fuera de rango se ignora. `check.sh` verde.
- **Monitor de borde: restauración (`archive/patches/patch_edge_restore.py`, 30-oct).** Antes, si NinjaTrader no estaba corriendo a las 18:00 ET, el estado guardado se descartaba y el CUSUM quedaba solo con el histórico cargado; desde ~feb-2027 eso lo vuelve una ventana de ~84 sesiones donde la alarma casi no puede saltar. Ahora: durante el histórico se anota el z de cada día contado; al pasar a vivo se parte del estado guardado y se le vuelven a aplicar los días posteriores con la misma máquina de estados (`EdgeStep`); se guarda también al pasar a vivo; una cuenta real nueva sin archivo toma el estado más reciente de otra cuenta real con el mismo perfil y fecha de inicio (Sim / Playback no); si el histórico no llega a la fecha guardada, avisa del hueco. Corrige además un archivo que la versión vieja podía dejar el día que terminaba el modo defensivo (alarma sin modo defensivo → alarma trabada al reiniciar). Emulación de la lógica (scratchpad, no es prueba del C#): con apagados más cortos que el histórico, reposición idéntica a un monitor continuo en 1.200 de 1.200 corridas. Nada cambia trades del backtest. **Revisión adversarial** (`revision_patch_edge_restore_v1.md`): F5 sí, para operar se puede, antes de feb-2027 corregir dos medias (el aviso de hueco proponía subir Days to load después de haber guardado, y un archivo ilegible se pisaba enseguida). **v2** las corrige: los avisos de hueco son informativos (Days to load queda en 120), un archivo ilegible no se pisa, el archivo guarda k y h y solo se toma el de otra cuenta con la misma calibración, la reposición corre antes de `PropGoLive` (el modo defensivo repuesto apaga sus módulos enseguida) y no repone días del calentamiento.
- **Revisión conjunta de live_safety v3 y borde v2** (`revision_v3_edge_v2.md`, tal cual): F5 sí. Dinero real todavía no, pero solo por las pruebas de la PC. Sin altas ni medias y 8 bajas. **live_safety v4 y borde v3** corrigen las 8. Una salida cancelada solo se reintenta si la cuenta y la estrategia coinciden y si es del trade en curso. Tampoco se reintenta en la barra siguiente a un aplanado. Si `Account.Flatten` falla, avisa `FLATTEN FAILED` y el archivo de posiciones no se borra. Un `PropPeakOverride` menor que el saldo inicial se ignora. La lectura del archivo del monitor rechaza fechas imposibles y NaN, y el guardado es atómico.
- **Revisión del delta v4 / v3** (`revision_v4_edge_v3.md`, tal cual): F5 sí, sin altas ni medias, 7 de 8 bajas verificadas. **v5 / v4** cierra la que quedaba: el control de acuerdo entre cuenta y estrategia pasa a `ExitModule`, así ninguna salida en vivo sale con la cuenta distinta de la estrategia. Además, después de `FLATTEN FAILED` ya no sale el aviso de "cerrado"; hay plan B si falla el guardado atómico; la fecha se limita a 2000-2100. Este último delta no tuvo revisión independiente (es chico); lo prueban el F5 y los Playback.

## Siguiente paso

Frentes 5A (paridad y fills), 5B (motor de campaña, experimentos 02-06) y 5C (régimen, experimentos 07-09) cerrados en la nube, todos con revisión adversarial. Decisiones delegadas D1-D6 en `docs/DECISIONES_2026-10-29.md`: función objetivo D1; reglas de pausa 1 y 6 retiradas y la 4 como señal de revisión (ninguna pausa automática: sin edge la campaña tiene valor esperado positivo); ICT ×1 con regla de salida; campaña sobre NQ. Ninguna palanca de política, de régimen ni de tamaño mejoró la función objetivo; lo que falla (ventanas de 60 días negativas sobre historia contigua y con −35 %) viene de tramos malos reales del mercado. Mejoras de operación listas para F5: control de reloj (plantilla y horario de verano) y riesgo abierto en el panel.

> **Agregado el 12-dic:** la lista de abajo es del 30-oct y sigue valiendo. Lo nuevo desde entonces (telemetría del panel, preset `Lucid25K`, verificador de la primera sesión, consistencia declarada de las Lucid Flex) está resumido, en orden, en `Conocimiento/Proximos pasos.md`: F5 → Strategy Analyzer y paridad → instalar el panel → una sesión en Sim → `tools\abrir_panel.bat verificar` → simulacros → confirmar precio y reglas en el checkout → primera eval (Lucid Flex 25K sin límite diario).

**Para la PC (Federico), en este orden:**
1. **F5 de `NQMaster.cs` v4.4.** Trae:
   - `IctMultiplier = 1`;
   - el control de reloj;
   - el riesgo abierto y las líneas de riesgo de la cuenta real en el panel;
   - la capa de seguridad en vivo;
   - la restauración del monitor de borde.
   Lo que cambia trades del backtest es solo ICT 2 → 1. Si F5 da un error, mandame el texto: el stub no reemplaza al compilador de NinjaTrader.
2. **Strategy Analyzer Off, 2024 → hoy, con el Output.** El export tiene que ser idéntico al de v4.3, salvo los lotes de ICT (2 → 1).
3. **Repetir con el archivo nuevo los dos Playback ya hechos** (Tick1, 6 contratos, 13-15 oct; y Off, 16 oct). Tienen que dar 0 en cada uno de estos avisos: `OVERFILL`, `LOTS WITHOUT OWNER`, `could not get flat`, `exit retried` y `exit order working`.
4. **Sim101 con PrintLog.** Dejar pasar un cierre de las 18:00 ET y volver a habilitar al día siguiente. Tiene que decir "edge monitor state restored … + N days" sin contar un día dos veces. En la primera sesión en vivo, mirar que no aparezca `CLOCK CHECK`: el horario de verano de EE.UU. terminó el 1-nov.
5. **Simulacros del runbook, antes de comprar cuentas:**
   - desconexión de 30 s y de 3 min, para fijar después `ConnectionLossHandling`;
   - 2 cuentas con señales opuestas;
   - deshabilitar con una posición abierta, para oír `STOPPED WITH AN OPEN POSITION`.
6. **Primera cuenta real:** las líneas de la cuenta real en el panel y la prueba única del control de estado (runbook, "Primer día de cada cuenta").

## Diagnóstico 11 (2026-10-30, nube): repartir los módulos entre plazas (frente 5D)

`docs/experimentos/11_particion_plazas.md`; revisión tal cual y disposición en `docs/experimentos/revisiones/diag11/`.

Que la mitad de las plazas opere un grupo de módulos y la otra mitad el otro, cada una con el doble de contratos, multiplica los quiebres por par de plazas: ×1,5 a ×1,7 en 2023-26, ×2,8 a ×6,2 en 2020-22 y ×1,2 a ×2,0 con −35 % y con edge cero. A cambio, los quiebres coinciden en 6-47 % de los casos, contra 100 % hoy.

- **Por qué:** los módulos casi no se correlacionan (0,034), así que cada plaza ya está diversificada por dentro.
- **Criterio pre-registrado:** no fue evaluable (saturado). La evidencia es post-hoc.
- **Revisión:** aprobado con reservas, corregidas (períodos, set exacto, alcance).
- **Lo que no se midió:** M2 (ventanas de 60 días) no se midió en el motor.
- **5D queda cerrado para la partición y para las reglas de cuenta de la consigna.** Partir por firma a 1× se probó en el experimento 23 (sin cambio; A1 equivale a Lucid con Ultra y MFFU con un UltraQ filtrado). Otros perfiles por plaza no se midieron.

## Frente 5E (2026-10-30, nube): panel de riesgo de la cuenta real

`archive/patches/patch_panel_risk.py` v2, solo panel. En la CUENTA REAL agrega:
- el estado en castellano;
- los lotes por módulo (MOM1030 y CPI09 aparte);
- el tope de riesgo (decidido con el colchón al abrir la sesión);
- los stops del día y "DETENIDO hasta la próxima sesión";
- el objetivo de la eval con la consistencia.

Revisión adversarial: F5 sí; detalles de texto corregidos (`docs/experimentos/revisiones/panel_2026-10-30/`). Las líneas solo aparecen en una cuenta real: el runbook pide mirarlas el primer día.

## Frente 5F (2026-11-04, nube): fuente única y tests

- **`NQMaster.cs` es la fuente única** (v4.4) y se edita directamente.
  - La cadena v4.3 → v4.4 (backup + 7 parches) está archivada en `archive/patches/`, junto con los otros 36 `patch_*.py` históricos.
  - `python3 tools/verify_patch_chain.py` reproduce la cadena idéntica, byte a byte, al archivo consolidado (sha256 `85c0a3ef…`).
  - Después de consolidar solo se agregó un encabezado de versión, que es un comentario.
- **Tests** (`tests/`, unittest, `bash tools/run_tests.sh`; con `--rapido`, ~35 s; completo, ~40 s con el disco en caché o ~5 min sin caché; sin mono el script se niega, salvo con `NQ_TESTS_SIN_MONO=1`). Son 16:
  - los 4 `.cs` type-checkean contra el stub. El stub tiene ahora una base común: los indicadores solo ven los miembros comunes, no los de trading;
  - `string.Format` / `AppendFormat` con los argumentos completos y el formato bien formado (`tools/fmtcheck.py`);
  - ningún parámetro se llama como una palabra contextual. Con mono se mira por reflexión sobre el ensamblado compilado, lo que incluye lambdas y constructores. El test encontró `on` en `NQAccountGuard.cs.SetPause` y se renombró a `pauseOn`;
  - cada estado que frena la operación tiene su texto en castellano;
  - con mono, la regla de horario de verano de `UsEtFromUtc` contra America/New_York, cada 15 minutos de 2010 a 2035 (el estado inicial más 52 cambios), y `EdgeParse` / `KeyDate` con 12 casos;
  - el SHA-256 de los datos;
  - la forma de los precios de IS / C24 / REAL / régimen;
  - las huellas de `research_set('ultra_d4')` (7.573 trades) y `'ultra_d4_mnq'` (3.271), y de la caché de caminos de campaña;
  - la auditoría a tres vías de PropCycle (780 casos, 0 diferencias);
  - el selftest de `objective.py` (2.400 asientos, 0 diferencias);
  - la cadena archivada.
- **Las huellas se regraban solo a propósito**: `python3 -m tests.test_data_chain --record`, y el commit tiene que decir por qué.

**Siguiente en la nube:** los frentes 5A-5F están cerrados. Lo que queda abierto es de la PC (ver "Para la PC"). Si vuelve un resultado de la PC (F5, export Off, Playback, simulacros), se analiza y se corrige directo en `NQMaster.cs`, con `bash tools/run_tests.sh` antes de pedir el siguiente F5.

- **Fuente única (4-nov):** `NQMaster.cs` se edita directamente. La cadena v4.3 → v4.4 (backup + 7 parches) está archivada en `archive/patches/` y `python3 tools/verify_patch_chain.py` la reproduce idéntica a la consolidación (sha256 `85c0a3ef…`). Antes de cada F5: `bash tools/nt8_stub/check.sh NQMaster.cs` y `bash tools/run_tests.sh`.

## HELIX: sistema para Binance con capital propio (2026-12-12, nube)

Carpeta `binance/`, independiente de `NQMaster.cs`. Detalle en `binance/README.md`, `binance/PLAN.md` y `binance/research/RESULTADOS.md`.

- **NQMaster sobre el perpetuo del Nasdaq (QQQUSDT) no pasa.** El precio sigue a MNQ (correlación 0,996) pero la comisión es más de 15 veces mayor: profit factor 0,57 con taker contra 1,58 en MNQ sobre los mismos 3.271 trades de 2024-26. Con capital propio, NQMaster va en MNQ con un broker de futuros.
- **Módulo por módulo tampoco (anexo H de `binance/research/PROTOCOLO.md`).** Sobre los 7.573 trades de seis años, eligiendo módulos solo con 2020-23: ninguno paga la comisión taker (edge bruto medio 8 a 11 puntos de NQ por trade; Binance cobra 15 a 23; MNQ 1,45). Con entrada maker sin comisión pasan MSEQ, ORB60 y ORB90, pero con el maker de una cuenta regular (0,02 %) quedan en profit factor 1,09. Los mismos trades en MNQ por unidad base (hasta ~10 contratos abiertos): +34.700 / +21.100 / −4.200 USD por año (edge completo / −35 % / cero) en MNQ real 2024-26, backtest.
- **Investigación pre-registrada sobre perpetuos cripto** (IS 2020-23, OOS 2024-26, 64 configuraciones en 5 familias): pasa una manga direccional, momentum de 14 días entre los 20 más líquidos (`B|k14|mom|N20`: Sharpe IS 1,22, OOS 0,76; CAGR OOS +13,0 %, caída máxima −20,8 %). Tres casos OOS por año: +13,0 % / +4,7 % / −10,2 %. Tendencia, carry de funding y ML quedaron rechazadas; el cash-and-carry pasa la regla pero rinde como una letra y no está automatizado.
- **Script "ZigZag PA V4.1" de TradingView sobre SOLUSDT (anexo I, 2026-12-13): no pasa.** Lo que muestra TradingView es repintado de Pine v1 (al abrir cada hora ve cómo cierra; el 98-99,9 % de las operaciones va a favor del color de la hora). Sin futuro: bruto −0,1 a −4 pb por operación contra 14 pb de costo, 0 de 6 versiones pasan. Ya se había descartado igual sobre NQ (`docs/historia/ifvg-sniper-nt8-project.md:53`). Informe: `binance/research/ZIGZAG_PA.md`.
- **Sistema construido:** corredor (papel, testnet, real) con el mismo código que el backtest, riesgo en capas, supervisor sobre Claude (suscripción de Claude Code o API), panel web y 87 tests.
- **No probado:** ninguna llamada real a la API de trading de Binance (desde la nube responde 451), el supervisor por API, y los servicios de systemd corriendo. Las fases de papel y testnet de `binance/PLAN.md` son la primera prueba real.
- **Pendiente de Federico:** revocar la clave de Anthropic pegada en el chat y regenerar la de Binance subida como archivo; elegir un servidor en una región que Binance atienda (el VPS de NinjaTrader en EE. UU. no sirve para esto).

## Experimento 12 (2026-12-12, nube): qué cuenta cobra antes con una caja de $1.000

Regla escrita antes de calcular en `docs/PLAN_2026-12-12_exp12.md`. Motor: `research/mine/bankroll_seat.py`; corrida: `research/mine/exp12_fast_payout.py`.

- **Elegida en T1 y confirmada en T2: Lucid Flex 25K, eval a 1 contrato, fondeada a 1 contrato, retiro a $1.000** (eval $89). El preset `Lucid25K` de `NQMaster.cs` pide el retiro a 1.000 (antes 1.500). **Las reglas y el precio de esa cuenta cambiaron: las cifras vigentes son las del experimento 18.**
- Tres casos, T1 / T2:

| | Edge completo | −35 % | Edge cero |
|---|---|---|---|
| P(primer cobro en 44 días hábiles) | 71,2 / 62,6 % | 45,9 / 44,7 % | 18,4 / 20,2 % |
| Día hábil mediano del primer cobro | 31 / 35 | 45 / 44 | 56 / 48 |
| P(la caja no alcanza, 12 meses) | 0,4 / 2,2 % | 6,8 / 15,7 % | 63,2 / 72,1 % |
| Neto mediano a 12 meses (USD) | 8.767 / 7.149 | 4.750 / 3.796 | −979 / −979 |

- La base (`Lucid50K`, retiro a 4.000) con −35 %: 14,6 / 13,9 % en 44 días y día mediano 87 / 81.
- Responde a "cobrar antes con poca caja". No reemplaza el plan de ingreso (5 × Lucid 150K): una 25K rinde menos por plaza.
- **Sensibilidad (`docs/experimentos/12b_sensibilidad_reglas.md`):** lo que más pesa es el precio de la eval. Con −35 % de edge la caja no alcanza 6,8 / 15,7 % de las veces a $89, 15,6 / 29,2 % a $119 y 27,1 / 42,6 % a $149. El mínimo del día que califica pesa poco ($150 en vez de $100: 43,9 / 42,9 % de cobro en 44 días). El tope de 10 micros de la fondeada recorta 0,02 % de las entradas a 1 contrato: no mueve el resultado.
- **Reglas que cambiaron (relevamiento del 12-dic, `research/mine/propfirms_2026-12-12.md`):** el día que califica de la Flex 25K es $100 (página de Lucid; el código ya lo usaba). La eval ya no cuesta $89: lista $76 con límite diario de $600 y $97 sin él, con **consistencia de 40 %** y mínimo de 3 días; 50 % y 2 días es un adicional pago (~$83 / ~$104, precios de terceros). Las cifras de arriba se calcularon con $89, 50 % y sin mínimo de días: el experimento 18 las repite con las reglas nuevas.
- **Pendiente:** F5 en la PC; confirmar en el checkout de Lucid el precio y la consistencia de la eval.

## Experimento 13 (2026-12-12, nube): elegir setups según el contexto del día — descartado

Informe: `docs/experimentos/13_router_contexto.md`. Pre-registro: `docs/PLAN_2026-12-12_exp13_14.md`. Código: `research/mine/exp13_router.py`.

- **Qué se probó:** un modelo (árboles con gradiente, entrenado en 2020-22) que mira 29 variables del día y de la sesión sin ver el futuro (rango de la sesión, hueco de apertura, volatilidad, impulso de los últimos 30 y 60 minutos, posición contra VWAP y contra el día previo, CPI, NFP y víspera de FOMC, lo ya operado ese día, hora y día de la semana) y decide qué operaciones saltear o duplicar.
- **Resultado en 2023-26, que el modelo nunca vio:** las operaciones que salteaba rindieron **más** que las que tomaba: $28,91 contra $18,65 por operación (p = 0,627). Sharpe diario 3,56 → 2,99; total $99.448 → $73.428 (−26,2 %). Lo mismo en las dos mitades del período y en el set de MNQ. AUC dentro de módulo 0,486 (0,5 es azar).
- **Variantes informativas, todas peores que tomar todo:** regresión logística, duplicar el 20 % mejor según el modelo (más caída, menos Sharpe) y re-entrenar año por año.
- **Veredicto:** falla los cuatro criterios pre-registrados. Se suma a los filtros por contexto ya descartados (por módulo, por régimen de volatilidad, por calendario, meta-labeling, tipo de día); la lista está en `Conocimiento/Descartado/`. `NQMaster.cs` no cambia.

## Experimento 14 (2026-12-12, nube): escalera de cuentas con una caja de $1.000 — no confirmado

Informe: `docs/experimentos/14_escalera_cuentas.md`. Código: `research/mine/exp14_ladder.py`.

- **Qué se probó:** reinvertir los cobros en más plazas en vez de quedarse con una sola (experimento 12).
- **Política elegida en 2020-22:** hasta 5 plazas Lucid Flex 25K, abrir otra cuando hay $500 por plaza. Tres casos, 2020-22 / 2023-26:

| | Edge completo | Edge −35 % | Edge cero |
|---|---|---|---|
| Neto mediano a 12 meses (USD), escalera | 35.697 / 25.936 | 14.902 / 6.800 | −979 / −979 |
| Neto mediano a 12 meses (USD), una plaza | 8.767 / 7.149 | 4.750 / 3.796 | −979 / −979 |
| P(la caja no alcanza), escalera | 1,2 / 7,1 % | 19,3 / 35,9 % | 86,5 / 92,0 % |
| P(la caja no alcanza), una plaza | 0,4 / 2,2 % | 6,8 / 15,7 % | 63,2 / 72,1 % |

- **Veredicto:** con −35 % de edge la probabilidad de quedarse sin caja en 2023-26 es 35,9 %, por encima del tope pre-registrado de 25 %. **No se adopta.** Queda la plaza única.
- **Observación, no validada:** las políticas que abren la segunda plaza solo con ganancias (caja ≥ $3.000) tuvieron la misma probabilidad de quedarse sin caja que la plaza única en los dos períodos, con más neto (4.114 contra 3.796 en 2023-26 con −35 %). No se eligió antes de mirar, así que no cuenta como resultado.

## Experimento 15 (2026-12-12, nube): tamaño de la eval en la Lucid Flex 25K — sin cambio

Informe: `docs/experimentos/15_eval_flex25k.md`. Pre-registro: `docs/PLAN_2026-12-12_exp15.md`. Código: `research/mine/exp15_eval25k.py`.

- **Qué se probó:** la eval de la Flex 25K a 2 contratos y a 1 contrato con los lotes de winrate alto ×8. El experimento 12 solo había probado 1 contrato.
- **2 contratos adelanta el cobro y arriesga más la caja.** 2020-22 / 2023-26, caja de $1.000:

| | Edge completo | Edge −35 % | Edge cero |
|---|---|---|---|
| Primer cobro en 44 días, eval 2 contratos | 79,7 / 70,9 % | 54,0 / 48,4 % | 21,1 / 24,9 % |
| Primer cobro en 44 días, eval 1 contrato | 71,2 / 62,6 % | 45,9 / 44,7 % | 18,4 / 20,2 % |
| La caja no alcanza, eval 2 contratos | 0,7 / 8,0 % | 22,0 / 36,8 % | 86,5 / 89,5 % |
| La caja no alcanza, eval 1 contrato | 0,4 / 2,2 % | 6,8 / 15,7 % | 63,2 / 72,1 % |
| Neto mediano a 12 meses (USD), eval 2 contratos | 9.510 / 7.511 | 4.451 / 2.341 | −979 / −979 |
| Neto mediano a 12 meses (USD), eval 1 contrato | 8.767 / 7.149 | 4.750 / 3.796 | −979 / −979 |

- **Veredicto:** en 2023-26 con −35 % de edge la caja no alcanza 36,8 % de las veces (tope: 25 %) y el neto mediano baja 38 %. No se adopta; queda la eval a 1 contrato. Los lotes de winrate alto ×8 no mejoran nada.

## Experimento 16 (2026-12-12, nube): eval a 2 contratos solo mientras la caja aguanta — sin cambio

Informe: `docs/experimentos/16_eval_segun_caja.md`. Pre-registro: `docs/PLAN_2026-12-12_exp16.md`. Código: `research/mine/exp16_eval_cash.py` (control: 0 diferencias contra el motor de los experimentos 12 y 15).

- **Qué se probó:** eval de la Flex 25K a 2 contratos si la caja antes de pagarla está en $1.000, $800 o $600 o más; si no, a 1 contrato.
- **Mejor de 2020-22: umbral $600.** 2020-22 / 2023-26:

| | Edge completo | Edge −35 % | Edge cero |
|---|---|---|---|
| Primer cobro en 44 días, umbral $600 | 79,3 / 69,2 % | 53,2 / 48,6 % | 19,7 / 22,8 % |
| Primer cobro en 44 días, siempre 1 contrato | 71,2 / 62,6 % | 45,9 / 44,7 % | 18,4 / 20,2 % |
| La caja no alcanza, umbral $600 | 0,6 / 4,3 % | 11,7 / 24,1 % | 76,4 / 82,5 % |
| La caja no alcanza, siempre 1 contrato | 0,4 / 2,2 % | 6,8 / 15,7 % | 63,2 / 72,1 % |
| Neto mediano a 12 meses (USD), umbral $600 | 9.510 / 7.607 | 4.729 / 3.036 | −979 / −979 |
| Neto mediano a 12 meses (USD), siempre 1 contrato | 8.767 / 7.149 | 4.750 / 3.796 | −979 / −979 |

- **Veredicto:** cumple las restricciones y cobra antes (día mediano 37 / 38 contra 45 / 44), pero con −35 % de edge el neto mediano de 2023-26 baja 20 % (tope pre-registrado: 10 %). **No se adopta.** Es un canje de plata por tiempo: con el edge completo gana en las dos cosas, con −35 % cobra antes y deja menos. La idea se formuló después de ver 2023-26 en el experimento 15.

## Experimento 17 (2026-12-12, nube): módulo de día de NFP — descartado

Informe: `docs/experimentos/17_nfp.md`. Pre-registro: `docs/PLAN_2026-12-12_exp17_nfp.md`. Código: `research/mine/exp17_nfp.py`.

- **Qué se probó:** una sola celda elegida solo con IS (fade del movimiento 08:30 → 08:35 en días de NFP, stop 0,3 ATR, objetivo 2R, salida 11:00), con las fechas oficiales del BLS, sobre C24, REAL y NQ real 2010-19.
- **Resultado (1 MNQ, $1,90 + 1 tick por lado):** PF 2,62 en IS; **1,14 en C24 y 1,04 en REAL** (pedía 1,2); 1,14 en 2010-14 y 0,93 en 2015-19. Winrate 36-43 % fuera de IS.
- **Veredicto:** descartado. El resultado es 2021-23 solamente; 2010-19 neto −21 USD en 82 operaciones. `NQMaster.cs` sin cambios.
- **Sin probar:** la familia de las 09:00 (necesita su propio pre-registro; C24 y REAL ya se miraron para ella).

## Experimento 18 (2026-12-12, nube): qué cuenta cobra antes con las reglas de hoy — sin cambio de firma, cambia el preset

Informe: `docs/experimentos/18_reglas_nuevas.md`. Pre-registro: `docs/PLAN_2026-12-12_exp18.md`. Código: `research/mine/exp18_new_rules.py`. Reglas y precios: `research/mine/propfirms_2026-12-12.md`.

- **Por qué:** la Lucid Flex 25K del experimento 12 ($89, consistencia 50 %) ya no se vende así. Hoy son cuatro variantes: con o sin límite diario de $600, consistencia de 40 % (3 días mínimo) o de 50 % como adicional pago.
- **Qué se midió:** 44 configuraciones de Lucid Flex 25K, FundedNext Rapid Pro 25K, MFFU Rapid EOD 25K y MFFU Builder 25K, más FTMO Growth 50K como condicional. Caja $1.000, una plaza, 1.000 caminos por período y por edge, los mismos del experimento 12.

| Con −35 % de edge, 2020-22 / 2023-26 | Cobra ≤ 44 días | La caja se agota | Neto mediano 12 m |
|---|---|---|---|
| Reglas viejas ($89, 50 %), referencia | 45,9 / 44,7 % | 6,8 / 15,7 % | 4.750 / 3.796 |
| **Lucid (c) $97 sin límite, 40 %, corte 450 (preset nuevo)** | **42,3 / 42,3 %** | 10,2 / 20,6 % | 4.336 / 3.288 |
| Lucid (c) $97, corte 560 (base) | 41,4 / 40,6 % | 10,9 / 22,2 % | 4.085 / 3.140 |
| Lucid (a) $76 con límite diario, 40 % | 29,9 / 33,4 % | 12,8 / 13,7 % | 3.208 / 2.370 |
| FundedNext Rapid Pro 25K, eval 2c | 55,4 / 46,8 % | 6,1 / 16,8 % | 2.187 / 1.318 |

Los tres casos del preset nuevo (2020-22 / 2023-26): edge completo 66,9 / 60,2 % y neto 8.395 / 6.929; −35 % los de la tabla; edge cero 14,9 / 19,5 % y neto −970 / −970 (se pierde la caja).

- **Veredicto: sin cambio de firma.** FundedNext (medida acá con el adicional de límite diario) cobra antes pero deja cerca de la mitad de neto (54 % / 42 % del de la base): queda fuera del margen pre-registrado (90 % del neto de la base) y no confirma. MFFU Rapid EOD 25K y Builder 25K no cumplen las restricciones.
- **Cambia el preset `Lucid25K`:** `ConsistencyPct` 50 → 40, `EvalProfitStop` 560 → 450, precio 89 → 97, en `NQMaster.cs` y en `research/mine/propcycle.py` (`tools/propcycle_test/run_test.py`: 900 casos, 0 diferencias). **Comprar la variante sin límite diario**: la que lo trae es más barata y rinde peor (corta el día en la peor parte: entre 10 % y 35 % del resultado medio diario).
- **El cambio de reglas de Lucid cuesta** entre 2 y 4 puntos de probabilidad de cobrar en 44 días y entre $400 y $500 de neto mediano contra el experimento 12 (con −35 % de edge). Con el cupón de 30 % ($67,90) la caja se agota 4,0 / 7,1 % en vez de 10,2 / 20,6 %.
- **Observaciones que la regla no decide** (leídas después de ver los dos períodos, no confirmadas): la variante con el adicional de 50 % ($104) cobra en 44 días 45,9 / 44,4 %; FTMO Growth 50K con eval a 2 contratos da 63,4 / 60,4 % y neto 8.187 / 6.263 (edge completo 16.402 / 13.108; edge cero −902 / −892). Sus cifras se confirmaron el mismo día en ftmo.com, pero sigue sin poder elegirse (ver *FTMO* más abajo).
- **Sin medir:** MFFU Rapid 100K y 150K (la fondeada sigue el drawdown intradía y el motor de la fondeada es diario).
- **Revisión adversarial** (`docs/experimentos/revisiones/18_reglas_nuevas/review_exp18.md`, con sus scripts): re-implementación independiente del motor con diferencia 0, JSON reproducible, veredicto recalculado igual. **Ningún defecto cambia el veredicto.** Tres reservas, ya escritas en el informe:
  - El límite diario se dispara distinto en la eval (cierre del minuto) y en la fondeada (mínimo del minuto). Las cuentas con límite quedan algo subestimadas; con cualquiera de las cuatro lecturas probadas los veredictos son los mismos. El motor no se tocó.
  - El corte de 450 contra 560 es una mejora chica y de signo estable: +1,4 / +1,3 puntos de cobro en 44 días con 8.000 caminos, positiva en 12 de 12 sub-períodos, pero con error de historia de alrededor de 1 punto. El corte actúa al cierre del minuto: 12,8 / 17,3 % de los días que cortan terminan arriba de 500.
  - Precios de Lucid: los $104 de la variante con el adicional de 50 % son una estimación (si el adicional cuesta más de unos $10, la cuenta sin adicional es la opción segura), y el reset se cobró a precio de lista (con descuento la caja se agota 6,0 / 10,7 % en vez de 10,2 / 20,6 %).

## Experimento 18b (2026-12-12, nube): las cuentas sin límite diario que el 18 no midió — sin cambio

Informe: `docs/experimentos/18b_sin_limite_diario.md`. Pre-registro: `docs/PLAN_2026-12-12_exp18b.md`. Código: `research/mine/exp18b_no_dll.py` (importa el motor del 18 sin tocarlo; reproduce 2.886 cifras del 18 con diferencia 0).

- **Por qué:** el 18 midió FundedNext y MFFU Rapid solo con el adicional de límite diario, que con esta estrategia se toca seguido (a 2 contratos, 34,8 / 42,7 % de los días).
- **Qué se midió:** 16 configuraciones nuevas (8 de FundedNext Rapid Pro 25K y 8 de MFFU Rapid EOD 25K, sin límite diario), mismos caminos y misma regla del 18. Como 2023-26 ya estaba visto en las hermanas, llena un hueco: no es terreno nuevo.

| FundedNext sin límite diario ($64,99), eval 2c · 2020-22 / 2023-26 | Cobra ≤ 44 días | La caja se agota | Neto mediano 12 m |
|---|---|---|---|
| Edge completo | 85,7 / 88,6 % | 0,1 / 1,2 % | 7.202 / 6.037 |
| Edge −35 % | 73,8 / 68,4 % | 5,4 / 18,2 % | 3.637 / 2.147 |
| Edge cero | 38,4 / 40,3 % | 80,3 / 80,6 % | −945 / −945 |
| Base (preset `Lucid25K`), edge −35 % | 42,3 / 42,3 % | 10,2 / 20,6 % | 4.336 / 3.288 |

- **Veredicto: sin cambio.** La FundedNext sin límite cobra bastante antes (día mediano 26 contra 45 en 2023-26), pero en el año compra el doble de evals (31,9 contra 16,0) y deja 2.147 de neto contra un piso de 2.959. De las 16 nuevas, 0 pasan la prueba completa. MFFU Rapid EOD sin límite no cumple (caja agotada 37,9 / 51,6 % en la mejor).
- **Por qué deja menos:** pide siempre el máximo ($600) y queda con un colchón de $400 contra un drawdown de $1.000; el 88 / 87 % de las cuentas que cobran quiebra después.
- **Queda abierto:** la grilla heredada tiene, en los hechos, una sola política de retiro para FundedNext. Pedir menos o dejar colchón no se probó; necesita su propio plan, sabiendo que 2023-26 ya está visto.
- `NQMaster.cs` y el preset no se tocan.

### FTMO Futures Growth 50K: cifras confirmadas, sigue sin poder elegirse

Relevamiento: `research/mine/propfirms_ftmo_2026-12-12.md` (páginas públicas de ftmo.com rotuladas por producto y tamaño).

- **Confirmado:** objetivo 3.000, pérdida máxima 2.000 al cierre que se traba en el capital inicial, sin límite diario en la eval y 1.000 blando en la fondeada, consistencia 40 % solo en la eval, $119 por mes y reset $109, 4 días de $150, retiro de hasta 50 % de la ganancia con tope 2.500 y reparto 90 %. Automatización y NinjaScript permitidos; Argentina no figura como país restringido.
- **Lo que el modelo no tiene:**
  - **Tamaño distinto en eval y fondeada.** La lista de prácticas prohibidas incluye operar la evaluación de manera materialmente distinta a la fondeada. Todas las configuraciones medidas usan la eval a 2-4 contratos y la fondeada a 1. Es el riesgo más serio: hay que preguntarlo por escrito al soporte.
  - FTMO puede pasar la cuenta a real cuando quiera: arranca con ganancia 0 y pide juntar 2.000 antes del primer retiro.
  - La fondeada arranca después de una revisión de 1 a 3 días hábiles, más KYC y contrato.
  - La mitad de cada pedido tiene que ser ganancia nueva del ciclo.
- **Lecturas adversas del 18b (informativas):** con "pide con 500" la cuenta cumple y supera a la base en las seis lecturas. La lectura que la rompía con "pide apenas puede" (el límite se traba al cobrar) no es la regla publicada.
- **Sin verificar:** precio en el configurador (detrás de un login), código de 30 %, plazo de aprobación de un retiro, conexión de NinjaTrader 8 de escritorio con las credenciales de FTMO.

## Experimento 19 (2026-12-12, nube): cuenta propia de $1.000 contra la plaza prop — la cuenta sola no; el híbrido queda condicional

Informe: `docs/experimentos/19_capital_propio.md`. Pre-registro: `docs/PLAN_2026-12-12_exp19_capital_propio.md`. Código: `research/mine/exp19_own_capital.py` (el autotest corre antes de cada corrida: 0 diferencias contra una referencia minuto a minuto; reproduce las 66 cifras publicadas del experimento 12).

- **Qué se midió:** los mismos $1.000 en una cuenta propia de futuros (1 MNQ por entrada, margen intradía $100 por contrato, parada por margen minuto a minuto) contra la plaza prop del experimento 12, y tres híbridos. Mismos 1.000 caminos por período y por edge.

| 2020-22 / 2023-26 | Edge completo | Edge −35 % | Edge cero |
|---|---|---|---|
| La ruta se queda sin plata en 12 meses, plaza prop | 0,4 / 2,2 % | 6,8 / 15,7 % | 63,2 / 72,1 % |
| La ruta se queda sin plata en 12 meses, cuenta propia sola | 47,3 / 63,5 % | 71,8 / 78,2 % | 98,4 / 98,1 % |
| Neto mediano a 12 meses, plaza prop | 8.767 / 7.149 | 4.750 / 3.796 | −979 / −979 |
| Neto mediano a 12 meses, cuenta propia sola | 8.808 / −239 | −452 / −472 | −669 / −678 |
| Neto mediano a 12 meses, híbrido (prop primero, cuenta propia con cobros) | 21.995 / 16.147 | 8.803 / 5.092 | −979 / −979 |

- **Veredicto por la regla: complementario, condicional.** En la práctica **no cambia nada hoy**: los primeros $1.000 van a la plaza prop y el runbook no se toca.
- **La cuenta propia sola no es elegible:** con $1.000 el problema es el capital, no el margen (sin ninguna regla de margen igual quiebra 62,0 / 70,2 % con −35 %). Lo único que hace mejor es cobrar antes (primer retiro de $500 al día 4 mediano), dejando los $1.000 expuestos.
- **El híbrido que pasa** (abrir la cuenta propia con $1.000 de cobros cuando el bolsillo llega a $2.000) es más exposición al mismo edge, no diversificación: con edge cero es peor que la plaza sola (media del neto −146 / −425 contra +104 / −172) y con −35 % sube la probabilidad de un año en pérdida a 12,0 / 25,3 % contra 9,6 / 20,5 %. No se sostiene en 2 de las 3 lecturas adversas (umbral estricto de margen; retiro $30 + depósito $40).
- **Si algún día se quiere el híbrido:** confirmar margen intradía y costos con el bróker elegido, construir el tamaño plano de 1 MNQ por entrada en `NQMaster.cs` (hoy no existe fuera del modo prop) y recalcularlo sobre la plaza del experimento 18. Informativo: la cuenta propia sola recién cumple los topes de ruina con $5.000 (ruina con −35 % 2,5 / 10,4 %).

## Experimento 20 (2026-12-13, nube): las cuentas de 50K con las reglas de hoy — sin cambio

Informe: `docs/experimentos/20_cuentas_50k.md`. Pre-registro: `docs/PLAN_2026-12-12_exp20.md`. Código: `research/mine/exp20_50k.py` (importa el motor del 18 sin tocarlo; reproduce la base del 18 y tres 50K del 12 con diferencia 0; `--selftest` corre los nueve controles en unos 3 minutos).

- **Qué se midió:** 72 configuraciones de cuatro cuentas de 50K con reglas leídas en fuente primaria (Lucid Flex 50K sin límite diario $177, MFFU Rapid EOD 50K con y sin límite diario, FundedNext Flex 50K $74,99), eval a 1, 2 y 3 contratos, fondeada a 1. Misma caja de $1.000, mismos 1.000 caminos por período y por edge que el 18.
- **Veredicto por la regla: sin cambio.** Sigue la Lucid Flex 25K sin límite diario (preset `Lucid25K`). La mejor de 2020-22 es la FundedNext Flex 50K con eval a 3 contratos (50,3 %); la cláusula escrita antes de calcular elige la mejor Lucid Flex 50K a 2 puntos o menos (eval a 2 contratos, 49,8 %), y esa **no confirma en 2023-26**: se queda sin caja en 33,3 % de los caminos con −35 % de edge (tope 25 %; intervalo de 90 % [30,9; 35,7]).

| Cobro ≤ 44 d · caja agotada · neto mediano a 12 meses (2020-22 / 2023-26) | Edge completo | Edge −35 % | Edge cero |
|---|---|---|---|
| Base: Lucid Flex 25K $97, eval 1 contrato | 66,9 / 60,2 % · 0,3 / 3,3 % · 8.395 / 6.929 | 42,3 / 42,3 % · 10,2 / 20,6 % · 4.336 / 3.288 | 14,9 / 19,5 % · 73,5 / 76,0 % · −970 / −970 |
| Elegida por la regla: Lucid Flex 50K $177, eval 2 contratos | 71,7 / 68,9 % · 1,9 / 9,7 % · 11.666 / 9.822 | 49,8 / 48,9 % · 17,3 / **33,3 %** · 6.045 / 3.616 | 18,0 / 22,1 % · 84,5 / 86,6 % · −885 / −885 |
| Mejor de 2020-22: FundedNext Flex 50K $74,99, eval 3 contratos | 81,5 / 76,0 % · 0,3 / 6,0 % · 12.243 / 10.765 | 50,3 / 56,9 % · 21,9 / 24,2 % · 5.876 / 4.910 | 19,4 / 22,2 % · 84,2 / 88,6 % · −980 / −980 |
| Pista, no adoptada: FundedNext Flex 50K $74,99, eval 2 contratos | 74,3 / 68,3 % · 0,2 / 2,1 % · 11.865 / 10.454 | 48,5 / 47,2 % · 8,0 / 15,8 % · 6.591 / 5.751 | 17,3 / 25,0 % · 69,4 / 70,2 % · −980 / −980 |

- **Lucid Flex 50K a $177 queda afuera por la caja, no por la velocidad.** Su precio de equilibrio es $157. Las que cumplen en los dos períodos son de eval a 1 contrato y cobran 27 %, menos que la base.
- **MFFU Rapid EOD 50K no compite en velocidad a los precios de hoy** ($275, o $200 con límite diario): 16-17 % entre las que cumplen.
- **Pista que la regla no adopta: FundedNext Flex 50K a $74,99 con eval a 2 contratos y corte 900.** Leída después de ver los dos períodos. Con −35 % cobra en 44 días 48,5 / 47,2 % (+6,2 / +4,9 puntos sobre la base, intervalos que no incluyen el cero), se queda sin caja 8,0 / 15,8 % y deja 6.591 / 5.751. Tres razones para no cambiar hoy:
  - **Es una ventaja del precio de promoción:** su precio de equilibrio es $98. A $141,99 (el precio sin promoción) solo cumplen las de eval a 1 contrato, que cobran 31,6 / 32,6 %.
  - **Las reglas que faltaban se leyeron el 13-dic en su centro de ayuda** (`research/mine/propfirms_fundednext_2026-12-13.md`). Confirman el modelo: el piso queda en 50.100 al primer retiro, la cuenta termina en el quinto, 30 micros, sin restricción de noticias, robots permitidos y NinjaTrader 8 entre las plataformas, plano a las 16:10 ET. Aparecen tres cosas que el modelo no tenía: un cargo de hasta 3,5 % sobre cada cobro, un día sin operar para pedir el retiro, y una regla contra comprar muchas evals seguidas ("account rolling") sin umbral publicado. El precio de $74,99 exige el cupón FNFLEX y no tiene fecha de fin; el de lista es $141,99.
  - **No es una confirmación independiente:** el 2023-26 de esa cuenta con reglas de octubre ya se había visto en el experimento 12.
  - **No domina a la base con cupón** (revisión del 13-dic): el $74,99 también es de cupón, y contra la base a $67,90 la FundedNext 2c agota más la caja (8,0 / 15,8 % contra 4,0 / 7,1 %), tiene peor neto p10 (44 / −980 contra 431 / −416) y más años en pérdida (9,8 / 18,4 % contra 7,6 / 13,2 %). Solo gana en cobro ≤ 44 días y neto mediano. El «sin cambio» se sostiene (revisión en `docs/experimentos/revisiones/20_cuentas_50k/`). El experimento 21 midió la variante a 1 contrato con el cargo de 3,5 %, el día sin operar y el precio de lista: tampoco se sostiene (sección siguiente).
- **Con edge cero ninguna cuenta deja neto mediano positivo.** La caja agotada con −35 % sube de 2020-22 a 2023-26 en las 72 configuraciones (mediana +14,1 puntos).
- **Sin medir:** MFFU Rapid 50K no EOD (drawdown intradía), Lucid Pro 50K, fondeada a 2 contratos. Los precios de Lucid ($177, $127) y el de la MFFU con límite ($200) salen de terceros.

## Experimento 21 (2026-12-13, nube): FundedNext Flex 50K a 1 contrato con lecturas adversas — pista que no se sostiene

Informe: `docs/experimentos/21_fundednext_flex_1c.md`. Pre-registro: `docs/PLAN_2026-12-13_exp21.md` (commit `875d905`). Código: `research/mine/exp21_fnflex_adverse.py` (motor del 20 sin tocar; `--selftest` corre los controles en 16 s y reproduce la base y las candidatas del 20 con diferencia 0).

- **Qué se midió:** la FundedNext Flex 50K con eval a 1 contrato y corte 900 contra la base (Lucid Flex 25K $97), con las tres reglas nuevas de su centro de ayuda juntas (lectura A4): precio de lista $141,99 en todas las compras, cargo de 3,5 % sobre cada cobro y un día sin operar para pedir cada retiro. Máximo posible por el plan: «alternativa robusta, condicional», porque la candidata se eligió mirando el experimento 20.
- **Veredicto por la regla: pista que no se sostiene.** Con A4 gana en caja agotada, neto y años en pérdida en los dos períodos, pero falla la condición 4: con edge cero pierde $994 contra $970 de la base. Es aritmética de la caja (7 evals de $141,99 = $993,93 contra 10 de $97 = $970), no ruido; la regla se escribió así y el veredicto queda así.
- **Tres casos con A4 (caja agotada · neto mediano a 12 meses; 2020-22 / 2023-26):** edge completo 0,1 / 1,0 % · 8.902 / 7.969 (base 0,3 / 3,3 % · 8.395 / 6.929); −35 % 5,7 / 10,8 % · 5.578 / 4.710 (base 10,2 / 20,6 % · 4.336 / 3.288); edge cero 68,7 / 73,5 % · −994 / −994 (base 73,5 / 76,0 % · −970 / −970). Cobra más tarde: 31,6 / 32,6 % en 44 días con −35 % contra 42,3 / 42,3 %.
- **Con el precio de promoción ($74,99 con el cupón FNFLEX) cumple las cuatro condiciones** en los dos períodos, también con el cargo o con el día sin operar por separado. Eso no es nuevo (es la lectura del 20) y depende de un cupón sin fecha de fin.
- **Las reglas de la firma no chocan con la estrategia:** ninguna salida después de las 16:10 ET (la última, 15:55 ET); de la ganancia de las operaciones ganadoras, 0 % viene de operaciones de una barra y 3,4 % de las de hasta 2 barras (la regla de micro-scalping descuenta arriba de 40 %, medido en segundos y por ciclo, que acá no se puede medir).
- **Qué no cambia:** `NQMaster.cs`, los presets y el runbook. Primera cuenta: Lucid Flex 25K sin límite diario (preset `Lucid25K`).

## Experimento 25 (2026-12-13, nube): tres ideas públicas sin probar — ninguna pasa

Informe: `docs/experimentos/25_ideas_publicas.md`. Pre-registro: `docs/PLAN_2026-12-13_exp25.md` (commit `c60ac2e`). Código: `research/mine/exp25_ideas_publicas.py` (controles sin futuro y máquina independiente con 0 diferencias). Origen: relevamiento de métodos de la ronda 10 (`docs/experimentos/revisiones/ideas_2026-12-13_r10/`). El método de Fede Esses (ICT con IFVG sobre NQ) es el origen del proyecto y ya estaba probado.

- **C1, ORB de 5 minutos de Zarattini con las reglas del paper:** PF 1,09 / 1,06 / 1,03 (IS / C24 / REAL), 0,98 en REAL con +4 ticks. Baja el Sharpe del portafolio en T1 y T2. Tenía algo en 2010-19 (1,17 normalizado) y desde 2020 queda cerca de cero.
- **C2, sin cortos en las semanas pares del ciclo FOMC:** los cortos que saca ganan $15.000-19.500 por período. El Sharpe baja en `ultra_d4` T1 (3,49 → 3,03), T2 (4,05 → 3,66) y `ultra_d4_mnq` (4,44 → 3,96). El control nulo no lo distingue del azar. En NQ 2020-26 las semanas pares no rinden más que las impares.
- **C3, compra nocturna tras un día RTH bajista (18:00 → 02:59 ET):** la única con señal, PF 1,16 / 1,30 / 1,20 y 1,21 en 2010-19, casi sin correlación con el sistema. Falla el PF de IS (se pedía 1,2), IS con +4 ticks (1,08) y la regla 3 en T2: Sharpe 4,05 → 3,97, peor mes −5,2 %.
- **Qué no cambia:** `NQMaster.cs`, los presets y el runbook. Queda pendiente la idea de la última media hora condicionada al gamma de los dealers, que necesita datos pagos.

## Experimento 24 (2026-12-13, nube): el plan de campaña con precios y reglas de diciembre — sin cambio en el plan

Informe: `docs/experimentos/24_plan_diciembre.md`. Pre-registro: `docs/PLAN_2026-12-13_exp24.md` (commit `50543a5`). Código: `research/mine/exp24_diciembre.py` (motor del 02 sin tocar; los controles R0, R2, R4, R5, R6 y S pasan). Revisión adversarial: `docs/experimentos/revisiones/exp24_2026-12-13/`. Origen: el explorador de la ronda 8 (`docs/experimentos/revisiones/exp24_explorador/`).

- **Parte A, el plan con precios y reglas de diciembre** (Lucid Flex 150K a $379, consistencia 40 %, 3 días; MFFU Rapid EOD 50K a $165 con CLUB). Mediana $/mes · M2, bootstrap, 2020-22 / 2023-26: edge completo 15.268 / 13.710 · 5,8 / 11,3 %; −35 % 7.517 / 7.057 · 26,2 / 28,2 %; edge cero −3.297 / −3.105 · 72,5 / 71,5 %. Historia contigua: 12.117 / 16.175 · 15,9 / 20,0 %; 3.769 / 9.943 · 47,4 / 29,8 %; −5.969 / −1.490. Contra octubre (16.173 / 14.689; 8.824 / 8.418; −789 / −566) rinde menos, y con edge completo M2 ya supera el tope de 10 % en 2023-26. Con −35 % pesan las reglas nuevas; con edge cero, el precio. Es una simulación del plan: no promete ingresos.
- **B1, 5 MFFU con límite diario en vez de 3 sin él: no se adopta.** Con el motor tal cual cumple las siete condiciones (+1.683 $/mes con edge completo, +649 con −35 %, −180 con edge cero), pero la revisión mostró que depende de que el motor corte la eval al cierre del minuto: con el corte al tocar −$1.000, como lo hace una firma en tiempo real, falla. Además e y f quedan dentro del ruido del sorteo, sin el código CLUB falla, y una MFFU con DLL deja 12-28 % menos por cuenta que una sin DLL en 2023-26. Queda como pregunta para MFFU (si el DLL rige en la eval y cómo se combinan los topes de 3 y 5).
- **B2, comprar la eval de Lucid tras el 4.º retiro: sin cambio.** Pierde en la historia contigua de 2023-26 con −35 % (−36 $/mes en promedio; negativa en las cinco fases de arranques).
- **Diagnóstico del explorador, revisado:** las ventanas negativas del plan siguen al resultado de 60 días de la estrategia (fuerte en 2023-26, kappa ~0,8). La estrategia sola queda negativa en 60 días el 8,2 / 13,3 % del tiempo con edge completo (16,3 / 24,6 % con −35 %). El M2 contiguo tiene un desvío de 4,3 puntos en T1 y 9,2 en T2. Con reglas de cuenta no se llega a M2 < 10 % en 2023-26: lo mueve el edge por trade. Es una decisión pendiente para Federico: aceptar M2 como está, relajar el tope o redefinirlo.
- **Qué no cambia:** `NQMaster.cs`, los presets y el plan del runbook. Sí cambian las cifras de referencia del plan (ver el aviso de precios del runbook).

## Experimento 23 (2026-12-13, nube): módulos distintos por firma a 1× en el plan de campaña — sin cambio

Informe: `docs/experimentos/23_modulos_por_firma.md`. Pre-registro: `docs/PLAN_2026-12-13_exp23.md` (commits `66734f3` y `af3164e`). Código: `research/mine/exp23_paths.py` (caminos por conjunto de módulos) y `research/mine/exp23_firmas.py` (motor del 02 sin tocar; los controles R0, R1 y R2 dan diferencia 0).

- **Qué se midió:** lo que el diagnóstico 11 dejó sin probar: que las Lucid y las MFFU del plan operen módulos distintos, a 1×. Conjuntos: U = los 23 módulos; C = CAM3, ICT, LON, ON07, ORFAIL, RV11 y SO04; Q = U menos C. Brazos: A1 Lucid U / MFFU Q, A2 Lucid Q / MFFU C, A3 Lucid U / MFFU C. Objetivo: bajar M2.
- **Veredicto por la regla: sin cambio.** T1 elige A1, el único que cumple las restricciones. En T2 el M2 contiguo mejora 0,4 puntos con edge completo y empeora 0,7 con −35 % (se pedían 3), la correlación de caja mensual Lucid–MFFU baja de 0,57 a 0,52 (se pedía 0,20) y fallan las reglas de diciembre y +4 ticks. Los caminos «no peores» de la condición 2 son casi todos empates (estrictamente mejores: 5,5 / 11,6 %).
- **A2 y A3 (MFFU solo con C) no prueban el mecanismo:** con C las MFFU casi no producen (C rinde unos $12,6 por día y contrato, Q unos $96). En la historia contigua de 2020-22 su caja es cero entre los días 20 y 252 en todos los caminos, y la correlación «cero» del bootstrap sale de una minoría de caminos. Con −35 % la mediana cae a 71-76 % de la base; fallan la restricción (a).
- **Tres casos de A1 (bootstrap, mediana $/mes · M2; 2020-22 / 2023-26):** edge completo 15.697 / 14.073 · 4,7 / 9,0 %; −35 % 8.582 / 8.247 · 22,3 / 22,6 %; edge cero −739 / −566 · 63,6 / 63,0 %. La base está en el experimento 22. Es una simulación del plan: no promete ingresos.
- **Lectura:** A1 baja poco la correlación y no baja las rachas; A2 y A3 la «rompen» porque las MFFU dejan de producir. No se midió si dos conjuntos con edge parecido y poco correlacionados bajarían las rachas: con los módulos de hoy no hay un segundo conjunto con edge parecido. Quedan descartados estos tres repartos y, fuera del pre-registro, el inverso (Lucid Q, MFFU U), que también falla en T2.
- **Revisión adversarial** (`docs/experimentos/revisiones/exp23_2026-12-13/`): recalculó las 48 celdas con diferencia 0. Corrigió la lectura de A2 y A3 y midió Q recalculado con las reglas de confluencia de NinjaTrader en vez de filtrado: A1 sigue en +0,4 / −0,7 en la condición 1; el veredicto no cambia.
- **Qué no cambia:** `NQMaster.cs`, los presets y el runbook.

## Experimento 22 (2026-12-13, nube): cuentas escalonadas en el plan de Lucid 150K — sin cambio

Informe: `docs/experimentos/22_cuentas_escalonadas.md`. Pre-registro: `docs/PLAN_2026-12-13_exp22.md` (commit `1b59a64`). Código: `research/mine/exp22_tramos.py` (motor del 02 sin tocar; el control R reproduce `objective_baseline.json` con diferencia 0 en 36 métricas).

- **Qué se midió:** en el plan de campaña (5 Lucid Flex 150K + 3 MFFU Rapid EOD 50K), darle a cada Lucid fondeada un tamaño o un umbral de retiro distinto (F1 2-3-3-3-4, F2 2-2-3-4-4, X1 retiros de 4.600 a 8.000 y sus combinaciones) para que no compren evals todas el mismo día. Objetivo: bajar M2 (ventanas de 60 días con caja negativa), el único criterio que la base no cumple.
- **Veredicto por la regla: sin cambio.** T1 elige F2 (M2 bootstrap 10,9 % contra 13,4 % de la base). En T2 cumple el mecanismo (los pares que compran el mismo día bajan de 95,6 a 88,4 %) y la mejora bootstrap (1,3 / 1,2 puntos), pero falla la historia contigua (+0,5 / −0,3 puntos, se pedían 3), el edge cero (pierde $839/mes contra $566), el orden inverso de las cuentas y las reglas de diciembre con −35 %.
- **Tres casos de la base (bootstrap, mediana $/mes · M2; 2020-22 / 2023-26):** edge completo 16.173 / 14.689 · 4,5 / 8,5 %; −35 % 8.824 / 8.418 · 22,3 / 22,6 %; edge cero −789 / −566 · 63,4 / 63,1 %. Historia contigua: 12.685 / 18.522 · 12,5 / 22,4 %; 6.163 / 11.285 · 30,8 / 27,5 %; −3.583 / 512 · 79,3 / 73,2 %. Es una simulación del plan: no promete ingresos.
- **Lectura:** repartir el tamaño entre cuentas no separa las rachas negativas, que vienen de semanas malas para todas a la vez. Quedan descartados los cinco vectores probados (todos suman 15 contratos o promedian un retiro de unos $6.000); otros escalonados no se midieron.
- **Qué no cambia:** `NQMaster.cs`, los presets y el runbook.

## Panel local y telemetría (2026-12-12, nube)

Guía: `docs/guia/panel-local.md`. Código: `nqpanel/`. Es el panel de HELIX migrado a NinjaTrader.

- **Telemetría en `NQMaster.cs`** (grupo *07. Panel*, encendida por defecto, solo en tiempo real): escribe `nqmaster_telemetry\<cuenta>_<fecha>.jsonl` con el estado de la cuenta, entradas, salidas y cada operación cerrada con su P&L. Es solo salida: no lee archivos ni toca órdenes (test `tests/test_telemetry.py`).
- **Panel** en `http://127.0.0.1:8765`: resumen por cuenta (saldo, límite, colchón, meta), plan del día, módulos contra la referencia, campaña con tres casos, mapa, supervisor, bitácora y ajustes. Lo único que escribe en la carpeta de NinjaTrader es el archivo de pausa.
- **Supervisor sobre Claude** (apagado por defecto): revisión escrita con la suscripción de Claude Code o con la API. Sin herramientas. Con permiso explícito puede crear el archivo de pausa; nunca lo borra.
- **Plan del día** (`nqpanel/dayplan.py`): qué setups están armados hoy según el perfil y el calendario de la estrategia (FOMC, CPI, noticias), su ventana horaria, regla, contratos, fiabilidad en IS / C24 / REAL y los tres casos del resultado de un día. Informa; no elige ni apaga setups (experimento 13). El supervisor lo recibe resumido.
- **Instalación:** `tools\instalar_panel.ps1` y el acceso directo *Panel NQMaster*. Demo sin NinjaTrader: `python -m nqpanel demo`.
- **Revisión adversarial (12-dic, b):** 13 hallazgos, 12 corregidos con test. El colchón y el día cuentan el resultado abierto; la posición de la cuenta se compara con la de la estrategia; las operaciones históricas del arranque no entran en el P&L; el plan del día usa los tamaños reales y distingue *sin señal* de *no corría*; la pausa se confirma cuenta por cuenta. Detalle en `docs/guia/changelog.md`.
- **Segunda revisión adversarial (12-dic, c):** 14 hallazgos, uno alto, los 14 corregidos con test. El alto: con *Wait until flat*, una entrada tomada mientras la estrategia seguía virtual entraba en el P&L del panel como real; ahora `hist: true` cubre todo lo anterior al primer momento plano en tiempo real. Además: una copia del archivo del día ya no duplica operaciones, una base ocupada ya no pierde líneas, la migración de la base se retoma si se corta, el plan muestra *abierta* y *apagado hoy*, y los avisos de pausa ajena y posición distinta dejaron de saltar en falso. Detalle en `docs/guia/changelog.md`.
- **Verificador de la primera sesión (12-dic, d):** `tools\abrir_panel.bat verificar` lee la telemetría de una sesión y contesta 14 puntos con PASA / FALLA / AVISO / S/D (claves, tipos, cadencia, posición de la cuenta contra la de la estrategia, entradas y cierres, saldo contra operaciones, marca de lo virtual, hora de Nueva York, comisión, tamaños, pausa, límite). Solo lee. Convierte el "no probado" de abajo en una lista que la primera sesión en Sim contesta sola.
- **Tercera revisión adversarial (13-dic, r3):** 11 hallazgos, ninguno alto (ningún camino pierde una operación de una cuenta real ni rompe una restricción dura); 10 corregidos con test y 1 documentado. Lo principal: el hilo que lee NinjaTrader moría si la base seguía ocupada más de una pasada y el panel quedaba congelado sin avisar (ahora no muere y hay un aviso *el panel dejó de leer NinjaTrader*); la marca de lo virtual ya no compara relojes, se toma en cada ejecución de entrada; la estrategia avisa si *Start behavior* no es *Wait until flat*; una operación "real" durante la cual la cuenta figuró plana queda como aviso (se cuenta igual) y el verificador la da por FALLA; el plan del día suma *entró, sin cierre* y *virtual*. Informe y scripts en `docs/experimentos/revisiones/panel_2026-12-13_r3/`. Detalle en `docs/guia/changelog.md`.
- **Quinta revisión adversarial (13-dic, r5):** revisó los arreglos de la r4; 10 hallazgos, ninguno alto, dos regresiones medias arregladas con test: una base llena o dañada volvía a verse como aviso en lugar de *el panel dejó de leer NinjaTrader*, y una entrada real abierta al reactivar pasaba el verificador sin aviso. Además: sin aviso falso de límite al reactivar en Sim, el plan del día ya no da *operó* con una reentrada abierta, la operación de una salida sobrellenada tiene su propio aviso y la primera ejecución de cada clave decide la marca de lo virtual (`NQMaster.cs`, solo telemetría). Dos casos raros quedan documentados. Informe y scripts en `docs/experimentos/revisiones/panel_2026-12-13_r5/`.
- **Tests:** `tests/test_panel.py`, `tests/test_panel_api.py` y `tests/test_telemetry.py`, 172 en total (ingesta, contrato con `NQMaster.cs`, permisos del supervisor, API, forma de la telemetría, verificador). Cada arreglo de la r3 tiene un test que falla si se deshace (43 mutaciones probadas, 43 detectadas).
- **No probado:** el F5 de la telemetría (tampoco las claves nuevas `spos`, `qty`, `q_mom1030`, `q_cpi09`, `hist` ni el estado cada 55 segundos con posición abierta; la marca de lo virtual con *Wait until flat* está razonada sobre la API y hay que verla en Sim activando la estrategia con una posición histórica abierta y una orden de entrada en espera, receta en `docs/guia/panel-local.md`), los scripts de Windows en Windows (el 13-dic se pasaron por PowerShell 7 en Linux: sintaxis sin errores y los pasos que no dependen de Windows corren; ahí apareció y se corrigió que `tools/instalar_en_pc.ps1` se cortaba al copiar un `GoldMaster.cs` que ya no está en la raíz del repo) y una exportación real de NinjaTrader. El supervisor corrió de verdad solo con el motor `claude_code` sobre datos de demostración.

## Dónde mirar

- Datos y comandos: `CLAUDE.md`. Protocolo de validación: `.claude/skills/validacion/SKILL.md`.
- Ideas descartadas: `Conocimiento/Descartado/` y `docs/historia/ifvg-sniper-nt8-project.md`.
- Versiones anteriores del código: `archive/backups/` y `archive/legacy/`.
- Panel local: `docs/guia/panel-local.md`. HELIX (Binance): `binance/README.md`.
