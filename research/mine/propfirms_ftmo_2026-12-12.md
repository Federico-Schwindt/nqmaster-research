# FTMO Futures Growth 50K — reglas y precios en fuente primaria (relevado 2026-12-12)

Relevamiento hecho por un agente de investigación, solo lectura del repo. Búsquedas y descargas con términos genéricos, sin datos personales. Complementa `propfirms_2026-12-12.md` (§3.4), donde estas cifras figuraban como inferidas. Los archivos crudos no se guardaron en el repo. Todas las páginas de abajo son públicas de ftmo.com y respondieron HTTP 200. El configurador (`https://futures.ftmo.com/en/configure-account/`) redirige al login de `sso.ftmo.com`: no se intentó pasar.

## Hallazgo principal: el mapeo por tamaño ya NO es inferido

Tres fuentes primarias etiquetan cada cifra por producto y tamaño:

1. **Tabla comparativa** `https://ftmo.com/en/futures/comparison-table/` (modificada 2026-11-05): columnas Growth 50K / 100K / 150K y Pro 50K / 100K / 150K, y una segunda tabla por tamaño (Growth contra Pro).
2. **Trading Objectives** `https://ftmo.com/en/futures/trading-objectives-and-rules/` (publicada 2026-08-28, modificada 2026-11-05): cada bloque del HTML lleva el atributo `data-futures-trading-objectives-value="growth_50"` (también `growth_100`, `growth_150`, `pro_50`, `pro_100`, `pro_150`). El texto visible no lo muestra (por eso el relevamiento anterior lo marcó "I"), pero el HTML sí. Además los ejemplos usan "Initial Simulated Capital = $50,000" y el texto dice "for the Growth Account".
3. **Datos de precios embebidos** en `https://ftmo.com/en/futures/` (modificada 2026-12-02), atributo `data-futures-pricing data-json`: objeto `account_type 0` (Growth), `account_size 50`, `price_per_month 119`, objetivo 3000, drawdown 2000, límite diario 1000 "Soft / Sim–Funded Only", tope 2500, consistencia 40 "Evaluation Only", "4 days, $150+ each", retirable 50, "90 / 10", "50% of requested amount", "5 Mini", 3 cuentas.

Las tres coinciden entre sí y con lo que usó el modelo.

## Qué usó el modelo (exp18_new_rules.py, líneas 159-165; propfirms_2026-12-12.md §3.4)

`FT = _gen(D=2000, lock=0, cap1=2500, cap2=2500, frac=0.5, minreq=20, minprof=1, nq=4, qthr=150, md=4, npmax=0, dll=1000)` (split 0.9, B=0, pc=0, lock_on_pay=0 por defecto)
`_ev(3000, 2000, 0.4, 1, G, 0.0, 0.0)` con G = 1080 o 900; eval 2c / 3c / 4c; fondeada 1c (`pf=(1, 1000, 0, X, 0)`, capmix (300, 4)); precios `(119, 119, 109, 119)` = primera, nueva, reset, cuota mensual cada 21 días hábiles con la eval abierta. La fondeada arranca el día siguiente de pasar la eval.

## Tabla regla por regla

Estado: C = confirmado en fuente primaria etiquetada; D = distinto o no modelado; SF = sin fuente primaria.

