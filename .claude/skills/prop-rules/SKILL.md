---
name: prop-rules
description: Reglas exactas de Lucid Flex 150K y MFFU Rapid EOD 50K tal como las usa RUNBOOK_OPERACION.md y los presets Lucid150K / Mffu50K de NQMaster. Usar al tocar presets, el motor PropCycle, el panel de cuenta, retiros, tamaños por fase o al contestar sobre qué permite cada firma.
---

# Reglas de cuentas prop usadas por NQMaster

Fuente de verdad en código: `PropPreset` y `PropCycle` en `NQMaster.cs` (los bloques `case NQMasterPropPreset.Lucid150K` y `Mffu50K`).
Fuente operativa: `RUNBOOK_OPERACION.md`. Si algo no coincide, manda el código del preset. Reglas verificadas por web en oct-2026; confirmar por escrito antes de comprar. Lo que cambió desde entonces (consistencia de 40 %, precios, Lucid Flex 25K) está en el relevamiento del 12-dic, al final.

## Lucid Flex 150K (preset `Lucid150K`, modelo 0)

| Concepto | Valor |
|---|---|
| Saldo / objetivo de eval | 150.000 / 9.000 de ganancia |
| Drawdown | 4.500 trailing al cierre (EOD). El piso se traba en saldo inicial + 100 cuando la ganancia llega a 4.600 |
| Consistencia en eval | 50%: el mejor día no puede pasar de 50% de la ganancia total, así que el objetivo efectivo sube si hay un día grande. Es lo que asume el preset. Lucid vende hoy 40 % por defecto y 50 % como adicional pago (relevamiento del 12-dic, abajo) |
| DLL | Opcional, apagado al comprar |
| Eval, tamaño | 6 contratos por módulo, stop de ganancia diario 4.050 (0,9 × 50% × objetivo), máximo 100 micros abiertos |
| Fondeada, tamaño | 3 contratos, risk cap $300 por contrato mientras el colchón < 1.687, máximo 40 micros abiertos |
| Consistencia fondeada | Ninguna |
| Retiro | Ganancia ≥ 6.000 (aviso del preset) y 5 días con ganancia ≥ 250 en el ciclo. Se pide min(3.000, 50% de la ganancia), mínimo 500. Se pide después del cierre de las 16:00 ET |
| Pagos | 5 retiros. Después Lucid pasa la cuenta a Live (discrecional) |
| Precio de lista | 285 (cupón ~215) en el preset y en las cifras del plan. Relevamiento del 12-dic (precios de terceros): 323 con límite diario, 379 sin él |
| Límites del hogar | 5 cuentas fondeadas, 10 en total |
| Comisión | MNQ $1,00 ida y vuelta en Lucid, la investigación usa $1,90 |

Modelo en `PropCycle`: Model 0, `Q`=250, `Cap1`=`Cap2`=3000, `NpMax`=5, `Lock`=100.

## MFFU Rapid EOD 50K (preset `Mffu50K`, modelo 2)

| Concepto | Valor |
|---|---|
| Saldo / objetivo de eval | 50.000 / 3.000 |
| Drawdown | 2.000 trailing EOD, piso trabado en inicial + 100 |
| Consistencia en eval | 30% |
| Días mínimos | 4. Si el objetivo se alcanza antes, se deshabilita NQMaster en esa cuenta y se completan los días a mano con 1 MNQ |
| Eval, tamaño | `Contracts` 1 con MOM1030/CPI09 ×8 (`EvalHighWrMultiplier` 8), stop de ganancia diario 800, máximo 30 micros |
| Fondeada, tamaño | 1 contrato forzado, risk cap $300 mientras el colchón < 2.000, máximo 30 micros (MNQ y MGC cuentan juntos) |
| Consistencia fondeada | Ninguna |
| Noticias | Nivel 1 (CPI, NFP, FOMC): sin posiciones ni órdenes ±2 min. `NewsBlackout` queda en true al fondear |
| Retiro | Sin tope tras el colchón de 2.100. El preset pide al llegar a ganancia 4.600 y deja 4.100 en la cuenta (`FundedPayoutAt` 4600) |
| Reparto | 90/10 |
| Límites | 3 cuentas fondeadas máximo (desde el 2026-12-08: 3 sin DLL o 5 con DLL; cómo se combinan no está escrito; relevamiento del 12-dic). Cierre automático ~16:10 ET. Pase automático a Live al llegar a 10.000 de ganancia neta en un día, con revisión del riesgo |
| Límite de precio CME | Deshabilitar las fondeadas si el contrato está a menos de 2% de un límite (no está en el código) |
| Precio de lista | 157 en el preset y en las cifras del plan. Relevamiento del 12-dic: 275 sin límite diario, 200 con él (165 con el código CLUB) |

