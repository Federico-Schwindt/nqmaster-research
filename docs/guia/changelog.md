# Changelog: rondas de cambios y decisiones por fecha

> Parte de `NQMASTER_GUIA.md` partida por tema el 2026-10-26. Texto sin cambios, secciones en el orden original. Índice: `docs/guia/INDICE.md`.

## 2026-12-13: experimento 25 (ideas públicas) y servidor MCP para NinjaTrader

> Sección agregada el 2026-12-13. Informe: `docs/experimentos/25_ideas_publicas.md`. Pre-registro: `docs/PLAN_2026-12-13_exp25.md` (commit `c60ac2e`). Relevamientos: `docs/experimentos/revisiones/ideas_2026-12-13_r10/`.

- Federico pidió buscar el método de Fede Esses y los de traders rentables. Fede Esses opera ICT con IFVG sobre NQ: es el origen del proyecto y ya estaba probado (PF 0,71 con fills reales; sobrevivió el módulo ICT). Casi todo lo que tiene evidencia pública ya está en el sistema o se descartó.
- Se probaron las tres ideas que faltaban, con las reglas publicadas y sin grilla: el ORB de 5 minutos de Zarattini, sin cortos en las semanas pares del ciclo FOMC y la compra nocturna después de un día bajista. **Ninguna pasa.** La nocturna es la única con señal (PF 1,16 / 1,30 / 1,20), pero falla IS y la regla 3 en T2.
- `ntmcp/`: servidor MCP propio entre Claude y NinjaTrader 8. Primero se hizo de solo lectura: cuentas, operaciones, bitácora, barras exportadas, costo contra rango de otros activos y búsqueda en la documentación. No se usó uno de GitHub porque todos piden compilar un AddOn ajeno dentro de NinjaTrader.
- El mismo día, a pedido de Federico, se le agregaron herramientas que operan, por la ATI oficial de NT8 (archivos OIF; sin AddOn). Son 23 herramientas en total:
  - órdenes con vista previa y `confirmar` (las entradas, además, con el código de esa misma vista previa), protección OCO al precio de llenado, cancelar y modificar órdenes propias, cerrar posición, aplanar todo, pausar y reanudar;
  - lecturas nuevas: posiciones, plan del día y reglas de las firmas;
  - procesos: tests, verificador y paridad.
- Topes en `~/.ntmcp/config.json`, que solo edita Federico. Por defecto solo cuentas `Sim*`, 2 contratos por orden y 30 órdenes por día.
- Nunca opera NQ/MNQ donde corre NQMaster, porque su guarda de sincronía lo detendría, y rechaza las coberturas entre cuentas. Cada envío queda en una auditoría.
- `tests/test_ntmcp.py` (24 tests, con un NinjaTrader simulado) fija las guardas. Instalación: `tools/instalar_mcp.ps1`; guía: `docs/guia/mcp-ninjatrader.md`. Falta la primera prueba en Sim en la PC.

## 2026-12-13: HELIX, anexo I: script "ZigZag PA V4.1" de TradingView sobre SOLUSDT

> Sección agregada el 2026-12-13. Pre-registro: `binance/research/PROTOCOLO.md`, anexo I (commit `1eccf37`). Informe: `binance/research/ZIGZAG_PA.md`. Script: `binance/helix/research/zigzag_pa.py`.

- Federico trajo el script porque en TradingView rendía muy bien en Solana. Es Pine v1 (sin `//@version`, variables que se leen a sí mismas) y en el histórico `security()` le da, en el primer minuto de cada hora, el valor final de esa hora: el 98-99,9 % de sus operaciones va a favor del color con que cierra la hora. Con eso da winrate 81-97 % y Sharpe 13-24.
- Con la señal que existe en vivo (pivote de la hora ya cerrada, o zigzag del propio gráfico), en 1, 5 y 15 minutos: bruto por operación −0,1 a −4 pb, costo 14 pb ida y vuelta, Sharpe OOS −5 a −75. 0 de 6 candidatas pasan; ninguna condición se cumple.
- Control sin futuro: limpio en las versiones operables; detecta la fuga en `TV` 1m y 5m con 5 cortes, y en 15m recién con 200 cortes (ronda 2, declarada). 3 tests nuevos en `binance/tests/test_zigzag_pa.py`.
- Ya se había descartado igual sobre NQ (`docs/historia/ifvg-sniper-nt8-project.md:53`).

## 2026-12-13: explorador de la ronda 9 (ideas sobre las operaciones)

> Sección agregada el 2026-12-13. Informe sin revisión ni pre-registro: `docs/experimentos/revisiones/ideas_2026-12-13_r9/informe.md`.

- Diagnóstico en IS: las ventanas negativas de 60 días vienen de que los días malos se agrupan en un régimen de mercado tranquilo que sube; pierden sobre todo los cortos del grupo de reloj. A 60 días los módulos sí se correlacionan (0,18; hasta 0,72 dentro del grupo de reloj).
- Única idea nueva con mecanismo: una pata larga fija de NQ como cobertura (IS: 11,0 → 7,3 % de ventanas negativas, ingreso igual). Choca con la regla 3 del protocolo (baja el Sharpe diario) y con la posición neta única de `NQMaster.cs`; queda como decisión para Federico.
- Lado de las operaciones: agotado para este objetivo según lo documentado y dos pruebas nuevas nulas.

## 2026-12-13: experimento 24, el plan de campaña con precios y reglas de diciembre

> Sección agregada el 2026-12-13. Informe: `docs/experimentos/24_plan_diciembre.md`. Pre-registro: `docs/PLAN_2026-12-13_exp24.md` (commit `50543a5`).

- **Parte A:** con Lucid Flex 150K a $379 (40 %, 3 días) y MFFU a $165, el bootstrap de 2023-26 baja de 14.689 / 8.418 / −566 a 13.710 / 7.057 / −3.105 $/mes (completo / −35 % / cero) y M2 con edge completo sube de 8,5 a 11,3 %.
- **B1** (5 MFFU con DLL en vez de 3 sin DLL): la regla lo acepta con el motor tal cual, pero **no se adopta**. La revisión mostró que pasa solo porque el motor corta el día de la eval al cierre del minuto; con el corte al tocar −$1.000 falla. También es frágil a la semilla y sin el código CLUB.
- **B2** (eval de Lucid tras el 4.º retiro): falla la historia contigua con −35 %.
- Controles R0, R2, R4, R5, R6 y S pasan. La revisión reprodujo todo con un motor propio (diferencia 0); archivada en `docs/experimentos/revisiones/exp24_2026-12-13/` junto con el informe del explorador (`exp24_explorador/`).
- Runbook: el aviso de precios ahora da las cifras del plan con precios y reglas de diciembre. No cambia `NQMaster.cs`, los presets ni el plan.

## 2026-12-13: experimento 23, módulos distintos por firma a 1× en el plan de campaña

> Sección agregada el 2026-12-13. Informe: `docs/experimentos/23_modulos_por_firma.md`. Pre-registro: `docs/PLAN_2026-12-13_exp23.md` (commits `66734f3` y `af3164e`).

- **Veredicto pre-registrado: sin cambio.** T1 elige A1 (Lucid con los 23 módulos, MFFU sin CAM3, ICT, LON, ON07, ORFAIL, RV11 y SO04). En T2 el M2 contiguo mejora 0,4 puntos con edge completo y empeora 0,7 con −35 % (se pedían 3), la correlación Lucid–MFFU baja de 0,57 a 0,52 (se pedía 0,20) y fallan también las reglas de diciembre y +4 ticks. Los caminos «no peores» (85,6 / 88,5 %) son casi todos empates: estrictamente mejores, 5,5 / 11,6 %.
- A2 y A3 (MFFU solo con esos siete módulos) no pasan la restricción (a) en T1: el ingreso con −35 % cae a 71-76 % de la base. No prueban el mecanismo: con ese conjunto las MFFU casi no producen y la correlación «cero» sale de una minoría de caminos.
- Revisión adversarial del 23 archivada en `docs/experimentos/revisiones/exp23_2026-12-13/`: 48 celdas recalculadas con diferencia 0; corrigió la lectura de A2 y A3; con Q recalculado por las reglas de NinjaTrader el veredicto no cambia.
- Controles: R0, R1 y R2 con diferencia 0; R3 (Q y C sin operaciones compartidas) pasa; S, 0 diferencias. Corrida de campaña: 78 s.
- Revisión adversarial del experimento 22 archivada en `docs/experimentos/revisiones/exp22_2026-12-13/`: ningún hallazgo que cambie el veredicto; dos redacciones corregidas.
- No cambia `NQMaster.cs`, los presets ni el runbook.

## 2026-12-13: quinta revisión adversarial del panel y de la telemetría (r5)

> Sección agregada el 2026-12-13. La revisión r5 la hizo un agente con scripts propios sobre una copia del repo (commit `ca25fab`); está archivada en `docs/experimentos/revisiones/panel_2026-12-13_r5/`. Ningún hallazgo alto; dos regresiones medias de la r4.

### Regresiones de la r4, arregladas
- **Salud con la base llena o dañada.** La r4 hizo que un solo archivo ilegible no fuera "lectura parada". Pero un error de la base (`database or disk is full`, base dañada) también caía en ese caso y quedaba como aviso. Ahora un error de SQLite cuenta como lectura parada: vuelve el error "El panel dejó de leer NinjaTrader".
- **Verificador, "Entradas y cierres".** Al reactivar con una entrada real abierta, la r4 reiniciaba todo y daba PASA. El resultado real de esa posición no estaba en ninguna operación del panel. Ahora da AVISO: "N entrada(s) real(es) seguían abiertas al reactivar la estrategia… miralo en Executions".

### Verificador
- **"Límite de pérdida" en Sim:** en una cuenta Sim cada activación abre una cuenta simulada nueva y no hay archivo prop, así que ya no avisa "bajó al reactivar". Los avisos de este punto salen todos juntos y el saldo por debajo del límite va primero (antes lo tapaba el de la reactivación). La fila de la guía ya no da por perdido el pico sin preguntar si reseteaste la cuenta.
- **Salida sobrellenada:** la operación que abre lleva el nombre de la salida ("Stop loss", "StopX"…). Ahora sale como "operación abierta por una salida sobrellenada", no como "cierre sin entrada".
- **"Marca de lo virtual" con Start behavior equivocado:** el conteo "operaciones marcadas virtuales que pudieron ir a la cuenta" incluye ahora la posición que venía del historial, que es justo la que manda órdenes enseguida. Antes casi siempre daba 0 y la frase no salía.
- **Una ejecución con `qty` 0 o negativa** ya no corta el verificador (`KeyError`): "Tipos" la marca como FALLA.

### Plan del día
- Una reentrada antes de la línea de la operación anterior ya no da "operó" con la segunda vuelta abierta: las salidas pendientes de la vuelta anterior se guardan aparte.
- En el mismo segundo, la salida se procesa antes que su operación. Una salida parcial ya no da "operó" con un contrato abierto si la operación llega primero.
- La operación de una salida sobrellenada tiene su propio aviso, no "Operaciones fuera del plan: Stop loss".
- El texto de "entró, sin cierre" dice las dos causas: la cuenta figura plana o pasó más de un minuto desde la salida.

### Estrategia (`NQMaster.cs`, solo la telemetría)
- La primera ejecución de cada clave (nombre y hora) decide la marca de lo virtual. Una ejecución posterior con la misma clave (otra parte de la misma orden, ya en tiempo real) no puede pasar a real una operación virtual. Exige una salida que cruce el plano en la fase virtual, que es muy improbable. Stub bien; caso 10 nuevo en mono; el mutante de la regla anterior se detecta.

### Lo que queda abierto (documentado, sin arreglar)
- Si se reactiva con una posición real abierta y la cuenta la conserva, la salida virtual de esa posición escribe un evento `exit` sin marca `hist`. El plan del día puede decir "entró, sin cierre" con la posición todavía en la cuenta. Arreglarlo cambia el contrato de la telemetría (`exit` con `hist`).
- Dos instancias en la misma cuenta, con cierres a los dos lados de la medianoche local y el archivo del día vaciado antes de leer el siguiente: la operación del día siguiente se descarta. Exige dos instancias por cuenta, que el runbook no usa.

