> **Nota de archivo (2026-12-13).** Revisión hecha por un agente sobre una copia del repo; las rutas `/tmp/...` son de esa corrida y los scripts están en `scripts/` (sin la copia del repo, las mutaciones ni las páginas de ayuda de NinjaTrader que bajó). Disposición de cada hallazgo (detalle en `docs/guia/changelog.md`, sección "cuarta revisión adversarial del panel y de la telemetría (r4)"):
>
> | # | Hallazgo | Disposición |
> |---|---|---|
> | 1 | Sobrellenado marcado virtual | Arreglado en `NQMaster.cs` (se recuerda cada ejecución) + cruce del plano (punto 12) |
> | 2 | Dos instancias y medianoche local | Arreglado en `ingest.py` |
> | 3 | Límite que baja al reactivar | Arreglado: AVISO en el chequeo 14 |
> | 4 | `nqm_startbeh` viejo tapa una FALLA | Arreglado: el aviso cuenta solo para su activación |
> | 5 | FALLA falsa al reactivar | Arreglado: el chequeo 7 empieza de cero en cada activación |
> | 6 | Plan del día esconde una entrada real | Arreglado: estado por cantidades de cada setup |
> | 7 | S2 / W1 (dos instancias) | Documentado: una instancia por cuenta, el texto de la FALLA lo dice |
> | 7 | S3 (cierre escrito tarde) | Arreglado: AVISO si es la minoría |
> | 7 | W3 (rebuscado) | Sin cambio |
> | 8 | D4 (salida parcial) y D2 con evento de salida | Arreglados; D2 sin evento de salida y D3 quedan documentados |
> | 9 | `ingesta_parada` con un archivo ilegible | Arreglado; el falso negativo con todas las líneas rotas queda documentado |
> | 10 | Copia leída antes del original | Documentado (exige copiar a mano con nombre válido) |
> | 11 | S9 traza, S6 tolerancia | Arreglados; S4 sigue siendo la limitación documentada de las dos fotos |
> | — | `LucidConsistencyPct` sin paridad en `propcycle.py` | Sin cambio: PropCycle recibe la consistencia ya resuelta; paridad 900 casos / 0 diferencias con 40 % y 50 %, y el valor declarado lo cubre `tests/test_cs_mono.py` |

# Revisión adversarial r4 del panel local (commits 09d188e, 1b34e2e, bd44cb9)

Foto revisada: `/tmp/claude-0/s/213661026531/scratchpad/rev4/snap/` (nqpanel importado siempre desde ahí). Scripts y salidas: `/tmp/claude-0/s/213661026531/scratchpad/rev4/scripts/`.
Ya establecido antes (no se repite): `c02_locked.out` (vista de ~58 s con la base tomada) y `c03_pause_locked.out` (POST /api/pause da 500 aunque crea el archivo).

Severidad: **alto** = pierde o inventa una operación de una cuenta real, rompe una restricción de diseño o hace creer que pausó cuando no; **medio**; **bajo**.
"Medido" = lo reprodujo un script. "Inferido" = sale de leer el código y la ayuda de NinjaTrader, sin correrlo en NinjaTrader.

## Hallazgos

