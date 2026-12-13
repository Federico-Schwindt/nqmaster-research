# HELIX: sistema sistemático para Binance con capital propio

Un sistema de portafolio sobre perpetuos USDⓈ-M de Binance. Rebalancea una vez por día, no es alta frecuencia.
Tiene investigación pre-registrada, el mismo código para backtest y operación, control de riesgo en capas, un supervisor que corre sobre Claude y un panel web.

Leé primero [`PLAN.md`](PLAN.md): dice qué se puede esperar en plata, en tres casos, y cómo se pasa de papel a dinero real.

## Qué pasó la validación

Protocolo fijado antes de mirar resultados ([`research/PROTOCOLO.md`](research/PROTOCOLO.md)): se elige en 2020-23 y se comprueba en 2024-26 sin re-optimizar. Resultado completo en [`research/RESULTADOS.md`](research/RESULTADOS.md).

| Familia | Elegida | Veredicto | Sharpe IS | Sharpe OOS | CAGR OOS |
|---|---|---|---|---|---|
| A. Tendencia | `A\|mezcla\|LO\|N20` | rechazada | 1,18 | 0,07 | −0,6 % |
| **B. Momentum de sección cruzada** | `B\|k14\|mom\|N20` | **aceptada, es lo que opera** | 1,22 | 0,76 | +13,0 % |
| C1. Carry de funding | `C1\|k3\|N40` | rechazada | 1,16 | −0,22 | −6,0 % |
| C2. Cash-and-carry | `C2\|thr0\|k7` | aceptada, no automatizada | 8,51 | 9,30 | +4,7 % |
| D. Machine learning | `D\|h3\|N40` | rechazada, corre en sombra | 0,78 | 0,54 | — |

- De 64 configuraciones, 19 pasan el filtro de IS y 7 también pasan OOS. Seis de esas siete son cash-and-carry.
- La manga B compra los perpetuos que más subieron en 14 días y vende los que menos, entre los 20 más líquidos, con peso inverso a la volatilidad.
- El cash-and-carry pasa la regla pero hoy rinde como una letra del Tesoro, necesita spot y transferencias, y no está automatizado.
- **El script "ZigZag PA V4.1" de TradingView sobre SOLUSDT no pasa** (anexo I, `research/ZIGZAG_PA.md`): lo que muestra TradingView sale de un repintado de Pine v1; sin mirar el futuro el bruto por operación es cero y las 6 versiones pierden.
- **NQMaster sobre el perpetuo del Nasdaq (QQQUSDT) no pasa**: profit factor 0,57 con comisión taker contra 1,58 en MNQ. La comisión de Binance es más de 15 veces el costo de MNQ. Módulo por módulo tampoco (anexo H): eligiendo con 2020-23, ningún módulo paga la comisión taker.

## Probarlo en tu máquina

```bash
cd binance
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
python -m pytest tests -q                    # 84 tests, no necesitan internet ni claves
```

Para ver el panel con datos de demostración (sintéticos, marcados como DEMO):

```bash
export HELIX_STATE_DIR=/tmp/helix_demo
python -m helix.panel.demo_seed /tmp/helix_demo/helix.sqlite
python -m helix panel                        # imprime el token; abrí http://127.0.0.1:8787/#token=EL_TOKEN
```

Para verlo con historia real hay que bajar los datos (unos 560 MB) y reproducirla:

```bash
unset HELIX_STATE_DIR
python -m helix download                     # archivo público de Binance, no pide claves
python -m helix load-research                # carga research/results.json al estado
python -m helix replay --start 2024-01-01    # pasa 2024-26 por el mismo corredor que opera en vivo
python -m helix panel
```

Capturas del panel con esa historia: [`docs/panel_resumen.jpg`](docs/panel_resumen.jpg), [`docs/panel_mapa.jpg`](docs/panel_mapa.jpg), [`docs/panel_investigacion.jpg`](docs/panel_investigacion.jpg), [`docs/panel_ajustes.jpg`](docs/panel_ajustes.jpg).

## Servidor

1. **Región.** Binance rechaza con HTTP 451 las regiones que no atiende. Un VPS en Estados Unidos (por ejemplo el de NinjaTrader en Nueva York o Chicago) no sirve para esto. El servidor tiene que estar en una región que Binance atienda y que corresponda a tu cuenta. No uses proxy ni VPN para saltear ese bloqueo.
2. **Usuario y código.**
   ```bash
   sudo useradd -r -m -d /var/lib/helix -s /bin/bash helix
   sudo git clone <tu repo> /opt/nqmaster-research && sudo chown -R helix /opt/nqmaster-research
   sudo -iu helix
   cd /opt/nqmaster-research/binance
   python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
   cp .env.example .env && chmod 600 .env     # completalo ahí, nunca en el repo
   ```
