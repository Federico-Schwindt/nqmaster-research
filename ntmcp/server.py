"""Servidor MCP hacia NinjaTrader 8 y NQMaster.

    python -m ntmcp            # transporte stdio (lo lanza Claude Code o Claude Desktop)
    python -m ntmcp --probar   # imprime estado, posiciones y ajustes sin cliente MCP, para comprobar la instalación
    python -m ntmcp --crear-config   # (instalador) deja ~/.ntmcp/config.json con los topes por defecto si no existe

Tres grupos de herramientas:
  - Lectura (lectura.py): cuentas, operaciones, bitácora, posiciones, plan del día, reglas de las firmas, barras exportadas, conocimiento.
  - Operación (acciones.py): órdenes por la ATI de NinjaTrader con vista previa y confirmación, protección OCO, cancelar y modificar
    órdenes propias, cerrar posiciones, aplanar todo, pausar y reanudar NQMaster. Con los topes de ~/.ntmcp/config.json.
  - Procesos (procesos.py): tests del repo, verificador de la sesión en Sim y paridad contra el Strategy Analyzer.
"""
from __future__ import annotations

import json
import sys

from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations

from . import acciones as X
from . import ajustes as A
from . import lectura as L
from . import procesos as P

INSTRUCTIONS = (
    "Conexión con la carpeta de NinjaTrader 8 donde corre NQMaster. Lee cuentas, operaciones, posiciones y avisos; puede mandar órdenes por la "
    "ATI de NinjaTrader, cerrar posiciones, aplanar todo, pausar o reanudar NQMaster y correr los tests, el verificador y la paridad.\n"
    "Reglas para las herramientas que operan: (1) llamá primero sin confirmar, mostrale al usuario la vista previa (cuenta, instrumento, lado, "
    "cantidad, precios, avisos) y llamá con confirmar=true solo si la aprueba en ese mismo mensaje (colocar_orden y proteger_posicion piden "
    "además el codigo de esa vista previa, con los mismos datos); (2) nunca reintentes una orden rechazada "
    "cambiando parámetros por tu cuenta; (3) si una orden queda sin stop, decíselo al usuario; (4) no inventes nombres de cuenta: sacalos de "
    "estado_cuentas o posiciones. Los topes (cuentas permitidas, contratos, órdenes por día) los fija el usuario en ~/.ntmcp/config.json y no se "
    "pueden cambiar desde acá. Antes de proponer una idea de trading, buscala con buscar_en_conocimiento."
)
RO = ToolAnnotations(read_only_hint=True, destructive_hint=False, idempotent_hint=True, open_world_hint=False)
SAFE_WRITE = ToolAnnotations(read_only_hint=False, destructive_hint=False, idempotent_hint=True, open_world_hint=False)
ORDER = ToolAnnotations(read_only_hint=False, destructive_hint=True, idempotent_hint=False, open_world_hint=True)
PROC = ToolAnnotations(read_only_hint=False, destructive_hint=False, idempotent_hint=True, open_world_hint=False)

mcp = MCPServer(name="ninjatrader-nqmaster", instructions=INSTRUCTIONS)


# ---------------------------------------------------------------------------- lectura
@mcp.tool(annotations=RO)
def estado_cuentas() -> dict:
    """Carpeta de NinjaTrader, pausa manual y la última foto de cada cuenta (saldo, límite, colchón, modo, preset, posición, instrumento)."""
    return L.estado()


@mcp.tool(annotations=RO)
def posiciones() -> dict:
    """Posiciones abiertas de todas las cuentas (ATI de NinjaTrader), estado de las conexiones y archivos de posición cruzada de NQMaster."""
    return L.posiciones()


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
def plan_del_dia(fecha: str | None = None) -> dict:
    """Setups de NQMaster con su ventana horaria, si hoy hay FOMC, CPI u otras noticias, y las próximas fechas. fecha = AAAA-MM-DD (ET)."""
    return L.plan_del_dia(fecha)


@mcp.tool(annotations=RO)
def reglas_prop(firma: str = "todas") -> dict:
    """Reglas de Lucid Flex 150K y MFFU Rapid EOD 50K tal como las usa el runbook. firma = lucid, mffu o todas."""
    return L.reglas_prop(firma)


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


@mcp.tool(annotations=RO)
def ajustes_y_auditoria(limite: int = 30) -> dict:
    """Topes vigentes para operar (~/.ntmcp/config.json), órdenes enviadas hoy y las últimas acciones registradas en la auditoría."""
    cfg = A.cargar()
    return {"ajustes": cfg, "ordenes_hoy": A.ordenes_de_hoy(), "auditoria": A.leer_auditoria(limite),
            "como_cambiar": f"Los topes se cambian editando {cfg['_archivo']} a mano; desde el MCP no se pueden cambiar."}


# ---------------------------------------------------------------------------- operación
@mcp.tool(annotations=ORDER)
def colocar_orden(cuenta: str, lado: str, cantidad: int = 1, tipo: str = "MARKET", instrumento: str | None = None,
                  precio_limite: float | None = None, precio_stop: float | None = None, tif: str = "DAY",
                  stop_puntos: float | None = None, objetivo_puntos: float | None = None, confirmar: bool = False, codigo: str = "") -> dict:
    """Manda una orden por la ATI. lado = compra/venta; tipo = MARKET, LIMIT, STOPMARKET o STOPLIMIT; instrumento como 'MNQ 03-27' (si falta,
    el de NQMaster en esa cuenta o el MNQ vigente). Con MARKET, stop_puntos y objetivo_puntos ponen un par OCO al precio de llenado.
    Sin confirmar devuelve la vista previa y su codigo; para enviarla, mismos datos con confirmar=true y ese codigo."""
    return X.colocar_orden(cuenta, lado, cantidad, tipo, instrumento, precio_limite, precio_stop, tif, stop_puntos, objetivo_puntos, confirmar, codigo)


