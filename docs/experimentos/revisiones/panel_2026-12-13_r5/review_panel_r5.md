> **Nota de archivo (2026-12-13).** Revisión hecha por un agente sobre una copia del repo; las rutas `/tmp/...` son de esa corrida y los scripts están en `scripts/` (sin las copias del repo). Para correr un script contra el repo actual: `R5_WT=<carpeta del repo> python3 -B scripts/<script>.py` desde esta carpeta. `scripts/m01_fix_mutants.py` y `scripts/m02_survivors.py` son las mutaciones de los arreglos, corridas después sobre el repo (restauran cada archivo). Disposición de cada hallazgo (detalle en `docs/guia/changelog.md`, sección "quinta revisión adversarial del panel y de la telemetría (r5)"):
>
> | # | Hallazgo | Disposición |
> |---|---|---|
> | 1 | Salud con la base llena o dañada | Arreglado: un error de SQLite es lectura parada (`ingest.py`, `app.py`); test `Background.test_a_full_or_broken_database_is_a_stopped_reader` |
> | 2 | Entrada real abierta al reactivar da PASA | Arreglado: AVISO en "Entradas y cierres"; el test de la línea 1768 ahora espera `warn` |
> | 3 | Chequeo 14 en Sim y aviso que tapa otro | Arreglado: sin aviso de reactivación en Sim, los avisos juntos con el saldo primero, fila de la guía corregida |
> | 4 | Plan del día: D-a, D-b, D-c, D-d | D-b y D-c arreglados (`old_p` y orden en el mismo segundo); D-d, texto corregido; D-a documentado sin arreglar (cambia el contrato de `exit`) |
> | 5 | Sobrellenado como "fuera del plan" / "sin entrada" | Arreglado en el plan del día y en el verificador (`EXIT_NAME_RE` en `ingest.py`) |
> | 6 | Clave `TeleKey`, última escritura gana | Arreglado (opcional): la primera ejecución de la clave decide; caso 10 en mono, mutante detectado |
> | 7 | Conteo de `virt_sb` | Arreglado: cuenta toda operación virtual de una activación con Start behavior equivocado |
> | 8 | `qty` ≤ 0 tumba al verificador | Arreglado: `.get` y guarda de cantidad; "Tipos" marca `qty` ≤ 0 en fill, exit y trade |
> | 9 | Mutantes que sobrevivían | Tests nuevos para V2-V5 (`m02_survivors.out`: 4 de 4 detectados); D1 lo cubre el test de D-b |
> | 10 | Dedupe con dos instancias y archivo vaciado | Documentado sin arreglar (exige dos instancias por cuenta) |
>
> En `m01_fix_mutants.out` sobrevive un solo mutante (`open_q.get(s, 0)` → `open_q[s]`): es equivalente, porque con la guarda de cantidad la clave siempre existe en ese punto.

# Revisión adversarial r5 del commit `ca25fab` (revisión r4 del panel)

Federico — revisé solo `ca25fab`. Copia del commit en `/tmp/claude-0/s/213661026531/scratchpad/rev5/wt`, y para comparar con el anterior, `8d961cf` (`ca25fab~1`) en `rev5/wt_prev`. Los mutantes y las pruebas de los arreglos corrieron en otra copia, `rev5/mut`. Borré esas dos copias al terminar; para volver a correr esos scripts se recrean con `git worktree add /tmp/claude-0/s/213661026531/scratchpad/rev5/wt_prev ca25fab~1` y `git worktree add /tmp/claude-0/s/213661026531/scratchpad/rev5/mut ca25fab`. Scripts y salidas en `/tmp/claude-0/s/213661026531/scratchpad/rev5/scripts/`. Todo con `python3 -B` y sin `__pycache__`. No toqué el repo ni hice commits.

Severidad, con la escala de la r4: **alto** = pierde o inventa una operación de una cuenta real, rompe una restricción de diseño o hace creer que pausó cuando no; **medio**; **bajo**.
- **Medido**: lo reprodujo un script.
- **Inferido**: sale de leer el código de `NQMaster.cs` o la ayuda de NinjaTrader, sin correrlo en NinjaTrader.

