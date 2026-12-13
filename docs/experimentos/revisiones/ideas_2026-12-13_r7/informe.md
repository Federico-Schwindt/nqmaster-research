# Ronda 7: tres ideas no probadas para NQMaster, listas para pre-registrar (2026-12-13)

**Alcance.** No corrí ningún backtest ni medí P&L, winrate ni Sharpe de ninguna idea candidata, en ningún período. Lo que corrí son comprobaciones de disponibilidad y de estructura de los datos: fechas, conteos de días y de trades, solapamiento de trades entre perfiles, perfil de volumen por minuto para verificar la hora de los datos y posición abierta máxima. No toqué ningún archivo del repo (`git status` vacío al terminar) ni hice commits.

**Cómo leer las marcas:**
- **[L]** lo leí en el repo, con la ruta.
- **[C]** lo comprobé yo con un comando; el comando y la salida están en la sección 4 de cada idea.
- **[I]** es inferencia mía, no está medida.

## Resumen

| # | Idea | Problema de ESTADO | Costo en investigación | Costo en `NQMaster.cs` | Prior |
|---|---|---|---|---|---|
| 1 | **Tramos entre plazas de Lucid:** tamaños de fondeada, umbrales de retiro y tamaño de eval distintos por plaza, con el mismo perfil y los mismos trades | 4 (meses malos) y M2, la condición que hoy falla | ~1 día; los caminos ya están en caché | Chico: 2-3 propiedades de override en el preset | Medio |
| 2 | **Partir por firma a 1×:** cada firma opera un conjunto de módulos distinto (Lucid Ultra o UltraQ, MFFU UltraQ o el complemento) | 4 y M2; además el pedido de más winrate | 2-3 días; hay que reconstruir los caminos por subconjunto | Casi nulo en código (perfil Custom o `DisableModules`), pero hace falta paridad y confirmar la regla de cobertura | Medio-bajo |
| 3 | **Reloj de Londres para los módulos nocturnos** en las ~16-20 sesiones por año en que EE. UU. y Europa tienen el horario de verano desfasado | 3 (fragilidad horaria) | ~1 día | ~30-50 líneas más una propiedad apagada por defecto | Bajo en magnitud, alto en valor diagnóstico |

---

## Idea 1. Tramos de exposición entre las plazas de Lucid Flex 150K

### 1. Qué es y qué problema ataca

Las 5 plazas de Lucid Flex 150K operan el mismo perfil y los mismos trades, pero no son iguales. Cada plaza tiene una combinación fija y distinta de contratos de fondeada (por ejemplo 2/3/3/3/4, con el mismo total de 15), de umbral de retiro (por ejemplo $4.600 a $8.000) y, en una variante, de tamaño de eval. Así un mismo día malo no quiebra a todas a la vez y no recompran todas juntas al día siguiente.

Ataca el **problema 4 (meses malos)** a través de **M2**, la única condición de D1 que la base falla.
- [L] `docs/ESTADO.md:122`: "falla M2 (12,5 / 22,4 % contiguo; 22 % con −35 %)".
- [L] `docs/experimentos/02_objetivo_baseline.md`, tabla del plan:
  - Contigua, edge completo: 12,5 / 22,4 %.
  - Contigua, −35 %: 30,8 / 27,5 %.
  - Bootstrap, edge cero: 63,4 / 63,1 %.

El mecanismo lo describe el diagnóstico 06.
- [L] `docs/experimentos/06_sincronizacion_plazas.md`: "La eval de 6 contratos dura 6-8 días y quiebra en los días grandes en contra; un día así quiebra a la vez todas las evals de Lucid abiertas, sin importar cuándo empezaron, y todas recompran al día siguiente".
- Resultado de ese diagnóstico: 87-100 % de los pares de plazas se fusionan y las plazas efectivas son 1,0 de 5.
- [I] Con plazas idénticas, el pago del plan es un solo umbral de quiebre multiplicado por 5. Con tramos son 5 umbrales distintos sobre el mismo camino de mercado, lo que se parece más a una escalera de opciones con strikes distintos que a una sola opción. Eso debería suavizar la caja de 60 días aunque los trades sigan siendo los mismos.

### 2. Prueba de que no se probó

**Búsquedas** (Grep sobre `docs/`, `Conocimiento/`, `research/mine/*.md` y `research/mine/*.py`):
- "heterog | tamaños distintos | mixed size | size dispersion | barbell". Solo aparecen la escalera de evals de `lucidpro_week` y texto del exp19.
- "tramo | contratos distintos | umbrales distintos | mezcla de umbrales | ladder" en `docs/experimentos/*.md`, `docs/ESTADO.md` y `Conocimiento/Descartado/*.md`. Solo aparecen escaleras de cuentas (exp14), la escalera de MFFU y tramos de tiempo, nada de tamaños o umbrales mezclados entre plazas.
- [L] Simuladores multiplaza: `multi150*.py`, `multi50.py`, `acct_multi.py`, `seats_sim.py`, `combo_sim.py`, `integ_port.py`, `seats_plan.py`, `diag_sync_seats.py`. Todos usan la misma configuración en todas las plazas de una firma.
- [L] `research/mine/objective.py` define `PLAN = (("L150 6c/3c", 5), ("MFFU 1x8", 3))`, es decir, 5 copias del mismo asiento.

**Lo más cercano, y por qué es distinto:**