3. **Datos e investigación.**
   ```bash
   .venv/bin/python -m helix download          # historia completa; con --since 2025-01 alcanza para operar
   .venv/bin/python -m helix load-research
   .venv/bin/python -m helix doctor            # todo en OK antes de seguir
   ```
4. **Supervisor con tu suscripción de Claude Code** (opcional, ver más abajo).
   ```bash
   sudo npm install -g @anthropic-ai/claude-code
   claude setup-token                          # como usuario helix; pegá el token en .env: CLAUDE_CODE_OAUTH_TOKEN=...
   .venv/bin/python -m helix set llm_backend claude_code
   .venv/bin/python -m helix supervisor --dry  # muestra lo que le mandaría a Claude, sin llamarlo
   ```
5. **Servicios.**
   ```bash
   sudo cp deploy/helix-runner.service deploy/helix-panel.service /etc/systemd/system/
   sudo systemctl daemon-reload && sudo systemctl enable --now helix-runner helix-panel
   journalctl -u helix-runner -f
   ```
6. **Entrar al panel.** Escucha solo en `127.0.0.1:8787`. Desde tu PC: `ssh -L 8787:127.0.0.1:8787 usuario@servidor` y abrí `http://127.0.0.1:8787/#token=...` (el token está en `state/panel_token` o en `HELIX_PANEL_TOKEN`). Si lo querés público, ponelo detrás de un proxy con TLS; no abras el puerto tal cual.

El sistema arranca en modo `paper`. Para pasar a `testnet` y después a `live` seguí las fases de [`PLAN.md`](PLAN.md).
Los servicios leen el `.env` al arrancar: después de editarlo, `sudo systemctl restart helix-runner helix-panel`.
Al cambiar de modo el corredor reinicia solo la referencia de drawdown, pero la curva del panel queda mezclada; lo prolijo es `reset --yes` antes de cada cambio.

## Comandos

Todos son `python -m helix <comando>` desde `binance/`.

| Comando | Qué hace |
|---|---|
| `doctor [--mode testnet\|live]` | Chequea entorno, datos, claves y permisos. No opera |
| `download [--since AAAA-MM] [--symbols A,B] [--refresh]` | Baja velas de 1 h y funding del archivo público |
| `research` | Corre el protocolo entero y reescribe `research/` (lleva varios minutos) |
| `load-research` | Carga `research/results.json` al estado y arma el mapa |
| `replay --start AAAA-MM-DD [--reset]` | Pasa historia real por el corredor en modo papel |
| `run [--once]` | El bucle del servidor: valúa, controla riesgo, rebalancea, despierta al supervisor |
| `panel` | Servidor web del panel |
| `supervisor [--dry] [--backend claude_code\|api]` | Una revisión del supervisor ahora |
| `track` | Lo operado contra el backtest de los mismos días, y el costo real de ejecución |
| `status` | Estado en una pantalla |
| `set CLAVE VALOR` | Cambia un ajuste con las mismas validaciones que el panel |
| `rebase` | Después de un depósito o retiro: reinicia la referencia de drawdown |
| `reset --yes` | Borra la historia local de operación (papel o replay). No toca la cuenta de Binance |

Después de un `replay` hay que correr `reset --yes` antes de `run`: el corredor se niega a mezclar historia reproducida con operación nueva.

## Cómo está armado

| Carpeta | Contenido |
|---|---|
| `helix/research/` | Motor de backtest paso a paso, universo punto-en-el-tiempo, familias de estrategias, protocolo, informe |
| `helix/live/` | Corredor, riesgo, pesos de hoy, feed de datos, seguimiento contra el backtest |
| `helix/exchange/` | Adaptador de Binance (real y testnet) y broker de papel con la misma interfaz |
| `helix/brain/` | Supervisor (Claude), mapa de conocimiento, ML en sombra |
| `helix/panel/` | API con token y aplicación web sin dependencias externas |
| `research/` | Protocolo, resultados e informe. Es lo único de datos que va al repo |
| `data/`, `state/`, `.env` | Datos bajados, base SQLite y secretos. Ignorados por git |