### Pruebas
- Tests nuevos: `Background.test_a_full_or_broken_database_is_a_stopped_reader`, `Verify.test_r5_overfill_zero_qty_and_carried`, `Verify.test_r5_rules_no_test_was_holding` (regla de la minoría de la hora de Nueva York, diferencia negativa como zona, otro saldo inicial al reactivar y margen de reloj del chequeo 7: los cuatro mutantes que sobrevivían en la revisión), `DayPlan.test_r5_reentry_same_second_order_and_overfill`, caso 10 de `TelemetryMono.test_virtual_mark_on_timelines`, y casos nuevos en `test_r4_false_alarms_and_false_passes` y en el test de Start behavior.
- Mutaciones de los arreglos: de 13 mutantes de los arreglos del panel se detectan 12; el que sobrevive es equivalente (`open_q.get(s, 0)` con la clave que ya existe). Los 4 que sobrevivían en la revisión (V2-V5) ahora se detectan. Estrategia: 1 de 1.
- Tests del panel: 172 (127 + 37 + 8). `bash tools/run_tests.sh --rapido`: 192 bien, 1 omitido (el SHA de los datos). Stub de `NQMaster.cs`: sale 0.

## 2026-12-13: experimento 22, cuentas escalonadas en el plan de Lucid 150K

> Sección agregada el 2026-12-13. Informe: `docs/experimentos/22_cuentas_escalonadas.md`. Pre-registro: `docs/PLAN_2026-12-13_exp22.md`.

- **Veredicto pre-registrado: sin cambio.** T1 elige contratos 2-2-3-4-4 en las cinco Lucid fondeadas. En T2 cumple el mecanismo (pares que compran el mismo día 95,6 → 88,4 %) y la mejora bootstrap (1,3 / 1,2 puntos de M2), pero falla la historia contigua (+0,5 / −0,3 puntos, se pedían 3), el edge cero (−$839/mes contra −$566), el orden inverso y las reglas de diciembre con −35 %.
- Controles: R reproduce `objective_baseline.json` con diferencia 0 (12 celdas, 36 métricas); S, 0 diferencias. Corrida completa: 95 s.
- No cambia `NQMaster.cs`, los presets ni el runbook.

## 2026-12-13: experimento 21, la FundedNext Flex 50K a 1 contrato con lecturas adversas

> Sección agregada el 2026-12-13. Informe: `docs/experimentos/21_fundednext_flex_1c.md`.

- **Veredicto pre-registrado: pista que no se sostiene con lecturas adversas.** Con las tres reglas nuevas juntas (precio de lista $141,99, cargo de 3,5 % al cobrar, un día sin operar para pedir el retiro) la candidata gana a la base en caja agotada, neto y años en pérdida en los dos períodos, y falla solo la condición de edge cero por $24 (7 evals de $141,99 contra 10 de $97). No se agrega como segunda opción de primera cuenta.
- Verificado en la nube: `--selftest` sale con código 0 en 16 s y las cifras del informe coinciden con `research/mine/exp21_fnflex_adverse.json`. La corrida completa (45 s) la hizo el agente dos veces con resultado idéntico.
- No cambia `NQMaster.cs`, los presets ni el runbook.

## 2026-12-13: cuarta revisión adversarial del panel y de la telemetría (r4)

> Sección agregada el 2026-12-13. La revisión r4 la hizo un agente con scripts propios sobre una copia del repo; está archivada en `docs/experimentos/revisiones/panel_2026-12-13_r4/`. El arreglo de la base ocupada (sección siguiente) salió de la misma revisión.

### Estrategia (`NQMaster.cs`, solo la telemetría)
- **Sobrellenado.** Antes solo se recordaba la fase (virtual o real) de las ejecuciones de entrada de los módulos. Una salida sobrellenada abre una posición y NinjaTrader usa esa salida como entrada de la operación nueva: esa operación salía virtual y el panel no contaba su resultado (el aplanado de emergencia). Ahora se recuerda cada ejecución. Que NinjaTrader arme así la operación es inferido de su ayuda, no visto.
- **Cruce del plano.** La ayuda de NinjaTrader dice que con *Wait until flat* la estrategia deja de ser virtual cuando su posición "llega **o cruza**" el plano. Una vuelta en una sola ejecución nunca informa Flat, y la telemetría seguía marcando virtual todo lo que venía después. Ahora la fase virtual termina en cuanto la posición es cualquier cosa distinta del lado que traía al activarse.
- No cambia nada de lo que opera la estrategia: solo la marca `hist` de las líneas que lee el panel. Stub de sintaxis bien; tests con mono sobre dos líneas de tiempo nuevas (vuelta en una ejecución, salida sobrellenada en tiempo real); 4 mutaciones probadas, 4 detectadas.

### Verificador (`python -m nqpanel verificar`)
- **Reactivar con una posición abierta** (la receta de la guía) daba una FALLA falsa en "Entradas y cierres": ahora cada activación empieza de cero.
- **Un aviso `nqm_startbeh` de una activación anterior** ya no tapa la FALLA de hoy: el aviso cuenta solo para la activación que lo escribió (dentro de los 10 s del arranque).
- **"Límite de pérdida"** avisa si el límite bajó **al reactivar** la estrategia (el archivo `nqmaster_prop_<cuenta>.txt` se perdió o `PropPeakOverride` quedó mal cargado). Antes solo comparaba dentro de una misma activación y decía "nunca bajó".
- **"Hora de Nueva York":** un cierre escrito mucho después de pasar (NinjaTrader desconectado) ya no da FALLA si es la minoría de las operaciones: queda un aviso. Una diferencia de horas enteras sigue siendo FALLA.
- **"Saldo contra operaciones":** la tolerancia bajó de $1 a $0,25. Una comisión de $1 que no se descontaba pasaba como "coinciden".
- **Una posición no entera** en una foto ya no corta el verificador con una traza: sale FALLA en "Tipos".
- Las FALLAS "contada como real con la entrada anterior a la activación" y "contada como real con la cuenta plana" ahora explican el caso de dos instancias en la misma cuenta, que el verificador no puede distinguir: **una sola instancia de NQMaster por cuenta**.

### Plan del día
- El estado de cada setup sale de sus propias cantidades (entradas reales menos salidas del mismo setup). Antes miraba el último evento del setup y la posición de toda la cuenta, y fallaba en tres casos:
  - una entrada real seguida de un cierre virtual (al reactivar) salía "virtual" y escondía la entrada real;
  - una salida parcial salía "operó" con un contrato todavía abierto;
  - un setup ya cerrado seguía "abierta" mientras otro módulo tenía posición.
- Sin la línea de la operación cerrada, un setup pasa a "entró" con la cuenta plana o 60 s después de su última salida.

### Lectura de la telemetría
- **Dos instancias en la misma cuenta** con los cierres a los dos lados de la medianoche local: la segunda operación se descartaba como si fuera una copia. Ahora la repetida se descarta solo si viene de un archivo reemplazado o de otro archivo que tiene esa misma línea en el mismo segundo.
- **Un solo archivo ilegible** con el resto al día ya no da el error "El panel dejó de leer NinjaTrader" (queda el aviso "no pudo guardar parte de la telemetría"). Si no se puede leer ningún archivo, o la base está tomada, el error sigue saliendo.

### Lo que queda abierto (documentado, sin arreglar)
- Con dos instancias en la misma cuenta el verificador sigue dando FALLA en algunos casos. La regla es una instancia por cuenta.
- Una operación virtual de menos de 2 minutos contada como real pasa el verificador: hace falta ver la posición en dos fotos.
- Plan del día: un setup que cierra sin evento de salida mientras otro sigue abierto queda "abierta" hasta que la cuenta queda plana. Una foto plana sellada antes del fill da "entró"; exige una carrera entre hilos que NinjaTrader probablemente no permite.
- Una copia con nombre válido (`<cuenta>_<fecha>.jsonl`) leída antes que el original se queda con las operaciones. Exige copiarla a mano con ese nombre.
- Si un cambio de formato rompiera todas las líneas, la salud diría "ok": las líneas rotas se cuentan aparte. Inferido del código, sin script.
- **Comprobado después, no hacía falta arreglo:** la revisión marcó que `research/mine/propcycle.py` no tiene `LucidConsistencyPct`. PropCycle no lo necesita: recibe la consistencia ya resuelta (`ConsistencyPct`), y su prueba de paridad cubre 40 % y 50 % (`python3 tools/propcycle_test/run_test.py`: 900 casos, 0 diferencias). Cómo el valor declarado pisa el del preset y el corte del día (450 → 562,5) lo cubre `tests/test_cs_mono.py`.

### Pruebas
- Tests nuevos: `Verify.test_r4_false_alarms_and_false_passes`, `DayPlan.test_r4_setup_status_counts_quantity_per_setup`, `Ingest.test_two_instances_across_local_midnight_keep_both_trades`, `Background.test_one_unreadable_file_is_not_a_stopped_reader` y los casos 8, 8b y 9 de `TelemetryMono.test_virtual_mark_on_timelines`.
- Mutaciones: verificador 6 de 6, plan del día 6 de 6, lectura 4 de 4, estrategia 4 de 4. Tests del panel: 168 (124 + 36 + 8). `bash tools/run_tests.sh --rapido`: 188 bien, 1 omitido (el SHA de los datos).

## 2026-12-13: con la base ocupada por otro programa, el panel se congelaba y Pausar daba error

> Sección agregada el 2026-12-13. Lo encontró la cuarta revisión adversarial del panel (r4) con una segunda conexión real a la base, no con un mock.

### Qué pasaba
- Todo el panel usa una sola conexión a SQLite detrás de un candado. Si otro programa tenía tomada la base (otra ventana del panel, `python -m nqpanel ingest`, un visor de SQLite, una copia de seguridad), cada escritura esperaba **30 s** con el candado tomado: la pasada de lectura esperaba 30 s por sus filas y otros 30 por el latido. Medido: `/api/state` tardaba 58-59 s cada dos consultas.
- **Pausar** creaba el archivo de pausa y después intentaba anotarlo en el historial: con la base tomada devolvía **error 500 a los 87 s, con la pausa ya puesta**. Quien lo usa cree que no pausó.

### Qué cambió
- `nqpanel/store.py`: la espera por una base tomada baja a **2 s** (`BUSY_S`) después de abrir; al abrir (esquema y migración) sigue en 30 s. La lectura de NinjaTrader es idempotente: una pasada que no pudo escribir se repite sola 3 s después sin perder nada.
- `/api/pause` y `/api/resume`: si el archivo ya se creó (o se borró) y lo único que falla es anotarlo, contestan bien con un aviso ("la pausa quedó puesta… no hace falta volver a pausar"). La página muestra ese aviso también al reanudar.
- Cualquier otro cambio con la base tomada contesta **503** con un mensaje claro ("no se guardó nada, probá de nuevo en unos segundos") en lugar de un 500 sin explicación.
- **Tests nuevos** con una segunda conexión real que toma la base (`BEGIN IMMEDIATE`): la pasada tarda menos de 2 esperas, leer no espera, la vista contesta en segundos, Pausar y Reanudar contestan 200 con aviso y el archivo correcto, un ajuste contesta 503 sin guardar, y al soltar la base la pasada siguiente lee todo. 4 mutaciones probadas, 4 detectadas. Tests del panel: 164.

## 2026-12-13: el instalador de la PC se cortaba a la mitad

> Sección agregada el 2026-12-13.

### Qué cambió
- **`tools/instalar_en_pc.ps1` copiaba `GoldMaster.cs` desde la raíz del repo, donde ya no está** (el oro se retiró y el archivo quedó en `archive/legacy/`). El script corre con `ErrorActionPreference = "Stop"`: copiaba `NQMaster.cs`, fallaba ahí y no copiaba `OrderFlowRecorder.cs` ni comparaba los archivos. Reproducido con PowerShell 7.4.6 sobre una copia del repo y una carpeta `Documents\NinjaTrader 8` de prueba.
- **Ahora** copia `NQMaster.cs` (Strategies), `OrderFlowRecorder.cs` y `BarExporterUTC.cs` (Indicators). Si falta un indicador avisa y sigue; si falta la estrategia se detiene antes de tocar nada; si un archivo no queda igual al del repo termina con error. El mensaje final apunta a `RUNBOOK_OPERACION.md` y `docs/ESTADO.md` (antes a `OPERAR_5x150K.md`, la guía vieja con oro).
- **Probado acá** (PowerShell 7.4.6 en Linux): instalación normal, falta un indicador, falta la estrategia. Los dos instaladores no tienen errores de sintaxis ni construcciones exclusivas de PowerShell 7. De `tools/instalar_panel.ps1` corrieron los pasos 1 a 4 con un doble del Python del entorno. **No probado:** Windows PowerShell 5.1, los accesos directos y `tools/abrir_panel.bat`.
- **Test nuevo** (`test_strategy_installer_only_names_files_that_exist`): cada `.cs` y cada guía que nombra el instalador tiene que existir, cada archivo va a la carpeta de su tipo y solo la estrategia es obligatoria. 6 mutaciones probadas, 6 detectadas. Tests del panel: 161.
- `NQAccountGuard.cs` no se instala: el runbook dice que no se usa con este plan.

