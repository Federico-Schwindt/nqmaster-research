# FundedNext Futures — Flex 50K: reglas en fuente primaria (consultado 2026-12-13)

> Complemento de `research/mine/propfirms_2026-12-12.md` (sección de FundedNext y sección 6, "no encontrado"). Lo pidió el experimento 20 (`docs/experimentos/20_cuentas_50k.md`, "Dudas y qué no está modelado"). Relevado por un agente con acceso web; las citas del centro de ayuda son literales, las del sitio pasan por un extractor.

Investigación de solo lectura. No se editó el repo, no hubo registro, formularios ni chat de soporte.

## Cómo se leyó cada fuente

- **Centro de ayuda oficial de futuros** (`helpfutures.fundednext.com`): se descargó el HTML de cada artículo y se extrajo el texto. Las citas son literales. La fecha es el campo `lastUpdatedDate` de la propia página.
- **Sitio oficial** (`fundednext.com`): la descarga directa devuelve 403; no se forzó. Se leyó con el extractor de páginas (WebFetch), que devuelve citas de hasta ~120 caracteres a través de un modelo. Son fuente primaria, pero la transcripción es de segunda mano: tratarlas como casi literales. El sitio no muestra fechas.
- **Blog oficial** (`fundednext.com/blog`): igual que el sitio; fechado 2026-11-03 y ya desactualizado en precio.
- **Terceros**: solo se usaron como pista; no sostienen ninguna fila de las tablas.

Tipo de fuente: **P-ayuda** = centro de ayuda oficial (cita literal) · **P-sitio** = sitio oficial vía extractor · **P-blog** = blog oficial · **I** = inferido por mí · **NE** = no encontrado.

Base de URL del centro de ayuda: `https://helpfutures.fundednext.com/en/articles/` + número.

---

## 1. Noticias

| Regla | Cita textual | URL | Tipo | Fecha |
|---|---|---|---|---|
| No hay restricción de noticias (eval y fondeada) | "Are there any news trading rules? No — FundedNext Futures does not restrict news trading." | /17225788 (preguntas frecuentes) | P-ayuda | 2026-11-04 |
| Se puede abrir, cerrar o mantener posición en cualquier evento; sin ventana en minutos | "News trading is allowed across all account models with no restrictions on timing or news event type." · "Open, close, or hold positions through any scheduled or unscheduled news event, including NFP, CPI, FOMC, GDP releases" | https://fundednext.com/general-rules/futures/what-is-allowed | P-sitio | sin fecha |
| Página del producto Flex | fila de tabla "News Trading" / "Allowed" | https://fundednext.com/futures/flex | P-sitio | sin fecha |
| **Excepción:** el "Disciplined Trader Program" (castigo por conducta de riesgo) sí prohíbe noticias | "News Trading: Strictly prohibited during high-impact economic events." | /17230400 | P-ayuda | 2026-09-30 |
| Matiz en la lista de prohibidos (mercado ilíquido o con gap) | "Trading in low-liquidity environments or before major market events can distort fair price discovery" | /14298337 | P-ayuda | 2026-09-30 |
| Único límite ligado a volatilidad | "traders must not trade within 2% of the CME Price Limit" (7 % para NQ/MNQ; la zona prohibida empieza a ±5 %) | /17230362 | P-ayuda | 2026-09-30 |

Ventana en minutos: **no existe** (leído). El programa disciplinario no define la ventana ni qué eventos son "high-impact" (NE).

## 2. Hora de cierre, noche y fin de semana

| Regla | Cita textual | URL | Tipo | Fecha |
|---|---|---|---|---|
| Cierre obligatorio 15:10 CT, con cierre automático | "You must close all positions by 3:10 PM Central Time (CT) each trading day — any positions left open are automatically closed at that time." | /17225754 | P-ayuda | 2026-09-30 |
| Sin posición de un día a otro ni de fin de semana, en eval y fondeada | "FundedNext Futures does not allow overnight or weekend trade holding." · "These hours apply to both your Challenge Account during the Challenge Phase and your FundedNext Account." | /17225754 | P-ayuda | 2026-09-30 |
| Sesión | "Trading resumes daily at 5:00 PM CT, and after the weekend it resumes on Sunday at 5:00 PM CT." | /17225754 | P-ayuda | 2026-09-30 |
| El sitio dice lo mismo | "Trading runs every day from 5:00 PM CT to 3:10 PM CT the following day." · "Any open positions at 3:10 PM CT are closed automatically by the system." | https://fundednext.com/general-rules/futures/trading-platforms | P-sitio | sin fecha |
| Dejar posición abierta figura como causa de quiebre | "Overnight/weekend holding — failing to close positions by 3:10 PM CT, or holding through the weekend." | /17230267 | P-ayuda | 2026-09-30 |
| Feriados: el cierre automático puede no aplicar | "automatic closure may not apply at an early (half-day) close unless you are notified otherwise" · "Failure to close positions before the market closes may result in a breach" | /17225754 | P-ayuda | 2026-09-30 |
| Cierre del día para el drawdown (EOD) | "It updates once per day at the end of the trading day (05:00 PM CT) — not in real time." | /17230292 | P-ayuda | 2026-11-21 |

