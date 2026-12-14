# Conector MCP de Claude a NinjaTrader 8 (`ntmcp/`)

> Agregado el 2026-12-13 como solo lectura. El mismo día se le agregaron herramientas que operan, a pedido de Federico (que dio autorización completa). Probado en la nube con un cliente MCP real por stdio y con `tests/test_ntmcp.py`, que usa un NinjaTrader simulado que toma los archivos de órdenes y responde. **No está probado en Windows con NinjaTrader:** la PC no estaba conectada a la sesión. La primera prueba real va en una cuenta Sim (ver más abajo).

Un servidor MCP que corre en la PC de NinjaTrader y conecta a Claude (Claude Code o Claude Desktop) con `Documentos\NinjaTrader 8`, la misma carpeta que usa el panel local. No instala nada dentro de NinjaTrader: las órdenes van por la interfaz oficial de archivos de NT8 (ATI).

## Herramientas

**Lectura** (no cambian nada):

| Herramienta | Qué hace |
|---|---|
| `estado_cuentas` | Pausa manual y la última foto de cada cuenta: saldo, límite, colchón, modo, preset, posición, instrumento |
| `posiciones` | Posiciones de todas las cuentas según la ATI, estado de las conexiones y los archivos de posición cruzada de NQMaster |
| `operaciones` | Operaciones cerradas de la telemetría (sin las virtuales del historial) |
| `resumen_por_modulo` | Lo operado por módulo contra la referencia de MNQ real 2024-26 |
| `bitacora` | Arranques, entradas, salidas y avisos de los últimos 7 días |
| `plan_del_dia` | Setups de NQMaster con su ventana horaria, si hoy hay FOMC, CPI u otra noticia, y las próximas fechas |
| `reglas_prop` | Reglas de Lucid Flex 150K y MFFU Rapid EOD 50K tal como las usa el runbook |
| `barras_exportadas` / `evaluar_activo` | Los `export_*.csv` de `BarExporterUTC` y el primer filtro de costo de un activo nuevo |
| `buscar_en_conocimiento` | Busca en el vault y los docs si una idea ya se probó |
| `ajustes_y_auditoria` | Topes vigentes, órdenes enviadas hoy y las últimas acciones registradas |

**Operación** (escriben; las que mandan órdenes piden `confirmar=true`):

| Herramienta | Qué hace |
|---|---|
| `colocar_orden` | Orden MARKET, LIMIT, STOPMARKET o STOPLIMIT. Con MARKET puede poner un stop y un objetivo (par OCO) al precio de llenado |
| `proteger_posicion` | Stop y/o objetivo (OCO) para una posición abierta que no maneja NQMaster |
| `modificar_orden` / `cancelar_orden` / `cancelar_mis_ordenes` | Solo órdenes que puso este servidor (id `ntmcp-…`); nunca las de NQMaster |
| `cerrar_posicion` | `CLOSEPOSITION`: cierra la posición de una cuenta y cancela sus órdenes de ese instrumento |
| `aplanar_todo` | Botón de pánico: crea la pausa de NQMaster y manda `FLATTENEVERYTHING` (todas las cuentas conectadas) |
| `pausar_nqmaster` / `reanudar_nqmaster` | Crea o borra `pause_trading.txt`, igual que el botón del panel. Reanudar pide confirmación |

**Procesos** (comandos fijos, sin shell): `correr_tests` (tests del repo), `verificar_sesion` (`python -m nqpanel verificar`) y `chequear_paridad` (`research/mine/parity_check.py` sobre un export del Strategy Analyzer; necesita los datos de investigación restaurados).

## Cómo opera y qué lo frena