## Resumen

| # | Sev. | Dónde | Hallazgo | Tipo |
|---|---|---|---|---|
| 1 | **medio** | `app.py` + `ingest.py` (salud) | Con la base llena, de solo lectura o dañada, el error «El panel dejó de leer NinjaTrader» ya no sale. Queda un aviso que dice que se reintenta solo, y el panel queda congelado. | Medido, regresión |
| 2 | **medio** | `verify.py` chequeo 7 | Una entrada real que sigue abierta al reactivar, y cuyo cierre real no está en la telemetría, pasó de FALLA a PASA. Ningún chequeo lo marca, y el test nuevo fija ese PASA. | Medido, regresión |
| 3 | bajo-medio | `verify.py` chequeo 14 + guía | AVISO falso «bajó al reactivar» en Sim, donde cada activación abre una cuenta simulada nueva, y además con un consejo equivocado. Ese aviso nuevo también tapa el «saldo por debajo del límite». | Medido; que la estrategia escriba eso en Sim es inferido de su código |
| 4 | bajo | `dayplan.py` | Estados falsos que siguen o son nuevos: una salida virtual resta cantidad real; una reentrada antes de la línea `trade` da «operó» con la posición abierta; la línea `trade` antes que la `exit` también da «operó»; a los 60 s sale «entró» con un texto que dice «cuenta plana» aunque no lo esté. | Medido (dos casos dependen de un orden de eventos inferido) |
| 5 | bajo | consecuencia de la marca r4 | La operación de un sobrellenado ahora se cuenta como real con `sig` = nombre de la salida. El plan la muestra como «Operaciones fuera del plan: Stop loss» y el verificador da AVISO de «cierre sin entrada». | Medido |
| 6 | bajo | `NQMaster.cs` | Con un cruce del plano en fase virtual, la marca depende de si NinjaTrader informa una ejecución o dos parciales, y la clave `TeleKey` puede pasar una operación de virtual a real. Hace falta un sobrellenado en fase virtual. No encontré ninguna secuencia documentada que rompa la marca. | Mono; NinjaTrader inferido |
| 7 | bajo | `verify.py` chequeo 9 | El conteo de `virt_sb` mira el conjunto equivocado: con *Immediately submit*, la operación que sí fue a la cuenta no entra en la cuenta. | Medido |
| 8 | bajo (anterior al commit) | `verify.py` chequeo 7 | Una operación con `qty` ≤ 0 tumba al verificador (`KeyError`). La docstring nueva de `_num` dice que eso ya no pasa. | Medido |
| 9 | bajo | tests | 5 de 10 mutantes de lo nuevo sobreviven. | Medido |
| 10 | bajo (rebuscado) | `ingest.py` dedupe | Dos instancias más un archivo vaciado antes de leer el del día siguiente: se pierde una operación. | Medido |

---

## 1. MEDIO (medido, regresión): base llena, de solo lectura o dañada, y la salud dice que todo anda

**Qué dice el código.** `app.py`, `Worker.tick`:

```python
whole = st.get("busy") or not st.get("read_ok") or "locked" in str(st.get("last_error") or "").lower()
err = ... if st.get("errors") and whole else ""
```

El comentario dice: «la pasada falla si la base estaba tomada o si no pudo leer ningún archivo».

**Qué encontré.**
- En `ingest.scan`, `stats["read_ok"] += 1` se suma también cuando el archivo no tenía nada nuevo (`_tail` devuelve `[]` porque `off == size`). Basta un archivo de ayer ya leído, o un log, para que `read_ok` sea ≥ 1 en cada pasada.
- Un `sqlite3.OperationalError` que no dice «locked» queda tratado como falla de un solo archivo. Ese es el error que da un disco lleno («database or disk is full»), una base de solo lectura o un «disk I/O error».
- Resultado: el archivo de hoy no se guarda nunca, la salud queda `streak 0, error ""` y la única señal es el aviso «El panel no pudo guardar parte de la telemetría… se vuelve a leer solo en la próxima pasada».
- Antes del commit, el mismo caso daba el error «El panel dejó de leer NinjaTrader». El texto de ese error es justamente el que dice «revisá el espacio en disco».