El backtest y el corredor usan las mismas funciones para calcular pesos. `replay` lo comprueba: sobre 2024-26 el corredor de papel y el motor dan el mismo resultado (+49,94 % los dos, correlación diaria 1,0).

## Capas de seguridad

1. **Topes en el código** (`helix/settings.py`, `HARD`): apalancamiento bruto 3×, 35 % por activo, volatilidad objetivo 40 %. Ni el panel ni el supervisor los pasan.
2. **Ajustes del panel**, dentro de esos topes: escala de riesgo, volatilidad objetivo (20 %), tope bruto (2×), peso por activo (25 %), interruptor por caída (25 %), stop de catástrofe por posición (100 % en contra), banda sin operar (1 %).
3. **Supervisor**: solo puede bajar su propia escala de riesgo (entre 0 y 1) y pausar. No puede levantar una pausa, cambiar de modo ni tocar otro ajuste.
4. **Dinero real con doble llave**: modo `live` en el panel y `HELIX_ALLOW_LIVE=1` en el `.env` del servidor.
5. **La clave de Binance**: el adaptador no tiene ninguna función de retiro ni de transferencia, y `doctor` rechaza una clave que permita retirar o que no tenga lista blanca de IP.
6. **Solo mangas validadas**: con `require_validated` activo, una manga sin veredicto ACEPTADA no opera aunque esté habilitada.

El límite de pérdida diaria (4 %) frena órdenes nuevas hasta el día siguiente; no cierra posiciones. Con un rebalanceo por día casi no actúa: la protección real son el stop por posición, el interruptor por caída y el supervisor.

## Supervisor

Cada 6 horas (ajustable), o cuando lo pedís desde el panel, el corredor le manda a Claude un resumen numérico del estado y recibe un JSON con formato fijo: lectura, régimen, acción de riesgo, alertas, lecciones, experimentos y preguntas para vos. Todo queda en la bitácora y en el mapa.

- `llm_backend = claude_code`: llama a `claude -p` sin herramientas, con tu suscripción (`CLAUDE_CODE_OAUTH_TOKEN`). Al subproceso no se le pasan las claves de Binance ni el token del panel.
- `llm_backend = api`: usa la API de Anthropic con `ANTHROPIC_API_KEY`, con tope de gasto diario.
- `llm_backend = off`: el sistema opera igual; el supervisor no es necesario para rebalancear.

El supervisor detecta problemas operativos (datos atrasados, errores de órdenes, brecha contra el backtest, concentración). No predice el mercado y el sistema no depende de que acierte.

Sobre la suscripción: el camino documentado por Anthropic para uso automatizado es la API con clave. `claude -p` con el token de suscripción funciona y lo probé, pero ese uso cuenta contra los límites de tu plan y queda sujeto a sus condiciones. Si tu plan no lo cubre, cambiá a `api`.

## Qué está probado y qué no

Probado acá:

- 84 tests automáticos, también en un entorno virtual limpio instalado desde `requirements.txt`.
- El protocolo completo sobre datos reales de Binance (2019-2026).
- El corredor de papel contra el motor de investigación sobre 1.064 días reales.
- El bucle en vivo completo contra un Binance simulado que sirve archivos reales: un servidor nuevo arma la misma cartera que la investigación.
- Dos revisiones reales del supervisor por Claude Code (`claude -p`).
- El panel en escritorio y teléfono: sin errores de consola, sin pedidos externos.
- La descarga del archivo público.

No probado, porque desde donde se desarrolló Binance responde 451:

- Ninguna llamada real a la API de trading ni de cuenta, ni en testnet ni en real. El adaptador está probado contra respuestas simuladas.
- El supervisor por API (no había clave).
- Los servicios de systemd corriendo de verdad (solo se verificó la sintaxis).

Por eso las fases de papel y testnet del plan no son un trámite: son la primera vez que este código habla con Binance.

## Límites conocidos

- El backtest no modela el impacto de tus propias órdenes. Con las 20 monedas más líquidas (la menos líquida mueve unos 48 millones de USDT por día en 2026) no pesa con decenas de miles de USDT; con más capital no está medido.
- `replay` no aplica el stop de catástrofe por posición; el corredor en vivo sí, cada minuto.
- La comisión de los perpetuos TradFi no está confirmada; `doctor` la muestra para tu cuenta. El sistema no opera TradFi.
- El archivo público trae meses completos. Lo que falta hasta hoy lo completa el corredor por REST (hasta 66 días).
