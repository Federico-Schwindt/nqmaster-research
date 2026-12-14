<!-- Relevamiento del 2026-12-12, armado por un agente de investigación leyendo las páginas de cada firma. Códigos de confianza: P = leído hoy en el sitio o centro de ayuda de la firma; S = solo terceros; I = página primaria sin etiquetar por plan (mapeo inferido); NF = no encontrado. Reemplaza a propfirms_2026-10-21.md como línea de base. Antes de pagar una cuenta, confirmá precio y reglas en el checkout. -->

# Futures prop-firm rules for an automated NT8 intraday NQ/MNQ strategy — accessed 2026-12-12

Read-only on the repo; nothing edited. All web searches used generic terms only.

**Confidence codes:** **P** = read today on the firm's own site or help center. **S** = third-party only. **I** = primary page read, but the numbers are not labelled by plan/size there and the mapping is inferred. **NF** = not found.

**Sites that refused the fetch (HTTP 403), not worked around:** lucidtrading.com (pricing), help.tradeify.co, apextraderfunding.com help center, support.takeprofittrader.com, bulenox.com/help, the Legends Trading knowledge base, the Funded Futures Network Zendesk. Their rows rely on search excerpts or third parties and are marked.

## 1. The three Lucid questions

1. **Flex 25K price: USD 89 is stale.** Lucid's help center confirms the price now depends on two checkout options (DLL on/off, consistency 40% or 50% add-on) but prints no prices. Two trackers agree on list prices (S, Nov–Dec 2026):

   | Flex 25K variant | List | With the usual 30% code |
   |---|---|---|
   | DLL on, 40% consistency (cheapest) | $76 | ~$53 |
   | DLL on, 50% add-on | ~$83 | ~$58 |
   | DLL off, 40% | $97 | ~$68 |
   | DLL off, 50% add-on | NF (my estimate ~$104) | NF (~$73) |

   Reset costs about the same as the discounted price (S). One older page still shows $93 list.
2. **Qualifying day on Flex 25K funded: USD 100.** The code is right and the "$150" in `docs/guia/reglas-prop.md` is wrong for the 25K. Lucid's "LucidFlex Payouts" article (P, dated 2026-07-28) gives $100 / $150 / $200 / $250 for 25K / 50K / 100K / 150K, with 5 profitable days, 50% of profit up to $1,000 / $2,000 / $2,500 / $3,000, minimum request $500, no buffer, 5 payouts then live.
3. **Same strategy on several own accounts: allowed in effect, though not stated in those words.**
   - "Automated trading systems and trade copiers are permitted." / "Traders are fully responsible for any software errors, malfunctions, or unintended outcomes." (P, "Other Trading Activities")
   - Limits per household (P, 2026-08-26): 5 active funded accounts across all plan types, 10 evaluation + funded combined, 5 LucidLive.
   - Only opposing positions across accounts are banned, including correlated instruments (P). No Lucid page addresses same-direction trading on your own accounts.

**Lucid changes since the repo's records (all P):**
- Flex evaluation consistency is now **40% by default**; 50% is a paid add-on (articles dated 2026-10-19/20). Minimum days: 3 with 40%, 2 with 50%. The repo models 50%.
- DLL on makes the evaluation cheaper, applies in eval and funded as a soft breach, and unlocks intraday "On Demand" payouts.
- The supported-platforms article (2026-10-12) lists NinjaTrader under "CQG supported platforms" with Tradovate and TradingView, not under Rithmic. Confirm the connection at checkout.
- Argentina is not on Lucid's restricted list (2026-10-08).

## 2. Automation and NinjaTrader 8 verdict

