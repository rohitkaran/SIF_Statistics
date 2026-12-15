# SIFintel Strategy Attribution — product specification

> Internal. Not served on sifintel.com (`functions/_middleware.js` 404s `/content/`).
> Owner: CEO, Lume Software Private Limited. Status: specification for the first build; nothing
> below exists in code yet except the returns-based split in `build_attribution.py`.

## 1. What the product is

Leased, single-tenant software for fund houses (SIF, mutual fund, PMS, AIF). The fund house sends its
own **trades**, **end-of-day portfolio snapshots** and **AUM/NAV**. We:

1. **Map every trade to a strategy** from a predefined, configurable taxonomy (with a confidence and
   an audit trail).
2. **Attribute the fund's return to those strategies** every day, and link the days into weekly,
   monthly, quarterly and since-inception views that add up exactly to the fund's NAV return.
3. **Decompose each strategy's P&L into its drivers**: market beta, sector, style, stock selection,
   option Greeks (delta, gamma, theta, vega, second order), futures basis and roll, rates curve
   (carry, roll-down, parallel shift, twist, butterfly), credit spread, costs and execution.
4. **Diagnose what each strategy could do better**, with evidence from the fund's own history and
   counterfactual replays ("had the calls been written 2% further out of the money…").

It is an internal analytics tool for the fund house. It does not give investment advice to
investors, rate funds, or publish anything about a client.

## 2. Inputs

### 2.1 From the fund house (daily, by an agreed cut-off after market close)

| Feed | Minimum fields | Typical source |
|---|---|---|
| **Trade blotter** | trade id, order id, parent/basket id, timestamp (to the second), instrument (ISIN / exchange symbol, expiry, strike, option type), side, quantity, price, brokerage, STT, stamp duty, exchange & SEBI fees, GST, broker, dealer / PM id, free-text order note or strategy tag if the OMS has one | OMS / EMS export, exchange drop copy |
| **EOD positions** | instrument, quantity, close price used for NAV, market value, accrued interest, lot-level cost (optional), margin posted, collateral | Fund accounting / custodian file |
| **Cash & AUM** | opening/closing cash by account, TREPS / T-bill sweep, subscriptions, redemptions, switch-ins/outs (with cut-off timing), dividend/IDCW paid, expense accruals (TER components), daily NAV per plan, net assets | Fund accountant / RTA |
| **Corporate actions** | dividends, splits, bonuses, rights, mergers, buybacks, open offers | Custodian |
| **Strategy master (once, then as it changes)** | the fund house's own strategy names, mandates, benchmarks per strategy, PM ownership, limits | Investment team |

Formats: CSV/XLSX over SFTP, or an HTTPS API; FIX drop copies optional. A per-client field-mapping
layer absorbs each OMS's naming so the core never changes.

### 2.2 What we source (market data)

- Exchange closes and intraday prices for cash and F&O (for decision/arrival prices), index levels
  (NIFTY 50, NIFTY Bank, Midcap, Smallcap, sector indices) and index constituent weights
  (licensed from the index provider for Brinson against a benchmark).
- Option chains and implied volatilities by strike and expiry (to build the volatility surface and
  re-price each option for Greek attribution).
- Risk-free and funding rates: TREPS, MIBOR, T-bill yields.
- Government securities curve (benchmark par/zero curve), corporate bond spreads by rating and tenor,
  valuation-agency prices for illiquid bonds.
- Commodity and REIT/InvIT prices for allocator funds.
- Sector/industry classification (AMFI / exchange) and a factor model (§5.2).

### 2.3 Data-quality gate (runs before any attribution)

- Positions(t-1) + trades(t) + corporate actions(t) must equal positions(t) for every instrument;
  breaks go to an exceptions queue and the day is marked provisional.
- Sum of position P&L + cash P&L + expenses must reconcile to the NAV return within a tolerance
  (e.g. 0.5 bp). The residual is always shown, never hidden.
- Prices used must match the NAV-striking prices; differences are reported as a pricing effect.

## 3. Strategy taxonomy (predefined, client-configurable)

Each strategy has an id, a family, the instruments it may use, a structural signature (used by the
mapper), a benchmark, and the attribution model that applies.

