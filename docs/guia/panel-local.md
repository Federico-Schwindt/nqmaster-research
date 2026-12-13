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

1. **Compilá el `NQMaster.cs` nuevo.** Trae la telemetría y el preset Lucid25K con las reglas de hoy (consistencia 40 %, corte del día en 450, retiro a $1.000).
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

### Verificar la primera sesión en Sim

Después de una sesión con la estrategia activa (o mientras corre), en una terminal:

```
tools\abrir_panel.bat verificar
```

(o `nqpanel\.venv\Scripts\python -m nqpanel verificar`). Lee los archivos de telemetría de los últimos 3 días de cada cuenta y contesta punto por punto con **PASA**, **FALLA**, **AVISO** o **S/D** (en esos archivos no pasó lo necesario para decidir, por ejemplo ninguna operación). **Solo lee:** no toca la base del panel ni escribe nada en la carpeta de NinjaTrader.

| Punto | Qué comprueba | Si no pasa |
|---|---|---|
| Líneas legibles | Que cada línea sea un evento entero | Una sola cortada es un cierre brusco de NinjaTrader (aviso). Muchas: guardar el archivo |
| Claves de cada evento | Que la estrategia escriba exactamente lo que el panel espera | El archivo compilado es anterior al del repo: copiar, F5 y reactivar |
| Tipos de los valores | Números donde van números | Un saldo vacío: la estrategia no pudo leer la cuenta |
| Arranque | Instrumento, perfil, fase, preset y contratos de la última activación | Leerlo: es lo que la estrategia cree que está operando |
| Cadencia de las fotos | Una foto cada 5 minutos, cada minuto con posición | Huecos con el mercado abierto: NinjaTrader desconectado o sin barras |
| Posición de la cuenta y de la estrategia | Que coincidan (dos fotos seguidas distintas ya cuenta) | FALLA si la cuenta tiene algo que la estrategia no: orden manual u otra estrategia. AVISO si es una posición del historial (*Wait until flat*) |
| Entradas y cierres | Cada cierre con su entrada, y la misma marca virtual / real en las dos | La marca `hist` no está saliendo como se diseñó: mandar el archivo |
| Saldo contra operaciones | Que el cambio del saldo entre fotos planas sea la suma de las operaciones | En una cuenta real detecta si la comisión no está descontada o lo está dos veces. En simulación solo prueba que no se perdió ninguna operación (la estrategia arma ese saldo con sus propias operaciones) |
| Marca de lo virtual | Ninguna operación real con entrada anterior a la activación, ninguna virtual después del primer momento plano, y ninguna operación real durante la cual todas las fotos (dos o más) muestran a la estrategia con posición y a la cuenta plana. AVISO si la estrategia arrancó con un *Start behavior* distinto de *Wait until flat* | Es el error que más plata falsa puede mostrar: no operar una cuenta hasta resolverlo. Con "cuenta plana": comparar con la pestaña *Executions* de NinjaTrader |
| Hora de Nueva York | Que la hora de cierre de cada operación coincida con el reloj | Una hora justa de diferencia: zona horaria. Minutos: sincronizar el reloj de Windows. **No operar con esto en FALLA**: los módulos de reloj entrarían a otra hora |
| Comisión | Comisión por contrato contra los $1,90 de la investigación | $0: la cuenta Sim no tiene plantilla de comisiones y los resultados salen inflados |
| Tamaños | Contratos por entrada y de los módulos de winrate alto | 0 en un módulo es "apagado hoy", no un error |
| Pausa | Que la estrategia haya confirmado una pausa | S/D hasta probarla: Pausar en el panel, esperar dos minutos y volver a correr |
| Límite de pérdida | Que no baje dentro de una activación ni sea cruzado | Revisar `PropPeakOverride` / `PropThresholdOverride` |

Opciones: `--dias N` (0 = todos los archivos), `--cuenta NOMBRE`, y la carpeta de NinjaTrader como primer argumento si no es la configurada. Sale con 0 sin fallas, 1 con alguna y 2 si no encontró telemetría. En *Playback* no compara nada que dependa del reloj (la repetición tiene su propia hora).

**Qué probar en esa primera sesión para que no queden S/D:** dejar que cierre al menos una operación; apretar *Pausar* y *Reanudar*; y, si se puede, activar la estrategia una vez con una posición del historial abierta para ver la marca de lo virtual.