| Firm | Fully automated? | Clause or evidence | Same strategy on own accounts | NT8 | Conf. |
|---|---|---|---|---|---|
| Lucid Trading | Yes | "Automated trading systems and trade copiers are permitted." HFT banned; microscalping flag if >50% of profit from trades ≤5 s | Copiers permitted; opposing positions banned; 5 funded | Yes (see note above) | P |
| MyFundedFutures | Yes | "Traders may make use of automated trading strategies tailored to their own specific settings so long as these automated tools do not aim to exploit the favorable fills offered in the Simulated Environment." (2026-10-30) | "allows copy trading across all account types"; no copying between traders; hedging banned | Yes, NinjaTrader Desktop via the NinjaTrader connection (2026-08-24). Signature plans are Hyperprop-only | P |
| FundedNext Futures | Yes | "FundedNext Futures allows the use of automated trading systems, including Expert Advisors (EAs) and trading bots" (2026-04-09) | "Traders can freely copy trades between their own FundedNext Accounts." Also allowed with other firms if you own all accounts (2026-09-30) | Yes, NinjaTrader 8 desktop login (2026-08-19) | P |
| FTMO Futures | Yes | "Automated trading is permitted." HFT and latency arbitrage banned (page modified 2026-12-07) | "Copy trading across accounts registered to the same trader is permitted"; opposing positions across accounts banned | NinjaTrader listed; the login FAQ does not say "Desktop/8" explicitly | P |
| Bulenox | Yes, user-built only | Prior primary read 2026-10-16: "Only user-built tools intended solely for the account owner's personal use are permitted." Today the FAQ answers did not render | 5 Master-level accounts (P) | Rithmic; the "$100/month third-party API" question is still open | S today |
| The Trading Pit | Own EA (not re-verified) | Today's Futures Prime rules page only says "If you use a trade copier, you're responsible for it." and bans "executing multiple trades per second" | Copy between own accounts allowed | NinjaTrader listed on the futures page | P platform, automation unverified |
| Tradeify | Yes, but not in parallel with other firms | Search excerpt of its guidelines: sole owner of the bot; "using it across multiple firms is against Tradeify's policy" | Own accounts OK | Yes | S (help center 403) |
| TradeDay | Self-built only (implicit) | "Algos and Bots purchased from a third party and employed by the trader are forbidden." (last modified 2025-11-28) | "If multiple users are making the same trades, then all the accounts will be shut down" | Tradovate/NinjaTrader, Rithmic added Aug 2026 (S) | P / S |
| Legends Trading | Not documented | Third parties found no bot rule in its help center; knowledge base 403 today | NF | NinjaTrader and Rithmic logos on site | unverified |
| IQ Capital (new) | Reported yes | Dec-1 terms reportedly allow bots "you own or are licensed to use", source code may be requested | 5 accounts (S) | On NinjaTrader's partner list | S |
| Apex Trader Funding | No (unchanged) | Page 403 today; third parties still report no automation or algorithms | — | — | S |
| Topstep | No NT8 (unchanged) | "TopstepX™ is the only available trading platform." (2026-07-20) | — | No | P |
| Take Profit Trader | No (unchanged) | Page 403; third parties quote policy #1 "No Trading Bots or Algos" | — | — | S |
| Alpha Futures | No | "The use of AI, bots, and other automated trading mechanisms is strictly prohibited across all account types." | — | — | P |
| Phidias | No | "The use of robots, fully automated trading algorithms, or any other form of automated trading is not permitted." | — | — | P |
| Top One Futures | No | "we do not allow the use of Expert Advisors (EAs) or Bots on our accounts." (2026-10-01) | — | — | P |
| Blue Guardian Futures | No | "Fully automated systems, AI and bots are not allowed on any account." (updated 2026-12-10) | — | — | P |
| Elite Trader Funding | Only with written approval | "Automated trading that is not expressly authorized in writing by ETF ... does not count as Genuine Activity." VPS/VPN restricted, 10-second minimum hold | — | — | P |
| Earn2Trade | Unclear | No bot rule; prohibits "Utilizing software, artificial intelligence, or ultra-fast data entry techniques" for unfair advantage | — | — | P |
| Funded Futures Network | Unresolved | Page 403 | — | — | — |
| Funded Futures Family | No | Help article now 404; third parties say bots prohibited | — | — | S |
| DayTraders.com | Unverified | Site names only ArcTrader (browser) and "compatible with Rithmic accounts"; no automation statement; third parties conflict | — | NinjaTrader not mentioned | P site |
| Goat Funded Futures | Unverified | Third parties contradict each other | — | — | S |