Contradicción interna menor: una página dice que el cierre automático evita el quiebre ("you don't need to worry about unintentionally breaching") y otra lista no cerrar a las 15:10 CT como causa de quiebre. Lectura prudente (I): estar plano antes de 15:10 CT (16:10 ET) por cuenta propia.

## 3. El piso (Maximum Loss Limit) después de un retiro

| Regla | Cita textual | URL | Tipo | Fecha |
|---|---|---|---|---|
| El primer retiro lleva el piso a 50.100 | "Your first withdrawal resets the MLL to the lock point for your size ($50,100 / $100,100 / $150,100)." | /18732222 (Flex) | P-ayuda | 2026-12-03 |
| Mismo dato, otra redacción | "Your first withdrawal resets the MLL to your account initial balance + $100." | /18732222 | P-ayuda | 2026-12-03 |
| Mismo dato en el artículo de retiros | "For the Flex FundedNext Account, the maximum loss limit will be set to $50,100, $100,100 & $150,100 after the first withdrawal of the Performance Reward." | /17242064 | P-ayuda | 2026-11-21 |
| Piso EOD de 1.500 que arrastra y traba en 50.100 | tabla "$50,000 · Maximum Loss Limit $1,500 · MLL Locks At $50,100" · "Once it reaches your initial balance, it locks and no longer increases. (For Flex, Rapid Pro & Daily, and Direct Account it locks at initial balance + $100.)" | /18732222 y /17230292 | P-ayuda | 2026-12-03 / 2026-11-21 |
| El quiebre es intradía aunque el piso se mueva al cierre | "If your floating loss breaches the MLL during a live trade, your account is breached instantly." | /18732222 | P-ayuda | 2026-12-03 |
| **El sitio dice saldo inicial, sin los +100** | "locks once it reaches the initial balance, and does not decrease during losses." | https://fundednext.com/general-rules/futures/trading-objectives | P-sitio | sin fecha |
| Blog | "The maximum loss limit resets to the lock level after the first withdrawal" | https://fundednext.com/blog/fundednext-futures-flex-explained | P-blog | 2026-11-03 |

- Leído: tras el primer retiro el piso queda en 50.100. Coincide con la lectura principal (dura) del experimento 20; la lectura blanda ("no se traba") queda descartada.
- Contradicción primaria: sitio = saldo inicial (50.000); centro de ayuda = 50.100 (tres artículos, el más reciente del 2026-12-03). Diferencia de $100.
- Redacción ambigua en el propio artículo Flex: "It stops trailing and locks once your **balance** reaches the lock point ($50,100…)". El encabezado de la tabla ("MLL Locks At") y el artículo de límites dicen que lo que llega a 50.100 es el piso (o sea, saldo de cierre ≥ 51.600). Esa interpretación es inferencia mía (I).
- No encontrado (NE): si retiros posteriores cambian algo más (el piso ya está trabado, así que no debería); qué pasa si se retira dejando el saldo por debajo de 50.100 + margen (el retiro de 50 % con ganancia de $500 deja el saldo en 50.250, a $150 del piso: aritmética mía, I).

## 4. Después del quinto retiro

| Regla | Cita textual | URL | Tipo | Fecha |
|---|---|---|---|---|
| La cuenta termina | "After your 5th Performance Reward, the Flex FundedNext Account is concluded." | /18732222 | P-ayuda | 2026-12-03 |
| Ídem + umbral de live | "After 5 withdrawal the account gets concluded." · "You can move toward live trading as early as 15 withdrawals from Flex Account." | /17242064 | P-ayuda | 2026-11-21 |
| Camino a live: 15 retiros sumando todas las cuentas del perfil | "New to live: 15 Performance Rewards across your FundedNext journey." · "Performance Rewards are counted across your full trading profile, whether they come from a single account or are spread across multiple accounts." | /16522296 | P-ayuda | 2026-10-24 |
| No es automático | "Reaching the threshold places your trader profile under review. It doesn't guarantee a transition." · "If you're not selected, your accounts resume as normal." | /16522296 | P-ayuda | 2026-10-24 |
| Al pedir el retiro 15 se cierran las cuentas | "Once you request your 15th Performance Reward, you'll be shortlisted for the live review pool, and your account(s) will be closed." | /16522296 | P-ayuda | 2026-10-24 |
| Las evals activas se pierden en la transición | "All active Challenge Accounts are permanently closed at the time of transition" · "These accounts are not eligible for any refunds" | /16522296 | P-ayuda | 2026-10-24 |
| Cuenta live 50K | tabla "50K · Starting Balance $2,000 · MLL Starts from $0"; "3 Mini \| 30 Micro" → "6 Mini \| 60 Micro" al trabar; "the floor locks $1,000 below your starting balance" | /16522296 | P-ayuda | 2026-10-24 |
| Retiros en live | "Daily withdrawal option" · "Minimum withdrawal request: $100" · "100% profit split on the first $5,000 in cumulative withdrawals, then 90/10 thereafter." · "approximately 2–5 business days" | /16522296 | P-ayuda | 2026-10-24 |
| Quiebre en live | "Standard cooldown: 2 weeks mandatory for all traders" | /16522296 | P-ayuda | 2026-10-24 |
| Datos en live | "you are classified as a Professional Trader. As a result, professional market data fees will apply." | /14284453 | P-ayuda | 2026-04-08 |
| **El sitio dice cinco, no quince** | "Five reward journeys from one FundedNext account." · "Complete all five to enter the live funding review pool." | https://fundednext.com/futures/flex | P-sitio | sin fecha |
| Blog | "after the fifth withdrawal, the account is concluded." · "Completing all five cycles also counts toward eligibility for Road to Live Trading" | blog (ver arriba) | P-blog | 2026-11-03 |