**La prueba que falta de la marca de lo virtual (revisión del 13-dic):** NinjaTrader no documenta qué hace con una orden de entrada que ya estaba puesta (un stop de `VOLB` u `ORB60`, un límite de `LON` o `ICT`) cuando la estrategia queda plana por primera vez después de activarla: puede mandarla a la cuenta o dejarla virtual. Para verlo en Sim: activá la estrategia con una posición del historial abierta **y** una de esas órdenes de entrada esperando; dejá que la posición del historial cierre y que la orden se ejecute después. Mientras esa segunda operación está abierta, mirá en NinjaTrader la pestaña *Positions* de la cuenta: si la cuenta está plana y la estrategia no, la operación es virtual. Después corré el verificador: si la telemetría la marcó como real, el punto *Marca de lo virtual* da **FALLA** ("contada como real con la cuenta plana") y hay que avisar antes de operar una cuenta real. En el panel esa operación queda en la bitácora como aviso (se cuenta igual; ver *Avisos*).

## Uso diario

- **Abrir:** acceso directo del Escritorio. Si ya estaba abierto, solo abre el navegador.
- **Cerrar:** cerrá la ventana negra (o Ctrl+C). NinjaTrader y la estrategia siguen igual: el panel no es parte de la operación.
- **Pausar:** botón *Pausar* en Resumen. NQMaster deja de abrir operaciones y el panel de NinjaTrader muestra `MANUAL PAUSE (file)`. Las posiciones abiertas siguen con su stop y su objetivo. *Reanudar* borra el archivo. Al lado del botón el panel dice, cuenta por cuenta, si la estrategia **confirmó** la pausa (su último estado ya dice `paused`), si **no la tomó** (escribió después de crear el archivo y sigue sin pausar: revisá que *Archivo de pausa manual* tenga el mismo nombre) o si todavía no hay confirmación.
- **Enlace perdido:** `nqpanel\.venv\Scripts\python -m nqpanel token` lo muestra de nuevo.

### Las pantallas

| Pantalla | Para qué |
|---|---|
| **Resumen** | Avisos, saldo cerrado y resultado abierto, colchón y P&L del día **contando lo abierto**, posición de la cuenta contra posición de la estrategia, tamaño con el que entra hoy, avance hacia el objetivo de la eval o el retiro, calendario y últimas operaciones |
| **Plan del día** | Qué setups están armados hoy, a qué hora suele entrar cada uno, con qué regla, cuántos contratos y qué fiabilidad midió la historia (IS, C24 y REAL). Marca FOMC, CPI, noticias con hora, pausa y cualquier operación fuera del plan. Detalle más abajo |
| **Módulos** | Cada módulo: operaciones, winrate y P&L por operación contra la referencia (REAL 2024-26, C24, IS). Con menos de 20 operaciones dice "pocas operaciones" y no opina |
| **Campaña** | La configuración que cobra antes con caja de $1.000 y las reglas de hoy (experimento 18) con sus **tres casos** (edge completo, −35 %, cero), tus días hábiles desde la primera eval y la caja |
| **Mapa** | Grafo del sistema: perfiles, módulos, presets, reglas, experimentos y lo descartado |
| **Supervisor** | La revisión escrita de Claude, sus alertas y verificaciones, y el historial |
| **Bitácora** | Todo lo que NQMaster escribió y lo que hiciste desde el panel. Importar un CSV de operaciones |
| **Ajustes** | Carpeta de NinjaTrader, caja inicial, motor y permisos del supervisor |

### Plan del día

Responde cuatro preguntas antes de la apertura y durante la sesión: **qué puede operar hoy, a qué hora, con cuánto y en base a qué**.

