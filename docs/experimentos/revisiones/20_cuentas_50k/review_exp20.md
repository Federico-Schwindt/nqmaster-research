# Revisión adversarial del experimento 20 (commit b7689b1): cuentas de 50K con caja de $1.000

> **Copia archivada el 2026-12-13.** Las rutas `/tmp/claude-0/s/213661026531/scratchpad/review_exp20/...` de abajo son esta carpeta (`docs/experimentos/revisiones/20_cuentas_50k/`). No se archivaron las copias del repo (`base/`, `mut1/` a `mut4/`): cada mutante queda como `mutN.diff`. Tampoco `reimpl_events.npz` (2,3 MB), que se regenera con `reimpl.py`. Disposición de cada hallazgo: sección «Revisión adversarial» de `docs/experimentos/20_cuentas_50k.md`.

Revisor independiente, 2026-12-13. El repo se usó solo para leer: no se editó ni se commiteó nada. Cada cifra sale de un script guardado en
`/tmp/claude-0/s/213661026531/scratchpad/review_exp20/`, y su salida está al lado en un `.out`. La re-implementación independiente
(`reimpl.py`, del agente anterior) reproduce el motor día por día: 24 celdas, 24.000 caminos, 6.048.000 días, 0 diferencias
(`compare_engine.out`). Las cifras de A y D salen de sus eventos (`reimpl_events.npz`).

**Veredicto de la revisión:** el «sin cambio» se sostiene. Ningún hallazgo lo invalida. La lectura informativa sobre FundedNext Flex 2c
exagera en un punto (hallazgo 2).

## Hallazgos

### 1. La condición «saldo > el que dejó el último retiro» de Lucid es una regla de Lucid, pero no está escrita en el plan · **bajo**

- **Qué dice el informe o el plan:** la fondeada `flex` del plan pide «5 días ≥ $150; min($2.000, 50 % de la ganancia), mínimo $500; 5 retiros;
  90 %». La condición de ganancia del ciclo no aparece. El control F dice que sus referencias están «escritas desde el texto de este plan».
- **Qué encontré:** la condición sale del centro de ayuda de Lucid (artículo 12945796, «LucidFlex Payouts», 2026-07-28). Está transcrita
  como «net cycle profit >0» en `research/mine/propfirms_2026.md:6`, el relevamiento primario del 8 de octubre. El motor la lleva desde
  `objective.py`/`prop_wf.py` (`bal - cyc0 > 0`), y también `NQMaster.cs` (`PropCycle`, `CycStart`, aviso «falta ganancia en el ciclo»).
  El relevamiento del 12-dic y el plan la omiten. Es un hueco de documentación, no un defecto del motor. Pero el control F no es «desde
  el texto del plan»: si fuera solo ese texto, la referencia no coincidiría con el motor (`compare_engine.out`: 120 a 479 caminos distintos por celda).
- **Peso sobre el veredicto (medido):** el primer cobro no cambia por construcción, porque en el primer retiro `cyc0 = 0` y el saldo ya es
  ≥ 1.000. Por eso la métrica primaria es idéntica en todas las configuraciones de Lucid. Con −35 %, períodos 2020-22 / 2023-26:

  | Configuración | Cobro ≤ 44 d | Caja agotada | Neto mediano |
  |---|---|---|---|
  | Base 25K, motor (con la condición) | 42,3 / 42,3 | 10,2 / 20,6 | 4.336 / 3.288 |
  | Base 25K, lectura literal | 42,3 / 42,3 | 10,2 / 20,5 | 4.546 / 3.323 |
  | Lucid 50K 2c 1080, motor | 49,8 / 48,9 | 17,3 / **33,3** | 6.045 / 3.616 |
  | Lucid 50K 2c 1080, literal | 49,8 / 48,9 | 17,3 / **33,3** | 6.049 / 3.636 |
  | FundedNext 2c 900 (no aplica: su regla de ganancia ≥ $500 por ciclo es explícita) | 48,5 / 47,2 | 8,0 / 15,8 | 6.591 / 5.751 |

  Con el edge completo pasa lo mismo: la caja agotada no cambia y el neto mediano se mueve ≤ $196. Con la lectura literal, la Lucid elegida
  falla igual en 2023-26 (caja agotada 33,3 % contra un tope de 25 %). **El veredicto no cambia.** Las otras 15 Lucid 50K no están
  re-implementadas. Las únicas con mayor primaria (eval 3c) tienen caja agotada 34,8 a 37,1 % en 2020-22, lejos del tope, así que no
  pueden pasar a ser la mejor Lucid elegible (esto es inferido).
