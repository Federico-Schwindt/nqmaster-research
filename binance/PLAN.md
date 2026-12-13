# Plan: de la investigación a dinero real

Todas las cifras salen de [`research/RESULTADOS.md`](research/RESULTADOS.md). Son de backtest sobre datos reales de Binance, netas de comisión, slippage y funding. No son una promesa de ingresos.

## La respuesta corta

- **NQMaster en Binance: no.** Sobre el perpetuo del Nasdaq (QQQUSDT) el movimiento es el mismo que en MNQ (correlación 0,996), pero la comisión es más de 15 veces mayor y se come el edge: profit factor 0,57 con taker, 1,10 con maker y taker, contra 1,58 en MNQ. Módulo por módulo tampoco (anexo H, seis años de trades): eligiendo con 2020-23, ningún módulo paga la comisión taker; el edge bruto medio es de 8 a 11 puntos de NQ por trade y Binance cobra de 15 a 23. Con capital propio, NQMaster va en MNQ con un broker de futuros.
- **El script "ZigZag PA V4.1" de TradingView en Solana: no** (anexo I). Su rendimiento en TradingView viene de mirar el futuro: es Pine v1 y en el histórico ve, al abrir cada hora, cómo cierra esa hora (el 98-99,9 % de sus operaciones va a favor del color de la hora). Con lo que se puede saber en vivo no tiene edge ni antes de costos y pierde en las 6 versiones probadas; en 1 minuto, peor.
- **Lo que sí pasó la validación es otra cosa:** una manga de momentum entre los 20 perpetuos cripto más líquidos. Es un edge modesto con una incertidumbre grande.
- **De 13 estrategias direccionales que se veían bien en 2020-23, sobrevivió una** en 2024-26. Tendencia, carry de funding y machine learning quedaron rechazadas.
- Un sistema que "rompa el mercado" no existe en estos datos. Lo que hay es un sistema ordenado, con riesgo acotado y con una forma de saber si deja de funcionar.

## Qué opera

`B|k14|mom|N20`: largo en las monedas que más subieron en 14 días y corto en las que menos, dentro de las 20 más líquidas. Peso inverso a la volatilidad, volatilidad objetivo 20 % anual, tope de 2× bruto y 25 % por activo, un rebalanceo por día a las 00:00 UTC.

| | 2020-23 (se eligió acá) | 2024-26 (comprobación) |
|---|---|---|
| Sharpe | 1,22 | 0,76 |
| Retorno anual | +25,0 % | +13,0 % |
| Caída máxima | −21,4 % | −20,8 % |
| Costos por año | | 10,7 % |

Los costos se llevan casi lo mismo que queda neto. Por eso el plan mide la ejecución real antes que cualquier otra cosa.

## Tres casos en plata

Período de comprobación 2024-26, por año, sin el stop de catástrofe. "Edge −35 %" recorta la ganancia bruta un 35 %; "edge cero" es el sistema pagando costos sin ganar nada con la señal.

| Capital (USDT) | Edge completo (+13,0 %) | Edge −35 % (+4,7 %) | Edge cero (−10,2 %) | Caída máxima vista (−20,8 %) |
|---|---|---|---|---|
| 1.000 | +130 | +47 | −102 | −208 |
| 5.000 | +650 | +235 | −510 | −1.040 |
| 10.000 | +1.300 | +470 | −1.020 | −2.080 |
| 25.000 | +3.250 | +1.175 | −2.550 | −5.200 |
| 50.000 | +6.500 | +2.350 | −5.100 | −10.400 |

Por mes, con 10.000 USDT: +108, +39 o −85.

Lo que esto quiere decir para un ingreso:

- Para 1.000 USDT por mes en el caso de edge completo hacen falta unos 92.000 USDT. En el caso −35 %, unos 255.000. Con edge cero, esos 92.000 pierden unos 9.400 por año.
- Subir el apalancamiento no arregla eso: multiplica igual la caída y el caso malo.
- Gastos fijos que el backtest no incluye: el servidor (del orden de 10 a 20 dólares por mes, estimado) y el supervisor si va por API. Una revisión completa costó 0,33 USD según Claude Code; cuatro por día son unos 40 USD por mes, una por día unos 10. Con la suscripción no hay cargo extra, pero consume el cupo del plan.
- Con un servidor de 15 USD por mes, el capital mínimo para cubrirlo es de unos 1.400 USDT en el caso completo y unos 3.800 en el caso −35 %.
- El mínimo por orden de Binance no es una barrera. Reproduciendo 2024-26 con 300 a 2.000 USDT el resultado quedó entre +51 % y +60 %, contra +50 % con 100.000: el redondeo de las órdenes cambia un poco la cartera, no la rompe. Está medido con los filtros del testnet, que son aproximados.

