# Plan 2026-12-12 — Experimento 19: cuenta propia de $1.000 contra la plaza prop

Escrito antes de calcular ningún resultado de cuenta propia. Informe en `docs/experimentos/19_capital_propio.md`;
código `research/mine/exp19_own_capital.py`; salida `research/mine/exp19_own_capital.json`.

## Motivo

El experimento 12 eligió, para una caja de $1.000, una plaza Lucid Flex 25K (eval y fondeada a 1 contrato, retiro a
$1.000). Nadie midió la alternativa obvia: poner esos $1.000 en una cuenta de futuros propia y operar el mismo set con
1 MNQ por entrada. La pregunta es si eso es mejor, peor o complementario a la plaza prop, sobre los mismos caminos.

## Antes de proponer (lo que ya había en el repo)

- `docs/historia/ifvg-sniper-nt8-project.md` (22/23-oct): el capital propio se consideró como opción con **$15-20k por
  contrato base** (drawdown máximo a un año, p99: $6,1k con edge completo, $8,7k con −35 %, $20k con edge cero) y se
  recomendó sin medir un híbrido "las prop fondean una cuenta propia". No hay ningún experimento con $1.000.
- `Conocimiento/Descartado/`: nada sobre cuenta propia.

## Lo que ya vi (no cuenta como elección)

- Los resultados publicados de los experimentos 12, 14, 15 y 16, T2 incluido.
- La estructura de los datos, sin ningún P&L de la mezcla plana ni resultado de cuenta: la lista `research_set("ultra_d4")`
  trae solo el resultado cerrado de cada trade y empieza en 2020-10; los caminos de campaña empiezan en 2020-02. La lista
  de campaña se puede reconstruir con los pasos de `acct_2027.build()` (8.289 trades, con barra de entrada, barra de
  salida y precio de entrada) y reproduce las mezclas en caché `(0, 4)` y `(0, 8)` con diferencia máxima 4,5e-13.
- Contratos abiertos a la vez en esa lista, 1.638 días: con 1 MNQ por entrada el máximo es **7** (4 días; 6 o más en
  24 días; el percentil 99 de los minutos con posición es 4). Con `Contracts = 1` tal como está codificado (MOM1030 y
  CPI09 ×4, confluencias ×2) el máximo es **11**. Hay posición abierta solo entre las 03:02 y las 15:55 ET; ningún
  trade cruza de sesión.
- Cifras públicas de un bróker minorista con NinjaTrader (sección "Supuestos del bróker").
- Mi expectativa, sin cálculo: la cuenta propia cobra antes y quiebra más seguido que la plaza prop.

## Caminos y casos

Los del experimento 12, sin cambios: días de campaña de `prop_wf` (NQ real 2020-02 a 2026-10), 1.000 caminos de 252
días hábiles en bloques de 21, semilla 20261212 por período y edge, T1 = arranques 2020-22 (elige), T2 = arranques
2023-26 (confirma). Edges de `prop_wf.HC`: completo, −35 % y cero; el recorte es el de `prop_wf.haircut` aplicado a la
media diaria de **cada mezcla** en su período. Las dos rutas corren sobre la misma secuencia de días.

## Cuenta propia: definiciones

**Tamaño.** 1 MNQ en cada entrada de cada módulo (todos los pesos en 1: sin el ×4 de MOM1030 y CPI09 y sin los ×2 de
confluencia y contexto; es lo que el código llama `noBoost`). Los caminos por minuto se arman con
`robust2_life.full_paths` sobre la lista de campaña reconstruida. Control obligatorio: con los pesos de campaña tiene que
reproducir las mezclas en caché (diferencia máxima < 1e-6).

**Riesgo intradía.** Los caminos tienen, por minuto, el resultado realizado del día más las posiciones abiertas
valuadas en el extremo adverso de la barra de 1 minuto (mínimo para las compras, máximo para las ventas) y al cierre de
la barra. La excursión adversa está modelada barra por barra, no solo el P&L cerrado. No hay nada dentro del minuto
más allá del mínimo y el máximo de la barra; todas las posiciones se valúan en su peor precio del mismo minuto
(cota conservadora).

**Costos por trade.** Los de los caminos de campaña, iguales para las dos rutas: $1,90 de comisión ida y vuelta por
contrato + 1 tick por lado (convención del repo) + el tick extra por lado que la campaña ya resta. Es la lectura
principal. Dato de hoy (fuente de terceros): el costo todo incluido de un MNQ en el bróker consultado es $0,94 por
lado en el plan gratuito ($1,88 ida y vuelta) y $0,84 en el plan mensual pago. La comisión real de un micro no es más
baja que la del repo salvo pagando un plan, que con $1.000 no se paga. Lectura B, informativa: sin el tick extra, para
las dos rutas. El recorte de edge y el tick extra del día se cargan desde el primer minuto del día, como en
`prop_wf.race`.