- **Sesión:** fecha de la sesión (después de las 17:00 ET muestra la siguiente), perfil, modo y contratos que informa la estrategia, y las marcas del día: FOMC (NQMaster no opera mientras *No operar los días de FOMC* esté encendido, que es el valor por defecto; el panel no ve ese interruptor), CPI (habilita `CPI09`), noticias con hora, pausa activa.
- **Qué esperar de un día:** los **tres casos** del resultado diario del set (edge completo, −35 % y cero), con el 10 % peor, el 10 % mejor, el peor día y el porcentaje de días positivos. Es la historia, no un pronóstico.
- **Setups por horario:** una línea de tiempo de 03:00 a 16:00 ET. La barra de cada setup va del percentil 5 al 95 de sus horas de entrada históricas; el estado dice *pendiente*, *en ventana*, *abierta* (entró y la operación todavía no cerró), *entró, sin cierre* (la telemetría trae la entrada y después la cuenta figura plana o pasó más de un minuto desde su salida, pero falta el evento de cierre: el resultado de hoy puede no incluirla, miralo en NinjaTrader), *virtual* (lo único de hoy es una entrada que la estrategia tomó mientras esperaba quedar plana: no llegó a la cuenta), *operó*, *sin señal* (la estrategia escribió durante toda la ventana y no entró; vale aunque después se quede callada), *no corría* (la estrategia no escribió durante esa ventana: sin un latido cada 11 minutos como máximo el panel no puede decir que no hubo señal), *apagado* (por el perfil), *apagado hoy* (la estrategia informa tamaño 0 para ese módulo: marcha segura de la cuenta o apagado automático tras una mala racha; la fila muestra 0 contratos y $0 de pérdida típica), *no opera* (FOMC), *no aplica* (`CPI09` un día sin CPI) o *sin datos* (la cuenta no tiene telemetría).
- **Cada setup:** la regla en una frase con el documento de donde sale, winrate en REAL, factor de beneficio por período, frecuencia, dirección, contratos, y cuánto gana y cuánto pierde una operación típica. Los contratos son los que la estrategia informa para hoy (`qty`, y `q_mom1030` / `q_cpi09` para los dos setups de winrate alto, ya con los recortes de la fase y del colchón); si todavía no informó, los del parámetro *Contratos*.
- **Fiabilidad:** *pocas operaciones* = menos de 30 en alguno de los tres períodos (no se opina); con 30 o más en los tres, *firme* = factor de beneficio ≥ 1,15 en los tres, *positiva* = mayor que 1 en los tres, *floja* = alguno en 1 o menos. Es una etiqueta descriptiva: **no enciende ni apaga nada**.

Los setups no están "siempre activos": cada uno entra solo si se da su condición en su ventana, y en un día típico operan unos 5 de los 23 (entre 3 y 8 en el 80 % de los días de REAL). Lo que el plan **no** hace es elegir entre ellos según el contexto del día. Eso se probó con un modelo entrenado (experimento 13, `docs/experimentos/13_router_contexto.md`) y quedó descartado: fuera de muestra, las operaciones que el modelo salteaba rindieron más que las que tomaba.

### Avisos (reglas fijas, sin IA)

Carpeta no encontrada · pausa activa (con las cuentas que la confirmaron) · **pausa no tomada** por una cuenta · archivo de pausa que no es del panel · sin señal con el mercado abierto (más de 15 min contados desde la reapertura de las 18:00 ET; grave si hay una posición abierta **en la cuenta**) · posición abierta con datos de hace más de 150 segundos · la cuenta y la estrategia no tienen la misma posición (en dos fotos seguidas: una sola puede ser el instante entre el fill y la cuenta) · el panel no pudo guardar parte de la telemetría (base o disco ocupados: se reintenta solo) · **el panel dejó de leer NinjaTrader** (ninguna lectura en dos minutos, o más de 30 segundos de lecturas que no logran guardar: lo que muestra el panel puede estar viejo) · archivos de `nqmaster_telemetry` con otro nombre, sin leer · el nombre guardado del archivo de pausa no sirve · colchón por debajo del 25 % y del 10 % del drawdown · saldo en el límite · día peor que el 40 % del drawdown · objetivo de la eval alcanzado · retiro disponible · alarma del monitor de borde de NQMaster · lo operado por debajo de la referencia (z ≤ −1,5 y ≤ −2,5) · la caja no alcanza para otra eval · avisos de NQMaster en las últimas 24 h (cuenta también cada operación durante la cual las fotos mostraron a la estrategia con posición y a la cuenta plana).

Una operación con ese aviso **se cuenta igual**: una foto no es prueba contra una ejecución, y dos estrategias con posiciones opuestas en la misma cuenta la dejan plana siendo las dos reales. Lo que el panel no cuenta es solo lo que la estrategia marca como virtual (`hist: true`).

El colchón, el resultado del día y la curva de saldo cuentan el resultado **abierto** (saldo cerrado + P&L no realizado del último estado). El avance al objetivo y el retiro siguen sobre el saldo cerrado, que es lo que mira la firma. Con una posición abierta la estrategia escribe un estado cada 55 segundos; plana, cada 5 minutos.