| Family | Strategy | Structural signature | Benchmark / hurdle |
|---|---|---|---|
| Equity directional | **Core long** | long cash equity without an offsetting derivative | scheme benchmark |
| | **Tactical / sector tilt** | short-holding-period long, sector-concentrated adds | sector index |
| | **Directional short** | short stock futures (or short calls/long puts) without a long in the same name | cash (short P&L vs zero) |
| Relative value | **Pair / sector-neutral** | long A + short B, same sector, entered together, beta- or value-matched | zero |
| | **Long-short basket** | long basket + short basket / index, factor-matched | zero |
| Hedging | **Index beta hedge** | short index futures sized against the long book's beta | cost vs drawdown saved |
| | **Protective put / collar** | long underlying + long put (+ short call) | unhedged position |
| | **Tail hedge** | far OTM index puts, small notional | insurance cost |
| Arbitrage & carry | **Cash–futures arbitrage** | long cash + short same-month future, equal quantity | TREPS + costs |
| | **Roll / calendar arbitrage** | near-month vs next-month futures spread | TREPS |
| | **Dividend / special-situation arbitrage** | positions around record dates, buybacks, open offers, mergers | deal spread |
| Options income | **Covered call / overwriting** | long stock + short call, quantity ≤ stock | the uncovered stock |
| | **Cash-secured / index put writing** | short puts with cash/collateral | risk-free |
| | **Short strangle / straddle / iron condor** | short call + short put (± wings), same expiry | zero |
| Volatility | **Long volatility / event straddles** | long call + long put around an event | zero |
| | **Calendar / skew trades** | same strike different expiries, or risk reversals | zero |
| Fixed income | **Duration (level)** | G-sec / SDL holdings and IRF positions changing portfolio duration | debt benchmark |
| | **Curve (steepener / flattener / butterfly)** | offsetting positions across tenors | zero |
| | **Roll-down carry** | holdings in the steep part of the curve held to roll | debt benchmark |
| | **Credit carry** | corporate bonds, CP, CD vs G-sec of same tenor | G-sec |
| | **Liquidity sleeve** | TREPS, T-bills, overnight | TREPS |
| Allocation | **Asset-allocation switches** | equity ↔ debt ↔ gold/silver ↔ REIT/InvIT moves (allocator funds) | strategic mix |
| Residual | **Cash & margin**, **Unmapped** | everything else; must trend to ~0 | — |

Clients rename, merge or add strategies; the signature rules are parameters, not code.

## 4. Trade-to-strategy mapping ("intelligent" mapping)

A trade is never mapped in isolation: the unit is a **lot**, and a lot can belong to one strategy
while another lot of the same stock belongs to another (e.g. 70% of a holding is core long, 30% is
the long leg of a cash–futures arbitrage).

Mapping runs as a cascade; the first layer that is confident wins, and every decision stores
`(layer, rule/model version, confidence, inputs, reviewer)`:

1. **Explicit tag.** The OMS order carries a strategy tag or a PM note matching a strategy → map.
   (We encourage clients to start tagging; tagged history also trains layer 4.)