**Costos fijos de la cuenta propia.** Datos de mercado CME nivel 1 para no profesionales: $4 por mes una bolsa, $12
el paquete; la página dice que es gratis con la cuenta fondeada. Plataforma: $0 en el plan gratuito. Lectura
principal: **$12 por mes**, cobrados de la cuenta el día que se abre y cada 21 días hábiles. Sensibilidad: $0 y $50
por mes (un documento de CME lista un feed de datos para no profesionales a $50 por mes desde marzo de 2027; no sé si
alcanza a esta cuenta ni cómo lo trasladaría el bróker). Retiros: $0 en la lectura principal (el experimento 12
tampoco cobra las transferencias de la prop); sensibilidad con $30 por retiro (transferencia internacional publicada)
y $40 de costo del depósito (supuesto). Fuera de las dos rutas: VPS, PC, impuestos, cambio de moneda.

**Margen.** Margen intradía por MNQ: **$100** en la lectura principal (tabla del bróker al 2026-08-31: intradía
$100, mantenimiento $4.224,83, inicial $4.647,32; otro bróker minorista publica $100). Segunda lectura: **$50** (lo
que el mismo bróker publicita para micros). El margen intradía rige desde la apertura hasta 15 minutos antes del
cierre de sesión (16:45 ET); el set está plano a las 15:55, así que nunca necesita el margen de mantenimiento.

**Ruina de la cuenta (parada por margen).** En cada minuto con contratos abiertos (cada contrato cuenta desde su
barra de entrada hasta su barra de salida inclusive):

    patrimonio en el peor punto del minuto  <  margen × contratos abiertos en ese minuto + $50

→ la cuenta se detiene en ese minuto. Los $50 son el mínimo que se le exige a la cuenta por encima del margen (el
cargo publicado por llamada de margen). Cubre las dos formas de quedar fuera: el bróker liquida porque la pérdida
abierta se comió el margen, o rechaza la entrada que toca porque no hay margen libre. Al detenerse: se cierra todo al
peor precio de ese minuto, se cobra $25 de liquidación (cargo publicado por la primera infracción) y lo que queda va
al bolsillo; puede quedar negativo (deuda con el bróker) y no se recorta a cero. Mientras la cuenta no se detiene,
opera el set completo sin saltear ningún trade: por eso los caminos siguen siendo válidos.

Lectura estricta (sensibilidad): el umbral es fijo, margen × 7 + $50 (margen para el máximo de contratos que el set
puede tener abiertos a la vez), chequeado en cada minuto con posición. Con $100 son $750; con $50, $400.

**Retiro y lo que queda en la cuenta.** Al cierre de cada día (cuenta plana), mientras el patrimonio sea ≥ base + $500
se retiran $500 al bolsillo. Base = $1.000: después de cada retiro la cuenta conserva al menos el capital inicial.
"Cobro" es plata que llega al bolsillo: retiros de la cuenta propia y payouts de la prop (90 %). Mover plata para pagar
una eval o para fondear una cuenta no es cobro.

**Volver a fondear.** Si la cuenta se detiene y el bolsillo (retiros + resto de la cuenta) llega a $1.000, se abre de
nuevo con $1.000 al día siguiente (O1, O2 y H1; H2 y H3 tienen su condición en la tabla). Es el equivalente de comprar
otra eval con los cobros.

**Ruina de la ruta** (la que entra en la regla): la ruta no puede seguir con su propia plata. Cuenta propia sola: la
cuenta se detuvo y el bolsillo no llega a $1.000. Plaza prop: la caja no alcanza para la eval que toca (experimento
12). Híbridos: no hay cuenta propia viva, no hay eval ni fondeada activa y el bolsillo no alcanza para una eval.
Se informa aparte P(al menos una parada por margen) y cuánto queda en promedio en la parada.

**Neto a 12 meses.** Bolsillo + patrimonio de la cuenta propia al día 252 − 1.000. El saldo de una fondeada no cuenta
(como en el experimento 12).