**Script.** `scripts/h01_health_diskfull.py`. Usa un SQLITE_FULL real: `PRAGMA max_page_count` igual al tamaño actual de la base. Hay un archivo de ayer ya leído y el de hoy crece. `scripts/h01_prev.py` es lo mismo sobre `8d961cf`.

**Salida** (`h01_health_diskfull.out` / `h01_prev.out`):

```
ca25fab:  scan 0: errors=1 read_ok=1 busy=False last_error='SIM-1_20261209.jsonl: OperationalError: database or disk is full'
          2) con la base llena: {'streak': 0, 'error': ''}
             alertas de lectura: {'ingesta': ('warn', 'El panel no pudo guardar parte de la telemetría')}
             filas de estado de hoy en la base: 1 | eventos de hoy: 0
8d961cf:  2) con la base llena: {'streak': 4, 'error': 'SIM-1_20261209.jsonl: OperationalError: database or disk is full'}
             alertas de lectura: {'ingesta_parada': ('error', 'El panel dejó de leer NinjaTrader')}
```

Más adelante saltan las alertas de foto vieja, pero culpan a la estrategia («Sin señal reciente de la estrategia»), no al panel.

**Arreglo mínimo, probado.** Una falla de SQLite es de toda la base; un `OSError` es de un archivo.
- En los dos `except` de `scan`: `stats["db_error"] = stats.get("db_error") or isinstance(e, sqlite3.Error)`.
- En `tick`: `whole = st.get("busy") or st.get("db_error") or not st.get("read_ok")`.

`scripts/h02_fix_probe.py` lo aplica en una copia aparte. Los tests `Background` + `Ingest` dan OK, el caso r4 de un archivo ilegible sigue como aviso, y h01 vuelve a dar `ingesta_parada`. Salida en `h02_fix_probe.out`.

## 2. MEDIO (medido, regresión): chequeo 7, una entrada real sin cierre real pasa de FALLA a PASA

**Qué dice el código.** En cada `start`: `open_q.clear(); last_hist.clear()`. El comentario dice: «una activación nueva arranca sin nada propio abierto».

**Qué encontré.**
- Es el caso S1 de la r4. MOM11 entra real (`hist:false`), se deshabilita con la posición abierta y se reactiva. La posición vuelve del historial y cierra virtual. La cuenta queda plana: el stop del bróker o Federico la cerraron por fuera de la estrategia.
- El resultado real de esa posición no está en ninguna línea `trade` y el panel no lo cuenta.
- Antes, el chequeo 7 daba FALLA. El diagnóstico estaba mal («marcas distintas»), pero obligaba a mirar.
- Ahora el chequeo 7 da PASA «todas con su entrada», el 9 da PASA y el 6 da PASA (mi fixture) o, en el fixture del test r4, el AVISO «Posición virtual… Es lo esperado». Ningún chequeo dice que falta un resultado real.
- El test nuevo fija ese PASA: `test_r4_false_alarms_and_false_passes`, línea 1768, `assertEqual(self.check("Entradas")["level"], "ok")`.

**Script.** `scripts/v04_carried.py`.

**Salida** (`v04_carried.out` / `v04_carried_prev.out`):

```
ca25fab:  [PASA ] Entradas y cierres: 1 entrada(s), 1 operación(es) cerrada(s), todas con su entrada   · Resultado: 0 falla(s)
8d961cf:  [FALLA] Entradas y cierres: 1 operación(es) con la entrada y el cierre marcados distinto (virtual / real)
```

**Arreglo mínimo, probado.**
- Al reiniciar, anotar lo real que quedaba abierto: `carried += [(s, ts) for s, q in open_q.items() if q > 0 and last_hist.get(s) is False]`.
- Dar AVISO: «N entrada(s) real(es) seguían abiertas al reactivar; su cierre no figura como operación real: miralo en Executions».

`scripts/v05_fix_probe.py` lo aplica en una copia aparte. v04 pasa a AVISO. El único test que cambia es el de la línea 1768, que tiene que esperar `"warn"`. Salida en `v05_fix_probe.out`.