**Usable today:** Lucid, MFFU, FundedNext, FTMO Futures, Bulenox. The Trading Pit, Legends and IQ Capital need written confirmation first.

**News trading:** Lucid Flex/Pro allow it. MFFU bans positions and resting orders ±2 minutes around Tier 1 releases in Rapid sim-funded; Builder and all evals are exempt (P, 2026-08-31). FTMO allows it but lists "News-Event Concentration" as a prohibited pattern. FundedNext: NF beyond no trading within 2% of CME price limits.

**Argentina:** not on the restricted lists of Lucid, MFFU (2026-10-14), FundedNext (2026-10-31) or FTMO (2026-09-13).

## 3. Rule tables

### 3.1 Lucid Trading
One-time fee, $0 activation, 90/10, EOD trailing drawdown that locks at start + $100. Rules P; prices S.

| Account | List price (DLL on / off) | Target | Drawdown, lock | DLL | Eval consistency | Min days | Max size | Funded payout rules |
|---|---|---|---|---|---|---|---|---|
| Flex 25K | $76 / $97 | 1,250 | 1,000, locks 25,100 once balance passes 26,100 | optional, $600 (S) | 40% (50% add-on) | 3 (2) | 20 micros; funded 10 until $1,000 profit, then 20 | 5 days ≥ $100; 50% of profit up to $1,000; min $500; no buffer, no consistency; 5 payouts then live |
| Flex 50K | $127 / $177 | 3,000 | 2,000, locks 50,100 | optional, $1,200 (S) | 40% (50%) | 3 (2) | 40 micros; funded 20→30→40 at $1,000 / $2,000 | 5 days ≥ $150; 50% up to $2,000; min $500 |
| Flex 150K | $323 / $379 | 9,000 | 4,500, locks 150,100 | optional, $2,700 (S) | 40% (50%) | 3 (2) | 100 micros; funded 40→100 | 5 days ≥ $250; 50% up to $3,000 |
| Pro 25K | $116 / $137 | 1,250 | 1,000 | help table says none; trackers sell a DLL variant (conflict) | none | 1 | 20 micros | Buffer 26,100; 40% consistency per cycle; cycle profit ≥ $250; min $500; cap $1,000 first, $1,500 later |
| Pro 50K | $180 / $223 | 3,000 | 2,000 | $1,200 | none | 1 | 40 micros | Buffer 52,100; 40%; cycle profit ≥ $500; cap $2,000 first, $2,500 later |
| Direct 25K (instant) | $329 | — | 1,000 | none | — | — | 20 micros | Payout objectives NF; "No simulated payout caps" |

NinjaTrader's partner page lists code NINJAPROP: 50% off two evals for new users.

### 3.2 MyFundedFutures
One-time fee since 2026-08-25, $0 activation, 7-day inactivity rule, reset price NF. Code CLUB: 40% off always, 50% off the first eval (P homepage banner). Rules P; per-size prices S (tracker, Oct–Nov 2026); the homepage confirms the 50K figures ("$165 / $275" Rapid EOD, "$125 / $209" Rapid, "$92 / $153" Builder).