- **Script:** `/tmp/claude-0/s/213661026531/scratchpad/review_exp20/A/tabla_condicion.py` → `A/tabla_condicion.out` (la columna `maxdif_vs_json`
  ≈ 1e-12 confirma que la variante «con condición» es el motor).

### 2. «La FundedNext 2c domina a la base» vale contra la base a precio de lista, no contra la base con cupón · **medio**

- **Qué dice el informe** («Lo que se ve», punto 2): cobra antes, agota menos la caja y deja más neto que la base (48,5 / 47,2 contra
  42,3 / 42,3; 8,0 / 15,8 contra 10,2 / 20,6; 6.591 / 5.751 contra 4.336 / 3.288).
- **Qué encontré:** el $74,99 de FundedNext es un precio de cupón (código FNFLEX: «solo con cupón», `propfirms_fundednext_2026-12-13.md:131`).
  La comparación pareja es contra la base con el código de 30 % ($67,90). Ahí la FundedNext 2c es **peor en caja agotada (8,0 / 15,8 contra
  4,0 / 7,1), en neto p10 (44 / −980 contra 431 / −416) y en año en pérdida (9,8 / 18,4 contra 7,6 / 13,2)**, en los dos períodos. Solo gana
  en cobro ≤ 44 d y en neto mediano. Esto vale en las 8 variantes de D. Contra la base a $97, el dominio vale en las tres métricas que cita
  el informe. En neto p10 de 2023-26 las dos quedan en el piso (−980 contra −970: es un empate que consiste en perder la caja).
- **Script:** `/tmp/claude-0/s/213661026531/scratchpad/review_exp20/D/robust.py` → `D/robust.out` (resumen al final, flags `+-+--`).

### 3. Robustez de la FundedNext 2c: la pista resiste todo salvo el precio sin promoción · **bajo** (confirma el informe)

Con −35 %, contra la base a $97 (4.336 / 3.288; caja agotada 10,2 / 20,6):

| Variante | Cobro ≤ 44 d | Caja agotada | Neto mediano | Neto p10 | Año en pérdida |
|---|---|---|---|---|---|
| Publicada | 48,5 / 47,2 | 8,0 / 15,8 | 6.591 / 5.751 | 44 / −980 | 9,8 / 18,4 |
| Sin promo ($84,99, reset $82,99) | 48,5 / 47,2 | 8,8 / 17,1 | 6.573 / 5.684 | −196 / −932 | 10,6 / 19,6 |
| Cargo de 3,5 % al cobrar | 48,5 / 47,2 | 8,0 / 16,2 | 6.324 / 5.492 | −13 / −980 | 10,2 / 18,7 |
| Reparto 80 % | 48,5 / 47,2 | 8,1 / 16,6 | 5.361 / 4.599 | −238 / −980 | 11,5 / 19,9 |
| Sin promo + 3,5 % + 80 % | 48,5 / 47,2 | 9,3 / 18,4 | 5.127 / 4.308 | −524 / −949 | 12,5 / 21,4 |
| $141,99 en todas | 48,5 / 47,0 | **28,2 / 44,2** | 5.089 / 1.903 | −994 / −994 | 29,9 / 46,0 |
| Piso blando (descartado el 13-dic) | 48,5 / 47,2 | 6,8 / 15,0 | 6.735 / 6.029 | 231 / −980 | 8,9 / 16,6 |

- Edge cero: neto mediano −980 contra −970 de la base, caja agotada 69,4 / 70,2 contra 73,5 / 76,0. Compras pagadas por año con −35 %:
  13,1 / 17,6 contra 11,9 / 14,3 de la base. FundedNext prohíbe el «account rolling» sin dar un umbral (`propfirms_fundednext_2026-12-13.md`, sección 10).
  Inferido: una eval a la vez no parece ser eso, pero no está verificado.
- **Lectura adicional («50 % de la ganancia» como ganancia del ciclo, no del saldo; la fuente solo da el ejemplo del primer retiro):** la
  primaria y la caja agotada no cambian. El neto mediano baja a 4.452 / 4.026 en la FundedNext 2c y a 3.316 / 2.657 en la base ($97);
  con cupón la base queda en 3.644 / 3.165. La ventaja en neto mediano se mantiene, pero un tercio menor. Ni el plan ni el informe nombran
  esta ambigüedad. Aplica a las dos firmas.
- **Scripts:** `D/robust.py` → `D/robust.out`; `D/ciclo_base.py` → `D/ciclo_base.out`; para la FundedNext con la lectura del ciclo,
  `/tmp/claude-0/s/213661026531/scratchpad/review_exp20/sens2.py` → `C_sens2.out`, parte (a). También `sens.out` (después del quinto retiro: si
  no hay más cuentas, el neto mediano baja a 6.142 / 5.697).