## 2026-12-13: experimento 20, las cuentas de 50K con las reglas de hoy

> Sección agregada el 2026-12-13. Plan: `docs/PLAN_2026-12-12_exp20.md`. Informe: `docs/experimentos/20_cuentas_50k.md`.

### Qué cambió
- **Nada en el código ni en el plan de ingreso: sin cambio.** Con caja de $1.000 sigue la Lucid Flex 25K sin límite diario (`Lucid25K`). Era el hueco que dejaba el experimento 18, que solo había medido las cuentas de 25K con las reglas de diciembre.
- **Lucid Flex 50K ($177, 40 %)** con eval a 2 contratos cobra antes (49,8 / 48,9 % en 44 días con −35 % de edge, contra 42,3 / 42,3 %) pero se queda sin caja en 33,3 % de los caminos de 2023-26 (tope 25 %). Su precio de equilibrio es $157.
- **MFFU Rapid EOD 50K** ($275, $200 con límite diario) cobra en 44 días 16-17 %.
- **FundedNext Flex 50K ($74,99)** con eval a 2 contratos habría pasado la prueba (48,5 / 47,2 %, caja agotada 8,0 / 15,8 %, neto 6.591 / 5.751). No se adopta: la regla escrita antes de calcular prefería a Lucid en un empate, la ventaja depende del precio de promoción (equilibrio $98; sin promoción cuesta $141,99) y faltan verificar noticias, hora de cierre y el piso después de un retiro. Queda como pista.
- **Tres casos de la base** (cobro en 44 días · caja agotada · neto mediano a 12 meses, 2020-22 / 2023-26): edge completo 66,9 / 60,2 % · 0,3 / 3,3 % · 8.395 / 6.929; −35 % 42,3 / 42,3 % · 10,2 / 20,6 % · 4.336 / 3.288; edge cero 14,9 / 19,5 % · 73,5 / 76,0 % · −970 / −970.

## 2026-12-13: tercera revisión adversarial del panel y de la telemetría (r3)

> Sección agregada el 2026-12-13. Informe del revisor, disposición de cada hallazgo y scripts: `docs/experimentos/revisiones/panel_2026-12-13_r3/`.

Revisión del commit de los "14 hallazgos" (12-dic, c). Resultado: **ningún hallazgo alto**, 3 medios y 8 bajos; ningún camino pierde una operación de una cuenta real ni rompe una restricción dura (el panel sigue sin mandar órdenes y lo único que escribe en la carpeta de NinjaTrader es el archivo de pausa). 10 corregidos con test, 1 documentado.

### Qué cambió
- **El hilo que lee NinjaTrader ya no muere.** Con la base ocupada más de una pasada, el latido sin proteger terminaba el hilo: el panel quedaba congelado con el último "ok" guardado y sin aviso. Ahora ninguna falla termina el hilo, una base tomada corta la pasada en vez de esperar 30 segundos por archivo, y hay un aviso nuevo de nivel error, **el panel dejó de leer NinjaTrader**, que sale de la memoria del proceso (no de la base): ninguna lectura en 2 minutos, o más de 30 segundos de lecturas que no logran guardar.
- **Marca de lo virtual (`NQMaster.cs`).** Antes se decidía comparando la hora de la entrada con dos relojes; con el reloj de la PC 2 segundos adelantado una operación real podía salir como virtual. Ahora la marca se toma en cada ejecución de entrada (`TeleEntry`) y el cierre usa la de su entrada (`TeleVirtual`); una operación sin entrada vista en tiempo real viene del historial y sale virtual. Test nuevo que compila esas funciones con mono y las corre sobre 9 líneas de tiempo.
- **Start behavior.** Con *Immediately submit* una posición del historial sí va a la cuenta y el panel la marcaba virtual. La estrategia avisa al activarse (`nqm_startbeh`), el verificador lo muestra como AVISO y el runbook dice que tiene que quedar en *Wait until flat*.
- **Lo que sigue sin poder probarse acá:** qué hace NinjaTrader con una orden de entrada puesta antes del primer momento plano y ejecutada después. El panel marca como aviso (y **cuenta igual**) cualquier operación "real" durante la cual todas las fotos muestran a la estrategia con posición y a la cuenta plana; el verificador la da por FALLA; la guía trae la receta para verlo en Sim. No se descarta sola porque dos estrategias con posiciones opuestas en la misma cuenta dan la misma foto siendo reales.
- **La vista ya no escribe donde solo lee.** `build_overview` anotaba `pause_seen_ts` en cada vista: con pausa puesta y la base ocupada, `/api/state` fallaba, y la revisión de prueba del supervisor ("no llama, no escribe") escribía. Ahora la escritura está protegida, una marca del futuro (reloj que retrocedió) se corrige con o sin pausa, y la revisión de prueba no escribe nada.
- **Duplicados.** Las operaciones de un archivo reemplazado cuentan al comparar con su copia (antes una copia releída las duplicaba), y el mismo evento en una copia con nombre válido ya no se repite en la bitácora ni en el contador de avisos.
- **Plan del día.** *Abierta* se decide por setup y no por cuenta (que otro módulo abra no reabre este); estados nuevos *entró, sin cierre* y *virtual*; *apagado hoy* muestra 0 contratos y $0 de pérdida típica; una entrada real de un setup fuera del plan avisa aunque no haya cerrado. La interfaz tiene color y etiqueta para los estados nuevos y para el evento *virtual*.
- **Menores.** *Pausar* devuelve una advertencia si el nombre guardado del archivo de pausa no sirve y se usó el de fábrica; una cuenta que no es texto (`0`, `[]`, `false`) ya no crea la cuenta fantasma "acct"; una escritura suelta que falla deshace su transacción; los resúmenes del mapa conservan los guiones bajos de los nombres de archivo.
- **Documentado, sin cambio:** en una cuenta Sim el saldo incluye las operaciones virtuales que el panel no cuenta (la estrategia arma ese saldo con todas sus operaciones).
- **Tests:** 160 del panel y la telemetría (119 + 33 + 8). Cada arreglo tiene un test que falla si se deshace: 43 mutaciones probadas, 43 detectadas, incluidas las 8 que la revisión marcó como sin cobertura.

## 2026-12-12: cuenta que cobra antes, telemetría y panel local

> Sección agregada el 2026-12-12 (posterior a la partición del 26-oct).

### Qué cambió
- **Experimento 12** (`docs/PLAN_2026-12-12_exp12.md`): con una caja de $1.000, la configuración que cobra antes es **Lucid Flex 25K, 1 contrato en eval y en fondeada, retiro a $1.000**. P(primer cobro en 44 días hábiles) con −35 % de edge: 45,9 % en T1 y 44,7 % en T2, contra 14,6 / 13,9 % de la base. Con edge completo 71,2 / 62,6 %; con edge cero 18,4 / 20,2 %.
- **Experimento 18** (`docs/PLAN_2026-12-12_exp18.md`, informe `docs/experimentos/18_reglas_nuevas.md`): con las reglas y precios de diciembre de 2026 no conviene cambiar de firma. FundedNext Rapid Pro 25K cobra antes (55,4 / 46,8 % contra 41,4 / 40,6 % con −35 % de edge) pero deja cerca de la mitad de neto (54 % / 42 %); las variantes de Lucid con límite diario rinden peor que la que no lo trae; MFFU 25K no cumple las restricciones.
- **Experimento 18b** (`docs/PLAN_2026-12-12_exp18b.md`, informe `docs/experimentos/18b_sin_limite_diario.md`): FundedNext y MFFU Rapid sin el adicional de límite diario, que el 18 no había medido. **Sin cambio.** FundedNext sin límite cobra en 44 días 73,8 / 68,4 % con −35 % de edge, pero deja 3.637 / 2.147 de neto contra 4.336 / 3.288 del preset (piso 2.959 en 2023-26); con edge completo 7.202 / 6.037 y con edge cero −945. MFFU Rapid sin límite no cumple.
- **Revisión adversarial del experimento 18** (`docs/experimentos/revisiones/18_reglas_nuevas/`): ningún defecto cambia el veredicto. El informe suma una sección con las reservas (el límite diario se dispara distinto en eval y fondeada, el precio estimado de la variante con el adicional de 50 %, el reset a precio de lista, "evals por año" sin límite de caja) y corrige tres frases.
- **FTMO Futures Growth 50K** (`research/mine/propfirms_ftmo_2026-12-12.md`): las cifras que usaba el modelo quedaron confirmadas en ftmo.com. Sigue sin poder elegirse: la lista de prácticas prohibidas incluye operar la evaluación distinto que la fondeada (el modelo usa 2-4 contratos en la eval y 1 en la fondeada) y la firma puede pasar la cuenta a real cuando quiera.
- **Preset `Lucid25K` (experimento 18):** `ConsistencyPct` 50 → 40, `EvalProfitStop` 560 → 450 y precio de lista 89 → 97 (variante sin límite diario) en `NQMaster.cs`, `research/mine/propcycle.py` y `research/mine/dash_cycle_ref.py`. `tools/propcycle_test/run_test.py` suma un caso con 40 % y 3 días: 900 casos, 0 diferencias. ~~Con el adicional de 50 % hay que poner a mano `ConsistencyPct` 50 y `EvalProfitStop` 560; con la cuenta de 40 % en `Lucid50K` / `Lucid150K`, `ConsistencyPct` 40 a mano.~~ **Corregido el mismo día:** con un preset puesto esos valores se pisan al habilitar la estrategia; ver *Consistencia declarada de las Lucid Flex* más abajo.
- **Panel, pantalla Campaña:** pasa a mostrar el experimento 18 (63 configuraciones con las reglas de hoy, precios con centavos, marca *condicional* para la firma con reglas sin confirmar y *reglas viejas* para la referencia). `python3 -m nqpanel.build_data` regenera `campaign.json` desde `research/mine/exp18_new_rules.json`.
- **Preset `Lucid25K`:** `FundedPayoutAt` pasa de 1.500 a 1.000 en `NQMaster.cs` y en `research/mine/propcycle.py` (`tools/propcycle_test/run_test.py`: 0 diferencias).
- **Telemetría** (`PanelTelemetry`, grupo *07. Panel*, no es parámetro del Strategy Analyzer): `nqmaster_telemetry\<cuenta>_<fecha>.jsonl` con los eventos `start`, `state`, `fill`, `exit`, `trade`, `warn` y `log`. Solo en tiempo real y solo salida.
- **Panel local `nqpanel/`** (`docs/guia/panel-local.md`): FastAPI + SQLite en `127.0.0.1:8765`, siete pantallas, supervisor sobre Claude sin herramientas, instalador para Windows.

- **Experimento 19, cuenta propia de $1.000 contra la plaza prop** (`docs/experimentos/19_capital_propio.md`, pre-registrado en `docs/PLAN_2026-12-12_exp19_capital_propio.md`): la cuenta propia sola no es elegible (con −35 % de edge se queda sin plata en 71,8 / 78,2 % de los caminos a 12 meses contra 6,8 / 15,7 % de la plaza prop). El único candidato que pasa la regla es un híbrido (cuenta propia abierta con cobros), y queda **condicional**: no se sostiene en 2 de 3 lecturas adversas. No se toca el runbook ni `NQMaster.cs`.
- **Experimento 13, router de contexto: descartado** (`docs/experimentos/13_router_contexto.md`, pre-registrado en `docs/PLAN_2026-12-12_exp13_14.md`). Un modelo entrenado en 2020-22 con 29 variables del día y de la sesión para elegir qué operaciones tomar. En 2023-26 las operaciones que salteaba rindieron **más** que las que tomaba ($28,91 contra $18,65 por operación, p = 0,627), el Sharpe diario bajó de 3,56 a 2,99 y el total de $99.448 a $73.428. Falla los cuatro criterios. No se toca `NQMaster.cs`.
- **Experimento 14, escalera de cuentas: no confirmado** (`docs/experimentos/14_escalera_cuentas.md`). La política elegida en 2020-22 (hasta 5 plazas Lucid Flex 25K, abrir con $500 por plaza) sube el neto mediano a 12 meses con −35 % de edge de $3.796 a $6.800 en 2023-26, pero la probabilidad de quedarse sin caja pasa a 35,9 % (tope pre-registrado: 25 %). Queda la plaza única del experimento 12.
- **Pantalla *Plan del día*** en el panel (`nqpanel/dayplan.py`, `nqpanel/data/dayplan.json`): setups armados, ventana horaria, regla, contratos y fiabilidad por período; FOMC, CPI y noticias leídos de `NQMaster.cs`; tres casos del resultado de un día. El supervisor recibe el plan resumido y no elige setups. El panel pasa a ocho pantallas y 95 tests.

