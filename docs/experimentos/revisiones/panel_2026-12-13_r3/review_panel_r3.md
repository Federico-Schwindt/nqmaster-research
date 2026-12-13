# Revisión adversarial r3 del panel local y de la telemetría (2026-12-13)

Tercera revisión adversarial de `nqpanel/` y de la región de telemetría de `NQMaster.cs`. La hizo un agente revisor sobre una foto del commit `b0e1f9d` (el de "los 14 hallazgos" de la segunda revisión). Abajo, primero qué se hizo con cada hallazgo y después el informe del revisor tal como lo entregó (solo se acortaron las rutas de sus archivos temporales).

Resultado del revisor: **0 hallazgos altos, 3 medios, 8 bajos.** Ningún camino pierde una operación de una cuenta real ni rompe una restricción dura.

## Cómo repetirlo

```bash
cd docs/experimentos/revisiones/panel_2026-12-13_r3
python3 -W ignore s01_dedupe.py        # y s02 ... s06: corren contra el árbol de trabajo, en una carpeta temporal
```

- `antes/` tiene la salida de cada script sobre el commit revisado; `despues/`, sobre el código corregido.
- `s07_mutants.py` y `s08_cs_logic.py` corren contra una foto del commit revisado (instrucciones en su encabezado). Lo que probaba `s08` (la marca por reloj) se reemplazó; su sucesor es `tests/test_telemetry.py::TelemetryMono.test_virtual_mark_on_timelines`.

## Qué se hizo con cada hallazgo

| # | Hallazgo | Disposición |
|---|---|---|
| 1 | El hilo de lectura muere si la base sigue ocupada más de una pasada | **Corregido.** `Worker._run` envuelve cada pasada, los latidos no lanzan (`Worker._beat`, `ingest._beat`), una base tomada corta la pasada (`ingest._locked`) y el aviso nuevo `ingesta_parada` sale de la memoria del proceso (`Store.ingest_health`, `guard.ingest_stuck`). Tests: `Background.test_the_reading_thread_never_dies`, `Guard.test_a_reader_that_stopped_is_an_error`, `Ingest.test_a_heartbeat_that_cannot_be_saved_does_not_raise` |
| 2 | `hist` se decide por la hora de la entrada | **Corregido en lo que se puede probar acá; una pregunta queda para Sim.** La marca se toma en cada ejecución de entrada (`TeleEntry`) y el cierre usa la de su entrada (`TeleVirtual(Execution)`); ya no hay relojes (`teleLiveAt`, `teleRealFrom`, `teleExitAt` eliminados). Test con mono sobre 9 líneas de tiempo. No se usó `Order.IsBacktestOrder`: su valor para una orden virtual en tiempo real no está documentado y acá no se puede ver. Lo que sigue abierto (qué hace NinjaTrader con una orden de entrada puesta antes del primer momento plano) lo cubren: un aviso del panel cuando la cuenta figuró plana durante toda una operación "real" (`ingest._flat_while_open`; la operación se cuenta igual), una FALLA del verificador en ese caso, y la receta de Sim de `docs/guia/panel-local.md` |
| 3 | `build_overview` escribe en un camino de lectura | **Corregido.** Escritura protegida, marca del futuro corregida con o sin pausa (no con `min(seen, now)`, que dejaba el aviso de pausa ajena apagado mientras la marca guardada siguiera adelante: se reescribe una vez), `record=False` para la revisión de prueba. Tests: `Guard.test_pause_seen_is_bounded_and_never_breaks_the_view`, `Supervisor.test_a_dry_run_writes_nothing` |
| 4 | Con *Immediately submit* la posición del historial es real y sale `hist: true` | **Corregido con aviso.** `Warn("nqm_startbeh", ...)` al activarse, AVISO en el verificador, fila en la tabla de alertas y regla en el runbook |
| 5 | Dedupe entre archivos | **Corregido (B) y (D).** Las filas `#viejo` de otro archivo cuentan; los eventos se deduplican por contenido entre archivos. **(A) sin cambio:** el mismo día de mercado repetido en Playback en dos días de PC deja una operación y dos eventos `trade`; solo afecta Playback. **No se hizo** exigir que el nombre del archivo empiece con la cuenta de cada línea: habría que repetir en Python el saneado de nombres de C#, y un desacuerdo descartaría líneas reales |
| 6 | Plan del día | **Corregido.** *Abierta* por setup, estados *entró, sin cierre* y *virtual*, *apagado hoy* con 0 contratos, entradas fuera del plan. Tests: `DayPlan.test_an_entry_without_its_close_and_a_virtual_one`, `test_module_the_strategy_switched_off_today` |
| 7 | La interfaz no acompaña los estados nuevos | **Corregido** (`style.css`, `views.js`) |
| 8 | *Pausar* contesta bien sobre un archivo que la estrategia quizá no mira | **Corregido.** La respuesta trae `warning` y la interfaz la muestra. Test: `Api.test_pause_warns_when_the_saved_file_name_is_not_valid` |
| 9 | Cuenta fantasma "acct" | **Corregido.** Test: `Ingest.test_an_account_that_is_not_text_is_a_bad_line` |
| 10 | En Sim el saldo incluye las operaciones virtuales | **Documentado** en la guía (*Lo que no está probado*). Es de la estrategia y anterior al panel |
| 11 | `x()` / `ins()` sin rollback | **Corregido.** Test: `Ingest.test_a_failed_write_leaves_no_open_transaction` |
| — | Mutantes sin test (M11 a M18, M25) | **Cubiertos.** 43 mutaciones probadas después de los arreglos (34 de los arreglos nuevos y 9 de la lista del revisor), 43 detectadas |