### 1. ALTO (inferido, sin probar en NinjaTrader): una operación real cuya entrada no es una orden de módulo se marca virtual y el panel no la cuenta
- **Qué dice el código** (NQMaster.cs, comentario de la r3 sobre `TeleVirtual`): "a trade with no remembered entry was entered in the loaded history". `TeleEntry` solo se llama en `OnExecutionUpdate` cuando `BySig(execution.Order.Name) != null`, es decir, solo para las órdenes de entrada de los módulos.
- **Qué encontré:** una ejecución que abre posición y no es una entrada de módulo (el caso típico es un sobrellenado: stop y objetivo ejecutados los dos, o un `quantity > exitMod.OpenQty`, que el propio código maneja con `nqm_overfill` y aplana) nunca entra en `teleEntryHist`. La página `trade.htm` dice que un Trade "consists of an entry and exit execution". Si la posición inversa que abre el sobrellenado termina en `SystemPerformance.AllTrades` con esa ejecución como `Entry` (`Name` = "Stop loss" / "Profit target"), `TeleVirtual` devuelve `true`, la línea sale con `"hist":true` y `ingest._tele_line` la guarda como evento `virtual` sin insertarla en `trades`. El resultado real de esa posición (el aplanado de emergencia) no aparece en el P&L del panel. Antes de la r3, la comparación de horas la marcaba real.
- **Evidencia:** leí el código (`TeleEntry`, `TeleVirtual`, `OnExecutionUpdate` en snap/NQMaster.cs). Que NinjaTrader arme el Trade así es inferido: la documentación no describe los sobrellenados. El verificador lo mostraría solo como aviso indirecto ("Saldo contra operaciones: difieren").

### 2. ALTO por efecto, muy raro (medido): dos instancias en la misma cuenta pierden una operación cuando sus cierres caen a los dos lados de la medianoche local
- **Qué dice el código** (ingest.py, `_insert_trade`): "una operación real está en un solo archivo, así que la repetida es de la copia".
- **Qué encontré:** NQMaster elige el archivo por `DateTime.Now` local en cada línea. Dos instancias en la misma cuenta con la misma operación: una escribe el cierre a las 23:59:59 locales (archivo D) y la otra a las 00:00:01 (archivo D+1). La segunda se descarta porque `other (1) > here (0)`. En la cuenta hubo 2 contratos y el panel cuenta 1. El panel mismo admite dos instancias por cuenta (comentario de `_insert_trade`: "dos operaciones reales idénticas al segundo entran las dos"). Con la PC en UTC-3, la medianoche local cae a las 22:00 ET en invierno y a las 23:00 ET en verano, con el Globex abierto.
- **Script:** `/tmp/claude-0/s/213661026531/scratchpad/rev4/scripts/a02_midnight_two_inst.py`. **Salida:** `operaciones guardadas: 1 (esperado 2) | src: ['t:SIM-1_20261209.jsonl']`.

### 3. MEDIO (medido): el verificador da "Límite de pérdida: nunca bajó" cuando el límite bajó 800 al reactivar la estrategia
- **Qué dice el código** (verify.py, chequeo 14): solo compara fotos dentro de la misma activación (`for s in sessions`).
- **Qué encontré:** el caso que más importa es justamente el que queda afuera: el límite cambia al reactivar, porque el archivo `nqmaster_prop_*` se perdió o `PropPeakOverride` quedó mal cargado. Con thr 24.800 → 24.000 y el mismo saldo, el verificador dice PASA y "nunca bajó". La estrategia queda con 800 más de margen que la firma.
- **Script:** `/tmp/claude-0/s/213661026531/scratchpad/rev4/scripts/e01_verify.py` (caso S8). **Salida** (`e01_verify.out`): `[PASA ] Límite de pérdida: nunca bajó ni fue cruzado (último 24,000, saldo 25,300.00)` · `Resultado: 0 falla(s)`.

### 4. MEDIO (medido): un aviso `nqm_startbeh` de una activación anterior tapa la FALLA "marcada virtual que entró con la estrategia ya plana"
- **Qué dice el código** (verify.py, chequeo 9): `startbeh` junta todos los `warn` con id `nqm_startbeh` de todo lo leído y va antes que `wrong_virt` en la cadena `elif`.
- **Qué encontré:** un aviso de ayer (otra activación, con ImmediatelySubmit) baja a AVISO la falla de hoy. Esa falla describe una operación real que el panel no cuenta. Sin el aviso viejo, la misma sesión da FALLA.
- **Script:** `e01_verify.py`, casos S5 y S5b. **Salida:** S5 → `[AVISO] Marca de lo virtual: la estrategia arrancó con un Start behavior distinto…` · `0 falla(s)`. S5b → `[FALLA] Marca de lo virtual: 1 operación(es) marcada(s) virtual(es) que entraron con la estrategia ya plana`.