| # | Regla | Modelo | Encontrado | Estado | URL · cita · fecha |
|---|---|---|---|---|---|
| 1 | Objetivo de la eval | 3.000 | 3.000 | C | /trading-objectives-and-rules (growth_50): "The Profit Target is $3,000." · mod. 2026-11-05 |
| 2 | Pérdida máxima (eval) | 2.000, EOD, se traba en el saldo inicial | 2.000, EOD trailing sobre equity; se traba en el capital inicial | C | ídem: "Once the Maximum Drawdown Limit reaches the Initial Simulated Capital, it locks permanently at that figure" / "The Maximum Drawdown Amount is $2,000." |
| 3 | Pérdida máxima (fondeada) | 2.000, igual | 2.000, igual, "for the remaining life of the account" | C | ídem (bloque Sim-Funded growth_50) |
| 4 | Límite diario eval | ninguno | ninguno | C | ídem: "There is no Daily Loss Limit during the Evaluation phase for the Growth Account." |
| 5 | Límite diario fondeada | 1.000 blando | 1.000 blando, sobre equity, desde el saldo de inicio del día | C | ídem: "all open positions are automatically closed and trading is suspended for the remainder of that trading day. The account is not terminated" |
| 6 | Consistencia eval | 40 %, no quiebra | 40 %, no quiebra | C | ídem: "Exceeding the Consistency Rule limit is not treated as a rule breach." |
| 7 | Consistencia fondeada | ninguna | ninguna | C | ídem: "There is no Profit Target or Consistency Rule on the Sim-Funded Account." |
| 8 | Días mínimos eval | 1 (más la consistencia) | sin mínimo; por la consistencia, 3 | C (antes NF) | /faq/ftr-how-long-does-it-take-to-become-an-ftmo-trader/: "There is no minimum number of trading days, outside of those determined by the Consistency Rule" · mod. 2026-10-11 |
| 9 | Cuota mensual | 119 | 119 | C | /trading-objectives-and-rules: "The monthly fee is $119/month." · /comparison-table · JSON de /futures/ |
| 10 | Activación | 0 | 0 | C | ídem: "There is no activation fee." |
| 11 | Reset | 109, no cambia la fecha de cobro | 109, ídem | C | ídem: "The Reset Fee is $109." / "applying a Reset does not alter your monthly billing cycle." |
| 12 | Cobro mientras la eval está abierta; se corta al pasar | sí (cada 21 días hábiles) | sí, mismo día calendario de cada mes | C | /faq/how-does-the-payment-for-the-evaluation-work-.../: "Once the Trading Objectives of the Evaluation are evaluated as passed, the subscription is cancelled" · mod. 2026-10-14. T&C global v6 (1-nov-2026) cl. 3.5 |
| 13 | Eval quebrada | paga reset y sigue pagando la cuota | reset, o esperar: cuenta nueva en la próxima fecha de cobro | C | /trading-objectives-and-rules: "you will receive a new account on the Trading Platform on the next billing date" · T&C cl. 5.12-5.13 |
| 14 | Contratos eval | 5 minis / 50 micros | 5 / 50 | C | ídem: "You can hold 5 Standard / Mini contracts, 50 Micro contracts, or any mix within the limit." |
| 15 | Escalado fondeada | 20 micros < $1.000; 30 hasta $1.999; 50 desde $2.000 | igual; se mide al cierre sobre la ganancia por encima del capital inicial y **baja** si el saldo baja | C (con matiz) | ídem: "$0–$999 → 2 minis or standard / 20 micros contracts" … "the number of contracts will be adjusted the next trading day back to 2 contracts" |
| 16 | Días que califican | 4 de ≥ $150, dentro del ciclo | 4 de ≥ $150, dentro del ciclo | C | ídem: "Minimum number of Qualifying Days: 4 trading days" / "Minimum daily P&L required: $150 per Qualifying Day" |
| 17 | Monto retirable | 50 % de la ganancia sobre el capital inicial | 50 % | C | ídem: "You may request to withdraw up to 50% of your Profit above the Initial Simulated Capital." |
| 18 | Mínimo de retiro | 20 | 20 | C | ídem: "The minimum amount available for payout is $20." |
| 19 | Tope por retiro | 2.500 | 2.500 | C | ídem: "The Payout Cap is $2,500 per request." |
| 20 | Reparto | 90 % | 90 / 10 | C | ídem: "You may withdraw 90% of the amount you requested for withdrawal" |
| 21 | Colchón (buffer) | ninguno | ninguno en la fondeada simulada (la cuenta real sí tiene "Safety Net" de 2.000) | C | ídem (no aparece buffer en Sim-Funded; "Safety Net $2,000" solo en Live Funded) |
| 22 | "Mitad del pedido = ganancia nueva del ciclo" | **no modelado** (minprof = 1) | existe | D | ídem: "at least 50% of the requested amount must represent new profit generated during the current payout cycle" |
| 23 | Cantidad de retiros | sin límite | sin límite publicado; FTMO puede pasar la cuenta a real cuando quiera | D (no modelado) | /faq/how-does-the-transfer-to-a-live-funded-account-work/: "The decision can be made at any time, and it is not possible to opt out of it." · mod. 2026-10-30 |
| 24 | Inicio de la fondeada | día siguiente de pasar | revisión 1-3 días hábiles + KYC + firma del contrato | D | /faq/i-have-successfully-passed-the-evaluation-what-to-do-now/: "Your results are set for review, which typically takes 1-3 business days." · mod. 2026-08-31 |
| 25 | Drawdown después de un retiro | no cambia (el límite no baja) | el límite "can only increase, never decrease"; el retiro se descuenta del saldo | C | /trading-objectives-and-rules + /faq/how-do-i-withdraw-my-payout-from-a-sim-funded-account/: "the requested amount is deducted from their Sim-Funded Account balance" |
| 26 | Cuentas a la vez | 1 plaza | hasta 3 fondeadas (Growth + Pro), evals sin límite | C | /faq/ftr-how-many-accounts-can-i-have/: "You can hold up to three Sim-Funded Accounts at the same time, shared across the Growth and Pro products." · mod. 2026-10-30 |
| 27 | Misma estrategia en varias cuentas propias | permitido | permitido | C | /forbidden-trading-practices/: "Copy trading across accounts registered to the same trader is permitted, provided each account independently and fully complies" · mod. 2026-12-07 |
| 28 | Automatización | permitida | permitida (HFT y arbitraje de latencia no) | C | ídem: "Automated trading is permitted." · /faq/ftr-which-instruments-.../: "whether it's discretionary trading, algorithmic trading or EAs" · mod. 2026-10-30 |
| 29 | NinjaTrader 8 de escritorio | "NinjaTrader" sin aclarar | NinjaTrader para Windows con NinjaScript | C (antes dudoso) | /futures/trading-platforms/: "as well as NinjaScript for building custom indicators and automated strategies." "Available for: Windows Android Web Browser iOS" · mod. 2026-10-22 |
| 30 | Conexión de datos | NF | infraestructura NinjaTrader/Tradovate (no Rithmic, no CQG); mismas credenciales en las tres plataformas; modo "Simulation" | C | /faq/ftr-how-does-the-ftmo-technical-infrastructure-work/: "built on the NinjaTrader/Tradovate infrastructure" · mod. 2026-08-31 |
| 31 | Noticias | permitidas | permitidas; "News-Event Concentration" figura como patrón prohibido | C | /faq/ftr-can-i-trade-news/: "News trading is allowed with FTMO Futures during any phase, with no special news restrictions" · mod. 2026-08-31 |
| 32 | Cierre del día | NF | todo cerrado y órdenes canceladas antes de 16:10 ET; el día va de 18:00 a 16:10 ET | C (antes NF) | /faq/ftr-can-i-hold-positions-overnight-or-over-the-weekend/: "must be cancelled before 4:10 p.m. ET or the relevant market close, whichever is sooner" · mod. 2026-10-11 |
| 33 | País | no restringido | Argentina no figura en la lista de países restringidos ni en la de excluidos de cuenta real | C | /faq/who-can-join-ftmo-futures/: "Apart from the exceptions listed below, FTMO Futures is available to clients globally" · mod. 2026-09-13 (lista leída entera) |
| 34 | Comisiones simuladas | $1,90 por contrato + 1 tick por lado (costo general del repo) | $0,20 por lado en micros y $0,50 en minis, más tarifas de bolsa y NFA | D (a verificar) | /faq/which-instruments-can-i-trade-with-ftmo-futures/: "Our commission — $0.50 per side for minis and $0.20 per side for micros" · mod. 2026-08-31 |
| 35 | Descuentos | ninguno | código NINJA30: 30 % en los planes 50K (página de socios de NinjaTrader). En el JSON de ftmo.com queda una oferta apagada (`show_discount:false`): 30 % el primer mes, código FTMO26 | D (a verificar) | https://prop.ninjatrader.com/find-a-prop-firm/: "Offer: Get 30% off either 50K plan. Promo code: NINJA30" (sin fecha) |
| 36 | Inactividad | no modelada | 30 días corridos sin operar → pueden cerrar la fondeada | C (no afecta) | /forbidden-trading-practices/: "no simulated trade has been opened for 30 consecutive calendar days may be closed" |
| 37 | Contrato de la fondeada simulada | — | no es público; se pide una muestra por correo | SF | /faq/what-is-the-legal-relationship-...: "If you are interested in a sample of the contract, please contact us" |
| 38 | Plazo de aprobación y acreditación de un retiro | cobra el día del pedido | no publicado | SF | /faq/how-do-i-withdraw-my-payout-from-a-sim-funded-account/: "the payout is pending FTMO's approval" |