| Ya hecho | Ruta | Por qué no es esta idea |
|---|---|---|
| Tamaño de eval 1-6c, igual en todas las plazas | `docs/experimentos/03_tamano_eval_lucid.md` | Valores **uniformes**. Concluye que el trade-off es monótono, pero no mide plazas con tamaños distintos a la vez. |
| Umbral de retiro $4.600-12.000, igual en todas | `docs/experimentos/04_umbral_retiro_lucid.md` | Uniforme. Los 7 umbrales empatan en condiciones, así que mezclarlos no cuesta ingreso a priori [I]. |
| Desincronizar el momento (no recomprar el mismo día) | `docs/experimentos/06_sincronizacion_plazas.md`, punto 2 | Quedó como **"idea no probada"** con beneficio esperado chico, porque solo mueve fees y retiros, no los trades. Los tramos cambian la **función de pago** de cada plaza: cuándo quiebra con el mismo trade. Se incluye como brazo de control. |
| Escalera de 3 evals a tamaños distintos | `research/mine/lucidpro_week.py`, `lucidpro_week.json` | Solo Lucid Pro 50K y solo la carrera de **aprobar** (P de aprobar alguna en 5/10/20 días). No hay fondeadas, ni plan, ni M2. |
| Tamaño según el colchón dentro de la fondeada | `Conocimiento/Descartado/Ronda de mejoras 3-oct (techo del sistema).md` (citado en diag 11) | Regla **dinámica dentro de una plaza**. Esto es heterogeneidad **estática entre plazas**. |
| Partición de módulos entre plazas a 2× | `docs/experimentos/11_particion_plazas.md` | Cambia los trades y le saca diversificación interna a cada plaza. Los tramos conservan todos los módulos en todas las plazas. |
| Escalera de cuentas desde una caja de $1.000 | `docs/experimentos/14_escalera_cuentas.md` | Cuántas plazas abrir según la caja, no cómo diferenciarlas. |

### 3. Regla de decisión pre-registrable

**Motor.** `research/mine/objective.py` (`seat_flow`, `fund_flow`, `contiguous()`, `metrics()`, `verdict_d1`), sin cambios de lógica. Solo cambian dos cosas:
- `SEATS` gana entradas por tramo, con la tupla `pf = (k, colchón, G, X, L)` y la de eval.
- `PLAN` pasa a una lista de 5 asientos Lucid distintos.

[L] `Fund.vec(hc, mix, k, ...)` en `prop_wf.py` ya escala por cualquier `k`. El motor es una máquina de estados diaria con carrera por minuto (`race` sobre LO/CL de 1.440 minutos por día), sin lookahead en el retiro según la revisión del exp04.

**Grilla, fijada antes de mirar.** La plaza s (arranque 5·s días) toma el elemento s de cada vector. Las MFFU no cambian.

| Componente | Base | Vectores candidatos |
|---|---|---|
| Fondeada (contratos) | 3,3,3,3,3 | **F1** = 2,3,3,3,4 · **F2** = 2,2,3,4,4 (los dos suman 15) |
| Umbral de retiro X | 6.000 ×5 | **X1** = 4.600, 5.000, 6.000, 7.000, 8.000 (todos dentro del rango del exp04) |
| Eval (contratos) | 6 ×5 | **E1** = 4,5,6,6,6 |

- Brazos: B0 (base), F1, F2, X1, E1, F1+X1, F2+X1, F1+E1, F2+E1, X1+E1, F1+X1+E1 y F2+X1+E1. Son 11 candidatos.
- Control D: desincronización pura del diag 06. Una plaza Lucid no compra eval el mismo día que otra y espera al primer día sin compra.
- [C] El tope de 4 contratos de fondeada cabe en `MaxOpenContracts = 40`: la posición máxima por contrato base es 9 unidades, así que con k=4 son 36 micros. Con k=5 se pasaría, por eso la grilla no lo incluye.

**Qué se mide:**
- **Métrica primaria:** M2 contiguo del plan (ventanas de 60 días con caja negativa, `contiguous()`), promediando edge completo y −35 %.
- **Restricciones:**
  - (a) Mediana $/mes con −35 % ≥ 95 % de la base, pareada sobre los mismos caminos.
  - (b) p10 $/mes con edge completo ≥ $1.600 (M1).
  - (c) Para los brazos con E1: M4 (P(fondeado ≤ 22 d, ≤ 3 evals)) no peor que la base en más de 5 puntos, y M5 en no más de 1 día. Se mide sobre el asiento promedio.
  - (d) Edge cero: la mediana $/mes, que es negativa, no peor que la base en más de 5 %.

**Períodos (los de `prop_wf`):**
- **T1** = arranques 2020-02..2022-12. Acá se elige.
- **T2** = arranques 2023-01..2026-09. Solo confirma.
- **REAL:** los arranques contiguos de 2024-02 a 2026 se informan aparte como submuestra de T2. Los tramos no cambian ningún trade, así que la paridad por trade con MNQ ya está cubierta por la del set (`--set ultra_d4_mnq`).

**Costos:**
- Los de la campaña: $1,90 por contrato más 1 tick por lado ya incluidos en `acct2027_paths.pkl`, más el tick extra que resta `objective`, en total 2 ticks por lado.
- Estrés: +4 ticks sobre el brazo elegido y sobre la base.
- Fees: los precios del relevamiento del 12-dic (`research/mine/propfirms_2026-12-12.md`: Flex 150K $323 con DLL y $379 sin DLL, MFFU Rapid EOD 50K $275 de lista y $165 con CLUB), iguales en todos los brazos, base incluida.