## 3. BAJO-MEDIO: chequeo 14, AVISO falso en Sim y un aviso que tapa otro

**a) AVISO falso al reactivar en Sim.** Medido el verificador; el comportamiento de la estrategia es inferido de su código.
- `NQMaster.cs`, `PropGoLive`: en una cuenta Sim/Playback sin ciclo simulado, cada activación hace `simBase = netPnl; propPeak = StartBalance`. Es decir, abre una cuenta simulada nueva («a fresh account starts now», revisión M3).
- Si en la activación anterior el límite subió en un cierre de sesión con ganancia, la siguiente arranca con `StartBalance − dd`. Tiene el mismo `start` y el mismo `mode`, así que dispara `react`.
- El aviso y la guía nueva (`panel-local.md`) dicen «el pico guardado se perdió… revisá `nqmaster_prop_<cuenta>.txt`… cargá PropPeakOverride». En Sim no hay archivo prop («Sim / Playback: no prop file»).
- Es justo la sesión para la que existe el verificador, y la guía pide reactivar en esa sesión.
- Script: `scripts/v02_sim_react.py`. Salida (`v02_sim_react.out`):

  ```
  [AVISO] Límite de pérdida: bajó al reactivar la estrategia (1 vez/veces)
          09-12 09:00:01 ET: de 24,400 a 24,000. ... la estrategia perdió el pico del drawdown (archivo nqmaster_prop_<cuenta>.txt ...
  ```

- Con el ciclo simulado encendido (`CycleSim`, que viene en true), la reactivación vuelve a simular el ciclo desde el primer día cargado y el límite puede quedar en cualquier valor. Eso es inferido, sin script.

**b) `react` tapa `under`.** Medido.
- La cadena es `if react … elif drops … elif under`.
- Si en una activación el saldo con lo abierto quedó por debajo del límite y después hubo una reactivación con el límite más bajo, solo sale el aviso de la reactivación.
- Script: `scripts/v01_verify.py`, casos V14a y V14b. Salida (`v01_verify.out`):
  - V14a: `[AVISO] Límite de pérdida: bajó al reactivar…`
  - V14b, el mismo saldo sin reactivar: `[AVISO] … el saldo con lo abierto quedó por debajo en 1 foto(s)`
  - En `8d961cf`, V14a mostraba lo de V14b.

**Arreglo mínimo.**
- No contar `react` cuando la foto dice `sim: true` (en Sim el límite de cada activación es de una cuenta nueva), o al menos cambiar el texto para Sim.
- Informar `under` primero, o los dos en el detalle.
- Corregir la línea nueva de la guía.

## 4. BAJO (medido): plan del día, estados falsos con la lógica por cantidades

Script: `scripts/d01_dayplan.py`. Salidas: `d01_dayplan.out` (ca25fab) y `d01_dayplan_prev.out` (8d961cf).

| Caso | Qué pasa | ca25fab | 8d961cf |
|---|---|---|---|
| D-a | Entrada real; se reactiva con la posición abierta y la cuenta la conserva. La posición vuelve del historial y su **salida virtual escribe un evento `exit`** (el `exit` no lleva `hist`). Cuenta 1, estrategia 0. | `entró` + «Entradas de hoy sin cierre anotado», cuyo texto dice «después la cuenta figura plana» (la cuenta tiene 1) | `virtual` |
| D-b | VOLB sale por stop y vuelve a entrar antes de la línea `trade` de la primera vuelta. La segunda vuelta queda abierta (pos 1). | `operó` | `operó` |
| D-c | La línea `trade` llega antes que la `exit` en el mismo segundo, con una salida parcial (entra con 2, sale 1, queda 1). | `operó` | `operó` |
| D-d | Salida sin foto plana ni línea `trade` todavía; la barra siguiente tarda más de 60 s. | `entró` a los 70 s, con el texto «la cuenta figura plana» | `abierta` |

