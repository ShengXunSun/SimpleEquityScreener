# Layer 4 Reference: 20 Detailed Sector Archetypes & Metric Adapters

Classification precedence in [scripts/sector_router.py](../scripts/sector_router.py):
`TICKER_ARCHETYPE_OVERRIDES` → substring match on Yahoo `industry` → fallback on `sector` → dynamic profitability/R&D refinement (`biotech_clinical` vs. `pharma_medtech_hc`).

## Peer-Group Neutralization Fallback Hierarchy
1. Within **`archetype_id`** if valid peer count `≥ 8`
2. Else within **`gics_sector`** if valid peer count `≥ 5`
3. Else across **`universe`**

## Complete 20-Archetype Specification

| # | `archetype_id` | Parent GICS | Key Examples | Sector-Specific Layer 3 Metrics | Layer 2 Exemptions & Solvency Rules |
| :-: | :--- | :--- | :--- | :--- | :--- |
| 1 | `banks_depository` | Financials | `JPM`, `BAC`, `WFC`, `0005.HK`, `3968.HK` | `P/TBV vs. ROTCE` OLS, `ROE`, `-Efficiency Ratio`, Pass-2 **FDIC** `CET1/NIM/NPLs` | Exempt: `ND/EBITDA`, `ICR`, `FCF`, `Altman`, `Ohlson`, `Beneish`, `Dechow`, `Montier`, `NOA`, `Piotroski`, `CHS` |
| 2 | `consumer_finance` | Financials | `AXP`, `COF`, `SYF` | `P/TBV vs. ROTCE`, `ROE`, `P/E`, `Shareholder Yield` | Same financial balance-sheet exemptions as banks |
| 3 | `insurance` | Financials | `PGR`, `CB`, `TRV`, `BRK-B`, `1299.HK`, `2318.HK` | `P/B vs. ROE` OLS, `3Y BVPS CAGR`, `Operating Margin`, `Shareholder Yield` | Exempt from industrial leverage/accrual models; keeps positive cash-flow discipline |
| 4 | `capital_markets_brokers` | Financials | `GS`, `MS`, `BLK`, `KKR`, `BX`, `IBKR`, `SCHW`, `COIN` | `P/E`, `P/B vs. ROE`, `Operating Margin`, `3Y Rev CAGR` | Exempt from industrial `ND/EBITDA` & `Altman Z` (repo/client cash distortion) |
| 5 | `fintech_exchanges_info` | Financials | `V`, `MA`, `CME`, `ICE`, `NDAQ`, `0388.HK`, `SPGI`, `MCO`, `MSCI`, `MMC` | **Asset-Light Compounder Suite:** `ROIC`, `ROIIC`, `True FCF ex-SBC`, `EV/EBIT`, `Reverse-DCF` | **NOT leverage-exempt!** Enforces full `ND/EBITDA`, `ICR`, `SBC/Rev`, `FCF ex-SBC`, `NOA` (`TA` denom) |
| 6 | `reits` | Real Estate | `PLD`, `AMT`, `EQIX`, `SPG`, `O`, `PSA`, `WELL` | `FFO/AFFO Proxy`, `Implied Cap Rate`, `AFFO Payout`, `Debt/Gross Assets` | Exempt: `GAAP P/E`, `FCF>0`, `Altman`, `Beneish`, `NOA`; raises `ND/EBITDA` ceiling to **`6.5x`** (`ICR ≥ 2.0x`) |
| 7 | `saas_cloud_software` | Technology | `MSFT`, `CRM`, `NOW`, `INTU`, `CRWD`, `PANW`, `SNPS`, `CDNS`, `DDOG` | `Rule of 40`, **`BVP Rule of X`**, `True FCF ex-SBC`, `EV/Gross Profit`, `Magic Number proxy` | **Strict `SBC/Rev` & `FCF-SBC`**; exempt `Beneish M`, `Montier C`, `Altman Z` (negative-WC deferred rev) |
| 8 | `semis_wfe` | Technology | `NVDA`, `AVGO`, `AMD`, `KLAC`, `AMAT`, `LRCX`, `MU`, `TXN`, `0981.HK` | **Mid-Cycle `EBIT/EV`** (10Y EDGAR for US / 5Y HK), `3Y CAGR`, `GM Stability`, **`DSI` Inventory Inflection** | Full corporate gates + **Peak-Cycle Margin Alert** (`OpM > 1.35× median`) + **Inventory Glut Alert** (`ΔInv - ΔRev > 10%`) |
| 9 | `tech_hardware_it` | Technology | `AAPL`, `CSCO`, `ANET`, `DELL`, `ACN`, `APH`, `GLW`, `1810.HK` | `ROIC`, `3Y ROIIC`, `FCF/NI`, `EV/EBIT`, `Shareholder Yield` | Full corporate gates + **Inorganic M&A Alert** (`Asset Growth > 25%`) |
| 10 | `digital_platforms_media` | Comm. Services | `GOOGL`, `META`, `NFLX`, `AMZN`, `MELI`, `BKNG`, `UBER`, `0700.HK`, `9988.HK` | `True FCF ex-SBC`, `Rule of X`, `Novy-Marx GP/A`, `Reverse-DCF`, `Net Buyback Yield` | **Strict `SBC/Rev` & `FCF-SBC`**; exempt `Altman Z`, `Beneish M`, `Montier C` |
| 11 | `telecom_cable` | Comm. Services | `TMUS`, `VZ`, `T`, `CMCSA` | `EV/EBITDA`, `FCF Yield`, `Dividend FCF Coverage`, `Shareholder Yield` | Raises `ND/EBITDA` ceiling to **`4.5x`** (`ICR ≥ 2.5x`) |
| 12 | `biotech_clinical` | Health Care | Pre-profit or `R&D/Sales > 35%` biotech (`MRNA`, clinical smid-caps) | **`Cash Runway (Quarters)`**, `Net Cash / MCap (Negative EV)`, `R&D / OpEx` | Exempt from earnings/FCF/forensic ratios; **Hard Kill if `Cash Runway < 6Q`** |
| 13 | `pharma_medtech_hc` | Health Care | `LLY`, `JNJ`, `ABBV`, `VRTX`, `REGN`, `ISRG`, `SYK`, `TMO`, `UNH` | `ROIC`, `Gross Margin`, `R&D/Sales`, `FCF Conversion`, `EVEG`, `Reverse-DCF` | Full corporate gates + M&A Goodwill bloat check |
| 14 | `energy_oil_gas` | Energy | `XOM`, `CVX`, `COP`, `EOG`, `SLB`, `MPC`, `PSX` | **Mid-Cycle `EV/CFO (DACF proxy)`** & `EV/EBITDA`, `3P Shareholder Yield`, `CapEx/CFO` | Full corporate gates + Peak-Cycle Guard; `ND/EBITDA` ceiling `4.0x` (mid-cycle) |
| 15 | `materials_specialty` | Materials | `LIN`, `SHW`, `APD`, `ECL` | Quality Compounder suite (`ROIC/ROIIC`, `GM Stability`, `FCF/NI`, `Reverse-DCF`) | Full corporate forensic suite |
| 16 | `materials_mining_cyclical` | Materials | `FCX`, `NEM`, `VMC` | **Mid-Cycle `EV/EBITDA`**, `P/TBV`, Peer-Relative `Gross Margin`, `3P Shareholder Yield` | Full corporate gates + Mid-Cycle Leverage (`ND / Multi-Yr EBITDA`) |
| 17 | `industrials_aero_transport` | Industrials | `CAT`, `GE`, `RTX`, `HON`, `ETN`, `UNP`, `ODFL`, `ADP`, `CPRT`, `WM`, `CTAS` | `ROIC/ROIIC`, `EV/EBIT`, `FCF Conversion`, `Asset Turnover`, `Operating Margin` | Full corporate forensic suite (**highest empirical accuracy**) |
| 18 | `consumer_disc_retail_auto` | Consumer Disc. | `HD`, `TJX`, `ORLY`, `2020.HK`, `MCD`, `CMG`, `MAR`, `TSLA`, `1211.HK` | `DIO` / Inventory Trend, `Gross Margin Stability`, `ROIC`, `EV/EBITDA`, `FCF Yield` | Retail Inventory Bloat Alert (`ΔInv - ΔRev > 5%`); negative-book-equity buyback exemption on `Altman/Ohlson` |
| 19 | `consumer_staples` | Consumer Staples | `COST`, `WMT`, `PG`, `KO`, `PEP`, `PM`, `MDLZ`, `9633.HK` | `Gross Margin Stability`, `ROIC`, `FCF/NI ≥ 90%`, `Dividend Growth`, `Low-Vol` | Negative-WC & buyback-equity exemption on `Altman/Ohlson` |
| 20 | `utilities_power` | Utilities | `NEE`, `SO`, `DUK`, `CEG`, `AEP`, `SRE` | `Fwd P/E vs. ROE`, `Dividend Yield + Growth`, `Low Beta / Vol`, `CapEx/CFO` | Exempt from `FCF > 0`, `Altman`, `Ohlson`; raises `ND/EBITDA` ceiling to **`6.5x`** (`ICR ≥ 2.0x`) |
