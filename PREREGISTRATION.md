# Pre-registration: are utilities still defensive?

Committed before any result was computed (daily build, 4 Dec 2026).

## Question
Utilities have long been treated as the defensive, bond-like corner of the stock market. Since late 2022, power demand from AI data centres has made some utilities part of the AI trade. Have US utilities become less bond-like, more tied to technology stocks, and less protective in stock-market sell-offs? And is the change concentrated in independent power producers?

## Data (real, public, checksum-pinned)
defeatbeta Yahoo Finance mirror on Hugging Face (ODC-BY): `stock_prices.parquet` (sha256 ef14bb75…), `stock_dividend_events.parquet` (ce90a534…), `stock_profile.parquet` (62df8339…, sector, industry, country), `daily_treasury_yield.parquet` (b6bb1422…, US Treasury par curve).

## Construction
- Weekly total returns, Friday close to Friday close (last trading day of the week), price plus dividends with ex-date in the week.
- Utilities index: US companies with sector "Utilities". Each week, the 50 with the highest median daily dollar volume over the previous 13 weeks (at least 13 weeks of history), equal-weighted.
- Sub-baskets, same rule, top 15 by liquidity: independent power producers (industry "Utilities-Independent Power Producers"); regulated utilities (industries "Utilities-Regulated Electric", "-Regulated Gas", "-Regulated Water").
- Factors: SPY total return (market); TECH = QQQ total return minus SPY total return; BOND = 10-year par Treasury return approximated as y/52 − 8 × Δy.
- Eras fixed in advance: A Jan 2003 – Dec 2014; B Jan 2015 – Nov 2022; C Dec 2022 – Nov 2026 (from the public launch of ChatGPT, 30 Nov 2022).

## Model
Utility return = a + b_m·SPY + b_t·TECH + b_b·BOND + e, estimated by era (interaction terms in one regression for differences), Newey-West errors with 4 lags.

## Hypotheses
- H1: utilities became less bond-like: b_b in era C is lower than in era B, Newey-West t of the difference < −2.
- H2: utilities became tied to technology: b_t in era C is higher than in era B, t of the difference > 2.
- H3: utilities protect less in sell-offs: in each era's worst 10% of SPY weeks, the average utilities-minus-SPY return is smaller (less cushion) in era C than in era B, Welch t of the difference < −2.
- H4: the AI link sits in power producers: in era C, b_t of independent power producers exceeds b_t of regulated utilities, t of the difference > 2 (difference portfolio regressed on the same factors).

## Also reported (descriptive)
Rolling 52-week correlation of utilities with QQQ and with the bond factor; returns, volatility and drawdowns by era; full-sample and era-A betas; robustness with 4-week returns.

## What would change the conclusion
If H1–H3 fail, the "utilities are no longer defensive" story is not supported by the index as a whole. Any change after results will be listed in the README as a deviation.