**Selección en T1.** Entre los brazos que cumplen (a)-(d), el de menor métrica primaria. Si otro queda a ≤ 1,0 punto, gana el que cambia menos perillas.

**Acepta solo si se cumple todo esto:**
1. En T2, M2 contiguo mejora al menos **3,0 puntos** frente a la base, con edge completo **y** con −35 %.
2. M2 bootstrap (1.000 caminos, bloques de 21 días, los mismos para base y candidato) no empeora más de 0,5 puntos con edge completo ni con −35 %, y P(neg60 del candidato < neg60 de la base) ≥ 0,8 en los caminos pareados.
3. Las restricciones (a), (b) y (d) se cumplen también en T2.
4. Con +4 ticks, la mejora de M2 contiguo en T2 sigue siendo ≥ 0.
5. Con la consistencia de eval al **40 %** (lo que Lucid vende por defecto; [L] ESTADO: "con 40 % no está medida"), la mejora tiene el mismo signo y es ≥ 1,5 puntos.
6. **Control de mecanismo:** las plazas efectivas de Lucid (métrica del diag 06) suben de 1,0 a > 1,3 en T2. Si no suben, la mejora no viene del mecanismo propuesto y no se adopta.
7. **Control de sincronización:** si el brazo D consigue ≥ 80 % de la mejora del elegido, se prefiere D porque es más simple. Si D tampoco cumple 1-6, ninguno entra.
8. **Permutación:** con los vectores en orden inverso de plaza, el signo de la mejora se mantiene.

**Tres casos.** Se informa M1, M2, M4 y M5 con edge completo, −35 % y edge cero (`P.HC = (0, 0.35, 1.0)`). Referencia publicada de la base [L], plan bootstrap T1 / T2:

| Edge | Mediana $/mes | p10 | M2 |
|---|---|---|---|
| Completo | 16.173 / 14.689 | 9.243 / 7.041 | 4,5 / 8,5 % |
| −35 % | 8.824 / 8.418 | — | 22,3 / 22,6 % |
| Cero | −789 / −566 | — | 63,4 / 63,1 % |

No hay cifra nueva del candidato: no se corrió.

### 4. Datos necesarios y comprobación

Caminos de campaña en caché [C]:
```
$ ls -la research/tmp/scratch
acct2027_paths.pkl   226608652  Dec 12 19:31
prop_wf_mix.pkl      113271571  Dec 12 19:31
$ python3 (pickle.load de los dos)
acct2027_paths: dias 1638 20200226 .. 20261008 | claves (cap): [0, 150, 300]   (cada una: matrices (1638, 1440) por minuto)
prop_wf_mix: dias 1638 | mezclas: [(0, 4), (0, 8), (300, 4)] | forma LO: (1638, 1440)
```
`prop_wf.build_mix()` carga `prop_wf_mix.pkl` si existe, así que no hay que reconstruir nada.

Posición abierta máxima, estructural y sin resultados [C], sobre `six_ultra6_trades.pkl` sin CA04V/GD03/ENG26/LATEFH, con MOM1030/CPI09 ×4 y sin `conflict_filter` (cota superior):
```
max unidades abiertas por contrato base: 9 | p99: 7.0 | dias con >=10: 0 de 1477
  k=2: max micros 18 · k=3: 27 · k=4: 36, dias que superan 40: 0
```

Reglas vigentes [L], en `research/mine/propfirms_2026-12-12.md:78`: "Flex 150K | $323 / $379 | 9,000 | 4,500, locks 150,100 | ... | 40% (50%) | 3 (2) | 100 micros; funded 40→100 | 5 days ≥ $250; 50% up to $3,000".
- [I] `objective.py` usa `mind=1` y `cons=0.5`. Hay que pasar a 3 días mínimos y correr también con 40 %, igual en todos los brazos.

### 5. Riesgo de lookahead y de sobreajuste

- **Lookahead:** ninguno nuevo. Cada plaza tiene parámetros fijos desde el día 0 y el motor ya es una máquina de estados día por día con carrera por minuto. No hay que tocar `race` ni `fund_flow`. Si se implementa D, la regla "no comprar el mismo día que otra plaza" usa solo compras ya hechas antes de ese día.
- **Sobreajuste:**
  - Son 11 candidatos en T1 (12 con D).
  - T2 nunca se usa para elegir.
  - El umbral de 3 puntos es grande frente al ruido entre semillas que muestran los exp03/04 (decenas de dólares en la mediana) [I].
  - El control de mecanismo (plazas efectivas) y la permutación inversa cortan las mejoras que vienen de la suerte del orden.
  - Riesgo propio de la métrica: M2 contiguo tiene pocas ventanas independientes, sobre todo en T1 (2020-22). Por eso la regla exige además bootstrap pareado con P ≥ 0,8.
- **Trampa conocida:** bajar la exposición total baja M2 por construcción. Por eso F1 y F2 mantienen 15 contratos y X1 tiene una media de $6.120, cerca de la base. E1 baja la exposición de eval y la restricción (c) la vigila.

### 6. Costo

- **Investigación:** ~1 día.
  - Un script nuevo `research/mine/exp22_tramos.py` que importa `objective.py` sin tocarlo, arma los `SEATS` y el `PLAN` heterogéneo y repite `contiguous()` y el bootstrap pareado.
  - El cómputo de una celda del plan ya es de minutos (12 s el diag 11; el exp03 corrió 6 brazos) [L].
