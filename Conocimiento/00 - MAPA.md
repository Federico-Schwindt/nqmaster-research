# 🗺️ MAPA DEL PROYECTO: Trading algorítmico NQ + Oro (NinjaTrader 8)

> Punto de entrada. Todo el conocimiento del proyecto, cómo avanzamos y el estado actual.
> Vista visual: abrir **[[Mapa.canvas]]**.

## Estado actual (13-dic-2026)
> El estado vigente, con cifras y fechas, está en `docs/ESTADO.md` (fuera del vault). Este bloque es un resumen; si no coinciden, vale ese archivo.

- Estrategia: **[[NQMaster]]**, una sola estrategia que opera **solo NQ / MNQ** en 1 minuto con unos 20 módulos. El oro (GoldMaster) quedó archivado y no se usa.
- Perfil activo: **Ultra** con los cuatro módulos de seis años (el set `ultra_d4`). Paridad con NinjaTrader: ver [[Resultados NinjaTrader]].
- Primera cuenta con caja de $1.000: **Lucid Flex 25K sin límite diario**, 1 contrato en eval y en fondeada (experimentos 12, 18 y 20). Ver [[Evaluaciones prop firm]].
- Apex y Topstep quedaron fuera (prohíben la automatización o exigen su plataforma).
- Panel local en la PC de NinjaTrader (`nqpanel/`, guía `docs/guia/panel-local.md`): lee la telemetría de la estrategia; no manda órdenes.
- Próximo paso: F5 del `NQMaster.cs` nuevo, paridad en el Strategy Analyzer y una sesión en Sim con el verificador (`tools\abrir_panel.bat verificar`). Ver [[Proximos pasos]].
- Cifras del 28-sep (MNQ + oro, perfil MaxSharpe): quedaron en [[Resultados NinjaTrader]] y en [[Cronologia]] como historia; ya no describen lo que se opera.

## Proceso
- [[Objetivo y reglas]]: qué busca Federico y las reglas de la prop firm
- [[Cronologia]]: cómo avanzamos, versión por versión
- [[Metodologia]]: cómo se valida (y los errores que encontramos)
- [[Datos]]: fuentes, exportaciones y conversiones
- [[Lecciones clave]]

## Lo que funciona (módulos del portafolio)
| Módulo | Idea | Nota |
|---|---|---|
| ORB60 | Ruptura del rango de 60 min en días de retroceso, a favor de la tendencia | [[ORB60 Pullback Day]] |
| MSEQ | Secuencia de momentum en 5 min, días alcistas | [[MSEQ Momentum Sequence]] |
| CRT11 | Candle Range Theory: vela de 11:00 contra la de 10:00 | [[CRT11]] |
| MOM11 | Momentum a las 11:00 con filtro VWAP | [[MOM11]] |
| MOM13 / MOM1030 / ON07 / REV06 | Momentum o reversión por horario | [[Modulos por horario]] |
| LON | Ruptura de Londres + FVG | [[LON London FVG]] |
| ICT | Barrido + CISD en la apertura de NY | [[ICT Open]] |
| GOLD | ORB30 del oro a favor de la tendencia | [[GOLD ORB30]] |
| Guard | FOMC, objetivo de la eval, drawdown | [[Account Guard]] |