- Leído: la cuenta Flex termina tras el quinto retiro (coincide con lo que hace la simulación: compra otra eval).
- Contradicción primaria: sitio ("complete all five to enter the live funding review pool") contra centro de ayuda (15 retiros en todo el perfil). El centro de ayuda es más detallado y lo repite en dos artículos.
- NE: qué pasa con la ganancia que queda en la cuenta al concluir (no hay texto).

## 5. Operaciones cortas (micro-scalping)

| Regla | Cita textual | URL | Tipo | Fecha |
|---|---|---|---|---|
| Umbral: 10 segundos | "Micro-scalping is opening and closing trades within 10 seconds to capture small, rapid price movements." | /18732222 | P-ayuda | 2026-12-03 |
| Se mide sobre la ganancia, por ciclo, solo operaciones ganadoras | "The Micro-Scalping percentage represents the proportion of total recorded profit derived from trades closed within 10 seconds. It is evaluated on a per-cycle basis." · "The threshold applies to profitable trades only." | /17230376 | P-ayuda | 2026-09-30 |
| 30 % = aviso | "When Micro-Scalping profit reaches 30% of total recorded profit ... a compliance warning is issued. No deduction or suspension is applied at this stage." | /17230376 | P-ayuda | 2026-09-30 |
| 40 % = infracción | "A Micro-Scalping percentage at or above 40% constitutes a violation." | /17230376 | P-ayuda | 2026-09-30 |
| Consecuencia en la eval | "the ability to reach the profit target and advance to the next stage is placed on hold ... Eligibility is restored automatically once the threshold is cleared" | /17230376 | P-ayuda | 2026-09-30 |
| Consecuencia en la fondeada | "the Micro-Scalping portion of profit for that cycle is deducted in full. The account remains active — Micro-Scalping does not result in account termination" | /17230376 | P-ayuda | 2026-09-30 |
| Si la deducción supera la ganancia | "no Performance Reward is issued for that cycle, and the withdrawal option is disabled." | /17230376 | P-ayuda | 2026-09-30 |
| El sitio lo resume distinto | "Repeatedly opening and closing trades within 10 seconds, making up 40%+ of trades or profit." | https://fundednext.com/general-rules/futures/what-is-forbidden | P-sitio | sin fecha |

Reglas vecinas que también miran duración (leídas, /14298337, 2026-09-30): "Tick scalping is the repeated practice of opening and closing positions within a very short window to collect a few ticks of profit per trade" (sin umbral numérico); "Exploiting the lack of slippage or using tight brackets ... is prohibited" (bracket); HFT prohibido con posible cierre de cuenta (/17230388).

Corrección al informe del 12: el 30 % / 40 % es sobre **ganancia registrada**, no sobre cantidad de operaciones ganadoras.

## 6. Automatización, plataformas, copia entre cuentas