- **D-a.** Mejora sobre «virtual», pero la causa es que `dayplan` toma toda salida como real. Además, el texto del aviso y el de la guía («la cuenta ya figura plana») no son ciertos en ese camino.
- **D-b.** Lo causa `pend[sig] = 0` en cada `fill`: la línea `trade` de la primera vuelta resta la cantidad de la segunda. No es regresión, pero contradice «por cantidades». Que una reentrada llegue antes de `ProcessClosedTrades` lo armé a mano: es inferido.
- **D-c.** Contradice «una salida parcial no lo da por cerrado». Que el orden `trade` → `exit` pase es inferido: la ayuda solo dice que en Playback «OnExecutionUpdate() puede dispararse en medio de OnBarUpdate()».
- **D-d.** Es regresión, pero transitoria: `Calculate.OnBarClose` escribe la línea `trade` con el primer tick de la barra siguiente. El problema real es el texto.

**Arreglo mínimo, probado para D-b y D-c.**
- En el `fill`, no tirar las salidas pendientes: pasarlas a `old_p` y que la línea `trade` consuma primero `old_p`, después `pend` y por último `open_q`.
- Ordenar con `ORDER BY ts, CASE ev WHEN 'trade' THEN 1 ELSE 0 END, id`.
- `scripts/d02_fix_probe.py`: los tests `DayPlan` dan OK y D-b y D-c pasan a `abierta`. Salida en `d02_fix_probe.out`.

**Para D-a.** Que `NQMaster.cs` escriba `"hist"` también en el evento `exit` y que `ingest` lo guarde como `virtual`. Cambia el contrato: hay que tocar `Contract` en `tests/test_panel.py`.

**Para D-d.** Cambiar el texto a «la cuenta figura plana o pasó más de un minuto desde la salida».

## 5. BAJO (medido): lo que deja en el panel la marca r4 del sobrellenado

La operación que abre un sobrellenado ahora sale `hist:false` con `sig` = `t.Entry.Name` («Stop loss», «StopX», etc.).

- **Plan del día** (`d01_dayplan.out`, D-e): `['Operaciones fuera del plan: Stop loss']`, con el texto «Operaron setups que el plan daba por apagados… Si cambiaste a mano los interruptores…». Además, `dayplan` parsea el `sig` del mensaje como «Stop».
- **Verificador** (`scripts/v03_overfill.py` → `v03_overfill.out`): `[AVISO] Entradas y cierres: 1 cierre(s) sin una entrada escrita antes`.

El resultado se cuenta, que es lo que buscaba la r4. Solo el texto confunde.

**Arreglo mínimo.** En `dayplan` y en el chequeo 7, tratar como «sobrellenado» un `sig` que sea un nombre de salida conocido (`Stop loss`, `Profit target`, `StopX`, `TargetX`, `*X`) en lugar de «fuera del plan» o «sin entrada».

## 6. BAJO (mono; lo de NinjaTrader es inferido): C#, cruce del plano y clave de ejecución

**Qué dice el código.**
- `TeleFlat`: `if (mp != teleStartMp) teleVirt = false;`
- `TeleEntry` también en el camino de salida.
- `TeleKey = Name|Time.Ticks`; `teleEntryHist[key] = teleVirt` (la última escritura gana).

**Qué medí.** Los métodos reales extraídos de `NQMaster.cs`, compilados con `mcs`/`mono`, en el orden de NinjaTrader: `OnExecutionUpdate` y después `OnPositionUpdate`. Script `scripts/c01_mono.py`, salida `c01_mono.out`:

```
C1 cruce en una ejecucion: operacion corta = virtual
C2 cruce en dos parciales (misma hora): operacion corta = real | clave compartida: True
C2b cruce en dos parciales (horas distintas): operacion corta = real
C3 la operacion de z1: antes de z2 = virtual, despues de z2 (mismo nombre y hora) = real
C4 Immediately submit: entrada en tiempo real = real
C5 crece y achica del mismo lado: virtual virtual
```

