# Evaluaciones de prop firm (simulación con datos reales 2024–26)

> **Nota del 12-dic-2026:** esta tabla es de septiembre (Topstep y cuentas tipo Apex, que ya no se usan). Lo vigente: `docs/ESTADO.md` y los experimentos 12 a 20 en `docs/experimentos/`; el resumen del 18 está acá abajo.
Volver a [[00 - MAPA]] · Reglas: [[Objetivo y reglas]]

## Qué cuenta comprar con las reglas de diciembre de 2026 (experimento 18)

Informe: `docs/experimentos/18_reglas_nuevas.md`. Caja de $1.000, una plaza. Cifras con −35 % de edge, arranques 2020-22 / 2023-26.

- **Sigue siendo Lucid Flex 25K, la variante sin límite diario ($97, consistencia 40 %).** Cobra en 44 días hábiles o menos 42,3 / 42,3 %; la caja se agota 10,2 / 20,6 %; neto mediano a 12 meses 4.336 / 3.288. Con edge completo 66,9 / 60,2 % y 8.395 / 6.929; con edge cero se pierde la caja (−970).
- El preset `Lucid25K` quedó con consistencia 40 % y corte del día de la eval en 450 (antes 50 % y 560).
- **La variante con límite diario ($76) no conviene:** cobra 29,9 / 33,4 %. El límite corta el día en la peor parte y esos días recuperan en promedio entre $137 y $239 antes del cierre.
- **FundedNext Rapid Pro 25K es plata por tiempo:** con el adicional de límite diario cobra antes (55,4 / 46,8 %) pero deja 2.187 / 1.318 de neto. Sin el adicional (experimento 18b) cobra mucho antes (73,8 / 68,4 %) y deja 3.637 / 2.147: sigue debajo del piso en 2023-26 (2.959). Con edge completo 7.202 / 6.037; con edge cero −945. No se adopta.
- **MFFU Rapid EOD 25K y Builder 25K:** no cumplen (la caja se agota en más del 25 % de los caminos).
- **FTMO Growth 50K** (cuota mensual de $119): pista fuerte (63,4 / 60,4 % y neto 8.187 / 6.263 con eval a 2 contratos y −35 %; 16.402 / 13.108 con edge completo; −902 / −892 con edge cero). Sus cifras ya están confirmadas en ftmo.com, pero el modelo usa 2 contratos en la eval y 1 en la fondeada, y FTMO lista como práctica prohibida operar la evaluación distinto que la fondeada. Sin la respuesta escrita del soporte no se considera.
- El cupón de 30 % de Lucid baja mucho el riesgo de quedarse sin caja: 4,0 / 7,1 %.
- **¿Y una cuenta de 50K?** No por ahora: [[Descartado/Cuentas de 50K con las reglas de diciembre (13-dic)]] (experimento 20). La Lucid Flex 50K a $177 con eval a 2 contratos cobra antes (49,8 / 48,9 %) pero se queda sin caja en 33,3 % de los caminos de 2023-26. La FundedNext Flex 50K a $74,99 con eval a 2 contratos es la pista que queda (48,5 / 47,2 %, caja agotada 8,0 / 15,8 %, neto 6.591 / 5.751): depende del precio de promoción y contra la base con cupón agota más la caja (revisión del 13-dic). A 1 contrato y con las reglas nuevas de la firma (precio de lista, cargo de 3,5 %, día sin operar para pedir el retiro) tampoco se sostiene: [[Descartado/FundedNext Flex 50K a 1 contrato con lecturas adversas (13-dic)]] (experimento 21).
- **¿Y poner los $1.000 en una cuenta propia?** No: [[Descartado/Cuenta propia de 1000 sola (12-dic)]] (experimento 19). Con −35 % de edge se queda sin plata en 71,8 / 78,2 % de los caminos; la plaza prop del experimento 12 (reglas viejas), en 6,8 / 15,7 %, y la de hoy, en 10,2 / 20,6 %.

| Cuenta | Tamaño | Aprobación en ≤20 días | Aprobación sin límite | Quema | Días medianos |
|---|---|---|---|---|---|
| Topstep 50K | 1 contrato por módulo | ~12% | **85–86%** | 9% | ~42–47 |
| Apex-type 50K ($2.5k de drawdown) | 1 | ~12% | **90%** | 5% | ~44 |
| 25K ($1.5k / $1.5k) | 1 | ~45% | **82–83%** | 16% | ~18–21 |
| 25K | 2 | 62% | 67% | 32% | 7 |