### 5. MEDIO (medido): FALLA falsa del verificador en la receta de la guía (reactivar con una posición abierta)
- **Qué encontré:** entrada real de MOM11 a las 11:00:05. La estrategia se deshabilita con la posición abierta y se habilita a las 11:12. La posición vuelve del historial como virtual y cierra virtual. El chequeo 7 empareja ese cierre virtual (`hist:true`) con la entrada real de la activación anterior (`open_q` y `last_hist` no se reinician por activación) y da `[FALLA] Entradas y cierres: 1 operación(es) con la entrada y el cierre marcados distinto`. La marca está bien y el verificador dice "Corregí las fallas antes de operar".
- **Script:** `e01_verify.py`, caso S1. **Salida:** `[FALLA] Entradas y cierres: 1 operación(es) con la entrada y el cierre marcados distinto (virtual / real)` · `sale con 1`.

### 6. MEDIO (medido): el plan del día muestra "virtual" y oculta una entrada real del mismo setup
- **Qué dice el código** (dayplan.py, comentario): "virtual = lo único suyo de hoy es una entrada virtual". El código no hace eso: usa el último evento de cada setup.
- **Qué encontré:** MOM11 real a las 11:00 (la cuenta la tuvo). Después de reactivar, la estrategia sigue la posición virtual del historial y la cierra virtual. A las 11:20 el plan dice "abierta" con la cuenta plana (pos 0, spos 1). A las 12:30 dice "virtual" con el aviso "Entradas virtuales de hoy: MOM11", y no aparece "Entradas de hoy sin cierre anotado". Para el usuario, el setup nunca llegó a la cuenta.
- **Script:** `/tmp/claude-0/s/213661026531/scratchpad/rev4/scripts/d01_dayplan.py` (D1). **Salida:** `12:30: {'MOM11': 'virtual'} ['Entradas virtuales de hoy: MOM11'] (0, 0) {'n': 0, 'pnl': 0}`.

### 7. BAJO-MEDIO (medido): más FALLAS falsas del verificador en situaciones reales
- **S2, dos instancias en la misma cuenta.** El `start` de B corta la sesión, y la operación real de A (entró 10:05, B arrancó 10:20) sale como `[FALLA] … contada(s) como real(es) con la entrada anterior a la activación`. El texto agrega "Esa posición venía del historial y nunca estuvo en la cuenta", que es falso.
- **W1, dos instancias reales opuestas.** Sale `[FALLA] … contada(s) como real(es) con la cuenta plana`. El comentario de `ingest._flat_while_open` dice lo contrario ("No alcanza para descartar… dos instancias con posiciones opuestas… siendo las dos reales").
- **S3, cierre del stop con NinjaTrader desconectado.** La ejecución se escribe 40 min tarde y basta 1 de 2 operaciones para `[FALLA] Hora de Nueva York …` con "No operes hasta corregirlo", aunque la zona horaria está bien.
- **W3 (rebuscado).** Operación de menos de 3 min con la posición de la cuenta dos fotos tarde: FALLA.
- **Scripts:** `e01_verify.py` (S2, S3) y `/tmp/claude-0/s/213661026531/scratchpad/rev4/scripts/e03_flat_real.py` (W1, W3), con sus `.out`.