- **Revisión adversarial del panel y de la telemetría (12-dic, b):** 13 hallazgos, 12 corregidos con test y 1 documentado.
  - El colchón, el resultado del día, los avisos y la curva de saldo cuentan el resultado **abierto** (antes solo el saldo cerrado: con una posición perdiendo el panel mostraba un colchón que ya no existía). Con posición abierta la estrategia escribe un estado cada 55 segundos.
  - Cada operación se identifica por archivo y línea: dos operaciones idénticas en el mismo minuto ya no se funden en una, y un CSV que repite la telemetría no duplica.
  - La telemetría informa la posición de la **cuenta** (`pos`) y la de la estrategia (`spos`); el panel avisa si no coinciden. Las operaciones históricas del arranque (`hist: true`) quedan en la bitácora como virtuales y no entran en el P&L.
  - El plan del día usa los tamaños que informa la estrategia (`qty`, `q_mom1030`, `q_cpi09`) y distingue *sin señal* de *no corría* (sin latidos de la estrategia durante la ventana).
  - La pausa se confirma cuenta por cuenta: *confirmada*, *no tomada* o sin confirmar. El panel se niega a usar como archivo de pausa un nombre que no termine en `.txt` o que empiece con `nqmaster_`, y a borrar algo que no sea un archivo común de hasta 4 KB.
  - La revisión programada del supervisor corre en su propio hilo: una revisión lenta ya no frena la lectura. Una línea con tipos inesperados cuenta como ilegible y no traba el archivo. La API devuelve 400 ante un cuerpo mal formado. La escritura de la telemetría usa un candado compartido entre cuentas.
  - Sin corregir, documentado: la escritura es sincrónica y los archivos viejos no se borran solos (`docs/guia/panel-local.md`).
  - 121 tests del panel y la telemetría (84 + 31 + 6); 140 en total con `bash tools/run_tests.sh --rapido`.

- **Segunda revisión adversarial del panel y de la telemetría (12-dic, c):** 14 hallazgos, uno alto; los 14 corregidos con test.
  - **Alto:** con *Wait until flat*, una entrada tomada en tiempo real mientras la estrategia seguía virtual (esperando que su posición histórica cierre) salía como real y entraba en el P&L del panel. Ahora `hist: true` cubre todo lo que entra antes del primer momento plano en tiempo real, y la entrada (`fill`) lleva la misma marca.
  - `q_mom1030` / `q_cpi09` informan lo que la entrada usaría de verdad: 0 con el módulo apagado (el plan lo muestra como *apagado hoy*), el tamaño normal sin refuerzo. El saldo entra en la clave de cambio del estado: el efectivo de un cierre que llega una barra tarde ya no queda sin escribir hasta 5 minutos.
  - Una copia del archivo del día (`... - copia.jsonl`) ya no duplica operaciones: solo se leen `<cuenta>_<fecha>.jsonl`, y la misma operación en otro archivo de telemetría no suma.
  - Una base ocupada o un disco que falla ya no pierde líneas: el archivo no avanza, el lote se deshace entero y se reintenta en la pasada siguiente, con aviso. Antes la línea se contaba como ilegible y se salteaba para siempre.
  - La migración de la base vieja se retoma sola si el proceso muere a la mitad (antes el panel arrancaba con cero operaciones y la tabla vieja huérfana).
  - Plan del día: *abierta* para un setup que entró y sigue en posición (antes *sin señal*); una ventana ya cubierta por latidos queda en *sin señal* aunque la estrategia se calle después (antes pasaba a *sin datos*).
  - Avisos: *pausa ajena* ya no salta justo después de Reanudar; *posición distinta* pide dos fotos seguidas; una posición solo virtual no deja la cuenta "activa" para siempre ni convierte el silencio en error.
  - Pausa: un nombre guardado por una versión anterior que hoy no es válido ya no bloquea Pausar / Reanudar (se usa el de fábrica y se avisa); pausar se niega a escribir a través de un enlace y nunca pisa un archivo existente.
  - El gráfico se llama *Saldo con lo abierto*, que es lo que dibuja.
  - 131 tests del panel y la telemetría (93 + 31 + 7); 150 en total con `bash tools/run_tests.sh --rapido`. La telemetría sigue **sin F5**.
- **Consistencia declarada de las Lucid Flex (12-dic, e):** parámetro nuevo `LucidConsistencyPct` (*Lucid Flex: consistencia de la cuenta comprada %*, grupo 01; 0 = la del preset). El barrido de documentos encontró que `ApplyPreset()` vuelve a escribir `ConsistencyPct` y `EvalProfitStop` en cada habilitación, así que lo que se cargaba a mano con un preset puesto no quedaba (corrido con mono sobre el código real). Lucid vende hoy las Flex con 40 % por defecto y 50 % como adicional: con el valor declarado el preset usa esa consistencia y mueve el corte de la eval a 0,9 × consistencia × objetivo (25K con 50 %: 562,5; 50K con 40 %: 1.080; 150K con 40 %: 3.240; los cortes actuales 450 / 1.350 / 4.050 son esa misma regla). Con `Lucid50K` o `Lucid150K` en eval y el parámetro en 0 la estrategia avisa (`nqm_cons`). Los valores por defecto no cambian. Test con mono sobre el cuerpo real de `ApplyPreset()` (`tests/test_cs_mono.py`, 15 casos); `propcycle_test` 900 casos, 0 diferencias. **Sin F5. La 150K con 40 % no está medida.**
- **Verificador de la primera sesión (12-dic, d):** `python -m nqpanel verificar` (o `tools\abrir_panel.bat verificar`) lee la telemetría que escribió la estrategia y contesta 14 puntos con PASA / FALLA / AVISO / S/D: claves y tipos contra lo que el panel espera, cadencia de las fotos, posición de la cuenta contra la de la estrategia, entradas con su cierre, saldo contra operaciones, marca de lo virtual, hora de Nueva York, comisión, tamaños, pausa y límite de pérdida. Solo lee. Está hecho para que el primer F5 + Sim deje una respuesta concreta en vez de "mirar que todo se vea bien": cada cosa razonada sobre la API de NinjaTrader y no vista en una sesión tiene su punto.
  - La guardia de escritura del paquete ahora cuenta también `open(..., "x")` (así crea el panel el archivo de pausa desde la revisión c); antes esa forma se le escapaba al test.
  - 146 tests del panel y la telemetría (108 + 31 + 7). La telemetría sigue **sin F5**.
- **Experimento 17, módulo de día de NFP: descartado** (`docs/experimentos/17_nfp.md`, pre-registrado en `docs/PLAN_2026-12-12_exp17_nfp.md`). Una celda elegida solo con IS, fechas oficiales del BLS: PF 2,62 en IS, 1,14 en C24, 1,04 en REAL, 1,14 en 2010-14 y 0,93 en 2015-19. No se toca `NQMaster.cs`.
- **Relevamiento de firmas (12-dic, `research/mine/propfirms_2026-12-12.md`):** la Lucid Flex 25K ya no cuesta $89: lista $76 con límite diario y $97 sin él, con **consistencia de 40 % en la eval** y mínimo de 3 días (50 % y 2 días es un adicional pago). El día que califica de la Flex 25K fondeada es **$100** (página de Lucid; `reglas-prop.md` corregido). El experimento 12 se corrió con $89, 50 % y sin mínimo de días: el experimento 18 lo repite con las reglas nuevas.

### Qué falta
- F5 en la PC y una sesión en Sim para ver los archivos reales de telemetría: que `pos` y `spos` coincidan, que una operación histórica salga con `hist: true` y que la pausa aparezca confirmada.
- Primera corrida de `tools\instalar_panel.ps1` en Windows.
- Confirmar en el checkout de Lucid el precio y la consistencia de la eval antes de comprar (los precios del relevamiento salen de terceros).

## ★★★★★★★★★★★★★★★★★★ 2026-10-21: panel nuevo, simulación del ciclo de cuenta y configuración limpia

### Qué cambió
- **Panel en español, en tres bloques.**
  - Arriba a la derecha: el sistema (estado, módulos) y el rendimiento: trades, % ganadoras, factor de beneficio, neto, por trade, por mes, caída máxima, mejor y peor día, días positivos, si hay comisiones y el monitor de borde. En vivo también muestra "esperado por el backtest" contra lo real.
  - Arriba a la izquierda: la **simulación de la cuenta** y, en vivo sobre una cuenta real, la **cuenta real**.
  - Abajo a la izquierda: avisos (órdenes trabadas, tope de contratos, sesión corta, calentamiento, alarma).
- **Simulación del ciclo de cuenta** (propiedad *Backtest: simular el ciclo*, activada por defecto). Con un preset de firma y la fase en Eval o Funded, el backtest hace lo mismo que harías vos:
  1. Compra una eval al terminar el calentamiento y la opera con el tamaño y los cortes de la eval del preset.
  2. Si llega al objetivo (con la regla de consistencia), cierra todo y al día siguiente arranca la fondeada (MFFU: después de los 4 días mínimos).
  3. Si toca el límite de pérdida (contando la posición abierta en el peor precio de cada barra), la cuenta se pierde y **al día siguiente compra otra eval**.
  4. En la fondeada pide los retiros al cierre con la regla de la firma y los descuenta del saldo.
  5. Lucid termina la fondeada al quinto retiro (pasa a cuenta real) y se compra otra eval.
  6. El panel cuenta evals compradas, aprobadas y perdidas, fondeadas perdidas y completadas, retiros pedidos y cobrados (90%), costos y el resultado neto por mes, con los últimos eventos fechados.
- **Precio de la eval:** por defecto el de lista (Lucid Flex 25K $89, 50K $146, 150K $285, Pro 25K $123, Pro 50K $192, MFFU 50K $157, FundedNext 25K $80). Cargá el precio con cupón en *Precio pagado por cada eval*.
- **Cuenta de simulación en vivo (Sim101 / Playback):** la simulación sigue corriendo y el saldo es el de la cuenta simulada, nunca el de Sim101. En una cuenta real de la firma la simulación se congela al pasar a vivo y el panel muestra el saldo, el límite, el colchón y el retiro de la cuenta real.
- **Configuración limpia:** 8 grupos en español y 83 propiedades visibles.
  - 46 propiedades quedaron **ocultas y forzadas** a su valor validado, así que un template viejo no las puede volver a prender:
    - Ideas que fallaron fuera de muestra o fueron reemplazadas: boost de order flow, tamaño adaptativo, subida de tamaño tardía en la eval, gating por colchón (Estable / Safe), chequeo de ATR para arrancar evals, pausa del monitor, re-armado de VOLB y los módulos MOM1130, RSI2, LF0315, CA04V, GD03, ENG26, ENG10 y LATEFH.
    - Parámetros del edge que ningún test cambió: pullback 0,44, tope de stop 0,35, ORB contra cierre previo 0,10, break-even de VOLB, acuerdo MOM, VOLB 10:47, stop mínimo 0,10, reglas de contexto y confluencia, ICT x2, VW13 ancho, CPI09 x4, MOM1030 x4.
  - Los interruptores de módulos quedan en el grupo 08 "Avanzado". Para apagar un módulo alcanza con *Apagar módulos*.
- **LucidPro25K fondeada:** pide el retiro con $2.100 de ganancia (colchón 1.100 + primer retiro 1.000), igual que la investigación.

### Auditoría de los cálculos
- `tools/propcycle_test/run_test.py` pasa los mismos caminos aleatorios por tres implementaciones: el motor de cuentas en C# de NQMaster, su versión Python (`research/mine/propcycle.py`) y los simuladores de investigación (`prop_wf.race`, `fu_flex`, `fu_pro`, `fu_m`).
  - Resultado: **780 y 1.950 casos, 0 diferencias** en aprobaciones, cuentas perdidas, días, cantidad de retiros y dinero cobrado (solo redondeo de 1 centavo).
  - Hay que correrlo de nuevo cada vez que se toque el motor.
- `research/mine/dash_cycle_ref.py` reproduce el panel desde un CSV de trades exportado del Strategy Analyzer, o desde los trades de investigación:
  - `python3 dash_cycle_ref.py --csv "trades.csv" --preset Lucid25K --fee 89`
  - Como solo ve trades cerrados, puede conservar una cuenta que el panel da por perdida por la posición abierta. El tope de riesgo no se aplica a los trades de investigación.