Un cambio que no pidió la revisión: `nqpanel/graph.py` borraba los guiones bajos de los nombres de archivo en los resúmenes del mapa (`docs/PLAN2026-12-12exp12.md`); ahora solo saca los de énfasis.

Verificación después de los arreglos: `bash tools/run_tests.sh --rapido`, `bash tools/nt8_stub/check.sh NQMaster.cs` (sale 0) y `python3 tools/propcycle_test/run_test.py` (0 diferencias). **Sigue sin compilarse con F5 y sin verse en una sesión.**

---

## Informe del revisor

Revisión adversarial del commit b0e1f9d (panel y telemetría, "los 14 hallazgos"). Resultado: ningún hallazgo ALTO, 3 MEDIO, 8 BAJO. No encontré ningún camino por el que se pierda un trade de cuenta real ni se rompa una restricción dura.

Contexto de la medición
- El árbol de trabajo estaba siendo modificado por otra sesión mientras revisaba (`nqpanel/verify.py`, `tests/test_panel.py`, `nqpanel/__main__.py`). Por eso todo se midió sobre una foto del commit: `git archive b0e1f9d` extraído en `snap`. No toqué nada del repositorio.
- Para repetir: `cd /tmp/claude-0/s/213661026531/scratchpad/review_r3 && PYTHONPATH=snap python3 -W ignore <script>`. `s07_mutants.py` y `s08_cs_logic.py` van sin PYTHONPATH.
- Base: 131 tests OK (`tests.test_panel`, `tests.test_panel_api`, `tests.test_telemetry`); `bash tools/nt8_stub/check.sh NQMaster.cs` sale 0.

## Hallazgos

**1. MEDIO — el hilo de ingesta muere si la base sigue ocupada más de una pasada; la promesa "se reintenta, con aviso" no se cumple**
- Dónde: `nqpanel/app.py:232-255` (`Worker.tick` y `_run`) y `nqpanel/ingest.py:323`.
- Qué pasa: el `store.beat(...)` final de `scan` y el `store.beat(...)` dentro del `except` de `tick` no están protegidos, y `_run` no tiene `try`. Con la base tomada, el propio manejador lanza `OperationalError` y el hilo termina. `app.py` no cambió en este commit (es previo), pero anula el arreglo del `except Exception` por archivo.
- Reproducción: `s06_worker_dies.py`
  ```
  1. arranque normal: hilo vivo = True | fotos = 1
  [hilo nqpanel-worker] termina con OperationalError: database is locked
  2. base tomada durante 2 s: hilo vivo = False
  3. base libre hace 1 s: hilo vivo = False | trades en la base = 0 | heartbeat ingest dice: ... "ok": true}
  4. avisos del panel: ['sin_senal'] (no 'ingesta')
  ```
  También `s02_ingest_errors.py` caso (b): `Worker.tick()` lanza `OperationalError: database is locked`.
- Consecuencia: el panel queda congelado con el último heartbeat en "ok", sin aviso `ingesta`; solo aparece un `sin_senal` que apunta a NinjaTrader, no al panel. En el JS no hay ningún indicador de edad del heartbeat.
- Arreglo: `try/except` alrededor del `beat` del manejador y alrededor de `tick()` en `_run`; aviso en `guard.alerts` cuando el heartbeat de ingesta tiene más de N segundos con el worker encendido; mostrar esa edad en la interfaz.