### 8. BAJO (medido): estados falsos en el plan del día
- **D2.** CRT11 cierra sin evento trade mientras MOM13 sigue abierto, y CRT11 queda "abierta". La regla mira "todo plano" en la cuenta, no por setup, contra lo que dice el comentario ("Se mira por setup").
- **D4.** Salida parcial (entra con 2 y el objetivo ejecuta 1): el plan dice "operó" con 1 contrato abierto. La ayuda de NinjaTrader confirma que una salida en partes genera un Trade por parte (`trade.htm`, ejemplo 2).
- **D3.** Una foto plana sellada 2 s después del fill da "entró" + "sin cierre anotado" con la posición abierta. Requiere una carrera entre OnBarUpdate y OnExecutionUpdate que NinjaTrader probablemente serializa (inferido).
- **Script:** `d01_dayplan.py`. **Salida:** D2 `{'CRT11': 'abierta', 'MOM13': 'abierta'}` · D4 `{'ORB60': 'operó'} … (1, 1)` · D3 `{'MOM11': 'entró'} ['Entradas de hoy sin cierre anotado: MOM11'] (1, 1)`.

### 9. BAJO (medido): `ingesta_parada` falso con un solo archivo ilegible
- **Qué encontré:** si un archivo no se puede leer y el resto sí, cada pasada cuenta `errors` y sale el aviso de nivel error "Hace 40 s que ninguna lectura termina bien (ROTO_…)", aunque las fotos se siguen leyendo.
- **Suspensión de la PC.** Después de suspender, el error "La última lectura empezó hace 480 min" dura solo hasta la pasada siguiente, unos 3 s.
- **Carpeta inexistente.** Bien: aviso `carpeta`, sin falso `ingesta_parada`.
- **Falso negativo (inferido del código, no medido).** Las líneas que no parsean suman a `bad` y no a `errors`. Si un cambio de formato rompiera todas las líneas, la salud diría "ok".
- **Script:** `/tmp/claude-0/s/213661026531/scratchpad/rev4/scripts/c01_stuck.py`. **Salida** (`c01_stuck.out`): caso 2 → `fotos leídas del archivo sano: 1 | health: {'streak': 3 …}` y `[('error', 'ingesta_parada', 'Hace 40 s que ninguna lectura termina bien (ROTO_20261201.jsonl…')]`.

### 10. BAJO (medido): copia con nombre válido leída antes del original
- **Qué encontré:** si la copia (p. ej. `AAA_SIM-1_20261209.jsonl`) se lee antes que el original, las operaciones quedan atribuidas a la copia. Una segunda operación idéntica que aparece después en el original (dos instancias) se descarta: `(1, 6)` contra 2 esperadas. Leída después del original da 2. Las copias de Windows ("… - copia.jsonl", "… (2).jsonl") no pasan `TELE_NAME_RE`, así que esto exige una copia hecha a propósito.
- **Script:** `/tmp/claude-0/s/213661026531/scratchpad/rev4/scripts/a01_dedupe.py`, caso 3 (`a01_dedupe.out`).

### 11. BAJO (medido): huecos menores del verificador
- **S9.** Con un `pos` no entero (1.5) en una foto, el verificador termina con `ValueError: Unknown format code 'd' for object of type 'float'`, por `:+d` en el chequeo 6. Es una traza, no una FALLA.
- **S6.** Una operación con comisión de $1,00 no descontada da "Saldo contra operaciones: coinciden", porque la tolerancia es `max(1.0, 0.02·k)`. Con la comisión de $1,90 o con 2 operaciones sí se detecta.
- **S4.** Una operación virtual de menos de 2 min contada como real pasa. Es la limitación documentada de "al menos dos fotos" y queda solo el aviso "Posición virtual".

### 12. Lectura de la ayuda de NinjaTrader para la parte C# (B), separando documentación de inferencia
- **Documentado** (`onexecutionupdate.htm`): "An order can generate multiple executions (partial fills)". Cada parcial pasa por `OnExecutionUpdate` y `TeleEntry` la recuerda por separado. Coincide con el comentario del código.
- **Documentado** (`trade.htm`): "Each trade object will hold the same entry execution for two contracts since this single execution was the opening execution for both". Cuando una entrada se llena en partes, cada Trade lleva su propia ejecución parcial. Cuando una sola ejecución abre dos trades, los dos llevan esa misma ejecución. En los dos casos `TeleKey(t.Entry)` encuentra la clave.
- **Documentado** (`execution.htm`): existe `ExecutionId`, "unique id". `TeleKey` usa `Name + Time.Ticks`.
  - **Inferido:** dos entradas del mismo nombre en el mismo tick (o en el mismo segundo, si `Time` viniera truncado) comparten clave. Llenadas al mismo momento, tienen la misma fase `teleVirt`, así que el choque no cambia la marca. No encontré un caso donde dañe.