### Qué muestra con los trades de investigación (1 contrato base, ene-2024 a oct-2026, un solo camino histórico)

| Preset | Evals compradas / aprobadas / perdidas | Fondeadas perdidas / completadas | Retiros | Neto por mes: borde completo | −35% | borde cero |
|---|---|---|---|---|---|---|
| Lucid Flex 25K | 23 / 16 / 7 | 8 / 7 | 41 | ~$1.019 | ~$469 | ~$35 |
| Lucid Flex 150K | 23 / 16 / 7 | 9 / 6 | 34 | ~$2.569 | ~$2.149 | ~$135 |
| Lucid Pro 50K | 9 / 6 / 3 | 1 / 4 | 24 | ~$1.482 | ~$867 | ~$52 |
| MFFU 50K | 2 / 1 / 1 | 0 / 0 | 96 | ~$2.189 | ~$1.333 | ~$76 |

- Lucid Flex 25K del 15-jul al 8-oct-2026 (la ventana del gráfico de 120 días): 5 evals compradas (3 aprobadas, 2 perdidas), 3 fondeadas (2 perdidas), **2 retiros** de $1.000, neto +$1.355. Antes dije 5 retiros: esa cuenta suponía una fondeada desde el primer día.
- Con borde cero el neto queda cerca de cero y no negativo porque la firma absorbe las pérdidas y los retiros se llevan la suerte; en remuestreos (secciones de cuentas de abajo) el borde cero da mediana negativa.

### Revisión independiente del código (21-oct)
`research/mine/review_dashboard_2026-10-21.md`: 1 problema grave y 4 medios, todos en el pasaje a vivo o en cuentas Sim; corregidos con `patch_dashboard_review.py`.
- Grave: si la simulación terminaba el historial con la cuenta "frenada" (perdida o aprobada ese día), la cuenta real no operaba nunca. Ahora el freno simulado se borra al pasar a vivo y solo actúa mientras corre la simulación.
- Órdenes estacionadas y el reintento de MSEQ se re-dimensionan al tamaño real al pasar a vivo.
- Sim101 sin simulación del ciclo: arranca una cuenta nueva desde que pasa a vivo.
- Al detener la estrategia se devuelven tus valores (fase, contratos); igual, no guardes el template mientras la simulación corre en Sim.
- "Esperado por el backtest" se calcula por contrato base y por día operable, multiplicado por el tamaño en vivo.
- Los días de FOMC, ATR bajo o feriado no cuentan como días de la cuenta (igual que la investigación); el "por mes" se calcula sobre al menos un mes; PF sin pérdidas dice "sin pérdidas".

### Cómo usarlo
1. Copiá `NQMaster.cs` y apretá F5. No está compilado en NinjaTrader; solo pasó el chequeo de sintaxis.
2. Strategy Analyzer o gráfico: elegí el preset de la firma, *Fase REAL de la cuenta* = Eval, *Backtest: simular el ciclo* = true y cargá el precio que pagás por la eval.
3. Leé el bloque **SIMULACIÓN DE CUENTA**. El neto del Strategy Analyzer **no** descuenta retiros ni costos de evals; el panel sí.
4. Para verificar, exportá los trades y corré `dash_cycle_ref.py` con el mismo preset.
5. Parity con la investigación: sigue siendo con *Fase REAL* = Off (sin simulación), igual que antes.

## ★★★★★★★★★★★★ 2026-10-16 (tarde): backtest de 6 años y módulos nuevos

Ventana: octubre de 2020 a octubre de 2026. Datos: NQ real de Databento. Costos: $1,90 de comisión + 1 tick por lado. Montos: por contrato base.

Scripts en `research/mine/`: `six_base.py`, `six_reselect.py`, `six_modules.py`, `six_combo2.py`, `six_life.py`, `six_build.py`, `b7_report.md`.

**Sistema actual en 6 años** (`six_base.json`):

| Perfil | Trades/día | WR | PF | $/mes | DD máx. | Peor mes | Meses + | Sharpe |
|---|---|---|---|---|---|---|---|---|
| Ultra | 4,7 | 66,3% | 1,50 | $2.184 | $4.582 | −$2.210 | 59/73 | 3,70 |
| UltraQ | 4,0 | 69,2% | 1,53 | $1.980 | $4.759 | −$2.066 | 59/73 | 3,58 |
| WR70Plus | 3,4 | 70,7% | 1,54 | $1.542 | $3.223 | −$2.109 | 60/73 | 3,60 |

- Ultra por año (PF):

  | 2020 (oct-dic) | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
  |---|---|---|---|---|---|---|
  | 0,98 | 1,45 | 1,80 | 1,23 | 1,42 | 1,58 | 1,58 |

- Con 4 ticks de slippage por lado: PF 1,41.

**Qué se probó.** El criterio fue el mismo en todos los casos: elegir en 2020-10 a 2023 y comprobar en 2024-26, sin exigir 2010-19.

- **54.944 estrategias ya minadas:**
  - El ORB de 08:20 vuelve a aparecer, pero queda descartado: el backtest con ticks le saca el edge.
  - Quedan 7 módulos nuevos, uno por señal (`six_combo2.py`).
- **Módulos actuales:**
  - Ninguno mejora al quitarlo en los dos períodos a la vez.
  - ENG10 sigue apagado: falla en 2024-26.
  - LATEFH sí suma.
  - Los pesos por módulo elegidos en 2020-23 empeoran 2024-26, así que se rechazan.
- **5 familias nuevas** (agente, `families7.py`: squeeze, aceptación del rango previo, eficiencia del recorrido, posición en el rango nocturno, aperturas semanal/mensual): ninguna suma. La única con persistencia repite el MOM1030 que ya operamos.

**Módulos nuevos** (grupo 11, `SixYearModules`, **apagado por defecto**):

| Módulo | Qué hace | Trades T1 / T2 | PF T1 / T2 | PF T2 +4 ticks |
|---|---|---|---|---|
| CA04V | 04:00, sigue el precio si está ≥ 0,20 ATR del VWAP de sesión; stop 0,15 ATR, 1R | 103 / 135 | 1,95 / 1,21 | 1,13 |
| SO04 | 04:00, ≥ 0,35 ATR de la apertura de las 18:00, con la tendencia; 1R | 62 / 70 | 1,24 / 1,33 | 1,25 |
| GD03 | 05:00, va contra la movida desde las 03:00 (≥ 0,2 ATR), con la tendencia; stop en el extremo, 2R | 84 / 70 | 1,83 / 1,32 | 1,20 |
| RV11 | 11:00, volumen relativo ≤ 0,8 y ≥ 0,25 ATR del cierre previo; sigue la dirección, 1R | 56 / 51 | 1,58 / 1,52 | 1,44 |
| ENG26 | Vela 4H 02-06 envuelve a la de 22-02; entra a las 09:30, 0,5R | 106 / 102 | 1,57 / 1,33 | 1,26 |
| ORFAIL | Ruptura fallida del rango de 15 minutos, con la tendencia; objetivo el otro lado del rango | 144 / 143 | 1,25 / 1,25 | 1,20 |
| CAM3 | Falso quiebre de Camarilla L3/H3, con la tendencia; objetivo el VWAP | 73 / 65 | 1,29 / 1,34 | 1,24 |
| LATEFH | Ya existía; el mismo interruptor lo prende | 181 / 165 | 1,39 / 1,47 | — |

**Resultado con todos prendidos** (`six_build.py`; incluye el bloqueo de entradas opuestas a una posición abierta):

| | Ultra hoy | Ultra + módulos nuevos |
|---|---|---|
| Sharpe 2020-23 / 2024-26 | 3,45 / 3,96 | 3,76 / 4,09 |
| Ganancia en 6 años | $156,4 mil | $170,2 mil (+9%) |
| DD máximo | $4.694 | $4.406 |
| Peor mes | −$2.210 | −$2.150 |
| WR | 66,7 / 65,8% | 65,3 / 64,1% |

**En cuentas** (`six_life.py`, MFFU 50K, 1 contrato, preset actual, $ por mes por cuenta):

| Período | Edge completo | 35% menos edge | Pasar la evaluación en ≤ 20 días |
|---|---|---|---|
| 2020-23 | 1.713 → 1.984 | 1.142 → 1.351 | 30 → 33% |
| 2024-26 | 2.009 → 2.076 | 1.128 → 1.136 | 44 → 42% |

- En 2024-26, con 35% menos edge, P(año negativo) pasa de 0 a 9% y el percentil 10 baja de $557 a $159.

**Veredicto:** mejora poco y no pasa el criterio de cuentas de la auditoría. Por eso queda apagado hasta probarlo en NinjaTrader.

**Para probarlo:**

1. F5.
2. Strategy Analyzer: MNQ 1 minuto, 2020-10-15 a hoy, Ultra, 1 contrato. Dos corridas: `SixYearModules` en false y en true.
3. Exportá los trades de la corrida en true y corré `python parity_check.py <csv> --set ultra6` desde `research/mine`.
4. Prendelo solo si pasa la paridad y la corrida en true le gana a la otra.

Backup del archivo anterior: `NQMaster_backup_pre_six.cs`. El script `patch_six.py` lo regenera.

## ★★★★★★★★★ 2026-10-15 (later): "big size when an 80% strategy fires, to pass the eval fast" + update (English)

Scripts: `research/mine/sniper_eval.py`, `sniper_uniform.py`, `sniper_life.py` (-> `.json` / `.csv`). Code patches: `patch_evalhw.py`, `patch_report.py`.

Setup of every test:
- Data: real Databento NQ minute paths 2020-26, Ultra after the 10-12 overhaul + CPI09.
- Costs: +1 tick per side; firm rules as `month80.py`; daily profit stop 0.9 × consistency × target.
- Choose on starts 2020-03..2023-10 (T1), check on starts 2024-26 (T2). "Pass ≤ 1 month" = within 20 listed days (about 22 trading days).

**1. The idea as asked: any module that won ≥ 80% over the past year → big size.**
- Walk-forward flag: the module's own trades of the previous 365 days, at least 20 of them, with win rate ≥ 80%. Mostly MOM11, REV06 and MOM1030, about 4.8 trades per week.
- Those trades win 79.6% but average **+$46 per win vs −$132 per loss**, PF 1.34. That is lower than the full system's PF (~1.5).
- One loss at 10 contracts is about −$1,300, which is most of a 50K trailing drawdown.
- Lucid Pro 50K, 1 contract base, sniper trades at 8 contracts: single-eval pass ≤ 1 month 38/39% (T1/T2), but **busts 57/42%**.
- Thresholds of 75%, 85% and a 2-year window behave the same. Sniper-only (no other trades): worse.
- Compared with simply trading 2-4 contracts on everything, it is worse: Lucid Pro 50K at 2c passes 47/47% with 46/49% busts.
- **Verdict: not a good idea.** A high win rate with small targets does not mean a big edge. Size there adds variance, not edge.

**2. What does work: the two fixed ~80% modules (MOM1030, CPI09) at ×8 during the eval only.** 1 contract base, single eval.

| 50K eval, 1 contract | MOM1030/CPI09 ×1 | ×4 (default) | **×8** |
|---|---|---|---|
| Lucid Pro 50K, pass ≤ 1 month T1 / T2 | 24.6 / 35.1% | 27.7 / 41.3% | **33.5 / 46.4%** |
| — busts T1 / T2 | 18 / 24% | 19 / 23% | 27 / 24% |
| — 35% less edge, pass ≤ 1 month | 19.3 / 21.4% | 21.3 / 26.5% | **24.7 / 33.1%** |
| Lucid Flex 50K, pass ≤ 1 month | 24.3 / 34.8% | 27.3 / 40.3% | **33.6 / 47.8%** |
| MFFU Rapid EOD 50K, pass ≤ 1 month | 20.0 / 26.5% | 22.4 / 33.4% | **28.5 / 40.9%** |
| Peak open micros | 10 | 10 | 17 |

- **Lifecycle per 50K seat** (eval with restarts → funded → payouts), $ per month T1 / T2, 35% less edge in brackets:

  | Seat | ×1 / ×1 | ×4 / ×4 (today) | **eval ×8 / funded ×4** | ×8 / ×8 |
  |---|---|---|---|---|
  | MFFU | 1,064 / 1,583 (502 / 768) | 1,324 / 1,865 (708 / 1,008) | **1,351 / 1,903 (852 / 1,107)** | 1,602 / 2,168 |
  | Lucid Flex | 875 / 1,066 (448 / 644) | 939 / 1,230 (563 / 663) | **980 / 1,322 (656 / 686)** | 1,073 / 1,380 |

  - Accounts lost per year: about the same for eval ×8 / funded ×4 as for ×4/×4.
  - ×8 in the funded account roughly doubles funded busts (MFFU 1.2 vs 0.3-0.4 a year), so it stays eval-only.