- **Techo teórico**: la aprobación en 20 días depende del Sharpe (Sharpe 3 → ~66%, 5 → ~80%). Ver [[Lecciones clave]].
- **Ciclo completo en Topstep 50K** (eval, fondeo, retiros y quemas): ~**$1,060 netos por mes por cuenta** (supuesto: $49/mes de eval y $149 de activación).
- **Arriesgar 0.5% por trade** en vez de contratos fijos empeora el resultado (Sharpe 2.61 contra 3.01).

## Apex 25K Full (2026-09-28): MaxPlus con ICT x2 (research/apex25.py)
Reglas: objetivo $1,500 y trailing intradía de $1,500. En la cuenta fondeada (PA):
- Safety net de $26,100; hay que tener $26,600 para pedir un pago.
- Cada pago es de $500 a $1,000, con 5 días de +$100 y consistencia del 50%.
- Máximo 6 pagos.
- Costo: $17.70/mes la evaluación y $90 el PA.

Evaluación, 2 contratos que bajan a 1 con drawdown > $400, en MNQ real:
- A 30 días: 57% de pases y 26% de quemadas.
- Sin límite de tiempo: 70% de pases y 30% de quemadas.
- Mediana: 9 días para pasar.
- Con 1 contrato fijo: 46% / 19% a 30 días.

Ciclo de 12 meses por cuenta (evaluación adaptativa y cuenta fondeada con 1 contrato, repitiendo la evaluación al quemar):
- MNQ real: ~$680/mes netos, ~9 pagos por año, ~3.7 evaluaciones compradas.
- CFD 2024-26: ~$535/mes.

Varias cuentas (MNQ real):
- 3 cuentas: ~$2,050/mes (peor año $1,300/mes).
- 5 cuentas: ~$3,400-3,500/mes.
- Escalonar las entradas cada 10 días sube el 10% peor ($1,341 → $1,573 con 3 cuentas).

## Apex 25K: pasar más rápido (2026-09-29, research/minute_path.py, evalfast.py, life25.py)
El simulador nuevo trabaja minuto a minuto con la ganancia NO realizada, igual que Apex (el drawdown sigue al pico incluyendo trades abiertos). Datos: MaxPlus con ICT x2. En 2026 la evaluación no tiene mínimo de días ni consistencia, y el acceso dura 30 días.

Evaluación, % de pases / quemas en 21 días de mercado, y días hasta tener la cuenta fondeada (repitiendo evaluaciones):

| Tamaño | 2020-23 | 2024-26 CFD | MNQ real | Días a fondeada (real) | Evaluaciones por fondeada |
|---|---|---|---|---|---|
| 1 fijo | 38/13 | 34/24 | 46/25 | 31 | 2.2 |
| 2→1 (DD>$400) | 52/25 | 44/37 | 53/31 | 17 | 1.9 |
| 2 fijo | 53/43 | 45/54 | 56/42 | 11 | 1.8 |
| **4 fijo** | 39/61 | 34/66 | 35/65 | **7** | 2.8 |
| 8 fijo | 29/71 | 27/73 | 29/71 | 5 | 3.4 |
| MOM11 solo x8 (winrate alto / RR bajo) | 36/60 | 40/60 | 43/57 | 12 | 2.4 |

Ciclo de 12 meses por cuenta, neto $/mes (2020-23 / 2024-26 CFD / real), cuenta fondeada con 1 contrato:
- Evaluación con 1 fijo: 376 / 475 / 545.
- Evaluación 2→1: 476 / 530 / 638.
- **Evaluación con 4 fijo: 575 / 616 / 739 (la mejor).**
- Evaluación con 4 fijo y fondeada con 2 contratos: 688 / 602 / 803, pero con más quemas de la fondeada.

Otros resultados:
- Guardar colchón antes de retirar (B = $500-1500) baja las quemas de la fondeada, pero deja 12-25% menos dinero: conviene retirar apenas se pueda.
- Con 4 contratos, la exposición máxima simultánea es de 20 MNQ (el límite de la cuenta es 40).
- Winrate alto con RR bajo no sube la probabilidad de pasar. Sin ventaja por trade, la probabilidad de pasar es ≈ DD / (DD + objetivo) = 50%. Arriesgar más solo cambia la velocidad.

## Ideas probadas y descartadas (2026-09-29)
- **Entradas con orden límite** en los módulos por horario (research/limitentry.py): peores por selección adversa. Por ejemplo, MOM11 real pasa de PF 1.36 a 1.04-1.19.
- **Señales opuestas bloqueadas por conflicto:** solo ~1% de los trades y pierden (PF 0.55-0.89). El filtro de conflictos está bien.