- **Documentado** (`syncing_account_positions.htm`): con Wait until flat, la estrategia es virtual "until the Strategy Position reaches **or crosses** a flat state".
  - **Inferido:** `TeleFlat` solo actúa cuando `OnPositionUpdate` recibe `Flat`. Un cruce largo→corto en una sola ejecución dejaría `teleVirt = true`, y las operaciones reales siguientes saldrían como virtuales. Una reversión gestionada en NT8 probablemente pasa por plano (orden "Close position" aparte), pero no lo verifiqué.
- **Reinicio:** el diccionario se pierde. Una posición abierta antes del reinicio vuelve del historial y su cierre sale `hist:true`. Con Wait until flat es correcto: el cierre virtual no toca la cuenta.
- **ImmediatelySubmit / …SynchronizeAccount:** `teleVirt` arranca en `false`. El cierre de una posición del historial se manda a la cuenta, pero su entrada no está en el diccionario y sale `hist:true`. Una ejecución que sí llegó a la cuenta no se cuenta. El código lo admite y avisa con `nqm_startbeh`. El verificador lo baja a AVISO, y ese aviso además tapa otras fallas (hallazgo 4).
- **Hilos** (`multi-threading.htm`): los eventos de órdenes llegan en otro hilo, milisegundos después. No encontré en la ayuda bajada si OnBarUpdate y OnExecutionUpdate de una misma instancia se serializan (afecta a D3).

## Lo que verifiqué y da bien
- **Deduplicación (a01):** 5 cuentas con la misma operación al mismo segundo → 5 operaciones y 25 eventos. Dos instancias en el mismo archivo → 2 y 10. Reinicio a medianoche con eventos iguales salvo la hora → 4 eventos, 0 descartes. Archivo reemplazado por uno más corto + copia → 1 operación y 5 eventos, sin duplicar ni perder. `acct` que no es texto → 5 líneas rotas; `null` o `""` → cuenta `acct`.
- **Horario de verano (e02):** 1.051.200 minutos (2026-2027) contra la base de zonas `America/New_York`: **0 diferencias con el mercado abierto**. Hay 120 en la hora repetida del domingo de noviembre, con el mercado cerrado. 8-mar-2026, 1-nov-2026, 14-mar-2027 y sus lunes: hora UTC correcta. No probé el 7-nov-2027 por separado; está dentro del barrido.
- **Verificador:** sesión sana S0 → 0 fallas. S5b → FALLA correcta. W2 (posición de la cuenta una foto tarde) → sin FALLA.
- **Plan del día:** D5 (virtual y después real del mismo setup) → "abierta" y después "operó", correcto.
- **Ingesta:** carpeta inexistente → aviso `carpeta`, sin falso `ingesta_parada`.
- **`LucidConsistencyPct` (F), sin camino incoherente:**
  - Manual y Off salen antes en `ApplyPreset`: el parámetro se ignora y queda lo cargado a mano. LucidPro y FundedNext quedan afuera por `LucidFlexPreset()`.
  - En la fondeada cambia `ConsistencyPct`, pero no se usa: el chequeo del objetivo excluye `Funded`, y `EvalProfitStop` solo se toca si `ev`.
  - Al cambiar de fase, `RestorePreset` + `ApplyPreset` lo vuelven a aplicar (el parámetro no está en la foto del preset). PropCycle toma `cy.Cons = ConsistencyPct/100` después de `ApplyPhase(Eval)`.
  - Las cifras 450 / 1.350 / 4.050 / 562,5 / 1.080 / 3.240 coinciden con `.claude/skills/prop-rules/SKILL.md`.
  - **Hueco (inferido):** `research/mine/propcycle.py` no tiene ese parámetro, así que `tools/propcycle_test/run_test.py` nunca prueba PropCycle con un valor distinto del preset (p. ej. Lucid50K con 40). No lo corrí.