| Account | List (no DLL / with DLL) | Target | Eval drawdown | Eval consistency | Min days | Max size | Funded stage |
|---|---|---|---|---|---|---|---|
| Rapid EOD 25K | $162 / $145 (DLL $500 soft) | 1,500 | 1,000 EOD | 30% | 4 | 20 micros | $0 start; EOD trailing 1,000, locks at +$100; buffer $1,100 realized; later payouts after $250 net; min $500; no cap; daily; 90/10; no consistency; max 3 |
| Rapid EOD 50K | $275 / $200 (DLL $1,000) | 3,000 | 2,000 EOD | 30% | 4 | 30 micros | Same; buffer $2,100; $500 net between payouts; max 3 |
| Rapid 25K | $145 / $100 (DLL $500) | 1,500 | 1,000 EOD, locks 25,100 | 50% | 2 | 30 micros | **Intraday** trailing 1,000; buffer $1,100; daily from 24 h after first trade; min $500; 90/10 |
| Rapid 50K | $209 / $150 (DLL $1,000) | 3,000 | 2,000 EOD | 50% | 2 | 40 micros for purchases since 2026-12-08 (was 50) | Intraday trailing 2,000; buffer $2,100 |
| **Rapid 100K** | $356 / $250 (DLL $1,750) | 6,000 | 3,000 EOD | 50% | 2 | 8 minis / 80 micros | **Intraday** trailing $3,000 from the equity high-water mark, locks at +$100; buffer $3,100 realized; daily, first payout 24 h after first trade; min $500; cap not stated; 90/10; no consistency |
| **Rapid 150K** | $463 / $359 (DLL $2,500) | 9,000 | 4,500 EOD | 50% | 2 | 10 minis / 100 micros | Intraday trailing $4,500, locks at +$100; buffer $4,600; otherwise as 100K |
| Builder 25K | $105 | 1,500 | 1,000 EOD, locks start + 100 | none | 1 | 20 micros | Soft DLL $600; 80/20; requests from 48 h after first trade; buffer $1,100 plus $250 net; 2 qualifying days per cycle (minimum per day NF); 50% consistency per cycle; min $250, max $1,000; 5 payouts then live; max 2; Tier 1 news allowed |
| Builder 50K | $153 | 3,000 | 2,000 EOD (1,500 add-on) | none | 1 | 40 micros | Soft DLL $1,000; buffer $2,100 plus $500; 2 days; 50%; $500–$2,000; 80/20; 5 payouts; max 1 |

**Rapid 100K / 150K notes:**
- There is **no Rapid EOD above 50K**. The 100K and 150K funded stage trails intraday on equity, unlike the 50K EOD plan modelled today.
- With the 40% code: 100K $213.60 (no DLL) / $150 (DLL); 150K $277.80 / $215.40. First-eval 50%: $178 / $125 and $231.50 / $179.50 (S).
- Funded-account limit: holding any 100K or 150K sim-funded account caps the total at 3 active sim-funded accounts across all sizes and plans (P, 2026-09-04). The newer rule "as many as 3 sim funded non DLL plans" and 5 DLL plans (effective 2026-12-08) is printed in the 25K/50K articles only; how the two combine is not stated.
- Later-payout unlock amount and payout cap for 100K/150K: not stated. A tracker says no cap.
- Live trigger for all Rapid sizes: $10,000 net profit in one day (excess forfeited) or a discretionary review; sim accounts go dormant (P, 2026-09-08).
- Up to 10 active evaluations (P).

Other MFFU products: Signature 5K/10K/20K ($75 / $140 / $280, static drawdown, Hyperprop only) and Studio Instant #004/#005 (opened 2026-12-09, $195 / $395, HyperProp or Tradovate, only for traders who passed an MFFU eval in the last 12 months). Not NT8 candidates.

### 3.3 FundedNext Futures
One-time fee, no activation fee listed, 90% split unless noted, EOD trailing drawdown locking at start + $100. **Every account "concludes" after the 5th reward.** All P (help center, modified 2026-11-23 to 2026-12-03).

| Account | Price: first / repeat / base | Target | Drawdown | DLL | Challenge consistency | Max size | Funded stage |
|---|---|---|---|---|---|---|---|
| Rapid Pro 25K | $64.99 / $74.99 / $125.99. **With DLL add-on $44.99 / $54.99.** Reset $72.99 ($52.99 with DLL) | 1,500 | 1,000 | none; add-on $500 soft | none per help center (fundednext.com says 40%: conflict) | 20 micros | Reward every 3 days; cycle profit ≥ $500; 40% consistency (so ≥ 3 days); min $250; cap $600 for rewards 1–3, $850 for 4–5; no buffer |
| Rapid Daily 25K | $64.99 / $74.99 | 1,500 | 1,000 | $500 soft | none | 20 micros | Buffer: EOD balance 26,100; daily; cycle profit ≥ $500; min $250; caps $600 / $850; no consistency |
| Rapid Pro 50K | $149.99 / $174.99 / $299.99. DLL add-on $109.99 / $134.99. Reset $172.99 | 3,000 | 2,000 | add-on $1,000 | none | 40 micros | As 25K; caps $1,000 / $1,250 |
| Rapid Daily 50K | $149.99 / $179.99 | 3,000 | 2,000 | $1,000 | none | 40 micros | Buffer 52,100; caps $1,000 / $1,250 |
| Flex 50K | $74.99 (first two) / $84.99 / $141.99. Reset $82.99 | 2,500 | 1,500 | none | 40% of target; a bigger day raises the target | 30 micros | **95% split**; 5 benchmark days ≥ $200; cycle profit ≥ $500; 50% of profit up to $1,500; min $250; no consistency |
| Direct 50K (instant) | $144.99 / $169.99 / $284.99 | — | 2,000 | $1,000 soft | 20% perpetual | 30 micros | Buffer $2,100; min $800, cap $1,200; one trade per week required |