## Diferencias y hacia dónde mueven el resultado

1. **Arranque de la fondeada (fila 24): peor.** El modelo empieza a operar la fondeada al día siguiente. FTMO revisa el resultado en 1-3 días hábiles y después pide KYC (la primera vez) y la firma del contrato. El primer cobro se corre unos 2-4 días hábiles; la métrica "cobro en 44 días o menos" baja algo. Efecto chico en el neto a 12 meses.
2. **Mitad del pedido con ganancia nueva (fila 22): algo peor en el neto, neutro en el primer cobro.** En el primer ciclo toda la ganancia es nueva y la regla no ata. En los ciclos siguientes el pedido queda limitado a 2 × la ganancia nueva del ciclo; ata cuando esa ganancia es menor que un tercio de lo que quedó en la cuenta.
3. **Evaluación contra fondeada distintas (práctica prohibida): riesgo peor, posiblemente el más importante.** La página de prácticas prohibidas (2026-12-07) lista "Evaluation vs. Funded Mismatch: Trading in a materially different manner during the evaluation than you intend to trade on a funded account" e "Inconsistent Position Sizing". Las configuraciones probadas usan la eval a 2-4 contratos y la fondeada a 1. El producto ya obliga a bajar de 5 a 2 minis al fondearse, pero una relación 4:1 es mayor que esa. Si hubiera que operar la eval al tamaño de la fondeada, llegar a 3.000 tardaría bastante más. Conviene preguntarlo por escrito al soporte.
4. **Pase obligatorio a cuenta real (fila 23): no modelado, signo incierto.** FTMO puede mover la cuenta a real en cualquier momento y no se puede rechazar. La cuenta real arranca con $0 de ganancia y capital igual al drawdown (2.000), exige juntar 2.000 de "Safety Net" antes del primer retiro, la ganancia simulada por encima del retiro posible se pierde, y no se pueden tener evals ni fondeadas simuladas a la vez. Después paga 100 % de lo que supere el capital inicial, sin tope y a diario. El neto a 12 meses del modelo supone retiros simulados sin fin.
5. **Escalado que baja (fila 15): a verificar.** El tope de contratos depende de la ganancia al cierre sobre el capital inicial y baja al día siguiente si el saldo baja, también después de un retiro. Hay que confirmar que "1 contrato" de la fondeada del modelo entra siempre en 20 micros.
6. **Comisiones (fila 34): a verificar, probablemente neutro o algo mejor en micros.** FTMO cobra $0,20 por lado en micros más las tarifas de la bolsa y de la NFA, que no publica. Comparar contra el $1,90 del repo con la tarifa vigente de CME.
7. **Descuento (fila 35): algo mejor.** NINJA30 daría $83,30 en vez de $119; no está dicho si vale solo para el primer mes ni si se repite en evals nuevas.
8. **Datos de mercado: a verificar según la estrategia.** En eval y fondeada simulada solo hay Nivel 1: "Level 2 market data (Depth of Market – DOM) cannot be purchased on trading platform, when logged with an FTMO credentials." Si algo de la estrategia usa profundidad de mercado, no anda ahí.
9. **Límite de órdenes por API:** "the platform's servers have an API limit on the number of orders per predefined time period" (sin cifra).
10. **Política posible, no diferencia de regla:** después de quebrar la eval se puede esperar a la próxima fecha de cobro y recibir una cuenta nueva sin pagar el reset. El modelo siempre paga el reset.