- Whole portfolio at ×8: PF still rises, but Sharpe peaks at ×4-×6 and the drawdown grows (2020-23: $6.2k vs $4.6k). Outside evals ×4 stays the setting.
- 25K accounts ($1,000 drawdown): ×8 is too big (Lucid Pro 25K, 2020-23 pass 45 vs 53%). Keep the 25K presets (2 contracts, ×4).
- Fastest single eval is still more contracts on everything: Lucid Pro 50K 3c passes about 44% within a month and about 38-43% within 10 days.

**3. Implemented in NQMaster (stub compile OK, NOT compiled in NinjaTrader: F5).**
- `EvalHighWrMultiplier` (group 07, 0-8, default 0 = normal ×4). In PropMode Eval it replaces the MOM1030/CPI09 multiplier.
  - **Presets Lucid50K and Mffu50K set it to 8** in Eval; the preset printout shows it.
  - Funded accounts keep ×4; the SAFE gear (noBoost) still removes it.
  - Backup: `NQMaster_backup_pre_evalhw.cs`.
- `ModuleHealthReport` (group 10, default on). The Output window and log file list per module: trades, win rate, PF and net, for the whole run and the last 365 days.
  - It marks modules at ≥ 80% last year and modules losing last year (review).
  - It prints when the strategy goes live (loaded history) and at the end of a backtest.
  - It is for the yearly review, not for sizing.
- `DisableModules` (group 10, comma list, any profile). Switches modules off by name, e.g. `REV06`, which the walk-forward yearly review (`robust16.py`) flags for 2027. Backup: `NQMaster_backup_pre_report.cs`.

**Settings for a 50K eval now:** Profile Ultra, Contracts 1, PropMode Eval, PropPreset Lucid50K or Mffu50K (sets ×8). Funded: same preset with PropMode Funded (×4).

## ★★★★★★★★ 2026-10-15: "80%+ setups at 4 contracts" (English)

Scripts: `research/mine/wr80_lab.py` -> `wr80_lab.json` / `wr80_lab.csv`, and `research/mine/size_q.py`.

**Question.** Can we know before the entry that a trade belongs to a group that wins 80% or more, and trade 4 contracts there?

**Search.** Every Ultra trade from 2010 to 2026 (real Databento NQ) gets 19 features known before the entry:
- trend, 5/20/60-day returns, ATR regime, stop size;
- VWAP distance, gap, prior-day range and position;
- overnight range, position in the day's range, last-30-minute move, volatility, weekday.

Each candidate setup is one module × one feature × one quantile side. The protocol was fixed before looking:
- Chosen on 2020-23 with win rate ≥ 80% and PF ≥ 1.5.
- Must then hold in 2024-26: win rate ≥ 80% and PF ≥ 1.3.
- And in 2010-19: win rate ≥ 75% and PF ≥ 1.1.

**Result.**
- 182 setups pass 2020-23 and 30 also pass 2024-26 and 2010-19.
- **The same search with the features shuffled at random also gives about 34 survivors (maximum 44).** So no feature finds better trades than chance.
- Every survivor is just **MOM1030**, a module whose normal win rate is already about 80%: 80% in 2020-23, 83% in 2024-26, 75-79% in 2010-19.
- Conclusion: we cannot predict which individual trades will win 80%+. We can only pick the modules whose normal win rate is about 80%.

**Implemented: 4 contracts on the two ~80% modules.**
- MOM1030 win rate: 80-83% since 2020, 75-79% before.
- CPI09 win rate: 78-81% since 2020.
- New properties: `Mom1030Multiplier = 4` and `Cpi09Multiplier = 4`, group 01.

| | Sharpe 2010-14 / 2015-19 / 2020-23 / 2024-26 | PF, same periods | $ 2020-23 / 2024-26 | Max drawdown 2020-23 / 2024-26 |
|---|---|---|---|---|
| Ultra (before) | 0.26 / 1.16 / 3.44 / 3.74 | 1.026 / 1.132 / 1.474 / 1.506 | 78.6k / 77.5k | 3,621 / 4,447 |
| Ultra + MOM1030 x4 + CPI09 x4 | 0.42 / 1.23 / 3.54 / 3.96 | 1.042 / 1.139 / 1.481 / 1.529 | 86.3k / 86.2k | 4,582 / 3,661 |
| UltraQ (before) | 0.61 / 1.14 / 3.36 / 3.59 | 1.068 / 1.142 / 1.510 / 1.531 | 71.0k / 69.4k | 3,390 / 3,985 |
| UltraQ + x4 | 0.76 / 1.17 / 3.48 / 3.78 | 1.085 / 1.145 / 1.519 / 1.552 | 78.8k / 77.6k | 4,711 / 3,143 |

- Sharpe and PF are higher in all four periods, and income rises about 10-11%.
- The 2020-23 drawdown is about $1k larger.
- Rejected: ORB60 x2 (higher PF but lower Sharpe and +$1.3k drawdown); MOM11 x2 (it lost money in 2010-19).
- **ORB at 75%+ win rate:** it is a target choice, not a better setup. ORB60 at 0.4R wins 74-75% with PF 1.42-1.51; at 0.6R (the current setting) it wins 68-71% with PF 1.60-1.62. A higher win rate there means lower PF.

**Options open interest (CME QuikStrike heatmap data), 2026-10-15** — `research/mine/oi_lab.py` -> `oi_lab.json`. This uses Databento NQ quarterly options (NQ.OPT, which does not include the weeklies), with OI as published the day before. It cost about $7.80 of free credit.

| Test | 2024-25 | 2026 |
|---|---|---|
| Close nearer the biggest-OI strike than the open was (front expiry) | 44.6% (control strike 43.1%) | 38.5% (control 43.2%) |
| First touch of a top-3 OI strike, 30 min later reversed | 46.6% (ordinary round number 50.2%) | 45.8% (round number 45.4%) |
| Ultra trades with a big OI strike between entry and target (within 0.4%) | WR 65.0%, PF 1.42 vs 66.2%, 1.47 without | WR 63.0%, PF 1.51 vs 66.8%, 1.66 without |

- No magnet effect and no support/resistance effect.
- Trades with an OI wall ahead are slightly weaker, but they are still clearly profitable (PF 1.4-1.5). Skipping them would lose money.
- **Verdict: the open-interest heatmap does not help NQMaster.** Nothing was implemented.

## ★★★★★★ 2026-10-14: higher win rate AND profit factor — profile UltraQ + CPI09 (English) — READ THIS FIRST

Scripts: `research/news_hist.py` (CPI calendar 2009-2019 from the BLS archive; 2020-26 was already in `news.py`), `research/mine/cpi_lab.py` (CPI strategies), `research/mine/ultra_q2.py` (levers screened on 4 periods), `research/mine/ultraq_build.py` (UltraQ trades + edge-monitor calibration), `research/mine/patch_cpi09.py` (code). Backup `NQMaster_backup_pre_cpi09.cs`.

Data: real Databento NQ 1-minute futures, 2010-06 to 2026-10. Four periods: 2010-14 and 2015-19 cost-normalised (cost 0.345% of ATR); 2020-23 and 2024-26 real $ per MNQ ($1.90 + 1 tick per side).

**1. CPI method (`cpi_lab.py`, 4,968 settings, CPI days only, 211 releases).**
- Most CPI rules lose. The median PF is 0.81-0.92 in every period, and choosing on 2020-23 did not predict 2024-26.
- One family holds in all four periods: **fade the CPI move at the 09:30 open**. Measure the move from the 08:30 bar open to 09:29; if it is at least 0.05 ATR, trade against it at the 09:30 open. Stop 0.35 ATR, target 0.5R, exit after 60 minutes.

| CPI09 | 2010-14 | 2015-19 | 2020-23 | 2024-26 |
|---|---|---|---|---|
| Trades | 42 | 45 | 41 | 27 |
| PF | 1.58 | 1.13 | 1.94 | 2.62 |
| Win rate | — | — | 78% | 81.5% |

- With 4 ticks of slippage per side, the 2024-26 PF is still 2.55.
- The same rule on ordinary days loses (PF 0.82-0.93), so the effect is specific to CPI days. On NFP days it does not hold (2015-19 PF 0.6-0.9).
- The neighbouring settings agree: entering 30 or 60 minutes after the release with a minimum move of 0-0.2 ATR all stay above PF 1.
- Entering right after the release (08:31-08:45) works in 2024-26 but **loses in 2020-23**, because CPI moves trended in 2021-23. So no early entry is used.
- **Caveats:**
  - It trades only about 12 times a year, so it adds roughly $25-50 per month.
  - The samples are small: 18 of 4,968 settings passed, about what chance alone would give. The case for it is the CPI-only control and the stable neighbouring settings.
- It is now module **CPI09**, on by default in Ultra, UltraQ and WR70Plus.
- Effect on WR70Plus: win rate +0.03..0.14 and PF +0.005..0.01 in 3 of 4 periods; in 2015-19 the win rate is -0.03 and PF +0.001, i.e. flat.

**2. Ultra levers (`ultra_q2.py`, list fixed before looking).**
- Tested: drop REV06 / ON07 / the wide VW13 lot / MOM11 / LON / ICT, skip CPI mornings, skip CPI days, skip NFP mornings, and add CPI09.
- No single change raises both win rate and PF in all four periods. The high-win-rate modules (REV06, MOM11) have low PF, and the high-PF modules (LON, ICT, ON07) have low win rates.
- The combination that does raise both everywhere is **UltraQ** = Ultra without ON07, LON, ICT and without the wide VW13 lot, plus CPI09:

| | 2010-14 | 2015-19 | 2020-23 | 2024-26 |
|---|---|---|---|---|
| WR Ultra → UltraQ | 59.7 → 63.5 | 61.5 → 64.6 | 66.9 → 70.2 | 65.7 → 68.3 |
| PF Ultra → UltraQ | 1.023 → 1.068 | 1.133 → 1.142 | 1.470 → 1.510 | 1.499 → 1.531 |
| $ per month (real) | | | 1,610 → 1,478 | 2,301 → 2,103 |
| Max drawdown (real) | | | 3,470 → 3,390 | 4,570 → 3,985 |

- PF is equal or higher in every year 2020-26: 1.41, 1.52, 1.77, 1.29, 1.40, 1.52, 1.68.
- The win rate is +2-4 points every year.
- About 3.9 trades a day.
- Sharpe is about equal: +0.38 / -0.02 / -0.04 / -0.06 versus Ultra.
- **The cost: about 8% less money.** For prop lifecycle income, Ultra stays slightly ahead.
- The changes were picked after seeing all four periods (10 combinations compared). Expect part of the gain to shrink live.

**How to use:**
- Profile **UltraQ** (new) with Contracts 1. CPI09 is on automatically (UseCpi09).
- The CPI dates for 2024-2027 are built in. Add later years in "Extra CPI release dates".
- Edge monitor for UltraQ: k 0.0696, h 20.87.
- To validate in NinjaTrader, export the UltraQ run's trades and run `python nt_compare.py <trades.csv> --set ultra_q`.
- Not compiled in NinjaTrader yet; the stub type-check passes. **Press F5 on the PC.**

## ★★ 2026-10-12 overhaul — READ THIS FIRST (English)

Full report: https://claude.ai/artifact/61HUsYa5HWgrGunADkmDN2 (NQMaster System Audit). Research:
- `research/mine/hist_profiles.md`: every profile on the same real futures data.
- `cand16.py`, `cand16_life.py`, `robust2_*.py`: candidates and the risk layer.
- `stress_hist.py`, `stress_vol.py`, `liqbuf.py`: August-type stress tests.
- `rules16_*.py`: context rules checked on 2010-19.
- `audit_code_2026-10-12.md`: code audit.
- `audit_bestpractices_ai_2026-10-12.md`: best practices and the Python/AI question.

**Older sections below use profile names that no longer exist.** If an older section disagrees with this one, this one wins.