- **Vista previa y confirmación.** Toda herramienta que manda una orden devuelve primero la línea OIF exacta, los chequeos y los avisos sin enviar nada. Claude tiene que mostrarla y solo envía con `confirmar=true` después de tu OK. `colocar_orden` y `proteger_posicion` piden además el `codigo` de esa vista previa: si cambia cualquier dato (cantidad, precio, contrato), el código no coincide y la orden se rechaza sin enviarse. Claude Code además pide permiso por cada llamada, salvo que lo autorices para siempre.
- **Topes en `%USERPROFILE%\.ntmcp\config.json`.** Los editás vos a mano; ninguna herramienta del MCP puede escribir ese archivo, así que Claude no puede ampliar sus propios permisos. Valores por defecto:

  | Clave | Por defecto | Para qué |
  |---|---|---|
  | `ordenes_habilitadas` | `true` | Interruptor general de las órdenes nuevas. Cerrar y aplanar funcionan igual |
  | `cuentas_permitidas` | `["Sim*"]` | **Solo cuentas Sim hasta que lo pruebes.** Para una cuenta real agregá su nombre (`Account.Name`), por ejemplo `["Sim*", "LFE0123456"]`, o `"*"` para todas |
  | `instrumentos_permitidos` | MNQ, NQ, MES, ES, MYM, YM, M2K, RTY, MGC, GC | Raíces aceptadas |
  | `max_contratos_por_orden` | 2 | |
  | `max_posicion_por_cuenta` | 4 | Contratos abiertos por cuenta y familia (MNQ y NQ son la misma) |
  | `max_ordenes_por_dia` | 30 | Freno contra un bucle de reintentos |
  | `bloquear_coberturas` | `true` | Rechaza abrir una posición opuesta a la de otra cuenta (Lucid y MFFU lo prohíben) |
  | `permitir_otros_instrumentos_con_nqmaster` | `false` | Ver abajo |
  | `espera_consumo_s` / `espera_estado_s` | 5 / 10 | Cuánto espera a que NinjaTrader tome el archivo y responda el estado |

- **Nunca NQ/MNQ donde corre NQMaster.** Si la cuenta tiene telemetría de los últimos 10 minutos o un archivo de posición cruzada de los últimos 3, la orden se rechaza. NQMaster compara la posición de la cuenta con la suya y, si difieren 2 barras, cierra todo y se detiene (guarda de sincronía). Otros instrumentos en esa cuenta también se rechazan, salvo que lo habilites.
- **Coberturas entre cuentas.** Mira las posiciones que publica la ATI de todas las cuentas y los archivos `nqmaster_positions\*_NQ.txt` que escribe NQMaster cada minuto. Sin datos de outgoing el chequeo queda incompleto y lo avisa.
- **Sin órdenes viejas.** Si NinjaTrader no toma el archivo en `espera_consumo_s`, el servidor lo saca de `incoming`; si no, se ejecutaría al prender la ATI horas después. Al enviar, también borra archivos propios olvidados de más de 30 s.
- **Protección solo con la entrada llena.** El stop y el objetivo de `colocar_orden` se mandan cuando `outgoing` muestra la entrada `FILLED`, con el precio de llenado. Si no se llena a tiempo, no pone salidas (dejarían una posición al revés) y avisa que la posición está sin stop.
- **Cerrar y aplanar valen en cualquier cuenta**, aunque no esté en `cuentas_permitidas`: reducen riesgo. Si NQMaster corre ahí, se detiene por la guarda de sincronía y hay que volver a habilitarlo.
- **Auditoría.** Cada envío queda en `%USERPROFILE%\.ntmcp\auditoria.jsonl` (hora, herramienta, líneas OIF y resultado). `ajustes_y_auditoria` la muestra.
- **Lo que no hace:** no cambia parámetros de NQMaster (se cambian en NinjaTrader), no cambia los topes, no abre conexiones de red y no corre comandos arbitrarios.

## Instalación (una vez, después del panel)

```powershell
powershell -ExecutionPolicy Bypass -File "<repo>\tools\instalar_mcp.ps1"
```

Instala el paquete `mcp` en el entorno del panel (`nqpanel\.venv`), crea `%USERPROFILE%\.ntmcp\config.json` con los valores por defecto si no existe, prueba el servidor sin cliente (`python -m ntmcp --probar`) y lo registra en Claude Code con `claude mcp add --scope user ninjatrader`. Para Claude Desktop imprime el bloque para `claude_desktop_config.json`.

Para que las órdenes lleguen, **prendé la ATI en NinjaTrader:** *Control Center > Tools > Tools > Options (Settings en versiones nuevas) > Automated trading interface > AT Interface*. NinjaTrader toma los archivos de `Documentos\NinjaTrader 8\incoming` y responde en `outgoing` (esa carpeta se vacía al reiniciar NinjaTrader). Con la ATI prendida, cualquier programa de la PC que escriba un archivo ahí puede operar: dejala apagada si no vas a usar las órdenes del MCP.

A mano, en cualquier sistema:

```bash
nqpanel/.venv/bin/pip install -r ntmcp/requirements.txt
claude mcp add --scope user ninjatrader -e PYTHONPATH=<repo> -- <repo>/nqpanel/.venv/bin/python -m ntmcp
```

Si NinjaTrader no está en `Documentos\NinjaTrader 8`, usa la carpeta que anotó el instalador del panel o la variable `NQPANEL_NT_DIR`.

## Primera prueba (en Sim, antes de habilitar una cuenta real)

