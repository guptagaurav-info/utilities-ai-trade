# Architecture

```mermaid
flowchart LR
  A["Prices, dividends, profiles, Treasury par curve (sha256 pinned)"] --> B["Weekly total returns, Friday to Friday"]
  B --> C["Utilities index: 50 most traded US utilities, equal weight"]
  B --> D["Sub-baskets: power producers vs regulated utilities"]
  B --> E["Factors: S&P 500, tech tilt (QQQ minus SPY), 10-year Treasury"]
  C --> F["Betas by era: 2003-14, 2015-Nov 2022, Dec 2022-2026"]
  E --> F
  C --> G["Cushion in each era's worst 10% of market weeks"]
  D --> H["Power producers minus regulated: tech beta since Dec 2022"]
  E --> H
  F --> I["Verdict: four tests fixed in advance"]
  G --> I
  H --> I
```

- `uat/ingest.py` downloads and checks the four mirror files.
- `uat/panel.py` builds weekly total returns, the liquidity-ranked baskets and the factors.
- `uat/pipeline.py` runs the pre-registered tests and writes `reports/metrics.json`, `reports/weekly.csv` and the figures.
