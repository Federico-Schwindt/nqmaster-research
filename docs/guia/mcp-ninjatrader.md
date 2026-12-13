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