### 4. Lookahead o fuga: no encontré ninguno · **bajo**

Revisé el código (`prop_wf.race`, `exp18_new_rules.fund18` / `seat18`, `exp20_50k.flows20`) y los números:

- **Corte diario de la eval:** en cada minuto se revisa primero el quiebre (mínimo del minuto) y después la aprobación (cierre del minuto).
  El corte se aplica con el cierre del minuto en que se cruza. Todo usa información hasta ese minuto. Es una aproximación de resolución
  (el día termina en el cierre del minuto), no un lookahead. Supuesto sin verificar: la eval se aprueba en el minuto en que se cumple, pero
  FundedNext valida al cierre del día. Eso supone que la estrategia se aplana y se detiene al llegar al objetivo. No lo verifiqué en `NQMaster.cs`.
- **Decisión de pedir el retiro:** se toma al cierre del día, con el saldo de cierre, y rige desde el día siguiente. Coincide con
  «no withdrawal before EOD». La caja cuenta el cobro el mismo día (salvedad ya declarada en el plan).
- **Tope de riesgo de la fondeada:** la fila con o sin tope se elige con el colchón del cierre anterior (`cu = bal − thr` antes del día).
- **Precio por orden de compra:** depende del conteo acumulado de compras, no de nada futuro. Una compra por día como máximo.
- **Caminos y −35 %:** los bloques de 21 días empiezan al azar dentro del período, y el recorte es una constante diaria (35 % de la media
  del período, escalada por contratos y restada a cada minuto). Por el peso menor de los bordes, el «edge cero» deja +0,86 $/día en
  2020-22 y +0,17 en 2023-26 (0,8 % y 0,2 % del edge). El −35 % efectivo es −34,7 % / −34,9 % del edge de los caminos. Es despreciable.
- **Script:** `sens2.py` → `/tmp/claude-0/s/213661026531/scratchpad/review_exp20/C_sens2.out`, partes (b) y (c). La parte (c) da una correlación
  diaria de 0,9988 entre la lista de trades `ultra_d4` y los caminos desde el 2020-10-15.

### 5. Operaciones de menos de 10 segundos (FundedNext): no atan en la lista simulada; con datos de 1 minuto no se puede afirmar más · **bajo**

- Lista `ultra_d4` (7.573 operaciones, 2020-10-15 a 2026-10-08), pesada como la mezcla (0,4) de la simulación. Las operaciones que entran
  y salen en la misma barra son **0 % de la ganancia de las ganadoras**: hay 18 operaciones con duración de 1 barra y todas pierden.
  Inferido sin verificar en el código: el motor de 1 minuto no llena objetivos en la barra de entrada, así que ese 0 % es del modelo de
  llenado, no una evidencia.
- **Cota superior** de la fracción de menos de 10 s: cualquier operación de menos de 10 s sale en el mismo minuto o en el siguiente
  (duración ≤ 2 barras). Esas operaciones dan **3,88 %** de la ganancia de las ganadoras (4,23 % en 2020-22, 3,70 % en 2023-26). En ventanas
  de 5 días con operaciones (una aproximación del ciclo) dan como máximo **28,1 %**, la mediana es 1,5 %, y ninguna ventana llega a 30 % ni a 40 %.
  Por módulo: MOM1030 tiene 28,2 % de su propia ganancia ganadora en esa franja (1,8 % del total), VW13 14,1 %, MOM11 12,1 %.
- **Qué se puede concluir:** dentro de la lista simulada, la regla de 40 % no ata. **Qué no:** la duración real en segundos. Un objetivo que
  se toca segundos después de la entrada, el backtest lo registra en la barra siguiente o más tarde, o con otro resultado. Hace falta el
  registro de ejecuciones de NT8 con marca de segundos (por ejemplo, `OrderFlowRecorder`).
- **Hora de cierre (15:10 CT = 16:10 ET):** `trades2.py` leía mal el reloj. El minuto es la hora ET + 6 h (`research/prep.py`, la sesión
  arranca a las 18:00 ET). La última salida es el minuto 1316, o sea **15:56 ET**: ninguna operación queda abierta después de las 16:10 ET.
  LON entra a las 3:02 ET, dentro de la sesión de FundedNext (18:00 a 16:10 ET).
- **Scripts:** `/tmp/claude-0/s/213661026531/scratchpad/review_exp20/E/scalp_share.py` → `E/scalp_share.out`; `trades2.py` → `E/horario.out`.

### 6. mut2 (compras a precio de promoción 2 → 10**6) sobrevive: es esperable, pero vale un control barato · **bajo**