- La misma orden virtual que cruza el plano queda virtual si NinjaTrader la informa en una ejecución y real si la informa en dos parciales (C1 contra C2). En C2, la posición corta salió de una orden virtual: la cuenta no la tuvo, y contarla como real inventaría un resultado.
- La clave solo puede pasar de virtual a real, porque `teleVirt` nunca vuelve a `true` dentro de una instancia. C3 muestra que una ejecución posterior con el mismo nombre y la misma hora pasa a real una operación virtual.
- Los dos casos necesitan una salida que cruce el plano **en la fase virtual**: un sobrellenado de órdenes simuladas por NinjaTrader. Una vuelta gestionada usa «Close position» más la entrada, que son dos órdenes. Por eso es muy improbable (inferido).
- En tiempo real, `teleVirt` ya es `false`, y los casos 8 y 9 del test r4 dan lo esperado.
- *Immediately submit* no cambia (C4).
- Que crezca y achique del mismo lado sigue virtual (C5), que es lo que dice la ayuda.
- No encontré ninguna secuencia documentada (ejecución antes que posición, parciales, paso a tiempo real con posición, *ImmediatelySubmit*) en la que este commit deje mal la marca de una operación real.

**Arreglo mínimo, opcional.**
- Usar `e.ExecutionId` como clave cuando no esté vacío. `execution.htm` lo documenta como «unique id»; el resto, como hoy.
- O que la primera escritura gane: `if (!teleEntryHist.ContainsKey(k))`.

## 7. BAJO (medido): chequeo 9, el conteo de `virt_sb` no mira lo que dice

- El aviso nuevo agrega «En esas activaciones hay N operación(es) marcada(s) virtual(es) que pudieron ir a la cuenta», pero `virt_sb` solo junta operaciones `hist:true` con la entrada **después** del primer plano.
- Con *Immediately submit*, la que sí fue a la cuenta es la posición del historial: su cierre se manda en vivo y su entrada es anterior al arranque. Esa queda afuera. El conteo casi siempre da 0 y la frase no aparece.
- Script: `scripts/v01_verify.py`, caso V9. Salida: `[AVISO] Marca de lo virtual: la estrategia arrancó con un Start behavior distinto…`, sin conteo, con una operación de esas.
- **Arreglo:** en las activaciones con `sb`, contar todas las `hist:true` de esa activación (con `t_in` anterior a `t0` incluida), o sacar la frase.

## 8. BAJO, anterior al commit (medido): el verificador se cae con `qty` ≤ 0

- La docstring nueva de `_num` dice «un archivo dañado no puede tumbar al verificador». Fuzz con 600 archivos y semilla fija (`scripts/f01_fuzz_verify.py`):
  - ca25fab: 3 trazas, todas `KeyError @ verify.py:307`.
  - 8d961cf: 5 trazas. La r4 arregló las 2 de formato `:+d`.
- Mínimo: una línea `trade` con `qty: 0` → `KeyError 'ORB60'` en `open_q[s] -= o["qty"]`.
- **Arreglo:** `open_q[s] = open_q.get(s, 0) - o["qty"]`, y en «Tipos» contar como mal un `qty` ≤ 0.

## 9. BAJO (medido): huecos de los tests en lo nuevo

`scripts/g01_mutants.py` se corre sobre una copia aparte, borra `__pycache__` antes de cada corrida y restaura el archivo. Salida en `g01_mutants.out`.

**Sobreviven:**
- D1: sacar `pend[sig] = 0`. Es el comportamiento del hallazgo 4, D-b.
- V2: la regla «minoría» de la hora de Nueva York (`len(off)*2 <= len(diffs)` siempre verdadera). Con eso, un reloj adelantado 40 min en **todas** las operaciones daría AVISO en lugar de FALLA, y ningún test lo nota.
- V3: `d < 0` como zona.
- V4: el `start` igual en `react`.
- V5: el margen de 120 s en el chequeo 7.

**Detectados:** la gracia de 60 s, que las salidas resten, la ventana de 10 s de `nqm_startbeh`, las filas `#viejo` a cualquier hora y la salud.

## 10. BAJO, rebuscado (medido): dedupe con dos instancias y un archivo vaciado

