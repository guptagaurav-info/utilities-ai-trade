# Are utilities still defensive? US utilities, tech stocks and Treasuries, 2003–2026

Since data-centre power demand became a market theme, utilities have been described as part of the AI trade. If they now move with technology stocks, they no longer protect an equity portfolio when technology falls. This project tests it on weekly total returns of the 50 most traded US utilities from January 2003 to November 2026, measuring betas to the S&P 500, to a technology tilt (Nasdaq-100 minus S&P 500) and to the 10-year Treasury before and after December 2022, and splitting independent power producers from regulated utilities. The design and pass marks were committed before any result (`PREREGISTRATION.md`, first commit).

## Results

- **The sector moved less with the market, not more.** Market beta fell from 0.89 (2015–Nov 2022) to 0.57 (Dec 2022–2026), Newey-West t of the difference −2.9; correlation with the S&P 500 fell from 0.69 to 0.36.
- **No technology link for the sector as a whole.** The beta to the technology tilt was −0.85 before and −0.83 after (t = 0.1). The Treasury beta fell from 0.98 to 0.71, short of the bar (t = −1.5).
- **The sell-off cushion widened.** In each era's worst 10% of S&P 500 weeks, utilities lost 3.3% vs 4.4% for the market in 2015–2022, and 0.7% vs 3.3% since December 2022 (fell in 57% of those weeks vs 90%); cushion +2.7 vs +1.1 points, t = +2.8 (opposite of H3).
- **The AI link sits in power producers.** Since December 2022 their technology beta was +0.57 vs −0.98 for regulated utilities (difference 1.55, t = 4.9; it was −0.75 in 2015–2022). They returned 196% to November 2026 vs 91% for SPY and 38% for regulated utilities, with a 53% fall from peak. In November 2026 they lost 7.1% while regulated utilities gained 2.9%.

Pre-registered hypotheses: **H1** Treasury beta falls, t < −2: **rejected** (t = −1.5). **H2** technology beta rises, t > 2: **rejected** (t = 0.1). **H3** sell-off cushion shrinks, t < −2: **rejected** (t = +2.8, opposite sign). **H4** power producers have a higher technology beta than regulated utilities since Dec 2022, t > 2: **holds** (t = 4.9).

![Betas by era](reports/figures/betas_by_era.png)

![Power producers vs regulated utilities](reports/figures/ipp_vs_regulated.png)

![Rolling correlations](reports/figures/rolling_corr.png)

## The commercial case

| Element | What it is |
|---|---|
| Who pays | Multi-asset and OCIO teams, defensive equity managers, wealth platforms building model portfolios, risk teams |
| The problem | "Defensive" sector labels hide sub-industry exposures that behave very differently |
| The product | Look-through factor exposure by sub-industry and era: market, tech tilt, rates, sell-off cushion |
| Proof | 1,248 weeks; design fixed in advance; power producers vs regulated split |
| Pricing logic | Illustrative: on a $100m utilities sleeve, a 20% power-producer weight added about 0.3 to its tech beta since Dec 2022 vs an all-regulated sleeve; $25–50k a year per team |
| Adoption risk | Sub-industry labels are coarse; small baskets are noisy |
| KPI | Share of "defensive" sleeves whose sell-off cushion survives a look-through test |

## Method

1. Data: the defeatbeta mirror's prices, dividends, company profiles and Treasury par curve, checksum-pinned (`make ingest`).
2. Weekly total returns, last close of each week to the next, plus dividends with ex-date in the week; weekly moves beyond ±60% and prices below $1 are dropped as bad prints.
3. Utilities index: US companies in the utilities sector; each week the 50 with the highest median daily dollar volume over the previous 13 weeks, equal weight. Sub-baskets: top 15 independent power producers; top 15 regulated electric, gas and water utilities.
4. Factors: SPY; TECH = QQQ − SPY; BOND = y/52 − 8·Δy on the 10-year par yield.
5. Tests: one regression with era dummies and factor interactions, Newey-West (4 lags); Welch t for the cushion; power producers minus regulated regressed on the factors.

Deviations from the pre-registration: (1) QQQ prices in the mirror end on 11 September 2026, so regressions using the tech tilt end there; a robustness check rebuilds the tilt from the 50 most traded US technology stocks (equal weight) minus SPY through November 2026: the tech beta change becomes +0.23 (t = 2.8) but stays negative at −0.13; (2) the ±60% weekly data guard was added before the first full run. A 4-week-return robustness check shows no reliable change in any beta.

```mermaid
flowchart LR
  A["Prices, dividends, profiles, Treasury par curve (sha256 pinned)"] --> B["Weekly total returns, Friday to Friday"]
  B --> C["Utilities index: 50 most traded US utilities, equal weight"]
  B --> D["Sub-baskets: power producers vs regulated utilities"]
  B --> E["Factors: S&P 500, tech tilt (QQQ minus SPY), 10-year Treasury"]
  C --> F["Betas by era"]
  E --> F
  C --> G["Cushion in worst 10% of market weeks"]
  D --> H["Power producers minus regulated: tech beta"]
  F --> I["Verdict: four tests fixed in advance"]
  G --> I
  H --> I
```

## Run it

```
pip install -r requirements.txt
make ingest     # downloads the four mirror files to data/raw and checks sha256
make run        # reports/metrics.json, weekly.csv and figures (about a minute)
make test
```

## Limits

- Survivorship: utilities that were acquired or delisted are under-represented.
- The power-producer basket averages seven names since December 2022 (including newer listings such as nuclear developers), so it is concentrated.
- The December 2022 break is a judgment fixed in advance; one AI cycle is a short sample (209 weeks).

## Sources

- defeatbeta Yahoo Finance mirror (prices, dividends, profiles, Treasury par curve): huggingface.co/datasets/defeatbeta/yahoo-finance-data, ODC-BY.
- Sweeney, R. J. and Warga, A. D. (1986). "The Pricing of Interest-Rate Risk: Evidence from the Stock Market." *Journal of Finance* 41(2), 393–410.
- Newey, W. K. and West, K. D. (1987). *Econometrica* 55(3), 703–708.

Independent research on public data, not investment advice. Analysis, code, charts and text were produced with AI assistance and reviewed by the author.