### Profiles now: Ultra (default), WR70Plus, Durable, Custom
- **Removed:** MaxSharpe, WinRate70, MaxPlus, MaxPlus2, Core, MaxTrades, and NQMaster's Gold profile (gold runs in GoldMaster.cs). On the same real futures each later version beat the earlier ones (`hist_profiles.md`):

  | Version | Sharpe 2020-26 |
  |---|---|
  | MaxSharpe | 2.60 |
  | MaxPlus | 2.77 |
  | MaxPlus2 | 2.90 |
  | Ultra (old) | 3.43 |

  No old system did better. **A saved chart/template/workspace that used a removed profile will not load the strategy: remove it and add NQMaster again.**
- **Ultra** changes:
  - ENG10 and LATEFH are off by default (`UseEng10` / `UseLateFh` still exist). The audit found them at chance level.
  - The ORB90 "VWAP" and ORB60 "ATR" context boosts are removed. On 2010-19 data never used to choose them, they held in 1 of 4 periods and failed in 2015-19 and 2024-26.
  - New `MinStopAtr` 0.10: structure trades with a stop narrower than 0.10 x daily ATR are skipped (win rate +0.4-0.8 points in all 4 periods).
- **WR70Plus:** the same two boosts removed, plus the same minimum stop.
- **Durable (new):** the 6 modules that held up on 16 years of real futures (ORB60, ORB90, MSEQS, CRT11, VOLB 2R, NF05). This is the fallback if the edge monitor alarms.
- **Custom:** every switch applies. MOM1130 and RSI2 are only available here.

Real NQ futures, 1 base contract, $1.90 + 1 tick per side:

| Profile | 2010-14 PF* | 2015-19 PF* | 2020-23 WR / PF / Sharpe / $ per month | 2024-26 WR / PF / Sharpe / $ per month | 2024-26 max DD / worst month |
|---|---|---|---|---|---|
| Ultra (old) | 1.01 | 1.12 | 66.6% / 1.48 / 3.53 / $1,912 | 64.9% / 1.46 / 3.52 / $2,395 | $5,871 / -$3,635 |
| **Ultra (new)** | 1.02 | 1.13 | 66.9% / 1.47 / 3.38 / $1,717 | **65.7% / 1.50 / 3.65** / $2,304 | **$4,570 / -$2,670** |
| WR70Plus (old) | 0.98 | 1.07 | 71.8% / 1.59 / 3.68 / $1,440 | 68.8% / 1.46 / 3.17 / $1,581 | $4,059 / -$2,950 |
| **WR70Plus (new)** | 0.98 | 1.09 | **72.2%** / 1.57 / 3.59 / $1,359 | **69.4%** / 1.48 / 3.30 / $1,567 | $3,893 / -$2,885 |
| Durable | 1.18 | 1.23 | 62.9% / 1.60 / 2.73 / $953 | 60.2% / 1.66 / 2.91 / $1,429 | $3,845 / -$2,504 |

\* Cost-normalised; this data was never used to choose anything.

August 2026 at 1 contract: Ultra old -$1,830 (PF 0.76), Ultra new -$1,210 (PF 0.83), WR70Plus -$2,950.

### Risk layer (prop accounts) — the main change against months like August
Losing months are not predictable:
- Month-to-month autocorrelation is about 0.
- Volatility, chop and VIX filters do not predict them.
- 11 of 81 months lost money, which is what random ordering of the same trades gives (13.6% vs 15.6%).

What breaks accounts is a few large-risk trades (VOLB, ORB60, MSEQ) while the cushion is small. So:
- **`RiskCapPerContract` $300 (group 07):** while the cushion is below **`EvalRiskCapCushion` $1,200** (eval) or **`FundedRiskCapCushion` $2,000** (funded), trades risking more than $300 per base contract are skipped. Above those cushions, everything trades.
- **`FundedCushionSafe` default is now 0.** The cap replaces the old SAFE gating.

MyFundedFutures Rapid EOD 50K lifecycle, 1 contract, 1,000 resampled years:

| Setup | $/month 2020-23 / 2024-26 | +1 tick | Accounts lost per year |
|---|---|---|---|
| Ultra old, no cap | $1,115 / $1,508 | $1,005 / $1,397 | 0.56 / 1.65 |
| **Ultra new + cap** | $893 / $1,327 | $788 / $1,214 | 0.45 / **0.70** |
| WR70Plus new + cap | $569 / $674 | $497 / $605 | 0.18 / 0.48 |

Lucid Flex 50K: Ultra new + cap $690 / $882 per month with 0.94 / 1.32 accounts lost, vs old $843 / $1,025 with 1.16 / 3.06. **The trade-off: about 10-20% less money for about half the lost accounts in 2024-26.**

### Honest answer on "never lose an account in a month like August"
Every eval and funded account was started on every real day of summer 2026 (`stress_hist.py`), MFFU 50K, 1 contract:

| Setup | Eval pass, starts Jun-Aug 2026 | Funded busted within 60 days |
|---|---|---|
| Ultra old | 16% | 88% |
| **Ultra new** | 18% | **59%** |
| WR70Plus old | 25% | 73% |
| **WR70Plus new** | **33%** | **47%** |

Over all of 2020-26 the new setup is equal or better: eval pass 80.8% / 75.5% vs 80.6% / 72.8%, and funded 60-day busts 11.9% / 18.0% vs 16.2% / 31.4%.

Summer 2026 had a daily ATR of 530-600 (normal ~340) and a drawdown of $3,671 at 1 contract. A $2,000 trailing drawdown cannot absorb that.

Rejected because they cost more than they saved (2020-23 history and resampling):
- **High-volatility guard** (the cap at any cushion when ATR > 1.2-1.5 x its 250-day median, `stress_vol.py`): -$150 to -$500 per month.
- **Intraday "stop before liquidation" buffer** ($100-400 above the threshold, `liqbuf.py`): no gain.

What protects you in practice:
1. The risk cap.
2. Staggering account starts so they do not all sit on a small cushion together.
3. WR70Plus in the funded account if you prefer fewer busts over money.
4. The edge monitor with recalibrated thresholds:

   | Profile | k | h |
   |---|---|---|
   | Ultra | 0.0758 | 18.57 |
   | WR70Plus | 0.0577 | 12.18 |
   | Durable | 0.0458 | 10.71 |

   Ultra's false-alarm rate is 0.5% per year.

### Operations layer (code audit) — group "10. Operations (safety)"
- **Account sync guard** (on):
  - If the account position and the strategy position differ for 2 bars (firm auto-close, manual flatten, restart with a real position, overfill), the strategy flattens that instrument on the account, raises an alert and stops.
  - **Never trade MNQ/MGC by hand on an account where the strategy runs.** If you must, turn this off first.
- **Skip holiday / half-day sessions** (on):
  - The real session end is read from NinjaTrader's trading hours.
  - No entries in early-close sessions; flat 5 minutes before an early close.
  - All entries are cancelled at every session start.
  - No entries on a bar that arrives more than 2 minutes late.
  - In the 2025-26 NT run, these sessions lost $1,367 on 51 trades.
- **Max open contracts** (20) for the whole account (MNQ + MGC): Lucid 50K funded 20, MFFU 50K 30. The validated peak is 11 MNQ at 1 contract.
- **Roll guard** (on):
  - No new entries from the roll date of the chart's contract (MNQ Dec-26: 2026-12-10).
  - Roll: after 16:00 ET on that day, disable both strategies, enable them on the next contract with the same settings, and keep "Merge back adjusted".
- **Log file** (on): `Documents\NinjaTrader 8\nqmaster_logs\<account>_<date>.txt`. Alerts for target reached, drawdown guard, edge alarm, rejections, stale orders and mismatches.
- **Other fixes:**
  - 2027 CPI/NFP and the missing 2026-10-02 NFP are in the news list. A warning appears when the list ends within 35 days.
  - Unreadable dates are printed.
  - Realtime stale orders keep blocking the opposite side.
  - Multi-lot exits are tracked per lot.
  - A mid-session restart uses the saved day start for the cushion.
  - 2 rejections stop a module for the session; "liquidation / disabled / margin" rejections stop new entries.
- **GoldMaster:** flatten at **16:00 ET** (was 16:51: MFFU closes at 16:10, Lucid at 16:45). The research re-price is neutral; see GOLDMASTER_GUIA.md.

### Recommended settings (unchanged firms, new defaults)
- **MyFundedFutures Rapid EOD 50K**
  - Eval: Profile Ultra, Contracts 1, PropMode Eval, EvalProfitStop 800, MaxOpenContracts 30.
  - Funded: PropMode Funded, Contracts 1, withdraw down to $4,100 profit. Step-up (FundedStepUpCushion 3000) is optional: more money, more variance.
  - GoldMaster Robust 1 contract with FlattenTime 1600.
- **Lucid Flex 50K:** the same, with EvalProfitStop **1350** (not 1400 / 700, see the 2026-10-13 section) and MaxOpenContracts 20. Presets set all of this.
- **Prefer fewer busts over money:** WR70Plus in the funded account.

### What you need to do
1. Copy `NQMaster.cs` and `GoldMaster.cs` to `Documents\NinjaTrader 8\bin\Custom\Strategies` and press **F5**. They were type-checked here against an NT8 API stub, not compiled; if F5 shows an error, send it to me.
2. Remove old NQMaster instances that used removed profiles and add them again.
3. Run the Strategy Analyzer on MNQ 1m from 2025-01-04 with Profile Ultra, Contracts 1 and default settings. Send the trades CSV.
   - Expect fewer trades than the 2026-10-09 run (2,221): ENG10/LATEFH are off, holiday sessions are skipped, and the minimum stop applies.
4. Paste the backtest numbers into the chat before going live.

---


`NQMaster.cs` está compilada e instalada. En NinjaTrader abre el NinjaScript Editor y pulsa **F5**. Reemplaza las 11 instancias anteriores.

## ★ 2026-10-08 research round (English): trade quality, quant strategies, overfitting audit, prop firms
Five parallel studies. Files: `research/mine/wrq_*` (trade quality), `q_*` (quant literature), `audit_*` (overfitting audit),
`acct1c_*` (1-contract account economics), `mffu_*` and `news_cost*` (MyFundedFutures), prop-firm survey notes in
`research/mine/propfirms_2026.md`.

### 1. New rules in NQMaster (group 02, all ON by default)
| Property | Rule | Effect (IS / CFD 2024-26 / MNQ 2024-26) |
|---|---|---|
| `OrbPriorCloseAtr` = 0.10 | ORB60 / ORB90 only trade when the breakout level is >= 0.10 x daily ATR beyond the prior RTH close in the trade direction (-1 = off) | ORB60 PF 1.62/1.60/1.56 -> 1.92/1.81/2.05; ORB90 1.43/1.31/1.38 -> 1.87/1.48/1.75 |
| `VolbBreakEven` = true | VOLB 2R (Ultra): stop to entry + 0.10R once price reaches +0.75R | VOLB WR 52/51/50% -> 61/62/61%, PF 1.25/1.52/1.50 -> 1.30/1.66/1.57 |
| `MomAgreement` = true | MOM1030 / MOM13 (Ultra) only enter when another module already holds a filled position the same way | MOM1030 PF 1.08/1.13/1.17 -> 1.34/1.46/1.71 (2015-19 0.89 -> 1.21); MOM13 1.31/1.17/1.19 -> 1.54/1.45/1.51 |
| `VolbTrendLastEntry` = 1047 | trend-only VOLB (WR70Plus, Estable gear): no entry after 10:47 ET (0 = off) | VOLB_tf1 PF 1.47/1.24/1.20 -> 1.72/1.34/1.31 |

Portfolio (1 base contract, $1.90 + 1 tick, FOMC skipped):
| | WR IS / C24 / REAL | PF IS / C24 / REAL | Sharpe | $/month REAL |
|---|---|---|---|---|
| Ultra before | 65.0 / 63.3 / 63.8 | 1.42 / 1.42 / 1.45 | 3.31 / 3.49 / 3.70 | 2,711 |
| **Ultra now** | **66.6 / 64.9 / 65.8** | **1.50 / 1.50 / 1.54** | 3.71 / 3.70 / 3.95 | 2,707 |
| Ultra now, lean (`UseOn07`, `UseLateFh`, `UseEng10` = false) | 67.5 / 65.8 / 66.8 | 1.52 / 1.53 / 1.57 | 3.60 / 3.69 / 3.92 | 2,534 (max DD -11%) |
| WR70Plus before | 70.6 / 68.0 / 68.8 | 1.52 / 1.41 / 1.46 | 3.36 / 2.88 / 3.15 | 1,769 |
| **WR70Plus now** | **71.3 / 68.8 / 69.8** | **1.61 / 1.45 / 1.53** | 3.86 / 3.08 / 3.50 | 1,751 |
Only these 4 of ~2,550 tested exit / filter changes survived (IS -> OOS correlation of PF gains ~0.0-0.1; PBO ~0.56 for
'pick the best exit / filter'): smaller targets raise WR mechanically but not PF. Lean Ultra: the audit rates ON07, LATEFH and
ENG10 as chance-level evidence (isolated parameter cells, profit concentrated in one year); dropping them costs 6-8% of $ but
raises WR and PF and lowers drawdown.