2. **Structure rules on legs executed together** (same basket/parent id, or within a configurable
   window, e.g. 120 s, by the same dealer):
   - cash buy + same-expiry future sell, equal quantity, same underlying → *cash–futures arbitrage*;
   - long stock (existing or new) + short call, call quantity ≤ stock → *covered call*;
   - long stock + long put → *protective put*; + short call → *collar*;
   - short call + short put same expiry/underlying → *strangle/straddle*; with long wings → *iron condor*;
   - long name A + short name B, same sector, notional or beta matched within tolerance → *pair*;
   - near-month future close + next-month open, same quantity → *roll* of whichever strategy owned the
     near-month lot (the roll inherits the parent's mapping).
3. **Book-context rules** (no same-time partner):
   - short index futures whose notional moves with the long book's beta-weighted exposure → *index hedge*;
   - a trade that reduces/closes an existing lot inherits that lot's strategy (FIFO by default,
     configurable to the fund's tax-lot method);
   - buys in the days before a known event (results, AGM, record date, buyback window) in a
     name with an event flag → candidate *event / special situation*;
   - IRF or G-sec trades that move portfolio duration toward a target → *duration*; offsetting
     tenor trades → *curve*.
4. **Model layer** for what remains: a gradient-boosted classifier (interpretable features, per
   client) over instrument type, option delta/moneyness, tenor, holding-period so far, size vs book,
   correlation of the position with existing strategy sleeves, sector, time to events, dealer/PM id,
   time of day, and (optionally) an LLM reading free-text order notes. Outputs a probability per
   strategy.
5. **Human review.** Below a confidence threshold (start at 0.8) the trade goes to a review queue
   with the top-3 suggestions and the evidence. One click confirms; the decision is logged and fed
   back as a training label. Target: >95% auto-mapped after a month on a client's own history.

Re-mapping is versioned: if a mapping changes, every affected day is recomputed and both versions
are kept, so a past report can always be reproduced.

## 5. Attribution engine

### 5.1 Measurement and reconciliation

For each day *t* and strategy sleeve *s*:

```
P&L_s,t = Σ lots [ MV_end − MV_start − net trade cash ]      (mark-to-market + realised)
        + accruals (coupon, dividends, futures carry)         
        − explicit costs (brokerage, STT, stamp, exchange/SEBI fees, GST)
Contribution_s,t = P&L_s,t / AUM_base,t
AUM_base,t = AUM_close,t−1 + Σ flows_i × w_i   (w_i = fraction of the day the flow was invested;
                                                 default by cut-off rules)
Fund return_t  = Σ_s Contribution_s,t + cash/margin contribution − expenses_t + residual_t
```

The residual (pricing differences, timing, data breaks) is reported every day with its cause.

**Linking.** Daily contributions are linked into week/month/quarter/inception with the Cariño
log-linking coefficients, so multi-period contributions sum exactly to the compounded fund return
(no unexplained "interaction" bucket):

```
k_t = ln(1+R_t)/R_t,   k = ln(1+R)/R
Contribution_s,period = Σ_t (k_t / k) × Contribution_s,t
```

Every view (day/week/month/custom range) uses the same daily records, so they can never disagree.

### 5.2 Equity sleeves

- **Market and size:** regress sleeve returns on NIFTY 50, Midcap and Smallcap (rolling 60/120 days)
  → beta P&L vs residual. Report net and gross exposure, beta-adjusted exposure.
- **Factor attribution:** daily cross-sectional factor model on the NSE investable universe
  (market, size, value, momentum, quality, low-volatility, liquidity, sector). Sleeve P&L =
  Σ factor exposure × factor return + specific (stock-selection) P&L.
- **Brinson-Fachler vs the scheme benchmark** (possible here because we have daily holdings):
  allocation `(w_p,i − w_b,i)(R_b,i − R_b)`, selection `w_b,i (R_p,i − R_b,i)`, interaction
  `(w_p,i − w_b,i)(R_p,i − R_b,i)`, by sector, linked across days.
- **Trading effect:** P&L from trades on the day = (close − execution price) × signed quantity —
  separates "what we held" from "what we did today".
- **Position-level:** top/bottom contributors, hit rate, average win/loss, payoff ratio.

### 5.3 Futures

- **Delta P&L:** change in underlying × quantity × lot.
- **Basis P&L:** change in (future − spot) basis; for arbitrage this is the carry being earned as the
  basis converges to zero at expiry. Split into *locked carry* (entry basis amortised) and
  *basis noise* (mark-to-market swings that reverse by expiry).
- **Roll P&L:** cost or gain from rolling (near-month close vs next-month open, vs fair roll).
- **Financing:** implied annualised return of each arbitrage vs TREPS/MIBOR, net of costs and margin.

### 5.4 Options — Greek (Taylor) attribution

Each option is re-priced each day on our volatility surface (Black-76 on futures for index options,
with dividends for stock options; American-exercise adjustment not needed for European-style NSE
options). Day P&L is decomposed:

```
ΔV ≈ Δ·dS + ½Γ·dS² + Θ·dt + ν·dσ + ρ·dr + Vanna·dS·dσ + ½Volga·dσ² + residual
```

| Effect | What it measures | Typical reading |
|---|---|---|
| **Delta** | P&L from the underlying's move at the start-of-day hedge ratio | directional exposure taken through options |
| **Gamma** | convexity P&L from the size of the move (½Γ dS²) | short options lose on big moves; long options gain |
| **Theta** | time decay with spot and vol unchanged | the "income" of option writing; accelerates into expiry |
| **Vega** | change in implied volatility at the position's strike/expiry | event IV crush, VIX spikes |
| **Vanna / Volga** | second-order spot–vol and vol–vol effects | large on skewed, far-OTM or near-expiry books |
| **Skew / smile** | P&L from the surface reshaping vs a parallel vol move (sticky-strike vs sticky-delta decomposition) | put-skew steepening hurts short puts more than a parallel move |
| **Rho** | interest-rate sensitivity | small for short-dated options |
| **Expiry / pin** | settlement at expiry vs model, physical delivery effects for stock options | assignment surprises |
| **Residual** | higher-order terms, intraday path | monitored; large residual triggers a re-hedge-frequency review |

Aggregated per strategy, this answers the central question for every option strategy: **did theta
(or premium) earned exceed the gamma and vega given back?**

### 5.5 Fixed income — curve attribution

For each bond / SDL / T-bill / CP / CD / IRF, priced off the benchmark curve plus its spread:

```
ΔP/P ≈ carry (coupon accrual + pull-to-par)
     + roll-down (yield change from ageing along an unchanged curve)
     − Σ_k KRD_k · Δy_k            (curve move, decomposed below)
     + ½ C · (Δy)²                 (convexity)
     − SD · Δs                     (spread duration × spread change)
     + selection / residual (bond-specific richening/cheapening vs curve)
```

The curve move `Δy_k` across key tenors (1, 2, 3, 5, 7, 10, 14, 30y) is decomposed into
**shift** (parallel level), **twist** (slope; steepening/flattening around a pivot), and
**butterfly** (curvature; belly vs wings) — via PCA on the government curve or Nelson-Siegel level,
slope and curvature factors — so the report reads e.g. "+3.1 bp carry, +0.6 roll-down, −2.4 parallel
shift, +1.1 twist, −0.2 butterfly, +0.4 credit spread tightening".

### 5.6 Costs, execution and cash

- **Implementation shortfall** per order: decision price (order time) → arrival → execution VWAP
  → close; split into delay, market impact and opportunity cost (unfilled quantity).
- **Explicit costs** by type and broker; costs as a share of each strategy's gross P&L.
- **Cash drag:** average idle cash × (benchmark return − cash yield); margin blocked and what it earned.
- **Flow effects:** cost of investing subscriptions / funding redemptions (trading at a different
  price than NAV), by day.
- **Expenses:** TER accrual per day, so gross-of-fee and net-of-fee views both reconcile.

## 6. "What the strategy could do better" — diagnostics

Each diagnostic is computed from the fund's own data, states its evidence and size in bp, and where
possible is backed by a **counterfactual replay**: the same trades re-run with one rule changed on
the actual market data. Findings are analytics for the investment team, not instructions.

| Strategy | Diagnostic | Example finding / suggestion |
|---|---|---|
| **Covered call** | Theta + premium earned vs upside given back (short-call delta/gamma losses in rallies); assignment frequency; strike distance vs realised move | "Calls 2% OTM gave back 1.8× the premium in the last 3 months. Replay at 4% OTM: +22 bp/month." Strike by IV-rank; don't write through results week |
| **Short strangle / put writing** | Theta vs gamma ratio; P&L by IV percentile at entry; losses concentrated around events (results, RBI policy, budget, expiry week); realised vs implied vol (variance risk premium) | "Positions opened when IV rank < 30 earned 0.2× of those opened > 60." Skip low-IV entries; add wings (iron condor) when tail cost < x |
| **Index hedge** | Hedge effectiveness (variance reduction), beta drift between rebalances, cost of carry/roll, basis risk vs the long book | "Hedge ratio drifted to 0.62 vs target 0.8 during the rally; rebalancing weekly instead of monthly cuts tracking error by 30%." Futures vs puts depending on IV |
| **Protective puts / tail** | Insurance cost (theta) vs drawdown avoided; strike/expiry efficiency | Put spreads or longer-dated puts cost less per unit of drawdown saved |
| **Cash–futures arbitrage** | Realised annualised basis vs TREPS after costs; entries below the hurdle; roll timing; dividend leakage; margin drag | "18% of arbitrages entered below TREPS + costs." Entry threshold; roll earlier when the next-month basis is rich |
| **Pair / long-short** | Spread half-life, stop discipline, residual market beta in the pair (mis-sized legs), factor leakage | "Pairs carried a net beta of 0.3; beta-neutral sizing would have removed 40% of their volatility" |
| **Core long** | Brinson selection vs allocation; unintended factor tilts (momentum crowding); position sizing skill (do larger positions earn more?); entry timing (first-20-day excess return); exit discipline (performance of names after they were sold — the disposition effect) | "Names sold in the last 6 months went on to outperform by 4%." Review sell rules |
| **Directional short** | Squeeze losses, borrow/roll cost, short-exposure use vs the regulatory limit | Size shorts by liquidity; earlier stop on squeezes |
| **Duration / curve** | P&L from shift vs twist vs butterfly vs intended view; unintended key-rate exposure; roll-down captured vs available | "The curve view was right (twist +6 bp) but the parallel shift cost 11 bp: hedge level with IRF to isolate the curve trade." Position at the steepest roll-down tenors |
| **Credit carry** | Spread carry vs spread-widening losses; concentration by issuer/rating | Spread per unit of duration vs peers |
| **Allocation (allocator funds)** | Timing of each switch: return of the destination vs the source asset after the switch | Hit rate of switches; lag between signal and execution |
| **Execution (all)** | Shortfall by broker, algo, time of day, order size vs ADV | "Orders > 10% ADV paid 14 bp more; slicing over the day saves 6 bp" |
| **Cash** | Idle cash, margin efficiency | Sweep idle cash to TREPS/arbitrage |

Regulatory headroom (short exposure, derivative exposure, concentration) is shown next to each
strategy so suggestions never point outside the scheme's limits.

## 7. Outputs

- **Daily (by 9:00 next morning):** one-page P&L by strategy and driver, flagged anomalies, mapping
  review queue, reconciliation status.
- **Weekly:** linked attribution, Greek and curve summaries, diagnostics that changed.
- **Monthly / quarterly:** investment-committee pack (PDF + data), Brinson and factor reports,
  diagnostics with counterfactual replays, execution review.
- **Interactive app:** drill from fund → strategy → driver → position → trade, any date range.
- **API / data export:** every daily record, for the client's own BI or risk systems.

## 8. Architecture and deployment

- Single-tenant per client, hosted in an Indian cloud region (or the client's own VPC / on-premise);
  client data never mixed across tenants.
- Pipeline: ingest → validate/reconcile → map → price (surface, curve) → attribute → link → diagnose
  → publish. Idempotent per day; a re-run reproduces the same result from the same inputs + versions.
- Storage: columnar daily fact tables (lot × day × driver), versioned mappings and model parameters.
- Security: encryption at rest and in transit, SSO (SAML/OIDC), role-based access per fund/strategy,
  full audit log of mappings and overrides; built to support the client's obligations under SEBI's
  cybersecurity and cyber-resilience framework (to be confirmed with each client's CISO).

## 9. Onboarding and commercial model

- **Pilot (4–6 weeks):** one scheme, 6–12 months of history, parallel run reconciled to the fund's
  NAV; strategy taxonomy agreed with the PMs.
- **Lease:** annual licence per scheme (or by AUM band), onboarding fee, optional on-premise fee.
  Prices to be set by the company.
- **SLA:** daily outputs by an agreed time once inputs arrive; support hours; data-retention terms.

## 10. Build plan (suggested order)

1. Ingest + reconciliation gate + sleeve P&L + Cariño linking (equity and futures). *Useful alone.*
2. Mapping cascade layers 1–3 + review queue.
3. Options: surface construction from NSE chains, re-pricing, Greek attribution.
4. Fixed income: curve fitting, carry/roll-down, shift/twist/butterfly, spread.
5. Factor model + Brinson.
6. Diagnostics + counterfactual replay engine.
7. Model layer (layer 4) once a client has labelled history.