## Qué vas a ver, y cuánto tarda en saberse

Remuestreo de los días de 2024-26, 5.000 caminos por plazo.

| Plazo | Con el edge intacto: malo / típico / bueno | Termina en pérdida | Caída de 25 % o más | Sin edge termina en pérdida |
|---|---|---|---|---|
| 30 días | −8,3 % / +1,1 % / +10,1 % | 41 % | 0 % | 57 % |
| 90 días | −11,7 % / +3,4 % / +19,3 % | 36 % | 0 % | 62 % |
| 180 días | −14,6 % / +6,4 % / +29,0 % | 31 % | 2 % | 68 % |
| 1 año | −16,6 % / +13,5 % / +50,9 % | 25 % | 9 % | 76 % |
| 2 años | −16,0 % / +27,3 % / +93,9 % | 16 % | 22 % | 84 % |

- Con el edge intacto, uno de cada cuatro años termina en pérdida.
- Con este Sharpe hacen falta unos 7 años de operación para que el resultado, por sí solo, distinga el edge de la suerte.
- En pocos meses el resultado no te dice si el sistema funciona. Lo que sí se mide rápido es si operar de verdad cuesta lo que supone el backtest. Para eso está `python -m helix track`.
- El interruptor por caída de 25 % saltaría en 2 años en el 22 % de los casos aunque el edge siga ahí. Es una decisión de riesgo, no un detector de que el sistema se rompió.

## Fases

Cada fase tiene un criterio de pase que se puede medir. Si no pasa, no se avanza.

### Fase 0. Instalación (un día)

- Servidor en una región que Binance atienda. Pasos en [`README.md`](README.md), sección "Servidor".
- `python -m pytest tests -q` da 82 en verde y `python -m helix doctor` da todo en OK.
- **Antes de nada:** revocá la clave de Anthropic que pegaste en el chat y generá de nuevo la clave de Binance que subiste como archivo. Las nuevas van solo en `binance/.env` del servidor.

### Fase 1. Papel (30 días)

Precios reales, órdenes simuladas. Es la primera vez que el código habla con Binance.

Pasa si:

- Al menos 28 de 30 rebalanceos se hicieron en su hora (bitácora del panel).
- No queda ningún `loop_error` ni `order_error` sin explicación.
- `helix track` dice "dentro de lo esperado".
- El supervisor corrió sin errores, si lo vas a usar.

### Fase 2. Testnet (una semana)

Órdenes firmadas contra el exchange de prueba. No mide rendimiento: el libro del testnet no es real.

Pasa si:

- `python -m helix doctor --mode testnet` da todo en OK.
- Las órdenes entran, respetan el mínimo y el paso de cada símbolo, y las de cierre salen como reduce-only.
- El interruptor de emergencia del panel cierra todo.

### Fase 3. Real chico (60 a 90 días)

Capital que puedas perder entero sin que te cambie nada. Entre 500 y 2.000 USDT alcanza para medir.

- Clave nueva con futuros habilitado, retiros deshabilitados y lista blanca con la IP del servidor.
- Parar el corredor, `python -m helix reset --yes` para borrar la historia de papel, `HELIX_ALLOW_LIVE=1` en el `.env`, reiniciar los dos servicios y recién ahí elegir modo `live` en el panel.
- `python -m helix doctor --mode live` muestra la comisión real de tu cuenta. El backtest supone 0,05 % por lado.

Pasa si, con 60 días o más:

- `helix track` no dice "frenar y revisar". Ese veredicto sale con una brecha peor que −6 puntos por año y estadísticamente clara.
- El deslizamiento medido por orden no supera al del modelo (entre 1 y 8 puntos básicos según la liquidez).

### Fase 4. Escalar por tramos

