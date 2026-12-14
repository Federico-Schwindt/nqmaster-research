# Próximos pasos
Volver a [[00 - MAPA]]

Actualizado el 13-dic-2026. La lista larga y el porqué de cada paso están en `docs/ESTADO.md` ("Siguiente paso") y en `RUNBOOK_OPERACION.md`.

- [ ] **F5 en NinjaTrader** con el `NQMaster.cs` actual (trae la telemetría del panel). Si da error, copiar el texto.
- [ ] **Strategy Analyzer** Off, 2024 → hoy, y `parity_check.py` contra la investigación.
- [ ] **Instalar el panel local**: `tools\instalar_panel.ps1` (`docs/guia/panel-local.md`).
- [ ] **Una sesión completa en Sim101** con el panel abierto: tiene que aparecer la cuenta, el *Plan del día* y las operaciones.
- [ ] **En esa sesión, *Start behavior* en *Wait until flat*** (grupo *Setup* de la estrategia). Con otro valor la estrategia avisa `Start behavior is ..., not 'Wait until flat'` y el panel puede marcar como virtual una posición que sí está en la cuenta.
- [ ] **La prueba que falta de la marca de lo virtual**: activar la estrategia con una posición histórica abierta y una orden de entrada en espera, y mirar qué anota el panel cuando esa orden se ejecuta. Receta paso a paso en `docs/guia/panel-local.md` ("La prueba que falta de la marca de lo virtual").
- [ ] **Verificar esa sesión**: `tools\abrir_panel.bat verificar`. Contesta 14 puntos con PASA / FALLA / AVISO; no comprar una cuenta con alguna FALLA (sobre todo *Hora de Nueva York* y *Marca de lo virtual*). Probar también Pausar / Reanudar para que ese punto no quede en S/D.
- [ ] **Simulacros del runbook** antes de comprar cuentas (desconexión, dos cuentas, deshabilitar con posición abierta).
- [ ] **Confirmar con Lucid antes de pagar**: que la Flex 25K **sin límite diario** cueste $97 (o $67,90 con el cupón de 30 %) y tenga consistencia de 40 % con 3 días mínimo; que el día que califica en la fondeada sea de $100; y que permita varias cuentas con la misma estrategia automática. La variante con límite diario ($76) es más barata y rinde peor (experimento 18).
- [ ] **Primera eval**: Lucid Flex 25K sin límite diario, preset `Lucid25K` (consistencia 40 %, corte del día en 450), 1 contrato. Si se compra el adicional de 50 %, poner *Lucid Flex: consistencia de la cuenta comprada* en 50 (el preset pasa a 50 % y corte 562,5); sin declararlo sigue en 40 % y 450, más estricto que la firma. Cargar `ConsistencyPct` a mano con el preset puesto no queda: el preset lo vuelve a escribir al habilitar.
- [ ] **No comprar una cuenta de 50K como primera cuenta** (experimento 20): la Lucid Flex 50K a $177 se queda sin caja en 33,3 % de los caminos de 2023-26 con −35 % de edge; la MFFU Rapid EOD 50K cobra tarde. La FundedNext Flex 50K a 1 contrato tampoco se sostiene con las lecturas adversas (experimento 21): con el precio de lista pierde más caja que la base con edge cero. Solo vale la pena mirarla otra vez si el cupón FNFLEX sigue en el checkout, y antes habría que preguntar por escrito cuántas evals seguidas se pueden comprar sin caer en "account rolling".
- [ ] **Preguntar a Lucid y a FundedNext si el 50 % del retiro es de la ganancia del ciclo o del saldo** (la fuente solo da el ejemplo del primer retiro). Leído como del ciclo, el neto mediano con −35 % baja un tercio en las dos firmas (revisión del experimento 20, hallazgo 3). No cambia el veredicto, pero sí cuánto deja cada cuenta.
- [ ] **Preguntar a MFFU por escrito** (experimento 24): si el límite diario de la Rapid EOD 50K con DLL rige también en la eval y cómo se dispara (al tocar o al cierre), y cómo se combinan los topes de 3 fondeadas sin DLL y 5 con DLL (¿se pueden tener 3 sin DLL más 2 con DLL?). Sin esas respuestas el plan queda en 3 MFFU sin DLL.
- [ ] **Decidir si se prueba una pata larga fija de NQ como cobertura** (explorador de la ronda 9, `docs/experimentos/revisiones/ideas_2026-12-13_r9/informe.md`): en IS baja las ventanas negativas de 60 días de 11,0 a 7,3 % sin bajar el ingreso, pero baja el Sharpe diario, así que la regla 3 del protocolo la rechaza por construcción, y en `NQMaster.cs` choca con los cortos (posición neta única). Probarla exige que aceptes juzgarla por las ventanas de 60 días y, si pasa, un cambio grande en la estrategia.
- [ ] **FTMO Growth 50K: preguntar por escrito al soporte** si operar la evaluación a 2 contratos y la fondeada a 1 cae en la práctica prohibida de "evaluación distinta de la fondeada". Las cifras (objetivo, drawdown, cuota, retiros) ya se confirmaron en ftmo.com el 12-dic (`research/mine/propfirms_ftmo_2026-12-12.md`); sin esa respuesta la cuenta no se puede considerar. De paso, mirar el precio y el código de 30 % en el configurador.

## Ya no vale (notas viejas)
- ~~Eval de Topstep 50K~~: Topstep exige su plataforma para cuentas nuevas. Apex prohíbe la automatización.
- ~~Gráfico MGC con el perfil Gold~~: el oro está retirado.
- ~~Entradas con orden límite~~: probado, pierde entre 26 y 62 % de las señales.
- ~~Otros mercados (MCL, 6E, ZN)~~: petróleo, euro, plata y S&P probados y descartados; ZN sin datos.
- ~~Apagado automático de módulos por mala racha~~: probado, empeora.
- ~~Tamaños o retiros distintos por cuenta en el plan de Lucid 150K~~: experimento 22, los cinco vectores probados bajan las compras el mismo día pero no las rachas negativas.
- ~~Comprar la eval de Lucid después del 4.º retiro~~: experimento 24, pierde en la historia contigua de 2023-26 con −35 %.
- ~~Módulos distintos por firma (Lucid y MFFU) a 1×~~: experimento 23, las rachas negativas no bajan; separar más deja a las MFFU sin producir.