## Automatización, NinjaTrader 8 y países

- Automatización permitida en todas las fases; prohibidos HFT, arbitraje de latencia y aprovechar el entorno simulado. Con un robot de terceros pueden negar la fondeada ("FTMO requires you to use a unique strategy"); una estrategia propia no tiene ese problema.
- NinjaTrader: la página de plataformas de futuros lo ofrece para Windows y nombra NinjaScript para estrategias automáticas. La conexión es la de NinjaTrader/Tradovate con usuario y clave de FTMO, modo "Simulation". No es Rithmic ni CQG. La página no escribe "NinjaTrader 8" ni "Desktop" con esas palabras.
- Países: disponible en todo el mundo salvo la lista de restringidos (unos 100 países, más Irán, Siria, Myanmar y Corea del Norte, y cinco estados de EE. UU.). Argentina no está en esa lista ni en la de países sin cuenta real. Solo personas físicas. KYC al pasar la eval: pasaporte o documento con nacionalidad y comprobante de domicilio de menos de 6 meses. Retiros en USD por Wise, transferencia Revolut, Visa Direct / Mastercard Send o cripto (BTC, ETH, LTC, USDC ERC20, USDT TRC20).

## Lo que queda por mirar a mano

1. En el configurador (con login): que Growth 50K muestre $119 por mes y $109 de reset, y si acepta NINJA30 (cuánto descuenta y por cuántos meses).
2. Ahí mismo o por soporte: si operar la eval a más tamaño que la fondeada cae en "Evaluation vs. Funded Mismatch".
3. Pedir la muestra del contrato de la fondeada simulada (motivos para negar un retiro, plazos).
4. Plazo real de aprobación y acreditación de un retiro.
5. Con las credenciales de la eval: que NinjaTrader 8 de escritorio conecte y deje habilitar una estrategia NinjaScript en la cuenta de FTMO; el límite de órdenes de la API.
6. Tarifas de bolsa y NFA por contrato que aplica la plataforma.

## Fuentes secundarias

Una búsqueda genérica devolvió reseñas de terceros (damnpropfirms.com, babypips.com/prop-firms, thegodfunded.com, thetrustedprop.com, tradetanto.com) que repiten $119, objetivo 3.000, drawdown 2.000 EOD, 4 días de $150 y tope 2.500. No se verificó su fecha de publicación y no se usaron como evidencia: todo lo de la tabla sale de ftmo.com.