- Limits: 5 active funded accounts per household, 10 issued per month, $750K challenge allocation (P, 2026-09-30).
- Other rules: trades under 10 seconds are monitored (warning at 30% of profitable trades, consequences at 40%).
- fundednext.com shows different Rapid 25K prices ($79.99 / $99.99) from the help center.

### 3.4 FTMO Futures
Monthly subscription, no activation fee; the subscription is cancelled when the evaluation is passed. Sizes 50K / 100K / 150K in two programs. 90/10. EOD trailing drawdown on equity that locks at the initial capital.

**Caveat:** the Trading Objectives page prints every number but does not label blocks by program and size. The mapping below follows block order, FTMO's "how it works" page (Growth = 40% consistency, 4 qualifying days, paid every 4 days; Pro = 50%, 5 days, hard DLL) and third-party tables. Treat it as **I** until checked in the FTMO configurator, which is behind a login.

| Account | Fee per month (reset) | Target | Drawdown | DLL eval / funded | Eval consistency | Max contracts | Sim-funded payout |
|---|---|---|---|---|---|---|---|
| **Growth 50K** | $119 ($109) | 3,000 | 2,000 EOD | none / $1,000 soft | 40%; breaching it does not fail, you keep trading | Eval 5 minis / 50 micros. Funded: 20 micros below $1,000 profit, 30 to $1,999, 50 from $2,000 | 4 qualifying days ≥ $150; up to 50% of profit above initial capital; cap $2,500; **min $20**; at least 50% of the request must be new profit in the cycle; no buffer; no consistency |
| Growth 100K | $169 ($159) | 6,000 | 3,000 | none / $2,000 soft | 40% | 10; funded 4→10 | 4 days ≥ $300; 50%; cap $3,000 |
| Growth 150K | $229 ($219) | 9,000 | 4,500 | none / $3,000 soft | 40% | 15; funded 6→15 | 4 days ≥ $450; 50%; cap $4,000 |
| Pro 50K | $139 ($129) | 3,000 | 3,000 | $1,000 **hard** in both phases | 50% | 5 | 5 days ≥ $200; 100% of profit; cap $5,000 |
| Pro 100K / 150K | $199 / $269 ($189 / $259) | 6,000 / 9,000 | 4,500 / 6,000 | $1,500 / $2,000 hard | 50% | 10 / 15 | 5 days ≥ $300 / $500; 100%; cap $6,000 / $8,000 |

Confirmed on labelled primary pages:
- Billing: "recurring monthly subscription, not a one-time fee"; a breached evaluation is replaced on the next billing date, or you pay the reset fee.
- Growth has no DLL in evaluation and a soft one when funded; Growth pays up to 50% of available profit per cycle; payout cap "starting at $2,500"; "Get paid every 4 days".
- Sim-funded accounts have no profit target or consistency rule. Minimum payout $20.
- Up to 3 sim-funded accounts shared across Growth and Pro; evaluations unlimited; Live Funded by invitation only.
- "You must not carry any open position or active resting order past the end of the permitted trading day."
- News trading allowed "during any phase"; VPS/VPN allowed.
- Platforms: NinjaTrader, Tradovate, TradingView, "share the same login credentials".
- Not found: minimum trading days, what happens to the drawdown after a payout, any flat-by time.
- NinjaTrader's partner page lists code NINJA30: 30% off either 50K plan.

