# Panel local de NQMaster (`nqpanel/`)

Un panel web que corre **en la misma PC que NinjaTrader** (`http://127.0.0.1:8765`) y muestra lo que `NQMaster.cs` va haciendo: saldo y colchón de cada cuenta, operaciones, lo operado por módulo contra la investigación, la caja de evals y cobros, la bitácora y una revisión escrita por Claude. Es la migración del panel de HELIX (`binance/`) a NinjaTrader.

Hecho el 2026-12-12 en la nube. **Lo que no está probado** está al final: leelo antes de confiar en él.

## Qué hace y qué no

| Hace | No hace |
|---|---|
| Lee los archivos que NQMaster escribe en `Documentos\NinjaTrader 8` | Enviar, modificar o cancelar órdenes |
| Muestra saldo, límite de pérdida, colchón, meta de la eval o del retiro | Cambiar parámetros de la estrategia |
| Compara cada módulo con su referencia de la investigación | Decidir por vos: avisa y deja por escrito |
| Crea o borra el **archivo de pausa** cuando apretás Pausar / Reanudar | Cerrar posiciones (la pausa solo frena entradas nuevas) |
| Lleva la caja: evals compradas, activaciones, cobros | Conectarse a la firma o al bróker |

Lo único que el panel escribe en la carpeta de NinjaTrader es `pause_trading.txt` (el mismo que usa el parámetro *Archivo de pausa manual* de NQMaster). Está fijado por tests (`tests/test_panel.py`, `tests/test_panel_api.py`).

## Instalación en la PC (una vez)