- **Por qué sobrevive:** el control O compara `flows20` contra `flows_brute` con el **mismo** parámetro `orden`, así que verifica el
  mecanismo, no el valor. El control K reproduce la FundedNext Flex del experimento 12 (precio fijo de $71, reparto 80 %) y no pasa por
  `fnflex50()`. Ningún control compara los parámetros de una cuenta contra el relevamiento. Con `cap1`, `D` o `split` pasa lo mismo. Los
  otros mutantes caen: mut1 (`prop_wf.py`, consistencia contra T en vez del total) por E, R y K; mut3 por A, F y K; mut4 por O.
- **Efecto medido de mut2 en la FundedNext 2c:** con −35 %, caja agotada −1,6 / −2,9 puntos y neto mediano +119 / +161. Con edge cero,
  caja agotada −4,1 / −4,2. No cambia el veredicto (el punto 3b eligió la Lucid). Pero un error de ese tamaño puede dar vuelta
  configuraciones que están en el borde, como la FundedNext 3c con 24,2 % de caja agotada en 2023-26.
- **Control propuesto (no implementado):** (a) que el informe imprima una tabla «parámetros usados» generada desde los objetos de cada
  candidato (T, D, traba, consistencia, días, corte, precios, `orden`, reparto, topes, mínimos, día que califica, retiros), para compararla
  contra el relevamiento; (b) un assert de milisegundos: con el objeto de la FundedNext Flex que sale de `fnflex50()`, una secuencia fija
  de 4 compras (nueva, reset, reset, nueva) tiene que costar 74,99 + 74,99 + 82,99 + 84,99 = $317,96.
- **Script:** `/tmp/claude-0/s/213661026531/scratchpad/review_exp20/F/mut2_effect.py` → `F/mut2_effect.out`; diffs de los mutantes con
  `diff -r base/research/mine mutN/research/mine`; resultados en `selftest_mut*.out`.

## Lo que verifiqué y da bien

- **Veredicto recalculado desde el JSON** con código propio (`verdict_check.py` → `B/verdict_check.out`):
  - Compiten 72 configuraciones y son elegibles 42 en 2020-22 (12 Lucid, 6 + 6 MFFU, 18 FundedNext).
  - La mejor es la FundedNext 3c 900 (50,3). El punto 3b elige la Lucid 50K 2c 1080 (49,8, a 0,5 de la mejor y +7,5 sobre la base).
  - En 2023-26 esa Lucid tiene caja agotada 33,3 % (tope 25 %): **sin cambio**, el mismo resultado que el JSON.
  - Con cupones, también sin cambio (Lucid 3c 1080, caja agotada 27,8 %).
  - Con un margen de 3b de 0,4 o menos, la FundedNext 3c pasa el punto 4 y no sostiene el punto 5 (a $141,99, caja agotada 52,7 %), así
    que el veredicto sería «cambio condicional». El informe lo dice.
  - Las primarias son múltiplos de 0,1 (1.000 caminos), así que el redondeo de la comparación es exacto.
- **`--selftest` sobre la copia `base`:** pasan los nueve controles (A 406.800 caminos; E 52.416 carreras, 0 diferencias; F 110.700
  corridas; O 43.200 caminos y 801.007 compras; M; L; T; R 156 métricas; K 216 métricas), en 336 s (`selftest_base.out`).
- **Re-implementación contra el motor:** 6.048.000 días, 0 diferencias (`compare_engine.out`). La re-implementación también reproduce el
  JSON publicado en la FundedNext 2c, con el piso duro y con el blando (diferencia ≤ 4e-12).
- **Control de lectura con edge cero:** ninguna configuración deja neto mediano positivo (JSON y `verdict_check.out`).

## Lo que no verifiqué

- No volví a correr la corrida completa (`exp20_50k.py` sin `--selftest`). Las cifras publicadas se tomaron del JSON del commit.
- No revisé las 15 Lucid 50K restantes con la lectura literal (inferido sin cambio por construcción: hallazgo 1).
- No revisé que el motor de 1 minuto prohíba objetivos en la barra de entrada, ni que `NQMaster.cs` detenga la eval al llegar al objetivo.
- No recalculé los intervalos de Monte Carlo, la estabilidad (2.000 remuestreos), el precio de equilibrio, las cuentas condicionales ni la tabla de cupones.
- No probé la robustez de la FundedNext 3c (24,2 % de caja agotada en 2023-26, a 0,8 del tope) ante el cargo de 3,5 % o sin promoción.
- No pude verificar la duración en segundos de las operaciones reales (hacen falta las ejecuciones de NT8).