**On "far faster to first payout than Lucid Flex 25K":** the funded gate is lighter. FTMO Growth 50K needs 4 days ≥ $150 and has no $500 minimum, so about $600 of profit can already pay roughly $270 net. Lucid Flex 25K needs 5 days ≥ $100 and $1,000 of profit for a $450 net payout. But the evaluation is a 50K (target 3,000 against a 2,000 drawdown, 40% consistency, so at least 3 days) on a $119 monthly bill. End-to-end speed needs the simulation; I could only confirm the gate, not the total time.

### 3.5 Bulenox
Since 2026-08-17: one-time fee valid 30 days, no subscription, two new products, 5 Master-level accounts in total (was 11). Prices of the original accounts P; everything else S.

| Account | Price | Target | Drawdown | Activation | Funded stage |
|---|---|---|---|---|---|
| Qualification 25K | $145 (P) | 1,500 | up to 1,500; choose intraday trailing, or EOD with DLL and scaling | $143 | 10 trading days per payout; 40% consistency; reserve $1,600; min $1,000; cap $1,000 for payouts 1–3; weekly; 100% of first $10K then 90/10; reset $78 |
| Qualification 50K | $175 (P) | 3,000 | up to 2,500 | $148 | Reserve $2,600; cap $1,500 |
| Momentum 25K | $94 list (~$52 with launch code) | 1,500 | 1,000 trailing, stops at start + $100; DLL $600 on the EOD option | free | 5 qualifying days ≥ $100; minimum balance 26,500; 35% consistency; cap $1,000; min $500; daily |
| Momentum 50K | $143 list | 3,000 | 2,250 | free | 5 days ≥ $150; minimum balance 53,000; caps $1,500 → $3,000; min $1,000 |
| Fast Track 25K (instant) | $338 list (~$186–203) | first payout needs $1,500 profit | 1,000 | included | No minimum days; consistency 20% / 25% / 30% by payout; cap $1,000, min $1,000 |

### 3.6 Others
- **The Trading Pit, Futures Prime 50K** (P): $99 one-time, activation "$129" shown as $0, 30-day window, reset $79. Target 3,000; drawdown 2,000 EOD; daily pause $1,000 in the challenge only; 50 micros. Funded: 80%; 5 profitable days ≥ $150; one request every 7 days; 50% of profit up to $2,000. Consistency not on the product page (third parties say 40% of target).
- **Legends Trading** (P site): one-time 25K at $99 list ($64.35 with the current code). Target 1,500; EOD drawdown 1,250; 40% consistency; 20 micros; no DLL; payouts up to twice a month; 90/10. Monthly plans carry a $99–$199 activation fee.
- **Tradeify**: Select 50K list $165, reset $109 (S excerpt of its pricing article). Eval 3,000 / 2,000 EOD / 40% / 3 days; Select Flex funded = 5 winning days, no consistency, 90%. The official site's price cards show the same "$359 / $251" for every size, so they are unusable. Banner code DEC, 30% off to 31 Dec.
- **TradeDay**: monthly subscription, roughly $125–375 list (S). Not suited to a $1,000 start.
- **IQ Capital**: 25K Rapid $79 and 25K Flex $95 after "80% off" (S, 2026-11-29). Target 1,500, drawdown 1,000, 10 micros.

## 4. Shortlist: earliest first payout with ~USD 1,000

Sizing constraint behind the ranking: a typical losing day of about −$400 per MNQ contract means a 25K account with a 1,000 drawdown carries one MNQ. At that size the $500–$600 soft DLL variants rarely bind and are the cheapest versions, so simulate those and model the DLL as an intraday stop for the day.