**2. MEDIO (no verificable acá, necesita Sim) — `hist` se decide por la hora de la entrada, pero NinjaTrader decide virtual/real por orden**
- Dónde: `NQMaster.cs:513` (`TeleFlat`), `:515` (`TeleVirtual`: `entryTime <= teleLiveAt || entryTime < teleRealFrom`), `:679` (arranque), `:2569` (`hist` del fill), `:2579` (`teleExitAt`).
- Qué pasa, cuatro casos sobre el texto real de `TeleFlat`/`TeleVirtual` compilado con `mcs -langversion:5` y líneas de tiempo supuestas: `s08_cs_logic.py`
  - Caso 1, respuesta a (a) "¿un trade REAL puede salir `hist:true`?": sí. `Entry.Time` es hora de la ejecución y `teleRealFrom` sale de `Core.Globals.Now`. Con el reloj de la PC 2 s adelantado, una entrada real a las 10:00:00.350 tras un primer flat registrado a las 10:00:02.100 da fill `hist:false` y trade `hist:true`: real marcado virtual, y fill y trade se contradicen.
  - Caso 2, respuesta a (b) "¿un VIRTUAL puede salir `hist:false`?": sí, si NinjaTrader mantiene virtual una orden de entrada colocada antes del primer flat y ejecutada después (stops de VOLB 09:30→15:00, ORB60, límites LON/ICT). Sale fill `hist:false`, trade `hist:false`.
  - Caso 3: entrada y salida virtuales con el mismo timestamp de barra (10:11:00, reloj de PC 10:10:20) dan trade `hist:false`.
  - `teleExitAt` solo se actualiza dentro de `if (exitMod != null)`, o sea solo para salidas atribuidas a un módulo.
