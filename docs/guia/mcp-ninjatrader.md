# Conector MCP de Claude a NinjaTrader 8 (`ntmcp/`)

> Agregado el 2026-12-13. Probado en la nube con un cliente MCP real por stdio y con `tests/test_ntmcp.py`. **No está probado en Windows con NinjaTrader:** la PC no estaba conectada a la sesión.

Un servidor MCP que corre en la PC de NinjaTrader y le da a Claude (Claude Code o Claude Desktop) **lectura** de lo que NQMaster deja en `Documentos\NinjaTrader 8`. Usa la misma carpeta que el panel local.

## Qué puede y qué no

| Herramienta | Qué lee |
|---|---|
| `estado_cuentas` | Pausa manual y la última foto de cada cuenta: saldo, límite, colchón, modo, preset, posición |
| `operaciones` | Operaciones cerradas de la telemetría (sin las virtuales del historial) |
| `resumen_por_modulo` | Lo operado por módulo contra la referencia de MNQ real 2024-26 |
| `bitacora` | Arranques, entradas, salidas y avisos de los últimos 7 días |
| `barras_exportadas` | Los `export_*.csv` que deja el indicador `BarExporterUTC` |
| `evaluar_activo` | Primer filtro de un activo nuevo: rango diario por año y cuánto pesa el costo de una operación |
| `buscar_en_conocimiento` | Busca en el vault y los docs si una idea ya se probó |

**No puede:** enviar, modificar ni cancelar órdenes, cambiar parámetros, pausar o reanudar, escribir archivos, abrir conexiones de red ni lanzar procesos. Lo fija `tests/test_ntmcp.py` (revisa el código y comprueba que leer no crea ni modifica archivos). Para pausar está el panel; para operar, NinjaTrader.

Por qué solo lectura: las cuentas son de firmas prop con reglas estrictas. Un modelo de lenguaje con permiso para mandar órdenes es un riesgo que no paga nada, porque las entradas ya las decide la estrategia validada.

## Instalación (una vez, después del panel)

```powershell
powershell -ExecutionPolicy Bypass -File "<repo>\tools\instalar_mcp.ps1"
```

Instala el paquete `mcp` en el entorno del panel (`nqpanel\.venv`), prueba el servidor sin cliente (`python -m ntmcp --probar`) y lo registra en Claude Code con `claude mcp add --scope user ninjatrader`. Para Claude Desktop imprime el bloque para `claude_desktop_config.json`.

A mano, en cualquier sistema:

```bash
nqpanel/.venv/bin/pip install -r ntmcp/requirements.txt
claude mcp add --scope user ninjatrader -e PYTHONPATH=<repo> -- <repo>/nqpanel/.venv/bin/python -m ntmcp
```

Si NinjaTrader no está en `Documentos\NinjaTrader 8`, usa la carpeta que anotó el instalador del panel o la variable `NQPANEL_NT_DIR`.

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