| Regla | Cita textual | URL | Tipo | Fecha |
|---|---|---|---|---|
| Bots permitidos en eval y fondeada | "you are allowed to use automated trading systems such as Expert Advisors (EAs) and trading bots during both the Challenge and on FundedNext Accounts." | /17225788 | P-ayuda | 2026-11-04 |
| Sin soporte | "we do not offer any support for setting up, configuring, or troubleshooting these systems." | /17225788 | P-ayuda | 2026-11-04 |
| Condiciones | "Traders are required to customize their EA or bot settings to align with their unique trading styles." · "Each EA or bot is required to employ a distinct strategy, avoiding identical trades across other traders accounts within FundedNext." · "Using an EA that incorporates third-party applications such as Telegram or WhatsApp is strictly prohibited." · "Using an EA for latency abuse or order flooding is strictly prohibited." | /17225788 | P-ayuda | 2026-11-04 |
| Los algoritmos se vigilan por frecuencia | "Automated trading systems and algorithms are monitored ... Where such systems are identified as executing trades at a frequency and speed consistent with High-Frequency Trading, the account will be subject to review and enforcement action." | /17230388 | P-ayuda | 2026-09-30 |
| El sitio | "EAs and bots are allowed on both the Challenge and FundedNext Account." · "Use automated strategies through any platform integration that connects to Tradovate." | https://fundednext.com/general-rules/futures/what-is-allowed | P-sitio | sin fecha |
| Plataformas: tres | "FundedNext Futures supports three trading platforms — Tradovate, NinjaTrader, and TradingView." | /17225732 | P-ayuda | 2026-09-30 |
| NinjaTrader 8 de escritorio | "Open NinjaTrader 8 on your computer." · "Click "Log In" and then choose 'Launch' from the simulation section." | /14284864 | P-ayuda | 2026-08-19 |
| Copia entre cuentas propias: permitida | "Copy trading within FundedNext is allowed. Traders can freely copy trades between their own FundedNext Accounts." | /17230319 | P-ayuda | 2026-09-30 |
| Copia con otras firmas si todas las cuentas son propias | "Copy trading between FundedNext and other prop firms is allowed if the trader owns all accounts involved." | /17230319 | P-ayuda | 2026-09-30 |
| Herramientas | "NinjaTrader modules like Replikanto" · "Any third-party platforms, as long as they are used for copying one's own trades only" | /17230319 | P-ayuda | 2026-09-30 |
| Prohibido: señales y copiar a otra persona | "Traders cannot subscribe to any trading signal services or use external signals to guide their trading decisions." | /17230319 | P-ayuda | 2026-09-30 |
| Prohibido: posiciones opuestas entre cuentas propias | "Reverse hedging is when a single trader ... holds both sides of the offset ... It can be done across the trader's own accounts or within a single account." | /14298337 | P-ayuda | 2026-09-30 |
| Al resetear se corta el copiador | "If you had your previous Challenge connected to a trade copier or trading journal, that connection will no longer be active." | /17228852 | P-ayuda | 2026-11-05 |
| VPS / VPN | "You may use a VPS (Virtual Private Server) or VPN (Virtual Private Network) while trading" | /17225788 | P-ayuda | 2026-11-04 |

- Rithmic: **no figura** en ninguna página leída (ni en los ~50 artículos descargados ni en el sitio). La conexión es Tradovate (NE como soporte; I: no se ofrece).
- NE: una frase que diga literalmente que una estrategia NinjaScript en NT8 de escritorio está permitida. Se infiere (I) de "EAs and bots are allowed" + "any platform integration that connects to Tradovate" + el instructivo de NT8.
- Misma estrategia en varias cuentas propias: no hay prohibición (leído: la copia entre cuentas propias es libre). Lo prohibido es coincidir con cuentas de **otros** operadores y tener lados opuestos.
- Frase mal redactada a tener presente: "Account sharing occurs when a trader manages multiple accounts or allows another individual to trade on their behalf." (/14298337). Leída junto con el resto, apunta a manejar cuentas de terceros (I).

## 7. Precio de la Flex 50K hoy