Los umbrales de seguimiento (z) son del panel y **no están validados** como regla de pausa: el monitor auditado es el de `NQMaster.cs` (experimento 08). Una cuenta plana que no escribe hace más de 4 días se marca *inactiva* y deja de generar avisos.

## Supervisor (Claude)

Apagado por defecto. Se enciende en la pantalla Supervisor.

| Motor | Qué usa | Costo |
|---|---|---|
| `claude_code` | El programa `claude` instalado en la PC, con tu suscripción de Claude Code | Consume de la suscripción |
| `api` | El paquete `anthropic` con la variable de entorno `ANTHROPIC_API_KEY` | Por uso, con tope diario (1 USD por defecto) |

- **Qué recibe:** un JSON con lo mismo que ves en el panel (cuentas, colchón, seguimiento por módulo, últimos avisos, caja, los tres casos de la campaña y el plan del día resumido). Con el plan puede decir qué falta operar y avisar si algo operó fuera de lo esperado; **no elige ni apaga setups**. El botón *Ver qué se le manda* lo muestra sin llamar a nadie.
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
| Saldo, límite, colchón, día, meta | `nqmaster_telemetry\<cuenta>_<fecha>.jsonl`, evento `state` (cada cambio, cada 55 segundos con posición abierta y al menos cada 5 minutos plana). `pos` es la posición de la **cuenta**, `spos` la de la estrategia; `qty`, `q_mom1030` y `q_cpi09` son los tamaños de hoy (0 en los dos últimos si el módulo está apagado). Solo se leen archivos con ese nombre exacto: una copia (`... - copia.jsonl`, `... (1).jsonl`) se saltea y el panel lo avisa. El gráfico *Saldo con lo abierto* suma al saldo el resultado de la posición abierta |
| Operaciones y P&L | Evento `trade` (P&L y comisión que informa NinjaTrader), o un CSV importado. Cada operación se identifica por el archivo y la línea donde está escrita: dos operaciones idénticas en el mismo minuto cuentan las dos. Una operación con `hist: true` (entrada anterior al paso a tiempo real, o tomada mientras la estrategia todavía esperaba quedar plana: nunca enviada al bróker) queda en la bitácora como *virtual* y no entra en el P&L; la entrada (`fill`) trae la misma marca. Un CSV que repite una operación ya leída de la telemetría no la duplica, y tampoco la misma operación escrita en otro archivo de telemetría |
| Avisos de NQMaster | Eventos `warn` y `log`; si un día no tiene telemetría, `nqmaster_logs\*.txt` |
| Pausa, monitor de borde, posiciones entre cuentas | `pause_trading.txt`, `nqmaster_edge_*.txt`, `nqmaster_positions\*` |
| Referencia por módulo | `nqpanel/data/reference.json`: `ultra_d4_mnq`, 1 contrato MNQ, $1,90 + 1 tick por lado, IS / C24 / REAL |
| Campaña | `nqpanel/data/campaign.json`: experimento 18 (`docs/PLAN_2026-12-12_exp18.md`) |
| Plan del día | `nqpanel/data/dayplan.json`: ventanas, frecuencia y tamaño por setup del set `ultra_d4_mnq`, resultado por día (IS / C24 / REAL) y el calendario de FOMC, CPI y noticias leído de `NQMaster.cs`. Perfil, modo y contratos: evento `state` |

`python -m nqpanel.build_data` regenera la referencia, la campaña, el mapa y el plan del día desde la investigación (hace falta `research/data/`). **Si cambiás el calendario (`BuiltinFomc`, `BuiltinCpi`, `BuiltinNews`) en `NQMaster.cs`, corrélo:** el test `DayPlan.test_data_matches_the_strategy_and_the_docs` falla si el plan quedó con un calendario distinto al de la estrategia.

## Problemas comunes