Requisitos: Windows con NinjaTrader 8, el repo clonado (lo hace `tools\instalar_en_pc.ps1`) y **Python 3.11 o más nuevo** (<https://www.python.org/downloads/>, marcando *Add python.exe to PATH*).

1. **Compilá el `NQMaster.cs` nuevo.** Trae la telemetría (commit `b6a3388`) y el preset Lucid25K con retiro a $1.000.
   - `powershell -ExecutionPolicy Bypass -File "<repo>\tools\instalar_en_pc.ps1"` copia el archivo (deja copia de seguridad del anterior).
   - En NinjaTrader: *New → NinjaScript Editor → F5*. No tiene que aparecer ningún error.
2. **Instalá el panel:**
   ```powershell
   powershell -ExecutionPolicy Bypass -File "<repo>\tools\instalar_panel.ps1"
   ```
   Crea un entorno de Python dentro de `nqpanel\.venv` (no toca el Python del sistema), instala `fastapi` y `uvicorn`, anota la carpeta de NinjaTrader y deja el acceso directo **Panel NQMaster** en el Escritorio.
   Opciones: `-Puerto 8770`, `-CarpetaNT "D:\NinjaTrader 8"`, `-AlIniciarSesion` (arranca solo al iniciar sesión, útil en el VPS), `-ConSupervisorApi`, `-SinAccesoDirecto`.
3. **Activá la estrategia** como siempre. En el grupo *07. Panel* la opción *Telemetría para el panel local* viene encendida. No es un parámetro del Strategy Analyzer: no cambia backtests ni plantillas guardadas.
4. **Doble clic en "Panel NQMaster".** Se abre una ventana negra (es el panel: dejala abierta) y el navegador en `http://127.0.0.1:8765` ya con el token.

Sin instalador (cualquier sistema):

```bash
cd <repo>
python -m venv nqpanel/.venv && nqpanel/.venv/bin/pip install -r nqpanel/requirements.txt     # en Windows: nqpanel\.venv\Scripts\pip
nqpanel/.venv/bin/python -m nqpanel open
```

### Verlo antes de tener NinjaTrader andando

`tools\abrir_panel.bat demo` (o `python -m nqpanel demo --abrir`) abre el panel con **datos de demostración**: una eval de Lucid Flex 25K que pasa y su cuenta fondeada, sorteadas con la frecuencia y el winrate de cada módulo. Usa otro puerto (8766) y otra base (`nqpanel/state_demo/`), y todas las pantallas llevan el cartel DEMO. Ningún número de la demo es un resultado.

## Uso diario

- **Abrir:** acceso directo del Escritorio. Si ya estaba abierto, solo abre el navegador.
- **Cerrar:** cerrá la ventana negra (o Ctrl+C). NinjaTrader y la estrategia siguen igual: el panel no es parte de la operación.
- **Pausar:** botón *Pausar* en Resumen. NQMaster deja de abrir operaciones y el panel de NinjaTrader muestra `MANUAL PAUSE (file)`. Las posiciones abiertas siguen con su stop y su objetivo. *Reanudar* borra el archivo.
- **Enlace perdido:** `nqpanel\.venv\Scripts\python -m nqpanel token` lo muestra de nuevo.

### Las pantallas

| Pantalla | Para qué |
|---|---|
| **Resumen** | Avisos, saldo contra el límite de pérdida, colchón, P&L del día, avance hacia el objetivo de la eval o el retiro, calendario y últimas operaciones |
| **Módulos** | Cada módulo: operaciones, winrate y P&L por operación contra la referencia (REAL 2024-26, C24, IS). Con menos de 20 operaciones dice "pocas operaciones" y no opina |
| **Campaña** | La configuración que cobra antes con caja de $1.000 (experimento 12) con sus **tres casos** (edge completo, −35 %, cero), tus días hábiles desde la primera eval y la caja |
| **Mapa** | Grafo del sistema: perfiles, módulos, presets, reglas, experimentos y lo descartado |
| **Supervisor** | La revisión escrita de Claude, sus alertas y verificaciones, y el historial |
| **Bitácora** | Todo lo que NQMaster escribió y lo que hiciste desde el panel. Importar un CSV de operaciones |
| **Ajustes** | Carpeta de NinjaTrader, caja inicial, motor y permisos del supervisor |

### Avisos (reglas fijas, sin IA)

Carpeta no encontrada · pausa activa · sin señal con el mercado abierto (más de 15 min; grave si hay posición abierta) · colchón por debajo del 25 % y del 10 % del drawdown · saldo en el límite · día peor que el 40 % del drawdown · objetivo de la eval alcanzado · retiro disponible · alarma del monitor de borde de NQMaster · lo operado por debajo de la referencia (z ≤ −1,5 y ≤ −2,5) · la caja no alcanza para otra eval · avisos de NQMaster en las últimas 24 h.

Los umbrales de seguimiento (z) son del panel y **no están validados** como regla de pausa: el monitor auditado es el de `NQMaster.cs` (experimento 08). Una cuenta plana que no escribe hace más de 4 días se marca *inactiva* y deja de generar avisos.

## Supervisor (Claude)

Apagado por defecto. Se enciende en la pantalla Supervisor.

| Motor | Qué usa | Costo |
|---|---|---|
| `claude_code` | El programa `claude` instalado en la PC, con tu suscripción de Claude Code | Consume de la suscripción |
| `api` | El paquete `anthropic` con la variable de entorno `ANTHROPIC_API_KEY` | Por uso, con tope diario (1 USD por defecto) |

- **Qué recibe:** un JSON con lo mismo que ves en el panel (cuentas, colchón, seguimiento por módulo, últimos avisos, caja, los tres casos de la campaña). El botón *Ver qué se le manda* lo muestra sin llamar a nadie.
- **Qué devuelve:** una lectura corta, un estado (`ok`, `atención`, `pausar`), hasta 5 alertas, 5 verificaciones y 3 preguntas.
- **Qué puede hacer:** nada, salvo que enciendas *Puede pausar las entradas nuevas*. Con ese permiso, si devuelve `pausar` crea el archivo de pausa. **Nunca lo borra**: reanudar es tuyo. No tiene herramientas (`--tools ""`, sin MCP), no cambia ajustes y no ve el token ni la clave.
- **Frecuencia:** a mano, o cada N horas mientras el panel está abierto.
- La clave de la API **no se guarda en el panel ni en el repo**: solo se lee del entorno. Con el motor `claude_code` no hace falta ninguna clave.
- El motor `claude_code` usa tu instalación: si tenés instrucciones globales en `~/.claude/CLAUDE.md`, le aplican. Corre en una carpeta temporal vacía, así que no lee el `CLAUDE.md` del repo.
- Si Claude Code está instalado por npm (`claude.cmd`), el panel llama a `node` directamente; si no puede, pide el instalador nativo. Es a propósito: no pasa texto del bróker por `cmd.exe`.

El supervisor no predice el mercado y no tiene ventaja demostrada: sirve para detectar problemas operativos y deriva, y dejarlos escritos.

## Seguridad

- Escucha solo en `127.0.0.1`: no se ve desde otra máquina ni desde internet.
- Toda la API exige el token (`nqpanel/state/panel_token`, o la variable `NQPANEL_TOKEN`). El enlace del acceso directo lo lleva después del `#`, que el navegador no envía al servidor.
- Rechaza pedidos cuyo `Host` no sea esta PC: una página web abierta en el mismo navegador no puede hablarle.
- **En el VPS no abras el puerto en el firewall.** Para verlo desde otra máquina usá el Escritorio remoto, o un túnel: `ssh -L 8765:127.0.0.1:8765 usuario@vps`.
- `nqpanel/state/` (base, token, configuración) no va al repo (`.gitignore`).

## De dónde sale cada número

| Dato | Fuente |
|---|---|
| Saldo, límite, colchón, día, meta | `nqmaster_telemetry\<cuenta>_<fecha>.jsonl`, evento `state` (cada cambio y al menos cada 5 minutos) |
| Operaciones y P&L | Evento `trade` (P&L y comisión que informa NinjaTrader), o un CSV importado |
| Avisos de NQMaster | Eventos `warn` y `log`; si un día no tiene telemetría, `nqmaster_logs\*.txt` |
| Pausa, monitor de borde, posiciones entre cuentas | `pause_trading.txt`, `nqmaster_edge_*.txt`, `nqmaster_positions\*` |
| Referencia por módulo | `nqpanel/data/reference.json`: `ultra_d4_mnq`, 1 contrato MNQ, $1,90 + 1 tick por lado, IS / C24 / REAL |
| Campaña | `nqpanel/data/campaign.json`: experimento 12 (`docs/PLAN_2026-12-12_exp12.md`) |

`python -m nqpanel.build_data` regenera la referencia, la campaña y el mapa desde la investigación (hace falta `research/data/`).

## Problemas comunes

| Síntoma | Qué mirar |
|---|---|
| "No encuentro la carpeta de NinjaTrader" | Documentos puede estar en OneDrive. Pegá la ruta en Ajustes, o corré el instalador con `-CarpetaNT` |
| "Todavía no hay datos" | ¿Compilaste el `NQMaster.cs` nuevo? ¿La estrategia está activa en tiempo real? En backtest no escribe |
| "Solo hay logs de texto o CSV" | La estrategia que corre es la versión anterior: F5 y volver a activarla |
| "El puerto está ocupado" | Otro programa usa el 8765: `instalar_panel.ps1 -Puerto 8770` |
| El CSV no importa | Tiene que ser la grilla *Trades* exportada con NinjaTrader en inglés (columnas `Trade number`, `Entry name`, `Profit`, …). El panel dice si leyó las fechas como día/mes o mes/día: verificalo |
| Importé un backtest y el seguimiento se ve mal | Un CSV del Strategy Analyzer mezcla historia con lo operado. Usá un nombre de cuenta distinto al importar |
| Uso una ruta completa en *Archivo de pausa* | El panel solo maneja un nombre de archivo dentro de la carpeta de NinjaTrader (el valor por defecto) |

## Para tocar el código

```bash
python3 -m nqpanel demo                                            # panel con datos de demostración (puerto 8766)
python3 -m nqpanel ingest                                          # una pasada de lectura y sale
python3 -W ignore -m unittest tests.test_panel tests.test_panel_api    # o bash tools/run_tests.sh
```

- `nqpanel/ingest.py` lee; `metrics.py` y `guard.py` calculan; `overview.py` arma el estado; `supervisor.py` llama a Claude; `app.py` sirve; `static/` es la interfaz (sin dependencias ni recursos externos).
- El test `Contract` de `tests/test_panel.py` compara las claves que `NQMaster.cs` escribe con las que el panel lee: si cambiás una, falla ahí y no en la PC.
- Variables de entorno: `NQPANEL_NT_DIR`, `NQPANEL_STATE_DIR`, `NQPANEL_PORT`, `NQPANEL_HOST`, `NQPANEL_TOKEN`, `NQPANEL_ALLOWED_HOSTS`.

## Lo que no está probado

- **Nada de esto corrió en Windows.** `tools/instalar_panel.ps1` y `tools/abrir_panel.bat` se escribieron y revisaron en la nube, sin PowerShell para ejecutarlos. La primera corrida en la PC es la prueba.
- **La telemetría no se compiló en NinjaTrader.** Pasa el stub de sintaxis y los tests con mono, que no sustituyen el F5. El formato real de los archivos se confirma con la primera sesión en Sim.
- **El supervisor** se probó de punta a punta con el motor `claude_code` en Linux sobre los datos de demostración (cuatro revisiones reales: dos directas y dos pedidas desde el panel). El motor `api` solo con un cliente simulado.
- **El importador de CSV** se probó con archivos armados a mano en los dos formatos regionales, no con una exportación real de NinjaTrader.
- Los 86 tests del panel (60 en `tests/test_panel.py` y 26 en `tests/test_panel_api.py`) cubren la lectura, las cuentas, los permisos y la API; no cubren la interfaz, que se revisó a mano con capturas en 1440 px y 390 px.