1. NinjaTrader abierto, conexión de datos activa, ATI prendida, sin NQMaster en `Sim101`.
2. Pedile a Claude: «comprá 1 MNQ en Sim101 con stop de 20 puntos». Revisá la vista previa y aprobala.
3. Comprobá en NinjaTrader: la orden en la pestaña *Orders*, la posición en *Positions* y el stop trabajando. En `outgoing` tiene que aparecer `ntmcp-….txt` con `FILLED`.
4. «Cerrá la posición de Sim101». Comprobá que queda plana y sin órdenes.
5. Si algo de esto falla (por ejemplo, NinjaTrader pide el instrumento con la bolsa, `MNQ 03-27 Globex`), anotá el mensaje del log de NinjaTrader y no habilites cuentas reales hasta corregirlo.

## Probar otro activo

1. En NinjaTrader abrí un gráfico de 1 minuto del contrato (por ejemplo `MYM 03-27` o `M2K 03-27`): *Merge back adjusted*, horario *CME US Index Futures ETH*, la mayor cantidad de días que dé tu proveedor de datos.
2. Agregá el indicador `BarExporterUTC` y esperá a que cargue. Deja `export_<instrumento>_<período>.csv` en la carpeta de NinjaTrader.
3. Pedile a Claude `evaluar_activo` sobre ese archivo. Si el costo de una operación pesa mucho más que en MNQ (0,4-0,5 % del rango diario), los módulos de NQMaster no van a dejar nada ahí: así fallaron el euro, la plata y el petróleo.
4. Si pasa ese filtro, el archivo se convierte al formato de la investigación con `research/prep_nt.py` y se prueba con el protocolo de siempre (IS, C24, REAL, sin re-optimizar). Ese paso no lo hace el MCP.

## Por qué no uno de GitHub (relevamiento del 2026-12-13)

No hay un MCP oficial para NinjaTrader 8 de escritorio. El MCP de NinjaTrader (`docs.ninjatrader.com/mcp`) habla con la API de Tradovate, no con NT8, y puede mandar órdenes. Los de GitHub (`tbraman-dev/nt8-mcp`, `WelokkDev/ninjatrader-mcp`, `eman007/cli-nt-bridge` y otros más chicos) necesitan compilar un AddOn ajeno dentro de NT8:

- Un AddOn corre con confianza total dentro de NT8 y puede enviar órdenes a cualquier cuenta, diga lo que diga su lista de herramientas.
- NT compila todo `bin\Custom` junto: un error en un archivo ajeno bloquea el F5 de `NQMaster.cs`.
- Varios abren un puerto HTTP local sin token, que cualquier página web abierta en la misma PC puede alcanzar.

El más completo es `tbraman-dev/nt8-mcp`: corre backtests sin abrir el Strategy Analyzer, usando partes internas de NT8. Si alguna vez lo querés, va en otra instalación o en una máquina virtual con solo Sim, nunca en la PC de las cuentas fondeadas. NinjaTrader no ofrece una forma soportada de correr el Strategy Analyzer desde afuera.

## De dónde sacar velas de otros activos

- **NinjaTrader mismo:** los servidores históricos dan minuto de futuros desde hace muchos años según el soporte (confirmalo contrato por contrato). Los micros existen desde mayo de 2019 y el Russell cotiza en CME desde 2017. `BarExporterUTC` o *Tools > Historical Data > Export* lo bajan en el mismo formato (UTC, hora de cierre de la barra).
- **Dukascopy (gratis):** CFD del Dow desde 2011 y del Russell desde agosto de 2018; sirve para IS y C24, no para REAL.
- **FirstRate Data (pago):** ES, YM y RTY desde 2008, en hora de Nueva York con la hora de apertura de la barra (al revés que NinjaTrader).

**Antes de bajar nada, la cuenta del costo:** con 1 tick por lado + $1,90, el costo de una operación contra el rango diario en dólares de un contrato da, aproximadamente:

| Micro | Rango diario típico | Rango en USD por contrato | Costo por operación | Costo / rango |
|---|---|---|---|---|
| MNQ | ~300-350 puntos × $2 | ~$650 | ~$2,90 | ~0,4-0,5 % |
| MES | ~45-70 puntos × $5 | ~$230-360 | ~$4,40 | ~1,2-2,0 % (medido) |
| MYM | ~400 puntos × $0,50 | ~$200 | ~$2,90 | ~1,5 % (estimado) |
| M2K | ~30-35 puntos × $5 | ~$165 | ~$2,90 | ~1,7 % (estimado) |

El S&P (MES) ya falló con estos módulos con ese peso de costo. El Dow y el Russell están en la misma zona y además se mueven parecido al Nasdaq. `evaluar_activo` mide el número real con tus datos exportados.