| Síntoma | Qué mirar |
|---|---|
| "No encuentro la carpeta de NinjaTrader" | Documentos puede estar en OneDrive. Pegá la ruta en Ajustes, o corré el instalador con `-CarpetaNT` |
| "Todavía no hay datos" | ¿Compilaste el `NQMaster.cs` nuevo? ¿La estrategia está activa en tiempo real? En backtest no escribe |
| "Solo hay logs de texto o CSV" | La estrategia que corre es la versión anterior: F5 y volver a activarla |
| "El puerto está ocupado" | Otro programa usa el 8765: `instalar_panel.ps1 -Puerto 8770` |
| El CSV no importa | Tiene que ser la grilla *Trades* exportada con NinjaTrader en inglés (columnas `Trade number`, `Entry name`, `Profit`, …). El panel dice si leyó las fechas como día/mes o mes/día: verificalo |
| Importé un backtest y el seguimiento se ve mal | Un CSV del Strategy Analyzer mezcla historia con lo operado. Usá un nombre de cuenta distinto al importar |
| Uso una ruta completa en *Archivo de pausa* | El panel solo maneja un nombre de archivo dentro de la carpeta de NinjaTrader (el valor por defecto). Tiene que terminar en `.txt`, no puede empezar con `nqmaster_` y el panel se niega a borrar algo que no sea un archivo común de hasta 4 KB |
| "PAUSA NO TOMADA" | La estrategia escribió después de crear el archivo y no se pausó. El nombre de *Archivo de pausa manual* en NinjaTrader no coincide con el del panel, o esa cuenta corre una versión vieja |
| Copié o sincronicé la carpeta `nqmaster_telemetry` y aparecen archivos repetidos | El panel no lee los que no se llaman `<cuenta>_<fecha>.jsonl` y lo avisa en Resumen; se pueden borrar. Las operaciones de una copia con nombre válido tampoco se cuentan dos veces |
| "El panel no pudo guardar parte de la telemetría" | La base estaba ocupada o el disco falló en esa pasada. Nada se pierde: el archivo se vuelve a leer desde donde quedó. Si el aviso no se va, revisá el espacio en disco y que no haya dos paneles abiertos sobre la misma base |
| "El panel dejó de leer NinjaTrader" | El hilo que lee la carpeta está colgado esperando la base o el disco, o lleva más de 30 segundos sin poder guardar. Cerrá otros programas que tengan abierta la base del panel (otro panel, un visor de SQLite), revisá el espacio en disco y, si sigue, cerrá y abrí el panel: no se pierde nada, relee los archivos desde donde quedó. Mientras dure, mirá la cuenta en NinjaTrader |
| *Pausar* o *Reanudar* contesta que la pausa "quedó puesta" (o "quedó quitada") pero no se pudo anotar | Otro programa tenía tomada la base del panel. Lo que cuenta ya pasó: el archivo de pausa se creó (o se borró) y NQMaster lo ve en su barra siguiente. Solo falta esa línea en el historial del panel. No hace falta repetir |
| Un cambio en Ajustes o en la caja contesta "La base del panel está ocupada por otro programa" | No se guardó nada. Cerrá el otro programa que tiene abierta la base (otra ventana del panel, `python -m nqpanel ingest`, un visor de SQLite, una copia de seguridad) y probá de nuevo. Mientras tanto la pantalla sigue respondiendo: el panel espera como mucho 2 segundos por la base y no 30 como antes del 13-dic |
| *Pausar* contesta con una advertencia sobre el nombre del archivo | El nombre guardado en Ajustes no es válido y la pausa se creó como `pause_trading.txt`. Si en NQMaster cambiaste *Archivo de pausa manual*, la estrategia no la ve: corregí el nombre en Ajustes y volvé a pausar |
| El plan dice "entró, sin cierre" | Hay una entrada real de hoy y falta el evento de cierre: la cuenta ya figura plana o pasó más de un minuto desde la salida (la estrategia se deshabilitó con la posición abierta, o NinjaTrader se cerró). El resultado de hoy del panel puede no incluir esa operación: miralo en la pestaña *Trades* de NinjaTrader |
| El plan avisa "Operación abierta por una salida sobrellenada: Stop loss" (o el verificador, en "Entradas y cierres") | Una salida se ejecutó por más contratos que la posición y abrió una del otro lado; la estrategia avisa `nqm_overfill` y la aplana. Su resultado ya está en el del día. Si se repite, revisá que no haya dos instancias de NQMaster en la misma cuenta |
| El plan dice "no corría" | La estrategia no escribió telemetría durante la ventana de ese setup (NinjaTrader cerrado, estrategia desactivada o desconectada). No significa que no hubo señal |
| El verificador da FALLA en "contada(s) como real(es) con la entrada anterior a la activación" o "con la cuenta plana" y corrés dos NQMaster en la misma cuenta | El verificador no puede separar dos instancias que escriben en el mismo archivo. Usá **una sola instancia de NQMaster por cuenta** y repetí la sesión |
| El verificador avisa "Límite de pérdida: bajó al reactivar la estrategia" (solo en una cuenta real; en Sim cada activación empieza una cuenta simulada nueva y no se avisa) | Al volver a activarla, la estrategia arrancó con un límite más bajo que antes. Si reseteaste la cuenta o empezaste una nueva, es lo esperado. Si no, el pico guardado se perdió: revisá que exista `nqmaster_prop_<cuenta>.txt` en la carpeta de NinjaTrader o cargá el pico en *PropPeakOverride* antes de operar |
| "La cuenta y la estrategia no coinciden" | La cuenta tiene una posición que la estrategia no (o al revés): una orden manual, otra estrategia en la misma cuenta o una posición que quedó de antes. Revisalo en NinjaTrader |

