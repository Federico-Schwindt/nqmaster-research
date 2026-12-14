"""Panel local de NQMaster: lee los archivos que la estrategia escribe en `Documentos\\NinjaTrader 8` y los muestra en el navegador.

No envía órdenes ni cambia parámetros de la estrategia. Lo único que puede escribir en la carpeta de NinjaTrader es el archivo de
pausa (`pause_trading.txt`), que NQMaster ya respeta: si existe, no abre operaciones nuevas.
"""
__version__ = "1.0.0"