- **`NQMaster.cs`, si entra:**
  - [L] El preset `Lucid150K` fuerza `Contracts = 3` y `FundedPayoutAt = 6000` en la fondeada (`NQMaster.cs:342`) y `Contracts = 6` en la eval (`:341`).
  - Hacen falta 2-3 propiedades de override por cuenta, por ejemplo `SeatFundedContracts` y `SeatPayoutAt` con 0 = preset, y `SeatEvalContracts`. Son ~15-25 líneas en el bloque del preset, más su reflejo en la telemetría si el panel lo muestra (`tests/test_panel.py`, clase `Contract`).
  - Runbook: una tabla con la asignación de tramos por cuenta.
  - Cumple "Misma firma = mismo perfil" (`RUNBOOK_OPERACION.md:55`): mismos módulos y misma dirección, solo cambia el tamaño, así que no aparecen posiciones opuestas [I].

---

## Idea 2. Partir por firma a 1×: un conjunto de módulos distinto para Lucid y para MFFU

### 1. Qué es y qué problema ataca

En lugar de que las 8 cuentas operen Ultra, Lucid y MFFU operan conjuntos de módulos distintos, cada una a su tamaño actual (1×). Ataca el **problema 4 y M2**: es la única forma de diversificación real que el diag 06 deja abierta.
- [L] Diag 06, punto 3: "Diversificar de verdad exige que las cuentas operen cosas distintas (otros perfiles o módulos por cuenta)".
- Toca también el pedido de **más winrate**: los perfiles alternativos se definieron por winrate (UltraQ "más winrate y menos ingreso", [L] `docs/ESTADO.md:17`).

**Hallazgo estructural que cambia cómo plantearla** [C]: todos los perfiles alternativos son **subconjuntos de Ultra**, sin ningún módulo propio.
- UltraQ coincide en un 98 % de sus trades con ultra_d4.
- WR70Plus coincide en un 86 % (REAL de `robust_trades`) o un 98 % (`final3y`).
- Core6/Durable coincide en un 99 %; Estable en un 96 %.

Por eso "Lucid Ultra y MFFU WR70Plus" diversifica poco: MFFU operaría una parte del P&L de Lucid. [I] Con una correlación media entre módulos de 0,034 ([L] diag 11), corr(Ultra, S) ≈ √(Var S / Var Ultra). Para UltraQ (~77 % de los trades) da ≈ 0,88. Para el complemento C (~23 %) da ≈ 0,5. Entre UltraQ y C, que son disjuntos, da ≈ 0. Solo la partición disjunta decorrelaciona de verdad.

### 2. Prueba de que no se probó

**Búsquedas:**
- Grep de "perfiles distintos | perfil distinto | por firma | partir por firma" sobre `docs/`, `Conocimiento/` y `research/mine/*.md`.
- [L] `docs/experimentos/11_particion_plazas.md:93-97`, en "Sin probar": "Partir por firma (Lucid = un grupo, MFFU = el otro)" y "Perfiles distintos por plaza a 1×, por ejemplo algunas plazas en WR70Plus o Durable". Y luego: "Ninguna de las dos se puede leer bien sin el motor de campaña".
- [L] `docs/ESTADO.md:184`: "Quedan sin probar partir por firma y usar perfiles distintos por plaza a 1×".
- [L] `Conocimiento/Descartado/Campaña y cuenta, programa 5A-5F (27-oct a 4-nov).md:33`: la misma lista de "sin probar".
- Ningún experimento posterior (12-21) lo toca. Revisé los títulos en `docs/experimentos/` y los veredictos resumidos en ESTADO.

**Lo más cercano:** el diag 11 (`docs/experimentos/11_particion_plazas.md`, `research/mine/diag_partition.py`).
- **Diferencias:**
  1. Fue a **2×** para conservar la exposición, lo que multiplica los quiebres ×1,5-6. Acá es a **1×**.
  2. Partía plazas al azar dentro del plan; acá se parte **por firma**, lo que respeta "misma firma = mismo perfil".
  3. Usó un proxy de caída máxima, sin evals, retiros, fees ni M2 ([L] "No se midió M2"). Acá se usa el motor de campaña con D1.
- [L] El diag 11 también advierte en contra: "a igual exposición, una plaza con menos módulos quiebra más". A 1× la exposición no es igual (baja la volatilidad de la plaza), que es justamente lo que no se midió.

### 3. Regla de decisión pre-registrable

**Conjuntos, definidos como filtros de módulos sobre el set de campaña** `nt_compare.research_set('ultra_d4')`, con `conflict_filter` re-aplicado dentro de cada subconjunto. Así todo sale del mismo motor y de los mismos datos.
- **U** = Ultra (los 23 módulos de ultra_d4).
- **Q** = los 16 módulos de UltraQ: CPI09, CRT11, LATE15, LF0430, LF06, MOM1030, MOM11, MOM13, MSEQ, MSEQS, NF05, ORB60, ORB90, REV06, VOLB, VW13.
- **C** = U menos Q: CAM3, ICT, LON, ON07, ORFAIL, RV11, SO04. [C] Son 1.821 de 7.785 trades, un 23 %, sin `conflict_filter`.

**Brazos (fijados antes de mirar):**

| Brazo | Lucid | MFFU |
|---|---|---|
| A0 (base) | U | U |
| A1 | U | Q (el "perfil distinto" literal, cambio mínimo) |
| A2 | Q | C (partición por firma, disjunta) |
| A3 | U | C |