- **Mutantes (G):** 12 de 12 detectados por los tests del repo (160 tests, unos 8 s por corrida). Ver tabla.

## Mutantes (`/tmp/claude-0/s/213661026531/scratchpad/rev4/scripts/g01_mutants.py`, salida en `g01_mutants.out`; mut/ quedó restaurado)

| # | Mutante | Archivo | ¿Detectado? | Test que lo detecta |
|---|---|---|---|---|
| M01 | dedupe de operaciones entre archivos (`other > here + 1`) | ingest.py | sí | test_a_copy_of_the_day_file_is_not_read_twice, test_a_shrunk_original_and_its_copy_count_once |
| M02 | dedupe de eventos entre archivos apagado | ingest.py | sí | test_a_copy_with_a_valid_name_does_not_repeat_the_events |
| M03 | `_flat_while_open` con 1 foto | ingest.py | sí | test_a_trade_while_the_account_was_flat_is_counted_and_flagged |
| M04 | `#viejo` no se reclama | ingest.py | sí | test_replaced_file_with_the_same_trades_does_not_duplicate |
| M05 | hilo colgado a los 20 min en vez de 2 | guard.py | sí | test_a_reader_that_stopped_is_an_error (+ error en test_the_reading_thread_never_dies) |
| M06 | `tick` no actualiza `last_ok` | app.py | sí | test_the_reading_thread_never_dies |
| M07 | plan: entró/abierta invertidos | dayplan.py | sí | test_an_entry_still_open_is_not_a_missing_signal, test_an_entry_without_its_close_and_a_virtual_one |
| M08 | plan: virtual ignorado | dayplan.py | sí | test_an_entry_without_its_close_and_a_virtual_one |
| M09 | verificador: tolerancia de saldo $50 | verify.py | sí | test_balance_against_trades |
| M10 | verificador: chequeo "cuenta plana" apagado | verify.py | sí | test_virtual_mark |
| M11 | verificador: zona horaria ×100 | verify.py | sí | test_new_york_clock |
| M12 | C#: entrada no recordada = real | NQMaster.cs | sí | TelemetryMono.test_virtual_mark_on_timelines (mono) |

## Lo que no pude verificar
- **Comportamiento real de NinjaTrader:**
  - si un sobrellenado produce un Trade con la ejecución de salida como `Entry` (hallazgo 1);
  - si una reversión gestionada pasa por `Flat` en `OnPositionUpdate`;
  - la precisión de `Execution.Time`;
  - si OnBarUpdate y OnExecutionUpdate se serializan (D3);
  - qué hace NinjaTrader con una orden de entrada ya puesta cuando la estrategia queda plana por primera vez.
- **Pruebas con mono de la lógica C#:** no corrí casos propios de choques de `TeleKey` ni del sobrellenado. Solo corrió el test del repo, con el mutante M12. Tampoco corrí `tools/nt8_stub/check.sh` ni F5.
- **Falso negativo de salud con todas las líneas rotas (hallazgo 9):** solo leí el código, sin script.
- **Otros:** la interacción del dedupe con un CSV importado a mano, la vista web (HTML/JS) y la paridad de PropCycle con `LucidConsistencyPct ≠ 0`.
- **Salidas de la primera corrida:** el agente anterior no dejó salidas de a01, c01, d01, e01, e02 ni e03; las corrí yo, con los scripts tal como estaban. Las carpetas `r4v_qt4m292w` y `r4w_egtbikeq` son de su corrida, que quedó a medias.
