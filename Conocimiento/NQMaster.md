# NQMaster: la estrategia
Volver a [[00 - MAPA]]

Archivo: `NQMaster.cs` (fuente única; se compila con F5 en NinjaTrader 8). Estado al día: `docs/ESTADO.md`. Operación diaria: `RUNBOOK_OPERACION.md`.

## Configuración (actualizada el 12-dic-2026)
| Gráfico | Profile | Parámetros |
|---|---|---|
| MNQ 1 min (ETH) | **Ultra** (el default) | Elegir el preset de la cuenta en *Prop preset* y la fase (Eval / Funded): el preset completa objetivo, drawdown, topes y contratos. *No operar los días de FOMC* encendido |

- Solo NQ/MNQ. El oro (GoldMaster, perfil Gold) está retirado: `archive/legacy/`.
- Primera cuenta con una caja de $1.000: Lucid Flex 25K sin límite diario, preset `Lucid25K` (consistencia 40 %, corte del día de la eval en 450), 1 contrato en eval y en fondeada, retiro a $1.000 (experimentos 12, 12b, 15, 16 y 18).
- Plan de ingreso: 5 × Lucid Flex 150K (`Lucid150K`) + 3 × MFFU Rapid EOD 50K (`Mffu50K`). El preset `Lucid150K` asume consistencia 50 %; Lucid vende hoy 40 % por defecto: la cuenta comprada se declara en *Lucid Flex: consistencia de la cuenta comprada* (avisos del 12-dic en `RUNBOOK_OPERACION.md`).

## Perfiles
- **Ultra**: los 23 módulos. Cada uno entra solo si se da su condición en su ventana; en un día típico operan unos 5. Reglas: `docs/guia/modulos.md`. En el panel local, pantalla *Plan del día*.
- **UltraQ**: Ultra sin ON07, LON, ICT, SO04, RV11, ORFAIL y CAM3. Más winrate, menos ingreso.
- **WR70Plus**: ~70 % de winrate, 12-40 % menos de ingreso según el período.
- **Durable**: los seis módulos que aguantaron 16 años de futuros reales (ORB60, ORB90, MSEQS, CRT11, VOLB, NF05). Defensivo.
- **Custom**: interruptores a mano.

## Detalles técnicos
- Órdenes managed, una señal por módulo. No opera en contra de una posición abierta.
- Agrega por su cuenta una serie de 5 minutos (para MSEQ e ICT).
- Motor de ciclo de cuenta (`PropCycle`), guarda entre cuentas, monitor de borde, telemetría para el panel local (`docs/guia/panel-local.md`).

Los perfiles `MaxSharpe`, `WinRate70` y `Gold` que citan las notas viejas de este vault ya no existen.

Resultados: [[Resultados NinjaTrader]]. Estrategias anteriores: [[Estrategias legacy]].