- Tamaños: los actuales (Lucid eval 6c y fondeada 3c; MFFU 1c).
- El ×8 de la eval de MFFU se aplica a MOM1030/CPI09 solo si están en su conjunto. En A2 y A3 no están, y no se re-dimensiona para compensar (sería re-optimizar).

**Métrica, restricciones, períodos, costos, selección y aceptación:** las mismas de la idea 1 (M2 contiguo; restricciones (a), (b), (d); T1 elige; T2 confirma con ≥ 3,0 puntos con edge completo y con −35 %; bootstrap pareado P ≥ 0,8; +4 ticks; 40 %), más tres condiciones:
- **(e) Paridad:** el conjunto elegido para cada firma pasa `parity_check.py` contra el Strategy Analyzer, con los umbrales del runbook (G1 ≥ 95 %, todos los módulos ≥ 90 %). Para C se configura con el perfil Custom o con `DisableModules`.
- **(f) Cobertura entre firmas:** confirmación escrita de Lucid y de MFFU de que una posición opuesta en otra firma no viola sus reglas. [I] Pasa porque con subconjuntos distintos el `conflict_filter` puede dejar un trade en una firma que en la otra quedó filtrado.
- **(g) Control de mecanismo:** la correlación mensual de caja entre el bloque Lucid y el bloque MFFU baja al menos 0,2 frente a A0 en T2.

**Tres casos:** edge completo, −35 % y edge cero, como en la idea 1. La base de referencia es la misma tabla del exp02.

### 4. Datos necesarios y comprobación

Conjuntos de trades por perfil [C]:
```
ultraq_trades.pkl  UltraQ: 6660 trades, 1755 dias, 2010-07-16..2026-10-08
robust_trades.pkl  Ultra / WR70Plus / Core6 x IS (2020-02..2023-12) / C24 (2024-01..2026-09) / REAL (2024-02..2026-09)
final3y_trades.pkl Ultra, UltraLean, WR70Plus, Estable: 2024-02-01..2026-09-25
six_ultra6_trades.pkl Ultra6: 8694 trades, 1479 dias, 2020-10-15..2026-10-08
```

Solapamiento estructural (fecha, módulo, hora de entrada y dirección; sin resultados) [C]:
```
UltraQ 5675 trades, ultra_d4 7734 (2020-10-15..2026-09-25): iguales 5577 = 98% de UltraQ, 72% de ultra_d4
robust_trades REAL: WR70Plus 86% dentro de Ultra; Core6 99%; modulos fuera de Ultra: []
final3y: WR70Plus 98%, UltraLean 104% (>100 % por filas repetidas en el cruce), Estable 96%; modulos fuera de Ultra: []
```

Caminos [C]: `acct2027_paths.pkl` guarda solo el **agregado** por cap (`(a, b, ca, cb)` en matrices (1638, 1440)), no por módulo. Para cada conjunto hay que reconstruirlos con `research/mine/acct_2027.py: build()` y un filtro de módulos, en otra carpeta de caché para no pisar la actual (`NQ_SCRATCH`).

### 5. Riesgo de lookahead y de sobreajuste

- **Lookahead:**
  - Los conjuntos son fijos y salen de la definición de UltraQ, que ya existe en `NQMaster.cs` y no se elige con estos datos.
  - Riesgo real: la definición de UltraQ se hizo mirando calidad por módulo hasta 2026-10, así que Q y C no son "fuera de muestra" puros. Esto queda declarado. La condición (g) y la confirmación en T2 lo acotan, pero no lo eliminan.
- **Sobreajuste:** son 3 brazos, ninguno armado por correlación en T1. El diag 11 eligió su partición "favorable" por mínima correlación en T1, y eso no se repite acá.
- **Motor:** la misma máquina de estados de la idea 1. El `conflict_filter` por subconjunto se aplica trade por trade en orden de entrada (`wrq_port.conflict_filter`), sin mirar el futuro.

### 6. Costo

- **Investigación:** 2-3 días.
  - Reconstruir los caminos para Q y C: el builder existe, pero tarda y ocupa ~230 MB por conjunto.
  - Agregar asientos con mezcla propia a `objective.py` mediante un script nuevo.
  - Correr los 4 brazos con los 3 casos.
- **`NQMaster.cs`, si entra:**
  - Casi nada de código: el enum `NQMasterProfile` ya tiene UltraQ y Custom (`NQMaster.cs:65`), y `DisableModules` existe (`:3363`).
  - Lo caro está afuera: paridad del conjunto elegido (una corrida del Analyzer y `parity_check.py`), la confirmación escrita sobre cobertura entre firmas y el runbook (la regla "Misma firma = mismo perfil" sigue valiendo; se agrega "perfil por firma").

---

## Idea 3. Reloj de Londres para los módulos nocturnos en las semanas de desfase de horario de verano

### 1. Qué es y qué problema ataca

En las sesiones en que EE. UU. ya cambió de hora y Europa todavía no, Londres está a ET+4 en lugar de ET+5:
- En marzo, del 2.º domingo al último domingo (2-3 semanas).
- A fin de octubre o principio de noviembre, del último domingo de octubre al 1.er domingo de noviembre (1 semana).

La apertura europea cae entonces a las **04:00 ET** en lugar de las 03:00. En esas sesiones:
- SO04 (04:01) entra justo en el minuto de apertura de Londres.
- LF0430 (04:30, ancla 04:00) se desvanece contra la primera media hora de Londres.
- El rango de LON (00:00-03:00) termina una hora antes de la apertura.

