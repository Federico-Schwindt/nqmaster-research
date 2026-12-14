# Relevamiento de conectores MCP para NinjaTrader 8 y fuentes de datos (ronda 10, 2026-12-13)

Informe de un agente de solo lectura, sin revisión. Resumen en `docs/guia/mcp-ninjatrader.md` (secciones "Por qué no uno de GitHub" y "De dónde sacar velas de otros activos").

- **No hay un MCP oficial para NT8 de escritorio.** El MCP de NinjaTrader (docs.ninjatrader.com/mcp) va contra la API de Tradovate, con OAuth, y puede mandar órdenes (`place_order`).
- **En GitHub:**
  - `tbraman-dev/nt8-mcp` (MIT): Python más un AddOn HTTP en localhost:7891 sin autenticación documentada. Unas 90 herramientas, incluido un backtest por reflexión interna. Las órdenes son opcionales, solo en Sim.
  - `WelokkDev/ninjatrader-mcp`: TypeScript, WebSocket con token. Las órdenes vienen apagadas.
  - `eman007/cli-nt-bridge`: una línea de comandos que maneja una carpeta de pedidos.
  - Varios más chicos con HTTP sin token y órdenes sin salvaguardas.
  - Todos necesitan compilar un AddOn ajeno dentro de NT8.
- **Vías oficiales:**
  - El ATI (archivos OIF y NTDirect / NinjaTrader.Client.dll) sirve solo para órdenes y cotización: no da barras históricas. Activarlo en la PC con cuentas fondeadas deja operar a cualquier proceso que escriba un archivo.
  - *Tools > Historical Data > Export* da minuto en UTC con la hora de cierre de la barra, el mismo formato que `BarExporterUTC.cs`.
  - No hay forma soportada de correr el Strategy Analyzer desde afuera.
- **Datos de otros futuros:**
  - Los servidores históricos de NinjaTrader dan minuto desde hace muchos años, gratis con la conexión.
  - Dukascopy da CFD del Dow desde 2011 y del Russell desde 2018.
  - FirstRate Data es pago: ES, YM y RTY desde 2008, en hora de Nueva York con la hora de apertura de la barra.
  - histdata.com no tiene Dow ni Russell.
- **Recomendación del agente:** armar uno propio en Python, por stdio, de solo lectura, sin AddOn, que lea archivos como el panel. Es lo que se hizo en `ntmcp/`.