- Como mucho duplicar el capital cada 60 días, y solo si `helix track` sigue bien.
- Después de cada depósito o retiro: `python -m helix rebase`. Sin eso, un retiro parece una caída y puede disparar el interruptor.
- Por encima de decenas de miles de USDT el impacto de tus órdenes no está medido. Volvé a mirar el deslizamiento en cada tramo.

## Cuándo se apaga

1. **Interruptor por caída de 25 %.** Es automático: cierra todo y no opera hasta que lo levantes a mano. Antes de levantarlo mirá `helix track`. Si la brecha está bien, la caída fue de mercado y se puede volver con escala de riesgo 0,5.
2. **`helix track` dice "frenar y revisar".** Operar cuesta mucho más que en el backtest. Se pausa, se sube la banda sin operar a 2 % o se baja el capital, y se vuelve a medir.
3. **Doce meses corridos por debajo de −16,6 %.** Con el edge intacto eso pasa 1 vez cada 20. Se apaga la manga.
4. **Dos años en pérdida.** Con el edge intacto pasa 1 vez cada 6; sin edge, 5 de cada 6. Se apaga la manga.
5. **Cada seis meses,** `helix download --refresh` y `helix replay` sobre los datos posteriores al 30-11-2026 en un estado aparte. Ese período no lo miró nadie al elegir. No se re-optimiza nada.

## Lo que no hay que hacer

- Habilitar mangas rechazadas porque "en el backtest de 2020-23 andaban". Eso es exactamente lo que el protocolo descartó.
- Subir la volatilidad objetivo o el apalancamiento para llegar a un ingreso.
- Cambiar la hora de rebalanceo porque otra hora da mejor en la tabla de robustez. Esa tabla ya se miró; elegir de ahí es sobreajuste.
- Correr el cash-and-carry a mano sin entender el riesgo del corto: BTC subió 25 % en un día con la posición abierta (13-03-2020).

## Ronda 2: ideas para registrar antes de probar

Ninguna está validada. Cada una se escribe en `research/PROTOCOLO.md` antes de calcular, como se hizo con el stop (anexo G).

1. **Ejecución pasiva.** Los costos son 10,7 % por año; es la palanca más grande. Un backtest no modela la cola ni la selección adversa, así que se mide en real con tamaño chico.
2. **Promedio de varias horas de rebalanceo.** Se evalúa solo con datos posteriores al 30-11-2026.
3. **Límite de pérdida dentro del día.** Lo propuso el supervisor: el límite diario actual actúa al cierre.
4. **Tope de peso según la volatilidad del activo.** También del supervisor, por el día de −7,4 % que causó un corto de 2 % del capital.
5. **Descuentos de comisión de la cuenta** (pago con BNB, nivel VIP). No es investigación: confirmá el valor en tu cuenta; `doctor` muestra la comisión real y el corredor la usa.

## NQMaster

No se tocó `NQMaster.cs` en este trabajo. Lo que queda para NinjaTrader es un dato: sobre los 3.271 trades de 2024-26, el edge bruto medio es 0,049 % del nocional por trade. A costo de MNQ (0,006 %) eso deja profit factor 1,58. A costo de Binance (0,045 % con maker y taker, 0,11 % con taker) queda un profit factor de 1,10 que no resiste el estrés, o directamente 0,57. Operar NQMaster con capital propio es abrir una cuenta de futuros y correr la misma estrategia en MNQ; siguen pendientes la paridad con Strategy Analyzer y la compilación con F5 en tu PC.

El anexo H repitió la cuenta módulo por módulo sobre los seis años de trades (2020-10 a 2026-10), eligiendo solo con 2020-23. Con taker ningún módulo pasa. Suponiendo entrada con orden límite sin comisión pasan tres (MSEQ, ORB60, ORB90: profit factor 1,34 en 2024-26 y +9,8 % anual sobre el nocional base), pero una cuenta regular paga 0,02 % de maker y con ese costo el mismo conjunto queda en profit factor 1,09 y no resiste el estrés. La referencia en MNQ, por unidad base (hasta unos 10 contratos MNQ abiertos a la vez), está en `research/RESULTADOS.md`: tres casos de +34.700 / +21.100 / −4.200 USD por año sobre los futuros MNQ de 2024-26, con caída máxima de −3.800 en el backtest y −5.600 en la planificación de `docs/ESTADO.md`.
