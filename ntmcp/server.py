"""Servidor MCP de solo lectura hacia NinjaTrader 8.

    python -m ntmcp            # transporte stdio (lo lanza Claude Code o Claude Desktop)
    python -m ntmcp --probar   # imprime el estado sin cliente MCP, para comprobar la instalación

Herramientas: todas leen. Ninguna envía, modifica o cancela órdenes, cambia parámetros de la estrategia,
crea o borra el archivo de pausa, abre conexiones de red o lanza procesos (tests/test_ntmcp.py).
"""
from __future__ import annotations

import json
import sys

from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations

from . import lectura as L

INSTRUCTIONS = (
    "Conexión de solo lectura a la carpeta de NinjaTrader 8 donde corre NQMaster. Sirve para ver el estado de las cuentas, "
    "las operaciones y avisos de la estrategia, las barras exportadas con BarExporterUTC (para evaluar otros activos) y para "
    "buscar en el conocimiento del repo si una idea ya se probó. No puede operar ni cambiar nada: si el usuario pide una orden, "
    "un cambio de parámetros o pausar, decile que lo haga en NinjaTrader o en el panel local."
)
RO = ToolAnnotations(read_only_hint=True, destructive_hint=False, idempotent_hint=True, open_world_hint=False)

mcp = MCPServer(name="ninjatrader-nqmaster", instructions=INSTRUCTIONS)


@mcp.tool(annotations=RO)
def estado_cuentas() -> dict:
    """Carpeta de NinjaTrader, pausa manual y la última foto de cada cuenta (saldo, límite, colchón, modo, preset, posición)."""
    return L.estado()


@mcp.tool(annotations=RO)
def operaciones(cuenta: str | None = None, dias: int = 7, limite: int = 50) -> dict:
    """Operaciones cerradas por NQMaster en los últimos `dias` (sin las virtuales del historial), de la más nueva a la más vieja."""
    return L.operaciones(cuenta=cuenta, dias=dias, limite=limite)


@mcp.tool(annotations=RO)
def resumen_por_modulo(dias: int = 30) -> dict:
    """Por módulo: operaciones, winrate, promedio y PF por contrato en los últimos `dias`, contra la referencia de MNQ real 2024-26."""
    return L.resumen_por_modulo(dias=dias)


@mcp.tool(annotations=RO)
def bitacora(cuenta: str | None = None, solo_avisos: bool = False, limite: int = 50) -> dict:
    """Últimos eventos de la telemetría de NQMaster (arranques, entradas, salidas y avisos) de los últimos 7 días."""
    return L.bitacora(cuenta=cuenta, solo_avisos=solo_avisos, limite=limite)


@mcp.tool(annotations=RO)
def barras_exportadas() -> dict:
    """Lista los export_*.csv que dejó el indicador BarExporterUTC (instrumento, cantidad de barras, primera y última fecha)."""
    return L.exportaciones()


@mcp.tool(annotations=RO)
def evaluar_activo(archivo: str) -> dict:
    """Primer filtro de un activo nuevo a partir de su export_*.csv: rango diario medio por año y cuánto pesa el costo de una operación."""
    return L.resumen_barras(archivo)


@mcp.tool(annotations=RO)
def buscar_en_conocimiento(texto: str, maximo: int = 30) -> dict:
    """Busca en el vault, los docs y los resultados del repo; úsalo antes de proponer una idea para ver si ya se probó."""
    return L.buscar_conocimiento(texto, maximo)


TOOL_NAMES = ("estado_cuentas", "operaciones", "resumen_por_modulo", "bitacora", "barras_exportadas", "evaluar_activo",
              "buscar_en_conocimiento")


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if "--probar" in argv:
        print(json.dumps({"estado": L.estado(), "exportaciones": L.exportaciones()}, indent=1, ensure_ascii=False))
        return 0
    mcp.run("stdio")
    return 0