Variantes: `Mffu50KLadder` (escalera 1→4 contratos, retiro desde 11.600) es opción, no el plan base. El escalón de 2 contratos a 4.000 de colchón exige `PropPreset` Manual.

## Reglas comunes

- Lucid y MFFU permiten bots, y las dos prohíben posiciones opuestas entre cuentas propias. Misma firma = mismo perfil en todas las cuentas y en la misma PC (`HedgeGroup` LUCID / MFFU lo pone el preset).
- Evaluación nueva el día después de cada quiebre. Presupuesto por plaza: retirado el 29-oct (`docs/DECISIONES_2026-10-29.md`, D2; experimento 05).
- El backtest de NinjaTrader no retira ni quiebra cuentas. Para ciclos usar el panel (`CycleSim`) o `research/mine/dash_cycle_ref.py`.
- Apex prohíbe automatización desde 2026-03-01 y Topstep solo permite TopstepX: no usar.
- Si cambia el motor de cuentas, correr `python3 tools/propcycle_test/run_test.py` (tiene que dar 0 diferencias).

## Relevamiento del 2026-12-12 (reglas que cambiaron)

Detalle y nivel de confianza por dato en `research/mine/propfirms_2026-12-12.md`. Lo que cambia cuentas ya hechas:

- **Lucid Flex 25K:** la eval ya no cuesta $89. Lista $76 con límite diario de $600 y $97 sin él; consistencia de **40 %** en la eval con mínimo de 3 días (50 % y 2 días es un adicional pago, ~$83 / ~$104). Fondeada: el día que califica es **$100**; 5 días, 50 % de la ganancia hasta $1.000, mínimo $500, 5 retiros. Los precios salen de terceros: confirmarlos en el checkout.
- **MFFU Rapid 100K y 150K:** la fondeada sigue el drawdown **intradía**, no al cierre. Solo el plan **Rapid EOD** (25K y 50K) es EOD en las dos fases. El plan Rapid a secas (también el de 25K y 50K) sigue el drawdown intradía en la fondeada: el preset `Mffu50K` es para la Rapid EOD 50K.
- **FundedNext Rapid Pro 25K con límite diario:** $44,99 la primera y $54,99 las siguientes; fondeada con topes de $600 (retiros 1 a 3) y $850 (4 y 5), consistencia de 40 % y cuenta que termina en el quinto retiro.
- El experimento 18 (`docs/experimentos/18_reglas_nuevas.md`) midió estas reglas: no conviene cambiar de firma, y el preset `Lucid25K` (también `research/mine/propcycle.py`) pasó a **consistencia 40 %, corte de ganancia de la eval 450 y $97** (variante sin límite diario). Con el adicional de 50 %: `LucidConsistencyPct` 50 (*Lucid Flex: consistencia de la cuenta comprada*) y el preset pasa a 50 % con corte 562,5, la variante que midió el experimento 18. Sin declararlo sigue en 40 % y 450, que es más estricto que la firma y sirve igual.
- **Un preset pisa lo cargado a mano.** `ApplyPreset()` vuelve a escribir `ConsistencyPct`, `EvalProfitStop` y el resto de los valores de la cuenta cada vez que se habilita la estrategia. Cambiar uno de esos valores con el preset puesto no queda. La única excepción es la consistencia de las Lucid Flex, que se declara con `LucidConsistencyPct` (0 = la del preset; 40 o 50) y mueve el corte de la eval a 0,9 × consistencia × objetivo. Para cualquier otro valor hay que pasar a `PropPreset` Manual.
- Los presets `Lucid50K` y `Lucid150K` siguen con 50 %. Con una cuenta de 40 % la estrategia da el objetivo por cumplido antes que la firma: el corte del día del preset deja que un día pese más del 40 % del objetivo (150K: 4.050 contra 3.600; 50K: 1.350 contra 1.200). Para esa cuenta: `LucidConsistencyPct` 40, que deja la consistencia en 40 % y el corte en 3.240 (150K) o 1.080 (50K). Si queda en 0, la estrategia avisa al activarse en eval (`nqm_cons`). Las cifras del plan son las de 50 %; con 40 % la 150K no está medida y la 50K se mide en el experimento 20.
- Las cifras del plan (runbook) usan los precios de octubre y no están recalculadas con los de este relevamiento.
- La variante de Lucid con límite diario es más barata y rinde peor con esta estrategia; FTMO Growth 50K queda como pista condicional hasta verificar sus reglas por tamaño.