## Para tocar el código

```bash
python3 -m nqpanel demo                                            # panel con datos de demostración (puerto 8766)
python3 -m nqpanel ingest                                          # una pasada de lectura y sale
python3 -m nqpanel verificar nqpanel/state_demo/nt --dias 0        # el verificador sobre los datos de la demo (después de correr la demo una vez); da AVISO de cadencia porque la demo escribe menos fotos que la estrategia
python3 -W ignore -m unittest tests.test_panel tests.test_panel_api tests.test_telemetry    # o bash tools/run_tests.sh
```

- `nqpanel/ingest.py` lee; `metrics.py` y `guard.py` calculan; `overview.py` arma el estado; `dayplan.py` arma el plan del día; `supervisor.py` llama a Claude; `app.py` sirve; `static/` es la interfaz (sin dependencias ni recursos externos).
- El test `Contract` de `tests/test_panel.py` compara las claves que `NQMaster.cs` escribe con las que el panel lee: si cambiás una, falla ahí y no en la PC. El test `Verify` hace lo mismo con la tabla `KEYS` de `nqpanel/verify.py`.
- Variables de entorno: `NQPANEL_NT_DIR`, `NQPANEL_STATE_DIR`, `NQPANEL_PORT`, `NQPANEL_HOST`, `NQPANEL_TOKEN`, `NQPANEL_ALLOWED_HOSTS`.

## Lo que no está probado

- **Nada de esto corrió en Windows.** El 13-dic los dos instaladores se pasaron por PowerShell 7.4.6 en Linux:
  - **Sintaxis:** 0 errores en `tools/instalar_panel.ps1` y `tools/instalar_en_pc.ps1`, y ninguna construcción que solo acepte PowerShell 7 (la PC trae Windows PowerShell 5.1).
  - **`instalar_panel.ps1`, pasos 1 a 4** (Python, entorno, carpeta de NinjaTrader, prueba de lectura), con un doble del Python del entorno que no instala paquetes: termina bien, escribe `config.json`, y una segunda corrida conserva el token y la carpeta elegida.
  - **`instalar_en_pc.ps1`:** copiaba un `GoldMaster.cs` que ya no está en la raíz del repo (quedó en `archive/legacy/`) y se cortaba a la mitad (dejaba `NQMaster.cs` copiado y el grabador de order flow sin copiar). Corregido: copia `NQMaster.cs`, `OrderFlowRecorder.cs` y `BarExporterUTC.cs`, avisa y sigue si falta un indicador, y se detiene antes de tocar nada si falta la estrategia.
  - **Sigue sin probarse:** Windows PowerShell 5.1 en sí, los accesos directos (paso 5), `tools/abrir_panel.bat` y la instalación real de los paquetes. La primera corrida en la PC es la prueba.