### 2. Quant strategies from the literature (q_*): nothing to add
9 new families (2,784 configs): noise-area intraday momentum (Zarattini 2024; real on NQ but it duplicates VOLB), pre-FOMC drift,
turn of month, pre-holiday, rebalancing flows, same-half-hour persistence, time-series momentum, variance-ratio regimes, NQ-vs-ES
relative strength, cross-asset lead-lag (1-minute lagged correlation 0.005-0.01). Two thin survivors (month-end rebalancing fade,
afternoon variance-ratio momentum) add +0.02..+0.2 Sharpe with confidence intervals including 0 and WR 40-55% -> not added.
"Quantum" trading: no demonstrated, implementable edge (best-known claim: HSBC + IBM 2025 on bond quote fill rates).

### 3. Overfitting audit (audit_*)
- Profiles pass the deflated Sharpe test at 300k trials (Ultra 1.00 CFD / 0.93 REAL); every year 2020-26 positive.
- Modules are weaker than their backtests: in most mined families the IS-best config has ~0 out-of-sample Sharpe.
  Strong: CRT11, MSEQ, ORB60, VOLB, LON, NF05, LF06. Watch: ICT x2 (2026 PF 0.73), MOM11, ORB90, VW13, REV06, LATE15, LF0430.
  Chance-level: MOM1030 / MOM13 without the agreement rule, ON07, LATEFH, ENG10; gold ENG0408, SVWAP22, ENG0206 (gold is a
  diversifier with low proven edge: DSR 0.03-0.26).
- Realistic forward expectation (+1 tick, 35% of the edge removed): Ultra WR ~63%, PF ~1.26, ~$1,700/month per base contract;
  WR70Plus WR ~69%, PF ~1.27, ~$1,100/month (2024-26 volatility). Range days remain the main risk (PF 0.76-0.84).

### 4. Prop firms (survey verified Oct 2026, sources in propfirms_2026.md)
- **Apex bans automation since 2026-03-01 (Apex 4.0)** -> the Apex scaling plan in OPERAR_5x150K.md is no longer valid.
- Topstep: NinjaTrader closed to new accounts (TopstepX only). Take Profit Trader, Alpha Futures, Phidias, Earn2Trade: no bots.
- Bot-friendly: Lucid, MyFundedFutures (MFFU), Bulenox, FundedNext, (FTMO Futures beta), Tradeify (exclusive use only).
- Going live closes the sim accounts at Lucid / Topstep / MFFU.

### 5. Best 1-contract plan: MyFundedFutures Rapid EOD 50K (mffu_rapid*.py, exact dense grids, 9 tests)
Rules (help.myfundedfutures.com, Aug 2026): eval $157 one-time, target $3,000, $2,000 EOD trailing (locks at +$100), no DLL,
30% consistency, min 4 days, 30 micros; funded: EOD trailing $2,000 locking at +$100, no consistency, no DLL, **daily payouts with
no cap** once $2,100 buffer is cleared (min $500), 90/10, max 3 Rapid accounts, **Tier-1 news: flat and no orders 2 min around
CPI / Employment Report / FOMC minutes** (bots allowed; no HFT, no hedging, no copy trading between traders).
| | Eval pass (hist / +1 tick / bootstrap) | Median days | $/month per account slot (mean / worst of 9) | Cash per funded month |
|---|---|---|---|---|
| Eval Estable 1c -> funded **1c**, keep $4,100 | 99/86/82 · 97/80/77 · 92/70/69 | 28-36 | **1,647 / 1,113** | ~2,360 |
| Eval Estable 1c -> funded 1c, 2c from $3,000 cushion (manual), keep $6,100 | same | same | 2,780 / 1,927 | ~4,100 |
| Lucid Flex 50K, eval Estable 1c -> funded 1c (acct1c_) | 99/87/85 | 26-31 | 1,033 / 840 | ~1,850 |
- News blackout cost (news_cost.py): Ultra -2.4/-4.0/-5.7% of P&L, WR70Plus -4.2/-1.3/-2.8% (IS/C24/REAL). Not in the table.
- Assumes the account keeps running (MFFU moves accounts to live at its discretion or after a $10k day; live = $0 start,
  $2,000 EOD, 90/10 daily, up to $5k of sim profit into a reserve). If it were moved to live after 12 payouts with no income
  afterwards: ~$960/month.
- Under the realistic forward haircut (35% of the edge removed, mffu_haircut.py): 1c/1c $712/month per slot (eval pass ~59%),
  1c -> 2c $1,171; cash per funded month still $1,690 (1c) / $2,800 (2c).

**NinjaTrader settings, MFFU Rapid EOD 50K**
- Eval: NQMaster Profile Ultra, Contracts 1, AdaptiveSize false, PropMode Eval, EvalTarget 3000, PropTrailingDD 2000,
  EvalCushionFull 1200, EvalSafeSet Estable, EvalProfitStop 800, ConsistencyPct 30, AtrStartMax 0, NewsBlackout false.
  GoldMaster Profile WinRate, Contracts 2, EvalTarget 3000, ConsistencyPct 30, AccountProfitStop 800, NewsBlackout false.
- Funded: NQMaster Profile Ultra, Contracts 1, PropMode Funded, FundedCushionSafe 0, FundedCushionFull 0, FundedProfitStop 0,
  FundedPayoutAt 4600, **NewsBlackout true**. GoldMaster Profile Robust, Contracts 1, AccountProfitStop 0, **NewsBlackout true**.
  Request a payout whenever the balance is >= start + $4,600 and withdraw down to start + $4,100.
- 2027 CPI / Employment Report dates are not published yet: add them to `NewsTimes` ("yyyy-MM-dd 08:30", comma list) when BLS
  publishes the 2027 schedule. FOMC minutes (decision + 21 days, 14:00) are built in through 2027.
- Ask MFFU support in writing to confirm that (a) a NinjaTrader bot is fine on Rapid EOD, and (b) holding positions through
  non-Tier-1 releases (e.g. 08:30 jobless claims, 10:00 ISM) is allowed on Rapid EOD sim funded; their policy text has one line
  that reads as 'no positions 2 min around any data release' (if so: -15-18% of Ultra P&L, news_cost.py scenario ALL).

## ★ 2026-10-09 Order-flow boost (EXPERIMENTAL, group 09 "Order flow", default OFF)

> **RESULT (same day): FAILED the out-of-sample test -> keep `UseOrderFlowBoost` OFF; the Tick Replay backtest below is not needed.**
> Second free Databento credit ($116.61 of $125): NQ aggressor trades for 11 NEW months (2025-05..2026-03) + MNQ for Sep 2025, rule unchanged
> (`research/mine/of_validate.py` -> `of_validate.json`). On 1,207 new Ultra trades the boosted 19% averaged $19.0 (PF 1.49, WR 64.8%) vs
> $19.4 (PF 1.42, WR 66.8%) for the rest; rank correlation -0.02; better in only 6 of 11 months; the top fifth of the delta was one of the
> WORST groups (PF 1.28). Boost ON made more $ (+18%) only because the size was bigger: PF 1.43 -> 1.45, max DD +9% = plain leverage.
> The Apr-Oct 2026 result was luck. Delta over the last 5 / 15 / 30 minutes: orderings flip between the samples too (`of_validate_other.py`).
> MNQ's own flow vs NQ's (Sep 2025): correlation 0.67-0.72, same boost decision 70% of the time.

What it does: NQMaster reads every trade from the tick stream (`OnMarketData`), splits volume into aggressive buys (trade at/above the ask) and aggressive sells (at/below the bid; tick rule in between, same as `OrderFlowRecorder.cs`), and keeps the **session cumulative delta** = (buys - sells) / (buys + sells) since 18:00 ET. When an entry goes the same way as the delta by >= `OrderFlowCvdMin` (0.015), its size is multiplied by `OrderFlowBoost` (2).
- `OrderFlowStack` off (default): never above 2x the base size (a trade already at x2 from context / confluence / ICT stays x2). On: x2 on top (up to 4x).
- Market entries use the delta at the bar close before the fill (= research). Resting stop / limit entries (ORB60, ORB90, VOLB, ENG10, LON, ICT) are re-sized every 1-minute bar until they fill (`ChangeOrder`; if NinjaTrader ignores a change, that order keeps its size and the Output says so).
- Not in safe / no-boost prop modes, not in the Gold profile. It changes **size only**: same trades, same entries, same exits.
- Dashboard line: current session delta, which side is boosted now, boosted / total entries. End of run (Output): "order flow: N trades read, X of Y entries filled with the boost".

Research (`research/mine/of_trades.py`, `of_boost.py` -> `of_boost.json`; Databento NQ aggressor trades 2026-04-01..10-08, Ultra on real NQ futures, $ per MNQ contract):

| Apr 1 - Oct 8 2026 | Entries boosted | Net | PF | Max DD |
|---|---|---|---|---|
| Boost OFF | - | $18,096 | 1.43 | $4,154 |
| Boost ON (cap, default) | 16% | $23,943 | 1.54 | $4,479 |
| Boost ON + Stack | 16% | $27,473 | 1.61 | $4,479 |
| Jul-Oct only (out of sample): OFF / cap | 12% | $3,082 / $5,368 | 1.13 / 1.21 | $4,154 / $4,479 |

Honest caveat: it was 1 of ~30 order-flow cells tested, with a weak rank correlation (0.06): it is NOT statistically proven. Boosted trades did better in every full month Apr-Sep, but that is ~100 trades. It also uses MNQ's own trades on an MNQ chart, while the research used NQ's.

### How to backtest it (Strategy Analyzer)
1. F5 in the NinjaScript Editor (the new code is parse-checked only).
2. Tools > Options > Market data: tick **Show Tick Replay**.
3. Strategy Analyzer: NQMaster, MNQ 12-26, 1 Minute, **Tick Replay ticked** in the data series, from **2026-02-01** (warm-up ~25 RTH days) to 2026-10-08, same commission / slippage 1 as before. Profile Ultra, Contracts 1, AdaptiveSize false, PropMode Off, everything else default.
4. Run A: `UseOrderFlowBoost` = false. Run B: `UseOrderFlowBoost` = true. Same settings, both with Tick Replay (slow: it reads every tick).
5. Check the last Output line of run B: about 12-20% of entries boosted is expected. "NO TICK DATA" = Tick Replay is not on or the data provider has no tick history for those dates.
6. Send both trade CSVs: `research/mine/nt_compare.py` + a split of boosted vs not boosted per module and per month will tell whether MNQ's flow behaves like NQ's. Keep it on only if run B beats run A in Jul-Oct too.
7. If MNQ shows nothing: one more run B on an **NQ** chart (Contracts 1 = 10x MNQ dollars) tests the exact research flow; if NQ works and MNQ doesn't, NQMaster can be changed to read NQ's flow while trading MNQ.

Live: the delta needs the whole session. A chart loaded mid-session does not boost until the next 18:00 ET start (dashboard: "waiting for the next 18:00 ET session") unless Tick Replay is also on for the live chart. Script `research/mine/patch_orderflow.py`; backup `NQMaster_backup_pre_orderflow.cs`.

## ★ 2026-10-10 Warm-up days (new setting, both strategies)

- **NQMaster** group "03. Risk / account" → `Warm-up days` (default **15** = validated: ATR from 14 RTH days, trend from 15 closes). Range 2-15.
- **GoldMaster** group "02. Risk / account" → `Warm-up days` (default **60** = validated). Range 2-60.
- With 2 the modules trade from the 3rd RTH day of loaded data. ATR is then the plain average of the few days seen and the
  trend is today's close vs the average of the few closes seen: until ~15 (NQ) / ~20 (gold) days are loaded the signals are an
  approximation and **those first weeks will not match the research**. After that everything is identical to the default.
- Live trading never needs a low value: when a strategy is enabled it first runs over the history loaded on the chart, so with
  **Days to load ≥ 45 (NQMaster) / ≥ 120 (GoldMaster)** it is already warmed up at the first live minute.
- Backtests that must match the research: keep the defaults and start the Strategy Analyzer 1-2 months (NQ) / 3 months (gold)
  before the period you want to look at. Script `research/mine/patch_warmup.py`; backups `*_backup_pre_warmup.cs`.