**Orden dentro del día.** Antes de abrir: costo fijo si toca, reapertura de la cuenta propia, compra de la eval. Durante
el día: chequeo de margen minuto a minuto. Al cierre: resultado del día, payouts de la prop de ese día, retiros. Toda
decisión usa solo lo ocurrido hasta ese cierre; una eval comprada con la caja de un cierre empieza al día siguiente.

## Base: la plaza prop (P0)

Lucid Flex 25K, eval 1 contrato, fondeada 1 contrato, retiro a $1.000, eval $89, con las funciones de
`exp12_fast_payout.py` y `objective.py` sin cambios. **Control obligatorio antes de comparar:** reproducir las cifras
publicadas del experimento 12 en las seis celdas; en particular P(primer cobro en 44 días) con −35 %: 45,9 % en T1 y
44,7 % en T2. Si no se reproducen, se informa y no hay comparación.

## Candidatos (fijados acá; no se agregan después)

| Id | Ruta | Detalle |
|---|---|---|
| O1 | Cuenta propia, retiro temprano | $1.000 a la cuenta; base 1.000 |
| O2 | Cuenta propia, colchón primero | $1.000 a la cuenta; base 2.000 (el primer retiro llega con el patrimonio en 2.500) |
| H1 | Propia primero, evals con ganancias | $1.000 a la cuenta (base 1.000). La eval se compra solo con ganancias: del bolsillo si alcanza; si no, de la cuenta cuando su patrimonio ≥ 1.000 + 89. Una eval a la vez, como P0. Si la cuenta se detiene, el resto va al bolsillo y sigue comprando evals mientras alcance |
| H2 | Repartir 500 / 500 | $500 a la cuenta (base 500: retira 500 con el patrimonio en 1.000) y $500 de caja para evals, que se pagan solo del bolsillo. Si la cuenta se detiene, se reabre con $500 cuando el bolsillo llega a 1.000 |
| H3 | Prop primero, cuenta propia con cobros | Empieza como P0. Cuando el bolsillo llega a $2.000 se abre la cuenta propia con $1.000 (base 1.000) y siguen las dos; se reabre con la misma condición |

Informativo, no elegible: O1 con `Contracts = 1` tal como está codificado (la mezcla `(0, 4)` de la plaza prop, hasta 11
MNQ abiertos). Sirve para ver qué pasa si se prende la estrategia en una cuenta propia sin tocar los multiplicadores.

En los híbridos la cuenta propia y la cuenta prop operan los mismos trades el mismo día: no diversifican.

## Qué se mide

Por candidato, T1 / T2, los tres edges:

- P(primer cobro en 22 / 44 / 66 días hábiles o menos) y día mediano del primer cobro entre los que cobran. Primer
  cobro: primer retiro de $500 de la cuenta propia o primer payout de la prop (mínimo $450 netos).
- P(cobros acumulados ≥ $1.000 en 44 días o menos) y día mediano.
- P(ruina de la ruta en 12 meses); P(al menos una parada por margen); P(neto ≤ −500: pierde la mitad de la caja o más);
  P(año en pérdida).
- Neto a 12 meses: mediana, p10, media y p90.
- Contra P0, camino por camino: P(neto del candidato > neto de P0) y mediana de la diferencia.

## Regla de decisión

Lectura principal, caso de planificación −35 %. Las restricciones son las del experimento 12, palabra por palabra.

1. **Elegible en T1:** P(ruina de la ruta en 12 meses) ≤ 25 % con −35 % y ≤ 10 % con edge completo; mediana del neto a
   12 meses > 0 con −35 %.
2. **Mejora contra P0 en T1, con −35 %,** por alguna de dos vías:
   - *Cobra antes:* P(primer cobro ≤ 44 días) supera a la de P0 por más de 2 puntos y la mediana del neto no baja de
     0,90 × la de P0.
   - *Deja más:* la mediana del neto es ≥ 1,10 × la de P0, P(primer cobro ≤ 44 días) no queda más de 2 puntos por
     debajo y P(ruina) no supera a la de P0 por más de 2 puntos.
3. **Elección en T1:** entre los elegibles que mejoran, el de mayor P(primer cobro ≤ 44 días) con −35 %. Si hay varios a
   2 puntos o menos del mejor, gana el más simple, en este orden: O1, O2, H3, H1, H2.
4. **Confirmación en T2:** el elegido cumple las restricciones del punto 1 en T2 y mejora a P0 en T2 por una de las vías
   por las que mejoró en T1.