La idea: en esas sesiones, correr entrada, anclas y ventanas de los nocturnos 60 minutos más tarde ("reloj de Londres"), sin mover las salidas ancladas a EE. UU.

Ataca el **problema 3 (fragilidad horaria)**.
- [L] `docs/ESTADO.md:55`: correr 15 minutos un módulo de reloj baja el Sharpe del portafolio entre 0,3 y 0,7.
- Si los nocturnos están anclados a Europa, en estas semanas operan corridos 60 minutos respecto de su ancla real [I].
- Además es un **experimento natural** que dice a qué reloj está atado cada módulo. Sirve de cobertura si cambia la política horaria: [I] si EE. UU. adoptara horario de verano permanente (hay propuestas, no es ley que yo sepa), el desfase pasaría a durar todo el invierno.

### 2. Prueba de que no se probó

**Búsquedas:**
- Grep de "europe/london | BST | EU DST | verano europeo | london time | mismatch" sobre `docs/`, `Conocimiento/` y `research/`. Sin resultados relevantes.
- Grep de "desfase horario | horario de verano europeo | DST europe | european dst | london dst | mismatch week | semanas de desfase | cambio de hora" sobre `*.md`, `*.py` y `*.cs`. Solo aparecen el control de reloj tras el DST de EE. UU. (runbook, ESTADO 3, revisión `parches_reloj_riesgo`) y el panel.
- Grep de "TimeZoneInfo | GMT Standard | London | W. Europe | IsDaylightSavingTime" en `NQMaster.cs`. Solo `etZone` ("Eastern Standard Time"), `ToEt()` y la salida de LON a las 09:30. No hay zona de Londres.
- Grep de "dst | europe | tz | zone | bst | gmt" en `research/london.py`. Sin resultados: el módulo LON se minó con ventanas ET fijas ([L] historia 2026-09-28: "range 00:00-03:00, break by 06:00 ... limit at first FVG until 08:00").

**Lo más cercano:**
- [L] `research/mine/audit_code_2026-10-12.md:391`: "The Europe/US DST-mismatch weeks do not matter, because modules and research both use ET clock times". Es una afirmación de **paridad** (NT e investigación usan la misma hora, así que no hay desfase entre ellos), **no** una prueba de edge. Nadie midió si el reloj de Londres opera mejor.
- [L] `Conocimiento/Descartado/Franklin sesgo NY vs Londres y VWAP (23-oct).md` y `research/mine/families14.py`: sesgo de apertura NY contra el rango de Londres, con ventanas **ET fijas** (0200-0500, 0300-0800, 0200-0830). Es otra regla (entrada a las 09:30) y tampoco contempla el desfase.
- [L] `research/mine/perturb_report.md`: sensibilidad a correr el reloj ±15 minutos **todos los días**. Acá el corrimiento es condicional al calendario europeo, con una hipótesis previa y un placebo.

### 3. Regla de decisión pre-registrable

**Calendario de desfase**, determinista y conocido de antemano. Una sesión es de desfase si la fecha calendario de sus barras nocturnas (la fecha de trade, porque la sesión arranca a las 18:00 del día anterior) cae en [2.º domingo de marzo, último domingo de marzo) o en [último domingo de octubre, 1.er domingo de noviembre), desde 2007.

**Familia y brazos (fijados antes de mirar):**
- **Familia:** LON, SO04, LF0430, NF05, LF06, REV06.
- **ON07 queda afuera:** corrida a las 08:00 con hold de 60 minutos, su ventana contendría el dato de las 08:30.
- **Brazo L, reloj de Londres:**
  - En sesiones de desfase, entrada, anclas (`Anchor`) y ventanas +60 min. Para LON: rango 01:00-04:00, quiebre hasta las 07:00, FVG hasta las 09:00.
  - La **hora de salida queda fija en ET** (LON 09:30; las salidas por `MaxHold` se clavan a la hora ET de la base; así el hold se acorta 60 min).
  - Fuera del desfase, igual que la base.
- **Brazo P, placebo:** el mismo +60 aplicado en las sesiones **sin** desfase.
- **Base:** reloj ET como hoy.

**Qué se mide:**
- $ por contrato de la familia agregada, por trade afectado, pareado por día. Se decide sobre la familia, nunca módulo por módulo.
- **Diferencia en diferencias:** DiD = (L − base en sesiones de desfase) − (P − base en sesiones sin desfase).
- La hipótesis europea predice DiD > 0. Si el +60 también "mejora" los días normales, el efecto es la hora y no Londres: eso es re-optimizar el reloj y no se adopta.

**Períodos y costos:**
- **IS** `nq_1m.npz` 2020-23 (CFD). Con un solo candidato no hay nada que elegir; IS fija el sí o no.
- **C24** `nq_1m.npz` 2024-26 y **REAL** `mnq_fut.npz` 2024-26: confirman.
- **Régimen** `nqdb.npz` 2010-19 (NQ real, costo normalizado 0,345 % del ATR): ventana independiente.
- Costos: $1,90 más 1 tick por lado; estrés +4 ticks.

**Acepta solo si:**
1. DiD > 0 en las tres ventanas independientes: IS, REAL y `nqdb` 2010-19.
2. L − base ≥ 0 en sesiones de desfase en C24.
3. Con +4 ticks, la suma de DiD de las tres ventanas sigue > 0.
4. El portafolio completo con `conflict_filter` no baja de Sharpe ni en IS ni en REAL, y la caída máxima y el peor mes no empeoran más de 5 %.
5. Si entra y se pasa a cuentas, el efecto se informa con los tres casos (edge completo, −35 % y cero) en `objective.py`.