## Plan de ingresos
- [[Descartado/Bucle mejorar todo (19-oct noche)]]: 7 líneas (drawdown, más trades, bitcoin, oro 16 años, noticias, perturbación, cimientos), 0 cambios al edge, hallazgo del reloj
- [[Descartado/Router de contexto y escalera de cuentas (12-dic)]]: modelo que elige operaciones por contexto del día (falla los 4 criterios en 2023-26) y escalera de cuentas con $1.000 (no confirma)
- [[Descartado/Cuenta propia de 1000 sola (12-dic)]]: los $1.000 en una cuenta propia de futuros en vez de evals; se queda sin plata en más del 70 % de los caminos con −35 % de edge
- [[Descartado/Modulo de dia de NFP (12-dic)]]: fade del movimiento de las 08:30 en días de NFP con fechas oficiales del BLS; falla C24, REAL y 2015-19
- [[Descartado/Cuentas de 50K con las reglas de diciembre (13-dic)]]: Lucid Flex 50K, MFFU Rapid EOD 50K y FundedNext Flex 50K contra la Lucid Flex 25K; la elegida por la regla se queda sin caja en 33,3 % de los caminos de 2023-26
- [[Descartado/FundedNext Flex 50K a 1 contrato con lecturas adversas (13-dic)]]: con precio de lista, cargo de 3,5 % y día sin operar gana en robustez pero con edge cero pierde $994 contra $970 de la base (experimento 21)
- [[Descartado/Cuentas escalonadas en el plan de Lucid 150K (13-dic)]]: tamaños o retiros distintos por cuenta bajan las compras el mismo día pero no las rachas negativas de la historia contigua (experimento 22)
- [[Descartado/Cambios del plan de campaña con precios de diciembre (13-dic)]]: con precios y reglas de diciembre el plan rinde menos; 5 MFFU con límite diario no es robusto y la eval de Lucid tras el 4.º retiro pierde con −35 % (experimento 24)
- [[Descartado/Módulos distintos por firma en el plan de campaña (13-dic)]]: Lucid y MFFU con módulos distintos a 1× no bajan las rachas negativas; separarlas más deja a las MFFU sin producir (experimento 23)
- [[Plan 2026-2027 (19-oct)]]: default 2027 (Ultra + 6 años durables), cuentas grandes vs 25K de Lucid, alarmas trimestrales; descarte [[Descartado/Lote 9 WR alto RR negativo (19-oct)]]
- [[Plan 250-300 por dia (17-oct)]]: $ por contrato y por conjunto de cuentas, escalera de tamaño para $200/día por cuenta; descartes en [[Descartado/Lote 8 y re-entradas (17-oct)]] y [[Descartado/RR negativo (19-oct)]]

## Lo que NO funciona (descartado con datos)
- [[IFVG y SMC]] · [[ICT Sniper y PO3]] · [[Estrategias TradingView]] · [[Order flow y perfil de volumen]]
- [[Oro por horario]] · [[Filtros y optimizaciones rechazadas]] · [[Machine learning]]
- [[Descartado/Ideas públicas ORB de Zarattini, ciclo FOMC y compra nocturna (13-dic)]]: las tres ideas con evidencia pública que faltaban, con las reglas del paper; ninguna pasa (experimento 25)
- [[Campaña y cuenta, programa 5A-5F (27-oct a 4-nov)]]: tamaño de eval, retiro, presupuesto, pausas, contratos por volatilidad, partición de módulos entre plazas

## Resultados
- [[Resultados NinjaTrader]]: validación real
- [[Evaluaciones prop firm]]: tasas de aprobación y dinero por mes

## Oro (5-oct-2026)
- [[GoldMaster (oro)]]: estrategia propia para MGC. Perfil WinRate: WR 70%, PF 1,99 en MGC real 2024-26 (0,3 trades/día). Perfil Robust: PF 1,37 y positivo en 16 años.
- [[Prop con 1 contrato]]: modo Eval / Funded de NQMaster (colchón, stop diario, ATR al empezar). Aprobación 78% → 89% en MNQ real; fondeadas quemadas 44% → 25%.

## Perfil final (6-oct-2026)
- [[Perfil final 6-oct (50K, 2 contratos)]]: Lucid 50K, NQMaster Ultra ampliado + GoldMaster Robust, 2 contratos. ~$1.314/mes por cuenta (promedio de 9 pruebas), evaluación 48% en ~9 días o modo pasar fácil 62% en ~15 días.
- [[Plan 150K y modulos nocturnos (7-oct)]]: con el límite de 5 fondeadas de Lucid, la 150K (6 / 3 contratos) deja ~$2.168/mes por cuenta. Además, NF05, LF06 y LF0430 revierten la madrugada. 5 × 150K: ~$9.800-12.500/mes.