@mcp.tool(annotations=ORDER)
def proteger_posicion(cuenta: str, instrumento: str | None = None, stop_puntos: float | None = None, objetivo_puntos: float | None = None,
                      stop_precio: float | None = None, objetivo_precio: float | None = None, confirmar: bool = False, codigo: str = "") -> dict:
    """Pone stop y/o objetivo (par OCO) a una posición abierta que no maneja NQMaster, en puntos desde el precio medio o en precio.
    Igual que colocar_orden: vista previa con codigo, después confirmar=true con ese codigo."""
    return X.proteger_posicion(cuenta, instrumento, stop_puntos, objetivo_puntos, stop_precio, objetivo_precio, confirmar, codigo)


@mcp.tool(annotations=ORDER)
def modificar_orden(id_orden: str, cantidad: int = 0, precio_limite: float = 0.0, precio_stop: float = 0.0, confirmar: bool = False) -> dict:
    """Cambia cantidad o precios de una orden que puso este servidor (id ntmcp-…). 0 = no cambia."""
    return X.modificar_orden(id_orden, cantidad, precio_limite, precio_stop, confirmar)


@mcp.tool(annotations=ORDER)
def cancelar_orden(id_orden: str, confirmar: bool = False) -> dict:
    """Cancela una orden que puso este servidor (id ntmcp-…). No toca las órdenes de NQMaster."""
    return X.cancelar_orden(id_orden, confirmar)


@mcp.tool(annotations=ORDER)
def cancelar_mis_ordenes(confirmar: bool = False) -> dict:
    """Cancela todas las órdenes vivas que puso este servidor. No toca las órdenes de NQMaster."""
    return X.cancelar_mis_ordenes(confirmar)


@mcp.tool(annotations=ORDER)
def cerrar_posicion(cuenta: str, instrumento: str | None = None, confirmar: bool = False) -> dict:
    """Cierra la posición de una cuenta (todas sus posiciones si no se indica instrumento) y cancela sus órdenes de ese instrumento.
    Vale en cualquier cuenta: reduce riesgo. Si NQMaster corre ahí, se detiene."""
    return X.cerrar_posicion(cuenta, instrumento, confirmar)


@mcp.tool(annotations=ORDER)
def aplanar_todo(confirmar: bool = False, motivo: str = "") -> dict:
    """Botón de pánico: pausa NQMaster y cierra todas las posiciones y órdenes de todas las cuentas conectadas."""
    return X.aplanar_todo(confirmar, motivo)


@mcp.tool(annotations=SAFE_WRITE)
def pausar_nqmaster(motivo: str = "") -> dict:
    """Crea pause_trading.txt: NQMaster no abre operaciones nuevas (las abiertas siguen con su stop y objetivo). Es lo mismo que el botón del panel."""
    return X.pausar_nqmaster(motivo)


@mcp.tool(annotations=SAFE_WRITE)
def reanudar_nqmaster(confirmar: bool = False) -> dict:
    """Borra pause_trading.txt: NQMaster vuelve a abrir operaciones. Sin confirmar devuelve la vista previa."""
    return X.reanudar_nqmaster(confirmar)


# ---------------------------------------------------------------------------- procesos
@mcp.tool(annotations=PROC)
def correr_tests() -> dict:
    """Corre los tests del repo (unos 40 s). Sin mono/mcs se saltean los de C#, que hacen falta antes de pedir F5."""
    return P.correr_tests()


@mcp.tool(annotations=PROC)
def verificar_sesion(cuenta: str = "", dias: int = 3) -> dict:
    """Verificador de la primera sesión en Sim (python -m nqpanel verificar): revisa la telemetría punto por punto."""
    return P.verificar_sesion(cuenta, dias)


@mcp.tool(annotations=PROC)
def chequear_paridad(csv: str, conjunto: str = "ultra_d4_mnq") -> dict:
    """Compara un export de operaciones del Strategy Analyzer (CSV) con la investigación, módulo por módulo."""
    return P.chequear_paridad(csv, conjunto)


TOOLS_READ = ("estado_cuentas", "posiciones", "operaciones", "resumen_por_modulo", "bitacora", "plan_del_dia", "reglas_prop", "barras_exportadas",
              "evaluar_activo", "buscar_en_conocimiento", "ajustes_y_auditoria")
TOOLS_ORDER = ("colocar_orden", "proteger_posicion", "modificar_orden", "cancelar_orden", "cancelar_mis_ordenes", "cerrar_posicion", "aplanar_todo")
TOOLS_PAUSE = ("pausar_nqmaster", "reanudar_nqmaster")
TOOLS_PROC = ("correr_tests", "verificar_sesion", "chequear_paridad")
TOOL_NAMES = TOOLS_READ + TOOLS_ORDER + TOOLS_PAUSE + TOOLS_PROC


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if "--crear-config" in argv:
        print(A.crear_config_si_falta())
        return 0
    if "--probar" in argv:
        print(json.dumps({"estado": L.estado(), "posiciones": L.posiciones(), "ajustes": A.cargar(), "exportaciones": L.exportaciones()},
                         indent=1, ensure_ascii=False, default=str))
        return 0
    mcp.run("stdio")
    return 0
