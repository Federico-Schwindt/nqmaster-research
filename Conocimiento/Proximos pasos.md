# Próximos pasos
Volver a [[00 - MAPA]]

Actualizado el 12-dic-2026. La lista larga y el porqué de cada paso están en `docs/ESTADO.md` ("Siguiente paso") y en `RUNBOOK_OPERACION.md`.

- [ ] **F5 en NinjaTrader** con el `NQMaster.cs` actual (trae la telemetría del panel). Si da error, copiar el texto.
- [ ] **Strategy Analyzer** Off, 2024 → hoy, y `parity_check.py` contra la investigación.
- [ ] **Instalar el panel local**: `tools\instalar_panel.ps1` (`docs/guia/panel-local.md`).
- [ ] **Una sesión completa en Sim101** con el panel abierto: tiene que aparecer la cuenta, el *Plan del día* y las operaciones.
- [ ] **Simulacros del runbook** antes de comprar cuentas (desconexión, dos cuentas, deshabilitar con posición abierta).
- [ ] **Confirmar con Lucid antes de pagar**: que la Flex 25K **sin límite diario** cueste $97 (o $67,90 con el cupón de 30 %) y tenga consistencia de 40 % con 3 días mínimo; que el día que califica en la fondeada sea de $100; y que permita varias cuentas con la misma estrategia automática. La variante con límite diario ($76) es más barata y rinde peor (experimento 18).
- [ ] **Primera eval**: Lucid Flex 25K sin límite diario, preset `Lucid25K` (consistencia 40 %, corte del día en 450), 1 contrato. Si se compra el adicional de 50 %: `ConsistencyPct` 50 y `EvalProfitStop` 560 a mano.
- [ ] **Verificar FTMO Growth 50K** en su configurador (detrás del login): objetivo, drawdown, días que califican, mínimo y tope de retiro, cuota mensual. En el experimento 18 sale muy por encima, pero con reglas inferidas.

## Ya no vale (notas viejas)
- ~~Eval de Topstep 50K~~: Topstep exige su plataforma para cuentas nuevas. Apex prohíbe la automatización.
- ~~Gráfico MGC con el perfil Gold~~: el oro está retirado.
- ~~Entradas con orden límite~~: probado, pierde entre 26 y 62 % de las señales.
- ~~Otros mercados (MCL, 6E, ZN)~~: petróleo, euro, plata y S&P probados y descartados; ZN sin datos.
- ~~Apagado automático de módulos por mala racha~~: probado, empeora.