- Las filas `#viejo` cuentan «a cualquier hora».
- Escenario: dos instancias, cierres a los dos lados de la medianoche local, y el archivo del día D se vacía (lo borran y NinjaTrader lo vuelve a crear) **antes** de leer el de D+1. La operación de D+1 se descarta.
- Script: `scripts/a01_dedupe.py`, caso A4. Salida: `(1, ['t:SIM-1_20261208.jsonl#viejo']) esperado 2`.
- Exige dos instancias por cuenta, que el runbook no usa. Lo dejaría documentado.

---

## Lo que verifiqué y da bien

- **Tests y stub.** `python3 -B -W ignore -m unittest tests.test_panel tests.test_panel_api tests.test_telemetry`: 168 OK en la copia del commit. `bash tools/nt8_stub/check.sh NQMaster.cs`: sale 0.
- **Dedupe** (`a01_dedupe.out`; las salidas de A1 y A2 son iguales en el commit anterior):
  - dos operaciones idénticas en el mismo archivo (dos parciales) más una copia con nombre válido, leída después o antes del original → 2;
  - copia leída después de vaciar el original → 1;
  - dos instancias a los dos lados de la medianoche → 2. Antes daba 1: el arreglo de la r4 funciona.
  - En la condición SQL nueva, los parámetros están en el orden correcto. El `EXISTS` mira «alguna `trade` del otro archivo en ese segundo», no «la misma». No encontré un caso realista en el que eso importe: el archivo sale de la fecha local de la misma línea, así que el mismo segundo no cae en dos archivos.
- **C#:**
  - el cambio de `TeleFlat` solo puede terminar la fase virtual cuando la estrategia arrancó con posición, y solo si la posición deja ese lado, como dice la ayuda;
  - con arranque plano o con *Immediately submit* no cambia nada;
  - una carrera entre `OnPositionUpdate` y la activación se corrige sola, porque `OnStateChange(Realtime)` vuelve a asignar `teleVirt`;
  - los nombres de las salidas (`Stop loss`, `Profit target`, `StopX`, `TargetX`, `<sig>X`, `Sell`, `Buy to cover`) nunca coinciden con los de las entradas, que son las señales de los módulos (revisé que no se repiten). Por eso la `TeleEntry` del camino de salida no puede pisar la clave de una entrada.
- **Plan del día:**
  - la entrada real con cierre virtual que la r4 quería mostrar sale `entró`;
  - la salida parcial con el orden normal (`exit` y después `trade`) sale `abierta`;
  - un setup que cierra mientras otro sigue abierto sale `entró` al minuto;
  - lo virtual no tapa lo real.
- **Verificador:**
  - el aviso `nqm_startbeh` ya no tapa la FALLA de otra activación (lo pinchó el mutante V1);
  - el chequeo 8, en Sim, compara `StartBalance + netPnl − simBase` contra las mismas `ProfitCurrency`, así que $0,25 alcanza;
  - el chequeo 10 no tiene un PASA falso nuevo: una zona horaria mal puesta corre todas las operaciones, que son mayoría o una hora justa → FALLA;
  - la traza con `pos` no entero desapareció (fuzz).
- **Salud.** Un archivo ilegible por `OSError` con el resto bien da aviso y no el error, como pide la r4. El problema del hallazgo 1 es solo con los errores de SQLite.

## Lo que no pude verificar

- **Comportamiento real de NinjaTrader:**
  - si en la fase virtual una salida puede cruzar el plano en una sola ejecución (sobrellenado de órdenes simuladas);
  - si lo informa en una ejecución o en partes;
  - la precisión de `Execution.Time`;
  - si `Trade.Entry` de la operación inversa de un sobrellenado es la misma ejecución que llega a `OnExecutionUpdate`;
  - si una línea `trade` puede escribirse antes que la `exit` de la misma salida fuera de Playback.
- **Qué escribe de verdad la estrategia** en Sim al reactivar (hallazgo 3a) y con `CycleSim` encendido. Lo saqué de `PropGoLive` y `PropSessionStart`, sin correrlo.
- **F5** en NinjaTrader y la interfaz web.
- **El arreglo propuesto para D-a** (agregar `hist` al evento `exit`): no lo probé porque cambia el contrato de la telemetría.
