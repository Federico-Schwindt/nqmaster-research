# Próximos pasos
Volver a [[00 - MAPA]]

Actualizado el 12-dic-2026. La lista larga y el porqué de cada paso están en `docs/ESTADO.md` ("Siguiente paso") y en `RUNBOOK_OPERACION.md`.

- [ ] **F5 en NinjaTrader** con el `NQMaster.cs` actual (trae la telemetría del panel). Si da error, copiar el texto.
- [ ] **Strategy Analyzer** Off, 2024 → hoy, y `parity_check.py` contra la investigación.
- [ ] **Instalar el panel local**: `tools\instalar_panel.ps1` (`docs/guia/panel-local.md`).
- [ ] **Una sesión completa en Sim101** con el panel abierto: tiene que aparecer la cuenta, el *Plan del día* y las operaciones.
- [ ] **Simulacros del runbook** antes de comprar cuentas (desconexión, dos cuentas, deshabilitar con posición abierta).
- [ ] **Confirmar con Lucid antes de pagar**: precio de la eval Flex 25K (el plan supone $89; a $119 o más la caja de $1.000 se agota mucho más seguido, experimento 12b), mínimo del día que califica y varias cuentas con la misma estrategia automática.
- [ ] **Primera eval**: Lucid Flex 25K, preset `Lucid25K`, 1 contrato.

## Ya no vale (notas viejas)
- ~~Eval de Topstep 50K~~: Topstep exige su plataforma para cuentas nuevas. Apex prohíbe la automatización.
- ~~Gráfico MGC con el perfil Gold~~: el oro está retirado.
- ~~Entradas con orden límite~~: probado, pierde entre 26 y 62 % de las señales.
- ~~Otros mercados (MCL, 6E, ZN)~~: petróleo, euro, plata y S&P probados y descartados; ZN sin datos.
- ~~Apagado automático de módulos por mala racha~~: probado, empeora.