1. **FundedNext Rapid Pro 25K with DLL add-on.** $44.99 first purchase, $54.99 after, reset $52.99: roughly 18 attempts from $1,000. Target 1,500, no minimum days. Lightest funded gate found: no buffer, $500 cycle profit, 3 or more days under the 40% rule, request every 3 days. Bots and own-account copying are explicitly allowed. Limits: first payout capped at $600 ($540 net); the account ends after 5 rewards (about $3,150 net maximum); 10-second scalping monitor.
2. **Lucid Flex 25K, DLL on** (current baseline, re-priced). $76 list, about $53 with a code. Update the model to 40% evaluation consistency, or price the 50% add-on. Gate: 5 days ≥ $100 and $1,000 profit for a $450 net payout.
3. **FTMO Futures Growth 50K.** $119 per month. Gate: 4 days ≥ $150, minimum payout $20, no buffer, 50% of profit up to $2,500, 20 micros from day one. Costs: monthly billing while the evaluation runs, a 3,000 target, a 3-account ceiling. Confirm the size mapping before trusting the result.
4. **MFFU Builder 25K.** $105 list, $63 with CLUB, $52.50 first eval. No evaluation consistency, one-day pass possible, Tier 1 news allowed. Funded: 2 qualifying days and requests from 48 hours, but $1,350 of profit is needed first, the split is 80/20, there is a 50% cycle consistency rule and a 2-account cap.
5. **MFFU Rapid EOD 25K with DLL.** $145 list, $87 with CLUB, $72.50 first eval. It is the 25K sibling of the plan already modelled: same code path, no payout cap, 90/10. Slower gate: 4 evaluation days at 30% consistency, then $1,600 profit. Alternative for this slot: FundedNext Flex 50K ($74.99, 95% split, 5 days ≥ $200, 50% up to $1,500).

Not worth a slot yet: Bulenox Momentum 25K (26,500 minimum balance, third-party rules only), Trading Pit Prime 50K (automation unconfirmed), every instant-funding product (buffers or 20% consistency delay the first payout and they cost $145–$340).

## 5. What changed recently, or differs from the repo

- **Lucid:** Flex evaluation consistency 40% default; DLL-dependent pricing; On Demand payouts; NinjaTrader listed under CQG.
- **MFFU:** Rapid EOD 50K without DLL is now $275 list ($165 with CLUB), against $157 recorded. DLL variants are new. From 2026-12-08: Rapid 50K capped at 40 micros for new purchases, and 3 non-DLL or 5 DLL sim-funded accounts. Pro is one account per size since 2026-11-23. Builder now runs 25K–150K with a soft DLL. Signature and Studio Instant are new.
- **FundedNext:** Rapid reward caps are now $600/$850 (25K) and $1,000/$1,250 (50K), against the flat $1,200 recorded. Rapid Pro 25K is $64.99, or $44.99 with DLL. Flex 50K is now documented on the help center (95% split).
- **FTMO Futures:** the forbidden-practices page (2026-12-07) now states outright that automation and own-account copying are permitted.
- **Bulenox:** subscription dropped, Fast Track and Momentum added, 5-account cap.
- **Trading Pit:** Prime 50K is $99 with the activation fee waived.
- **Apex, Topstep, Take Profit Trader:** no sign of a policy change.

## 6. Not verified from a primary source

- All Lucid prices and Flex DLL amounts; whether the Pro 25K DLL variant exists.
- MFFU per-size prices other than the 50K figures on the homepage; reset prices; Rapid 100K/150K payout cap and funded-account limit after 2026-12-08; Builder qualifying-day minimum.
- FTMO per-size mapping of fees, qualifying-day amounts and caps; whether "NinjaTrader" means the NT8 desktop.
- FundedNext: Rapid Pro challenge consistency (help center and website disagree), news policy, flat-by time.
- Bulenox: bot clause (not re-read today), all Momentum, Fast Track and Master payout numbers, activation fees.
- Tradeify: everything except the banner. Legends, Trading Pit, IQ Capital: automation policy. Apex and Take Profit Trader: clause text.

## 7. Sources (all accessed 2026-12-12)