| Concepto | Valor | Cita textual | URL | Tipo | Fecha |
|---|---|---|---|---|---|
| Precio de lista | $141,99 | tabla "$50,000 · Account Price $141.99 · First 2 Purchases $74.99 · 3 Purchases Onward $84.99" | /18732222 | P-ayuda | 2026-12-03 |
| Promoción | $74,99 las 2 primeras compras; $84,99 desde la tercera; **solo con cupón** | "Traders receive 47% discount for their first 2 purchases made using either official coupon or partner coupon. And from 3rd purchase onwards there will be 40% discount" · "Coupon Code: FNFLEX" | /15834431 | P-ayuda | 2026-10-26 |
| Ídem en precios | — | "The first two purchases made with the coupon get the best pricing: $74.99 at 50K" · "From the third purchase onward ... $84.99" | /17228899 | P-ayuda | 2026-11-24 |
| Sitio | $74,99 / $141,99 | "Start Flex from $74.99" · "SAVE UP TO 47% WITH CODE" "FNFLEX" | https://fundednext.com/futures/flex | P-sitio | sin fecha |
| Fecha de fin de la promoción | no publicada | (ni cuenta regresiva ni fecha en el sitio ni en el centro de ayuda) | — | NE | — |
| Reset | $82,99 | tabla "Flex 50K · Current Price $141.99 · Reset Price $82.99" | /17228852 | P-ayuda | 2026-11-05 |
| Reset: cuándo | en cualquier momento de la eval; ilimitados | "traders can reset their Challenge Account at any time, even without breaching" · "Resets are unlimited, up to the maximum allocation." | /17228852 y /17225812 | P-ayuda | 2026-11-05 / 09-30 |
| Activación | $0 | "No Monthly Subscription Fees" · "One-Time Fee Only" · "Free Transition: Moving from a Challenge to a FundedNext Account involves no additional cost." | /17225788 | P-ayuda | 2026-11-04 |
| Cuotas mensuales | ninguna | "there's no monthly subscription or activation fee" | /17225762 | P-ayuda | 2026-10-12 |
| Datos de mercado | incluidos (nivel 1) | "No additional platform fees. No data costs. No monthly subscriptions." | https://fundednext.com/general-rules/futures/trading-platforms | P-sitio | sin fecha |
| Nivel 2 | opcional, lo cobra Tradovate | "Level 2 market data subscription is not sold or managed by FundedNext. It is provided directly by Tradovate" | /17228875 | P-ayuda | 2026-09-30 |
| Reembolsos | no hay | "the fees are non-refundable under all circumstances." | /17225788 | P-ayuda | 2026-11-04 |
| **Cargo al cobrar (nuevo)** | hasta 3,5 % | "For Performance Rewards using each methods, a processing fee of up to 3.5% is also applied." | /17242085 | P-ayuda | 2026-12-04 |
| Comisión por contrato | sin cifra para MNQ | "Commission per trade = Number of Contracts × All-in Rate × 2"; único ejemplo: NQ "$2.88 per contract" por lado | /17230203 | P-ayuda | 2026-09-30 |