- **La telemetría no se compiló en NinjaTrader.** Pasa el stub de sintaxis y los tests con mono, que no sustituyen el F5. El formato real de los archivos se confirma con la primera sesión en Sim: `tools\abrir_panel.bat verificar` hace esa comprobación punto por punto (ver *Verificar la primera sesión en Sim*).
- **El supervisor** se probó de punta a punta con el motor `claude_code` en Linux sobre los datos de demostración (cuatro revisiones reales: dos directas y dos pedidas desde el panel). El motor `api` solo con un cliente simulado.
- **El importador de CSV** se probó con archivos armados a mano en los dos formatos regionales, no con una exportación real de NinjaTrader.
- **El plan del día** se revisó solo contra los datos de demostración. El perfil, el modo y los contratos salen del evento `state`, que todavía no se vio escrito por NinjaTrader. El calendario no tiene feriados: un feriado se muestra como un día normal.
- **La revisión del 12-dic (b)** agregó a la telemetría `spos`, `qty`, `q_mom1030`, `q_cpi09` y `hist`, el estado cada 55 segundos con posición abierta y el uso de `PositionAccount`. Todo eso está razonado sobre la API de NinjaTrader y cubierto por tests estáticos, **no visto en una sesión**: en la primera sesión en Sim hay que comprobar que `pos` y `spos` coinciden, que una operación histórica sale con `hist: true` y que la pausa aparece como confirmada.
- **La revisión del 12-dic (c)** cambió cómo se marca lo virtual: con *Start behavior = Wait until flat* la estrategia sigue virtual hasta que su propia posición queda plana una vez en tiempo real, y todo lo que entra antes de ese momento sale con `hist: true` (también el `fill`). `q_mom1030` y `q_cpi09` valen 0 con el módulo apagado y el tamaño normal cuando el tamaño grande no está permitido. Igual que lo anterior, **razonado y no visto en una sesión**: en Sim, activá la estrategia con una posición histórica abierta y comprobá que las entradas previas al primer momento plano figuran como virtuales y las siguientes como reales.
- **La revisión del 13-dic (r3)** cambió otra vez cómo se marca lo virtual: ya no se comparan relojes. La marca se toma en el momento de cada ejecución de entrada (virtual mientras la estrategia no quedó plana una vez en tiempo real) y el cierre usa la de su entrada; una operación sin entrada vista en tiempo real viene del historial y sale virtual. Con un *Start behavior* distinto de *Wait until flat* la estrategia avisa al activarse (`nqm_startbeh`): ahí una posición del historial sí va a la cuenta y el panel la marca virtual. **Razonado, probado con mono sobre líneas de tiempo supuestas y no visto en una sesión.** Queda abierta una pregunta que solo contesta NinjaTrader: qué hace con una orden de entrada puesta antes del primer momento plano y ejecutada después (ver *La prueba que falta de la marca de lo virtual*).
- **La revisión del 13-dic (r4)** agregó dos casos a la marca de lo virtual: la fase virtual también termina si la posición de la estrategia cruza el plano en una sola ejecución (la ayuda de NinjaTrader dice "reaches or crosses a flat state"), y se recuerda la fase de cada ejecución, también de las salidas, porque una salida sobrellenada abre una posición y es la entrada de esa operación. **Razonado sobre la ayuda, probado con mono y no visto en una sesión.**
- **La revisión del 13-dic (r5)** encontró dos regresiones de la r4 y las arregló: una base llena o dañada (`database or disk is full`) volvía a verse como "aviso" en lugar de "El panel dejó de leer NinjaTrader", y una entrada real que seguía abierta al reactivar la estrategia pasaba el verificador sin aviso (ahora es AVISO: su cierre real no figura como operación del panel). En la marca de lo virtual, la primera ejecución de cada clave (nombre y hora) decide: una ejecución posterior con la misma clave ya no puede pasar a real una operación virtual. **Probado con mono, no visto en una sesión.** Queda documentado sin arreglar: si la estrategia se reactiva con una posición real abierta y la cuenta la conserva, la salida virtual de esa posición escribe un evento `exit` sin marca y el plan del día puede decir "entró, sin cierre" aunque la cuenta siga con la posición.
- **En simulación el saldo incluye las operaciones virtuales** que el panel no cuenta (la estrategia arma el saldo de una cuenta Sim con todas sus operaciones). Después de una fase virtual, el saldo y la suma de operaciones del panel no cierran en una cuenta Sim; en una cuenta real el efectivo solo se mueve con las reales.
- **La escritura de la telemetría es sincrónica** (una línea por evento, en el hilo de la estrategia) y los archivos de días viejos no se borran solos: son unos pocos KB por día y por cuenta. Si el disco del VPS es chico, borrá a mano los de más de unos meses.
- Los 172 tests del panel (127 en `tests/test_panel.py`, 37 en `tests/test_panel_api.py` y 8 en `tests/test_telemetry.py`) cubren la lectura, las cuentas, los permisos, el plan del día, la API y la forma de la telemetría; no cubren la interfaz, que se revisó a mano con capturas en 1440 px y 390 px.