- **Lucid:** https://support.lucidtrading.com/en/articles/12945796-lucidflex-payouts · /12945790-lucidflex-evaluation-account · /16226050-lucidflex-customization · /12945795-lucidflex-funded-account · /12945815-lucidflex-drawdown · /12945808-lucidflex-scaling-plan · /12890029-lucidpro-evaluation-account · /12890092-lucidpro-payouts · /12890148-luciddirect-funded-account · /11404617-maximum-number-of-accounts · /11404728-other-trading-activities · /11404734-prohibited-hedging · /11404742-prohibited-microscalping · /11404636-restricted-countries · /11404614-lucid-trading-supported-platforms. Prices: https://pipback.com/firms/lucid-trading/accounts/flex · https://saveonpropfirms.com/prop-firms/lucid-trading/accounts
- **MFFU:** https://myfundedfutures.com/ · https://help.myfundedfutures.com/en/articles/16158363 · /16727601 · /18337038 · /14116402 · /13134709 · /13286542 · /13286582 · /17036130 · /14290805 · /13745661 · /8444599 · /10771500 · /8230009 · /16498635 · /13134718 · /16596524 · /8229993 · /10082979 · /18543937 · /18925761. Prices: https://pipback.com/firms/myfundedfutures/accounts/rapid · /rapid-eod · /builder · https://pipback.com/news/myfundedfutures-adds-an-optional-daily-loss-limit-to-rapid-plans
- **FundedNext:** https://helpfutures.fundednext.com/en/articles/18568699 · /18568768 · /18732222 · /17430065 · /17228899 · /17225812 · /14298560 · /17230319 · /14298337 · /17228971 · /14284864 · /17225732 · https://fundednext.com/general-rules/futures/trading-objectives · https://fundednext.com/futures/rapid
- **FTMO Futures:** https://ftmo.com/en/futures/ · /trading-objectives-and-rules · /how-it-works/ · /forbidden-trading-practices/ · /faq/how-do-the-growth-and-pro-products-differ/ · /faq/ftr-which-instruments-can-i-trade-and-what-strategies-am-i-allowed-to-use/ · /faq/ftr-which-platforms-can-i-use-for-trading/ · /faq/how-do-i-log-in-to-ninjatrader/ · /faq/who-can-join-ftmo-futures/ · /faq/who-is-eligible-for-a-live-funded-account/ · /faq/how-does-the-payment-for-the-evaluation-work-is-it-one-time-fee-or-a-subscription/ · /faq/ftr-how-many-accounts-can-i-have/ · /faq/ftr-can-i-trade-news/ · /faq/ftr-can-i-travel-or-use-vpn-vps/ · /faq/how-do-i-withdraw-my-payout-from-a-sim-funded-account/
- **Bulenox:** https://bulenox.com/accounts-pricing · https://bulenox.com/ · https://www.eltraderfinanciado.com/en/news/bulenox/bulenox-launches-fast-track-momentum-august-2026 · https://www.quantvps.com/prop-firms/bulenox/payouts
- **Others:** https://www.thetradingpit.com/futures · https://thelegendstrading.com/ · https://tradeify.co/ · https://tradeday.freshdesk.com/en/support/solutions/articles/103000085101 · https://help.topstep.com/en/articles/8284199-new-to-topstep-start-here · https://help.alpha-futures.com/en/articles/9508585 · https://phidiaspropfirm.com/rules · https://help.toponefutures.com/en/articles/10907920 · https://blueguardian.com/faq/articles/18426719-prohibited-trading-strategies · https://elitetraderfunding.app/terms-of-service · https://help.earn2trade.com/en/articles/9286647 · https://daytraders.com/ · https://prop.ninjatrader.com/find-a-prop-firm/ · https://thegodfunded.com/en/news/iq-capital-launches-25k-rapid-and-flex-tightens-the-futures-core-drawdown-and-pays-through-rise/

Relevant repo files: `/home/user/nqmaster-research/.claude/skills/prop-rules/SKILL.md`, `/home/user/nqmaster-research/docs/guia/reglas-prop.md` (line 31 carries the wrong $150 for Flex 25K), `/home/user/nqmaster-research/docs/ESTADO.md` (line 244, the open Lucid question), `/home/user/nqmaster-research/research/mine/propfirms_2026-10-21.md` (previous survey used as the baseline).