- Documentación: "the strategy places all trades virtually until the Strategy Position reaches or crosses a flat state", luego "places all future orders live" (https://static.ninjatrader.com/support/helpGuides/nt8/syncing_account_positions.htm). "When starting a strategy on real-time data, the starting behavior will renew any active historical orders" y los reenvía a la cuenta (https://static.ninjatrader.com/support/helpGuides/nt8/advanced_order_handling.htm). Ninguna de las dos dice qué pasa con una orden virtual en espera en el momento del primer flat, ni en qué reloj viene `time` (https://static.ninjatrader.com/support/helpGuides/nt8/onexecutionupdate.htm).
- Arreglo: decidir por entrada y no por hora. Al llegar el fill de entrada, guardar si es virtual (por id de ejecución u orden; evaluar `Order.IsBacktestOrder`, https://static.ninjatrader.com/support/helpGuides/nt8/order.htm) y que `TeleTrade` lea ese dato. Ampliar la receta de Sim de `docs/guia/panel-local.md:165` con una entrada stop en espera que cruce el primer flat, comparando `PositionAccount` contra `Position`.

**3. MEDIO/BAJO — `build_overview` ahora escribe en un camino de lectura**
- Dónde: `nqpanel/overview.py:29-33` (`store.set("pause_seen_ts", now)`).
- Reproducción: `s02_ingest_errors.py` y `s04_dayplan_pause.py`
  - (c) con archivo de pausa presente y base tomada, `build_overview` lanza `OperationalError`; sin pausa responde bien. Afecta `/api/state`, `/api/dayplan` y la foto del supervisor, justo cuando está pausado.
  - (d) `SUP.run_once(st, dry=True)` con pausa presente deja `pause_seen_ts` en la tabla de ajustes, contra su docstring "no llama, no escribe".
  - s04 (4): un `pause_seen_ts` en el futuro (vista armada con el reloj +3 h estando pausado) solo se corrige mientras hay pausa. Una pausa realmente ajena queda sin `pausa_ajena` hasta que el reloj pasa `seen + 150 s`.
- Arreglo: `try/except` alrededor de la escritura, acotar siempre `seen = min(seen, now)`, y no escribir en corridas `dry` (o guardarlo en memoria).

**4. BAJO/MEDIO — con Start behavior `ImmediatelySubmit*` la posición histórica es real en la cuenta y su trade sale `hist:true`**
- Dónde: `NQMaster.cs:679`.
- Razonamiento: `ImmediatelySubmit` "starts executing orders immediately" e `ImmediatelySubmitSynchronizeAccount` "submits one or more market orders to reconcile the Account Position" (https://static.ninjatrader.com/support/helpGuides/nt8/syncing_account_positions.htm). `s08_cs_logic.py` caso 4: trade `hist:true`, que el panel lee como "no llegó a la cuenta". El default es `WaitUntilFlat` (línea 555) y el runbook no menciona Start behavior.
- Arreglo: `Tele` de aviso al arrancar si `StartBehavior` no empieza con `WaitUntilFlat`, o un indicador distinto de `hist`.

**5. BAJO — dedupe entre archivos (`_insert_trade`)**
- Dónde: `nqpanel/ingest.py:142-148`; `other` excluye `src LIKE '%#viejo'`.
- Reproducción: `s01_dedupe.py`
  - (B) original leído, copia con nombre válido ("Copia de SIM-1_20261209.jsonl"), luego el original se achica (fila a `#viejo`) y se relee la copia: trade DUPLICADO (n=2).
  - (A) el mismo día de mercado en Playback corrido en dos días de PC: el segundo trade se descarta, pero quedan 2 eventos `trade`. Repetido dentro del mismo archivo se conservan los dos. Solo afecta Playback/Sim.
  - (D) una copia con nombre válido (`SIM-1_20261209_20261209.jsonl`) sigue duplicando eventos: aviso "2 avisos de NQMaster" por uno.
- Arreglo: incluir las filas `#viejo` en `other`; exigir que el prefijo del archivo sea la cuenta saneada de cada línea; deduplicar eventos por contenido.

**6. BAJO — plan del día**
- Dónde: `nqpanel/dayplan.py:182-189, 200-203, 225`.
- Reproducción: `s04_dayplan_pause.py`
  - (1) fill real sin evento `trade` (estrategia deshabilitada con posición abierta): MOM11 muestra "sin señal" aunque entró, y vuelve a "abierta" cuando abre otro módulo (VW13).
  - (2) una entrada virtual en su ventana muestra "sin señal".
  - (3) con `q_mom1030=0`, MOM1030 dice "apagado hoy" pero la fila sigue con cantidad 8.0 y pérdida típica −1119.
  - `opened` ignora señales que no están en el plan.
- Arreglo: atar `opened` al módulo y cerrarlo al ver la cuenta plana; estado propio para la entrada virtual; poner cantidad y riesgo en 0 en "apagado hoy".

**7. BAJO — interfaz no acompaña los estados nuevos**
- `nqpanel/static/style.css:471-475`: sin regla para `data-st="abierta"` ni `"apagado hoy"`.
- `nqpanel/static/views.js:431`: la lista `off` no incluye 'apagado hoy'.
- `nqpanel/static/views.js:857`: el mapa `EV` no tiene 'virtual'.

**8. BAJO — Pausar responde `{"paused": true}` sobre un archivo que la estrategia quizá no mira**
- Dónde: `nqpanel/app.py:493-504` con el respaldo de `nqpanel/settings.py:79-80`.
- Reproducción (`s06_worker_dies.py`): nombre guardado "pausa" → `set_pause` devuelve True y crea `pause_trading.txt`; el archivo `pausa` no existe. Solo lo delatan el aviso `archivo_pausa` y, a los 150 s, `pausa_no_tomada`.
- Arreglo: devolver una advertencia en la respuesta de `/api/pause` cuando se usó el nombre de fábrica.

**9. BAJO — cuenta fantasma "acct"**
- Dónde: `nqpanel/ingest.py:171`.
- Reproducción (`s06_worker_dies.py`): líneas con `"acct":0`, `[]` o `false` → bad = 0, cuentas = ['acct'].
- Arreglo: rechazar cualquier `acct` que no sea cadena no vacía, sin depender de la veracidad del valor.

**10. BAJO — en Sim el saldo incluye los trades virtuales que el panel excluye**
- `AcctCash()` para Sim es `StartBalance + netPnl - simBase` y `netPnl` incluye virtuales. Tras una fase virtual, saldo y P&L no cierran. Es previo al commit, pero confunde justo la verificación en Sim del hallazgo 2.

**11. BAJO — `x()`/`ins()` no hacen rollback al fallar**
- Dónde: `nqpanel/store.py:104-118`. La conexión queda con `in_transaction=True`. Se recupera sola en la pasada siguiente (`s05_wedged.py`: errors=0, trade ingerido).

## Preguntas de C# que pediste
- (a) y (b): sí en ambos casos, ver hallazgo 2.
- (c) `!StartBehavior.ToString().StartsWith("WaitUntilFlat")` es C# 5 válido (propiedad y tipo con el mismo nombre resuelven bien; la precedencia queda `(!A || B) ? x : y`) y cubre `WaitUntilFlat` y `WaitUntilFlatSynchronizeAccount`. Los 5 valores del enum: https://static.ninjatrader.com/support/helpGuides/nt8/startbehavior.htm
- (d) Orden correcto según la documentación: `OnPositionUpdate` "typically called after OnExecutionUpdate()" (https://static.ninjatrader.com/support/helpGuides/nt8/onpositionupdate.htm). Reservas: "typically" no es garantía, y con Rithmic/IB "multiple fills at the same time... might result in an incorrect OnPositionUpdate". La mezcla de relojes es el hallazgo 2.
- (e) Sin hallazgos. La región de telemetría (94 líneas, `tele_region.cs`) solo usa `File.AppendAllText` y `Directory.CreateDirectory`; no hay llamadas de órdenes, lecturas ni borrados; no hay sintaxis posterior a C# 5 (`?.`, `$"`, `nameof`, `=>`); ningún parámetro usa palabra contextual (los nuevos son `sig, mult, q, mp, entryTime`).

## Arreglos verificados como realmente arreglados
Por test de mutación (`s07_mutants.py`: revierto el arreglo en una copia y el test falla) o por script propio:
- filtro de nombre de archivo, dedupe entre archivos en el caso de copia simple, `except` por línea y por archivo en telemetría, rollback de `batch()` incluso anidado, `acct` no cadena, fill `hist` → `virtual`, `set_pause` (symlink y apertura exclusiva), gemelos en migración, respaldo de `settings.load()`, aviso `archivo_pausa`, margen de `pause_ack` ajena, `posicion` con 2 fotos, `sin_senal` y cuenta inactiva con posición, 'abierta' y 'apagado hoy', `hist` en el demo.
- Migración `_migrate`: sin hallazgos. 5 estados (`s03_migrate.py`: base vieja con filas que difieren solo por NULL, corte tras RENAME, corte con panel viejo corriendo, corte limpio, caída antes del DROP) sin pérdida ni duplicados; reabrir es idempotente.
- Líneas de datos: 9.840 líneas de fuzz contra `_tele_line`, ninguna excepción escapa de `DATA_ERRORS`. Sin atasco determinista por datos.
- `q_mom1030`/`q_cpi09` por `TeleHwQty` coinciden con la regla de entrada (`NQMaster.cs:1374-1375`).

## Tests vacíos o sin cobertura
- `tests/test_telemetry.py::test_review_fixes_of_2026_12_12_c`: son comparaciones de texto. Detectan cualquier edición pero no prueban semántica. Hay `mcs` disponible; se puede ejecutar `TeleFlat`/`TeleVirtual`/`TeleHwQty` como hace `s08_cs_logic.py`.
- Mutantes que ningún test detecta:
  - M11: quitar `stats.update(snap)`.
  - M12 y M13: `except` por archivo y por línea de la rama de LOGS.
  - M14: `DATA_ERRORS` sin las clases de sqlite.
  - M15 y M16: `pause_seen` sin la corrección de reloj hacia atrás y sin el freno de 20 s.
  - M17 y M18: `opened` sin `(held or ts >= a["state_ts"])` y sin `src LIKE 't:%'`.
  - M25: preservación de ids en la migración.

## Restricciones duras
Sin hallazgos. Las únicas escrituras en la carpeta de NinjaTrader son `nqpanel/ingest.py:385` (`open(p,"x")`) y `:393` (`unlink`), ambas en `set_pause` sobre el nombre validado. El supervisor solo llama `set_pause(..., True, ...)` y `LLM_WRITABLE = ()`. No hay código que envíe órdenes. Residuo despreciable: en carrera, un symlink colgante hace que `set_pause` devuelva True sin pausar (requiere atacante local).

## Lo que no pude comprobar
- Comportamiento real de NinjaTrader: compilación F5; si `OnPositionUpdate(Flat)` dispara para la posición virtual en `State.Realtime`; qué hace con órdenes virtuales en espera al primer flat; el reloj del `time` de ejecución.
- Semántica de archivos en Windows/OneDrive.
- Los hilos del foro de NinjaTrader dieron 404.