[I] Con ~20 trades afectados por año, la prueba tiene poca potencia. La regla es de consistencia de signo con placebo, y el resultado más probable es "sin diferencia detectable". Eso igual sirve: dice que los nocturnos están anclados a ET y cierra la duda del problema 3 para estas semanas.

### 4. Datos necesarios y comprobación

Fechas de cambio [C]:
```
2020 EEUU 2020-03-08 2020-11-01 | UE 2020-03-29 2020-10-25
2024 EEUU 2024-03-10 2024-11-03 | UE 2024-03-31 2024-10-27
2026 EEUU 2026-03-08 2026-11-01 | UE 2026-03-29 2026-10-25
```
`nq_1m.npz`: `date` 20200102 con `om` 1080 en la primera barra, es decir, la sesión arranca a las 18:00 ET del día anterior y `om` es el minuto ET del día.

Sesiones de desfase y barras nocturnas (00:00-07:59 ET) [C]:
```
nq_1m.npz  IS 2020-23: 1033 dias, desfase 65 (6,3 %); barras 00-08 mediana 480 vs 480; dias desfase con <400 barras: 5
nq_1m.npz  C24:        707 dias, desfase 54 (7,6 %); mediana 480 vs 480; <400: 0
mnq_fut.npz REAL:      707 dias, desfase 54 (7,6 %); mediana 480 vs 480; <400: 0
nqdb.npz 2010-19:      2457 dias, desfase 158 (6,4 %); mediana 451 vs 458; <400: 14
nqdb.npz 2020-26:      1752 dias, desfase 119 (6,8 %); <400: 4
nqhd_long.npz 2015-19: 1287 dias, desfase 84 (6,5 %); <400: 2
```

Verificación de que los datos están en ET con el DST de EE. UU. y de que la apertura europea se corre a las 04:00 ET en esas semanas [C]. Es un salto de volumen (5 minutos después / 10 minutos antes), una propiedad del dato y no P&L:
```
mnq_fut 2024-26 | 03:00 ET: desfase 2.02 resto 2.31 | 04:00 ET: desfase 2.59 resto 1.88 | 09:30 ET: desfase 5.51 resto 6.24
nqdb 2010-26    | 03:00 ET: desfase 2.04 resto 2.66 | 04:00 ET: desfase 2.46 resto 1.48 | 09:30 ET: desfase 6.54 resto 7.42
nq_1m 2020-23   | 03:00 ET: desfase 1.49 resto 2.16 | 04:00 ET: desfase 1.92 resto 1.15 | 09:30 ET: desfase 2.18 resto 2.31
```
Lectura: el salto de las 09:30 está en los dos grupos, así que el reloj ET de los datos es correcto. En semanas de desfase el salto se mueve hacia las 04:00, que es la apertura de Londres y Xetra. A las 03:00 queda algo, que [I] sería Eurex 08:00 CET.

Tamaño de muestra, solo conteo de trades [C]. `tin` son minutos desde las 18:00 ET.
```
ultra_d4, 6,0 años: ON07 613 (34 en desfase) · REV06 458 (27) · LON 441 (34) · NF05 228 (6) · LF0430 183 (15) · LF06 161 (13) · SO04 128 (6)
total nocturnos 2212, en desfase 135 (~22 por año; sin ON07, 101)
Ultra robust_trades: IS LON 330/20, ON07 411/21, REV06 285/20 · C24 230/22, 284/14, 206/12 · REAL 194/21, 241/14, 185/14
```
[I] Los nocturnos son ~28 % de los trades y las sesiones de desfase ~6 % de esos, así que el techo de impacto en el P&L total es del orden de 1-2 %.

### 5. Riesgo de lookahead y de sobreajuste

- **Lookahead:**
  - El calendario se conoce con años de anticipación; no hay lookahead.
  - En investigación, L se arma corriendo cada módulo a su hora base y a +60 todos los días y eligiendo por día según el calendario. Es válido porque los módulos de reloj operan una vez por día y su estado entre días (SMA20 y ATR, ambos del RTH) no depende de la hora nocturna.
  - LON hay que simularlo barra por barra con las ventanas corridas (máquina de estados de `LondonStep`), no por selección.
  - El `conflict_filter` se vuelve a aplicar sobre el set combinado.
- **Sobreajuste:**
  - Un solo candidato con hipótesis previa.
  - La decisión es sobre la familia.
  - El placebo P aísla "Londres" de "otra hora".
  - Tres ventanas independientes.
  - No se agrega el brazo "saltear las sesiones de desfase" a la decisión, para no abrir caminos de bifurcación con muestras de ~20 trades por año. Se puede informar.
- **Paridad:** NT tiene que usar la misma regla. Hay dos formas: la regla fija de la UE (último domingo de marzo y de octubre a las 01:00 UTC; el cambio cae antes de la sesión del domingo 18:00 ET) o `TimeZoneInfo` "GMT Standard Time" de Windows, verificada contra la regla para 2010-2035 como se hizo con la de EE. UU. ([L] ESTADO 3).

### 6. Costo