5. **Veredictos:**
   - elegido O1 u O2 y confirma → **capital propio** en lugar de la plaza prop;
   - elegido H1, H2 o H3 y confirma → **complementario** (ese híbrido);
   - ningún candidato pasa los puntos 1 y 2, o el elegido no confirma → **sin cambio**: queda la plaza prop. El
     informe dice además si la cuenta propia sola fue peor en todo o mejor en una cosa y peor en otra.
6. **Robustez:** si el veredicto de la lectura principal es un cambio y deja de serlo en alguna lectura adversa
   (umbral estricto de margen, costos fijos de $50 por mes, retiros y depósito con costo), el veredicto se informa como
   **condicional** y no se toca el runbook hasta confirmar margen y costos con el bróker que se vaya a usar. La lectura
   con margen de $50 es favorable y no puede convertir un "sin cambio" en cambio.

Son 5 candidatos y 2 vías: hasta 10 oportunidades de pasar T1. La confirmación en T2 es una sola comparación.

## Lecturas de sensibilidad (se informan; solo el punto 6 las usa)

1. Margen $50 con el mismo chequeo minuto a minuto.
2. Umbral estricto: 7 contratos × margen + 50, con $100 y con $50.
3. Costos fijos $0 y $50 por mes.
4. Retiro $30 y depósito $40.
5. Lectura B de costos por trade (sin el tick extra, las dos rutas).
6. Historia contigua sin bootstrap: ventanas de 252 días con inicio real cada 5 días (como `objective.contiguous`).
   Los niveles del bootstrap son optimistas frente a la historia contigua (experimento 02).

## Controles obligatorios (`--selftest`)

- La máquina de estados de la cuenta propia contra una referencia de fuerza bruta escrita aparte, que recorre minuto
  por minuto, sobre entradas al azar: 0 diferencias en día y minuto de parada, resto, retiros y patrimonio final.
- El motor de rutas con la cuenta propia apagada reproduce día por día el flujo de `objective.seat_flow` del
  experimento 12; con la prop apagada reproduce la cuenta propia sola.
- La lista reconstruida reproduce las mezclas en caché.

## Lo que no se modela (conocido de antemano)

- El bróker sube el margen sin aviso y lo lleva a 4× para entradas nuevas desde 15 minutos antes de noticias clave
  (CPI09 entra en día de CPI). Solo lo acota la lectura estricta.
- Saltear o achicar trades cuando falta margen: acá la cuenta se detiene. Con edge positivo seguir operando a medias
  valdría algo; con edge cero, nada.
- El precio real de una liquidación (se toma el peor del minuto) y la diferencia entre orden rechazada y liquidación
  (a la rechazada se le carga igual la excursión del minuto de entrada y los $25: error de pocas decenas de dólares
  por parada, en contra de la cuenta propia).
- Deslizamiento mayor que el de los caminos, cortes de conexión o de plataforma, errores de operación.
- Paridad: el set es el de investigación sobre NQ (paridad con NinjaTrader 94-98 %).
- El tamaño plano no es lo que hace hoy `NQMaster.cs` con `Contracts = 1` fuera del modo prop: manda 4 MNQ en MOM1030 y
  CPI09 y 2 en las confluencias. Operar plano pide un cambio de código o un preset; este experimento no lo hace.
- La plaza prop se mide con las reglas del experimento 12 ($89, consistencia 50 %). Lucid cambió precio y reglas; eso
  es el experimento 18. Si la base cambia, este resultado se relee. La historia del repo anota comisiones de Lucid de
  $1,00 ida y vuelta por MNQ; los caminos le cobran $1,90: la prop queda apenas castigada.
- T2 no es fuera de muestra para el edge de la estrategia, solo para esta elección.
- 1.000 caminos: el error de una probabilidad cerca de 45 % es ±1,6 puntos; los márgenes de 2 puntos están dentro
  del ruido salvo en las diferencias pareadas.

## Qué cambia si confirma

Nada en `NQMaster.cs` en este experimento. Un veredicto de cambio va al informe como recomendación para decidir; el
runbook y `docs/ESTADO.md` los actualiza quien revise el resultado.

## Fuentes (consultadas el 2026-12-12)

- https://ninjatrader.com/pricing/margins/ (márgenes al 2026-08-31)
- https://ninjatrader.com/pricing/margins-faqs/ (horario del margen intradía, 4× en noticias, cargos por liquidación)
- https://ninjatrader.com/pricing/account-fees/ (datos de mercado, inactividad, retiros, cargos)
- https://www.ampfutures.com/trading-info/margins (margen de day trading de MNQ)
- https://www.cmegroup.com/market-data/files/data-licensing-for-distribution-to-non-professionals.pdf