Contradicciones e inestabilidad del precio (todas primarias):
- La portada de futuros dice en sus preguntas frecuentes "Flex 50K starts at $69.99", y en la misma página la tarjeta de precio muestra $74,99 (https://fundednext.com/futures, P-sitio).
- El blog oficial del 2026-11-03 da lista $133,99 y "Discounted pricing of 47% off is available for the first five purchases" ($69,99). El centro de ayuda del 2026-11-24 / 12-03 da lista $141,99 y $74,99 solo las dos primeras. Inferencia (I): entre el 3 y el 24 de noviembre subió la lista y la promoción pasó de 5 compras a 2.
- El artículo oficial de la promoción anterior (código NEW55, $59,99) hoy devuelve 404 (/16146478). Solo lo vi en un resumen de buscador (terceros): "End: Until further notice".
- NE: si un reset cuenta como "compra" para el cupo de las dos primeras.

## 8. Tope de contratos y plan de escala

| Regla | Cita textual | URL | Tipo | Fecha |
|---|---|---|---|---|
| 3 minis / 30 micros | tabla "$50,000 · 3 e-mini / 30 micro e-mini" | /18732222 | P-ayuda | 2026-12-03 |
| Igual en eval y fondeada, sin escala | "It's fixed at account creation and does not increase with profit. Flex applies the same limits across the Challenge Account and the FundedNext Account." | /18732222 | P-ayuda | 2026-12-03 |
| Mezcla 1:10 | "1 e-mini = 10 micro e-mini" | /18732222 | P-ayuda | 2026-12-03 |
| Excederse no quiebra la cuenta | "only the excess contracts count as violations: profit from them is deducted, while losses still count." | /18732222 | P-ayuda | 2026-12-03 |
| Sitio | "3 Mini or 30 Micros for 50K" | https://fundednext.com/futures/flex | P-sitio | sin fecha |

La escala solo existe en la cuenta live (se duplica al trabar el piso; ver punto 4).

## 9. Consistencia, días, día que califica, retiros, reparto, plazo

| Regla | Cita textual | URL | Tipo | Fecha |
|---|---|---|---|---|
| Eval: 40 % del objetivo ($1.000 por día) | "Your profit on any single day cannot exceed 40% of your total profit target." · "Daily threshold: 40% × $2,500 = $1,000" | /18732222 | P-ayuda | 2026-12-03 |
| Pasarse no quiebra: sube el objetivo | "Required Total Profit = Highest Daily Profit ÷ 40%" · "If you earn $1,500 in a day: $1,500 ÷ 0.40 = $3,750. You would now need $3,750 total to pass, instead of $2,500." | /18732222 | P-ayuda | 2026-12-03 |
| Objetivo y piso | tabla "$50,000 · Profit Target $2,500 · Maximum Loss Limit $1,500" | /18732222 | P-ayuda | 2026-12-03 |
| Sin límite diario, sin plazo | "The Flex Challenge has no daily loss limit at any stage" · "There is no time limit" | /18732222 | P-ayuda | 2026-12-03 |
| El pase se valida al cierre del día | "your results are validated at the end of the trading day" | /17225772 | P-ayuda | 2026-09-30 |
| Fondeada: sin consistencia, sin colchón | "there is no Consistency Rule on the Flex FundedNext Account." · "The Flex FundedNext Account does not use a buffer rule." | /18732222 | P-ayuda | 2026-12-03 |
| Día que califica: $200; 5 antes de **cada** retiro | "Benchmark Days · 5 days of $200" · "You need at least 5 Benchmark Days before every withdrawal." | /18732222 | P-ayuda | 2026-12-03 |
| Ganancia mínima del ciclo | "Minimum Profit (current cycle) · $500" | /18732222 | P-ayuda | 2026-12-03 |
| Mínimo y tope de cada retiro | "Minimum Withdrawal · $250" · "Maximum Withdrawal · Up to 50% (max $1,500)" | /18732222 | P-ayuda | 2026-12-03 |
| Base del 50 % | "Flex FundedNext Account with a 95% Reward Share makes $3,000 growth and decides to withdraw $1,500 (the 50% amount ...). Account balance after withdrawal: $51,500" | /17242096 | P-ayuda | 2026-11-21 |
| Reparto | "You receive a 95% Reward Share of the requested Performance Reward" · "$1,500 × 95% = $1,425" | /18732222 y /17242096 | P-ayuda | 2026-12-03 / 11-21 |
| Plazo de pago | "Withdrawal requests are processed within 24 hours." · "FundedNext Futures adds $1000 to the Performance Reward" si se demora | /17242434 | P-ayuda | 2026-09-30 |
| La transferencia bancaria queda fuera de esa promesa | "Performance Reward requests submitted via Bank Transfer are not eligible for the FundedNext Brand Promise." | /17242085 | P-ayuda | 2026-12-04 |
| Cuándo se puede pedir | "placing a trade on the same day removes the transfer-to-wallet option for that day. So if you intend to request your Performance Reward, do it on a day when you haven't opened a new trade" | /18732222 | P-ayuda | 2026-12-03 |
| Otra redacción del mismo punto | "Once you've started trading on a given day, no withdrawal can be requested before the End of Day (EOD)." | /17242064 | P-ayuda | 2026-11-21 |
| Medios de cobro y topes | "USDT (ERC20, TRC20) (Minimum: $250, Maximum: $1,000)" · "RiseWorks (Minimum: $250, Maximum: Unlimited)" · "Card (Minimum: $250, Maximum: $3,000)" · "Bank Transfer (Minimum: $1,000, Maximum: $50,000)" | /17242085 | P-ayuda | 2026-12-04 |
| Inactividad | "breached after 30 consecutive calendar days of no trades" | /17228935 | P-ayuda | 2026-10-12 |
| Quiebre: se pierde la ganancia; la fondeada no se resetea | "Upon a breach, all accumulated profit is forfeited." · "A breached FundedNext Account cannot be reset." | /17230267 | P-ayuda | 2026-09-30 |

- Días mínimos en la eval: no hay un número publicado para Flex (NE). Inferido (I): al menos 3 días por la regla de 40 % (tope de $1.000 por día contra objetivo de $2.500). "There are no Benchmark Day requirements during the Challenge Phase" (/17230209, 2026-10-24).
- Las dos redacciones de "cuándo se puede pedir" no dicen lo mismo: una exige un día sin operar; la otra, esperar al cierre del día. NE cuál rige.
- Aritmética mía (I): retiro máximo neto = 1.500 × 95 % = 1.425; con el cargo de hasta 3,5 % el piso sería ~1.375 (si el cargo se aplica sobre lo que se paga; el texto no dice la base). Un retiro de 1.425 no entra en USDT/USDC (tope 1.000).

## 10. Cantidad de cuentas y países

| Regla | Cita textual | URL | Tipo | Fecha |
|---|---|---|---|---|
| Fondeadas activas: 5, por persona y por hogar | "You can hold up to 5 active FundedNext Accounts at any given moment, regardless of individual account sizes or models. This limit applies per user and per household." | /17225812 | P-ayuda | 2026-09-30 |
| Hogar = mismo domicilio o misma IP | "A household is defined as family members or multiple users who share the same residential address or IP address." | /17225812 | P-ayuda | 2026-09-30 |
| **El tope de 10 por mes es de fondeadas emitidas, no de compras** | "A maximum of 10 FundedNext Accounts can be issued to you within a calendar month." · "You can purchase as many Challenges as you want in a month." | /17225812 | P-ayuda | 2026-09-30 |
| Evals simultáneas: hasta $750.000 nominales (15 de 50K) | "Challenge Accounts: Up to $750,000 in total allocation at any one time." | /17225812 | P-ayuda | 2026-09-30 |
| Al pasar el tope, la fondeada queda en espera | "that account is placed in a pending state" hasta que se libera un lugar o cambia el mes | /17225772 | P-ayuda | 2026-09-30 |
| Los límites pueden cambiar | "Maximum allocation limits are subject to periodic review and may be adjusted at FundedNext's discretion." | /17225812 | P-ayuda | 2026-09-30 |
| **Comprar muchas evals para pasar por azar está prohibido** | "Account rolling is a high-risk practice in which multiple Challenge Accounts are purchased with the intention of quickly progressing to FundedNext Accounts" · "Violations may result in restrictions on purchasing new accounts or adjustments to the lifetime allocation limit." | /14298337 | P-ayuda | 2026-09-30 |
| Programa disciplinario: disparadores | "Losing trades that are significantly larger than average winning trades" · "Breaching multiple accounts within a short period" | /17230400 | P-ayuda | 2026-09-30 |
| Programa disciplinario: efectos | "Maximum Risk at a Time: Must not exceed 1% of the account's initial balance." · "cumulative maximum allocation limit of $50,000" · segunda infracción: reparto "50/50" | /17230400 | P-ayuda | 2026-09-30 |

**Países restringidos para comprar** (/17228971, P-ayuda, 2026-10-31), 51: Afghanistan; Albania; Antarctica; Antigua and Barbuda; Bangladesh; Belarus; Belize; Bouvet Island; Burkina Faso; Burundi; Cape Verde; Chad; Comoros; Congo; Cook Islands; Cuba; Côte d'Ivoire; Democratic Republic of the Congo; Djibouti; Eritrea; Fiji; Grenada; Guinea-Bissau; Iran; Iraq; Jordan; Laos; Lebanon; Lesotho; Libya; Malawi; Malaysia; Mali; Myanmar; North Korea; Palestinian Territory, Occupied; Russian Federation; Rwanda; Sierra Leone; Somalia; South Sudan; Sri Lanka; Sudan; Syria; Tajikistan; Timor-Leste; Tuvalu; Ukraine; Venezuela; Vietnam; Yemen.

**Países que pueden comprar y cobrar en simulado pero con revisión aparte al llegar a live** (misma página), 81: Algeria; Angola; Antarctica; Barbados; Benin; Bosnia & Herzegovina; Botswana; Bouvet Island; Bulgaria; Cameroon; Canada (except Ontario); Christmas Island; Clipperton Island; Cocos Islands; Coral Sea Islands; Croatia; Cyprus (North); Dhekelia; Dominica; Equatorial Guinea; Eritrea; Ethiopia; Falkland Islands; Fiji; French West Indies; Gabon; Gambia; Ghana; Guinea; Guyana; Haiti; Heard & McDonald Islands; Jamaica; Kazakhstan; Kenya; Kiribati; Kosovo; Macedonia; Malta; Mauritania; Mauritius; Mayotte; Micronesia; Monaco; Mongolia; Montenegro; Montserrat; Morocco; Mozambique; Namibia; Nauru; Nepal; Nicaragua; Niger; Nigeria; Northern Mariana Islands; Pakistan; Panama; Philippines; Qatar; Romania; Sao Tome & Principe; Senegal; Serbia; Seychelles; Slovenia; South Africa; St Vincent & Grenadines; Suriname; Svalbard & Jan Mayen; Tanzania; Togo; Trinidad & Tobago; Tunisia; Turkey; Turkmenistan; Uganda; Western Balkans; Western Sahara; Zambia; Zimbabwe.

Argentina no figura en ninguna de las dos listas ni en las de medios de cobro restringidos (transferencia bancaria, tarjeta), y aparece en la tabla de medios de pago locales ("Argentina · Argencard, Cabal, Cencosud, CMR Falabella, Nativa, Tarjeta Naranja", /17230110, 2026-09-30). Que esté habilitada es inferencia por ausencia (I).

---

## Dato lateral: consistencia de la eval de la Rapid Pro (era la otra duda del informe del 12)

- Centro de ayuda, 2026-12-03 (/18568699): "Is there a Consistency Rule in the Rapid Pro Challenge? No. The Consistency Rule does not apply during the Rapid Pro Challenge Account." · "Note: A 40% Consistency Rule does apply once you reach your Rapid Pro FundedNext Account."
- Sitio, página de reglas (trading-objectives): "Rapid Pro: FundedNext only".
- Sitio, página del producto (https://fundednext.com/futures/rapid): tabla de reglas "Consistency Rule" / "None" en la eval, pero una celda de la tabla comparativa dice "40% - Challenge only".
- Lectura: tres textos primarios dicen que no hay consistencia en la eval; queda una sola celda en contra, que además contradice a la misma página. Sigue siendo un conflicto primario formal.

---

## Qué cambia respecto de lo que usó la simulación (experimento 20)

Leído y coincide:
- Precio $74,99 ×2, $84,99 después, reset $82,99, lista $141,99; objetivo 2.500; piso EOD 1.500 que traba en 50.100; consistencia de 40 % con objetivo que crece; 30 micros; 5 días ≥ $200; ganancia de ciclo ≥ $500; 50 % hasta $1.500; mínimo $250; 95 %; sin consistencia en la fondeada; cuenta concluida al quinto retiro.
- El piso después del primer retiro: 50.100. Es la lectura principal del experimento.

Leído y distinto, o no modelado:
1. **Cargo de hasta 3,5 % sobre cada cobro** (centro de ayuda, 2026-12-04). No está en la simulación; baja el neto de cada retiro.
2. **El tope de 10 por mes es de fondeadas emitidas**, no de compras. La sección "Tope de FundedNext de 10 cuentas emitidas por mes" del experimento cuenta compras; con una plaza ese tope no ata. Lo que sí limita las compras es la regla de "account rolling" y el programa disciplinario, sin umbral numérico publicado.
3. **Pedir el retiro puede costar un día sin operar** (dos redacciones; ver punto 9). La simulación cobra el día del pedido.
4. **Cierre 15:10 CT** con cierre automático y sin noche: cualquier operación de la estrategia abierta después de las 16:10 ET no existe en esta cuenta.
5. **Noticias: sin restricción**; no hace falta modelar una ventana (salvo caer en el programa disciplinario).
6. **Micro-scalping**: 10 s, 30 % aviso, 40 % de la ganancia del ciclo; en la fondeada se descuenta esa ganancia, la cuenta no se cierra.
7. **El precio de promoción exige el cupón FNFLEX** y no tiene fecha de fin publicada; cambió en noviembre (inferido de blog contra centro de ayuda).
8. **Live**: 15 retiros en el perfil según el centro de ayuda; "five" según el sitio.

## Sigue sin encontrarse

- Fecha de fin de la promoción FNFLEX y si un reset consume una de las "dos primeras compras".
- Días mínimos explícitos en la eval de Flex.
- Qué pasa con la ganancia que queda al concluir la cuenta tras el quinto retiro.
- Base exacta y valor por medio de cobro del cargo "up to 3.5%".
- Comisión por lado de MNQ en estas cuentas (solo hay un ejemplo de NQ a $2,88).
- Umbrales numéricos de "account rolling" y del programa disciplinario; qué eventos y qué ventana cuentan como "high-impact" dentro de ese programa.
- Texto que nombre NinjaScript / estrategias de NT8 de escritorio de forma explícita; cualquier mención de Rithmic.
- Términos y condiciones contractuales de futuros (no los encontré en abierto; el acuerdo se firma en el panel al pasar).

## No accesible

- `fundednext.com` por descarga directa: 403 (se leyó con el extractor).
- `propfirmmatch.com/.../announcements`: 403 (terceros; se abandonó).
- `helpfutures.fundednext.com/en/articles/16146478` (promoción NEW55): 404.

## Artículos del centro de ayuda leídos (fecha de la página)

18732222 Flex (2026-12-03) · 18568699 Rapid Pro (2026-12-03) · 17242085 medios de cobro (2026-12-04) · 17228899 precios (2026-11-24) · 17242064 retiro (2026-11-21) · 17242096 reparto (2026-11-21) · 17230292 límites de pérdida (2026-11-21) · 17230194 contratos (2026-11-21) · 18513719 Straight-To-Live (2026-11-19) · 17228852 reset (2026-11-05) · 17225788 preguntas frecuentes (2026-11-04) · 17228971 países (2026-10-31) · 15834431 oferta Flex (2026-10-26) · 16522296 camino a live (2026-10-24) · 17230209 días que califican (2026-10-24) · 17230245 consistencia (2026-10-24) · 17225718 tipos de desafío (2026-10-13) · 17228935 inactividad (2026-10-12) · 17225762 cómo empezar (2026-10-12) · 14298337 estrategias prohibidas (2026-09-30) · 17230376 micro-scalping (2026-09-30) · 17230388 HFT (2026-09-30) · 17230319 copia (2026-09-30) · 17230362 límite de precio (2026-09-30) · 17225754 horarios (2026-09-30) · 17225732 plataformas (2026-09-30) · 17225812 cantidad de cuentas (2026-09-30) · 17225772 después de pasar (2026-09-30) · 17230267 quiebre (2026-09-30) · 17230400 programa disciplinario (2026-09-30) · 17242434 promesa de pago (2026-09-30) · 17228875 datos de mercado (2026-09-30) · 17230203 comisiones (2026-09-30) · 17230110 medios de pago (2026-09-30) · 17228926 tarjetas de claridad (2026-09-30) · 14284864 ingreso a NinjaTrader (2026-08-19) · 14878830 cómo pasar Flex, versión vieja (2026-06-24) · 14284453 datos en live (2026-04-08).

Páginas del sitio leídas: https://fundednext.com/futures · /futures/flex · /futures/rapid · /general-rules/futures/trading-objectives · /trading-platforms · /symbols-and-conditions · /what-is-allowed · /what-is-forbidden · /blog/fundednext-futures-flex-explained.