- **Investigación:** ~1 día. [L] Los generadores ya son paramétricos: `research/mine/families.py` (`gen_clock` con `T`, `anchor`, `hold`, y `win_range`). Hay que agregar la variante de LON con ventanas corridas.
- **`NQMaster.cs`, si entra:** ~30-50 líneas.
  - Una función `EuMismatch(DateTime tradeDay)`.
  - Un +60 condicional en `Time` y `Anchor` de los módulos de la familia y en los umbrales 180/360/480 de `LondonStep` (`NQMaster.cs:1448-1470`).
  - Las salidas quedan en ET.
  - Una propiedad `NightLondonClock` apagada por defecto.
  - Después: `check.sh`, `run_tests.sh`, F5 y paridad sobre una semana de desfase (marzo de 2025 o 2026) con `parity_check.py --set ultra_d4_mnq`.

---

## Ideas consideradas y descartadas porque ya se probaron

| Idea | Dónde está probada |
|---|---|
| Salidas por módulo y de portafolio: trailing, break-even, salida por tiempo | `research/mine/wrq_exits.py`, `research/mine/wrq_pexits.py` |
| Runner y salida escalonada | `research/mine/runner.py`; `Conocimiento/Descartado/Ronda de mejoras 3-oct (techo del sistema).md` |
| Tope de riesgo, heat cap, stops diarios, semanales y mensuales, corte de sesión | `research/mine/ddlab.py`, `research/mine/ddlab_report.md` (0/40); `Conocimiento/Descartado/Bucle mejorar todo (19-oct noche).md` |
| Suavizar los relojes (promediar centros de meseta) | `research/mine/perturb_report.md` |
| Variantes del filtro de tendencia (SMA/EMA/momentum, acuerdo SMA20 y SMA50) | `research/mine/foundations_report.md` |
| Router de contexto con ML | `docs/experimentos/13_router_contexto.md`; `Conocimiento/Descartado/Router de contexto y escalera de cuentas (12-dic).md` |
| Contratos según la volatilidad | `docs/experimentos/09_contratos_por_volatilidad.md` |
| Pesos por módulo, risk parity, apagar módulos | `Conocimiento/Descartado/Auditoria 16-oct (risk parity, apagar modulos, sniper).md` |
| Partición de módulos entre plazas a 2× | `docs/experimentos/11_particion_plazas.md` |
| Topes de concurrencia y acuerdo entre módulos | `research/mine/concur_eval.py`, `research/mine/wrq_agree.py` |
| Estado de trades previos y del día | `research/mine/seqstate.py`, `research/mine/daystate.py` |
| Kill-switch por curva de equity; calendario (OPEX, fin de mes, lunes y viernes); VIX | `Conocimiento/Descartado/Filtros y optimizaciones rechazadas.md` |
| Reglas de pausa; monitor de borde | `docs/experimentos/07_reglas_pausa.md`, `docs/experimentos/08_monitor_borde.md` |
| Tamaño de eval, umbral de retiro, presupuesto por plaza, escalonar arranques | `docs/experimentos/03_tamano_eval_lucid.md`, `04_umbral_retiro_lucid.md`, `05_presupuesto_plaza.md`, `06_sincronizacion_plazas.md` |
| Eval según la caja; escalera de cuentas | `docs/experimentos/16_eval_segun_caja.md`, `docs/experimentos/14_escalera_cuentas.md` |
| Escalera de MFFU con y sin stop de $1.500 | `research/mine/integ_ladder.json` (citado en `docs/experimentos/11_particion_plazas.md:87`) |
| Tamaño según el colchón en la fondeada | `Conocimiento/Descartado/Ronda de mejoras 3-oct (techo del sistema).md` |
| Order flow y perfil de volumen | `Conocimiento/Descartado/Order flow y perfil de volumen.md` |
| RR negativo y winrate alto | `Conocimiento/Descartado/RR negativo (19-oct).md`, `Conocimiento/Descartado/Lote 9 WR alto RR negativo (19-oct).md` |
| Re-entradas | `Conocimiento/Descartado/Lote 8 y re-entradas (17-oct).md` |
| Promediar entradas | `research/mine/avg_entry_report.md` |
| Todo el tamaño en trades de 80 % de winrate | `Conocimiento/Descartado/All-in en trades de 80% WR (16-oct).md` |
| Otros mercados; oro por horario | `Conocimiento/Descartado/Otros mercados (euro, plata, S&P).md`, `Conocimiento/Descartado/Oro por horario.md` |
| NFP; fades de noticias que no son CPI | `docs/experimentos/17_nfp.md`; `research/mine/news_fade_report.md` |
| Sesgo NY contra Londres | `Conocimiento/Descartado/Franklin sesgo NY vs Londres y VWAP (23-oct).md` |

**Consideradas, no probadas, pero descartadas por bajo valor o por falta de datos [I]:**
- **FOMC de medio día** (operar la mañana y aplanar a las 13:55): son ~8 días por año; el salto de día completo se decidió en la v8 (historia, 2026-09-28).
- **BTC del fin de semana para la apertura del domingo:** sin datos. [L] `research/mine/btc_report.md`: `btc_1m.npz` no tiene sábados ni domingos.
- **Subastas del Tesoro contra VW13:** no se pudieron construir las fechas. [L] `research/mine/news_fade_report.md`: falló la API.
- **Re-entrada de MFFU después del apagón de noticias:** chica.
- **Consistencia de la Lucid 150K al 40 %:** es un hueco de medición, no una idea de edge. Queda dentro de la regla de la idea 1.
- **Estacionalidad por mes del año:** prior débil, con 6 observaciones por mes.
